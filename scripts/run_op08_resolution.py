"""Orchestrateur HARNESS OPERATIONAL-08 : diagnostic, récupération, triage et réactivation ciblée (0 LLM)."""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any

HARNESS_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(HARNESS_ROOT) not in sys.path:
    sys.path.insert(0, str(HARNESS_ROOT))

from obsidia_tooling.harness.operational08_resolution import (
    analyze_and_group_dependencies,
    build_patrimonial_recovery_queue,
    deduplicate_anomalies,
    install_controlled_venv,
    reactivate_resolved_qualifications,
    triage_functional_defects,
)

RESOLVED_PY311_MODULES = {
    "PIL", "cv2", "numpy", "fastapi", "uvicorn", "pydantic",
    "httpx", "requests", "yaml", "click", "pytest_asyncio",
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Orchestrateur OP08 (0 LLM, sans réparation métier automatique).")
    parser.add_argument(
        "--mode",
        required=True,
        choices=["diagnose-deps", "install-deps", "recover-heritage", "resolve-anomalies", "requalify", "status"],
    )
    parser.add_argument("--root", type=pathlib.Path, default=HARNESS_ROOT)
    args = parser.parse_args()
    root: pathlib.Path = args.root

    brody_root = pathlib.Path.home() / "Desktop" / "BRODY_X138_R50_PORTABLE"
    common_root = pathlib.Path.home() / "Desktop" / "brody-world-physique-obsidien-" / "brody-wp8001-8080-isolated-20261213"
    vision_py = root / ".venv_vision_py311" / "Scripts" / "python.exe"

    if args.mode == "diagnose-deps":
        res = analyze_and_group_dependencies(
            queues_dirs={
                "PC_PORTABLE": root / "queues",
                "PC_FIXE": root / "queues" / "PC_FIXE",
                "PC_FIXE_EXHAUSTIVE": root / "queues" / "PC_FIXE" / "brody_exhaustive",
            },
            requirements_files=[
                root / "requirements-pinned.txt",
                brody_root / "requirements.txt",
                brody_root / "requirements-dev.txt",
            ],
            source_roots=[brody_root, common_root],
        )
        (root / "140_OP08_DEPENDENCY_GROUPS.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps({
            "attested_pypi_groups": list(res["attested_pypi_groups"].keys()),
            "unattested_count": len(res["unattested_or_uncertain"]),
            "local_modules_resolved": len(res["local_module_resolutions"]),
            "missing_sources_count": res["missing_sources_count"],
        }, indent=2, ensure_ascii=False))

    elif args.mode == "install-deps":
        res = install_controlled_venv(
            python_cmd=["py", "-3.11"],
            venv_path=root / ".venv_vision_py311",
            packages=[
                "pillow", "numpy", "opencv-python-headless",
                "fastapi>=0.110.0", "uvicorn[standard]>=0.29.0", "pydantic>=2.0.0",
                "httpx>=0.27.0", "requests>=2.31.0", "pyyaml>=6.0", "click", "pytest-asyncio>=0.23.0",
            ],
        )
        (root / "registres" / "op08_installed_deps_manifest.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps({"ok": res["ok"], "python_version": res.get("python_version"), "installed_count": res.get("installed_count")}, indent=2, ensure_ascii=False))

    elif args.mode == "recover-heritage":
        dep_file = root / "140_OP08_DEPENDENCY_GROUPS.json"
        missing_sources = json.loads(dep_file.read_text(encoding="utf-8-sig")).get("missing_sources", []) if dep_file.exists() else []
        doc = build_patrimonial_recovery_queue(
            missing_sources=missing_sources,
            search_roots=[
                brody_root,
                common_root,
                pathlib.Path.home() / "Downloads",
                pathlib.Path.home() / "OBSIDIA_PATRIMOINE_BACKUP",
                pathlib.Path.home() / "OBSIDIA_AUDIT_GLOBAL_01",
            ],
            out_queue_path=root / "queues" / "PC_FIXE" / "OP08_patrimonial_recovery_queue.json",
        )
        print(json.dumps({"total_items": doc["total_items"], "found_locally": doc["found_locally"], "still_missing": doc["still_missing"]}, indent=2, ensure_ascii=False))

    elif args.mode == "resolve-anomalies":
        triage_pc_fixe = json.loads((root / "130_FILE_TRAITEMENT_ANOMALIES.json").read_text(encoding="utf-8-sig"))
        dedup = deduplicate_anomalies(machine_triages={"PC_FIXE": triage_pc_fixe})
        (root / "141_OP08_DEDUPLICATED_ANOMALIES.json").write_text(json.dumps(dedup, indent=2, ensure_ascii=False), encoding="utf-8")
        defects = triage_functional_defects(triage_doc=triage_pc_fixe, out_path=root / "142_OP08_FUNCTIONAL_DEFECTS_TRIAGE.json")
        print(json.dumps({
            "total_raw_anomalies": dedup["total_raw_anomalies"],
            "distinct_canonical_groups": dedup["distinct_canonical_groups"],
            "functional_defects_count": defects["functional_defects_count"],
            "indeterminate_preserved_count": defects["indeterminate_preserved_count"],
            "budget_interruptions_excluded_count": defects["budget_interruptions_excluded_count"],
        }, indent=2, ensure_ascii=False))

    elif args.mode == "requalify":
        if not vision_py.exists():
            raise SystemExit(f"Isolated vision venv missing: {vision_py}")
        out: list[dict[str, Any]] = []
        for qname in ("Brody_queue.json", "Education_queue.json", "World_Physique_queue.json"):
            qp = root / "queues" / "PC_FIXE" / qname
            if qp.exists():
                out.append(reactivate_resolved_qualifications(queue_path=qp, available_modules=RESOLVED_PY311_MODULES, target_python=str(vision_py)))
        totals = {
            "reactivated_now": sum(x["reactivated"] for x in out),
            "pending_execution": sum(x["pending_execution"] for x in out),
            "executed_passed": sum(x["executed_passed"] for x in out),
            "executed_failed": sum(x["executed_failed"] for x in out),
            "still_blocked": sum(x["still_blocked"] for x in out),
        }
        print(json.dumps({"stages": totals, "reactivated_summary": out}, indent=2, ensure_ascii=False))

    elif args.mode == "status":
        status = {
            "deps_groups_exists": (root / "140_OP08_DEPENDENCY_GROUPS.json").exists(),
            "installed_manifest_exists": (root / "registres" / "op08_installed_deps_manifest.json").exists(),
            "vision_venv_py311_exists": vision_py.exists(),
            "recovery_queue_exists": (root / "queues" / "PC_FIXE" / "OP08_patrimonial_recovery_queue.json").exists(),
            "defects_triage_exists": (root / "142_OP08_FUNCTIONAL_DEFECTS_TRIAGE.json").exists(),
        }
        print(json.dumps(status, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
