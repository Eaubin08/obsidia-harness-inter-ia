"""Orchestrateur continu OPERATIONAL-09 BIS : primitives P1 mutualisées, échéance monotone, lots groupés et suivi live (0 LLM)."""
from __future__ import annotations

import argparse
import json
import os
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
    run_grouped_pytest_batch,
)
from obsidia_tooling.harness.p1_mutualized_primitives import (
    P1_CAPABILITY_CORRESPONDENCE,
    classify_and_attach_inventory,
    ingest_convergence_summaries,
    observe_git_source,
    observe_local_sessions_and_runs,
    record_workstation_binding,
)
from scripts.run_op08_resolution import RESOLVED_PY311_MODULES


def _write_live_status(live_path: pathlib.Path, payload: dict[str, Any]) -> None:
    live_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = live_path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(live_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Orchestrateur continu OP09 BIS (0 LLM).")
    parser.add_argument("--action", required=True, choices=["discover", "analyze", "resolve", "collect", "qualify", "full", "status"])
    parser.add_argument("--root", type=pathlib.Path, default=HARNESS_ROOT)
    parser.add_argument("--source-batch", type=int, default=15)
    parser.add_argument("--merge-batch", type=int, default=500)
    parser.add_argument("--collect-files", type=int, default=5)
    parser.add_argument("--max-seconds", type=int, default=60)
    args = parser.parse_args()

    t0 = time.monotonic()
    deadline = t0 + max(5, args.max_seconds)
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
    exec_journal = op09_dir / "op09_exec_journal.jsonl"
    repro_queue = op09_dir / "scientific_reproduction_queue.json"
    bindings_path = op09_dir / "workstation_bindings.json"
    scen_queue = root / "queues" / "PC_FIXE" / "brody_integral" / "brody_scenarios_collectable_queue.json"
    shared_idx = root / "queues" / "PC_FIXE" / "shared_proofs_index.json"
    reg_path = root / "113_REGISTRE_CAPITALISATION_CHANTIERS.json"
    pub_root = root / "vendor" / "obsidia-preuves-integration"
    live_path = root / "logs" / "op09_live_status.json"
    stop_file = root / "logs" / "op09_integral.stop"

    # Primitives P1 mutualisées : observation locale & CONVERGENCE01-03
    local_obs = observe_local_sessions_and_runs(logs_dir=root / "logs", p1_root=home / "OBSIDIA_CONSOLIDATION_P1_TMP")
    git_brody_obs = observe_git_source(brody_r50)
    inv_attach = classify_and_attach_inventory(str(brody_r50), machine_id="PC_FIXE")
    record_workstation_binding(
        bindings_path=bindings_path,
        binding_id="BRODY-R50-PC_FIXE",
        chantier=inv_attach["chantier"],
        machine="PC_FIXE",
        environment=vision_py,
        source_path=str(brody_r50),
        authorization_to_execute=False,
    )
    p1_sync_dir = pathlib.Path(os.environ.get("TEMP", "")) / "p1_sync_readonly" / "P1_SYNC"
    conv_idx = ingest_convergence_summaries(p1_sync_dir=p1_sync_dir)
    conv_idx["p1_capability_correspondence"] = list(P1_CAPABILITY_CORRESPONDENCE)
    (root / "145_OP09_BIS_P1_CONVERGENCE_INDEX.json").write_text(json.dumps(conv_idx, indent=2, ensure_ascii=False), encoding="utf-8")

    report: dict[str, Any] = {
        "action": args.action,
        "llm_calls": 0,
        "auto_repair_metier": False,
        "p1_primitives_consumed": {
            "local_sessions_obs": local_obs,
            "git_brody_obs": git_brody_obs,
            "inventory_attachment": inv_attach,
            "convergence_reports_loaded": [k for k, v in conv_idx["reports"].items() if v.get("present")],
        },
        "cycles": 0,
    }

    def _live(phase: str, extra: dict[str, Any] | None = None) -> None:
        led = json.loads(sources_ledger.read_text(encoding="utf-8-sig")) if sources_ledger.is_file() else {"sources": {}}
        ms = json.loads(merge_state.read_text(encoding="utf-8-sig")) if merge_state.is_file() else {}
        st = {
            "phase": phase,
            "elapsed_s": round(time.monotonic() - t0, 2),
            "remaining_s": round(max(0.0, deadline - time.monotonic()), 2),
            "sources_done": len(led.get("sources", {})),
            "merge_done": ms.get("processed_total", 0),
            "active_pid": os.getpid(),
            "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        if extra:
            st.update(extra)
        _write_live_status(live_path, st)

    if args.action == "full":
        cum_exec = 0
        cum_passed = 0
        cum_failed = 0
        cum_reused = 0
        while time.monotonic() < deadline and not stop_file.exists():
            report["cycles"] += 1
            rem = max(0.0, deadline - time.monotonic())
            if rem < 2.0:
                break

            _live("discover", {"cycle": report["cycles"]})
            src_res = exploit_discovery_sources(
                discovery_path=root / "133_DISCOVERY_PC_FIXE.json",
                ledger_path=sources_ledger,
                out_queue_path=sources_queue,
                default_python=default_py,
                vision_python=vision_py,
                batch_size=args.source_batch,
                extra_roots=[downloads],
                deadline=deadline,
            )
            report["sources_exploitation"] = src_res

            if time.monotonic() >= deadline or stop_file.exists():
                break

            _live("analyze_merge", {"cycle": report["cycles"], "current_source": src_res.get("last_source")})
            merge_res = process_merge_individual_rows(
                downloads_root=downloads,
                runtime_root=brody_r50,
                state_path=merge_state,
                ledger_jsonl_path=merge_ledger,
                batch_size=args.merge_batch,
            )
            report["merge_individual"] = merge_res

            if time.monotonic() >= deadline or stop_file.exists():
                break

            _live("resolve_deps", {"cycle": report["cycles"]})
            react = reactivate_resolved_qualifications(
                queue_path=root / "queues" / "PC_FIXE" / "Brody_queue.json",
                available_modules=RESOLVED_PY311_MODULES,
                target_python=vision_py,
            )
            report["reactivation_brody"] = react

            if time.monotonic() >= deadline or stop_file.exists():
                break

            _live("collect_native", {"cycle": report["cycles"]})
            if scen_queue.is_file() and (deadline - time.monotonic()) > 8.0:
                col_res = collect_scenarios_natively(scenarios_queue_path=scen_queue, max_files=args.collect_files)
                report["native_collection"] = col_res

            if time.monotonic() >= deadline or stop_file.exists():
                break

            rem_q = max(2.0, deadline - time.monotonic())
            _live("qualify_grouped", {"cycle": report["cycles"], "remaining_s": round(rem_q, 2)})
            grp_brody = run_grouped_pytest_batch(
                queue_path=root / "queues" / "PC_FIXE" / "Brody_queue.json",
                journal_jsonl_path=exec_journal,
                max_seconds=min(rem_q * 0.5, 20.0),
                batch_size=10,
                shared_proofs_index_path=shared_idx,
            )
            rem_q2 = max(1.0, deadline - time.monotonic())
            grp_src = run_grouped_pytest_batch(
                queue_path=sources_queue,
                journal_jsonl_path=exec_journal,
                max_seconds=min(rem_q2, 20.0),
                batch_size=10,
                shared_proofs_index_path=shared_idx,
            )
            cum_exec += grp_brody["executed"] + grp_src["executed"]
            cum_passed += grp_brody["passed"] + grp_src["passed"]
            cum_failed += grp_brody["failed"] + grp_src["failed"]
            cum_reused += grp_brody["reused"] + grp_src["reused"]
            report["grouped_execution"] = {
                "brody_queue": grp_brody,
                "op09_sources_queue": grp_src,
                "cumulative": {"executed": cum_exec, "passed": cum_passed, "failed": cum_failed, "reused": cum_reused},
            }
            _live("cycle_complete", {"cycle": report["cycles"], "executed": cum_exec, "passed": cum_passed, "failed": cum_failed})
            if src_res["remaining_sources"] == 0 and merge_res["processed_in_this_run"] == 0 and (grp_brody["executed"] + grp_src["executed"]) == 0:
                break
    else:
        if args.action == "discover":
            report["sources_exploitation"] = exploit_discovery_sources(
                discovery_path=root / "133_DISCOVERY_PC_FIXE.json",
                ledger_path=sources_ledger,
                out_queue_path=sources_queue,
                default_python=default_py,
                vision_python=vision_py,
                batch_size=None if args.source_batch <= 0 else args.source_batch,
                extra_roots=[downloads],
            )
            report["scientific_reproduction_queue"] = build_scientific_reproduction_queue(
                brody_root=brody_r50, out_queue_path=repro_queue, python_exe=default_py
            )
        elif args.action == "analyze":
            report["merge_individual"] = process_merge_individual_rows(
                downloads_root=downloads,
                runtime_root=brody_r50,
                state_path=merge_state,
                ledger_jsonl_path=merge_ledger,
                batch_size=args.merge_batch,
            )
        elif args.action == "resolve":
            dep_res = analyze_and_group_dependencies(
                queues_dirs={"PC_FIXE": root / "queues" / "PC_FIXE", "OP09": op09_dir},
                requirements_files=[root / "requirements-pinned.txt", brody_r50 / "requirements.txt"],
                source_roots=[brody_r50, common_wp],
            )
            report["dependencies"] = {
                "attested_pypi": list(dep_res["attested_pypi_groups"].keys()),
                "local_modules_resolved": len(dep_res["local_module_resolutions"]),
                "reactivation_brody": reactivate_resolved_qualifications(
                    queue_path=root / "queues" / "PC_FIXE" / "Brody_queue.json",
                    available_modules=RESOLVED_PY311_MODULES,
                    target_python=vision_py,
                ),
            }
        elif args.action == "collect" and scen_queue.is_file():
            report["native_collection"] = collect_scenarios_natively(scenarios_queue_path=scen_queue, max_files=args.collect_files)
        elif args.action == "qualify":
            report["grouped_execution"] = run_grouped_pytest_batch(
                queue_path=root / "queues" / "PC_FIXE" / "Brody_queue.json",
                journal_jsonl_path=exec_journal,
                max_seconds=max(5.0, deadline - time.monotonic()),
                batch_size=10,
                shared_proofs_index_path=shared_idx,
            )
        elif args.action == "status":
            _live("status_check")
            report["live_status"] = json.loads(live_path.read_text(encoding="utf-8"))

    report["duration_s"] = round(time.monotonic() - t0, 2)
    report["budget_respected"] = report["duration_s"] <= (args.max_seconds + 15.0)
    (root / "144_OP09_LAST_RUN_REPORT.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
