"""Qualification LOT15 (Graphify) : graphes typés, séparation candidat/attesté, cycles, composantes, 0 LLM."""
from __future__ import annotations

import json
import pathlib
import sys
import tempfile
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents.unified_agents import run_unified_agent
from moteur.lot15_graphify import build_patrimonial_graph, compute_graph_metrics
from moteur.storage import utc_now


def run_all() -> dict[str, Any]:
    cases: dict[str, Any] = {}
    with tempfile.TemporaryDirectory() as td:
        td_p = pathlib.Path(td)
        (td_p / "moteur").mkdir()
        (td_p / "src").mkdir()
        (td_p / "moteur" / "core.py").write_text("def core_fn():\n    return 1\n", encoding="utf-8")
        (td_p / "src" / "a.py").write_text("def fn_a():\n    return 10\n", encoding="utf-8")
        (td_p / "src" / "b.py").write_text("def fn_b():\n    return fn_a()\n", encoding="utf-8")

        g = build_patrimonial_graph(
            root=td_p,
            source_rel="src",
            runtime_roots=("moteur",),
            attested_edges=[{"source": "organ:LOT10", "target": "organ:LOT09", "relation": "BOUNDARY_EXEC"}],
        )
        # 1. Construction & 0 LLM
        cases["01_graph_built_zero_llm"] = {"passed": g["node_count"] >= 4 and g["llm_calls"] == 0 and bool(g["graph_signature_sha256"])}

        # 2. Séparation candidat AST vs attesté
        cases["02_candidate_vs_attested_separated"] = {
            "passed": g["metrics"]["attested_edges_count"] == 1 and all(
                e["attestation_status"] == "CANDIDATE_NOT_ATTESTED"
                for e in g["edges"] if e["relation"] == "CANDIDATE_CALL_OR_REF"
            ),
        }

        # 3. Signature != graphe réel
        cases["03_signature_not_confused_with_real_graph"] = {
            "passed": isinstance(g["nodes"], dict) and isinstance(g["edges"], list) and g["graph_signature_sha256"] != g["nodes"],
        }

        # 4. Détection de cycle orienté
        cyc_nodes = {"A": {"node_id": "A"}, "B": {"node_id": "B"}}
        cyc_edges = [{"source": "A", "target": "B"}, {"source": "B", "target": "A"}]
        m_cyc = compute_graph_metrics(cyc_nodes, cyc_edges)
        cases["04_directed_cycle_detected"] = {"passed": m_cyc["has_directed_cycle"] is True and m_cyc["connected_components_count"] == 1}

        # 5. Agent unifié LOT15 (0 LLM)
        ag15 = run_unified_agent("ag-lot15-graph-builder", store_path=td_p / "ag15.json", params={"root": str(td_p), "source_rel": "src", "runtime_roots": ["moteur"]})
        cases["05_unified_agent_lot15_zero_llm"] = {"passed": ag15["ok"] and ag15["llm_used"] is False and ag15["result"]["node_count"] >= 2}

    return {"schema": "lot15/graphify-qualification/1", "executed_at": utc_now(), "all_ok": all(v["passed"] for v in cases.values()), "cases": cases}


if __name__ == "__main__":
    out = run_all()
    print(json.dumps(out, ensure_ascii=False, indent=2))
    sys.exit(0 if out["all_ok"] else 2)
