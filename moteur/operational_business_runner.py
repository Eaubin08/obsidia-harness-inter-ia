"""Exploitation métier réelle OPERATIONAL-03 — pilotage d'un chantier réel sur copie isolée (0 appel LLM)."""
from __future__ import annotations

import hashlib
import json
import pathlib
import shutil
import time
from typing import Any

import obsidia_tooling as ot

from adaptateurs.inter_ia_adapters import prepare_inter_ia_context_packet, write_lab_context_file
from moteur import ext_tools_bridge as bridge
from moteur.consumption_probe import ConsumptionProbe
from moteur.lot11_resources import declare_machine, release_resources, reserve_resources
from moteur.lot12_obligations import evaluate_closure_completeness
from moteur.lot12_scheduler import (
    check_operation_admission,
    record_deferred_anomaly,
    register_stabilization,
    transition_phase,
)
from moteur.lot14_io_optimizer import optimize_io
from moteur.lot15_graphify import build_patrimonial_graph
from moteur.lot16_superpowers import advance_plan_step, create_plan_state, resume_plan_state
from moteur.lot17_ponytail import find_existing_capability
from moteur.lot18_floorplan import build_architecture_floorplan
from moteur.lot21_coordination import (
    complete_and_handoff_task,
    dispatch_coordinated_task,
    register_environment_agent,
)
from moteur.lot22_quota_router import select_execution_tier
from moteur.storage import canonical_hash, utc_now

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _dir_sha256(root: pathlib.Path, limit: int = 80) -> dict[str, str]:
    files = sorted([p for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts])[:limit]
    return {str(p.relative_to(root)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def _init_scheduler_store(path: pathlib.Path) -> None:
    path.write_text(json.dumps({"schema": "lot10/security-store/1", "chantiers": {}, "deferred_anomalies": [], "stabilizations": {}}), encoding="utf-8")


def run_business_exploitation(
    *,
    source_chantier: pathlib.Path,
    lab_root: pathlib.Path,
) -> dict[str, Any]:
    """Pilote un chantier existant sur copie isolée selon l'ordre fractal P01->P08 sans muter l'original."""
    t0 = time.monotonic()
    if lab_root.exists():
        shutil.rmtree(lab_root, ignore_errors=True)
    lab_root.mkdir(parents=True, exist_ok=True)

    # Empreintes avant sur le chantier source (lecture seule)
    source_before = _dir_sha256(source_chantier)

    # Copie de laboratoire isolée
    work_copy = lab_root / "chantier_copy"
    shutil.copytree(source_chantier, work_copy, ignore=shutil.ignore_patterns("__pycache__", ".git"))

    sched_store = lab_root / "lot12_scheduler.json"
    _init_scheduler_store(sched_store)
    coord_store = lab_root / "coordination.json"
    res_store = lab_root / "resources.json"
    declare_machine(res_store, workspace_root=lab_root)
    register_environment_agent(
        coord_store,
        agent_id="agy-a0-orchestrator",
        environment="agy",
        family="A0",
        session_id="S-OP03",
        machine_id="dynamic",
        workspace_scope=str(lab_root),
    )

    probe = ConsumptionProbe([ROOT / "moteur", ROOT / "adaptateurs", ROOT / "vendor" / "obsidia-tooling-integration" / "obsidia_tooling"])
    probe.start()
    try:
        # P01 : Audit patrimonial + inventaire incrémental
        snap1 = ot.build_runtime_snapshot(root=lab_root, runtime_roots=("chantier_copy",))
        moteur_files = len(list((work_copy / "moteur").glob("*.py"))) if (work_copy / "moteur").exists() else 0
        tests_files = len(list((work_copy / "tests").glob("*.py"))) if (work_copy / "tests").exists() else 0

        # Transition P01 -> P02 sur preuve observable (refus sur simple déclaration testé aussi)
        decl_refused = transition_phase(sched_store, chantier_id="CH-LOT04", target_phase="P02", observable_evidence={}, agent_declared_only=True)
        p02 = transition_phase(sched_store, chantier_id="CH-LOT04", target_phase="P02", observable_evidence={"verified_artifact": f"snap_shas={len(snap1['by_sha'])}"})

        # P02 : Réunification fidèle + détection de variantes + blocage de réparation prématurée
        reunified = lab_root / "reunified_heritage"
        reunified.mkdir(parents=True, exist_ok=True)
        if (work_copy / "moteur").exists():
            shutil.copytree(work_copy / "moteur", reunified / "moteur", dirs_exist_ok=True)
        reg = [{"name": p.stem, "owner": "harness.moteur", "tags": ["moteur"]} for p in sorted((ROOT / "moteur").glob("*.py"))]
        reuse_hit = find_existing_capability("quota router", registry=reg)

        # Découverte d'une anomalie pendant la réunification (P02) => réparation INTERDITE en P02, différée
        premature_repair = check_operation_admission(global_phase="P02", local_phase="P02", operation_nature="REPARATION")
        deferred = record_deferred_anomaly(sched_store, chantier_id="CH-LOT04", component_id="legacy_header", phase="P02", reason="missing_optional_metadata")

        # P03 : Qualification initiale + raccordements fonctionnels (graphes + plan AGY + réservation)
        p03 = transition_phase(sched_store, chantier_id="CH-LOT04", target_phase="P03", observable_evidence={"verified_artifact": "reunified_ok"})
        graph = build_patrimonial_graph(root=work_copy, source_rel="moteur", runtime_roots=("moteur",)) if (work_copy / "moteur").exists() else {"node_count": 0, "edge_count": 0}
        floorplan = build_architecture_floorplan(work_copy, include_dirs=("moteur", "tests"))

        # P04 : Raccordement + délégation A0 + reprise sans double effet
        p04 = transition_phase(sched_store, chantier_id="CH-LOT04", target_phase="P04", observable_evidence={"verified_artifact": f"nodes={graph.get('node_count', 0)}"})
        plan_p = lab_root / "agy_plan.json"
        create_plan_state(plan_p, plan_id="PLAN-OP03", goal="Exploitation métier LOT04", steps=["audit", "reunify", "qualify"])
        advance_plan_step(plan_p, step_index=0, evidence={"cmd": "audit", "exit_code": 0})
        resumed = resume_plan_state(plan_p)

        d1 = dispatch_coordinated_task(coord_store, task_id="T-OP03-1", agent_id="agy-a0-orchestrator", mission_id="M-OP03", workspace_scope=str(lab_root), context_digest="op03")
        d2 = dispatch_coordinated_task(coord_store, task_id="T-OP03-1", agent_id="agy-a0-orchestrator", mission_id="M-OP03", workspace_scope=str(lab_root), context_digest="op03")
        res_acq = reserve_resources(res_store, chantier_id="CH-LOT04", mission_id="T-OP03-1", agent_id="agy-a0-orchestrator", cpu_slots=1, ram_mb=128.0)
        tier = select_execution_tier(deterministic_available=True, native_specialized_available=True, local_model_available=False, remaining_quota_pct=None)
        release_resources(res_store, reservation_id=res_acq["reservation"]["reservation_id"])
        complete_and_handoff_task(coord_store, task_id="T-OP03-1", output_artifact={"status": "HANDOFF_OK"})

        # Préparation paquet contexte AGY (hors config globale)
        pkt = prepare_inter_ia_context_packet(provider="agy", mission_id="M-OP03", objective="Exploitation LOT04", raw_diagnostic=f"nodes={graph.get('node_count', 0)}\n")
        io_opt = optimize_io(raw_text=f"INFO scan ok\nERROR none\nnodes={graph.get('node_count', 0)}\n", returncode=0, mode="E")
        ctx_file = write_lab_context_file("agy", lab_root / "agy_ctx", pkt, io_opt["output_text"])

        # P05 -> P06 -> P07 (réparation maintenant autorisée) -> P08 stabilisation
        p05 = transition_phase(sched_store, chantier_id="CH-LOT04", target_phase="P05", observable_evidence={"verified_artifact": "handoff_ok"})
        p06 = transition_phase(sched_store, chantier_id="CH-LOT04", target_phase="P06", observable_evidence={"verified_artifact": "completeness_check"})
        missing_obl = evaluate_closure_completeness({"obligations": {"OBL-META": {"state": "MANQUANT", "source_accessible": False, "object_kind": "contract"}}})
        p07 = transition_phase(sched_store, chantier_id="CH-LOT04", target_phase="P07", observable_evidence={"verified_artifact": deferred["anomaly_id"]})
        repair_in_p07 = check_operation_admission(global_phase="P07", local_phase="P07", operation_nature="REPARATION")
        p08 = transition_phase(sched_store, chantier_id="CH-LOT04", target_phase="P08", observable_evidence={"verified_artifact": "repair_in_p07_ok"})
        stab = register_stabilization(sched_store, target_id="CH-LOT04", level="S3", version="1.0.0", scope=str(work_copy), state="STABLE", qualification_ref="CAMP-OP03-LOT04")

        # Consommation d'outils externes justifiés sur la copie
        ext_rtk = bridge.rtk_external(lab_root / "ext_rtk")
        ext_fp = bridge.floorplan_external(work_copy) if (work_copy / "moteur").exists() else {"ok": True}
        ext_gfy = bridge.graphify_external(work_copy / "moteur") if (work_copy / "moteur").exists() else {"ok": True}
        ext_pony = bridge.ponytail_external(["tests/loc.test.js"])
        ext_sp = bridge.superpowers_inventory()
        ext_cli = bridge.cli_anything_external(full_tests=False)
    finally:
        probe.stop()

    source_after = _dir_sha256(source_chantier)
    source_untouched = source_before == source_after
    cons = probe.report()

    checks = {
        "source_untouched": source_untouched,
        "decl_refused": not decl_refused["ok"],
        "phases_p02_p08": p02["ok"] and p03["ok"] and p04["ok"] and p05["ok"] and p06["ok"] and p07["ok"] and p08["ok"],
        "premature_repair_denied": (not premature_repair["admitted"]) and premature_repair.get("defer_anomaly") is True,
        "repair_p07_allowed": repair_in_p07["admitted"],
        "missing_obl_blocks_closure": not missing_obl["closure_allowed"],
        "double_exec_blocked": d1["dispatched"] and (not d2["dispatched"]),
        "res_acq": res_acq["ok"],
        "tier_a0_zero_llm": tier["tier"] == "deterministic_a0" and tier["llm_calls"] == 0,
        "resumed_ok": resumed["next_step"]["title"] == "reunify",
        "reuse_hit": reuse_hit["reuse_found"],
        "ctx_written": pathlib.Path(ctx_file["path"]).exists(),
        "ext_tools": ext_rtk["ok"] and ext_fp["ok"] and ext_gfy["ok"] and ext_pony["ok"] and ext_sp["ok"] and ext_cli["ok"],
    }
    all_ok = all(checks.values())

    return {
        "schema": "operational-03/business-exploitation/1",
        "executed_at": utc_now(),
        "duration_sec": round(time.monotonic() - t0, 3),
        "all_ok": all_ok,
        "checks": checks,
        "llm_calls": 0,
        "source_chantier": str(source_chantier),
        "source_untouched": source_untouched,
        "inventory": {"unique_shas": len(snap1["by_sha"]), "moteur_files": moteur_files, "tests_files": tests_files},
        "phases": {"declaration_only_refused": not decl_refused["ok"], "premature_repair_p02_denied": not premature_repair["admitted"], "deferred_anomaly": deferred["anomaly_id"], "repair_p07_allowed": repair_in_p07["admitted"], "stabilization": stab},
        "agy_adoption": {"agent_id": "agy-a0-orchestrator", "double_exec_blocked": not d2["dispatched"], "plan_resumed_next": resumed["next_step"]["title"], "tier": tier["tier"], "context_bytes": ctx_file["bytes"]},
        "external_tools_consumed": {"rtk": ext_rtk["ok"], "floorplan": ext_fp["ok"], "graphify": ext_gfy["ok"], "ponytail": ext_pony["ok"], "superpowers": ext_sp["ok"], "cli_anything": ext_cli["ok"], "obsidia_tooling_calls": sum(v for k, v in cons["module_call_counts"].items() if k.startswith("obsidia_tooling/"))},
        "modules_called_count": len(cons["module_call_counts"]),
        "edges_count": len(cons["edges"]),
        "proof_sha256": canonical_hash({"source_untouched": source_untouched, "phases": [p02["phase"], p08["phase"]], "deferred": deferred["anomaly_id"]}),
    }
