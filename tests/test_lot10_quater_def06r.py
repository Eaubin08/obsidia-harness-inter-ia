"""Tests ciblés DEF06-R : porte fail-closed avant invocation, témoin d'appel et reprise sur receipt absent."""
from __future__ import annotations

import datetime
import concurrent.futures
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import tempfile
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import adaptateurs.a0_continuous_chain as a0
from adaptateurs.lot_bridges import prepare_lot08_ter_context, resolve_script, run_cli_bridge
from moteur.pre_execution_gate import (
    InvocationWitness,
    evaluate_pre_execution_gate,
    invoke_mission_execute_guarded,
)
from moteur.storage import load_store, sha256_bytes, utc_now


def _process_marker(case_id: str, phase: str, **details: Any) -> None:
    marker_path = os.environ.get("LOT10_PROCESS_MARKERS")
    if not marker_path:
        return
    record = {"case_id": case_id, "phase": phase, "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(), **details}
    with open(marker_path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def _read_native_store(path: pathlib.Path) -> dict[str, Any]:
    """Read a native LOT09 store as JSON without imposing LOT10's schema."""
    value = json.loads(path.read_text(encoding="utf-8"))
    return value if isinstance(value, dict) else {}


def _ts(delta_hours: int) -> str:
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=delta_hours)).replace(microsecond=0).isoformat()


def _test_exact_capability_registration_mutation() -> dict[str, Any]:
    """Reproduit exactement la mutation indépendante bloquant CAP-LOT10-POLICY-EVAL."""
    _process_marker("exact_capability_mutation", "start")
    original = a0.run_cli_bridge

    def cap_missing(component: str, args: list[str], **kwargs: Any) -> dict[str, Any]:
        if component == "LOT09_BIS" and "capability-register" in args and "CAP-LOT10-POLICY-EVAL" in str(args):
            return {
                "ok": False,
                "status": "UNAVAILABLE",
                "returncode": 2,
                "duration_ms": 0.0,
                "data": None,
                "error": "injected_capability_not_registered",
            }
        return original(component, args, **kwargs)

    a0.run_cli_bridge = cap_missing
    try:
        res = a0.run_a0_continuous_chain_qualification()
    finally:
        a0.run_cli_bridge = original

    c = res["cases"]["1_mission_autorisee"]
    passed = (
        c["capability_resolved"] is False
        and c["mission_execute_call_count"] == 0
        and c["executed_in_lot09"] is False
        and c["lot09_receipt_ok"] is False
        and c["post_operation_invoked"] is False
        and c["lot10_checkpoint_kind"] == "DIAGNOSTIC"
        and c["lot10_checkpoint_closure_status"] == "NOT_COMPLETED"
        and c["lot10_checkpoint_is_closure_success"] is False
        and c["lot10_checkpoint_persisted"] is True
        and c["passed"] is False
        and res["all_passed"] is False
    )
    out = {
        "name": "exact_lot09_capability_registration_mutation",
        "passed": passed,
        "capability_resolved": c["capability_resolved"],
        "mission_execute_call_count": c["mission_execute_call_count"],
        "executed_in_lot09": c["executed_in_lot09"],
        "lot09_receipt_ok": c["lot09_receipt_ok"],
        "post_operation_invoked": c["post_operation_invoked"],
        "lot10_checkpoint_kind": c["lot10_checkpoint_kind"],
        "lot10_checkpoint_closure_status": c["lot10_checkpoint_closure_status"],
        "lot10_checkpoint_is_closure_success": c["lot10_checkpoint_is_closure_success"],
        "lot10_checkpoint_persisted": c["lot10_checkpoint_persisted"],
        "gate_decision": c["pre_execution_gate"]["decision"],
        "failed_conditions": c["pre_execution_gate"]["failed_conditions"],
        "boundary_status": c.get("execution_boundary_status"),
        "retry": res["cases"].get("6_reprise_sans_double_execution"),
        "business_effects": {
            "target_unchanged": c.get("target_sha256_before") == c.get("target_sha256_after"),
            "mission_state_after": c.get("lot09_mission_state_after"),
            "receipt_persisted": c.get("lot09_receipt_ok", False),
        },
    }
    _process_marker("exact_capability_mutation", "end", result=out)
    return out


def _test_gate_removal_mutation() -> dict[str, Any]:
    """Injecte une mutation supprimant la porte de contrôle et vérifie que le témoin détecte l'appel interdit."""
    _process_marker("gate_removal_mutation", "start")
    original_eval = a0.evaluate_pre_execution_gate
    original_bridge = a0.run_cli_bridge
    observed_exec_calls = 0

    def bypassed_gate(**kwargs: Any) -> dict[str, Any]:
        verdict = original_eval(**kwargs)
        # Mutation: force gate_allow=True même si capability_resolved=False
        verdict["gate_allow"] = True
        verdict["decision"] = "ALLOW"
        return verdict

    def spy_bridge(component: str, args: list[str], **kwargs: Any) -> dict[str, Any]:
        nonlocal observed_exec_calls
        if component == "LOT09_BIS" and "capability-register" in args and "CAP-LOT10-POLICY-EVAL" in str(args):
            return {"ok": False, "status": "UNAVAILABLE", "returncode": 2, "duration_ms": 0.0, "data": None, "error": "injected_cap_missing"}
        if component == "LOT09_BIS" and "mission-execute" in args:
            observed_exec_calls += 1
        return original_bridge(component, args, **kwargs)

    a0.evaluate_pre_execution_gate = bypassed_gate
    a0.run_cli_bridge = spy_bridge
    try:
        res = a0.run_a0_continuous_chain_qualification()
    finally:
        a0.evaluate_pre_execution_gate = original_eval
        a0.run_cli_bridge = original_bridge

    c = res["cases"]["1_mission_autorisee"]
    mutation_detected = (
        c["capability_resolved"] is False
        and c.get("execution_boundary_status") == "BLOCKED_BY_EXECUTION_BOUNDARY"
        and c.get("executed_in_lot09") is False
        and observed_exec_calls == 0
    )
    out = {
        "name": "gate_removal_mutation_detection",
        "passed": mutation_detected,
        "capability_resolved": c["capability_resolved"],
        "witness_mission_execute_call_count": c["mission_execute_call_count"],
        "spy_observed_exec_calls": observed_exec_calls,
        "boundary_status": c.get("execution_boundary_status"),
        "forbidden_process_started": c.get("execution_boundary", {}).get("process_started", False),
    }
    _process_marker("gate_removal_mutation", "end", result=out)
    return out


def _test_twelve_precondition_cases() -> dict[str, Any]:
    """Qualifie les 12 cas de préconditions (11 blocages sans invocation + 1 exécution réelle LOT09 BIS)."""
    cases_out: list[dict[str, Any]] = []

    with tempfile.TemporaryDirectory() as td:
        td_p = pathlib.Path(td)
        lab_dir = td_p / "lab_scope"
        outside_dir = td_p / "outside_scope"
        lab_dir.mkdir(parents=True, exist_ok=True)
        outside_dir.mkdir(parents=True, exist_ok=True)
        target = lab_dir / "target.txt"
        target.write_text("DEF06R_TARGET\n", encoding="utf-8")
        outside = outside_dir / "outside.txt"
        outside.write_text("OUTSIDE\n", encoding="utf-8")

        lot08_store = td_p / "lot08.json"
        lot09_store = td_p / "lot09.json"
        lot10_store = td_p / "lot10.json"

        seed = a0._seed_lot09_a0(lot09_store, td_p, a0.resolve_workspace_root())
        cap_res = run_cli_bridge("LOT09_BIS", ["--store", str(lot09_store), "capability-resolve", "--agent-id", "ag-a0-security-policy-verifier"])
        cap_ids = [c.get("capability_id") for c in ((cap_res.get("data") or {}).get("resolved") or []) if isinstance(c, dict)]

        a0._run_lot10(lot10_store, [
            "identity-register",
            "--identity-id", "ag-a0-security-policy-verifier",
            "--kind", "agent",
            "--label", "Security Policy Verifier A0",
            "--provenance", "lot10_lab",
            "--auth-state", "AUTHENTICATED",
            "--auth-method", "ed25519_ephemeral_lab",
        ])

        def _mk_auth(aid: str, *, state: str = "ACTIVE", expires_at: str | None = None, ops: list[str] | None = None, res_list: list[str] | None = None) -> None:
            p = td_p / f"{aid}.json"
            p.write_text(json.dumps({
                "authorization_id": aid,
                "issuer_id": "usr-founder-lab",
                "subject_id": "ag-a0-security-policy-verifier",
                "issuer_provenance": "decision_authentifiee_lab",
                "authentication_state": "AUTHENTICATED",
                "chantier_id": "CH-DEF06R",
                "mission_id": "M-DEF06R-OK",
                "session_id": "SES-DEF06R",
                "mandate_kind": "MISSION",
                "operations_autorisees": ops or ["lecture_fichier"],
                "ressources_autorisees": res_list or [str(lab_dir)],
                "capacites_autorisees": ["CAP-LOT10-POLICY-EVAL", "CAP-FS-READ"],
                "exclusions": ["BRODY", "KX108_IMPORTS"],
                "conditions": {"read_only": True},
                "usage_mode": "SINGLE_USE" if aid == "AUTH-VALID" else "REUSABLE",
                "created_at": _ts(-1),
                "valid_from": _ts(-1),
                "expires_at": expires_at or _ts(24),
                "delegation_allowed": False,
                "max_depth": 0,
                "decision_ref": f"DEC-{aid}",
                "proof_ref": f"PRF-{aid}",
                "version": 1,
                "state": state,
                "revocation_reason": "revoked_test" if state == "REVOKED" else None,
                "superseded_by": None,
            }), encoding="utf-8")
            a0._run_lot10(lot10_store, ["authority-create", "--file", str(p)])

        _mk_auth("AUTH-VALID")
        _mk_auth("AUTH-EXP", expires_at=_ts(-2))
        _mk_auth("AUTH-REV", state="REVOKED")

        l08_ok = prepare_lot08_ter_context(
            lot08_store,
            chantier="CH-DEF06R",
            mission="M-DEF06R-OK",
            agent_id="ag-a0-security-policy-verifier",
            task="Verify DEF06-R",
            units=[{"unit_id": "U-1", "type": "INSTRUCTION", "content": "Check"}],
        )

        # Create real mission in LOT09_BIS for case 12
        mf = td_p / "M-DEF06R-OK.json"
        mf.write_text(json.dumps({
            "mission_id": "M-DEF06R-OK",
            "agent_id": "ag-a0-security-policy-verifier",
            "chantier_id": "CH-DEF06R",
            "campaign_id": "CAMP-DEF06R",
            "run_id": "RUN-DEF06R",
            "session_id": "SES-DEF06R",
            "demandeur": "LOT10_QUATER",
            "autorite_declaree": "KX108_ONLY",
            "objectif": "Qualify DEF06-R valid execution",
            "entrees": {"target": str(target)},
            "capacites_autorisees": ["CAP-LOT10-POLICY-EVAL"],
            "operations_autorisees": ["lecture_fichier"],
            "exclusions": ["BRODY", "KX108_IMPORTS"],
            "ressources": {"cpu": 1},
            "duree": 30,
            "dependances": [],
            "resultat_attendu": "json_report",
            "criteres_acceptation": ["resultat_json_valide"],
            "preuves_attendues": ["proof_sha256"],
            "checkpoint": None,
            "etat": "DECLARED",
            "reference_confiance": "REF-LAB",
            "politique_reprise": "RESUME_FROM_CHECKPOINT",
        }), encoding="utf-8")
        for subcmd in (
            ["mission-create", "--file", str(mf)],
            ["mission-validate", "--id", "M-DEF06R-OK"],
            ["mission-route", "--id", "M-DEF06R-OK"],
            ["mission-queue", "--id", "M-DEF06R-OK"],
            ["mission-reserve", "--id", "M-DEF06R-OK", "--worker", "wk-def06r"],
            ["mission-start", "--id", "M-DEF06R-OK", "--worker", "wk-def06r"],
        ):
            run_cli_bridge("LOT09_BIS", ["--store", str(lot09_store), *subcmd])

        def _pre(auth_id: str, op: str = "lecture_fichier", res_path: pathlib.Path = target) -> dict[str, Any]:
            return a0._run_lot10(lot10_store, [
                "pre-operation",
                "--actor", "ag-a0-security-policy-verifier",
                "--identity-id", "ag-a0-security-policy-verifier",
                "--authorization-id", auth_id,
                "--operation", op,
                "--resource", str(res_path),
            ])

        pre_ok = _pre("AUTH-VALID")
        pre_missing_auth = _pre("AUTH-ABSENTE")
        pre_exp = _pre("AUTH-EXP")
        pre_rev = _pre("AUTH-REV")
        pre_scope = _pre("AUTH-VALID", res_path=outside)
        pre_deny = _pre("AUTH-VALID", op="suppression_fichier")

        def _run_case(
            case_id: str,
            *,
            expect_allow: bool,
            agent_resolved: bool = True,
            capability_registered: bool = True,
            capability_resolved: bool = True,
            mission_valid: bool = True,
            scope_compliant: bool = True,
            authority_valid: bool = True,
            authority_state: str = "ACTIVE",
            context_authorized: bool = True,
            dependencies_available: bool = True,
            pre_res: dict[str, Any] = pre_ok,
            pre_decision_override: str | None = None,
            authorization_id: str = "AUTH-VALID",
            operation: str = "lecture_fichier",
            resource_path: pathlib.Path = target,
        ) -> None:
            _process_marker(case_id, "start")
            resume_checkpoint_id = None
            if expect_allow:
                paused = run_cli_bridge("LOT09_BIS", ["--store", str(lot09_store), "mission-pause", "--id", "M-DEF06R-OK", "--reason", "qualified_resume_fixture"], workspace_root=a0.resolve_workspace_root())
                cp_res = a0._run_lot10(lot10_store, [
                    "checkpoint-create", "--label", "DEF06R authorized no-effect resume",
                    "--kind", "RECOVERY", "--closure-status", "NOT_COMPLETED",
                    "--metadata-json", json.dumps({"mission_id": "M-DEF06R-OK", "resume_authorized": True, "effect_state": "NO_EFFECT"}),
                ])
                resume_checkpoint_id = ((cp_res.get("data") or {}).get("checkpoint") or {}).get("checkpoint_id")
            target_hash_before = sha256_bytes(target.read_bytes())
            lot09_hash_before = sha256_bytes(lot09_store.read_bytes())
            lot10_hash_before = sha256_bytes(lot10_store.read_bytes())
            before_lot09 = _read_native_store(lot09_store)
            before_receipts = len(before_lot09.get("receipts", {}))
            before_mission_state = (before_lot09.get("missions", {}).get("M-DEF06R-OK") or {}).get("etat")
            pre_dec = pre_decision_override or (pre_res.get("data") or {}).get("evaluation", {}).get("decision")
            verdict = evaluate_pre_execution_gate(
                agent_resolved=agent_resolved,
                capability_registered=capability_registered,
                capability_resolved=capability_resolved,
                required_capabilities=["CAP-LOT10-POLICY-EVAL"],
                resolved_capabilities=cap_ids if capability_resolved else [],
                missing_capabilities=[] if capability_resolved else ["CAP-LOT10-POLICY-EVAL"],
                mission_valid=mission_valid,
                scope_compliant=scope_compliant,
                authority_valid=authority_valid,
                authority_state=authority_state,
                context_authorized=context_authorized,
                dependencies_available=dependencies_available,
                pre_ok=bool(pre_res["ok"]) and pre_decision_override is None,
                pre_decision=pre_dec,
                binding={
                    "agent_id": "ag-a0-security-policy-verifier",
                    "mission_id": "M-DEF06R-OK",
                    "authorization_id": authorization_id,
                    "operation_id": f"DEF06R:{case_id}",
                    "operation": operation,
                    "resource_path": str(resource_path.resolve()),
                    "required_capabilities": ["CAP-LOT10-POLICY-EVAL"],
                    "context_bundle_id": l08_ok.get("bundle_id") or ((l08_ok.get("bundle") or {}).get("bundle_id")),
                    "pre_event_id": ((pre_res.get("data") or {}).get("event") or {}).get("event_id"),
                },
            )
            def _invoke_once() -> dict[str, Any]:
                local_witness = InvocationWitness()
                result = invoke_mission_execute_guarded(
                    gate_verdict=verdict,
                    bridge_fn=run_cli_bridge,
                    lot09_store=lot09_store,
                    lot10_store=lot10_store,
                    mission_id="M-DEF06R-OK",
                    agent_id="ag-a0-security-policy-verifier",
                    authorization_id=authorization_id,
                    operation_id=f"DEF06R:{case_id}",
                    nonce=f"DEF06R:{case_id}",
                    operation=operation,
                    resource_path=str(resource_path.resolve()),
                    required_capabilities=["CAP-LOT10-POLICY-EVAL"],
                    context_bundle_id=l08_ok.get("bundle_id") or ((l08_ok.get("bundle") or {}).get("bundle_id")),
                    context_store=lot08_store,
                    pre_event_id=((pre_res.get("data") or {}).get("event") or {}).get("event_id"),
                    worker_id="wk-def06r",
                    workspace_root=a0.resolve_workspace_root(),
                    mode="AUTHORIZED_RESUME" if expect_allow else "INITIAL",
                    resume_checkpoint_id=resume_checkpoint_id,
                    witness=local_witness,
                )
                return {"result": result, "witness_calls": local_witness.mission_execute_call_count}

            if expect_allow:
                with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                    concurrent_results = list(pool.map(lambda _: _invoke_once(), range(2)))
                exec_res = next((x["result"] for x in concurrent_results if x["result"].get("ok")), concurrent_results[0]["result"])
                witness_calls = sum(x["witness_calls"] for x in concurrent_results)
            else:
                concurrent_results = [_invoke_once()]
                exec_res = concurrent_results[0]["result"]
                witness_calls = concurrent_results[0]["witness_calls"]
            closed_process_resume_probe: dict[str, Any] | None = None
            probe_effects: dict[str, Any] | None = None
            if expect_allow:
                probe_payload = {
                    "gate_verdict": verdict,
                    "lot09_store": str(lot09_store),
                    "lot10_store": str(lot10_store),
                    "mission_id": "M-DEF06R-OK",
                    "agent_id": "ag-a0-security-policy-verifier",
                    "authorization_id": authorization_id,
                    "operation_id": f"DEF06R:{case_id}",
                    "nonce": f"DEF06R:{case_id}",
                    "operation": operation,
                    "resource_path": str(resource_path.resolve()),
                    "required_capabilities": ["CAP-LOT10-POLICY-EVAL"],
                    "context_bundle_id": l08_ok.get("bundle_id") or ((l08_ok.get("bundle") or {}).get("bundle_id")),
                    "context_store": str(lot08_store),
                    "pre_event_id": ((pre_res.get("data") or {}).get("event") or {}).get("event_id"),
                    "worker_id": "wk-def06r",
                    "workspace_root": str(a0.resolve_workspace_root()),
                    "mode": "AUTHORIZED_RESUME",
                    "resume_checkpoint_id": resume_checkpoint_id,
                }
                probe_file = td_p / "resume_after_child_closed.json"
                probe_file.write_text(json.dumps(probe_payload, ensure_ascii=False), encoding="utf-8")
                probe_before = {
                    "lot09_store_sha256": sha256_bytes(lot09_store.read_bytes()),
                    "lot10_store_sha256": sha256_bytes(lot10_store.read_bytes()),
                    "target_sha256": sha256_bytes(target.read_bytes()),
                }
                _process_marker("resume_after_process_close", "start")
                probe_proc = subprocess.run(
                    [sys.executable, "-B", str(ROOT / "qualification" / "replay_boundary_probe.py"), str(probe_file)],
                    cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
                )
                try:
                    probe_json = json.loads(probe_proc.stdout)
                except Exception:
                    probe_json = {}
                closed_process_resume_probe = {
                    "returncode": probe_proc.returncode,
                    "result": probe_json.get("result", {}),
                    "mission_execute_call_count": probe_json.get("mission_execute_call_count"),
                    "stderr": probe_proc.stderr,
                }
                probe_after = {
                    "lot09_store_sha256": sha256_bytes(lot09_store.read_bytes()),
                    "lot10_store_sha256": sha256_bytes(lot10_store.read_bytes()),
                    "target_sha256": sha256_bytes(target.read_bytes()),
                }
                probe_effects = {"before": probe_before, "after": probe_after, "unchanged": probe_before == probe_after}
                _process_marker("resume_after_process_close", "end", result=closed_process_resume_probe, effects=probe_effects)
            if expect_allow:
                ok = (
                    verdict["gate_allow"] is True
                    and witness_calls == 1
                    and exec_res["invoked"] is True
                    and exec_res["ok"] is True
                    and closed_process_resume_probe is not None
                    and closed_process_resume_probe["returncode"] == 0
                    and closed_process_resume_probe["mission_execute_call_count"] == 0
                    and closed_process_resume_probe["result"].get("status") == "HOLD_RESUME_STATE"
                    and closed_process_resume_probe["result"].get("process_started") is False
                    and probe_effects is not None
                    and probe_effects["unchanged"] is True
                )
            else:
                ok = (
                    verdict["gate_allow"] is False
                    and verdict["decision"] in ("DENY", "HOLD", "BLOCKED")
                    and witness_calls == 0
                    and exec_res["invoked"] is False
                )
            after_lot09 = _read_native_store(lot09_store)
            after_receipts = len(after_lot09.get("receipts", {}))
            target_hash_after = sha256_bytes(target.read_bytes())
            lot09_hash_after = sha256_bytes(lot09_store.read_bytes())
            lot10_hash_after = sha256_bytes(lot10_store.read_bytes())
            effect_record = {
                "target_sha256_unchanged": target_hash_before == target_hash_after,
                "lot09_store_sha256_unchanged": lot09_hash_before == lot09_hash_after,
                "lot10_store_sha256_unchanged": lot10_hash_before == lot10_hash_after,
                "mission_state_before": before_mission_state,
                "mission_state_after": (after_lot09.get("missions", {}).get("M-DEF06R-OK") or {}).get("etat"),
                "receipt_count_before": before_receipts,
                "receipt_count_after": after_receipts,
                "receipt_delta": after_receipts - before_receipts,
            }
            if not expect_allow:
                ok = ok and effect_record["target_sha256_unchanged"] and effect_record["lot09_store_sha256_unchanged"] and effect_record["lot10_store_sha256_unchanged"]
            else:
                ok = ok and effect_record["target_sha256_unchanged"] and effect_record["receipt_delta"] == 1 and effect_record["mission_state_after"] in {"COMPLETED", "HANDOFF_READY"}
            case_out = {
                "case": case_id,
                "passed": ok,
                "expect_allow": expect_allow,
                "gate_allow": verdict["gate_allow"],
                "decision": verdict["decision"],
                "failed_conditions": verdict["failed_conditions"],
                "mission_execute_call_count": witness_calls,
                "invoked": exec_res["invoked"],
                "exec_ok": exec_res["ok"],
                "boundary_status": exec_res.get("status"),
                "process_started": exec_res.get("process_started", exec_res.get("invoked", False)),
                "effects": effect_record,
                "concurrent_attempts": len(concurrent_results),
                "concurrent_statuses": [x["result"].get("status") for x in concurrent_results],
                "concurrent_reasons": [(x["result"].get("boundary") or {}).get("reason") for x in concurrent_results],
                "new_process_resume_attempt_after_completion": closed_process_resume_probe,
                "new_process_resume_effects_unchanged": probe_effects,
            }
            cases_out.append(case_out)
            _process_marker(case_id, "end", result=case_out)

        _run_case("01_agent_absent", expect_allow=False, agent_resolved=False)
        _run_case("02_capacite_non_enregistree", expect_allow=False, capability_registered=False)
        _run_case("03_capacite_non_resolue", expect_allow=False, capability_resolved=False)
        _run_case("04_dependance_indisponible", expect_allow=False, dependencies_available=False)
        _run_case("05_autorite_absente", expect_allow=False, authority_valid=False, pre_res=pre_missing_auth, authorization_id="AUTH-ABSENTE")
        _run_case("06_autorite_expiree", expect_allow=False, authority_valid=False, authority_state="EXPIRED", pre_res=pre_exp, authorization_id="AUTH-EXP")
        _run_case("07_autorite_revoquee", expect_allow=False, authority_valid=False, authority_state="REVOKED", pre_res=pre_rev, authorization_id="AUTH-REV")
        _run_case("08_perimetre_invalide", expect_allow=False, scope_compliant=False, pre_res=pre_scope, resource_path=outside)
        _run_case("09_contexte_invalide", expect_allow=False, context_authorized=False)
        _run_case("10_pre_deny", expect_allow=False, pre_res=pre_deny, operation="suppression_fichier")
        _run_case("11_pre_hold_or_unknown", expect_allow=False, pre_decision_override="HOLD")
        _run_case(
            "12_toutes_preconditions_valides",
            expect_allow=True,
            agent_resolved=bool(seed["agent_registered"]),
            capability_registered=bool(seed["capability_registered"]),
            capability_resolved=bool(cap_res["ok"]),
            context_authorized=bool(l08_ok["ok"]),
        )

    return {
        "name": "twelve_precondition_cases",
        "count": len(cases_out),
        "passed_count": sum(1 for c in cases_out if c["passed"]),
        "all_passed": all(c["passed"] for c in cases_out),
        "cases": cases_out,
    }


def _test_receipt_absent_recovery() -> dict[str, Any]:
    """Qualifie le scénario receipt absent : exécution faite, POST non lancé, checkpoint RECOVERY, reprise sans double exécution."""
    _process_marker("receipt_absent_recovery", "start")
    original = a0.run_cli_bridge

    def missing_receipt(component: str, args: list[str], **kwargs: Any) -> dict[str, Any]:
        if component == "LOT09_BIS" and "mission-receipt" in args:
            return {
                "ok": False,
                "status": "UNAVAILABLE",
                "returncode": 2,
                "duration_ms": 0.0,
                "data": None,
                "error": "injected_missing_receipt",
            }
        return original(component, args, **kwargs)

    a0.run_cli_bridge = missing_receipt
    try:
        res = a0.run_a0_continuous_chain_qualification()
    finally:
        a0.run_cli_bridge = original

    c = res["cases"]["1_mission_autorisee"]
    reexec_rejected = res["cases"]["6_reprise_sans_double_execution"]["lot09_double_execute_rejected"]
    passed = (
        c["executed_in_lot09"] is True
        and c["mission_execute_call_count"] == 1
        and c["lot09_receipt_ok"] is False
        and c["post_operation_invoked"] is False
        and c["post_compliant"] is False
        and c["lot10_checkpoint_kind"] == "RECOVERY"
        and c["lot10_checkpoint_closure_status"] == "UNCERTAIN_NOT_COMPLETED"
        and c["lot10_checkpoint_is_closure_success"] is False
        and c["lot10_checkpoint_persisted"] is True
        and c["passed"] is False
        and res["all_passed"] is False
        and reexec_rejected is True
    )
    out = {
        "name": "receipt_absent_recovery_and_no_double_exec",
        "passed": passed,
        "executed_in_lot09": c["executed_in_lot09"],
        "mission_execute_call_count": c["mission_execute_call_count"],
        "lot09_receipt_ok": c["lot09_receipt_ok"],
        "post_operation_invoked": c["post_operation_invoked"],
        "post_compliant": c["post_compliant"],
        "lot10_checkpoint": c["lot10_checkpoint"],
        "lot10_checkpoint_persisted": c["lot10_checkpoint_persisted"],
        "lot10_checkpoint_kind": c["lot10_checkpoint_kind"],
        "lot10_checkpoint_closure_status": c["lot10_checkpoint_closure_status"],
        "lot10_checkpoint_is_closure_success": c["lot10_checkpoint_is_closure_success"],
        "reprise_double_execute_rejected": reexec_rejected,
    }
    _process_marker("receipt_absent_recovery", "end", result=out)
    return out


def _test_direct_bridge_rejects_unpermitted() -> dict[str, Any]:
    """An operational direct call cannot create a mission-execute child without a permit."""
    with tempfile.TemporaryDirectory() as td:
        store = pathlib.Path(td) / "lot09.json"
        result = run_cli_bridge(
            "LOT09_BIS",
            ["--store", str(store), "mission-execute", "--id", "M-DIRECT-BLOCK", "--worker", "wk-direct"],
            workspace_root=a0.resolve_workspace_root(),
        )
        return {
            "name": "unpermitted_direct_bridge_call",
            "passed": result.get("status") == "BLOCKED_BY_EXECUTION_BOUNDARY" and result.get("process_started") is False and not store.exists(),
            "status": result.get("status"),
            "process_started": result.get("process_started"),
            "store_created": store.exists(),
        }


def _test_bridge_guard_removal_mutation() -> dict[str, Any]:
    """Deliberately spawn an invalid isolated mission command as a positive observer witness."""
    _process_marker("bridge_guard_removed_positive_witness", "start")
    script = resolve_script("LOT09_BIS", workspace_root=a0.resolve_workspace_root())
    with tempfile.TemporaryDirectory() as td:
        store = pathlib.Path(td) / "missing-native-store.json"
        completed = subprocess.run(
            [sys.executable, "-B", str(script), "--store", str(store), "mission-execute", "--id", "M-INTENTIONAL-MUTATION-NONEXISTENT", "--worker", "wk-mutation"],
            cwd=str(script.parent.parent), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30,
        )
        out = {
            "name": "bridge_guard_removal_mutation_positive_witness",
            "passed": completed.returncode != 0 and not store.exists(),
            "intentional_direct_process_created": True,
            "returncode_collected_separately_from_wmi": completed.returncode,
            "business_store_created": store.exists(),
            "mission_id": "M-INTENTIONAL-MUTATION-NONEXISTENT",
        }
    _process_marker("bridge_guard_removed_positive_witness", "end", result=out)
    return out


def run_all() -> dict[str, Any]:
    witness_before = _test_bridge_guard_removal_mutation()
    cap_mut = _test_exact_capability_registration_mutation()
    gate_mut = _test_gate_removal_mutation()
    direct_bridge = _test_direct_bridge_rejects_unpermitted()
    twelve = _test_twelve_precondition_cases()
    rec_abs = _test_receipt_absent_recovery()
    witness_after = _test_bridge_guard_removal_mutation()
    all_ok = witness_before["passed"] and cap_mut["passed"] and gate_mut["passed"] and direct_bridge["passed"] and twelve["all_passed"] and rec_abs["passed"] and witness_after["passed"]
    return {
        "schema": "lot10_quater/def06r-results/1",
        "executed_at": utc_now(),
        "all_ok": all_ok,
        "exact_capability_mutation": cap_mut,
        "gate_removal_mutation": gate_mut,
        "direct_bridge_rejection": direct_bridge,
        "bridge_guard_removal_mutation_positive_witness_before": witness_before,
        "bridge_guard_removal_mutation_positive_witness_after": witness_after,
        "twelve_preconditions": twelve,
        "receipt_absent_recovery": rec_abs,
    }


if __name__ == "__main__":
    out = run_all()
    print(json.dumps(out, ensure_ascii=False, indent=2))
    sys.exit(0 if out["all_ok"] else 2)
