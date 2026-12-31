"""Passerelle d'exécution des outils externes (périmètre isolé vendor/ext_tools_lab).

Chaque fonction exécute réellement l'outil externe et retourne ses codes de sortie et comptages observés.
Aucune installation globale, aucun hook, aucun téléchargement.
"""
from __future__ import annotations

import json
import pathlib
import re
import shutil
import subprocess
import sys
from typing import Any

from moteur.cli_probe import run_pytest_classified

ROOT = pathlib.Path(__file__).resolve().parent.parent
LAB = ROOT / "vendor" / "ext_tools_lab"
RTK = ROOT / "vendor" / "rtk" / ("rtk.exe" if sys.platform == "win32" else "rtk")
GRAPHIFY_PY = LAB / "graphify_venv" / "Scripts" / "python.exe"
CLIHUB_PY = LAB / "clianything_venv" / "Scripts" / "python.exe"
CLIHUB_EXE = LAB / "clianything_venv" / "Scripts" / "cli-hub.exe"


def _run(cmd: list[str], cwd: pathlib.Path | None = None, timeout: int = 120) -> dict[str, Any]:
    try:
        p = subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
        return {"returncode": p.returncode, "stdout": p.stdout, "stderr": p.stderr}
    except (subprocess.TimeoutExpired, OSError) as exc:
        return {"returncode": None, "stdout": "", "stderr": f"{type(exc).__name__}: {exc}"}


def git_commit(path: pathlib.Path) -> str | None:
    r = _run(["git", "rev-parse", "HEAD"], cwd=path, timeout=20)
    return r["stdout"].strip() or None if r["returncode"] == 0 else None


def rtk_external(scratch: pathlib.Path) -> dict[str, Any]:
    scratch.mkdir(parents=True, exist_ok=True)
    f = scratch / "sample.txt"
    f.write_text("alpha\nbeta needle\ngamma\n" * 20, encoding="utf-8")
    (scratch / "sample.json").write_text('{"a":1,"b":{"c":[1,2,3]}}', encoding="utf-8")
    cmds = {
        "version": [str(RTK), "--version"],
        "read": [str(RTK), "read", str(f)],
        "grep": [str(RTK), "grep", "needle", str(scratch)],
        "ls": [str(RTK), "ls", str(scratch)],
        "json": [str(RTK), "json", str(scratch / "sample.json")],
        "wc": [str(RTK), "wc", str(f)],
        "err": [str(RTK), "err", sys.executable, "-c", "print('ok')"],
    }
    res = {k: _run(v, timeout=30) for k, v in cmds.items()}
    summary = {k: {"returncode": v["returncode"], "stdout_bytes": len(v["stdout"]), "stderr_head": v["stderr"][:80]} for k, v in res.items()}
    core = ("version", "read", "json", "err")
    proxies = ("grep", "ls", "wc")
    ok = RTK.exists() and all(res[k]["returncode"] == 0 for k in core)
    return {"ok": ok, "version": res["version"]["stdout"].strip(), "commands": summary,
            "core_commands_ok": [k for k in core if res[k]["returncode"] == 0],
            "native_proxy_commands_failed": [k for k in proxies if res[k]["returncode"] != 0],
            "note": "grep/ls/wc ont retourné un code non nul sur cet hôte Windows ; échec conservé comme limite observée, cause non investiguée"}


def floorplan_external(code_dir: pathlib.Path) -> dict[str, Any]:
    """Exécute le scan Floorplan externe sur une copie isolée et retourne le comptage de fichiers de code."""
    scan = LAB / "floorplan" / "skills" / "floorplan" / "scripts" / "scan.mjs"
    r = _run(["node", str(scan)], cwd=code_dir, timeout=120)
    scan_json = next(iter(code_dir.rglob("scan.json")), None)
    py_files = None
    if scan_json:
        try:
            data = json.loads(scan_json.read_text(encoding="utf-8"))
            py_files = sum(1 for k in json.dumps(data).split('"') if k.endswith(".py"))
        except (OSError, ValueError):
            pass
    m = re.search(r"python (\d+) files", r["stdout"])
    return {"ok": r["returncode"] == 0 and m is not None, "returncode": r["returncode"],
            "python_files_reported": int(m.group(1)) if m else None, "scan_json_found": bool(scan_json), "py_refs_in_scan_json": py_files,
            "stderr_tail": r["stderr"][-200:]}


def graphify_external(code_dir: pathlib.Path) -> dict[str, Any]:
    code = (
        "import json,pathlib,sys;"
        "from graphify.extract import collect_files,extract;"
        "from graphify.build import build_from_json;"
        "from graphify.cluster import cluster;"
        f"root=pathlib.Path(r'{code_dir}');files=collect_files(root);res=extract(files);G=build_from_json(res);c=cluster(G);"
        "print('GFY_JSON'+json.dumps({'files':len(files),'nodes':G.number_of_nodes(),'edges':G.number_of_edges(),'communities':len(c)}))"
    )
    r = _run([str(GRAPHIFY_PY), "-c", code], timeout=240)
    m = re.search(r"GFY_JSON(\{.*\})", r["stdout"])
    data = json.loads(m.group(1)) if m else {}
    return {"ok": r["returncode"] == 0 and bool(data), "returncode": r["returncode"], **data, "stderr_tail": r["stderr"][-200:]}


def ponytail_external(tests: list[str] | None = None) -> dict[str, Any]:
    tests = tests or ["tests/loc.test.js", "tests/map.test.js", "tests/package.test.js"]
    r = _run(["node", "--test", *tests], cwd=LAB / "ponytail", timeout=300)
    out = r["stdout"]
    def num(key: str) -> int | None:
        m = re.search(rf"ℹ {key} (\d+)", out)
        return int(m.group(1)) if m else None
    return {"ok": r["returncode"] == 0, "returncode": r["returncode"], "tests": num("tests"), "pass": num("pass"), "fail": num("fail"), "files": tests}


def superpowers_inventory() -> dict[str, Any]:
    skills_dir = LAB / "superpowers" / "skills"
    real = sorted(p.parent.name for p in skills_dir.glob("*/SKILL.md"))
    from moteur.lot16_superpowers import SKILL_WORKFLOW_CONTRACT
    contract = sorted(SKILL_WORKFLOW_CONTRACT)
    return {"ok": real == contract, "real_skills": len(real), "contract_skills": len(contract),
            "missing_in_contract": sorted(set(real) - set(contract)), "extra_in_contract": sorted(set(contract) - set(real)),
            "commit": git_commit(LAB / "superpowers")}


def superpowers_node_tests(timeout: int = 90) -> dict[str, Any]:
    d = LAB / "superpowers" / "tests" / "brainstorm-server"
    files = sorted(str(p.relative_to(LAB / "superpowers")).replace("\\", "/") for p in d.glob("*.test.js")) if d.exists() else []
    if not files:
        return {"ok": False, "status": "NO_NODE_TESTS_FOUND"}
    r = _run(["node", "--test", *files], cwd=LAB / "superpowers", timeout=timeout)
    blob = r["stdout"] + r["stderr"]
    status = "PASS" if r["returncode"] == 0 else ("MISSING_NODE_DEPENDENCY_NOT_INSTALLED" if "Cannot find" in blob else "FAIL")
    return {"ok": r["returncode"] == 0, "status": status, "returncode": r["returncode"], "files": len(files), "tail": blob[-200:]}


def cli_anything_external(full_tests: bool = False) -> dict[str, Any]:
    out: dict[str, Any] = {"commit": git_commit(LAB / "cli-anything")}
    if CLIHUB_EXE.exists():
        h = _run([str(CLIHUB_EXE), "--help"], timeout=30)
        out["cli_hub_help"] = {"returncode": h["returncode"], "stdout_bytes": len(h["stdout"])}
    if full_tests:
        out["upstream_tests"] = run_pytest_classified(str(CLIHUB_PY), str(LAB / "cli-anything" / "cli-hub" / "tests"), timeout=600)
    reg = LAB / "cli-anything" / "registry.json"
    if reg.exists():
        from moteur.lot19_cli_anything import load_cli_registry
        disc = load_cli_registry(reg, limit=5)
        out["registry_consumed_by_lot19"] = {"total_available": disc["total_available"], "authority_granted_any": any(x["authority_granted"] for x in disc["sampled"])}
    out["ok"] = bool(out.get("cli_hub_help", {}).get("returncode") == 0 and out.get("registry_consumed_by_lot19", {}).get("total_available", 0) > 10)
    return out


def copy_code_tree(dst: pathlib.Path, src_rel: str = "moteur") -> pathlib.Path:
    shutil.copytree(ROOT / src_rel, dst / src_rel, ignore=shutil.ignore_patterns("__pycache__"), dirs_exist_ok=True)
    return dst
