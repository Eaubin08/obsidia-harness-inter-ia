from __future__ import annotations

import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["LOT10_PROCESS_MARKERS"] = str(ROOT / "qualification" / "wmi_case_markers.jsonl")
from tests.test_lot10_quater_def06r import run_all

result = run_all()
(ROOT / "qualification" / "wmi_stage_results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({"all_ok": result.get("all_ok"), "stage_results": str(ROOT / "qualification" / "wmi_stage_results.json")}), flush=True)
raise SystemExit(0 if result.get("all_ok") else 2)
