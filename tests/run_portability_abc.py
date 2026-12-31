"""Qualification de portabilité sur les trois environnements A, B, C (et test d'indisponibilité)."""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from moteur.storage import utc_now


def _copy_lab(dst: pathlib.Path) -> None:
    for p in ROOT.rglob("*"):
        rel = p.relative_to(ROOT)
        if "campaigns" in rel.parts or "__pycache__" in rel.parts:
            continue
        if rel.parts and rel.parts[0] == "preuves" and p.name == "lot10_store.json":
            continue
        target = dst / rel
        if p.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, target)


def _run_in_env(env_root: pathlib.Path, *, label: str, unset_pythonutf8: bool = False) -> dict[str, Any]:
    env = dict(os.environ)
    if unset_pythonutf8:
        env.pop("PYTHONUTF8", None)
        env.pop("PYTHONIOENCODING", None)
    env.pop("LOT10_WORKSPACE_ROOT", None)
    env.pop("LOT09_WORKSPACE_ROOT", None)

    def _exec(rel_script: str) -> dict[str, Any]:
        p = subprocess.run(
            [sys.executable, "-B", str(env_root / rel_script)],
            cwd=str(env_root),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=120,
        )
        parsed = None
        try:
            parsed = json.loads(p.stdout) if p.stdout.strip() else None
        except Exception:
            parsed = None
        return {"ok": p.returncode == 0, "returncode": p.returncode, "data": parsed}

    t47 = _exec("tests/test_lot10_ter_def04_def07.py")
    t6r = _exec("tests/test_lot10_quater_def06r.py")
    t8 = _exec("tests/test_lot10_quater_def08.py")
    a0 = _exec("adaptateurs/a0_continuous_chain.py")
    mut = _exec("tests/run_mutations.py")

    # Negative test: unavailable mandatory dependency must NOT pass
    env_bad = dict(env)
    with tempfile.TemporaryDirectory() as empty_ws:
        env_bad["LOT10_WORKSPACE_ROOT"] = empty_ws
        p_bad = subprocess.run(
            [sys.executable, "-B", "-c", "from adaptateurs.lot_bridges import check_declared_dependencies; import json, sys; r=check_declared_dependencies(); print(json.dumps(r)); sys.exit(0 if r['ok'] else 2)"],
            cwd=str(env_root),
            env=env_bad,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )
    unavail_detected = p_bad.returncode == 2

    passed = bool(
        t47["ok"]
        and (t47.get("data") or {}).get("all_ok")
        and t6r["ok"]
        and (t6r.get("data") or {}).get("all_ok")
        and t8["ok"]
        and (t8.get("data") or {}).get("all_ok")
        and a0["ok"]
        and (a0.get("data") or {}).get("all_passed")
        and mut["ok"]
        and (mut.get("data") or {}).get("all_detected")
        and unavail_detected
    )
    return {
        "label": label,
        "path": str(env_root),
        "pythonutf8_unset": unset_pythonutf8,
        "passed": passed,
        "def04_def07_ok": bool(t47["ok"] and (t47.get("data") or {}).get("all_ok")),
        "def06r_ok": bool(t6r["ok"] and (t6r.get("data") or {}).get("all_ok")),
        "def08_ok": bool(t8["ok"] and (t8.get("data") or {}).get("all_ok")),
        "a0_chain_ok": bool(a0["ok"] and (a0.get("data") or {}).get("all_passed")),
        "mutations_ok": bool(mut["ok"] and (mut.get("data") or {}).get("all_detected")),
        "unavailable_dependency_rejected": unavail_detected,
    }


def run_portability_abc() -> dict[str, Any]:
    res_a = _run_in_env(ROOT, label="A_LOT10_TER_ROOT", unset_pythonutf8=False)
    with tempfile.TemporaryDirectory() as td_b, tempfile.TemporaryDirectory() as td_c:
        env_b = pathlib.Path(td_b) / "LOT10_TER_COPY"
        env_c = pathlib.Path(td_c) / "labo copie avec espaces été" / "LOT10_TER"
        _copy_lab(env_b)
        _copy_lab(env_c)
        res_b = _run_in_env(env_b, label="B_INDEPENDENT_COPY", unset_pythonutf8=True)
        res_c = _run_in_env(env_c, label="C_SPACES_ACCENTS_NO_PYTHONUTF8", unset_pythonutf8=True)

    all_ok = res_a["passed"] and res_b["passed"] and res_c["passed"]
    return {
        "schema": "lot10_ter/portability-abc/1",
        "executed_at": utc_now(),
        "all_ok": all_ok,
        "environments": {"A": res_a, "B": res_b, "C": res_c},
    }


if __name__ == "__main__":
    out = run_portability_abc()
    print(json.dumps(out, ensure_ascii=False, indent=2))
    sys.exit(0 if out["all_ok"] else 2)
