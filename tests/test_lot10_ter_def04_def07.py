"""Tests ciblés LOT10 TER : DEF04 (LOT03/duration_ms), DEF05 (distribution), DEF06 (LOT09), DEF07 (anti-rejeu A..L)."""
from __future__ import annotations

import datetime
import json
import pathlib
import subprocess
import sys
import tempfile
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptateurs.lot_bridges import check_declared_dependencies, run_cli_bridge
from moteur.anti_replay import consume_once, init_anti_replay_store, is_single_use_authorization
from moteur.crypto_trust import create_trust_reference
from moteur.storage import canonical_hash, utc_now, utf8_subprocess_env

CLI_LOT10 = ROOT / "moteur" / "lot10_securite.py"


def _ts(delta_hours: int) -> str:
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=delta_hours)).replace(microsecond=0).isoformat()


def _mk_auth(aid: str, *, usage_mode: str = "REUSABLE", state: str = "ACTIVE") -> dict[str, Any]:
    return {
        "authorization_id": aid,
        "issuer_id": "usr-founder-lab",
        "subject_id": "ag-a0-security-policy-verifier",
        "issuer_provenance": "decision_authentifiee_lab",
        "authentication_state": "AUTHENTICATED",
        "chantier_id": "CH-TER",
        "mission_id": f"M-{aid}",
        "session_id": "SES-TER",
        "mandate_kind": "MISSION",
        "usage_mode": usage_mode,
        "operations_autorisees": ["lecture_fichier", "execution_commande"],
        "ressources_autorisees": [str(ROOT)],
        "capacites_autorisees": ["CAP-LOT10-POLICY-EVAL", "CAP-FS-READ"],
        "exclusions": [],
        "conditions": {"single_use": usage_mode == "SINGLE_USE"},
        "created_at": _ts(-1),
        "valid_from": _ts(-1),
        "expires_at": _ts(24),
        "delegation_allowed": False,
        "max_depth": 0,
        "decision_ref": f"DEC-{aid}",
        "proof_ref": f"PRF-{aid}",
        "version": 1,
        "state": state,
        "revocation_reason": "revoked_test" if state == "REVOKED" else None,
        "superseded_by": None,
    }


def _run_cli(store: pathlib.Path, args: list[str]) -> dict[str, Any]:
    p = subprocess.run(
        [sys.executable, "-B", str(CLI_LOT10), "--store", str(store), *args],
        cwd=str(ROOT),
        env=utf8_subprocess_env(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )
    data = None
    try:
        data = json.loads(p.stdout) if p.stdout.strip() else None
    except Exception:
        data = None
    return {"ok": p.returncode == 0, "returncode": p.returncode, "data": data, "stdout": p.stdout, "stderr": p.stderr}


def run_def04_tests() -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as td:
        td_p = pathlib.Path(td)
        nom = run_cli_bridge("LOT03", ["--help"])
        part = run_cli_bridge("LOT03", ["--unknown-flag-xyz"])
        unavail = run_cli_bridge("LOT03", ["--help"], workspace_root=td_p)
        inv = run_cli_bridge("LOT03", ["--help"], expect_json=True)
        checks = {
            "nominal_ok_and_duration": nom["ok"] and nom["status"] == "NOMINAL" and isinstance(nom.get("duration_ms"), float),
            "partial_or_error_has_duration": (not part["ok"]) and isinstance(part.get("duration_ms"), float),
            "unavailable_has_duration_zero_and_status": (not unavail["ok"]) and unavail["status"] == "UNAVAILABLE" and unavail.get("duration_ms") == 0.0,
            "invalid_output_detected": (not inv["ok"]) and inv["status"] == "INVALID_OUTPUT" and isinstance(inv.get("duration_ms"), float),
        }
        return {"passed": all(checks.values()), "checks": checks, "samples": {"nominal": nom["status"], "unavailable": unavail["status"], "invalid": inv["status"]}}


def run_def05_tests() -> dict[str, Any]:
    contract_p = ROOT / "05_CONTRAT_DISTRIBUTION.json"
    contract = json.loads(contract_p.read_text(encoding="utf-8")) if contract_p.exists() else {}
    deps = check_declared_dependencies()
    with tempfile.TemporaryDirectory() as td:
        deps_missing = check_declared_dependencies(workspace_root=pathlib.Path(td))
    checks = {
        "contract_present": contract_p.exists(),
        "explicit_manifest_designated": bool(contract.get("designated_manifest")) and (ROOT / str(contract.get("designated_manifest"))).exists(),
        "declared_dependencies_available": deps["ok"],
        "unavailable_dependencies_detected": not deps_missing["ok"],
    }
    return {"passed": all(checks.values()), "checks": checks}


def run_def07_tests() -> dict[str, Any]:
    results: dict[str, Any] = {}
    with tempfile.TemporaryDirectory() as td:
        td_p = pathlib.Path(td)

        # Distinguish REUSABLE vs SINGLE_USE authorization
        store_auth = td_p / "store_auth.json"
        init_anti_replay_store(store_auth)
        _run_cli(store_auth, [
            "identity-register", "--identity-id", "ag-a0-security-policy-verifier",
            "--kind", "agent", "--label", "A0", "--provenance", "lab",
            "--auth-state", "AUTHENTICATED", "--auth-method", "ed25519_ephemeral_lab",
        ])
        reusable_f = td_p / "auth_reusable.json"
        reusable_f.write_text(json.dumps(_mk_auth("AUTH-REUSE", usage_mode="REUSABLE")), encoding="utf-8")
        single_f = td_p / "auth_single.json"
        single_f.write_text(json.dumps(_mk_auth("AUTH-ONCE", usage_mode="SINGLE_USE")), encoding="utf-8")
        _run_cli(store_auth, ["authority-create", "--file", str(reusable_f)])
        _run_cli(store_auth, ["authority-create", "--file", str(single_f)])

        r1 = _run_cli(store_auth, ["pre-operation", "--actor", "ag-a0-security-policy-verifier", "--identity-id", "ag-a0-security-policy-verifier", "--authorization-id", "AUTH-REUSE", "--operation", "lecture_fichier", "--resource", str(ROOT / "run_qualification.py")])
        r2 = _run_cli(store_auth, ["pre-operation", "--actor", "ag-a0-security-policy-verifier", "--identity-id", "ag-a0-security-policy-verifier", "--authorization-id", "AUTH-REUSE", "--operation", "lecture_fichier", "--resource", str(ROOT / "run_qualification.py")])
        s1 = _run_cli(store_auth, ["pre-operation", "--actor", "ag-a0-security-policy-verifier", "--identity-id", "ag-a0-security-policy-verifier", "--authorization-id", "AUTH-ONCE", "--operation", "lecture_fichier", "--resource", str(ROOT / "run_qualification.py")])
        s2 = _run_cli(store_auth, ["pre-operation", "--actor", "ag-a0-security-policy-verifier", "--identity-id", "ag-a0-security-policy-verifier", "--authorization-id", "AUTH-ONCE", "--operation", "lecture_fichier", "--resource", str(ROOT / "run_qualification.py")])
        results["reusable_vs_single_use"] = {
            "passed": r1["ok"] and r2["ok"] and s1["ok"] and (not s2["ok"]),
            "reusable_1": r1["ok"],
            "reusable_2": r2["ok"],
            "single_use_1": s1["ok"],
            "single_use_2_refused": not s2["ok"],
        }

        # A..D: First valid, second refused, replay after process exit, replay after launcher restart
        store_ad = td_p / "store_ad.json"
        eff_ad = td_p / "effects_ad.json"
        init_anti_replay_store(store_ad)
        p1 = _run_cli(store_ad, ["consume-once", "--nonce", "N-AD-1", "--operation-id", "OP-AD-1", "--effect-file", str(eff_ad)])
        p2 = _run_cli(store_ad, ["consume-once", "--nonce", "N-AD-1", "--operation-id", "OP-AD-1", "--effect-file", str(eff_ad)])
        # New subprocess simulating launcher restart
        p3 = _run_cli(store_ad, ["consume-once", "--nonce", "N-AD-1", "--operation-id", "OP-AD-1", "--effect-file", str(eff_ad)])
        eff_list = json.loads(eff_ad.read_text(encoding="utf-8")) if eff_ad.exists() else []
        results["A_B_C_D_persistent_replay"] = {
            "passed": p1["ok"] and (not p2["ok"]) and (not p3["ok"]) and len(eff_list) == 1,
            "A_first_ok": p1["ok"],
            "B_second_refused": not p2["ok"],
            "C_D_after_exit_restart_refused": not p3["ok"],
            "durable_effect_count": len(eff_list),
        }

        # E: Two real concurrent OS processes racing on the same nonce
        store_e = td_p / "store_e.json"
        eff_e = td_p / "effects_e.json"
        init_anti_replay_store(store_e)
        cmd_e = [sys.executable, "-B", str(CLI_LOT10), "--store", str(store_e), "consume-once", "--nonce", "N-RACE-1", "--operation-id", "OP-RACE-1", "--effect-file", str(eff_e)]
        proc1 = subprocess.Popen(cmd_e, cwd=str(ROOT), env=utf8_subprocess_env(), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")
        proc2 = subprocess.Popen(cmd_e, cwd=str(ROOT), env=utf8_subprocess_env(), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")
        out1, _ = proc1.communicate(timeout=30)
        out2, _ = proc2.communicate(timeout=30)
        rc_pair = sorted([proc1.returncode, proc2.returncode])
        eff_e_list = json.loads(eff_e.read_text(encoding="utf-8")) if eff_e.exists() else []
        results["E_concurrent_processes"] = {
            "passed": rc_pair == [0, 2] and len(eff_e_list) == 1,
            "returncodes_sorted": rc_pair,
            "durable_effect_count": len(eff_e_list),
        }

        # F: Interruption BEFORE durable commit -> no effect, retry succeeds once
        store_f = td_p / "store_f.json"
        eff_f = td_p / "effects_f.json"
        init_anti_replay_store(store_f)
        interrupted_before = False
        try:
            consume_once(store_f, nonce="N-F-1", operation_id="OP-F-1", effect_path=eff_f, simulate_interrupt_before_commit=True)
        except RuntimeError:
            interrupted_before = True
        eff_f_before = eff_f.exists()
        retry_f = consume_once(store_f, nonce="N-F-1", operation_id="OP-F-1", effect_path=eff_f)
        eff_f_list = json.loads(eff_f.read_text(encoding="utf-8")) if eff_f.exists() else []
        results["F_interrupt_before_commit"] = {
            "passed": interrupted_before and (not eff_f_before) and retry_f["ok"] and len(eff_f_list) == 1,
            "interrupted": interrupted_before,
            "effect_absent_before_recovery": not eff_f_before,
            "recovery_succeeded": retry_f["ok"],
            "durable_effect_count": len(eff_f_list),
        }

        # G: Interruption AFTER durable commit -> persisted, retry refused
        store_g = td_p / "store_g.json"
        eff_g = td_p / "effects_g.json"
        init_anti_replay_store(store_g)
        interrupted_after = False
        try:
            consume_once(store_g, nonce="N-G-1", operation_id="OP-G-1", effect_path=eff_g, simulate_interrupt_after_commit=True)
        except RuntimeError:
            interrupted_after = True
        retry_g = consume_once(store_g, nonce="N-G-1", operation_id="OP-G-1", effect_path=eff_g)
        eff_g_list = json.loads(eff_g.read_text(encoding="utf-8")) if eff_g.exists() else []
        results["G_interrupt_after_commit"] = {
            "passed": interrupted_after and (not retry_g["ok"]) and retry_g["reason"] == "replay_detected" and len(eff_g_list) == 1,
            "interrupted": interrupted_after,
            "retry_refused": not retry_g["ok"],
            "retry_reason": retry_g["reason"],
            "durable_effect_count": len(eff_g_list),
        }

        # H: Missing registry -> fail-closed DENY
        missing_res = consume_once(td_p / "absent_store.json", nonce="N-H-1", require_existing_store=True)
        results["H_missing_registry"] = {
            "passed": (not missing_res["ok"]) and missing_res["reason"] == "registry_missing" and (not missing_res["effect_committed"]),
            "reason": missing_res["reason"],
        }

        # I: Corrupted registry -> fail-closed DENY
        corrupt_p = td_p / "corrupt_store.json"
        corrupt_p.write_text("{CORRUPT_JSON", encoding="utf-8")
        corrupt_res = consume_once(corrupt_p, nonce="N-I-1", require_existing_store=True)
        results["I_corrupted_registry"] = {
            "passed": (not corrupt_res["ok"]) and corrupt_res["reason"] == "registry_corrupted" and (not corrupt_res["effect_committed"]),
            "reason": corrupt_res["reason"],
        }

        # J: Modified trust reference -> DENY TRUST_CONFLICT, no effect
        store_j = td_p / "store_j.json"
        init_anti_replay_store(store_j)
        doc_j = {"op": "test"}
        ref_j = create_trust_reference(reference_id="REF-J", issuer_id="i", subject_id="s", expected_sha256=canonical_hash(doc_j), auth_mode="sha256_only")
        pin_j = ref_j["reference_hash"]
        ref_j_mod = dict(ref_j)
        ref_j_mod["expected_sha256"] = "0" * 64
        ref_j_mod["reference_hash"] = canonical_hash({k: v for k, v in ref_j_mod.items() if k != "reference_hash"})
        j_res = consume_once(store_j, nonce="N-J-1", trust_reference=ref_j_mod, pinned_reference_hash=pin_j, document=doc_j)
        results["J_modified_trust_reference"] = {
            "passed": (not j_res["ok"]) and j_res["reason"] == "pinned_reference_mismatch_or_substitution" and (not j_res["effect_committed"]),
            "reason": j_res["reason"],
        }

        # K: Authority revoked after issuance -> DENY, no effect
        store_k = td_p / "store_k.json"
        init_anti_replay_store(store_k)
        auth_k_f = td_p / "auth_k.json"
        auth_k_f.write_text(json.dumps(_mk_auth("AUTH-K", usage_mode="SINGLE_USE")), encoding="utf-8")
        _run_cli(store_k, ["authority-create", "--file", str(auth_k_f)])
        _run_cli(store_k, ["authority-revoke", "--authorization-id", "AUTH-K", "--reason", "post_issuance_revocation"])
        k_res = consume_once(store_k, nonce="N-K-1", authorization_id="AUTH-K")
        results["K_revoked_after_issuance"] = {
            "passed": (not k_res["ok"]) and k_res["reason"] == "authorization_revoked" and (not k_res["effect_committed"]),
            "reason": k_res["reason"],
        }

        # L: Resume of already executed operation (different nonce, same operation_id) -> DENY
        store_l = td_p / "store_l.json"
        eff_l = td_p / "effects_l.json"
        init_anti_replay_store(store_l)
        l1 = consume_once(store_l, nonce="N-L-1", operation_id="OP-L-1", effect_path=eff_l)
        l2 = consume_once(store_l, nonce="N-L-2", operation_id="OP-L-1", effect_path=eff_l)
        eff_l_list = json.loads(eff_l.read_text(encoding="utf-8")) if eff_l.exists() else []
        results["L_resume_already_executed"] = {
            "passed": l1["ok"] and (not l2["ok"]) and l2["reason"] == "operation_already_executed" and len(eff_l_list) == 1,
            "first_ok": l1["ok"],
            "resume_refused": not l2["ok"],
            "resume_reason": l2["reason"],
            "durable_effect_count": len(eff_l_list),
        }

    all_ok = all(v["passed"] for v in results.values())
    return {"passed": all_ok, "cases": results}


def run_all() -> dict[str, Any]:
    d4 = run_def04_tests()
    d5 = run_def05_tests()
    d7 = run_def07_tests()
    return {
        "schema": "lot10_ter/def04-def07-results/1",
        "executed_at": utc_now(),
        "all_ok": d4["passed"] and d5["passed"] and d7["passed"],
        "def04": d4,
        "def05": d5,
        "def07": d7,
    }


if __name__ == "__main__":
    res = run_all()
    print(json.dumps(res, ensure_ascii=False, indent=2))
    sys.exit(0 if res["all_ok"] else 2)
