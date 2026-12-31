"""Lanceur cumulatif unifié du runtime canonique LOT13 (LOT02-LOT13, sans appel LLM)."""
from __future__ import annotations

import argparse
import datetime
import pathlib
import sys
import time
import uuid
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptateurs.a0_continuous_chain import run_a0_continuous_chain_qualification
from adaptateurs.lot_bridges import check_declared_dependencies
from moteur.auditors import run_git_guard_audit, run_native_config_audit, run_secret_audit
from moteur.campaign_sealing import seal_campaign_directory
from moteur.self_exploitation import run_all as run_self_exploitation_tests
from moteur.space_separation import diff_protected_hashes, snapshot_protected_hashes
from moteur.storage import configure_utf8_stdio, utc_now
from qualification.run_lot10_suite import run_all_scenarios
from tests.run_mutations import run_mutations
from tests.test_lot10_quater_def06r import run_all as run_def06r_tests
from tests.test_lot10_quater_def08 import run_all as run_def08_tests
from tests.test_lot10_ter_def04_def07 import run_all as run_def04_def07_tests
from tests.test_lot11_qualification import run_all as run_lot11_tests
from tests.test_lot12_critical_cases import run_all as run_lot12_tests
from tests.test_lot13_canonical import run_all as run_lot13_tests
from tests.test_lot13_discriminating import run_all as run_lot13_discriminating_tests
from tests.test_lot14_critical import run_all as run_lot14_tests
from tests.test_lot15_graphify import run_all as run_lot15_tests
from tests.test_lot16_to_26_cumulative import run_a0_self_exploitation_chain, run_lot16_to_26_suite
from tests.test_operational_01 import run_all as run_operational_01_tests
from tests.test_operational_02 import run_all as run_operational_02_tests
from tests.test_operational_03 import Operational03Tests
from tests.test_operational_04 import run_transport_and_inter_ia_qualification
from tests.test_operational_05 import run_all as run_operational_05_tests
import unittest


def main(argv: list[str] | None = None) -> int:
    configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Qualification cumulative unifiée LOT13")
    parser.add_argument("--max-seconds", type=float, default=1800.0)
    args = parser.parse_args(argv)

    t0 = time.monotonic()
    max_sec = float(args.max_seconds)
    cid = f"CAMP-LOT13-{datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:6]}"
    camp_dir = ROOT / "campaigns" / cid
    camp_dir.mkdir(parents=True, exist_ok=True)

    checks = 0
    passed = 0
    failed = 0
    diagnostics: list[dict[str, Any]] = []
    extra: dict[str, Any] = {}

    def _rec(name: str, ok: bool, payload: Any) -> None:
        nonlocal checks, passed, failed
        checks += 1
        if ok:
            passed += 1
        else:
            failed += 1
            diagnostics.append({"suite": name, "error": "failed"})
        extra[f"{name}.json"] = payload

    before_protected = snapshot_protected_hashes(ROOT)
    deps = check_declared_dependencies()
    _rec("dependencies_check", bool(deps["ok"]), deps)

    suite = run_all_scenarios()
    for s in suite["scenarios"]:
        checks += 1
        if s["passed"]:
            passed += 1
        else:
            failed += 1
            diagnostics.append({"suite": "historical_120", "id": s["id"]})
    extra["qualification_results.json"] = suite

    audits = {
        "secret_audit": run_secret_audit(),
        "native_config_audit": run_native_config_audit(),
        "git_guard_audit": run_git_guard_audit(),
    }
    audits_ok = (
        audits["native_config_audit"].get("configs_modified") is False
        and audits["git_guard_audit"].get("original_modified") is False
        and audits["git_guard_audit"].get("real_push_executed") is False
    )
    _rec("audits_readonly", audits_ok, audits)

    a0_res = run_a0_continuous_chain_qualification()
    _rec("a0_continuous_chain", bool(a0_res["all_passed"]), a0_res)

    d47 = run_def04_def07_tests()
    _rec("def04_def07_results", bool(d47.get("all_ok")), d47)

    d6r = run_def06r_tests()
    _rec("def06r_results", bool(d6r.get("all_ok")), d6r)

    d8 = run_def08_tests()
    _rec("def08_results", bool(d8.get("all_ok")), d8)

    l11 = run_lot11_tests()
    _rec("lot11_results", bool(l11.get("all_ok")), l11)

    l12 = run_lot12_tests()
    _rec("lot12_results", bool(l12.get("all_ok")), l12)

    l13 = run_lot13_tests()
    _rec("lot13_results", bool(l13.get("all_ok")), l13)

    l13_disc = run_lot13_discriminating_tests()
    _rec("lot13_discriminating_results", bool(l13_disc.get("all_ok")), l13_disc)

    l14 = run_lot14_tests()
    _rec("lot14_results", bool(l14.get("all_ok")), l14)

    l15 = run_lot15_tests()
    _rec("lot15_results", bool(l15.get("all_ok")), l15)

    l16_26 = run_lot16_to_26_suite()
    _rec("lot16_to_26_results", bool(l16_26.get("all_ok")), l16_26)

    a0_auto = run_a0_self_exploitation_chain()
    _rec("a0_self_exploitation_lot16_26", bool(a0_auto.get("all_ok")), a0_auto)

    op01 = run_operational_01_tests()
    _rec("operational_01_results", bool(op01.get("all_ok")), op01)

    op02 = run_operational_02_tests()
    _rec("operational_02_results", bool(op02.get("all_ok")), op02)

    op03_res = unittest.TextTestRunner(verbosity=0).run(unittest.defaultTestLoader.loadTestsFromTestCase(Operational03Tests))
    _rec("operational_03_results", op03_res.wasSuccessful() and op03_res.testsRun > 0, {"tests_run": op03_res.testsRun, "failures": len(op03_res.failures), "errors": len(op03_res.errors)})

    op04 = run_transport_and_inter_ia_qualification()
    _rec("operational_04_results", bool(op04.get("all_ok")), op04)

    op05 = run_operational_05_tests()
    _rec("operational_05_results", bool(op05.get("all_ok")), op05)

    self_ex = run_self_exploitation_tests()
    _rec("self_exploitation_results", bool(self_ex.get("all_ok")), self_ex)

    mut = run_mutations()
    _rec("mutations_results", bool(mut.get("all_detected")), mut)

    after_protected = snapshot_protected_hashes(ROOT)
    prot_diff = diff_protected_hashes(before_protected, after_protected)
    _rec("protected_spaces_integrity", bool(prot_diff.get("intact")), prot_diff)

    elapsed = round(time.monotonic() - t0, 3)
    final_state = "PASS" if failed == 0 else "FAIL"
    summary = {
        "schema": "lot13/cumulative-summary/1",
        "campaign_id": cid,
        "executed_at": utc_now(),
        "duration_sec": elapsed,
        "limits": {"max_seconds": max_sec},
        "checks": checks,
        "passed": passed,
        "failed": failed,
        "skipped": 0,
        "breakdown": {
            "historical_scenarios": len(suite["scenarios"]),
            "canonical_and_lot_suites": checks - len(suite["scenarios"]),
        },
        "final_state": final_state,
        "diagnostics": diagnostics,
        "offline_no_ai_api": True,
    }
    cp = {
        "campaign_id": cid, "phase": "done", "updated_at": utc_now(),
        "checks": checks, "passed": passed, "failed": failed, "state": final_state, "final": True,
    }
    seal = seal_campaign_directory(
        camp_dir, campaign_id=cid, final_state=final_state,
        summary_payload=summary, checkpoint_payload=cp, extra_results=extra,
    )
    print(f"[{cid}] checks={checks} PASS={passed} FAIL={failed} duration={elapsed}s state={final_state} sealed={seal['sealed']}", flush=True)
    return 0 if (final_state == "PASS" and seal["sealed"]) else 2


if __name__ == "__main__":
    sys.exit(main())
