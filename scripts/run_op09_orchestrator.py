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
from obsidia_tooling.harness.operational10_patrimony import (
    analyze_patrimony_artifacts,
    atomic_write_json,
    build_multidimensional_denominators,
    default_machine_roots,
    discover_patrimony_sources,
    export_patrimony_index,
    merge_patrimony_indexes,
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

TARGET_SCIENTIFIC_ARTIFACTS = (
    "RF_MASTER_SOURCE_INDEX.jsonl",
    "RF_AST_CAPABILITIES.jsonl",
    "RF_CURRENT_RUNTIME_MAPPING.jsonl",
    "RF_ARCHIVE_INDEX.jsonl",
    "RF_MILESTONE_CANDIDATES.jsonl",
    "RF_SCAN_LIMITS.jsonl",
    "F10_RF_HERITAGE_INDEX.json",
    "F10_RF_REGISTRY.json",
    "F10_RF_CUMULATIVE_FUNCTIONAL_MATRIX.json",
    "F10_RF_POST_QUALIFICATION_CHECKPOINT.json",
    "F10_RF_CAMPAIGN_STATE.json",
    "F10_RF_CUMULATIVE_REUNIFICATION_REPORT.md",
    "F10_RF_ISOLATED_ENGINES_QUEUE.json",
    "F10_RF_NATIVE_FORGE_750_QUEUE.json",
    "F10_RF_OP28_114_QUEUE.json",
    "F10_RF_OP29_96_QUEUE.json",
    "F10_RF_OP32_QUEUE.json",
    "F10_RF_RESIDUAL_STRUCTURAL_QUEUE.json",
    "F10_RF_ISSUES_REGISTER.json",
    "FORMULAS_CONTRACTS.jsonl",
    "MATH_MEMORY_INDEX.json",
    "arbres_34.canon.json",
    "OBSIDIA_ALL_FAMILIES_METRICS.csv",
    "OBSIDIA_F10_X1_TO_LATEST_FULL_HISTORY.csv",
    "X88_MILLION_METRICS.csv",
    "X88_MILLION_CHECKPOINTS.csv",
    "F10_X88_REPORT.md",
    "LEARNING_LEDGER.jsonl",
    "CHECKPOINT.json",
    "INDEPENDENT_EXAMS.json",
    "TRANSFORMATION_SCORECARD.json",
    "MASSIVE_NATIVE_BUILD_ACTUAL_REPORT.json",
    "FINAL_REPORT.md",
    "MERGE01_FUNCTIONAL_QUEUE.zip",
    "MERGE02_PROVENANCE_TRIAGE.zip",
    "COG05_CONCORDANCE_COMPLETE.py",
)


def _write_live_status(live_path: pathlib.Path, payload: dict[str, Any]) -> None:
    atomic_write_json(live_path, payload)


def main() -> None:
    parser = argparse.ArgumentParser(description="Orchestrateur continu OP09 BIS / OP10 (0 LLM).")
    parser.add_argument(
        "--action",
        required=True,
        choices=[
            "discover",
            "analyze",
            "concord",
            "resolve",
            "collect",
            "qualify",
            "repair-controlled",
            "capitalize",
            "patrimony",
            "export-index",
            "merge-indexes",
            "full",
            "status",
        ],
    )
    parser.add_argument("--root", type=pathlib.Path, default=HARNESS_ROOT)
    parser.add_argument("--machine", default="PC_FIXE", choices=["PC_FIXE", "PC_PORTABLE"])
    parser.add_argument("--source-batch", type=int, default=15)
    parser.add_argument("--merge-batch", type=int, default=500)
    parser.add_argument("--collect-files", type=int, default=5)
    parser.add_argument("--max-seconds", type=int, default=60)
    parser.add_argument("--index-path", type=pathlib.Path, default=None)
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

    op09_dir = root / "queues" / args.machine / "op09"
    op09_dir.mkdir(parents=True, exist_ok=True)
    op10_dir = root / "queues" / args.machine / "op10"
    op10_dir.mkdir(parents=True, exist_ok=True)
    op10_discovery_reg = op10_dir / f"op10_patrimony_discovery_{args.machine}.json"
    op10_fp_cache = op10_dir / f"op10_fingerprint_cache_{args.machine}.json"
    op10_analysis_path = op10_dir / f"op10_scientific_analysis_{args.machine}.json"
    op10_denominators_path = op10_dir / f"op10_denominators_{args.machine}.json"
    op10_export_default = op10_dir / f"op10_export_index_{args.machine}.json"
    op10_merged_path = root / "queues" / "op10_merged_patrimony_index.json"
    sources_ledger = op09_dir / "sources_exploitation_ledger.json"
    sources_queue = op09_dir / "op09_discovered_sources_queue.json"
    merge_state = op09_dir / "merge_individual_state.json"
    merge_ledger = op09_dir / "merge_individual_ledger.jsonl"
    exec_journal = op09_dir / "op09_exec_journal.jsonl"
    repro_queue = op09_dir / "scientific_reproduction_queue.json"
    bindings_path = op09_dir / "workstation_bindings.json"
    scen_queue = root / "queues" / args.machine / "brody_integral" / "brody_scenarios_collectable_queue.json"
    shared_idx = root / "queues" / args.machine / "shared_proofs_index.json"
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
        op10_reg = json.loads(op10_discovery_reg.read_text(encoding="utf-8-sig")) if op10_discovery_reg.is_file() else {"sources": {}, "archives": {}}
        op10_ana = json.loads(op10_analysis_path.read_text(encoding="utf-8-sig")) if op10_analysis_path.is_file() else {}
        ms = json.loads(merge_state.read_text(encoding="utf-8-sig")) if merge_state.is_file() else {}
        elapsed = max(0.01, time.monotonic() - t0)
        src_done = max(len(led.get("sources", {})), len(op10_reg.get("sources", {})))
        st = {
            "phase": phase,
            "machine": args.machine,
            "current_source": (extra or {}).get("current_source", ""),
            "sources_discovered": len(op10_reg.get("sources", {})) + len(op10_reg.get("archives", {})),
            "sources_analyzed": src_done,
            "sources_remaining": (extra or {}).get("remaining_sources", "UNKNOWN_DENOMINATOR"),
            "files_scanned": op10_reg.get("total_files_scanned", 0),
            "bytes_scanned": op10_reg.get("total_bytes_scanned", 0),
            "capacities_identified": op10_ana.get("target_artifacts_found_count", 0),
            "formulas_contracts_identified": op10_ana.get("formula_contract_files_detected", 0),
            "experiences_oracles_identified": op10_ana.get("oracle_files_detected", 0) + op10_ana.get("experiment_artifact_files_detected", 0),
            "merge_relations_confronted": ms.get("processed_total", 0),
            "proofs_found": op10_ana.get("experiment_artifact_files_detected", 0),
            "proofs_executed": (extra or {}).get("executed", 0),
            "throughput_per_min": round((src_done / elapsed) * 60.0, 2),
            "errors_count": (extra or {}).get("errors", 0),
            "last_checkpoint": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "elapsed_s": round(elapsed, 2),
            "remaining_s": round(max(0.0, deadline - time.monotonic()), 2),
            "sources_done": src_done,
            "merge_done": ms.get("processed_total", 0),
            "active_pid": os.getpid(),
            "llm_calls": 0,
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
        machine_roots = default_machine_roots(args.machine, home=home)
        seed_p = (root / "133_DISCOVERY_PC_FIXE.json") if args.machine == "PC_FIXE" else None
        if args.action == "patrimony":
            # Phases 01 + 02 + 03 uniquement : aucun pytest, aucune écriture métier, aucune réparation
            _live("01_discover_patrimony")
            disc_res = discover_patrimony_sources(
                machine_id=args.machine,
                roots=machine_roots,
                registry_path=op10_discovery_reg,
                seed_discovery_path=seed_p,
                fingerprint_cache_path=op10_fp_cache,
                batch_size=None if args.source_batch <= 0 else args.source_batch,
                deadline=deadline,
                stop_file=stop_file,
            )
            report["op10_discovery"] = disc_res
            if args.machine == "PC_FIXE" and (root / "133_DISCOVERY_PC_FIXE.json").is_file():
                report["sources_exploitation"] = exploit_discovery_sources(
                    discovery_path=root / "133_DISCOVERY_PC_FIXE.json",
                    ledger_path=sources_ledger,
                    out_queue_path=sources_queue,
                    default_python=default_py,
                    vision_python=vision_py,
                    batch_size=None if args.source_batch <= 0 else args.source_batch,
                    extra_roots=[downloads],
                    deadline=deadline,
                )
            _live("02_analyze_scientific", {"current_source": disc_res.get("current_source", "")})
            ana_res = analyze_patrimony_artifacts(
                discovery_registry_path=op10_discovery_reg,
                out_analysis_path=op10_analysis_path,
                target_artifact_names=TARGET_SCIENTIFIC_ARTIFACTS,
                deadline=deadline,
            )
            report["op10_analysis"] = {
                "target_artifacts_found_count": ana_res["target_artifacts_found_count"],
                "target_artifacts_missing": ana_res["target_artifacts_missing"],
                "oracle_files_detected": ana_res["oracle_files_detected"],
                "formula_contract_files_detected": ana_res["formula_contract_files_detected"],
                "experiment_artifact_files_detected": ana_res["experiment_artifact_files_detected"],
            }
            _live("03_concord_merge")
            report["merge_individual"] = process_merge_individual_rows(
                downloads_root=downloads,
                runtime_root=brody_r50,
                state_path=merge_state,
                ledger_jsonl_path=merge_ledger,
                batch_size=args.merge_batch,
            )
            denom = build_multidimensional_denominators(
                dimensions_values={
                    "Patrimoine": {"measured": disc_res["sources_analyzed_cumulative"], "denominator": disc_res["total_candidates_known"], "denominator_complete": disc_res["remaining_candidates"] == 0, "justification": "Multi-machines PC_FIXE/PC_PORTABLE"},
                    "Scientifique": {"measured": ana_res["oracle_files_detected"], "denominator": "UNKNOWN_DENOMINATOR", "denominator_complete": False, "justification": "Oracles recensés sans rejeu dans mode patrimony"},
                    "Reunification": {"measured": report["merge_individual"]["processed_total"], "denominator": 25578 + 12544, "denominator_complete": False, "justification": "MERGE01+MERGE02 en cours par lots"},
                }
            )
            atomic_write_json(op10_denominators_path, denom)
            _live("patrimony_complete", {"remaining_sources": disc_res["remaining_candidates"]})
        elif args.action == "discover":
            report["op10_discovery"] = discover_patrimony_sources(
                machine_id=args.machine,
                roots=machine_roots,
                registry_path=op10_discovery_reg,
                seed_discovery_path=seed_p,
                fingerprint_cache_path=op10_fp_cache,
                batch_size=None if args.source_batch <= 0 else args.source_batch,
                deadline=deadline,
                stop_file=stop_file,
            )
            if args.machine == "PC_FIXE" and (root / "133_DISCOVERY_PC_FIXE.json").is_file():
                report["sources_exploitation"] = exploit_discovery_sources(
                    discovery_path=root / "133_DISCOVERY_PC_FIXE.json",
                    ledger_path=sources_ledger,
                    out_queue_path=sources_queue,
                    default_python=default_py,
                    vision_python=vision_py,
                    batch_size=None if args.source_batch <= 0 else args.source_batch,
                    extra_roots=[downloads],
                    deadline=deadline,
                )
            report["scientific_reproduction_queue"] = build_scientific_reproduction_queue(
                brody_root=brody_r50, out_queue_path=repro_queue, python_exe=default_py
            )
        elif args.action in ("analyze", "concord"):
            if args.action == "analyze":
                ana_res = analyze_patrimony_artifacts(
                    discovery_registry_path=op10_discovery_reg,
                    out_analysis_path=op10_analysis_path,
                    target_artifact_names=TARGET_SCIENTIFIC_ARTIFACTS,
                    deadline=deadline,
                )
                report["op10_analysis"] = {
                    "target_artifacts_found_count": ana_res["target_artifacts_found_count"],
                    "oracle_files_detected": ana_res["oracle_files_detected"],
                    "formula_contract_files_detected": ana_res["formula_contract_files_detected"],
                    "experiment_artifact_files_detected": ana_res["experiment_artifact_files_detected"],
                }
            report["merge_individual"] = process_merge_individual_rows(
                downloads_root=downloads,
                runtime_root=brody_r50,
                state_path=merge_state,
                ledger_jsonl_path=merge_ledger,
                batch_size=args.merge_batch,
            )
        elif args.action in ("resolve", "repair-controlled"):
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
        elif args.action == "capitalize":
            report["capitalisation"] = run_qualification_queue(
                queue_path=root / "queues" / "PC_FIXE" / "Brody_queue.json",
                registry_path=reg_path,
                max_seconds=0.1,
                public_preuves_root=pub_root,
                chantier_id="Brody",
            )
        elif args.action == "export-index":
            out_p = args.index_path or op10_export_default
            report["export_index"] = export_patrimony_index(
                machine_id=args.machine,
                discovery_registry_path=op10_discovery_reg,
                analysis_path=op10_analysis_path,
                out_export_path=out_p,
            )
        elif args.action == "merge-indexes":
            in_p = args.index_path or op10_export_default
            if not in_p.is_file():
                raise FileNotFoundError(f"Index à fusionner introuvable: {in_p}")
            report["merge_indexes"] = merge_patrimony_indexes(
                base_merged_path=op10_merged_path,
                incoming_export_path=in_p,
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
