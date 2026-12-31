import pathlib
import tempfile
import unittest

from moteur.lot16_superpowers import (
    SKILL_WORKFLOW_CONTRACT,
    advance_plan_step,
    create_plan_state,
    plan_worktree_isolation,
    resume_plan_state,
    validate_debugging_record,
    verify_completion_evidence,
    verify_tdd_cycle,
)


class Lot16SuperpowersTests(unittest.TestCase):
    def test_all_15_skills_mapped_deterministically(self) -> None:
        self.assertEqual(len(SKILL_WORKFLOW_CONTRACT), 15)
        self.assertTrue(all(v["requires_llm"] is False for v in SKILL_WORKFLOW_CONTRACT.values()))

    def test_tdd_red_green_and_negative(self) -> None:
        ok = verify_tdd_cycle(
            red_exit_code=1,
            green_exit_code=0,
            red_command="pytest -q",
            green_command="pytest -q",
            red_observed_output="FAILED 1",
            green_observed_output="1 passed",
        )
        self.assertTrue(ok["passed"])
        self.assertEqual(ok["evidence_mode"], "OBSERVED_EXECUTION")
        decl_only = verify_tdd_cycle(red_exit_code=1, green_exit_code=0, red_command="pytest -q", green_command="pytest -q")
        self.assertFalse(decl_only["passed"])
        self.assertEqual(decl_only["evidence_mode"], "DECLARATION_ONLY_OR_INCOMPLETE")
        bad = verify_tdd_cycle(
            red_exit_code=0,
            green_exit_code=0,
            red_command="pytest -q",
            green_command="pytest -q",
            red_observed_output="1 passed",
            green_observed_output="1 passed",
        )
        self.assertFalse(bad["passed"])

    def test_debugging_and_completion_gates(self) -> None:
        dbg_bad = validate_debugging_record({"reproduction_cmd": "pytest", "root_cause": "x"})
        self.assertFalse(dbg_bad["passed"])
        dbg_ok = validate_debugging_record({
            "reproduction_cmd": "pytest",
            "root_cause": "null ptr",
            "single_hypothesis": "guard None",
            "verification_exit_code": 0,
        })
        self.assertTrue(dbg_ok["passed"])
        self.assertFalse(verify_completion_evidence(command="pytest", exit_code=0, passed_count=5, failed_count=1)["passed"])
        self.assertTrue(verify_completion_evidence(command="pytest", exit_code=0, passed_count=5, failed_count=0)["passed"])

    def test_plan_persistence_resume_and_worktree(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "plan.json"
            create_plan_state(p, plan_id="P1", goal="Test", steps=["step A", "step B"])
            advance_plan_step(p, step_index=0, evidence={"cmd": "ok", "exit_code": 0})
            res = resume_plan_state(p)
            self.assertFalse(res["completed"])
            self.assertEqual(res["next_step"]["title"], "step B")
            wt = plan_worktree_isolation(repo_root=pathlib.Path(tmp), branch_name="feat/x")
            self.assertIn(".worktrees", wt["worktree_path"])
