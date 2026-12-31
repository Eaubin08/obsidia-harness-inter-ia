"""Tests ciblés DEF08 : ordre de scellement des campagnes, non-réécriture post-scellement et isolation."""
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
from moteur.storage import atomic_write_json, sha256_bytes, utc_now


def _seal_and_verify_case(base_dir: pathlib.Path, campaign_id: str, final_state: str, *, checks: int = 10, passed: int = 10, failed: int = 0) -> dict[str, Any]:
    camp_dir = base_dir / campaign_id
    summary = {
        "schema": "lot10_quater/prequalification-summary/1",
        "campaign_id": campaign_id,
        "executed_at": utc_now(),
        "duration_sec": 1.25,
        "disk_delta_bytes": 1024,
        "checks": checks,
        "passed": passed,
        "failed": failed,
        "skipped": 0,
        "final_state": final_state,
    }
    checkpoint = {
        "campaign_id": campaign_id,
        "phase": "done",
        "updated_at": utc_now(),
        "checks": checks,
        "passed": passed,
        "failed": failed,
        "skipped": 0,
        "state": final_state,
        "final": True,
    }
    seal_res = seal_campaign_directory(
        camp_dir,
        campaign_id=campaign_id,
        final_state=final_state,
        summary_payload=summary,
        checkpoint_payload=checkpoint,
        extra_results={"diagnostics.json": {"final_state": final_state}},
    )
    verify_res = verify_campaign_manifest(camp_dir)
    manifest_data = json.loads((camp_dir / "campaign_manifest_sha256.json").read_text(encoding="utf-8"))
    cp_bytes_sha = sha256_bytes((camp_dir / "checkpoint.json").read_bytes())
    manifest_cp_sha = manifest_data["files"].get("checkpoint.json")
    return {
        "campaign_id": campaign_id,
        "final_state": final_state,
        "sealed": seal_res["sealed"],
        "verify_ok": verify_res["ok"],
        "checked_files": verify_res["checked"],
        "self_excluded": "campaign_manifest_sha256.json" not in manifest_data["files"],
        "checkpoint_bytes_match": cp_bytes_sha == manifest_cp_sha,
        "receipt_covered": "receipt.json" in manifest_data["files"],
        "passed": bool(
            seal_res["sealed"]
            and verify_res["ok"]
            and "campaign_manifest_sha256.json" not in manifest_data["files"]
            and cp_bytes_sha == manifest_cp_sha
            and "receipt.json" in manifest_data["files"]
        ),
    }


def run_all() -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as td:
        base = pathlib.Path(td) / "campaigns"
        base.mkdir(parents=True, exist_ok=True)

        cases = [
            _seal_and_verify_case(base, "CAMP-SUCCESS", "PASS", checks=128, passed=128, failed=0),
            _seal_and_verify_case(base, "CAMP-FUNC-FAIL", "FAIL", checks=128, passed=127, failed=1),
            _seal_and_verify_case(base, "CAMP-INTERRUPTED", "ABORTED_INTERRUPTED", checks=40, passed=40, failed=0),
            _seal_and_verify_case(base, "CAMP-TECH-ERR", "ERROR:simulated_technical_error", checks=12, passed=12, failed=0),
            _seal_and_verify_case(base, "CAMP-DEP-UNAVAIL", "FAIL_DEPENDENCY_UNAVAILABLE", checks=2, passed=1, failed=1),
            _seal_and_verify_case(base, "CAMP-TIMEOUT", "ABORTED_BUDGET:prequalification_max_seconds_exceeded", checks=85, passed=85, failed=0),
        ]

        # Isolation: lancer une nouvelle campagne ne modifie pas CAMP-SUCCESS
        success_dir = base / "CAMP-SUCCESS"
        before_manifest_sha = sha256_bytes((success_dir / "campaign_manifest_sha256.json").read_bytes())
        before_cp_sha = sha256_bytes((success_dir / "checkpoint.json").read_bytes())
        _ = _seal_and_verify_case(base, "CAMP-NEW-ISOLATED", "PASS", checks=10, passed=10, failed=0)
        after_manifest_sha = sha256_bytes((success_dir / "campaign_manifest_sha256.json").read_bytes())
        after_cp_sha = sha256_bytes((success_dir / "checkpoint.json").read_bytes())
        isolation_ok = (
            before_manifest_sha == after_manifest_sha
            and before_cp_sha == after_cp_sha
            and verify_campaign_manifest(success_dir)["ok"]
        )

        # Mutation: réécriture de checkpoint.json après scellement -> doit être détectée
        mut_dir = base / "CAMP-FUNC-FAIL"
        cp_obj = json.loads((mut_dir / "checkpoint.json").read_text(encoding="utf-8"))
        cp_obj["updated_at"] = "2099-01-01T00:00:00+00:00"
        atomic_write_json(mut_dir / "checkpoint.json", cp_obj)
        mut_verify = verify_campaign_manifest(mut_dir)
        mutation_detected = (
            mut_verify["ok"] is False
            and any(m.get("file") == "checkpoint.json" and m.get("reason") == "hash_mismatch" for m in mut_verify["mismatches"])
        )

    all_ok = all(c["passed"] for c in cases) and isolation_ok and mutation_detected
    return {
        "schema": "lot10_quater/def08-sealing-results/1",
        "executed_at": utc_now(),
        "all_ok": all_ok,
        "campaign_cases": cases,
        "new_campaign_isolation_ok": isolation_ok,
        "post_seal_checkpoint_rewrite_detected": mutation_detected,
    }


if __name__ == "__main__":
    out = run_all()
    print(json.dumps(out, ensure_ascii=False, indent=2))
    sys.exit(0 if out["all_ok"] else 2)
