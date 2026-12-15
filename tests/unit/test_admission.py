"""Admission par places et budget mémoire, part de cœurs."""

from __future__ import annotations

import pytest

from deskgate.core.admission import admissible, cpu_share

pytestmark = pytest.mark.unit


def test_place() -> None:
    assert admissible([8192, 8192], 8192, 2, 32768) is False


def test_budget_none_avec_place() -> None:
    assert admissible([], None, 1, None) is True
    assert admissible([None], None, 1, None) is False


def test_budget_tient() -> None:
    assert admissible([8192], 8192, 2, 16384) is True


def test_budget_depasse() -> None:
    assert admissible([8192, 8192], 8192, 4, 16384) is False


def test_candidat_sans_memoire_compte_zero() -> None:
    assert admissible([8192], None, 2, 8192) is True


def test_cpu_share() -> None:
    assert cpu_share(24, 1) == 24
    assert cpu_share(24, 2) == 12
    assert cpu_share(24, 4) == 6
    assert cpu_share(None, 2) == 1
    assert cpu_share(3, 4) == 1
