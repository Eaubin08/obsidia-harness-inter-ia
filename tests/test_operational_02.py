import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import unittest

from moteur.campaign_ledger import run_timed_campaign
from moteur.cli_probe import classify_failure, probe_cli
from moteur.consumption_probe import ConsumptionProbe
from moteur.push_guard import ZERO_SHA, evaluate_ref_update, hook_main, run_lab_guard_qualification

ROOT = pathlib.Path(__file__).resolve().parents[1]

_ENGINE_SCRIPT = r'''
import pathlib, sys, time
sys.path.insert(0, sys.argv[1])
from moteur.campaign_ledger import run_timed_campaign
def m(name):
    def f(ctx):
        (ctx["scratch"] / (name + ".txt")).write_text("x")
        return {"ok": True}
    return f
run_timed_campaign(camp_dir=pathlib.Path(sys.argv[2]), duration_seconds=float(sys.argv[3]), tick_seconds=1.0,
                   max_disk_bytes=10_000_000, missions=[("a", m("a")), ("b", m("b")), ("c", m("c"))], missions_per_cycle=2, progress=None)
'''


class Operational02Tests(unittest.TestCase):
    def test_push_guard_policy_pure(self) -> None:
        deny_main = evaluate_ref_update(local_ref="refs/heads/x", local_sha="a" * 40, remote_ref="refs/heads/main", remote_sha=ZERO_SHA, fast_forward=None)
        self.assertEqual(deny_main["decision"], "DENY")
        deny_unverifiable = evaluate_ref_update(local_ref="r", local_sha="a" * 40, remote_ref="refs/heads/dev", remote_sha="b" * 40, fast_forward=None)
        self.assertIn("non_fast_forward_or_unverifiable", deny_unverifiable["reasons"])
        deny_tag = evaluate_ref_update(local_ref="r", local_sha="a" * 40, remote_ref="refs/tags/v1", remote_sha="b" * 40, fast_forward=True)
        self.assertIn("tag_overwrite", deny_tag["reasons"])
        allow = evaluate_ref_update(local_ref="r", local_sha="a" * 40, remote_ref="refs/heads/dev", remote_sha="b" * 40, fast_forward=True)
        self.assertEqual(allow["decision"], "ALLOW")
        self.assertEqual(hook_main(["malformed"]), 1)

    def test_push_guard_real_git_lab(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            r = run_lab_guard_qualification(pathlib.Path(tmp) / "g")
            self.assertTrue(r["ok"], [c for c in r["cases"] if not c["passed"]])
            self.assertEqual(r["denied_cases_passed"], r["denied_cases_total"])
            self.assertTrue(r["control_without_hook_force_push_succeeds"])
            self.assertTrue(r["UNCOVERED_BYPASS_no_verify"]["push_succeeded"])  # limite conservée, non masquée

    def test_failure_classifier(self) -> None:
        self.assertEqual(classify_failure("RuntimeError: Could not determine home directory.", ""), "ENV_HOME_RESOLUTION")
        self.assertEqual(classify_failure("AssertionError: assert '/tmp/x' in 'y'", ""), "WINDOWS_PATH_SEPARATOR_ASSERTION")
        self.assertEqual(classify_failure("boom", ""), "UNCLASSIFIED")
        self.assertFalse(probe_cli(["definitely-not-a-cli-xyz"])["detected"])

    def test_campaign_disk_budget_enforced(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            def big(ctx):
                (ctx["scratch"] / "big.bin").write_bytes(b"0" * 200_000)
                return {"ok": True}
            st = run_timed_campaign(camp_dir=pathlib.Path(tmp) / "c", duration_seconds=30, tick_seconds=0.1, max_disk_bytes=50_000, missions=[("big", big)], progress=None)
            self.assertEqual(st["status"], "DISK_BUDGET_EXCEEDED")

    def test_campaign_kill_resume_no_duplicate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            camp = pathlib.Path(tmp) / "c"
            script = pathlib.Path(tmp) / "eng.py"
            script.write_text(_ENGINE_SCRIPT, encoding="utf-8")
            p = subprocess.Popen([sys.executable, str(script), str(ROOT), str(camp), "10"])
            time.sleep(4)
            p.kill()
            p.wait()
            st1 = json.loads((camp / "campaign_state.json").read_text(encoding="utf-8"))
            self.assertEqual(st1["status"], "RUNNING")
            subprocess.run([sys.executable, str(script), str(ROOT), str(camp), "10"], timeout=60, check=True)
            st2 = json.loads((camp / "campaign_state.json").read_text(encoding="utf-8"))
            self.assertEqual(st2["status"], "COMPLETED")
            self.assertEqual(st2["interruptions"], 1)
            pairs = [(json.loads(l)["cycle"], json.loads(l)["mission"]) for l in (camp / "ledger.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(pairs), len(set(pairs)))
            cycles = sorted({c for c, _ in pairs})
            self.assertEqual(cycles, list(range(1, len(cycles) + 1)))

    def test_consumption_probe_edges(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp) / "pk"
            root.mkdir()
            (root / "prod.py").write_text("def produce():\n    return 41\n", encoding="utf-8")
            (root / "cons.py").write_text("import prod\ndef consume():\n    return prod.produce() + 1\n", encoding="utf-8")
            sys.path.insert(0, str(root))
            try:
                import cons  # noqa: WPS433
                probe = ConsumptionProbe([root])
                probe.context = "t"
                probe.start()
                try:
                    self.assertEqual(cons.consume(), 42)
                finally:
                    probe.stop()
                rep = probe.report()
                self.assertGreaterEqual(rep["module_call_counts"]["pk/prod.py"], 1)
                self.assertTrue(any(e["caller"] == "pk/cons.py" and e["callee"] == "pk/prod.py" for e in rep["edges"]))
            finally:
                sys.path.remove(str(root))
                sys.modules.pop("cons", None)
                sys.modules.pop("prod", None)


def run_all() -> dict:
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Operational02Tests)
    res = unittest.TextTestRunner(verbosity=0).run(suite)
    return {"schema": "operational-02/suite/1", "tests_run": res.testsRun, "failures": len(res.failures), "errors": len(res.errors),
            "all_ok": res.wasSuccessful() and res.testsRun > 0}
