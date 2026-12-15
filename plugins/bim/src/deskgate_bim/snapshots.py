# SPDX-License-Identifier: MIT
"""Garde-fous des images BCF : priorité, plafond, échéance, capture par sujet (stdlib seule)."""

from __future__ import annotations

import gc
import os
import re
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

MAX_SNAPSHOT_BYTES = 2_097_152  # même borne que deskgate-bcf (cli.MAX_SNAPSHOT)
MAX_MEMORY_ERRORS = 3  # disjoncteur : MemoryError consécutives
LIST_HEAD = 20  # GUID cités dans un message d'avertissement
HARVEST_BATCH = 256  # GUID d'éléments par lot de préparation
HARVEST_GROWTH = 4  # lots de 256, 1 024, 4 096, … GUID nouveaux (08-RESEARCH Motif 2)
# Même motif que bcfdoc.UUID_PATTERN (GUID de sujet) : verrouillé par test contre le contrat v3.
UUID_PATTERN = "^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
REASON_MEMORY = "mémoire"
REASON_BREAKER = "mémoire (disjoncteur)"
REASON_TOO_LARGE = "image trop grosse"
REASON_INCOMPLETE = "géométrie incomplète"
# Réserve d'écriture du BCF retirée du temps restant avant l'échéance de la tâche.
# Phase 11 : 3,8 à 6,1 ms par sujet ; marge environ x3. Le plancher couvre la fin du job.
BCF_RESERVE_MIN_S = 60.0
BCF_RESERVE_S_PER_TOPIC = 0.02


class SnapshotTooLarge(Exception):
    """Un PNG dépasse `MAX_SNAPSHOT_BYTES` : erreur d'image, jamais erreur de contrat."""


class UnsafeSnapshotPath(ValueError):
    """Chemin d'image refusé : erreur d'image, jamais erreur de contrat."""


def bcf_reserve_s(n_topics: int) -> float:
    """Temps gardé pour écrire le BCF : `max(60 s, 0,02 s par sujet)`."""
    return max(BCF_RESERVE_MIN_S, BCF_RESERVE_S_PER_TOPIC * n_topics)


def remaining_budget(
    budget_s: float | None,
    used_s: float,
    time_left_s: float | None,
    reserve_s: float,
) -> tuple[float | None, bool]:
    """Budget d'images restant : le plus court du budget d'images et du temps avant l'échéance.

    Renvoie `(secondes ou None, borné par l'échéance)`. `None` : aucune borne. Le temps restant
    est amputé de la réserve d'écriture du BCF ; jamais négatif.
    """
    b = None if budget_s is None else max(0.0, budget_s - used_s)
    t = None if time_left_s is None else max(0.0, time_left_s - reserve_s)
    if t is None:
        return b, False
    if b is None or t < b:
        return t, True
    return b, False


def png_path(out_dir: str | os.PathLike[str], guid: object) -> Path:
    """Chemin sûr de `<guid>.png` : GUID au format UUID, résolution restant dans `out_dir`."""
    if not isinstance(guid, str) or not re.fullmatch(UUID_PATTERN, guid):
        raise UnsafeSnapshotPath("chemin d'image refusé : GUID hors format")
    root = Path(out_dir).resolve()
    target = Path(out_dir) / f"{guid}.png"
    if not target.resolve().is_relative_to(root):
        raise UnsafeSnapshotPath("chemin d'image refusé : hors du dossier des images")
    return target


def safe_out_dir(work_dir: str | os.PathLike[str], name: str = "snapshots") -> Path:
    """Dossier des images `<travail>/<name>` créé ; refusé s'il sort du travail."""
    out = Path(work_dir) / name
    out.mkdir(parents=True, exist_ok=True)
    if out.resolve() != Path(work_dir).resolve() / name:
        raise UnsafeSnapshotPath("dossier des images refusé : hors du dossier de travail")
    return out


class OverBudget(Exception):
    """Échéance atteinte au milieu d'un lot de préparation."""


def severity(group: Mapping[str, Any], mode: str, threshold: float) -> float:
    """Gravité d'un groupe : plus la valeur est grande, plus il passe tôt.

    `hard` : plus grande profondeur de pénétration. `clearance` : plus grande violation du
    dégagement (`threshold - distance`, le contact vaut le seuil entier). Groupe sans paire : 0.0.
    """
    pairs = group.get("clashes") or []
    if not pairs:
        return 0.0
    if mode == "hard":
        return max(float(c["distance"]) for c in pairs)
    return max(threshold - float(c["distance"]) for c in pairs)


def priority(groups: Sequence[Mapping[str, Any]], mode: str, threshold: float) -> list[str]:
    """Identifiants de groupes triés par (-gravité, id) : ordre stable, indépendant de l'entrée."""
    ranked = sorted(groups, key=lambda g: (-severity(g, mode, threshold), str(g["id"])))
    return [str(g["id"]) for g in ranked]


def select(order: Sequence[str], max_snapshots: int | None) -> tuple[list[str], list[str]]:
    """(gardés, plafonnés) : les N premiers de l'ordre de priorité sont gardés."""
    if max_snapshots is None:
        return list(order), []
    return list(order[:max_snapshots]), list(order[max_snapshots:])


def check_png(data: bytes) -> bytes:
    """Renvoie `data` ou lève `SnapshotTooLarge` (borne lue à l'appel)."""
    if len(data) > MAX_SNAPSHOT_BYTES:
        raise SnapshotTooLarge(f"{len(data)} octets > {MAX_SNAPSHOT_BYTES}")
    return data


def batches(
    order: Sequence[str],
    elements: Mapping[str, Sequence[str]],
    size: int = HARVEST_BATCH,
    growth: int = 1,
) -> list[tuple[list[str], list[str]]]:
    """Lots (sujets, nouveaux GUID d'éléments) dans l'ordre de priorité, GUID dédoublonnés.

    Après chaque lot émis, la taille cible est multipliée par `growth` (1 = taille fixe).
    """
    cap = max(1, size)
    mult = max(1, int(growth))
    out: list[tuple[list[str], list[str]]] = []
    seen: set[str] = set()
    subjects: list[str] = []
    guids: list[str] = []
    for g in order:
        subjects.append(g)
        for e in elements.get(g, ()):
            if e not in seen:
                seen.add(e)
                guids.append(e)
        if len(guids) >= cap:
            out.append((subjects, guids))
            subjects, guids = [], []
            cap *= mult
    if subjects:
        out.append((subjects, guids))
    return out


@dataclass
class Harvest:
    meshes: dict[str, Any] = field(default_factory=dict)  # GUID d'élément -> maillage
    failed: dict[str, str] = field(default_factory=dict)  # GUID de sujet -> raison
    over_budget: list[str] = field(default_factory=list)  # sujets non préparés (échéance)
    failed_elements: dict[str, str] = field(default_factory=dict)  # GUID d'élément -> raison du lot
    breaker: bool = False


def harvest_ordered(
    order: Sequence[str],
    elements: Mapping[str, Sequence[str]],
    harvest_batch: Callable[[set[str]], Mapping[str, Any]],
    *,
    deadline: float | None,
    clock: Callable[[], float] = time.monotonic,
    batch_size: int = HARVEST_BATCH,
    growth: int = 1,
    collect: Callable[[], Any] = gc.collect,
    max_memory_errors: int = MAX_MEMORY_ERRORS,
) -> Harvest:
    """Prépare les maillages par lots, dans l'ordre de priorité, sous échéance et disjoncteur.

    Un sujet dont un objet manque n'est jamais rendu : il est compté en échec.
    `harvest_batch` peut lever `OverBudget` quand l'échéance tombe au milieu d'un lot.
    """
    h = Harvest()
    lots = batches(order, elements, batch_size, growth)
    consecutive = 0
    for i, (subjects, guids) in enumerate(lots):
        if deadline is not None and clock() >= deadline:
            for later, _ in lots[i:]:
                h.over_budget.extend(later)
            break
        try:
            h.meshes.update(harvest_batch(set(guids)))
            consecutive = 0
        except OverBudget:
            for later, _ in lots[i:]:
                h.over_budget.extend(later)
            break
        except MemoryError:
            collect()
            consecutive += 1
            _fail(h, subjects, guids, REASON_MEMORY)
            if consecutive >= max_memory_errors:
                h.breaker = True
                for later, later_guids in lots[i + 1 :]:
                    _fail(h, later, later_guids, REASON_BREAKER)
                break
        except Exception as exc:
            consecutive = 0
            _fail(h, subjects, guids, f"préparation : {type(exc).__name__}")
    for t in order:
        if t in h.failed or t in h.over_budget:
            continue
        guids_t = list(elements.get(t, ()))
        bad = next((e for e in guids_t if e in h.failed_elements), None)
        if bad is not None:
            h.failed[t] = h.failed_elements[bad]
            continue
        have = [e in h.meshes for e in guids_t]
        if any(have) and not all(have):
            h.failed[t] = REASON_INCOMPLETE
    return h


def _fail(h: Harvest, subjects: Sequence[str], guids: Sequence[str], reason: str) -> None:
    for s in subjects:
        h.failed[s] = reason
    for e in guids:
        h.failed_elements[e] = reason


@dataclass
class Outcome:
    rendered: dict[str, str] = field(default_factory=dict)  # sujet -> chemin relatif du PNG
    no_geometry: list[str] = field(default_factory=list)
    failed: dict[str, str] = field(default_factory=dict)
    over_budget: list[str] = field(default_factory=list)
    breaker: bool = False


def render_all(
    order: Sequence[str],
    render_one: Callable[[str], str | None],
    *,
    deadline: float | None,
    clock: Callable[[], float] = time.monotonic,
    collect: Callable[[], Any] = gc.collect,
    max_memory_errors: int = MAX_MEMORY_ERRORS,
    progress: Callable[[int, int], None] | None = None,
) -> Outcome:
    """Rend les sujets en ordre ; un sujet commencé n'est jamais interrompu par l'échéance."""
    out = Outcome()
    consecutive = 0
    n = len(order)
    for i, g in enumerate(order):
        if deadline is not None and clock() >= deadline:
            out.over_budget = list(order[i:])
            break
        tripped = False
        try:
            rel = render_one(g)
            consecutive = 0
            if rel is None:
                out.no_geometry.append(g)
            else:
                out.rendered[g] = rel
        except MemoryError:
            collect()
            consecutive += 1
            out.failed[g] = REASON_MEMORY
            if consecutive >= max_memory_errors:
                out.breaker = True
                tripped = True
                for r in order[i + 1 :]:
                    out.failed[r] = REASON_BREAKER
        except SnapshotTooLarge:
            consecutive = 0
            out.failed[g] = REASON_TOO_LARGE
        except Exception as exc:
            consecutive = 0
            out.failed[g] = type(exc).__name__
        if progress is not None:
            progress(i + 1, n)
        if tripped:
            break
    return out


def counts(
    requested: int, capped: Sequence[str], harvest: Harvest, outcome: Outcome
) -> dict[str, int]:
    """Comptes des sujets : requested == rendered + no_geometry + failed + capped + over_budget."""
    return {
        "requested": requested,
        "rendered": len(outcome.rendered),
        "no_geometry": len(outcome.no_geometry),
        "failed": len(harvest.failed) + len(outcome.failed),
        "capped": len(capped),
        "over_budget": len(harvest.over_budget) + len(outcome.over_budget),
    }


def skipped_report(capped: Sequence[str], harvest: Harvest, outcome: Outcome) -> dict[str, Any]:
    """Rapport des sujets sans image, ordres de priorité conservés (préparation avant rendu)."""
    failed = [{"guid": g, "reason": r} for g, r in harvest.failed.items()]
    failed += [{"guid": g, "reason": r} for g, r in outcome.failed.items()]
    return {
        "schema": 1,
        "capped": list(capped),
        "over_budget": list(harvest.over_budget) + list(outcome.over_budget),
        "no_geometry": list(outcome.no_geometry),
        "failed": failed,
    }


def dominant_reason(failed: Mapping[str, str]) -> str | None:
    """Raison la plus fréquente ; égalité : ordre alphabétique ; vide : None."""
    if not failed:
        return None
    tally: dict[str, int] = {}
    for r in failed.values():
        tally[r] = tally.get(r, 0) + 1
    return sorted(tally, key=lambda r: (-tally[r], r))[0]
