import pathlib
import tempfile
import time
import unittest

from moteur.lot21_coordination import (
    complete_and_handoff_task,
    dispatch_coordinated_task,
    register_environment_agent,
    resume_coordinated_tasks,
)
from moteur.lot22_quota_router import select_execution_tier
from moteur.lot23_machine_sync import build_safe_sync_manifest, declare_machine_profile, detect_config_drift
from moteur.lot24_rust_contract import REQUIRED_SECTIONS, build_rust_ui_snapshot
from moteur.lot25_monitoring import build_github_notification_payload, evaluate_mission_health, observe_disk_usage, record_heartbeat


class Lot21To25Tests(unittest.TestCase):
    def test_lot21_coordination_and_anti_double_exec(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = pathlib.Path(tmp) / "coord.json"
            register_environment_agent(store, agent_id="codex-1", environment="codex", family="A0", session_id="S1", machine_id="M1", workspace_scope="ws-a")
            d1 = dispatch_coordinated_task(store, task_id="T1", agent_id="codex-1", mission_id="M1", workspace_scope="ws-a", context_digest="abc")
            self.assertTrue(d1["dispatched"])
            d2 = dispatch_coordinated_task(store, task_id="T1", agent_id="codex-1", mission_id="M1", workspace_scope="ws-a", context_digest="abc")
            self.assertFalse(d2["dispatched"])
            self.assertEqual(d2["reason"], "duplicate_execution_prevented")
            self.assertEqual(len(resume_coordinated_tasks(store)), 1)
            complete_and_handoff_task(store, task_id="T1", output_artifact={"ok": True})
            self.assertEqual(len(resume_coordinated_tasks(store)), 0)

    def test_lot22_quota_ladder_and_8pct_reserve(self) -> None:
        t0 = select_execution_tier(deterministic_available=True, native_specialized_available=True, local_model_available=True, remaining_quota_pct=5.0)
        self.assertEqual(t0["tier"], "deterministic_a0")
        self.assertTrue(t0["allowed"])
        hold = select_execution_tier(deterministic_available=False, native_specialized_available=False, local_model_available=False, remaining_quota_pct=7.5)
        self.assertFalse(hold["allowed"])
        self.assertEqual(hold["decision"], "HOLD_RESERVE_8PCT")
        unk = select_execution_tier(deterministic_available=False, native_specialized_available=False, local_model_available=False, remaining_quota_pct=None)
        self.assertEqual(unk["quota_status"], "UNKNOWN")
        self.assertFalse(unk["allowed"])
        self.assertEqual(unk["decision"], "HOLD_UNKNOWN_TELEMETRY")
        unk_override = select_execution_tier(
            deterministic_available=False,
            native_specialized_available=False,
            local_model_available=False,
            remaining_quota_pct=None,
            cloud_policy="ALLOW_WITH_AUTHORITY",
            cloud_authority_override=True,
        )
        self.assertTrue(unk_override["allowed"])

    def test_lot23_dynamic_machine_and_safe_sync(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "cfg.json").write_text('{"a":1}', encoding="utf-8")
            (root / "secret_token.json").write_text('{"tok":"x"}', encoding="utf-8")
            prof = declare_machine_profile(runtime_root=root)
            self.assertEqual(len(prof["machine_id"]), 16)
            man = build_safe_sync_manifest(root)
            self.assertIn("cfg.json", man["entries"])
            self.assertIn("secret_token.json", man["excluded_sensitive"])
            drift = detect_config_drift(baseline=man["entries"], current={"cfg.json": "changed"})
            self.assertTrue(drift["drifted"])

    def test_lot24_rust_contract(self) -> None:
        snap = build_rust_ui_snapshot({"missions": [{"id": "M1"}], "incidents": []})
        self.assertTrue(snap["read_only"])
        for sec in REQUIRED_SECTIONS:
            self.assertIn(sec, snap)

    def test_lot25_monitoring_stale_vs_confirmed_stop(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            store = pathlib.Path(tmp) / "mon.json"
            record_heartbeat(store, mission_id="M1", state="RUNNING", progress_pct=50.0, pid_alive=True)
            stale = evaluate_mission_health(store, mission_id="M1", stale_after_seconds=10.0, now_epoch=time.time() + 100.0)
            self.assertEqual(stale["health"], "STALE_SIGNAL_UNCONFIRMED")
            record_heartbeat(store, mission_id="M2", state="STOPPED", progress_pct=50.0, pid_alive=False)
            stopped = evaluate_mission_health(store, mission_id="M2")
            self.assertEqual(stopped["health"], "CONFIRMED_STOPPED")
            self.assertGreater(observe_disk_usage(pathlib.Path(tmp))["total_bytes"], 0)
            notif = build_github_notification_payload(mission_id="M1", status="PASS", summary="ok", workflow="ci.yml")
            self.assertEqual(notif["workflow"], "ci.yml")
