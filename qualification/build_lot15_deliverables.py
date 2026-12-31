"""Générateur des livrables finaux LOT15 (Graphify) et du manifeste 52_MANIFEST_LOT15_SHA256.json."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from moteur.storage import atomic_write_json, sha256_bytes, utc_now


def main() -> None:
    remote_sha = "f1ad5a04f61e6085415a638c93a6f354745a2aa1"

    (ROOT / "00_LOT15_REPORT.md").write_text(
        "# RAPPORT DE CLÔTURE — LOT15 — GRAPHIFY ET CONVERGENCE TOOLING\n\n"
        "## Statut\n"
        "**`LOT15_GRAPHIFY_READY_FOR_REVIEW`**\n\n"
        "## 1. Convergence & mutualisation `obsidia-tooling`\n"
        "- Branche d'intégration `integration/harness-lots01-14` convergée avec `origin/main` (`v0.4.8`) sans toucher à `main`.\n"
        "- Suite `test_harness_native01..05` : **`48/48 PASS`** + `test_heritage_tool.py` (`v0.4.8`) : **`3/3 PASS`**.\n"
        f"- Mutualisation LOT15 poussée sur `origin/integration/harness-lots01-14` : commit **`{remote_sha}`** vérifié.\n\n"
        "## 2. Capacités LOT15 — Graphify\n"
        "- `moteur/lot15_graphify.py` + `tests/test_lot15_graphify.py` : graphes typés (`CAT28`–`CAT37`), séparation stricte `CANDIDATE_NOT_ATTESTED` vs `ATTESTED_FUNCTIONAL`, `signature != graph`, détection de cycles et composantes connexes (`5/5 PASS`, `0` appel LLM).\n"
        "- Agent unifié `ag-lot15-graph-builder` enregistré dans `registres/unified_agents_registry.json`.\n\n"
        "## 3. Suite LOT16–LOT26\n"
        "- `02_PLAN_DIRECTEUR_ORIGINAL_26_LOTS.md` ne contient qu'un extrait LOT08–LOT10 ; la définition détaillée des lots LOT16–LOT26 du plan original est requise pour ouvrir LOT16 sans inventer d'objectifs.\n",
        encoding="utf-8",
    )

    (ROOT / "51_CHECKPOINT_LOT15.md").write_text(
        "# CHECKPOINT CLÔTURE — LOT15\n\n"
        "- Statut : `LOT15_GRAPHIFY_READY_FOR_REVIEW`\n"
        f"- Commit distant `obsidia-tooling` (`integration/harness-lots01-14`) : `{remote_sha}`\n"
        "- Manifestes précédents conservés : `15_`, `16_`, `31_`, `50_MANIFEST_LOT14_SHA256.json`\n"
        "- Manifeste de distribution désigné : `52_MANIFEST_LOT15_SHA256.json`\n"
        "- Prochaine décision requise pour LOT16–LOT26 : fournir la section LOT16–LOT26 du plan directeur original des 26 lots.\n"
        "- `KX108_MUTATION=FALSE`, `BRODY_MUTATION=FALSE`, `OTHER_RUNS_INTERRUPTED=FALSE`, `DEPLOYMENT=NONE`, `RELEASE=HOLD`, crédits `UNKNOWN`\n",
        encoding="utf-8",
    )

    files: dict[str, str] = {}
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(ROOT).as_posix()
        if rel.startswith(("campaigns/", ".venv/", "vendor/")) or "/__pycache__/" in rel or rel.startswith("__pycache__/"):
            continue
        if rel == "52_MANIFEST_LOT15_SHA256.json" or rel.endswith((".tmp", ".lock", ".pyc")):
            continue
        files[rel] = sha256_bytes(p.read_bytes())

    atomic_write_json(ROOT / "52_MANIFEST_LOT15_SHA256.json", {
        "schema": "lot15/closure-binary-manifest/1",
        "generated_at": utc_now(),
        "tooling_integration_commit": remote_sha,
        "previous_manifests": ["15_MANIFEST_SHA256.json", "16_MANIFEST_CONSOLIDATION_SHA256.json", "31_MANIFEST_CLOTURE_SHA256.json", "50_MANIFEST_LOT14_SHA256.json"],
        "hash_method": "raw_binary_sha256",
        "count": len(files),
        "files": files,
    })
    m52 = json.loads((ROOT / "52_MANIFEST_LOT15_SHA256.json").read_text(encoding="utf-8"))["files"]
    miss = [k for k, v in m52.items() if not (ROOT / k).is_file() or sha256_bytes((ROOT / k).read_bytes()) != v]
    print("M52_COUNT:", len(m52), "MISMATCHES:", len(miss))


if __name__ == "__main__":
    main()
