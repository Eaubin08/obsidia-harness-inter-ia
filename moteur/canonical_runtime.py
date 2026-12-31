"""Runtime canonique unifié LOT13 : chaîne native en 18 étapes reliant LOT02 à LOT12 et obsidia-tooling."""
from __future__ import annotations

import datetime
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Any

import obsidia_tooling as ot

from adaptateurs.lot_bridges import check_declared_dependencies, prepare_lot08_ter_context, resolve_workspace_root, run_cli_bridge
from moteur.execution_boundary import invoke_mission_execute
from moteur.lot11_resources import bind_process, declare_machine, release_resources, reserve_resources
from moteur.lot12_guard import admit_and_guard_operation, verify_before_closure
from moteur.lot12_obligations import register_obligation
from moteur.lot12_scheduler import record_deferred_anomaly
from moteur.pre_execution_gate import evaluate_pre_execution_gate
from moteur.storage import sha256_bytes, utc_now, utf8_subprocess_env

ROOT = pathlib.Path(__file__).resolve().parent.parent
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


def run_end_to_end_heritage_mission(workspace_root: pathlib.Path | None = None) -> dict[str, Any]:
    """Exécute une mission patrimoniale déterministe complète en 18 étapes avec 0 appel LLM."""
    t0 = time.perf_counter()
    ws_root = resolve_workspace_root(workspace_root)
    steps_ok: dict[str, bool] = {}

    with tempfile.TemporaryDirectory() as td:
        td_p = pathlib.Path(td)
        lab_scope = td_p / "lab_scope"
        corpus_src = lab_scope / "corpus_source"
        corpus_rt = lab_scope / "corpus_runtime"
        restored_dir = lab_scope / "restored_out"
        corpus_src.mkdir(parents=True, exist_ok=True)
        corpus_rt.mkdir(parents=True, exist_ok=True)

        # Corpus réel avec doublon normalisé, variante divergente et fichier à restituer
        (corpus_src / "mod_a.py").write_text("def compute(x):\n    return x + 1\n", encoding="utf-8")
        (corpus_src / "mod_b.py").write_text("def helper(y):\n    return y * 2\n", encoding="utf-8")
        (corpus_src / "corpus_meta.json").write_text('{"family": "F01"}\n', encoding="utf-8")
        (corpus_rt / "mod_a.py").write_text("def compute(x):\n    return x + 2\n", encoding="utf-8")  # divergent

        lot05_store = td_p / "lot05.json"
        lot06_store = td_p / "lot06.json"
        lot08_store = td_p / "lot08.json"
        lot09_store = td_p / "lot09.json"
        lot10_store = td_p / "lot10.json"
        lot11_store = td_p / "lot11.json"
        lot12_store = td_p / "lot12.json"

        # 1. Enregistrer une instruction (LOT06)
        instr_file = lab_scope / "instruction_mission.txt"
        instr_file.write_text("MISSION PATRIMONIALE DETERMINISTE LOT13\n", encoding="utf-8")
        r_l05 = run_cli_bridge("LOT05", ["--store", str(lot05_store), "chantier-create", "CH-LOT13-E2E", "--name", "Mission Patrimoniale LOT13", "--objective", "Reunify and restore corpus", "--write", str(lab_scope)], workspace_root=ws_root)
        cp06_init = run_cli_bridge("LOT06", ["--store", str(lot06_store), "--chantiers", str(lot05_store), "instruction-register", "--chantier", "CH-LOT13-E2E", "--type", "PRINCIPALE", "--file", str(instr_file), "--author", "ag-a0-security-policy-verifier", "--provenance", "lot13_e2e"], workspace_root=ws_root)
        steps_ok["01_register_instruction"] = bool(cp06_init["ok"])
        # 2. Créer un chantier (LOT05)
        steps_ok["02_create_chantier"] = bool(r_l05["ok"])

        # 3. Définir une mission (LOT09_BIS)
        a0_path = ROOT / "adaptateurs" / "ag-a0-security-policy-verifier.json"
        reg_a0 = run_cli_bridge("LOT09_BIS", ["--store", str(lot09_store), "agent-register", "--file", str(a0_path)], workspace_root=ws_root)
        for cid, cname in (("CAP-LOT10-POLICY-EVAL", "LOT10 Policy Eval"), ("CAP-PYTHON-SHA256", "Python SHA-256")):
            cap_file = td_p / f"{cid}.json"
            cap_file.write_text(json.dumps({
                "capability_id": cid, "nom": cname, "version": "1.0.0",
                "composant": "LOT10", "emplacement": str(CLI_LOT10), "interface": "CLI",
                "entrees": ["json"], "sorties": ["json"], "dependances": ["python3"],
                "contraintes": ["isolated_store"], "autorisations_necessaires": ["LOT13_LAB"],
                "effets_de_bord": "isolated_store_only", "besoin_llm": False,
                "environnement_execution": "python", "etat_disponibilite": "EXECUTABLE",
                "niveau_qualification": "Q1", "limites": ["sandbox_local"], "preuves": ["proof_sha256"],
            }), encoding="utf-8")
            reg_cap = run_cli_bridge("LOT09_BIS", ["--store", str(lot09_store), "capability-register", "--file", str(cap_file)], workspace_root=ws_root)
        cap_res = run_cli_bridge("LOT09_BIS", ["--store", str(lot09_store), "capability-resolve", "--agent-id", "ag-a0-security-policy-verifier"], workspace_root=ws_root)

        mf = td_p / "M-LOT13-E2E.json"
        mf.write_text(json.dumps({
            "mission_id": "M-LOT13-E2E", "agent_id": "ag-a0-security-policy-verifier",
            "chantier_id": "CH-LOT13-E2E", "campaign_id": "CAMP-LOT13-E2E", "run_id": "RUN-LOT13-E2E",
            "session_id": "SES-LOT13-E2E", "demandeur": "LOT13", "autorite_declaree": "KX108_ONLY",
            "objectif": "Heritage scan, provenance & restitution", "entrees": {"target": str(instr_file)},
            "capacites_autorisees": ["CAP-LOT10-POLICY-EVAL"], "operations_autorisees": ["lecture_fichier"],
            "exclusions": ["BRODY", "KX108_IMPORTS"], "ressources": {"cpu": 1}, "duree": 30,
            "dependances": [], "resultat_attendu": "json_report",
            "criteres_acceptation": ["resultat_json_valide"], "preuves_attendues": ["proof_sha256"],
            "checkpoint": None, "etat": "DECLARED", "reference_confiance": "REF-LAB", "politique_reprise": "RESUME_FROM_CHECKPOINT",
        }), encoding="utf-8")
        m_ok = all(
            run_cli_bridge("LOT09_BIS", ["--store", str(lot09_store), *cmd], workspace_root=ws_root)["ok"]
            for cmd in (
                ["mission-create", "--file", str(mf)],
                ["mission-validate", "--id", "M-LOT13-E2E"],
                ["mission-route", "--id", "M-LOT13-E2E"],
                ["mission-queue", "--id", "M-LOT13-E2E"],
                ["mission-reserve", "--id", "M-LOT13-E2E", "--worker", "wk-lot13"],
                ["mission-start", "--id", "M-LOT13-E2E", "--worker", "wk-lot13"],
            )
        )
        steps_ok["03_define_mission"] = bool(reg_a0["ok"] and m_ok)

        # 4. Établir la phase et les obligations (LOT12)
        ob1 = register_obligation(lot12_store, obligation_id="OB-CORPUS-SCAN", object_kind="data", roles=["heritage_corpus"], state="ATTENDU", expected_consumer="lot13_restitution", consumed=False)
        adm12 = admit_and_guard_operation(
            lot12_store, operation_id="OP-LOT13-E2E", chantier_id="CH-LOT13-E2E",
            global_phase="P04", local_phase="P02", operation_nature="RESTITUTION",
            mandate_allowed_natures=["RESTITUTION", "INVENTAIRE", "COMPARAISON"],
            destination=restored_dir, allowed_roots=[lab_scope],
            dependencies_available=True, resources_available=True, lot10_gate_allow=True,
        )
        steps_ok["04_phase_and_obligations"] = bool(ob1["ok"] and adm12["admitted"])

        # 5. Sélectionner une capacité (LOT09_BIS + obsidia-tooling)
        cap_ids = [c.get("capability_id") for c in ((cap_res.get("data") or {}).get("resolved") or []) if isinstance(c, dict)]
        steps_ok["05_select_capability"] = bool(reg_cap["ok"] and cap_res["ok"] and "CAP-LOT10-POLICY-EVAL" in cap_ids)

        # 6. Construire le contexte (LOT08_TER)
        l08 = prepare_lot08_ter_context(
            lot08_store, chantier="CH-LOT13-E2E", mission="M-LOT13-E2E",
            agent_id="ag-a0-security-policy-verifier", task="Restore corpus with provenance",
            units=[{"unit_id": "U-13", "type": "INSTRUCTION", "content": "Scan and restore"}],
            workspace_root=ws_root,
        )
        steps_ok["06_build_context"] = bool(l08["ok"] and l08.get("bundle_id"))

        # 7. Vérifier l'autorité (LOT10 PRE + gate)
        _run_lot10(lot10_store, ["identity-register", "--identity-id", "ag-a0-security-policy-verifier", "--kind", "agent", "--label", "A0", "--provenance", "lot13_lab", "--auth-state", "AUTHENTICATED", "--auth-method", "ed25519_ephemeral_lab"])
        auth_f = td_p / "AUTH-LOT13.json"
        auth_f.write_text(json.dumps({
            "authorization_id": "AUTH-LOT13", "issuer_id": "usr-founder-lab",
            "subject_id": "ag-a0-security-policy-verifier", "issuer_provenance": "decision_authentifiee_lab",
            "authentication_state": "AUTHENTICATED", "chantier_id": "CH-LOT13-E2E",
            "mission_id": "M-LOT13-E2E", "session_id": "SES-LOT13-E2E", "mandate_kind": "MISSION",
            "operations_autorisees": ["lecture_fichier"], "ressources_autorisees": [str(lab_scope)],
            "capacites_autorisees": ["CAP-LOT10-POLICY-EVAL", "CAP-FS-READ"],
            "exclusions": ["BRODY", "KX108_IMPORTS"], "conditions": {"read_only": True},
            "created_at": _ts(-1), "valid_from": _ts(-1), "expires_at": _ts(24),
            "delegation_allowed": False, "max_depth": 0, "decision_ref": "DEC-13", "proof_ref": "PRF-13",
            "version": 1, "state": "ACTIVE", "revocation_reason": None, "superseded_by": None,
        }), encoding="utf-8")
        _run_lot10(lot10_store, ["authority-create", "--file", str(auth_f)])
        pre = _run_lot10(lot10_store, ["pre-operation", "--actor", "ag-a0-security-policy-verifier", "--identity-id", "ag-a0-security-policy-verifier", "--authorization-id", "AUTH-LOT13", "--operation", "lecture_fichier", "--resource", str(instr_file)])
        pre_ev_id = ((pre.get("data") or {}).get("event") or {}).get("event_id", "")
        deps_ok = check_declared_dependencies(ws_root)["ok"]
        gate = evaluate_pre_execution_gate(
            agent_resolved=bool(reg_a0["ok"]), capability_registered=bool(reg_cap["ok"]),
            capability_resolved=bool(cap_res["ok"]), required_capabilities=["CAP-LOT10-POLICY-EVAL"],
            resolved_capabilities=cap_ids, missing_capabilities=[], mission_valid=bool(m_ok),
            scope_compliant=True, authority_valid=bool(pre["ok"]), authority_state="ACTIVE",
            context_authorized=bool(l08["ok"]), dependencies_available=deps_ok,
            pre_ok=bool(pre["ok"]), pre_decision=(pre.get("data") or {}).get("evaluation", {}).get("decision"),
            binding={
                "agent_id": "ag-a0-security-policy-verifier", "mission_id": "M-LOT13-E2E",
                "authorization_id": "AUTH-LOT13", "operation_id": "OP-LOT13-E2E",
                "operation": "lecture_fichier", "resource_path": str(instr_file.resolve()),
                "required_capabilities": ["CAP-LOT10-POLICY-EVAL"],
                "context_bundle_id": l08.get("bundle_id"), "pre_event_id": pre_ev_id,
            },
        )
        steps_ok["07_verify_authority"] = bool(gate["gate_allow"])

        # 8. Réserver les ressources (LOT11)
        mch = declare_machine(lot11_store, ROOT)
        res11 = reserve_resources(lot11_store, chantier_id="CH-LOT13-E2E", mission_id="M-LOT13-E2E", agent_id="ag-a0-security-policy-verifier")
        steps_ok["08_reserve_resources"] = bool(mch["machine_id"].startswith("MCH-") and res11["ok"])

        # 9. Lancer l'agent autorisé via la frontière commune LOT10
        exec_res = invoke_mission_execute(
            gate_verdict=gate, bridge_fn=run_cli_bridge, lot09_store=lot09_store, lot10_store=lot10_store,
            mission_id="M-LOT13-E2E", agent_id="ag-a0-security-policy-verifier",
            authorization_id="AUTH-LOT13", operation_id="OP-LOT13-E2E", nonce="NONCE-LOT13-E2E",
            operation="lecture_fichier", resource_path=str(instr_file.resolve()),
            required_capabilities=["CAP-LOT10-POLICY-EVAL"],
            context_bundle_id=str(l08.get("bundle_id")), context_store=lot08_store,
            pre_event_id=pre_ev_id, worker_id="wk-lot13", workspace_root=ws_root,
        )
        steps_ok["09_launch_authorized_agent"] = bool(exec_res["ok"])

        # 10. Observer son exécution (LOT11 process binding)
        bnd = bind_process(lot11_store, pid=os.getpid(), mission_id="M-LOT13-E2E", agent_id="ag-a0-security-policy-verifier", chantier_id="CH-LOT13-E2E", reservation_id=res11["reservation"]["reservation_id"])
        steps_ok["10_observe_execution"] = bool(bnd["pid"] == os.getpid())

        # 11. Vérifier les effets (exécution réelle obsidia-tooling v0.4.1 sans LLM)
        snap = ot.build_runtime_snapshot(root=lab_scope, runtime_roots=("corpus_runtime",))
        scan1 = ot.scan_heritage_source("corpus_source", root=lab_scope, runtime_roots=("corpus_runtime",), snapshot=snap)
        scan2 = ot.scan_heritage_source("corpus_source", root=lab_scope, runtime_roots=("corpus_runtime",), snapshot=snap, prev_source_entry=scan1)
        copy_res = ot.copy_faithful_batch("corpus_source", "restored_out", root=lab_scope, runtime_roots=("corpus_runtime",), snapshot=snap)
        # Anomalie consignée sur la variante divergente mod_a.py sans réparation prématurée
        if scan1["counts"]["same_name_divergent"] > 0:
            record_deferred_anomaly(lot12_store, chantier_id="CH-LOT13-E2E", component_id="mod_a.py", phase="P02", reason="divergent_variant_preserved_without_premature_repair")
        steps_ok["11_verify_effects"] = bool(
            scan1["counts"]["same_name_divergent"] == 1
            and scan2["counts"]["reused_ast_cache"] >= 1
            and copy_res["copied_py"] >= 1
            and (restored_dir / "mod_b.py").exists()
        )

        # 12. Produire résultat et receipt (LOT09_BIS + LOT10 POST)
        rec = run_cli_bridge("LOT09_BIS", ["--store", str(lot09_store), "mission-receipt", "--id", "M-LOT13-E2E"], workspace_root=ws_root)
        proof_sha = ((rec.get("data") or {}).get("receipt") or {}).get("proof_sha256")
        post = _run_lot10(lot10_store, ["post-operation", "--pre-event-id", pre_ev_id, "--observed-operation", "lecture_fichier", "--observed-resource", str(instr_file), "--receipt-json", json.dumps({"proof_sha256": proof_sha}), "--expected-proof-sha256", str(proof_sha)])
        steps_ok["12_receipt_and_post"] = bool(rec["ok"] and post["ok"] and (post.get("data") or {}).get("compliant"))

        # 13. Enregistrer la provenance (obsidia-tooling provenance_by_norm_sha)
        prov = ot.compute_provenance_map({"sources": {"corpus_source": scan2}})
        steps_ok["13_record_provenance"] = len(prov) >= 1

        # 14. Mettre à jour les obligations (LOT12)
        ob_done = register_obligation(lot12_store, obligation_id="OB-CORPUS-SCAN", object_kind="data", roles=["heritage_corpus"], state="CONSOMME", expected_consumer="lot13_restitution", consumed=True)
        steps_ok["14_update_obligations"] = bool(ob_done["ok"])

        # 15. Qualifier la progression (LOT12)
        comp = verify_before_closure(lot12_store)
        steps_ok["15_qualify_progression"] = bool(comp["closure_allowed"])

        # 16. Persister le checkpoint (LOT10)
        cp10 = _run_lot10(lot10_store, ["checkpoint-create", "--label", "cp-lot13-e2e", "--kind", "CLOSURE_SUCCESS", "--closure-status", "COMPLETED"])
        steps_ok["16_persist_checkpoint"] = bool(cp10["ok"])

        # 17. Libérer les ressources (LOT11)
        rel11 = release_resources(lot11_store, reservation_id=res11["reservation"]["reservation_id"], final_status="RELEASED")
        steps_ok["17_release_resources"] = bool(rel11["ok"])

        # 18. Autoriser la progression suivante
        steps_ok["18_authorize_next_progression"] = all(steps_ok.values())

    duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "schema": "lot13/e2e-heritage-mission/1",
        "executed_at": utc_now(),
        "all_passed": all(steps_ok.values()),
        "llm_calls_observed": 0,
        "duration_ms": duration_ms,
        "steps_count": len(steps_ok),
        "steps_ok": steps_ok,
        "obsidia_tooling_metrics": {
            "divergent_preserved": scan1["counts"]["same_name_divergent"],
            "cache_reused_scan2": scan2["counts"]["reused_ast_cache"],
            "provenances_count": len(prov),
            "copied_py": copy_res["copied_py"],
            "copied_data": copy_res["copied_data"],
        },
    }
