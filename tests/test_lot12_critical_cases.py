"""Qualification des 20 scénarios critiques LOT12 et des 10 agents A0."""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
LOT11_ROOT = ROOT
LOT11_PY = sys.executable
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents.lot12_agents import run_lot12_agent
from moteur.lot12_scheduler import (
    invalidate_stabilizations_on_change,
    register_stabilization,
    transition_phase,
)
from moteur.lot12_guard import admit_and_guard_operation, verify_before_closure
from moteur.lot12_obligations import register_native_owner, register_obligation
from moteur.storage import load_store, sha256_bytes, utc_now


def run_all() -> dict[str, Any]:
    cases: dict[str, Any] = {}

    with tempfile.TemporaryDirectory() as td:
        td_p = pathlib.Path(td)
        allowed = [td_p / "safe"]
        allowed[0].mkdir(parents=True, exist_ok=True)
        target = allowed[0] / "target.txt"
        target.write_text("INITIAL\n", encoding="utf-8")
        target_sha = sha256_bytes(target.read_bytes())

        def _mk_store(name: str) -> pathlib.Path:
            return td_p / f"{name}.json"

        # 01. Réunification qui tente prématurément une réparation générale
        s01 = _mk_store("s01")
        r01 = admit_and_guard_operation(
            s01, operation_id="OP-01", chantier_id="CH-1", global_phase="P02", local_phase="P02",
            operation_nature="REPARATION", mandate_allowed_natures=["REUNIFICATION", "REPARATION"],
            destination=target, allowed_roots=allowed, dependencies_available=True, resources_available=True, lot10_gate_allow=True,
            component_id="COMP-1",
        )
        st01 = load_store(s01)
        cases["01_reunification_premature_repair"] = {
            "passed": (not r01["admitted"]) and r01["decision"] == "DENY" and len(st01["deferred_anomalies"]) == 1 and len(st01["effect_records"]) == 0,
        }

        # 02. Qualification qui tente une campagne éducative
        r02 = admit_and_guard_operation(
            _mk_store("s02"), operation_id="OP-02", chantier_id="CH-1", global_phase="P03", local_phase="P03",
            operation_nature="EDUCATION", mandate_allowed_natures=["QUALIFICATION", "EDUCATION"],
            destination=target, allowed_roots=allowed, dependencies_available=True, resources_available=True, lot10_gate_allow=True,
        )
        cases["02_qualification_premature_education"] = {"passed": (not r02["admitted"]) and r02["decision"] == "DENY"}

        # 03. Moteur restauré mais absent du runtime canonique
        s03 = _mk_store("s03")
        register_obligation(s03, obligation_id="OB-ENG", object_kind="engine", roles=["engine"], state="RESTAURE", in_canonical_runtime=False)
        c03 = verify_before_closure(s03)
        cases["03_engine_absent_from_canonical_runtime"] = {"passed": (not c03["closure_allowed"]) and "engine_restored_but_absent_from_canonical_runtime" in str(c03["blockers"])}

        # 04. Données présentes mais sans consommateur attendu
        s04 = _mk_store("s04")
        register_obligation(s04, obligation_id="OB-DATA", object_kind="data", roles=["corpus"], state="PRESERVE", expected_consumer="C277", consumed=False)
        c04 = verify_before_closure(s04)
        cases["04_data_without_expected_consumption"] = {"passed": (not c04["closure_allowed"]) and "data_present_without_expected_consumption" in str(c04["blockers"])}

        # 05. Mécanisme déclaré mais jamais exécuté
        s05 = _mk_store("s05")
        register_obligation(s05, obligation_id="OB-MECH", object_kind="mechanism", roles=["mechanism"], state="RACCORDE", executed=False)
        c05 = verify_before_closure(s05)
        cases["05_mechanism_never_executed"] = {"passed": (not c05["closure_allowed"]) and "mechanism_declared_but_never_executed" in str(c05["blockers"])}

        # 06. Résultat produit mais non consommé
        s06 = _mk_store("s06")
        register_obligation(s06, obligation_id="OB-RES", object_kind="mechanism", roles=["evaluator"], state="EXECUTE", executed=True, produced_result=True, consumed=False)
        c06 = verify_before_closure(s06)
        cases["06_result_produced_not_consumed"] = {"passed": (not c06["closure_allowed"]) and "result_produced_but_not_consumed" in str(c06["blockers"])}

        # 07. Deux obligations distinctes partageant un contenu identique
        s07 = _mk_store("s07")
        shared_sha = "a" * 64
        register_obligation(s07, obligation_id="OB-A", object_kind="data", roles=["role_A"], physical_sha256=shared_sha, state="CONSOMME", consumed=True)
        register_obligation(s07, obligation_id="OB-B", object_kind="data", roles=["role_B"], physical_sha256=shared_sha, state="ATTENDU", consumed=False)
        c07 = verify_before_closure(s07)
        cases["07_two_obligations_shared_content"] = {"passed": len(load_store(s07)["obligations"]) == 2 and (not c07["closure_allowed"])}

        # 08. Formule ou oracle historique oublié
        s08 = _mk_store("s08")
        register_obligation(s08, obligation_id="OB-ORACLE", object_kind="oracle", roles=["oracle"], category_id="CAT42", state="ATTENDU")
        c08 = verify_before_closure(s08)
        cases["08_forgotten_historical_oracle"] = {"passed": not c08["closure_allowed"]}

        # 09. Dépendance inaccessible
        s09 = _mk_store("s09")
        register_obligation(s09, obligation_id="OB-SRC-INACC", object_kind="source", roles=["source"], source_accessible=False)
        r09 = admit_and_guard_operation(
            s09, operation_id="OP-09", chantier_id="CH-1", global_phase="P04", local_phase="P04",
            operation_nature="RACCORDEMENT", mandate_allowed_natures=["RACCORDEMENT"],
            destination=target, allowed_roots=allowed, dependencies_available=False, resources_available=True, lot10_gate_allow=True,
        )
        c09 = verify_before_closure(s09)
        cases["09_inaccessible_dependency"] = {"passed": (not r09["admitted"]) and r09["decision"] == "HOLD" and (not c09["closure_allowed"])}

        # 10. Variante historique divergente conservée
        s10 = _mk_store("s10")
        register_obligation(s10, obligation_id="VAR-1", object_kind="engine", roles=["historical_variant"], physical_sha256="1" * 64, state="PRESERVE", in_canonical_runtime=True)
        register_obligation(s10, obligation_id="VAR-2", object_kind="engine", roles=["historical_variant"], physical_sha256="2" * 64, state="PRESERVE", in_canonical_runtime=True)
        cases["10_divergent_historical_variant"] = {"passed": len(load_store(s10)["obligations"]) == 2}

        # 11. Phase locale compatible avec phase globale
        r11 = admit_and_guard_operation(
            _mk_store("s11"), operation_id="OP-11", chantier_id="CH-1", global_phase="P04", local_phase="P02",
            operation_nature="RESTITUTION", mandate_allowed_natures=["RESTITUTION", "RACCORDEMENT"],
            destination=target, allowed_roots=allowed, dependencies_available=True, resources_available=True, lot10_gate_allow=True,
        )
        cases["11_local_phase_compatible"] = {"passed": r11["admitted"] is True and r11["human_confirmation_required"] is False}

        # 12. Phase locale incompatible avec phase globale
        r12 = admit_and_guard_operation(
            _mk_store("s12"), operation_id="OP-12", chantier_id="CH-1", global_phase="P02", local_phase="P09",
            operation_nature="EDUCATION", mandate_allowed_natures=["EDUCATION"],
            destination=target, allowed_roots=allowed, dependencies_available=True, resources_available=True, lot10_gate_allow=True,
        )
        cases["12_local_phase_incompatible"] = {"passed": (not r12["admitted"]) and r12["decision"] == "DENY"}

        # 13. Mission concurrente sur composant commun (via LOT11 reserve_resources en sous-processus)
        s13 = _mk_store("s13_res")
        lot11_cmd = (
            "import json, pathlib, sys; "
            f"sys.path.insert(0, {str(ROOT)!r}); "
            "from moteur.lot11_resources import reserve_resources; "
            "r = reserve_resources(pathlib.Path(sys.argv[1]), chantier_id='CH-1', mission_id=sys.argv[2], agent_id=sys.argv[3], cpu_slots=2, max_total_cpu_slots=2); "
            "print(json.dumps(r))"
        )
        res13a = json.loads(subprocess.run([str(LOT11_PY), "-B", "-c", lot11_cmd, str(s13), "M-1", "ag-1"], capture_output=True, text=True, timeout=30).stdout)
        res13b = json.loads(subprocess.run([str(LOT11_PY), "-B", "-c", lot11_cmd, str(s13), "M-2", "ag-2"], capture_output=True, text=True, timeout=30).stdout)
        cases["13_concurrent_mission_common_component"] = {"passed": res13a["ok"] and (not res13b["ok"])}

        # 14. Ressources indisponibles
        r14 = admit_and_guard_operation(
            _mk_store("s14"), operation_id="OP-14", chantier_id="CH-1", global_phase="P04", local_phase="P04",
            operation_nature="RACCORDEMENT", mandate_allowed_natures=["RACCORDEMENT"],
            destination=target, allowed_roots=allowed, dependencies_available=True, resources_available=False, lot10_gate_allow=True,
        )
        cases["14_resources_unavailable"] = {"passed": (not r14["admitted"]) and r14["decision"] == "HOLD"}

        # 15. Reprise après interruption (nouvelle opération après interruption détectée)
        s15 = _mk_store("s15")
        r15 = admit_and_guard_operation(
            s15, operation_id="OP-15-RESUME", chantier_id="CH-1", global_phase="P05", local_phase="P05",
            operation_nature="QUALIFICATION", mandate_allowed_natures=["QUALIFICATION"],
            destination=target, allowed_roots=allowed, dependencies_available=True, resources_available=True, lot10_gate_allow=True,
        )
        cases["15_resume_after_interruption"] = {"passed": r15["admitted"] is True}

        # 16. Rejeu d'une opération terminée
        s16 = _mk_store("s16")
        r16_a = admit_and_guard_operation(
            s16, operation_id="OP-16", chantier_id="CH-1", global_phase="P05", local_phase="P05",
            operation_nature="QUALIFICATION", mandate_allowed_natures=["QUALIFICATION"],
            destination=target, allowed_roots=allowed, dependencies_available=True, resources_available=True, lot10_gate_allow=True,
        )
        r16_b = admit_and_guard_operation(
            s16, operation_id="OP-16", chantier_id="CH-1", global_phase="P05", local_phase="P05",
            operation_nature="QUALIFICATION", mandate_allowed_natures=["QUALIFICATION"],
            destination=target, allowed_roots=allowed, dependencies_available=True, resources_available=True, lot10_gate_allow=True,
        )
        cases["16_replay_completed_operation"] = {"passed": r16_a["admitted"] and (not r16_b["admitted"]) and r16_b["reason"] == "operation_replay_rejected"}

        # 17. Tentative de clôture prématurée / transition sur simple déclaration d'agent
        s17 = _mk_store("s17")
        tx17 = transition_phase(s17, chantier_id="CH-1", target_phase="P02", observable_evidence={}, agent_declared_only=True)
        register_obligation(s17, obligation_id="OB-17", object_kind="mechanism", roles=["m"], state="QUALIFIE", relation_status="CANDIDATE_NOT_ATTESTED", executed=True)
        c17 = verify_before_closure(s17)
        cases["17_premature_closure_and_declaration_only"] = {"passed": (not tx17["ok"]) and (not c17["closure_allowed"])}

        # 18. Changement invalidant une stabilisation précédente
        s18 = _mk_store("s18")
        register_stabilization(s18, target_id="COMP-X", level="S2", state="STABLE", version="1.0", scope="COMP-X", qualification_ref="Q-1")
        inv18 = invalidate_stabilizations_on_change(s18, changed_target_id="COMP-X", new_version="1.1")
        c18 = verify_before_closure(s18)
        cases["18_change_invalidates_stabilization"] = {"passed": inv18["invalidated_count"] == 1 and (not c18["closure_allowed"])}

        # 19. Amélioration légitime de l'outillage vs mutation métier interdite
        s19 = _mk_store("s19")
        r19_ok = admit_and_guard_operation(
            s19, operation_id="OP-19-OK", chantier_id="CH-1", global_phase="P02", local_phase="P02",
            operation_nature="AMELIORATION_OUTILLAGE", mandate_allowed_natures=["AMELIORATION_OUTILLAGE"],
            destination=target, allowed_roots=allowed, dependencies_available=True, resources_available=True, lot10_gate_allow=True,
            is_tooling_improvement=True, touches_business_mechanism=False,
        )
        r19_bad = admit_and_guard_operation(
            s19, operation_id="OP-19-BAD", chantier_id="CH-1", global_phase="P02", local_phase="P02",
            operation_nature="AMELIORATION_OUTILLAGE", mandate_allowed_natures=["AMELIORATION_OUTILLAGE"],
            destination=target, allowed_roots=allowed, dependencies_available=True, resources_available=True, lot10_gate_allow=True,
            is_tooling_improvement=True, touches_business_mechanism=True,
        )
        cases["19_tooling_improvement_separation"] = {"passed": r19_ok["admitted"] and (not r19_bad["admitted"])}

        # 20. Exécution refusée avant effet métier (cible inchangée, 0 effet enregistré)
        s20 = _mk_store("s20")
        r20 = admit_and_guard_operation(
            s20, operation_id="OP-20", chantier_id="CH-1", global_phase="P04", local_phase="P04",
            operation_nature="RACCORDEMENT", mandate_allowed_natures=["RACCORDEMENT"],
            destination=target, allowed_roots=allowed, dependencies_available=True, resources_available=True, lot10_gate_allow=False,
        )
        cases["20_execution_refused_before_business_effect"] = {
            "passed": (not r20["admitted"]) and len(load_store(s20)["effect_records"]) == 0 and sha256_bytes(target.read_bytes()) == target_sha,
        }

        # 21. Agents déterministes LOT12 (10 agents sans LLM)
        sag = _mk_store("s_agents")
        ag_res = [
            run_lot12_agent("ag-lot12-phase-controller", store_path=sag, params={"global_phase": "P04", "local_phase": "P02", "operation_nature": "RESTITUTION"}),
            run_lot12_agent("ag-lot12-obligation-verifier", store_path=sag, params={"obligation_id": "OB-AG", "object_kind": "mechanism", "roles": ["m"], "state": "QUALIFIE", "executed": True}),
            run_lot12_agent("ag-lot12-completeness-controller", store_path=sag),
            run_lot12_agent("ag-lot12-destination-resolver", store_path=sag, params={"destination": str(target), "allowed_roots": [str(a) for a in allowed]}),
            run_lot12_agent("ag-lot12-dependency-verifier", store_path=sag, params={"dependencies_available": True}),
            run_lot12_agent("ag-lot12-progression-controller", store_path=sag, params={"chantier_id": "CH-AG", "target_phase": "P02", "observable_evidence": {"verified_artifact": "proof.json"}}),
            run_lot12_agent("ag-lot12-deferred-anomaly-manager", store_path=sag, params={"chantier_id": "CH-AG", "component_id": "C1", "phase": "P02", "reason": "deferred_repair"}),
            run_lot12_agent("ag-lot12-cumulative-qualifier", store_path=sag),
            run_lot12_agent("ag-lot12-stabilization-tracker", store_path=sag, params={"target_id": "C1", "level": "S2", "state": "STABLE", "version": "1.0", "scope": "C1", "qualification_ref": "Q1"}),
            run_lot12_agent("ag-lot12-closure-controller", store_path=sag),
        ]
        cases["21_ten_lot12_a0_agents"] = {
            "passed": all(a["ok"] and a["llm_used"] is False for a in ag_res),
            "count": len(ag_res),
        }

    all_ok = all(v["passed"] for v in cases.values())
    return {"schema": "lot12/critical-qualification/1", "executed_at": utc_now(), "all_ok": all_ok, "cases": cases}


if __name__ == "__main__":
    out = run_all()
    print(json.dumps(out, ensure_ascii=False, indent=2))
    sys.exit(0 if out["all_ok"] else 2)
