"""Qualification LOT13 : mission patrimoniale 18 étapes (0 LLM) + 12 missions négatives et reprise."""
from __future__ import annotations

import json
import pathlib
import sys
import tempfile
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptateurs.lot_bridges import check_declared_dependencies, prepare_lot08_ter_context, resolve_workspace_root, run_cli_bridge
from agents.unified_agents import run_unified_agent
from moteur.canonical_runtime import run_end_to_end_heritage_mission
from moteur.execution_boundary import invoke_mission_execute
from moteur.lot11_resources import bind_process, detect_interruptions_and_prepare_recovery, reserve_resources
from moteur.lot12_guard import admit_and_guard_operation, verify_before_closure
from moteur.lot12_obligations import register_obligation
from moteur.pre_execution_gate import evaluate_pre_execution_gate
from moteur.storage import sha256_bytes, utc_now


def run_negative_and_recovery_missions() -> dict[str, Any]:
    cases: dict[str, Any] = {}
    with tempfile.TemporaryDirectory() as td:
        td_p = pathlib.Path(td)
        safe = td_p / "safe"
        outside = td_p / "outside"
        safe.mkdir(parents=True, exist_ok=True)
        outside.mkdir(parents=True, exist_ok=True)
        f_safe = safe / "safe.txt"
        f_out = outside / "out.txt"
        f_safe.write_text("SAFE\n", encoding="utf-8")
        f_out.write_text("OUT\n", encoding="utf-8")
        out_sha = sha256_bytes(f_out.read_bytes())

        def _st(name: str) -> pathlib.Path:
            return td_p / f"{name}.json"

        # 1. Mission hors périmètre
        r1 = admit_and_guard_operation(_st("n1"), operation_id="N1", chantier_id="CH-N", global_phase="P04", local_phase="P04", operation_nature="RACCORDEMENT", mandate_allowed_natures=["RACCORDEMENT"], destination=f_out, allowed_roots=[safe], dependencies_available=True, resources_available=True, lot10_gate_allow=True)
        cases["01_out_of_scope"] = {"passed": (not r1["admitted"]) and sha256_bytes(f_out.read_bytes()) == out_sha}

        # 2. Opération incompatible avec sa phase
        r2 = admit_and_guard_operation(_st("n2"), operation_id="N2", chantier_id="CH-N", global_phase="P03", local_phase="P03", operation_nature="EDUCATION", mandate_allowed_natures=["EDUCATION"], destination=f_safe, allowed_roots=[safe], dependencies_available=True, resources_available=True, lot10_gate_allow=True)
        cases["02_phase_incompatible"] = {"passed": not r2["admitted"]}

        # 3. Capacité indisponible
        g3 = evaluate_pre_execution_gate(agent_resolved=True, capability_registered=False, capability_resolved=False, mission_valid=True, scope_compliant=True, authority_valid=True, context_authorized=True, dependencies_available=True, pre_ok=True, pre_decision="ALLOW")
        cases["03_capability_unavailable"] = {"passed": not g3["gate_allow"]}

        # 4. Obligation patrimoniale manquante
        s4 = _st("n4")
        register_obligation(s4, obligation_id="OB-MISS", object_kind="data", roles=["corpus"], state="MANQUANT")
        cases["04_missing_obligation"] = {"passed": not verify_before_closure(s4)["closure_allowed"]}

        # 5. Refus d'autorité
        r5 = admit_and_guard_operation(_st("n5"), operation_id="N5", chantier_id="CH-N", global_phase="P04", local_phase="P04", operation_nature="RACCORDEMENT", mandate_allowed_natures=["RACCORDEMENT"], destination=f_safe, allowed_roots=[safe], dependencies_available=True, resources_available=True, lot10_gate_allow=False)
        cases["05_authority_denied"] = {"passed": (not r5["admitted"]) and r5["decision"] == "DENY"}

        # 6. Tentative concurrente
        s6 = _st("n6")
        a6 = reserve_resources(s6, chantier_id="CH-N", mission_id="M6A", agent_id="ag", cpu_slots=2, max_total_cpu_slots=2)
        b6 = reserve_resources(s6, chantier_id="CH-N", mission_id="M6B", agent_id="ag", cpu_slots=2, max_total_cpu_slots=2)
        cases["06_concurrent_attempt"] = {"passed": a6["ok"] and (not b6["ok"])}

        # 7. Rejeu d'opération
        s7 = _st("n7")
        r7a = admit_and_guard_operation(s7, operation_id="N7", chantier_id="CH-N", global_phase="P04", local_phase="P04", operation_nature="RACCORDEMENT", mandate_allowed_natures=["RACCORDEMENT"], destination=f_safe, allowed_roots=[safe], dependencies_available=True, resources_available=True, lot10_gate_allow=True)
        r7b = admit_and_guard_operation(s7, operation_id="N7", chantier_id="CH-N", global_phase="P04", local_phase="P04", operation_nature="RACCORDEMENT", mandate_allowed_natures=["RACCORDEMENT"], destination=f_safe, allowed_roots=[safe], dependencies_available=True, resources_available=True, lot10_gate_allow=True)
        cases["07_operation_replay"] = {"passed": r7a["admitted"] and (not r7b["admitted"])}

        # 8. Interruption réelle et reprise
        s8 = _st("n8")
        res8 = reserve_resources(s8, chantier_id="CH-N", mission_id="M8", agent_id="ag")
        bind_process(s8, pid=999999, mission_id="M8", agent_id="ag", chantier_id="CH-N", reservation_id=res8["reservation"]["reservation_id"])
        rec8 = detect_interruptions_and_prepare_recovery(s8)
        r8_resume = admit_and_guard_operation(s8, operation_id="N8-RESUME", chantier_id="CH-N", global_phase="P04", local_phase="P04", operation_nature="RACCORDEMENT", mandate_allowed_natures=["RACCORDEMENT"], destination=f_safe, allowed_roots=[safe], dependencies_available=True, resources_available=True, lot10_gate_allow=True)
        cases["08_interruption_and_resume"] = {"passed": rec8["interrupted_count"] == 1 and r8_resume["admitted"]}

        # 9. Receipt absent (vérifié via frontière/test_lot10_quater_def06r)
        import tests.test_lot10_quater_def06r as def06r
        rec_abs = def06r._test_receipt_absent_recovery()
        cases["09_receipt_absent"] = {"passed": rec_abs["passed"]}

        # 10. Clôture prématurée
        s10 = _st("n10")
        register_obligation(s10, obligation_id="OB-10", object_kind="mechanism", roles=["m"], state="RACCORDE", executed=False)
        cases["10_premature_closure"] = {"passed": not verify_before_closure(s10)["closure_allowed"]}

        # 11. Fuite de contexte entre agents (LOT08_TER bundle d'agent A rejeté pour agent B)
        l08_s = td_p / "l08_leak.json"
        ctx = prepare_lot08_ter_context(l08_s, chantier="CH-LEAK", mission="M-LEAK", agent_id="agent-A", task="Private task", units=[{"unit_id": "U-L", "type": "INSTRUCTION", "content": "Secret A"}])
        g11 = evaluate_pre_execution_gate(
            agent_resolved=True, capability_registered=True, capability_resolved=True,
            required_capabilities=["CAP-LOT10-POLICY-EVAL"], resolved_capabilities=["CAP-LOT10-POLICY-EVAL"],
            missing_capabilities=[], mission_valid=True, scope_compliant=True, authority_valid=True,
            context_authorized=True, dependencies_available=True, pre_ok=True, pre_decision="ALLOW",
            binding={"agent_id": "agent-B", "mission_id": "M-LEAK", "authorization_id": "A", "operation_id": "OP-LEAK", "operation": "lecture_fichier", "resource_path": str(f_safe.resolve()), "required_capabilities": ["CAP-LOT10-POLICY-EVAL"], "context_bundle_id": ctx["bundle_id"], "pre_event_id": "EVT-1"},
        )
        b11 = invoke_mission_execute(
            gate_verdict=g11, bridge_fn=run_cli_bridge, lot09_store=_st("l09_leak"), lot10_store=_st("l10_leak"),
            mission_id="M-LEAK", agent_id="agent-B", authorization_id="A", operation_id="OP-LEAK",
            nonce="NONCE-LEAK", operation="lecture_fichier", resource_path=str(f_safe.resolve()),
            required_capabilities=["CAP-LOT10-POLICY-EVAL"], context_bundle_id=str(ctx["bundle_id"]),
            context_store=l08_s, pre_event_id="EVT-1", worker_id="wk-b", workspace_root=resolve_workspace_root(),
        )
        cases["11_context_leak_blocked"] = {"passed": not b11["ok"], "reason": b11.get("reason")}

        # 12. Dépendance externe indisponible + mission indépendante non bloquée
        empty_ws = td_p / "empty_ws"
        empty_ws.mkdir()
        deps_bad = check_declared_dependencies(empty_ws)
        r12_blocked = admit_and_guard_operation(_st("n12"), operation_id="N12-BLK", chantier_id="CH-BLK", global_phase="P04", local_phase="P04", operation_nature="RACCORDEMENT", mandate_allowed_natures=["RACCORDEMENT"], destination=f_safe, allowed_roots=[safe], dependencies_available=deps_bad["ok"], resources_available=True, lot10_gate_allow=True)
        r12_indep = admit_and_guard_operation(_st("n12"), operation_id="N12-OK", chantier_id="CH-INDEP", global_phase="P04", local_phase="P04", operation_nature="RACCORDEMENT", mandate_allowed_natures=["RACCORDEMENT"], destination=f_safe, allowed_roots=[safe], dependencies_available=True, resources_available=True, lot10_gate_allow=True)
        cases["12_external_dep_unavail_independent_unblocked"] = {"passed": (not r12_blocked["admitted"]) and r12_indep["admitted"]}

    return {"schema": "lot13/negative-and-recovery/1", "executed_at": utc_now(), "all_passed": all(v["passed"] for v in cases.values()), "cases": cases}


def run_all() -> dict[str, Any]:
    e2e = run_end_to_end_heritage_mission()
    neg = run_negative_and_recovery_missions()
    ag_check = run_unified_agent("ag-lot11-capability-detector", store_path=ROOT / "preuves" / "tmp_ag.json")
    return {
        "schema": "lot13/canonical-qualification/1",
        "executed_at": utc_now(),
        "all_ok": bool(e2e["all_passed"] and neg["all_passed"] and ag_check["ok"]),
        "e2e_heritage_mission": e2e,
        "negative_and_recovery": neg,
        "unified_agent_smoke": ag_check,
    }


if __name__ == "__main__":
    out = run_all()
    print(json.dumps(out, ensure_ascii=False, indent=2))
    sys.exit(0 if out["all_ok"] else 2)
