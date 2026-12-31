"""Registre et dispatch unifié des agents déterministes A0 du runtime canonique LOT13."""
from __future__ import annotations

import pathlib
from typing import Any

from agents.lot11_agents import run_agent as run_lot11_agent
from agents.lot12_agents import run_lot12_agent
from moteur.lot14_io_optimizer import optimize_io
from moteur.lot15_graphify import build_patrimonial_graph


def run_unified_agent(agent_id: str, *, store_path: pathlib.Path, params: dict[str, Any] | None = None) -> dict[str, Any]:
    if agent_id.startswith("ag-lot11-"):
        return run_lot11_agent(agent_id, store_path=store_path, params=params)
    if agent_id.startswith("ag-lot12-"):
        return run_lot12_agent(agent_id, store_path=store_path, params=params)
    if agent_id == "ag-lot14-io-optimizer":
        p = params or {}
        res = optimize_io(
            raw_text=str(p.get("raw_text", "")),
            returncode=int(p.get("returncode", 0)),
            mode=str(p.get("mode", "E")),
            artifact_kind=str(p.get("artifact_kind", "command_output")),
        )
        return {"ok": res["preservation"]["preserved"], "agent_id": agent_id, "llm_used": False, "result": res}
    if agent_id == "ag-lot15-graph-builder":
        p = params or {}
        res = build_patrimonial_graph(
            root=pathlib.Path(str(p["root"])),
            source_rel=str(p["source_rel"]),
            runtime_roots=tuple(p.get("runtime_roots") or ("moteur",)),
            attested_edges=p.get("attested_edges"),
        )
        return {"ok": res["node_count"] >= 0, "agent_id": agent_id, "llm_used": False, "result": res}
    return {"ok": False, "agent_id": agent_id, "llm_used": False, "error": "unknown_unified_agent"}
