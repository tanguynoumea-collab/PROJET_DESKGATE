# SPDX-License-Identifier: MIT
"""Sonde OPENBLAS : valeur après import de deskgate_bim et environnement de l'enfant."""

import json
import os

import deskgate_bim  # noqa: F401  (pose les variables par défaut)
from deskgate_bim import clash

print(
    json.dumps(
        {
            "worker": os.environ.get("OPENBLAS_NUM_THREADS"),
            "child": clash.child_env({"PATH": "x"}).get("OPENBLAS_NUM_THREADS"),
            "child_kept": clash.child_env({"OPENBLAS_NUM_THREADS": "4"})["OPENBLAS_NUM_THREADS"],
        }
    )
)
