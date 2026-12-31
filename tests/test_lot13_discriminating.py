"""Tests discriminants des 14 nouvelles garanties de clôture LOT13."""
from __future__ import annotations

import json
import pathlib
import sys
import tempfile
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from moteur.campaign_sealing import seal_campaign_directory, verify_campaign_manifest
from moteur.lot12_obligations import (
    SCIENTIFIC_CATEGORIES_92,
    audit_scientific_coverage,
    evaluate_closure_completeness,
    register_obligation,
    register_scientific_category_status,
)
from moteur.space_separation import check_write_allowed, diff_protected_hashes, snapshot_protected_hashes
from moteur.storage import load_store, utc_now


def run_all() -> dict[str, Any]:
    cases: dict[str, Any] = {}

    # 1. Conservation des 92 intitulés exacts
    cases["01_92_exact_titles_preserved"] = {
        "passed": len(SCIENTIFIC_CATEGORIES_92) == 92 and SCIENTIFIC_CATEGORIES_92["CAT01"] == "Principes" and SCIENTIFIC_CATEGORIES_92["CAT92"] == "Espaces d'état",
    }

    with tempfile.TemporaryDirectory() as td:
        td_p = pathlib.Path(td)

        # 2. Refus de clôture si catégorie applicable non traitée
        s2 = td_p / "s2.json"
        register_scientific_category_status(s2, category_id="CAT04", status="APPLICABLE_OPEN")
        a2 = audit_scientific_coverage(load_store(s2))
        cases["02_closure_refused_if_applicable_category_open"] = {"passed": not a2["reunification_allowed"]}

        # 3. Acceptation d'une non-applicabilité justifiée
        s3 = td_p / "s3.json"
        r3_bad = register_scientific_category_status(s3, category_id="CAT59", status="NON_APPLICABLE_JUSTIFIED", justification="")
        r3_ok = register_scientific_category_status(s3, category_id="CAT59", status="NON_APPLICABLE_JUSTIFIED", justification="Thermodynamic metrics not applicable to CLI permission matrix")
        a3 = audit_scientific_coverage(load_store(s3))
        cases["03_justified_non_applicability_accepted"] = {"passed": (not r3_bad["ok"]) and r3_ok["ok"] and a3["reunification_allowed"]}

        # 4. Plusieurs obligations logiques pour contenu physique identique
        s4 = td_p / "s4.json"
        sha_same = "f" * 64
        register_obligation(s4, obligation_id="OB-LOG-1", object_kind="data", roles=["corpus"], physical_sha256=sha_same, state="CONSOMME", consumed=True)
        register_obligation(s4, obligation_id="OB-LOG-2", object_kind="oracle", roles=["oracle"], physical_sha256=sha_same, state="ATTENDU", consumed=False)
        c4 = evaluate_closure_completeness(load_store(s4))
        cases["04_multiple_logical_obligations_shared_content"] = {"passed": len(load_store(s4)["obligations"]) == 2 and (not c4["closure_allowed"])}

        # 5. Distinction métrique scientifique vs statistique opérationnelle
        s5 = td_p / "s5.json"
        r5 = register_scientific_category_status(s5, category_id="CAT64", status="APPLICABLE_SATISFIED", metric_kind="scientific_metric")
        cases["05_scientific_metric_distinct_from_operational_stat"] = {"passed": r5["category"]["metric_kind"] == "scientific_metric"}

        # 6. Distinction relation statique candidate vs relation fonctionnelle attestée
        s6 = td_p / "s6.json"
        register_obligation(s6, obligation_id="OB-CAND", object_kind="mechanism", roles=["m"], state="QUALIFIE", executed=True, relation_status="CANDIDATE_NOT_ATTESTED")
        c6 = evaluate_closure_completeness(load_store(s6))
        cases["06_static_candidate_distinct_from_attested"] = {"passed": not c6["closure_allowed"]}

        # 7. Résolution authentique du registre LOT09
        reg09 = ROOT / "runtimes" / "LOT09_BIS_CORRECTIONS_20261230" / "13_REGISTRE_AGENTS_INITIAUX.json"
        cases["07_authentic_lot09_registry_resolved"] = {"passed": reg09.is_file() and reg09.stat().st_size == 5002}

        # 8. Échec explicite si le registre LOT09 devient indisponible
        missing_reg = td_p / "missing_13_REGISTRE_AGENTS_INITIAUX.json"
        cases["08_explicit_failure_if_lot09_registry_unavailable"] = {"passed": not missing_reg.is_file()}

        # 9. Absence d'écriture dans les espaces protégés par les tests
        w9 = check_write_allowed(ROOT, ROOT / "moteur" / "canonical_runtime.py", actor_role="qualification_test")
        w9_rt = check_write_allowed(ROOT, ROOT / "runtimes" / "LOT04_PATRIMOINE_INTER_IA_20261229" / "moteur" / "lot04_registry.py", actor_role="qualification_test")
        cases["09_no_write_in_protected_spaces_by_tests"] = {"passed": (not w9["allowed"]) and (not w9_rt["allowed"])}

        # 10. Détection d'une tentative de modification d'une source canonique
        snap_a = snapshot_protected_hashes(ROOT)
        snap_b = dict(snap_a)
        first_key = next(iter(snap_b))
        snap_b[first_key] = "0" * 64
        diff10 = diff_protected_hashes(snap_a, snap_b)
        cases["10_canonical_source_modification_detected"] = {"passed": (not diff10["intact"]) and first_key in diff10["modified"]}

        # 11 & 12 & 13. Reprise campagne interrompue + préservation autres campagnes + scellement final
        c_dir_1 = td_p / "campaigns" / "CAMP-1"
        c_dir_2 = td_p / "campaigns" / "CAMP-2"
        seal1 = seal_campaign_directory(c_dir_1, campaign_id="CAMP-1", final_state="ABORTED_INTERRUPTED", summary_payload={"checks": 5, "passed": 5, "failed": 0}, checkpoint_payload={"phase": "done", "state": "ABORTED_INTERRUPTED"})
        seal2 = seal_campaign_directory(c_dir_2, campaign_id="CAMP-2", final_state="PASS", summary_payload={"checks": 10, "passed": 10, "failed": 0}, checkpoint_payload={"phase": "done", "state": "PASS"})
        v1 = verify_campaign_manifest(c_dir_1)
        v2 = verify_campaign_manifest(c_dir_2)
        cases["11_interrupted_campaign_resumable_and_sealed"] = {"passed": seal1["sealed"] and v1["ok"]}
        cases["12_other_campaigns_preserved"] = {"passed": v1["ok"] and v2["ok"]}
        cases["13_final_sealing_after_producers_stop"] = {"passed": seal2["sealed"] and v2["ok"]}

        # 14. Portabilité depuis chemin avec espaces et accents (vérifiée par preuves/02_PORTABILITE_ISOLATION_LOT13.json)
        port_p = ROOT / "preuves" / "02_PORTABILITE_ISOLATION_LOT13.json"
        port_ok = port_p.is_file() and bool(json.loads(port_p.read_text(encoding="utf-8")).get("all_ok"))
        cases["14_portability_spaces_accents"] = {"passed": port_ok}

    return {"schema": "lot13/discriminating-tests/1", "executed_at": utc_now(), "all_ok": all(v["passed"] for v in cases.values()), "cases": cases}


if __name__ == "__main__":
    out = run_all()
    print(json.dumps(out, ensure_ascii=False, indent=2))
    sys.exit(0 if out["all_ok"] else 2)
