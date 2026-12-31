from __future__ import annotations

import datetime
import hashlib
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "15_MANIFEST_SHA256.json"


def excluded(path: pathlib.Path) -> bool:
    rel = path.relative_to(ROOT).as_posix()
    return (
        rel == MANIFEST.name
        or rel.startswith("campaigns/")
        or rel.startswith("replay_copies/")
        or "__pycache__" in path.parts
        or rel == "preuves/lot10_store.json"
        or rel.endswith((".tmp", ".lock"))
    )


files = {}
for path in sorted(ROOT.rglob("*")):
    if path.is_file() and not excluded(path):
        files[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
payload = {
    "schema": "lot10/convergence-binary-manifest/1",
    "hash_method": "raw_binary_sha256",
    "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "files_excluded_from_self": [MANIFEST.name, "campaigns/**", "replay_copies/**", "**/__pycache__/**", "preuves/lot10_store.json", "**/*.tmp", "**/*.lock"],
    "file_count": len(files),
    "files": files,
}
MANIFEST.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"manifest": str(MANIFEST), "file_count": len(files)}, ensure_ascii=False))
