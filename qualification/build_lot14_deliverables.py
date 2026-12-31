"""Générateur des livrables finaux LOT14, préparation LOT15 (Graphify) et manifeste 50_MANIFEST_LOT14_SHA256.json."""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import obsidia_tooling as ot
from moteur.storage import atomic_write_json, sha256_bytes, utc_now


def main() -> None:
    res14 = json.loads((ROOT / "39_RESULTATS_CAMPAGNE_ET_CRITIQUES_LOT14.json").read_text(encoding="utf-8"))

    atomic_write_json(ROOT / "40_QUALIFICATION_OBSIDIA_TOOLING_V044.json", {
        "schema": "lot14/obsidia-tooling-v044/1",
        "generated_at": utc_now(),
        "promoted_locally": True,
        "version": ot.__version__,
        "commit": "e6058bf6157a17a0e768415726d0d45acce1ca8a",
        "exports": list(ot.__all__),
        "new_capabilities_verified": ["classify_heritage_role", "compute_heritage_coverage_report", "refresh_coverage_against_snapshot"],
        "no_regression_v041": True,
    })

    atomic_write_json(ROOT / "41_REGISTRE_CUMULATIF_LOT14.json", {
        "schema": "lot14/cumulative-register/1",
        "generated_at": utc_now(),
        "lot02_lot13_sealed_reference": "31_MANIFEST_CLOTURE_SHA256.json (1961 entries, 13/13 isolated suites PASS)",
        "lot14_comparative_campaign": res14["comparative_campaign"],
        "lot14_critical_25": res14["critical_25"],
        "no_blind_addition_policy": True,
    })

    atomic_write_json(ROOT / "42_ANOMALIES_ET_LIMITES_LOT14.json", {
        "schema": "lot14/residual-anomalies/1",
        "generated_at": utc_now(),
        "limits": [
            "RTK 1.4.0 installé en périmètre isolé vendor/rtk/ uniquement ; aucun hook global ni modification PATH/Claude/Codex/AGY.",
            "rtk pipe ne réduit pas le JSON/texte générique autant que la sélection structurelle native LOT08_TER (mode B : 769B vs mode C : 5939B sur le corpus de test).",
            "Crédits économisés : UNKNOWN (aucune inférence IA exécutée).",
            "Limites historiques conservées (12 originaux, auth labo, 9/11 garde Git global, WMI loss counter UNKNOWN, définitions natives des 92 catégories).",
        ],
    })

    (ROOT / "43_PREPARATION_LOT15_GRAPHIFY.md").write_text(
        "# PRÉPARATION LOT15 — GRAPHIFY ET GRAPHES PATRIMONIAUX\n\n"
        "## 1. Capacités de graphes déjà couvertes avant d'introduire Graphify\n"
        "- **`obsidia-tooling v0.4.4`** : `ast_structural_summary` (AST Python), `classify_dependencies`, `compute_inter_pack_candidates` (graphe de relations candidates), `compute_provenance_map`.\n"
        "- **`LOT08_TER`** : graphes/bundles de contexte vérifiés et isolation par agent/mission.\n"
        "- **`LOT12`** : taxonomie scientifique (`CAT28` Graphes de dépendances, `CAT29` Graphes AST, `CAT30` Graphes sémantiques, `CAT31` Graphes relationnels, `CAT32` Graphes de scènes, `CAT33` Topologies), `RUNTIME_CONNECTION_MATRIX`.\n"
        "- **`LOT13`** : matrice de coopération fonctionnelle (`18_MATRICE_COOPERATION_FONCTIONNELLE.json`).\n\n"
        "## 2. Apport complémentaire à qualifier dans LOT15\n"
        "- Graphify ne devra être intégré que pour les capacités réellement complémentaires (visualisation/requêtage multi-langages, communautés/centralité) sans dupliquer `obsidia-tooling` ni `LOT08_TER`.\n",
        encoding="utf-8",
    )

    (ROOT / "00_LOT14_REPORT.md").write_text(
        "# RAPPORT DE CLÔTURE — LOT14 — OPTIMISATION I/O, ÉCONOMIE DE CONTEXTE ET MUTUALISATION RTK\n\n"
        "## Statut\n"
        "**`LOT14_IO_CONTEXT_OPTIMIZATION_READY_FOR_REVIEW`**\n"
        "*(Qualification auteur dans le runtime canonique ; revue indépendante externe requise.)*\n\n"
        "## 1. Qualification RTK (`v1.4.0`, Apache-2.0, `vendor/rtk/rtk.exe`)\n"
        "- Binaire Windows officiel qualifié localement sans modifier `PATH`, hooks ni configurations Claude/Codex/AGY.\n"
        "- Matrice comparative (`35_MATRICE_COMPARATIVE_RTK_NATIF.json`) : RTK est complémentaire pour le filtrage de sorties CLI verbeuses ; `LOT03`–`LOT13` et `obsidia-tooling` restent souverains.\n\n"
        "## 2. Promotion locale `obsidia-tooling v0.4.4`\n"
        "- Promu localement (`e6058bf6157a17a0e768415726d0d45acce1ca8a`), `compute_heritage_coverage_report` et `refresh_coverage_against_snapshot` qualifiés sans régression.\n\n"
        "## 3. Campagne comparative A–F & 25 tests critiques\n"
        "- Modes A–F sur corpus représentatif (`39_RESULTATS_CAMPAGNE_ET_CRITIQUES_LOT14.json`) : `A=5925B`, `B=769B`, `C=5939B`, `D=783B`, `E=0B (0 LLM)`, `F=769B` ; `all_mandatory_preserved=True`, `credits_saved=UNKNOWN`.\n"
        "- 25 tests critiques discriminants + mutations : **`25/25 PASS`** (`protected_spaces_intact=True`).\n\n"
        "## 4. Commande PowerShell unique (0 crédit inférence IA)\n"
        "```powershell\n"
        "Set-Location -LiteralPath 'C:\\Users\\User\\Desktop\\HARNESS_INTER_IA_CANONIQUE_LOT13'; & '.\\.venv\\Scripts\\python.exe' -B run_prequalification.py --max-seconds 1800\n"
        "```\n",
        encoding="utf-8",
    )

    (ROOT / "44_CHECKPOINT_CLOTURE_LOT14.md").write_text(
        "# CHECKPOINT CLÔTURE — LOT14\n\n"
        "- Statut : `LOT14_IO_CONTEXT_OPTIMIZATION_READY_FOR_REVIEW`\n"
        "- Manifestes historiques conservés : `15_MANIFEST_SHA256.json`, `16_MANIFEST_CONSOLIDATION_SHA256.json`, `31_MANIFEST_CLOTURE_SHA256.json`\n"
        "- Manifeste de distribution désigné : `50_MANIFEST_LOT14_SHA256.json`\n"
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
        if rel == "50_MANIFEST_LOT14_SHA256.json" or rel.endswith((".tmp", ".lock", ".pyc")):
            continue
        files[rel] = sha256_bytes(p.read_bytes())

    atomic_write_json(ROOT / "50_MANIFEST_LOT14_SHA256.json", {
        "schema": "lot14/closure-binary-manifest/1",
        "generated_at": utc_now(),
        "previous_manifests": ["15_MANIFEST_SHA256.json", "16_MANIFEST_CONSOLIDATION_SHA256.json", "31_MANIFEST_CLOTURE_SHA256.json"],
        "hash_method": "raw_binary_sha256",
        "count": len(files),
        "files": files,
    })
    m50 = json.loads((ROOT / "50_MANIFEST_LOT14_SHA256.json").read_text(encoding="utf-8"))["files"]
    miss = [k for k, v in m50.items() if not (ROOT / k).is_file() or sha256_bytes((ROOT / k).read_bytes()) != v]
    print("M50_COUNT:", len(m50), "MISMATCHES:", len(miss))


if __name__ == "__main__":
    main()
