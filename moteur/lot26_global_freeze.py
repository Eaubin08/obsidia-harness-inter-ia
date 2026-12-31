"""Moteur LOT26 — Qualification globale cumulative LOT01-LOT26 et dossier de décision Freeze."""
from __future__ import annotations

import pathlib
from typing import Any

from moteur.storage import canonical_hash, utc_now

STABILIZATION_LEVELS = ("S0", "S1", "S2", "S3", "S4", "S5", "S6", "S7")


def build_freeze_decision_dossier(
    *,
    runtime_root: pathlib.Path,
    lot01_to_15_checks: dict[str, Any],
    lot16_to_25_checks: dict[str, Any],
    residual_limitations: list[str],
    tooling_remote_sha: str,
) -> dict[str, Any]:
    """Produit le dossier de décision Freeze LOT26 (le Freeze effectif reste soumis au fondateur)."""
    all_passed = (
        lot01_to_15_checks.get("fail", 1) == 0
        and lot16_to_25_checks.get("fail", 1) == 0
        and lot16_to_25_checks.get("passed", 0) > 0
    )
    dossier = {
        "schema": "lot26/freeze-decision-dossier/1",
        "generated_at": utc_now(),
        "runtime_root": str(runtime_root),
        "stabilization_levels_evaluated": list(STABILIZATION_LEVELS),
        "lot01_to_15_summary": lot01_to_15_checks,
        "lot16_to_25_summary": lot16_to_25_checks,
        "obsidia_tooling_branch": "integration/harness-lots01-14",
        "obsidia_tooling_remote_sha": tooling_remote_sha,
        "residual_limitations": residual_limitations,
        "governance": {
            "KX108_MUTATION": False,
            "BRODY_MUTATION": False,
            "OTHER_RUNS_INTERRUPTED": False,
            "GLOBAL_CONFIG_MUTATION": False,
            "FORCE_PUSH": False,
            "DEPLOYMENT": "NONE",
            "RELEASE": "HOLD",
        },
        "author_qualification_verdict": "LOT26_READY_FOR_FOUNDER_FREEZE_DECISION" if all_passed else "LOT26_CORRECTIONS_REQUIRED",
        "effective_freeze_status": "PENDING_FOUNDER_AUTHORITY",
    }
    dossier["dossier_sha256"] = canonical_hash({
        "lot01_to_15": lot01_to_15_checks,
        "lot16_to_25": lot16_to_25_checks,
        "tooling_remote_sha": tooling_remote_sha,
        "residual_limitations": residual_limitations,
    })
    return dossier
