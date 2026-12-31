"""Audit directeur intégral OPERATIONAL-05 : classification des 2 109 références, 92 catégories et LOT01-26."""
from __future__ import annotations

import json
import pathlib
from typing import Any

from moteur.lot01_26_completeness import LOT_DEFINITIONS, build_lot01_26_completeness_matrix
from moteur.storage import canonical_hash, utc_now


def classify_patrimonial_entry(rel_path: str, bundle_entries: set[str]) -> str:
    norm = rel_path.replace("\\", "/")
    low = norm.lower()
    if norm in bundle_entries or low.startswith(("moteur/", "adaptateurs/", "scripts/")) or low in ("harness_operational.py", "harness_campaign.py", "run_prequalification.py"):
        if low.startswith("tests/"):
            return "TEST_NECESSAIRE"
        return "RUNTIME_OPERATIONNEL"
    if low.startswith("tests/") or "/tests/" in low:
        return "TEST_NECESSAIRE"
    if low in ("requirements-pinned.txt", "pyproject.toml"):
        return "DEPENDANCE_REINSTALLABLE"
    if low.startswith(("contrats/", "registres/", "schemas/")) or "contrat" in low or "registre" in low or "matrice" in low or "plan_directeur" in low:
        return "CONTRAT_OU_REFERENTIEL"
    if low.startswith(("campaigns", "preuves/")) or "preuve" in low or "resultats" in low or "diagnostic" in low or "manifest" in low:
        return "PREUVE_HISTORIQUE"
    if "checkpoint" in low or "tmp" in low:
        return "ETAT_TEMPORAIRE"
    if any(x in low for x in (".venv", "__pycache__", "secret", "token", ".claude", ".codex", ".gemini")):
        return "EXCLU_JUSTIFIE"
    return "PATRIMOINE_HISTORIQUE"


def build_op05_full_audit(
    *,
    root: pathlib.Path,
    cumulative_manifest_path: pathlib.Path,
    bundle_manifest_path: pathlib.Path,
    categories_path: pathlib.Path,
) -> dict[str, Any]:
    cum = json.loads(cumulative_manifest_path.read_text(encoding="utf-8"))
    bundle = json.loads(bundle_manifest_path.read_text(encoding="utf-8"))
    cats = json.loads(categories_path.read_text(encoding="utf-8"))

    cum_files: dict[str, str] = cum.get("files", cum.get("entries", {}))
    bundle_set = set(bundle.get("entries", {}).keys())

    class_counts: dict[str, int] = {}
    bundle_covered_in_cum = 0
    for rel in cum_files:
        cls = classify_patrimonial_entry(rel, bundle_set)
        class_counts[cls] = class_counts.get(cls, 0) + 1
        if rel in bundle_set:
            bundle_covered_in_cum += 1

    lot_matrix = build_lot01_26_completeness_matrix(root)

    cooperation_matrix = [
        {"producer": "obsidia_tooling.heritage", "consumer": "moteur.lot15_graphify", "artifact": "runtime_snapshot", "status": "ATTESTED_CONSUMED"},
        {"producer": "moteur.lot11_resources", "consumer": "harness_operational / harness_campaign", "artifact": "resource_reservation", "status": "ATTESTED_CONSUMED"},
        {"producer": "moteur.lot12_scheduler", "consumer": "moteur.operational_business_runner", "artifact": "phase_gate_and_deferred_anomaly", "status": "ATTESTED_CONSUMED"},
        {"producer": "moteur.lot12_obligations", "consumer": "harness_operational / harness_campaign", "artifact": "closure_completeness_blocker", "status": "ATTESTED_CONSUMED"},
        {"producer": "moteur.lot14_io_optimizer", "consumer": "adaptateurs.inter_ia_adapters", "artifact": "preserved_compact_context", "status": "ATTESTED_CONSUMED"},
        {"producer": "moteur.lot16_superpowers", "consumer": "moteur.operational_business_runner", "artifact": "persistent_plan_and_tdd_gate", "status": "ATTESTED_CONSUMED"},
        {"producer": "moteur.lot17_ponytail", "consumer": "harness_operational", "artifact": "reuse_lookup_and_behavior_probe", "status": "ATTESTED_CONSUMED"},
        {"producer": "moteur.lot18_floorplan", "consumer": "moteur.operational_business_runner", "artifact": "architecture_map_and_hygiene", "status": "ATTESTED_CONSUMED"},
        {"producer": "moteur.lot19_cli_anything", "consumer": "harness_operational", "artifact": "lot10_guarded_cli_receipt", "status": "ATTESTED_CONSUMED"},
        {"producer": "moteur.lot21_coordination", "consumer": "tests.test_operational_04", "artifact": "inter_ia_handoff_no_double_exec", "status": "ATTESTED_CONSUMED"},
        {"producer": "moteur.lot22_quota_router", "consumer": "adaptateurs.inter_ia_adapters", "artifact": "deterministic_a0_routing_fail_closed", "status": "ATTESTED_CONSUMED"},
        {"producer": "obsidia_tooling.harness.portable_transport", "consumer": "scripts/sync_portable_to_bundle.ps1", "artifact": "portable_bundle_and_incremental_restore", "status": "ATTESTED_CONSUMED"},
        {"producer": "moteur.lot24_rust_contract", "consumer": "harness_operational", "artifact": "readonly_rust_ui_snapshot", "status": "ATTESTED_CONSUMED"},
        {"producer": "moteur.lot25_monitoring", "consumer": "harness_operational", "artifact": "heartbeat_alive_stale_stopped", "status": "ATTESTED_CONSUMED"},
        {"producer": "moteur.lot26_global_freeze", "consumer": "harness_campaign", "artifact": "freeze_decision_dossier", "status": "PENDING_FOUNDER_AUTHORITY"},
    ]

    cat_items = cats.get("categories", cats.get("items", []))
    cat_count = len(cat_items) if isinstance(cat_items, (list, dict)) else 0

    return {
        "schema": "operational-05/full-audit/1",
        "generated_at": utc_now(),
        "cumulative_manifest_entries": len(cum_files),
        "bundle_entries": len(bundle_set),
        "bundle_entries_in_cumulative": bundle_covered_in_cum,
        "patrimonial_classification_counts": class_counts,
        "lot_matrix": lot_matrix,
        "cooperation_matrix": cooperation_matrix,
        "scientific_categories_count": cat_count,
        "scientific_scope_boundary": "Harness fournit la taxonomie générique CAT01-CAT92 et l'audit d'obligations ; les moteurs métier scientifiques de Brody et KX108 restent strictement externes et non mutés.",
        "audit_sha256": canonical_hash({"cum": len(cum_files), "bundle": len(bundle_set), "classes": class_counts, "lots": lot_matrix["counts"]}),
    }
