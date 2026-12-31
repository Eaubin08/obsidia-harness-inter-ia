"""Suite cumulative LOT16-LOT26 + auto-exploitation A0 sans LLM pour run_prequalification.py."""
from __future__ import annotations

import pathlib
import tempfile
import unittest
from typing import Any

from moteur.lot16_superpowers import advance_plan_step, create_plan_state, resume_plan_state, verify_completion_evidence
from moteur.lot17_ponytail import find_existing_capability, verify_behavior_preserved
from moteur.lot21_coordination import complete_and_handoff_task, dispatch_coordinated_task, register_environment_agent
from moteur.lot22_quota_router import select_execution_tier
from moteur.lot25_monitoring import evaluate_mission_health, record_heartbeat
from tests.test_lot16_superpowers import Lot16SuperpowersTests
from tests.test_lot17_ponytail import Lot17PonytailTests
from tests.test_lot18_19_20 import Lot18To20Tests
from tests.test_lot21_to_25 import Lot21To25Tests
from tests.test_lot26_global_freeze import Lot26FreezeTests


def run_lot16_to_26_suite() -> dict[str, Any]:
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for cls in (Lot16SuperpowersTests, Lot17PonytailTests, Lot18To20Tests, Lot21To25Tests, Lot26FreezeTests):
        suite.addTests(loader.loadTestsFromTestCase(cls))
    result = unittest.TestResult()
    suite.run(result)
    return {
        "schema": "lot16_26/cumulative-suite/1",
        "tests_run": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "all_ok": result.testsRun > 0 and len(result.failures) == 0 and len(result.errors) == 0,
        "llm_calls": 0,
    }


def run_a0_self_exploitation_chain() -> dict[str, Any]:
    """Démontre l'auto-exploitation déterministe A0 (0 appel LLM) de bout en bout."""
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        reuse = find_existing_capability("Need snapshot AST", registry=[{"name": "build_runtime_snapshot", "owner": "obsidia_tooling", "tags": ["snapshot", "ast"]}])
        tier = select_execution_tier(deterministic_available=True, native_specialized_available=True, local_model_available=False, remaining_quota_pct=None)
        plan_p = root / "plan.json"
        create_plan_state(plan_p, plan_id="AUTO-01", goal="A0 self exploitation", steps=["step1", "step2"])
        advance_plan_step(plan_p, step_index=0, evidence={"cmd": "a0", "exit_code": 0})
        resumed = resume_plan_state(plan_p)

        coord_p = root / "coord.json"
        register_environment_agent(coord_p, agent_id="a0-1", environment="a0-deterministic", family="A0", session_id="S-AUTO", machine_id="M-AUTO", workspace_scope="lab")
        d1 = dispatch_coordinated_task(coord_p, task_id="T-AUTO", agent_id="a0-1", mission_id="M-AUTO", workspace_scope="lab", context_digest="h1")
        d2 = dispatch_coordinated_task(coord_p, task_id="T-AUTO", agent_id="a0-1", mission_id="M-AUTO", workspace_scope="lab", context_digest="h1")
        complete_and_handoff_task(coord_p, task_id="T-AUTO", output_artifact={"status": "OK"})

        mon_p = root / "mon.json"
        record_heartbeat(mon_p, mission_id="M-AUTO", state="RUNNING", progress_pct=100.0, pid_alive=True)
        health = evaluate_mission_health(mon_p, mission_id="M-AUTO")

        beh = verify_behavior_preserved(before_outputs=[1, 2], after_outputs=[1, 2])
        comp = verify_completion_evidence(command="a0-chain", exit_code=0, passed_count=1, failed_count=0)

        all_ok = (
            reuse["reuse_found"]
            and tier["tier"] == "deterministic_a0"
            and resumed["remaining_count"] == 1
            and d1["dispatched"] is True
            and d2["dispatched"] is False
            and health["health"] == "ALIVE"
            and beh["preserved"] is True
            and comp["passed"] is True
        )
        return {
            "schema": "lot16_26/a0-self-exploitation/1",
            "all_ok": all_ok,
            "llm_calls": 0,
            "double_exec_prevented": not d2["dispatched"],
            "tier": tier["tier"],
            "health": health["health"],
        }
