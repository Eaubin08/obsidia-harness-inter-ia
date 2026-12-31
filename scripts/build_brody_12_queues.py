"""Génère les 12 files persistantes typées Brody sans réinitialiser les acquis (0 LLM)."""
from __future__ import annotations

import json
import pathlib
import sys

HARNESS_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(HARNESS_ROOT) not in sys.path:
    sys.path.insert(0, str(HARNESS_ROOT))

from obsidia_tooling.harness.exhaustive_brody_queues import build_12_exhaustive_brody_queues

if __name__ == "__main__":
    py_exe = HARNESS_ROOT / ".venv" / "Scripts" / "python.exe"
    res = build_12_exhaustive_brody_queues(
        brody_root=pathlib.Path(r"C:\Users\Aubin\Desktop\BRODY_X138_R50_PORTABLE"),
        downloads_root=pathlib.Path(r"C:\Users\Aubin\Downloads"),
        harness_root=HARNESS_ROOT,
        out_dir=HARNESS_ROOT / "queues" / "PC_FIXE" / "brody_exhaustive",
        runtime_python=str(py_exe) if py_exe.exists() else sys.executable,
    )
    (HARNESS_ROOT / "139_DENOMINATEUR_EXHAUSTIF_BRODY.json").write_text(
        json.dumps(res, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))
