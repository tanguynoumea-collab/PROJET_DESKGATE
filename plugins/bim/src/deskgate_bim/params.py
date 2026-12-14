# SPDX-License-Identifier: MIT
"""Paramètres validés de la capacité ifc.clash et erreurs classées."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    field_validator,
    model_validator,
)

from .naming import template_fields

ISO_8601 = (
    r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]+)?(Z|[+-][0-9]{2}:[0-9]{2})$"
)


class ClashError(Exception):
    """Erreur classée : `error_code` est lu par le SDK et devient `error.type`."""

    def __init__(self, error_code: str, message: str) -> None:
        super().__init__(message)
        self.error_code = error_code


Raw = Annotated[str, StringConstraints(min_length=1, max_length=256)]
Shown = Annotated[str, StringConstraints(min_length=1, max_length=128)]
Table = dict[Raw, Shown]


class Mappings(BaseModel):
    """Tables de correspondance du titre (D-05) : valeur IFC brute -> valeur affichée."""

    model_config = ConfigDict(extra="forbid")

    building: Table | None = Field(default=None, max_length=2000)
    storey: Table | None = Field(default=None, max_length=2000)
    trade: Table | None = Field(default=None, max_length=2000)
    type: Table | None = Field(default=None, max_length=2000)


class ClashParams(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ifc_a: str = Field(min_length=1)
    ifc_b: str | None = None
    selector_a: str = Field(min_length=1, max_length=2000)
    selector_b: str | None = Field(default=None, max_length=2000)
    mode: Literal["hard", "clearance"]
    tolerance: float | None = Field(default=None, ge=0, le=1)
    clearance: float | None = Field(default=None, gt=0, le=10)
    group_radius: float = Field(default=0.0, ge=0, le=1000)
    max_snapshots: int | None = Field(default=None, ge=1, le=1_000_000)
    snapshot_budget_s: float | None = Field(default=1200.0, gt=0, le=86400)
    max_clashes: int | None = Field(default=None, ge=1, le=1_000_000)
    include_openings: bool = False
    threads: int | None = Field(default=None, ge=1, le=64)
    bcf: bool = False
    snapshots: bool = True
    bcf_author: str = Field(default="deskgate", min_length=1, max_length=256)
    bcf_project: str | None = Field(default=None, min_length=1, max_length=256)
    created_at: str | None = Field(default=None, pattern=ISO_8601)
    # obsolètes depuis v0.2 (contexte gris retiré) : acceptés, ignorés
    context_radius: float | None = Field(default=None, ge=0, le=1000)
    max_context: int | None = Field(default=None, ge=0, le=5000)
    title_template: str | None = Field(default=None, min_length=1, max_length=256)
    mappings: Mappings = Field(default_factory=Mappings)

    @field_validator("title_template")
    @classmethod
    def _template(cls, value: str | None) -> str | None:
        if value is not None:
            template_fields(value)
        return value

    @model_validator(mode="after")
    def _threshold(self) -> ClashParams:
        if self.mode == "hard":
            if self.tolerance is None:
                raise ValueError("mode hard : tolerance (m) obligatoire")
            if self.clearance is not None:
                raise ValueError("mode hard : clearance non admis")
        else:
            if self.clearance is None:
                raise ValueError("mode clearance : clearance (m) obligatoire")
            if self.tolerance is not None:
                raise ValueError("mode clearance : tolerance non admis")
        return self

    @property
    def obsolete(self) -> list[str]:
        return [n for n in ("context_radius", "max_context") if getattr(self, n) is not None]

    @property
    def threshold(self) -> float:
        value = self.tolerance if self.mode == "hard" else self.clearance
        return float(value or 0.0)


def parse_params(raw: dict[str, Any]) -> ClashParams:
    try:
        return ClashParams.model_validate(raw)
    except ValidationError as exc:
        parts: list[str] = []
        for err in exc.errors():
            loc = ".".join(str(x) for x in err["loc"])
            if err["type"] == "extra_forbidden":
                parts.append(f"paramètre inconnu : {loc}")
            elif err["type"] == "value_error":
                parts.append(str(err["msg"]).removeprefix("Value error, "))
            elif err["type"] == "missing":
                parts.append(f"paramètre manquant : {loc}")
            else:
                parts.append(f"paramètre invalide : {loc}")
        raise ClashError("invalid_params", " ; ".join(parts)) from None
