"""Construit la matrice de concordance cumulative Brody (C01-C15, 78 familles, A0-A8) et complète Brody_queue.json par capacité (0 LLM)."""
from __future__ import annotations

import hashlib
import json
import pathlib
import sys
import zipfile
from typing import Any

HARNESS_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(HARNESS_ROOT) not in sys.path:
    sys.path.insert(0, str(HARNESS_ROOT))

from obsidia_tooling.harness.concordance_matrix import (
    build_concordance_entry,
    build_concordance_matrix,
)
from obsidia_tooling.harness.maturity_qualification import enqueue_qualification
from obsidia_tooling.harness.pc_fixe_adapter import compute_qualification_uid


def _sha16_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def _check_inventory_sources(brody_root: pathlib.Path, downloads: pathlib.Path) -> dict[str, dict[str, Any]]:
    checks: dict[str, pathlib.Path] = {
        "F10_RF_HERITAGE_INDEX.json": brody_root / "F10_RF_HERITAGE_INDEX.json",
        "F10_RF_REGISTRY.json": brody_root / "F10_RF_REGISTRY.json",
        "F10_RF_CUMULATIVE_FUNCTIONAL_MATRIX.json": brody_root / "F10_RF_CUMULATIVE_FUNCTIONAL_MATRIX.json",
        "F10_RF_ISOLATED_ENGINES_QUEUE.json": brody_root / "F10_RF_ISOLATED_ENGINES_QUEUE.json",
        "F10_RF_NATIVE_FORGE_750_QUEUE.json": brody_root / "F10_RF_NATIVE_FORGE_750_QUEUE.json",
        "F10_RF_OP28_114_QUEUE.json": brody_root / "F10_RF_OP28_114_QUEUE.json",
        "F10_RF_OP29_96_QUEUE.json": brody_root / "F10_RF_OP29_96_QUEUE.json",
        "F10_RF_OP32_QUEUE.json": brody_root / "F10_RF_OP32_QUEUE.json",
        "F10_RF_RESIDUAL_STRUCTURAL_QUEUE.json": brody_root / "F10_RF_RESIDUAL_STRUCTURAL_QUEUE.json",
        "F10_RF_ISSUES_REGISTER.json": brody_root / "F10_RF_ISSUES_REGISTER.json",
        "MERGE01_FUNCTIONAL_QUEUE.zip": downloads / "MERGE01_FUNCTIONAL_QUEUE.zip",
        "MERGE02_PROVENANCE_TRIAGE.zip": downloads / "MERGE02_PROVENANCE_TRIAGE.zip",
        "COG05_CONCORDANCE_COMPLETE.py": downloads / "COG05_CONCORDANCE_COMPLETE.py",
        "COG05_CONCORDANCE_COMPLETE_ZIP": downloads / "COG05_CONCORDANCE_COMPLETE_20261215_190413_742541.zip",
        "MERGE03_01_CANONICAL_SENS_SOURCES": downloads / "MERGE03_01_CANONICAL_SENS_SOURCES_20261215_233550_683593.zip",
        "RF_MASTER_SOURCE_INDEX.jsonl": brody_root / "RF_MASTER_SOURCE_INDEX.jsonl",
        "RF_AST_CAPABILITIES.jsonl": brody_root / "RF_AST_CAPABILITIES.jsonl",
        "RF_CURRENT_RUNTIME_MAPPING.jsonl": brody_root / "RF_CURRENT_RUNTIME_MAPPING.jsonl",
        "RF_ARCHIVE_INDEX.jsonl": brody_root / "RF_ARCHIVE_INDEX.jsonl",
        "RF_MILESTONE_CANDIDATES.jsonl": brody_root / "RF_MILESTONE_CANDIDATES.jsonl",
        "RF_SCAN_LIMITS.jsonl": brody_root / "RF_SCAN_LIMITS.jsonl",
    }
    out: dict[str, dict[str, Any]] = {}
    for label, p in checks.items():
        if p.is_file():
            out[label] = {"present": True, "size_bytes": p.stat().st_size, "sha256_16": _sha16_file(p)}
        else:
            out[label] = {"present": False, "status": "SOURCE_INTROUVABLE_MANQUANTE"}
    return out


def build_brody_concordance_and_complement_queue(
    *,
    brody_root: pathlib.Path,
    downloads: pathlib.Path,
    matrix_out: pathlib.Path,
    queue_path: pathlib.Path,
) -> dict[str, Any]:
    inv_sources = _check_inventory_sources(brody_root, downloads)
    reg = json.loads((brody_root / "F10_RF_REGISTRY.json").read_text(encoding="utf-8"))
    fmat = json.loads((brody_root / "F10_RF_CUMULATIVE_FUNCTIONAL_MATRIX.json").read_text(encoding="utf-8"))
    op32 = json.loads((brody_root / "F10_RF_OP32_QUEUE.json").read_text(encoding="utf-8"))

    with zipfile.ZipFile(downloads / "MERGE01_FUNCTIONAL_QUEUE.zip") as zf:
        merge01_sum = json.loads(zf.read("SUMMARY.json").decode("utf-8"))
    with zipfile.ZipFile(downloads / "MERGE02_PROVENANCE_TRIAGE.zip") as zf:
        merge02_sum = json.loads(zf.read("SUMMARY.json").decode("utf-8"))
    with zipfile.ZipFile(downloads / "COG05_CONCORDANCE_COMPLETE_20261215_190413_742541.zip") as zf:
        cog05_count = len(zf.namelist())
    with zipfile.ZipFile(downloads / "MERGE03_01_CANONICAL_SENS_SOURCES_20261215_233550_683593.zip") as zf:
        sens03_count = len(zf.namelist())

    entries: list[dict[str, Any]] = []

    # 1. Les 6 mécanismes cumulatifs de F10_RF_CUMULATIVE_FUNCTIONAL_MATRIX.json
    for idx, mech in enumerate(fmat.get("mechanisms", [])):
        mid = mech.get("id", f"MECH-{idx+1}")
        cat = mech.get("category", "Brody_Mechanism")
        entries.append(
            build_concordance_entry(
                entry_id=f"CONC-MECH-{mid}",
                source_historique=str(mech.get("historical_source", "F10_RF_CUMULATIVE_FUNCTIONAL_MATRIX.json")),
                capacite=str(mech.get("description", mid))[:160],
                organe=str(mech.get("native_owner", "brody_core")),
                moteur=str(mech.get("engine", "brody_native")),
                famille=cat,
                dimension=str(mech.get("dimension", "fonctionnelle")),
                formule_ou_oracle=str(mech.get("oracle", "scientific_oracles")),
                contrat=str(mech.get("contract", "KX108_ONLY")),
                producteur=str(mech.get("historical_source", "corpus_historique")),
                consommateur=str(mech.get("native_owner", "runtime_actuel")),
                niveau_a0_a8=str(mech.get("level", "A6")),
                preuve={"provenance": "F10_RF_CUMULATIVE_FUNCTIONAL_MATRIX.json", "historical": True},
                obligation_restante=str(mech.get("remaining", "CORROBORATE_CURRENT_ISOLATED_EXECUTION")),
                measurements={
                    "presence": "PRESENT",
                    "structural_restitution": "RESTITUE",
                    "wiring": "RACCORDE",
                    "execution": "EXECUTE_HISTORIQUE",
                    "functional_consumption": "CONSOMME_PARTIEL",
                    "validation": "A_CORROBORER_HARNESS",
                },
                historical_only=True,
                constitutive_metrics=mech.get("metrics", {}) if isinstance(mech.get("metrics"), dict) else {},
            )
        )

    # 2. Les 13 familles de F10_RF_REGISTRY.json
    for fam_name, fam_val in reg.get("families", {}).items():
        lvl = str(fam_val.get("level", "A5")) if isinstance(fam_val, dict) else "A5"
        if lvl not in ("A0", "A1", "A2", "A3", "A4", "A5", "A6", "A7", "A8"):
            lvl = "A5"
        entries.append(
            build_concordance_entry(
                entry_id=f"CONC-FAM-{fam_name}",
                source_historique="F10_RF_REGISTRY.json",
                capacite=f"Famille patrimoniale {fam_name}",
                organe=fam_name,
                moteur="brody_heritage_registry",
                famille=fam_name,
                dimension="patrimoniale",
                formule_ou_oracle="F10_RF_REGISTRY",
                contrat="KX108_ONLY",
                producteur="corpus_historique_C01_C15",
                consommateur="BRODY_X138_R50_PORTABLE",
                niveau_a0_a8=lvl,
                preuve={"provenance": "F10_RF_REGISTRY.json", "historical": True},
                obligation_restante="PRESERVE_AND_CORROBORATE_IN_HARNESS",
                measurements={
                    "presence": "PRESENT",
                    "structural_restitution": "RESTITUE",
                    "wiring": "RACCORDE",
                    "execution": "EXECUTE_HISTORIQUE",
                    "functional_consumption": "NON_VERIFIE_ACTUEL",
                    "validation": "PREUVE_HISTORIQUE_SEULE",
                },
                historical_only=True,
                constitutive_metrics={"raw_summary": str(fam_val)[:200]},
            )
        )

    # 3. Référentiels C01-C15, 78 familles SENS/Cognition/Linguistique, 34 arbres, 11 balances, OP01-OP32, MERGE01/02/03, COG05
    structural_entries = [
        ("CONC-C01-C15-REFERENTIELS", "C01-C15 + F10_RF_HERITAGE_INDEX.json", "Référentiels historiques C01-C15 et 12 chantiers résiduels du 10 décembre", "brody/linguistic + brody/cognition", "F10_RF", "C01_C15", "epistemique", "F10_RF_HERITAGE_INDEX", "KX108_ONLY", "C01_C15", "BRODY_X138_R50_PORTABLE", "A5", "CONTINUER_RESTITUTION_SOUS_GOUVERNANCE_OP32B", {"heritage_index_bytes": inv_sources["F10_RF_HERITAGE_INDEX.json"]["size_bytes"]}),
        ("CONC-78-FAMILLES-SENS", "MERGE03_01_CANONICAL_SENS_SOURCES", "78 familles SENS/Cognition/Linguistique & sources canoniques SENS", "app/semantic/lattice + brody/linguistic", "SENS_Engine", "78_Familles_SENS", "linguistique", "X110_X111_C0_C6", "SENS_CONTRACT", "MERGE03_01", "brody_linguistic", "A6", "VALIDER_C0_C6_SANS_PROMOTION_NON_AUTORISEE", {"sens_entries": sens03_count}),
        ("CONC-34-ARBRES-11-BALANCES", "COG05_CONCORDANCE_COMPLETE", "34 arbres cognitifs, 11 balances, GMS 21D, cellules individuelles/croisées & produits de composition", "brody/cognition", "GMS_21D_34Arbres", "Cognition_34_Arbres", "cognitive", "GMS_21D + 11_Balances", "NON_SOVEREIGNTY", "COG05", "periphery/gms/trajectory_adapter_v0.py", "A6", "CORROBORER_ABLATIONS_ET_CELLULES_CROISEES", {"cog05_entries": cog05_count, "trees": 34, "balances": 11}),
        ("CONC-MERGE01-QUEUE", "MERGE01_FUNCTIONAL_QUEUE.zip", "File fonctionnelle MERGE01 (25 578 paires, 65 633 AST, 6 823 disponibles)", "brody/learning + brody/cognition", "MERGE01", "MERGE01_Functional", "architecturale", "AST_PAIRING", "KX108_ONLY", "MERGE01_FUNCTIONAL_QUEUE", "OP01_OP32_RUNTIME", "A4", "RACCORDER_6823_CAPACITES_DISPONIBLES_SANS_ECRASEMENT", merge01_sum),
        ("CONC-MERGE02-PROVENANCE", "MERGE02_PROVENANCE_TRIAGE.zip", "Triage de provenance MERGE02 (12 544 lignes)", "brody/memory + brody/learning", "MERGE02", "MERGE02_Provenance", "memorielle", "PROVENANCE_TRIAGE", "PROVENANCE_CONTRACT", "MERGE02_PROVENANCE_TRIAGE", "runtime_actuel", "A4", "RECONCILIER_528_VARIANTES_ET_1226_NON_EXPORTES", merge02_sum),
        ("CONC-OP32B-ACTIVE", "F10_RF_OP32_QUEUE.json", "Chantier actif OP32-B (625 small absent + 797 body divergent)", "brody/cognition + brody/linguistic", "OP32B", "OP32_B", "operationnelle", "OP32_CONSUMPTION_PROBE", "GOUVERNANCE_PROPRE_OP32B", "F10_RF_OP32_QUEUE", "runtime_actuel", "A5", "NE_PAS_INTERROMPRE_GOUVERNANCE_PROPRE", {"small_absent": op32.get("small_absent_total"), "body_divergent": op32.get("body_divergent_total")}),
    ]
    for eid, src, cap, org, mot, fam, dim, form, ctr, prod, cons, lvl, obl, metrics in structural_entries:
        entries.append(
            build_concordance_entry(
                entry_id=eid,
                source_historique=src,
                capacite=cap,
                organe=org,
                moteur=mot,
                famille=fam,
                dimension=dim,
                formule_ou_oracle=form,
                contrat=ctr,
                producteur=prod,
                consommateur=cons,
                niveau_a0_a8=lvl,
                preuve={"provenance": src, "historical": True},
                obligation_restante=obl,
                measurements={
                    "presence": "PRESENT",
                    "structural_restitution": "RESTITUE",
                    "wiring": "RACCORDE_PARTIEL",
                    "execution": "NON_REJOUE_HARNESS",
                    "functional_consumption": "PARTIEL",
                    "validation": "EN_COURS_OU_A_CORROBORER",
                },
                historical_only=True,
                constitutive_metrics=metrics,
            )
        )

    # 4. Sources introuvables explicitement consignées (A0)
    for missing_name, info in inv_sources.items():
        if not info.get("present"):
            entries.append(
                build_concordance_entry(
                    entry_id=f"CONC-MISSING-{missing_name.replace('.', '_')}",
                    source_historique=missing_name,
                    capacite=f"Inventaire historique {missing_name}",
                    organe="NON_DISPONIBLE_SUR_PC_FIXE",
                    moteur="UNKNOWN",
                    famille="Sources_Introuvables",
                    dimension="patrimoniale",
                    formule_ou_oracle="N/A",
                    contrat="NO_FABRICATION",
                    producteur=missing_name,
                    consommateur="Harness_Inter_IA",
                    niveau_a0_a8="A0",
                    preuve=None,
                    obligation_restante=f"FOURNIR_OU_LOCALISER:{missing_name}",
                    measurements={
                        "presence": "ABSENT",
                        "structural_restitution": "ABSENT",
                        "wiring": "ABSENT",
                        "execution": "ABSENT",
                        "functional_consumption": "ABSENT",
                        "validation": "SOURCE_INTROUVABLE_MANQUANTE",
                    },
                    historical_only=True,
                )
            )

    matrix = build_concordance_matrix(
        matrix_id="BRODY-CONCORDANCE-CUMULATIVE-V1",
        scope="Brody",
        entries=entries,
        inventory_sources=inv_sources,
        constitutive_preservation={
            "trees_34": True,
            "balances_11": True,
            "families_78_sens_cognition_linguistique": True,
            "referentials_c01_c15": True,
            "oracles_2437_plus": True,
            "individual_and_cross_cells": True,
            "composition_products": True,
            "op32b_and_f10rf_not_interrupted": True,
        },
        connected_tooling=[
            "Heritage (F10_RF_HERITAGE_INDEX)",
            "Graphify (lot15_graphify)",
            "RTK (lot14_io_optimizer)",
            "Harness (maturity_qualification)",
            "capitalisation",
            "results_knowledge",
        ],
    )
    matrix_out.write_text(json.dumps(matrix, indent=2, ensure_ascii=False), encoding="utf-8")

    # Compléter Brody_queue.json par capacité et obligation scientifique (sans reset)
    added_cap_items = 0
    for e in entries:
        is_missing = e["niveau_A0_A8"] == "A0"
        is_op32_or_hold = "OP32" in e["entry_id"] or "C01-C15" in e["entry_id"]
        qid = f"BRODY-CAP-{e['entry_id']}"
        uid = compute_qualification_uid(
            source_id="brody-concordance-cumulative",
            source_commit="3b4975bc",
            scenario=e["entry_id"],
            source_sha256=matrix["matrix_sha256"][:16],
            deps_hash=e["niveau_A0_A8"],
            exec_context_hash="pc_fixe_concordance_v1",
        )
        enqueue_qualification(
            queue_path,
            qual_id=qid,
            qual_uid=uid,
            scope="Brody",
            command=None,
            cwd=str(brody_root),
            source_sha256=matrix["matrix_sha256"][:16],
            deps_hash=e["niveau_A0_A8"],
            params_hash=e["obligation_restante"][:64],
            origin_machine="PC_FIXE",
            qualification_machine="PC_FIXE",
            priority=92 if not is_missing else 5,
            authority_required=is_op32_or_hold,
            authority_granted=not is_op32_or_hold,
            missing_dependencies=[f"SOURCE_INTROUVABLE:{e['source_historique']}"] if is_missing else None,
            deferred=(not is_missing and not is_op32_or_hold),
            preconditions=[f"A0_A8:{e['niveau_A0_A8']}", f"OBLIGATION:{e['obligation_restante']}"],
            preserve_existing=True,
        )
        added_cap_items += 1

    return {
        "matrix_path": str(matrix_out),
        "matrix_sha256": matrix["matrix_sha256"],
        "summary": matrix["summary"],
        "missing_sources_explicit": matrix["missing_sources_explicit"],
        "capability_queue_items_complemented": added_cap_items,
    }


if __name__ == "__main__":
    res = build_brody_concordance_and_complement_queue(
        brody_root=pathlib.Path(r"C:\Users\Aubin\Desktop\BRODY_X138_R50_PORTABLE"),
        downloads=pathlib.Path(r"C:\Users\Aubin\Downloads"),
        matrix_out=HARNESS_ROOT / "135_MATRICE_CONCORDANCE_BRODY_CUMULATIVE.json",
        queue_path=HARNESS_ROOT / "queues" / "PC_FIXE" / "Brody_queue.json",
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))
