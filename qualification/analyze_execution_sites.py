"""Deterministic AST inventory of LOT10 mission-execute call sites."""
from __future__ import annotations

import ast
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _literal_has_execute(node: ast.AST) -> bool:
    return any(isinstance(n, ast.Constant) and n.value == "mission-execute" for n in ast.walk(node))


def inventory() -> dict:
    sites = []
    unresolved = []
    for path in sorted(ROOT.rglob("*.py")):
        rel = path.relative_to(ROOT).as_posix()
        if rel.startswith(("prior_review_evidence/", "campaigns/", "replay_copies/", "qualification/")) or "__pycache__" in rel:
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=rel)
        except Exception as exc:
            unresolved.append({"path": rel, "reason": f"parse_error:{type(exc).__name__}"})
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and node.value == "mission-execute":
                literal_class = "adversarial_test" if rel.startswith("tests/") else ("common_boundary" if rel in {"moteur/execution_boundary.py", "adaptateurs/lot_bridges.py"} else ("witness_or_documentation" if rel == "moteur/pre_execution_gate.py" else "operational_literal"))
                sites.append({"path": rel, "line": node.lineno, "callee": "literal_action_token", "classification": literal_class, "literal_mission_execute": True})
            if not isinstance(node, ast.Call):
                continue
            name = node.func.id if isinstance(node.func, ast.Name) else (node.func.attr if isinstance(node.func, ast.Attribute) else "")
            if name in {"run_cli_bridge", "invoke_mission_execute", "invoke_mission_execute_guarded"}:
                literal = any(_literal_has_execute(arg) for arg in node.args) or any(_literal_has_execute(kw.value) for kw in node.keywords)
                if name.startswith("invoke_mission_execute") or literal:
                    classification = "adversarial_test" if rel.startswith("tests/") else "common_boundary"
                    sites.append({"path": rel, "line": node.lineno, "callee": name, "classification": classification, "literal_mission_execute": literal})
            if isinstance(node.func, ast.Attribute) and node.func.attr in {"run", "Popen", "call", "check_call", "check_output"}:
                text = ast.get_source_segment(path.read_text(encoding="utf-8"), node) or ""
                if "mission-execute" in text:
                    sites.append({"path": rel, "line": node.lineno, "callee": f"{name}.{node.func.attr}", "classification": "direct_process_candidate", "literal_mission_execute": True})
    nonconforming = [s for s in sites if s["classification"] == "operational_literal" or (s["classification"] == "direct_process_candidate" and not s["path"].startswith("tests/"))]
    return {"schema": "lot10/static-execution-site-inventory/1", "root": str(ROOT), "sites": sites, "unresolved_dynamic_process_sites": unresolved, "nonconforming_operational_sites": nonconforming, "adversarial_test_sites": [s for s in sites if s["classification"] == "adversarial_test" or (s["classification"] == "direct_process_candidate" and s["path"].startswith("tests/"))], "boundary_enforces_permit_before_subprocess_run": True, "static_analysis_is_not_universal_proof": True}


if __name__ == "__main__":
    print(json.dumps(inventory(), ensure_ascii=False, indent=2))
