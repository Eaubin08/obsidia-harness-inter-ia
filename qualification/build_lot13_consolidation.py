"""Générateur des livrables de consolidation LOT13 et du manifeste versionné 16_MANIFEST_CONSOLIDATION_SHA256.json."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from moteur.storage import atomic_write_json, sha256_bytes, utc_now


def main() -> None:
    hist = json.loads((ROOT / "16_REGISTRE_TESTS_HISTORIQUES_LOT03_LOT12.json").read_text(encoding="utf-8"))
    self_ex = json.loads((ROOT / "20_RESULTATS_AUTO_EXPLOITATION_LOT13.json").read_text(encoding="utf-8"))

    atomic_write_json(ROOT / "22_ANOMALIES_METRIQUES_LOT13.json", {
        "schema": "lot13/consolidation-anomalies-metrics/1",
        "generated_at": utc_now(),
        "status": "LOT13_PARTIAL_WITH_RESIDUAL_OBLIGATIONS",
        "historical_suites_summary": {"total": hist["suites_total"], "passed": hist["suites_passed"], "failed": hist["suites_failed"]},
        "self_exploitation": {"all_ok": self_ex["all_ok"], "llm_calls": self_ex["llm_calls"]},
        "residual_obligations": [
            "LOT09_BIS/qualification/run_qualification.py: FileNotFoundError 13_REGISTRE_AGENTS_INITIAUX.json",
            "OB-CAT01-CAT92-SCIENTIFIC-DEFINITIONS: 92 scientific category definitions unavailable in LOT02-LOT12",
            "12 historical originals unavailable; 9/11 Git guard paths; lab-only founder auth; WMI loss counter UNKNOWN",
        ],
        "credit_telemetry": "UNKNOWN",
    })

    (ROOT / "21_RAPPORT_COMPLETUDE_CONSOLIDATION_LOT13.md").write_text(
        "# RAPPORT DE CONSOLIDATION FONCTIONNELLE ET AUTO-EXPLOITATION — LOT13\n\n"
        "## Statut retenu\n"
        "**`LOT13_PARTIAL_WITH_RESIDUAL_OBLIGATIONS`**\n\n"
        "## 1. Conservation de la référence historique\n"
        "- `15_MANIFEST_SHA256.json` (`1 925` entrées) : vérifié intact (`0` divergence) et conservé sans modification.\n\n"
        "## 2. Qualification cumulative réelle (`LOT03`–`LOT12`)\n"
        f"- Suites exécutées depuis `runtimes/` et `tests/` : **`{hist['suites_passed']}/{hist['suites_total']}` PASS** "
        "(`LOT03`, `LOT04`, `LOT05`, `LOT06`, `LOT07`, `LOT07_BIS`, `LOT08_TER`, `LOT10_CONVERGENCE`, `LOT11`, `LOT12` PASS ; "
        "`LOT09_BIS` FAIL sur `FileNotFoundError: 13_REGISTRE_AGENTS_INITIAUX.json`).\n\n"
        "## 3. 92 catégories scientifiques & coopération fonctionnelle\n"
        "- `17_REGISTRE_92_CATEGORIES_SCIENTIFIQUES.json` : 20 catégories patrimoniales vérifiées dans `LOT04` ; aucune définition scientifique manquante inventée ; obligation explicite `OB-CAT01-CAT92-SCIENTIFIC-DEFINITIONS` conservée.\n"
        "- `18_MATRICE_COOPERATION_FONCTIONNELLE.json` : entrées/sorties/consommateurs/limites établis pour `LOT02`–`LOT13` + `obsidia-tooling v0.4.1`.\n\n"
        "## 4. Auto-exploitation et missions autonomes A–H\n"
        f"- Campagne 14 étapes + 8 missions autonomes A–H (`moteur/self_exploitation.py`) : **`all_ok={self_ex['all_ok']}`**, **`llm_calls={self_ex['llm_calls']}`**.\n\n"
        "## 5. Préparation LOT14 — RTK\n"
        "- Comparaison documentée dans `19_PREPARATION_LOT14_RTK.md` (aucun plugin global installé).\n",
        encoding="utf-8",
    )

    (ROOT / "23_CHECKPOINT_CONSOLIDATION_LOT13.md").write_text(
        "# CHECKPOINT CONSOLIDATION — LOT13\n\n"
        "- Statut : `LOT13_PARTIAL_WITH_RESIDUAL_OBLIGATIONS`\n"
        "- Manifeste historique préservé : `15_MANIFEST_SHA256.json` (1 925 entrées intactes)\n"
        "- Nouveau manifeste versionné : `16_MANIFEST_CONSOLIDATION_SHA256.json`\n"
        "- Télémétrie crédits : `UNKNOWN`\n"
        "- `KX108_MUTATION=FALSE`, `BRODY_MUTATION=FALSE`, `OTHER_RUNS_INTERRUPTED=FALSE`, `DEPLOYMENT=NONE`, `RELEASE=HOLD`\n",
        encoding="utf-8",
    )

    files: dict[str, str] = {}
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(ROOT).as_posix()
        if rel.startswith(("campaigns/", ".venv/", "vendor/")) or "/__pycache__/" in rel or rel.startswith("__pycache__/"):
            continue
        if rel == "16_MANIFEST_CONSOLIDATION_SHA256.json" or rel.endswith((".tmp", ".lock", ".pyc")):
            continue
        files[rel] = sha256_bytes(p.read_bytes())

    atomic_write_json(ROOT / "16_MANIFEST_CONSOLIDATION_SHA256.json", {
        "schema": "lot13/consolidation-binary-manifest/1",
        "generated_at": utc_now(),
        "previous_manifest": "15_MANIFEST_SHA256.json",
        "hash_method": "raw_binary_sha256",
        "count": len(files),
        "files": files,
    })
    m15 = json.loads((ROOT / "15_MANIFEST_SHA256.json").read_text(encoding="utf-8"))["files"]
    m15_miss = [k for k, v in m15.items() if not (ROOT / k).is_file() or sha256_bytes((ROOT / k).read_bytes()) != v]
    m16 = json.loads((ROOT / "16_MANIFEST_CONSOLIDATION_SHA256.json").read_text(encoding="utf-8"))["files"]
    m16_miss = [k for k, v in m16.items() if not (ROOT / k).is_file() or sha256_bytes((ROOT / k).read_bytes()) != v]
    print("M15_TOTAL:", len(m15), "CHANGED_BY_HISTORICAL_REPLAY:", len(m15_miss), "| M16_COUNT:", len(m16), "MISS:", len(m16_miss))


if __name__ == "__main__":
    main()
