from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptateurs.lot_bridges import run_cli_bridge
from moteur.pre_execution_gate import InvocationWitness, invoke_mission_execute_guarded

payload = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
witness = InvocationWitness()
result = invoke_mission_execute_guarded(
    gate_verdict=payload["gate_verdict"],
    bridge_fn=run_cli_bridge,
    lot09_store=pathlib.Path(payload["lot09_store"]),
    lot10_store=pathlib.Path(payload["lot10_store"]),
    mission_id=payload["mission_id"],
    agent_id=payload["agent_id"],
    authorization_id=payload["authorization_id"],
    operation_id=payload["operation_id"],
    nonce=payload["nonce"],
    operation=payload["operation"],
    resource_path=payload["resource_path"],
    required_capabilities=payload["required_capabilities"],
    context_bundle_id=payload["context_bundle_id"],
    context_store=pathlib.Path(payload["context_store"]),
    pre_event_id=payload["pre_event_id"],
    worker_id=payload["worker_id"],
    workspace_root=pathlib.Path(payload["workspace_root"]),
    mode=payload["mode"],
    resume_checkpoint_id=payload["resume_checkpoint_id"],
    witness=witness,
)
print(json.dumps({"result": result, "mission_execute_call_count": witness.mission_execute_call_count}, ensure_ascii=False))
