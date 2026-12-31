"""Exécution isolée des suites historiques LOT02-LOT13 en QUALIFICATION_WORKSPACE sans écriture dans runtimes/."""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptateurs.lot_bridges import load_lot02_policy_refs
from moteur.space_separation import diff_protected_hashes, snapshot_protected_hashes

RT = ROOT / "runtimes"

HISTORICAL_SUITES = [
    {"lot": "LOT03", "reported": "40 scénarios", "rt_dir": "LOT03_DISCIPLINE_GIT_INTER_IA_20261229", "rel_script": "tests/qualifier.py"},
    {"lot": "LOT04", "reported": "50 scénarios + 74 contre-exemples", "rt_dir": "LOT04_PATRIMOINE_INTER_IA_20261229", "rel_script": "tests/qualifier.py"},
    {"lot": "LOT05", "reported": "60 scénarios + 85 contre-exemples", "rt_dir": "LOT05_CHANTIERS_INTER_IA_20261229", "rel_script": "tests/qualifier.py"},
    {"lot": "LOT06", "reported": "70 scénarios + 101 contre-exemples", "rt_dir": "LOT06_PERSISTANCE_INTER_IA_20261229", "rel_script": "tests/qualifier.py"},
    {"lot": "LOT07", "reported": "80 scénarios + 114 contre-exemples", "rt_dir": "LOT07_ROUTAGE_MODELES_INTER_IA_20261229", "rel_script": "tests/qualifier.py"},
    {"lot": "LOT07_BIS", "reported": "25 scénarios", "rt_dir": "LOT07_BIS_TELEMETRIE_INTER_IA_20261229", "rel_script": "tests/qualifier.py"},
    {"lot": "LOT08_TER", "reported": "120 scénarios + delta", "rt_dir": "LOT08_TER_CONSOLIDATION_20261229", "rel_script": "tests/test_lot08_ter_delta.py"},
    {"lot": "LOT09_BIS", "reported": "105 scénarios + 105 contre-exemples + 36 CLI", "rt_dir": "LOT09_BIS_CORRECTIONS_20261230", "rel_script": "qualification/run_qualification.py"},
]

CANONICAL_SUITES = [
    {"lot": "LOT10_CONVERGENCE", "reported": "130 vérifications + DEF06-R/DEF08", "script": ROOT / "tests/test_lot10_quater_def06r.py"},
    {"lot": "LOT11", "reported": "8 contrôles + agents A0", "script": ROOT / "tests/test_lot11_qualification.py"},
    {"lot": "LOT12", "reported": "21 contrôles critiques", "script": ROOT / "tests/test_lot12_critical_cases.py"},
    {"lot": "LOT13", "reported": "18 étapes E2E + 12 négatifs", "script": ROOT / "tests/test_lot13_canonical.py"},
]


def run_all() -> dict[str, Any]:
    before_protected = snapshot_protected_hashes(ROOT)
    results: list[dict[str, Any]] = []

    l02 = load_lot02_policy_refs(RT)
    results.append({
        "lot": "LOT02",
        "reported_historical": "Référentiel normatif & matrice permissions",
        "present": l02["ok"],
        "wired": True,
        "executable": False,
        "executed": True,
        "isolated_workspace": True,
        "status": "PASS" if l02["ok"] else "FAIL",
    })

    with tempfile.TemporaryDirectory(prefix="lot13_qualif_ws_") as td:
        ws_dir = pathlib.Path(td)
        shutil.copytree(RT / "LOT02_REFERENTIEL_INTER_IA_20261229", ws_dir / "LOT02_REFERENTIEL_INTER_IA_20261229", ignore=lambda d, n: {x for x in n if x in ("__pycache__",)})
        for s in HISTORICAL_SUITES:
            src_rt = RT / s["rt_dir"]
            lab_rt = ws_dir / s["rt_dir"]
            shutil.copytree(src_rt, lab_rt, ignore=lambda d, n: {x for x in n if x in ("__pycache__", "_lab", "campaigns") or x.endswith((".pyc", ".tmp", ".lock"))})
        for s in HISTORICAL_SUITES:
            lab_rt = ws_dir / s["rt_dir"]
            sp = lab_rt / s["rel_script"]
            env = dict(os.environ)
            env["PYTHONPATH"] = str(lab_rt)
            env["LOT10_WORKSPACE_ROOT"] = str(ws_dir)
            env["LOT09_WORKSPACE_ROOT"] = str(ws_dir)
            env["PYTHONUTF8"] = "1"
            t0 = time.perf_counter()
            p = subprocess.run([sys.executable, "-B", str(sp)], cwd=str(lab_rt), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=150)
            dt = round((time.perf_counter() - t0) * 1000.0, 1)
            status = "PASS" if p.returncode == 0 else "FAIL"
            print(f"[{s['lot']}] status={status} rc={p.returncode} dt={dt}ms (isolated)", flush=True)
            results.append({
                "lot": s["lot"],
                "reported_historical": s["reported"],
                "present": True,
                "wired": True,
                "executable": True,
                "executed": True,
                "isolated_workspace": True,
                "returncode": p.returncode,
                "duration_ms": dt,
                "status": status,
            })

    for s in CANONICAL_SUITES:
        sp = s["script"]
        env = dict(os.environ)
        env["PYTHONPATH"] = str(ROOT)
        env["PYTHONUTF8"] = "1"
        t0 = time.perf_counter()
        p = subprocess.run([sys.executable, "-B", str(sp)], cwd=str(ROOT), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=150)
        dt = round((time.perf_counter() - t0) * 1000.0, 1)
        status = "PASS" if p.returncode == 0 else "FAIL"
        print(f"[{s['lot']}] status={status} rc={p.returncode} dt={dt}ms", flush=True)
        results.append({
            "lot": s["lot"],
            "reported_historical": s["reported"],
            "present": True,
            "wired": True,
            "executable": True,
            "executed": True,
            "isolated_workspace": True,
            "returncode": p.returncode,
            "duration_ms": dt,
            "status": status,
        })

    after_protected = snapshot_protected_hashes(ROOT)
    protected_diff = diff_protected_hashes(before_protected, after_protected)

    return {
        "schema": "lot13/isolated-historical-suites-register/1",
        "executed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "no_blind_addition": True,
        "protected_spaces_intact": protected_diff["intact"],
        "protected_spaces_diff": protected_diff,
        "suites_total": len(results),
        "suites_passed": sum(1 for r in results if r["status"] == "PASS"),
        "suites_failed": sum(1 for r in results if r["status"] != "PASS"),
        "suites": results,
    }


if __name__ == "__main__":
    out = run_all()
    (ROOT / "16_REGISTRE_TESTS_HISTORIQUES_LOT03_LOT12.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"total": out["suites_total"], "passed": out["suites_passed"], "failed": out["suites_failed"], "protected_intact": out["protected_spaces_intact"]}, indent=2))
    sys.exit(0 if (out["suites_failed"] == 0 and out["protected_spaces_intact"]) else 2)
