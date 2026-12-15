"""Admission des tâches et part de cœurs : fonctions pures du noyau, sans E/S ni dépendance au BIM.

La garantie mémoire tient par construction : chaque Job est plafonné par `memory_mb`, et la somme
des plafonds admis reste sous `memory_budget_mb`.
"""

from __future__ import annotations

from collections.abc import Sequence


def admissible(
    running_mb: Sequence[int | None],
    candidate_mb: int | None,
    max_parallel: int,
    budget_mb: int | None,
) -> bool:
    """Ordre d'arrivée strict : la tête de file est lancée si une place est libre et si la somme
    des memory_mb des tâches en cours plus la sienne reste sous le budget (None compte 0)."""
    if len(running_mb) >= max_parallel:
        return False
    if budget_mb is None:
        return True
    return sum(m or 0 for m in running_mb) + (candidate_mb or 0) <= budget_mb


def cpu_share(cpu_count: int | None, max_parallel: int) -> int:
    """Part de cœurs d'une tâche : cœurs logiques divisés par max_parallel_jobs, au moins 1."""
    return max(1, (cpu_count or 1) // max(1, max_parallel))
