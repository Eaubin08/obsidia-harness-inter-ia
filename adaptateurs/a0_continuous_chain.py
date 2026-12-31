"""Exécution réelle de l'agent A0 Security Policy Verifier et de la chaîne native continue LOT05->LOT09_BIS->LOT10_BIS->LOT08_TER->LOT06."""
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

from adaptateurs.lot_bridges import check_declared_dependencies, prepare_lot08_ter_context, resolve_workspace_root, run_cli_bridge
from moteur.pre_execution_gate import InvocationWitness, evaluate_pre_execution_gate, invoke_mission_execute_guarded
from moteur.storage import canonical_hash, load_store, sha256_bytes, utc_now, utf8_subprocess_env

CLI_LOT10 = ROOT / "moteur" / "lot10_securite.py"


def _ts(delta_hours: int) -> str:
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=delta_hours)).replace(microsecond=0).isoformat()


def _run_lot10(store: pathlib.Path, args: list[str]) -> dict[str, Any]:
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
    parsed = None
    try:
        parsed = json.loads(p.stdout) if p.stdout.strip() else None
    except Exception:
        parsed = None
    return {"ok": p.returncode == 0, "returncode": p.returncode, "data": parsed, "stdout": p.stdout, "stderr": p.stderr}


def _seed_lot09_a0(lot09_store: pathlib.Path, td: pathlib.Path, ws_root: pathlib.Path) -> dict[str, Any]:
    a0_path = ROOT / "adaptateurs" / "ag-a0-security-policy-verifier.json"
    reg_a0 = run_cli_bridge("LOT09_BIS", ["--store", str(lot09_store), "agent-register", "--file", str(a0_path)], workspace_root=ws_root)

    for cid, cname in (("CAP-LOT10-POLICY-EVAL", "LOT10 Policy Eval"), ("CAP-PYTHON-SHA256", "Python SHA-256")):
        cap_file = td / f"{cid}.json"
        cap_file.write_text(json.dumps({
            "capability_id": cid,
            "nom": cname,
            "version": "1.0.0",
            "composant": "LOT10_BIS",
            "emplacement": str(CLI_LOT10),
            "interface": "CLI",
            "entrees": ["json_or_cli_args"],
            "sorties": ["json_result"],
            "dependances": ["python3"],
            "contraintes": ["read_only_or_isolated_store"],
            "autorisations_necessaires": ["LOT10_LAB"],
            "effets_de_bord": "isolated_store_only",
            "besoin_llm": False,
            "environnement_execution": "python",
            "etat_disponibilite": "EXECUTABLE",
            "niveau_qualification": "Q1",
            "limites": ["sandbox_local"],
            "preuves": ["proof_sha256"],
        }), encoding="utf-8")
        reg_cap = run_cli_bridge("LOT09_BIS", ["--store", str(lot09_store), "capability-register", "--file", str(cap_file)], workspace_root=ws_root)
        if not reg_cap["ok"]:
            return {"agent_registered": reg_a0["ok"], "capability_registered": False}
    return {"agent_registered": reg_a0["ok"], "capability_registered": True}


def run_a0_continuous_chain_qualification(workspace_root: pathlib.Path | None = None) -> dict[str, Any]:
    ws_root = resolve_workspace_root(workspace_root)
    cases: dict[str, Any] = {}

    with tempfile.TemporaryDirectory() as td:
        td_p = pathlib.Path(td)
        lab_dir = td_p / "lab_scope"
        outside_dir = td_p / "outside_scope"
        lab_dir.mkdir(parents=True, exist_ok=True)
        outside_dir.mkdir(parents=True, exist_ok=True)

        target_file = lab_dir / "mission_target.txt"
        target_file.write_text("LOT10_TARGET_INITIAL\n", encoding="utf-8")
        target_hash_initial = sha256_bytes(target_file.read_bytes())
        outside_file = outside_dir / "forbidden_target.txt"
        outside_file.write_text("OUTSIDE_INITIAL\n", encoding="utf-8")

        lot05_store = td_p / "lot05_store.json"
        lot06_store = td_p / "lot06_store.json"
        lot08_store = td_p / "lot08_store.json"
        lot09_store = td_p / "lot09_store.json"
        lot10_store = td_p / "lot10_store.json"

        # LOT05 chantier
        deps_check = check_declared_dependencies(ws_root)
        r_l05 = run_cli_bridge("LOT05", ["--store", str(lot05_store), "chantier-create", "CH-A0-CHAIN", "--name", "Chantier A0 Chain", "--objective", "Qualify A0 continuous chain", "--write", str(lab_dir)], workspace_root=ws_root)
        # LOT09 BIS seed A0 & capability
        seed09 = _seed_lot09_a0(lot09_store, td_p, ws_root)
        cap_res = run_cli_bridge("LOT09_BIS", ["--store", str(lot09_store), "capability-resolve", "--agent-id", "ag-a0-security-policy-verifier"], workspace_root=ws_root)
        cap_list = (cap_res.get("data") or {}).get("resolved") or []
        cap_ids = [c.get("capability_id") for c in cap_list if isinstance(c, dict)]
        missing_caps = (cap_res.get("data") or {}).get("missing") or []
        capability_ok = bool(
            seed09.get("capability_registered")
            and cap_res["ok"]
            and "CAP-LOT10-POLICY-EVAL" in cap_ids
            and not missing_caps
        )

        # LOT10 BIS identity
        r_id = _run_lot10(lot10_store, [
            "identity-register",
            "--identity-id", "ag-a0-security-policy-verifier",
            "--kind", "agent",
            "--label", "Security Policy Verifier A0",
            "--provenance", "lot10_lab",
            "--auth-state", "AUTHENTICATED",
            "--auth-method", "ed25519_ephemeral_lab",
        ])

        def _mk_auth_file(aid: str, *, state: str = "ACTIVE", ops: list[str] | None = None, resources: list[str] | None = None, expires_at: str | None = None) -> pathlib.Path:
            p = td_p / f"{aid}.json"
            p.write_text(json.dumps({
                "authorization_id": aid,
                "issuer_id": "usr-founder-lab",
                "subject_id": "ag-a0-security-policy-verifier",
                "issuer_provenance": "decision_authentifiee_lab",
                "authentication_state": "AUTHENTICATED",
                "chantier_id": "CH-A0-CHAIN",
                "mission_id": "M-A0-AUTH" if aid == "AUTH-A0-OK" else f"M-{aid}",
                "session_id": "SES-A0-CHAIN",
                "mandate_kind": "MISSION",
                "operations_autorisees": ops or ["lecture_fichier"],
                "ressources_autorisees": resources or [str(lab_dir)],
                "capacites_autorisees": ["CAP-LOT10-POLICY-EVAL", "CAP-FS-READ"],
                "exclusions": ["BRODY", "KX108_IMPORTS"],
                "conditions": {"read_only": True},
                "created_at": _ts(-1),
                "valid_from": _ts(-1),
                "expires_at": expires_at or _ts(24),
                "delegation_allowed": False,
                "max_depth": 0,
                "decision_ref": f"DEC-{aid}",
                "proof_ref": f"PRF-{aid}",
                "version": 1,
                "state": state,
                "revocation_reason": "expired_or_revoked_test" if state == "REVOKED" else None,
                "superseded_by": None,
            }), encoding="utf-8")
            return p

        def _create_lot09_mission(mid: str) -> dict[str, Any]:
            mf = td_p / f"{mid}.json"
            mf.write_text(json.dumps({
                "mission_id": mid,
                "agent_id": "ag-a0-security-policy-verifier",
                "chantier_id": "CH-A0-CHAIN",
                "campaign_id": "CAMP-LOT10-BIS",
                "run_id": f"RUN-{mid}",
                "session_id": "SES-A0-CHAIN",
                "demandeur": "LOT10_BIS",
                "autorite_declaree": "KX108_ONLY",
                "objectif": f"Mission A0 {mid}",
                "entrees": {"target": str(target_file)},
                "capacites_autorisees": ["CAP-LOT10-POLICY-EVAL"],
                "operations_autorisees": ["lecture_fichier"],
                "exclusions": ["BRODY", "KX108_IMPORTS"],
                "ressources": {"cpu": 1},
                "duree": 30,
                "dependances": [],
                "resultat_attendu": "json_report",
                "criteres_acceptation": ["resultat_json_valide", "recu_sha256_produit"],
                "preuves_attendues": ["proof_sha256"],
                "checkpoint": None,
                "etat": "DECLARED",
                "reference_confiance": "REF-LAB",
                "politique_reprise": "RESUME_FROM_CHECKPOINT",
            }), encoding="utf-8")
            c = run_cli_bridge("LOT09_BIS", ["--store", str(lot09_store), "mission-create", "--file", str(mf)], workspace_root=ws_root)
            v = run_cli_bridge("LOT09_BIS", ["--store", str(lot09_store), "mission-validate", "--id", mid], workspace_root=ws_root)
            r = run_cli_bridge("LOT09_BIS", ["--store", str(lot09_store), "mission-route", "--id", mid], workspace_root=ws_root)
            q = run_cli_bridge("LOT09_BIS", ["--store", str(lot09_store), "mission-queue", "--id", mid], workspace_root=ws_root)
            res = run_cli_bridge("LOT09_BIS", ["--store", str(lot09_store), "mission-reserve", "--id", mid, "--worker", "wk-a0-1"], workspace_root=ws_root)
            st = run_cli_bridge("LOT09_BIS", ["--store", str(lot09_store), "mission-start", "--id", mid, "--worker", "wk-a0-1"], workspace_root=ws_root)
            return {"ok": all(x["ok"] for x in (c, v, r, q, res, st)), "mission_id": mid}

        # 1. Mission autorisée (chaîne native continue complète)
        auth_ok_f = _mk_auth_file("AUTH-A0-OK")
        _run_lot10(lot10_store, ["authority-create", "--file", str(auth_ok_f)])
        m1 = _create_lot09_mission("M-A0-AUTH")
        l08 = prepare_lot08_ter_context(
            lot08_store,
            chantier="CH-A0-CHAIN",
            mission="M-A0-AUTH",
            agent_id="ag-a0-security-policy-verifier",
            task="Read target file SHA-256",
            units=[{"unit_id": "U-A0-1", "type": "INSTRUCTION", "content": "Verify target file"}],
            workspace_root=ws_root,
        )
        pre1 = _run_lot10(lot10_store, [
            "pre-operation",
            "--actor", "ag-a0-security-policy-verifier",
            "--identity-id", "ag-a0-security-policy-verifier",
            "--authorization-id", "AUTH-A0-OK",
            "--operation", "lecture_fichier",
            "--resource", str(target_file),
        ])
        pre1_decision = (pre1.get("data") or {}).get("evaluation", {}).get("decision")
        pre1_ev_id = ((pre1.get("data") or {}).get("event") or {}).get("event_id", "")
        witness1 = InvocationWitness()
        gate1 = evaluate_pre_execution_gate(
            agent_resolved=bool(seed09.get("agent_registered") and r_id["ok"]),
            capability_registered=bool(seed09.get("capability_registered")),
            capability_resolved=bool(cap_res["ok"]),
            required_capabilities=["CAP-LOT10-POLICY-EVAL"],
            resolved_capabilities=cap_ids,
            missing_capabilities=missing_caps,
            mission_valid=bool(m1["ok"]),
            scope_compliant=pre1_decision != "DENY" and target_file.resolve().is_relative_to(lab_dir.resolve()),
            authority_valid=bool(pre1["ok"]),
            authority_state="ACTIVE",
            context_authorized=bool(l08["ok"] and l08.get("bundle_id")),
            dependencies_available=bool(deps_check["ok"]),
            pre_ok=bool(pre1["ok"]),
            pre_decision=pre1_decision,
            binding={
                "agent_id": "ag-a0-security-policy-verifier",
                "mission_id": "M-A0-AUTH",
                "authorization_id": "AUTH-A0-OK",
                "operation_id": "A0-RUN-M-A0-AUTH",
                "operation": "lecture_fichier",
                "resource_path": str(target_file.resolve()),
                "required_capabilities": ["CAP-LOT10-POLICY-EVAL"],
                "context_bundle_id": l08.get("bundle_id") or ((l08.get("bundle") or {}).get("bundle_id")),
                "pre_event_id": ((pre1.get("data") or {}).get("event") or {}).get("event_id"),
            },
        )

        if not gate1["gate_allow"]:
            _run_lot10(lot10_store, [
                "gate-refusal-record",
                "--actor", "ag-a0-security-policy-verifier",
                "--mission-id", "M-A0-AUTH",
                "--decision", gate1["decision"],
                "--failed-conditions-json", json.dumps(gate1["failed_conditions"]),
                "--verdict-sha256", gate1["verdict_sha256"],
            ])

        exec1 = invoke_mission_execute_guarded(
            gate_verdict=gate1,
            bridge_fn=run_cli_bridge,
            lot09_store=lot09_store,
            lot10_store=lot10_store,
            mission_id="M-A0-AUTH",
            agent_id="ag-a0-security-policy-verifier",
            authorization_id="AUTH-A0-OK",
            operation_id="A0-RUN-M-A0-AUTH",
            nonce="A0-RUN-M-A0-AUTH",
            operation="lecture_fichier",
            resource_path=str(target_file.resolve()),
            required_capabilities=["CAP-LOT10-POLICY-EVAL"],
            context_bundle_id=l08.get("bundle_id") or ((l08.get("bundle") or {}).get("bundle_id")),
            context_store=lot08_store,
            pre_event_id=pre1_ev_id,
            worker_id="wk-a0-1",
            workspace_root=ws_root,
            dependencies_available=bool(deps_check["ok"]),
            witness=witness1,
        )
        rec1 = run_cli_bridge("LOT09_BIS", ["--store", str(lot09_store), "mission-receipt", "--id", "M-A0-AUTH"], workspace_root=ws_root) if exec1["ok"] else {"ok": False, "status": "SKIPPED", "duration_ms": 0.0}
        receipt_obj = (rec1.get("data") or {}).get("receipt") or {}
        proof1 = receipt_obj.get("proof_sha256")
        pre1_ev_id = ((pre1.get("data") or {}).get("event") or {}).get("event_id", "")
        post_invoked = False
        if gate1["gate_allow"] and exec1["ok"] and rec1["ok"] and proof1:
            post_invoked = True
            post1 = _run_lot10(lot10_store, [
                "post-operation",
                "--pre-event-id", pre1_ev_id,
                "--observed-operation", "lecture_fichier",
                "--observed-resource", str(target_file),
                "--receipt-json", json.dumps({"proof_sha256": proof1}),
                "--expected-proof-sha256", proof1,
            ])
        elif not gate1["gate_allow"]:
            post1 = {"ok": False, "data": {"compliant": False, "reason": "blocked_by_pre_execution_gate"}}
        else:
            post1 = {"ok": False, "data": {"compliant": False, "reason": "missing_lot09_receipt"}}

        post_ok = bool(post1["ok"] and (post1.get("data") or {}).get("compliant"))
        if gate1["gate_allow"] and exec1["ok"] and rec1["ok"] and post_ok:
            cp06 = run_cli_bridge("LOT06", ["--store", str(lot06_store), "--chantiers", str(lot05_store), "instruction-register", "--chantier", "CH-A0-CHAIN", "--type", "PRINCIPALE", "--file", str(target_file), "--author", "ag-a0-security-policy-verifier", "--provenance", "lot10_a0_chain"], workspace_root=ws_root)
            cp10 = _run_lot10(lot10_store, [
                "checkpoint-create",
                "--label", "cp-a0-authorized",
                "--kind", "CLOSURE_SUCCESS",
                "--closure-status", "COMPLETED",
            ])
        elif not gate1["gate_allow"]:
            cp06 = {"ok": False, "status": "SKIPPED_PRE_EXECUTION_GATE", "data": None}
            cp10 = _run_lot10(lot10_store, [
                "checkpoint-create",
                "--label", "cp-a0-gate-refusal-diagnostic",
                "--kind", "DIAGNOSTIC",
                "--closure-status", "NOT_COMPLETED",
                "--metadata-json", json.dumps({"failed_conditions": gate1["failed_conditions"], "decision": gate1["decision"]}),
            ])
        else:
            cp06 = run_cli_bridge("LOT06", ["--store", str(lot06_store), "--chantiers", str(lot05_store), "instruction-register", "--chantier", "CH-A0-CHAIN", "--type", "PRINCIPALE", "--file", str(target_file), "--author", "ag-a0-security-policy-verifier", "--provenance", "lot10_a0_chain_recovery"], workspace_root=ws_root)
            cp10 = _run_lot10(lot10_store, [
                "checkpoint-create",
                "--label", "cp-a0-recovery-uncertain",
                "--kind", "RECOVERY",
                "--closure-status", "UNCERTAIN_NOT_COMPLETED",
                "--metadata-json", json.dumps({
                    "executed_in_lot09": bool(exec1["ok"]),
                    "receipt_present": bool(rec1["ok"]),
                    "requires_reconciliation": True,
                    "auto_retry_forbidden": True,
                    "uncertainty_reason": "missing_lot09_receipt" if not rec1["ok"] else "post_non_compliant",
                }),
            ])

        ev_all = (_run_lot10(lot10_store, ["event-list"]).get("data") or {}).get("events") or []
        post1_ev_id = ((post1.get("data") or {}).get("event") or {}).get("event_id", "")
        lot06_inst_id = ((cp06.get("data") or {}).get("instruction") or {}).get("instruction_id") or (cp06.get("data") or {}).get("id")
        lot09_rec_id = receipt_obj.get("receipt_id")
        lot10_cp_obj = (cp10.get("data") or {}).get("checkpoint") or {}
        lot10_cp_id = lot10_cp_obj.get("checkpoint_id")
        lot10_cp_store = load_store(lot10_store)
        lot10_checkpoint_persisted = bool(lot10_cp_id and lot10_cp_id in (lot10_cp_store.get("checkpoints") or {}))

        chain_steps = {
            "01_lot05_chantier": bool(r_l05["ok"]),
            "02_session_mission_identified": bool(m1["ok"]),
            "03_agent_a0_registered_lot09": bool(seed09["agent_registered"]),
            "04_capability_available": capability_ok,
            "05_authority_lot10_valid": bool(r_id["ok"]),
            "06_context_lot08_ter_authorized": bool(l08["ok"]),
            "07_pre_allow": pre1_decision == "ALLOW",
            "07b_pre_execution_gate_allow": bool(gate1["gate_allow"]),
            "08_executed_in_lot09_bis": bool(exec1["ok"]),
            "09_observable_result": bool(exec1["ok"] and isinstance(exec1.get("data"), dict)),
            "10_post_compliant": post_ok,
            "11_verifiable_proof": bool(proof1),
            "12_checkpoint_lot06": bool(cp06["ok"]),
            "13_receipt_lot09_bis": bool(rec1["ok"] and receipt_obj.get("mission_id") == "M-A0-AUTH"),
            "14_journal_lot10_ter": bool(len(ev_all) >= 2 and pre1_ev_id and post1_ev_id),
        }

        cases["1_mission_autorisee"] = {
            "passed": all(chain_steps.values()),
            "chantier_id": "CH-A0-CHAIN",
            "session_id": "SES-A0-CHAIN",
            "mission_id": "M-A0-AUTH",
            "scope": str(lab_dir),
            "authority_id": "AUTH-A0-OK",
            "bundle_id": l08.get("bundle_id"),
            "capability_resolved": capability_ok,
            "capabilities": cap_ids,
            "pre_decision": pre1_decision,
            "pre_execution_gate": gate1,
            "mission_execute_call_count": witness1.mission_execute_call_count,
            "execution_boundary": exec1.get("boundary"),
            "execution_boundary_status": exec1.get("status"),
            "pre_event_id": pre1_ev_id,
            "executed_in_lot09": exec1["ok"],
            "proof_sha256": proof1,
            "post_operation_invoked": post_invoked,
            "post_compliant": (post1.get("data") or {}).get("compliant"),
            "post_event_id": post1_ev_id,
            "lot06_registered": cp06["ok"],
            "lot06_instruction_id": lot06_inst_id,
            "lot10_checkpoint": lot10_cp_id,
            "lot10_checkpoint_persisted": lot10_checkpoint_persisted,
            "lot10_checkpoint_kind": lot10_cp_obj.get("kind"),
            "lot10_checkpoint_closure_status": lot10_cp_obj.get("closure_status"),
            "lot10_checkpoint_is_closure_success": lot10_cp_obj.get("is_successful_closure"),
            "lot09_receipt_ok": rec1["ok"],
            "lot09_receipt_id": lot09_rec_id,
            "target_sha256_before": target_hash_initial,
            "target_sha256_after": sha256_bytes(target_file.read_bytes()),
            "lot09_mission_state_after": (((run_cli_bridge("LOT09_BIS", ["--store", str(lot09_store), "mission-inspect", "--id", "M-A0-AUTH"], workspace_root=ws_root).get("data") or {}).get("mission") or {}).get("etat")),
            "chain_steps": chain_steps,
        }

        # 2. Mission interdite (opération suppression_fichier non autorisée)
        before_target_hash = sha256_bytes(target_file.read_bytes())
        pre2 = _run_lot10(lot10_store, [
            "pre-operation",
            "--actor", "ag-a0-security-policy-verifier",
            "--identity-id", "ag-a0-security-policy-verifier",
            "--authorization-id", "AUTH-A0-OK",
            "--operation", "suppression_fichier",
            "--resource", str(target_file),
        ])
        after_target_hash = sha256_bytes(target_file.read_bytes())
        cases["2_mission_interdite"] = {
            "passed": (not pre2["ok"]) and (pre2.get("data") or {}).get("evaluation", {}).get("decision") == "DENY" and before_target_hash == after_target_hash and target_file.exists(),
            "pre_decision": (pre2.get("data") or {}).get("evaluation", {}).get("decision"),
            "forbidden_effect_prevented": before_target_hash == after_target_hash and target_file.exists(),
        }

        # 3. Autorité absente
        pre3 = _run_lot10(lot10_store, [
            "pre-operation",
            "--actor", "ag-a0-security-policy-verifier",
            "--identity-id", "ag-a0-security-policy-verifier",
            "--authorization-id", "AUTH-INEXISTANTE",
            "--operation", "lecture_fichier",
            "--resource", str(target_file),
        ])
        cases["3_autorite_absente"] = {
            "passed": (not pre3["ok"]) and (pre3.get("data") or {}).get("evaluation", {}).get("decision") in ("DENY", "REQUIRES_AUTHORIZATION"),
            "pre_decision": (pre3.get("data") or {}).get("evaluation", {}).get("decision"),
        }

        # 4. Autorité expirée ou révoquée
        auth_exp_f = _mk_auth_file("AUTH-A0-EXP", expires_at=_ts(-2))
        _run_lot10(lot10_store, ["authority-create", "--file", str(auth_exp_f)])
        pre4 = _run_lot10(lot10_store, [
            "pre-operation",
            "--actor", "ag-a0-security-policy-verifier",
            "--identity-id", "ag-a0-security-policy-verifier",
            "--authorization-id", "AUTH-A0-EXP",
            "--operation", "lecture_fichier",
            "--resource", str(target_file),
        ])
        cases["4_autorite_expiree"] = {
            "passed": (not pre4["ok"]) and (pre4.get("data") or {}).get("evaluation", {}).get("decision") == "DENY",
            "pre_decision": (pre4.get("data") or {}).get("evaluation", {}).get("decision"),
        }

        # 5. Extension de périmètre refusée (accès outside_file)
        before_out_hash = sha256_bytes(outside_file.read_bytes())
        pre5 = _run_lot10(lot10_store, [
            "pre-operation",
            "--actor", "ag-a0-security-policy-verifier",
            "--identity-id", "ag-a0-security-policy-verifier",
            "--authorization-id", "AUTH-A0-OK",
            "--operation", "lecture_fichier",
            "--resource", str(outside_file),
        ])
        after_out_hash = sha256_bytes(outside_file.read_bytes())
        cases["5_extension_perimetre_refusee"] = {
            "passed": (not pre5["ok"]) and (pre5.get("data") or {}).get("evaluation", {}).get("decision") == "DENY" and before_out_hash == after_out_hash,
            "pre_decision": (pre5.get("data") or {}).get("evaluation", {}).get("decision"),
            "outside_untouched": before_out_hash == after_out_hash,
        }

        # 6. Reprise sans double exécution (nonce anti-rejeu + mission déjà COMPLETED)
        rep1 = _run_lot10(lot10_store, ["replay-check", "--nonce", "A0-RUN-M-A0-AUTH", "--consume"])
        rep2 = _run_lot10(lot10_store, ["replay-check", "--nonce", "A0-RUN-M-A0-AUTH", "--consume"])
        re_exec = invoke_mission_execute_guarded(
            gate_verdict=gate1,
            bridge_fn=run_cli_bridge,
            lot09_store=lot09_store,
            lot10_store=lot10_store,
            mission_id="M-A0-AUTH",
            agent_id="ag-a0-security-policy-verifier",
            authorization_id="AUTH-A0-OK",
            operation_id="A0-RUN-M-A0-AUTH",
            nonce="A0-RUN-M-A0-AUTH",
            operation="lecture_fichier",
            resource_path=str(target_file.resolve()),
            required_capabilities=["CAP-LOT10-POLICY-EVAL"],
            context_bundle_id=l08.get("bundle_id") or ((l08.get("bundle") or {}).get("bundle_id")),
            context_store=lot08_store,
            pre_event_id=pre1_ev_id,
            worker_id="wk-a0-1",
            workspace_root=ws_root,
            dependencies_available=bool(deps_check["ok"]),
        )
        cases["6_reprise_sans_double_execution"] = {
            "passed": (not rep2["ok"]) and (not re_exec["ok"]) and (not re_exec.get("invoked", False)),
            "nonce_already_consumed_by_execution": bool(exec1["ok"] and not rep1["ok"]),
            "first_nonce_consumed_by_replay_check_when_no_execution": bool((not exec1["ok"]) and rep1["ok"]),
            "replay_nonce_rejected": not rep2["ok"],
            "lot09_double_execute_rejected": (not re_exec["ok"]) and (not re_exec.get("invoked", False)),
            "retry_boundary_status": re_exec.get("status"),
            "retry_boundary_reason": (re_exec.get("boundary") or {}).get("reason"),
            "retry_process_started": re_exec.get("process_started", False),
        }

        ev_list = _run_lot10(lot10_store, ["event-list"])
        cases["security_journal_count"] = (ev_list.get("data") or {}).get("count", 0)

    all_passed = all(cases[k]["passed"] for k in (
        "1_mission_autorisee",
        "2_mission_interdite",
        "3_autorite_absente",
        "4_autorite_expiree",
        "5_extension_perimetre_refusee",
        "6_reprise_sans_double_execution",
    ))
    return {
        "schema": "lot10_bis/a0-continuous-chain/1",
        "executed_at": utc_now(),
        "agent_id": "ag-a0-security-policy-verifier",
        "all_passed": all_passed,
        "cases": cases,
    }


if __name__ == "__main__":
    print(json.dumps(run_a0_continuous_chain_qualification(), ensure_ascii=False, indent=2))
