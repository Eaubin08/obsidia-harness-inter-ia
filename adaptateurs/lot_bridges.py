"""Ponts fonctionnels portables vers LOT02–LOT09 BIS sans modifier les originaux."""
from __future__ import annotations

import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import time
from typing import Any

LOT10_ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(LOT10_ROOT) not in sys.path:
    sys.path.insert(0, str(LOT10_ROOT))

from moteur.storage import utf8_subprocess_env

LOT03_OUTPUT_CONTRACT_VERSION = "lot10_ter/cli-bridge-result/1"

LOT_SCRIPTS = {
    "LOT03": ("LOT03_DISCIPLINE_GIT_INTER_IA_20261229", "moteur", "lot03_git.py"),
    "LOT04": ("LOT04_PATRIMOINE_INTER_IA_20261229", "moteur", "lot04_registry.py"),
    "LOT05": ("LOT05_CHANTIERS_INTER_IA_20261229", "moteur", "lot05_chantiers.py"),
    "LOT06": ("LOT06_PERSISTANCE_INTER_IA_20261229", "moteur", "lot06_reprise.py"),
    "LOT07": ("LOT07_ROUTAGE_MODELES_INTER_IA_20261229", "moteur", "lot07_routage.py"),
    "LOT07_BIS": ("LOT07_BIS_TELEMETRIE_INTER_IA_20261229", "moteur", "telemetrie.py"),
    "LOT08_TER": ("LOT08_TER_CONSOLIDATION_20261229", "moteur", "lot08_contexte.py"),
    "LOT09_BIS": ("LOT09_BIS_CORRECTIONS_20261230", "moteur", "lot09_agents.py"),
}


def _declared_dependencies_root() -> pathlib.Path | None:
    contract_path = LOT10_ROOT / "05_CONTRAT_DISTRIBUTION.json"
    if not contract_path.exists():
        return None
    try:
        data = json.loads(contract_path.read_text(encoding="utf-8"))
        ext_root = (data.get("external_dependencies_root") or "").strip()
        if ext_root:
            p = pathlib.Path(ext_root).expanduser().resolve()
            if p.exists():
                return p
    except Exception:
        return None
    return None


def resolve_workspace_root(workspace_root: str | pathlib.Path | None = None) -> pathlib.Path:
    if workspace_root is not None:
        return pathlib.Path(workspace_root).expanduser().resolve()
    env_root = os.environ.get("LOT10_WORKSPACE_ROOT", "").strip() or os.environ.get("LOT09_WORKSPACE_ROOT", "").strip()
    if env_root:
        return pathlib.Path(env_root).expanduser().resolve()
    bundled_root = (LOT10_ROOT / "runtimes").resolve()
    if (bundled_root / "LOT03_DISCIPLINE_GIT_INTER_IA_20261229").exists() and (bundled_root / "LOT09_BIS_CORRECTIONS_20261230").exists():
        return bundled_root
    parent_root = LOT10_ROOT.parent.resolve()
    if (parent_root / "LOT03_DISCIPLINE_GIT_INTER_IA_20261229").exists() or (parent_root / "LOT09_BIS_CORRECTIONS_20261230").exists():
        return parent_root
    declared = _declared_dependencies_root()
    if declared is not None:
        return declared
    return parent_root


def resolve_script(key: str, workspace_root: str | pathlib.Path | None = None) -> pathlib.Path:
    root = resolve_workspace_root(workspace_root)
    return root.joinpath(*LOT_SCRIPTS[key])


def check_declared_dependencies(workspace_root: str | pathlib.Path | None = None) -> dict[str, Any]:
    root = resolve_workspace_root(workspace_root)
    deps: dict[str, Any] = {}
    for key in LOT_SCRIPTS:
        sp = resolve_script(key, workspace_root=root)
        deps[key] = {"path": str(sp), "available": sp.is_file()}
    l02 = load_lot02_policy_refs(workspace_root=root)
    deps["LOT02"] = {"path": l02["root"], "available": l02["ok"]}
    all_ok = all(v["available"] for v in deps.values())
    return {"ok": all_ok, "workspace_root": str(root), "dependencies": deps}


def run_cli_bridge(
    key: str,
    args: list[str],
    *,
    workspace_root: str | pathlib.Path | None = None,
    timeout: float = 30.0,
    expect_json: bool = False,
    execution_permit: Any = None,
) -> dict[str, Any]:
    if "mission-execute" in args:
        # All LOT10 -> LOT09 execution attempts cross this last bridge guard.
        from moteur.execution_permit import consume_execution_permit

        try:
            store_arg = args[args.index("--store") + 1]
            mission_id = args[args.index("--id") + 1]
            worker_id = args[args.index("--worker") + 1]
            store_key = str(pathlib.Path(store_arg).resolve())
        except (ValueError, IndexError):
            store_key, mission_id, worker_id = "", "", ""
        allowed, permit_reason = consume_execution_permit(
            execution_permit,
            store_path=store_key,
            mission_id=mission_id,
            worker_id=worker_id,
        )
        if key != "LOT09_BIS" or not allowed:
            return {
                "schema": LOT03_OUTPUT_CONTRACT_VERSION,
                "component": key,
                "ok": False,
                "status": "BLOCKED_BY_EXECUTION_BOUNDARY",
                "returncode": 2,
                "duration_ms": 0.0,
                "duration_ms_optional": False,
                "stdout": "",
                "stderr": "",
                "data": None,
                "command": ["<not-started>", *args],
                "error": permit_reason if key == "LOT09_BIS" else "mission_execute_component_forbidden",
                "process_started": False,
                "invoked": False,
            }
    script = resolve_script(key, workspace_root)
    cmd = [sys.executable, "-B", str(script), *args]
    if not script.exists():
        return {
            "schema": LOT03_OUTPUT_CONTRACT_VERSION,
            "component": key,
            "ok": False,
            "status": "UNAVAILABLE",
            "returncode": 2,
            "duration_ms": 0.0,
            "duration_ms_optional": False,
            "stdout": "",
            "stderr": "",
            "data": None,
            "script": str(script),
            "command": cmd,
            "error": "missing_component",
            "path": str(script),
        }
    env = utf8_subprocess_env({"LOT09_WORKSPACE_ROOT": str(resolve_workspace_root(workspace_root))})
    t0 = time.perf_counter()
    try:
        p = subprocess.run(
            cmd,
            cwd=str(script.parent.parent),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as exc:
        dt = round((time.perf_counter() - t0) * 1000.0, 3)
        return {
            "schema": LOT03_OUTPUT_CONTRACT_VERSION,
            "component": key,
            "ok": False,
            "status": "TECHNICAL_ERROR",
            "returncode": 124,
            "duration_ms": dt,
            "duration_ms_optional": False,
            "stdout": exc.stdout or "" if isinstance(exc.stdout, str) else "",
            "stderr": exc.stderr or "" if isinstance(exc.stderr, str) else "",
            "data": None,
            "script": str(script),
            "command": cmd,
            "error": f"timeout_expired:{timeout}",
        }
    except OSError as exc:
        dt = round((time.perf_counter() - t0) * 1000.0, 3)
        return {
            "schema": LOT03_OUTPUT_CONTRACT_VERSION,
            "component": key,
            "ok": False,
            "status": "TECHNICAL_ERROR",
            "returncode": 2,
            "duration_ms": dt,
            "duration_ms_optional": False,
            "stdout": "",
            "stderr": "",
            "data": None,
            "script": str(script),
            "command": cmd,
            "error": f"os_error:{exc}",
        }

    dt = round((time.perf_counter() - t0) * 1000.0, 3)
    parsed = None
    try:
        parsed = json.loads(p.stdout) if p.stdout.strip() else None
    except Exception:
        parsed = None

    if p.returncode == 0:
        if expect_json and parsed is None:
            status = "INVALID_OUTPUT"
            ok = False
            err = "expected_json_missing_or_invalid"
        else:
            status = "NOMINAL"
            ok = True
            err = None
    else:
        status = "PARTIAL" if parsed is not None else "TECHNICAL_ERROR"
        ok = False
        err = f"nonzero_exit:{p.returncode}"

    return {
        "schema": LOT03_OUTPUT_CONTRACT_VERSION,
        "component": key,
        "ok": ok,
        "status": status,
        "returncode": p.returncode,
        "duration_ms": dt,
        "duration_ms_optional": False,
        "stdout": p.stdout,
        "stderr": p.stderr,
        "data": parsed,
        "script": str(script),
        "command": cmd,
        "error": err,
        "process_started": True,
    }


def load_lot02_policy_refs(workspace_root: str | pathlib.Path | None = None) -> dict[str, Any]:
    root = resolve_workspace_root(workspace_root) / "LOT02_REFERENTIEL_INTER_IA_20261229"
    files = ["07_POLITIQUE_SECURITE.md", "10_DECISIONS_UTILISATEUR.md", "13_POLITIQUE_AUTONOMIE.md", "19_MATRICE_PERMISSIONS.csv", "22_BACKLOG_SECURITE_LOT10.md"]
    found = {f: (root / f).exists() for f in files}
    return {"ok": all(found.values()), "root": str(root), "files": found}


def prepare_lot08_ter_context(
    lot08_store: pathlib.Path,
    *,
    chantier: str,
    mission: str,
    agent_id: str,
    task: str,
    units: list[dict[str, Any]],
    workspace_root: str | pathlib.Path | None = None,
) -> dict[str, Any]:
    ter_root = resolve_workspace_root(workspace_root) / "LOT08_TER_CONSOLIDATION_20261229"
    cc_path = ter_root / "moteur" / "context_core.py"
    st_path = ter_root / "moteur" / "storage.py"
    if not cc_path.exists():
        return {"ok": False, "error": "lot08_ter_not_found"}

    if "lot08ter_storage" not in sys.modules:
        sp_st = importlib.util.spec_from_file_location("lot08ter_storage", st_path)
        mod_st = importlib.util.module_from_spec(sp_st)
        sys.modules["lot08ter_storage"] = mod_st
        sp_st.loader.exec_module(mod_st)
    if "lot08ter_context_core" not in sys.modules:
        prev_st = sys.modules.get("moteur.storage")
        sys.modules["moteur.storage"] = sys.modules["lot08ter_storage"]
        try:
            sp_cc = importlib.util.spec_from_file_location("lot08ter_context_core", cc_path)
            mod_cc = importlib.util.module_from_spec(sp_cc)
            sys.modules["lot08ter_context_core"] = mod_cc
            sp_cc.loader.exec_module(mod_cc)
        finally:
            if prev_st is not None:
                sys.modules["moteur.storage"] = prev_st
            else:
                sys.modules.pop("moteur.storage", None)

    cc = sys.modules["lot08ter_context_core"]
    unit_ids = []
    for u in units:
        res = cc.register_unit(
            lot08_store,
            unit_type=u.get("type", "INSTRUCTION"),
            source=u.get("source", f"lot10://{mission}/{u['unit_id']}"),
            chantier=chantier,
            mission=mission,
            agent_id=u.get("agent_id", agent_id),
            content=u.get("content", ""),
        )
        unit_ids.append(res["unit_id"])
    perimeter = {
        "chantier_id": chantier,
        "mission_id": mission,
        "agent_id": agent_id,
        "explicitly_shared_unit_ids": [],
    }
    bundle = cc.build_bundle(
        lot08_store,
        chantier=chantier,
        mission=mission,
        task=task,
        target_model="lot10-security",
        budget_bytes=65536,
        perimeter=perimeter,
    )
    verif = cc.verify_bundle(bundle)
    return {"ok": bool(verif.get("valid")), "bundle_id": bundle.get("bundle_id"), "bundle_sha256": bundle.get("manifest", {}).get("bundle_sha256"), "context_store": str(lot08_store.resolve()), "verify": verif}
