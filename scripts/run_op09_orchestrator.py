"""Orchestrateur OPERATIONAL-09 : découverte des 186 sources, MERGE individuel, collecte pytest native, reproduction et qualification (0 LLM)."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time
from typing import Any

HARNESS_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(HARNESS_ROOT) not in sys.path:
    sys.path.insert(0, str(HARNESS_ROOT))

from obsidia_tooling.harness.maturity_qualification import run_qualification_queue
from obsidia_tooling.harness.operational08_resolution import (
    analyze_and_group_dependencies,
    reactivate_resolved_qualifications,
)
from obsidia_tooling.harness.operational09_engine import (
    build_scientific_reproduction_queue,
    collect_scenarios_natively,
    exploit_discovery_sources,
    process_merge_individual_rows,
)
from scripts.run_op08_resolution import RESOLVED_PY311_MODULES


def main() -> None:
    parser = argparse.ArgumentParser(description="Orchestrateur OP09 (0 LLM).")
    parser.add_argument("--action", required=True, choices=["discover", "analyze", "resolve", "collect", "qualify", "full", "status"])
    parser.add_argument("--root", type=pathlib.Path, default=HARNESS_ROOT)
    parser.add_argument("--source-batch", type=int, default=15)
    parser.add_argument("--merge-batch", type=int, default=500)
    parser.add_argument("--collect-files", type=int, default=5)
    parser.add_argument("--max-seconds", type=int, default=60)
    args = parser.parse_args()

    t0 = time.monotonic()
    root: pathlib.Path = args.root
    home = pathlib.Path.home()
    brody_r50 = home / "Desktop" / "BRODY_X138_R50_PORTABLE"
    common_wp = home / "Desktop" / "brody-world-physique-obsidien-" / "brody-wp8001-8080-isolated-20261213"
    downloads = home / "Downloads"
    default_py = str(root / ".venv" / "Scripts" / "python.exe")
    vision_py = str(root / ".venv_vision_py311" / "Scripts" / "python.exe")
    if not pathlib.Path(vision_py).exists():
        vision_py = default_py

    op09_dir = root / "queues" / "PC_FIXE" / "op09"
    op09_dir.mkdir(parents=True, exist_ok=True)
    sources_ledger = op09_dir / "sources_exploitation_ledger.json"
    sources_queue = op09_dir / "op09_discovered_sources_queue.json"
    merge_state = op09_dir / "merge_individual_state.json"
    merge_ledger = op09_dir / "merge_individual_ledger.jsonl"
    repro_queue = op09_dir / "scientific_reproduction_queue.json"
    scen_queue = root / "queues" / "PC_FIXE" / "brody_integral" / "brody_scenarios_collectable_queue.json"
    shared_idx = root / "queues" / "PC_FIXE" / "shared_proofs_index.json"
    reg_path = root / "113_REGISTRE_CAPITALISATION_CHANTIERS.json"
    pub_root = root / "vendor" / "obsidia-preuves-integration"

    report: dict[str, Any] = {"action": args.action, "llm_calls": 0, "auto_repair_metier": False}

    if args.action in ("discover", "full"):
        src_res = exploit_discovery_sources(
            discovery_path=root / "133_DISCOVERY_PC_FIXE.json",
            ledger_path=sources_ledger,
            out_queue_path=sources_queue,
            default_python=default_py,
            vision_python=vision_py,
            batch_size=None if args.source_batch <= 0 else args.source_batch,
            extra_roots=[downloads],
        )
        report["sources_exploitation"] = src_res
        repro_res = build_scientific_reproduction_queue(brody_root=brody_r50, out_queue_path=repro_queue, python_exe=default_py)
        report["scientific_reproduction_queue"] = repro_res

    if args.action in ("analyze", "full"):
        merge_res = process_merge_individual_rows(
            downloads_root=downloads,
            runtime_root=brody_r50,
            state_path=merge_state,
            ledger_jsonl_path=merge_ledger,
            batch_size=args.merge_batch,
        )
        report["merge_individual"] = merge_res

    if args.action in ("resolve", "full"):
        dep_res = analyze_and_group_dependencies(
            queues_dirs={"PC_FIXE": root / "queues" / "PC_FIXE", "OP09": op09_dir},
            requirements_files=[root / "requirements-pinned.txt", brody_r50 / "requirements.txt"],
            source_roots=[brody_r50, common_wp],
        )
        react = reactivate_resolved_qualifications(
            queue_path=root / "queues" / "PC_FIXE" / "Brody_queue.json",
            available_modules=RESOLVED_PY311_MODULES,
            target_python=vision_py,
        )
        report["dependencies"] = {
            "attested_pypi": list(dep_res["attested_pypi_groups"].keys()),
            "local_modules_resolved": len(dep_res["local_module_resolutions"]),
            "reactivation_brody": react,
        }

    if args.action in ("collect", "full"):
        if scen_queue.is_file():
            col_res = collect_scenarios_natively(scenarios_queue_path=scen_queue, max_files=args.collect_files)
            report["native_collection"] = col_res

    if args.action in ("qualify", "full"):
        budget = max(5, args.max_seconds)
        # Consommer effectivement une tranche sur op09_discovered_sources_queue et sur Brody_queue (réactivés)
        q_src_res = None
        if sources_queue.is_file():
            q_src_res = run_qualification_queue(
                queue_path=sources_queue,
                registry_path=reg_path,
                max_seconds=min(20, budget),
                public_preuves_root=pub_root,
                chantier_id="Brody",
                shared_proofs_index_path=shared_idx,
                active_worktree_guard=True,
            )
        q_brody_res = run_qualification_queue(
            queue_path=root / "queues" / "PC_FIXE" / "Brody_queue.json",
            registry_path=reg_path,
            max_seconds=max(10, budget - 20),
            public_preuves_root=pub_root,
            chantier_id="Brody",
            shared_proofs_index_path=shared_idx,
            active_worktree_guard=True,
        )
        report["qualification_execution"] = {
            "op09_sources_queue": {k: q_src_res[k] for k in ("executed", "reused", "failed", "stopped_reason")} if q_src_res else None,
            "brody_queue": {k: q_brody_res[k] for k in ("executed", "reused", "failed", "stopped_reason")},
        }

    if args.action == "status":
        led = json.loads(sources_ledger.read_text(encoding="utf-8-sig")) if sources_ledger.is_file() else {"sources": {}}
        ms = json.loads(merge_state.read_text(encoding="utf-8-sig")) if merge_state.is_file() else {}
        report["status"] = {
            "sources_analyzed_in_ledger": len(led.get("sources", {})),
            "merge_processed_total": ms.get("processed_total", 0),
            "merge_results_by_verdict": ms.get("results_by_verdict", {}),
            "op09_sources_queue_exists": sources_queue.is_file(),
            "repro_queue_exists": repro_queue.is_file(),
        }

    report["duration_s"] = round(time.monotonic() - t0, 2)
    (root / "144_OP09_LAST_RUN_REPORT.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
