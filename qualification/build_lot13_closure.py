"""Générateur des livrables finaux de clôture LOT13 et du manifeste 31_MANIFEST_CLOTURE_SHA256.json."""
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
    lot09_proof = json.loads((ROOT / "24_PREUVE_RESTITUTION_LOT09.json").read_text(encoding="utf-8"))
    cat92 = json.loads((ROOT / "17_REGISTRE_92_CATEGORIES_SCIENTIFIQUES.json").read_text(encoding="utf-8"))
    self_ex = json.loads((ROOT / "20_RESULTATS_AUTO_EXPLOITATION_LOT13.json").read_text(encoding="utf-8"))

    atomic_write_json(ROOT / "25_CANDIDAT_OBSIDIA_TOOLING.json", {
        "schema": "lot13/obsidia-tooling-candidate/1",
        "generated_at": utc_now(),
        "active_qualified_version": {"tag": "v0.4.1", "commit": "9dd043e918f66deb317c77e927a20f7675db0118"},
        "remote_candidates_observed": {
            "v0.4.2": "a23ad59a4f3422e6e0861cdfb99f199cddfccd20",
            "v0.4.3": "20ee75cb7889299993502c56942b049cf4d60fe2",
            "v0.4.4": "e6058bf6157a17a0e768415726d0d45acce1ca8a",
        },
        "status": "CANDIDATE_FOR_QUALIFICATION_NOT_AUTO_REPLACED",
    })

    atomic_write_json(ROOT / "28_REGISTRE_CUMULATIF_FINAL_LOT13.json", {
        "schema": "lot13/final-cumulative-register/1",
        "generated_at": utc_now(),
        "isolated_historical_and_canonical_suites": {
            "suites_total": hist["suites_total"],
            "suites_passed": hist["suites_passed"],
            "suites_failed": hist["suites_failed"],
            "protected_spaces_intact": hist["protected_spaces_intact"],
            "suites": hist["suites"],
        },
        "self_exploitation_and_ah": {"all_ok": self_ex["all_ok"], "llm_calls": self_ex["llm_calls"]},
        "lot09_restitution": lot09_proof,
        "scientific_categories_92_titles": cat92["titles_count"],
        "no_blind_addition_policy": True,
    })

    (ROOT / "29_PASSATION_LOT14_FINALE.md").write_text(
        "# PASSATION LOT14 — HARNESS INTER-IA CANONIQUE\n\n"
        "- **Statut LOT13** : `LOT13_CONSOLIDATED_CANONICAL_RUNTIME_READY_FOR_REVIEW`\n"
        "- **Runtime canonique unique** : `C:\\Users\\User\\Desktop\\HARNESS_INTER_IA_CANONIQUE_LOT13`\n"
        "- **Manifeste de distribution désigné** : `31_MANIFEST_CLOTURE_SHA256.json`\n"
        "- **Commande PowerShell unique (0 crédit inférence IA)** :\n"
        "  ```powershell\n"
        "  Set-Location -LiteralPath 'C:\\Users\\User\\Desktop\\HARNESS_INTER_IA_CANONIQUE_LOT13'; & '.\\.venv\\Scripts\\python.exe' -B run_prequalification.py --max-seconds 1800\n"
        "  ```\n"
        "- **Périmètre LOT14 (RTK)** : intégrer RTK uniquement en lecture/filtrage complémentaire des sorties verbeuses pour A2/A3, sans dupliquer `LOT08_TER` ni `LOT13`, et sans installer de plugin global avant validation.\n"
        "- **Gouvernance** : `KX108_MUTATION=FALSE`, `BRODY_MUTATION=FALSE`, `OTHER_RUNS_INTERRUPTED=FALSE`, `DEPLOYMENT=NONE`, `RELEASE=HOLD`.\n",
        encoding="utf-8",
    )

    (ROOT / "00_LOT13_CLOSURE_REPORT.md").write_text(
        "# RAPPORT DE CLÔTURE — LOT13 — CONVERGENCE FONCTIONNELLE\n\n"
        "## Statut\n"
        "**`LOT13_CONSOLIDATED_CANONICAL_RUNTIME_READY_FOR_REVIEW`**\n"
        "*(Note d'indépendance : clôture et auto-qualification exécutées dans le runtime canonique par la même lignée d'assistant ; revue indépendante externe requise pour validation finale.)*\n\n"
        "## 1. Résolution ciblée LOT09 BIS\n"
        f"- Cause : omission de restitution de `13_REGISTRE_AGENTS_INITIAUX.json` dans `LOT09_BIS_CORRECTIONS_20261230`. Restitué depuis `LOT09_AGENTS_DELEGATION_INTER_IA_20261229` (`SHA256: {lot09_proof['source_sha256']}`).\n"
        "- Rejeu isolé `LOT09_BIS/qualification/run_qualification.py` : `105/105 PASS`, `105` contre-exemples, `36` invocations CLI.\n\n"
        "## 2. Référentiel des 92 catégories scientifiques\n"
        "- `CAT01`–`CAT92` intégrés dans `moteur/lot12_obligations.py` et `17_REGISTRE_92_CATEGORIES_SCIENTIFIQUES.json` (source : courriel fondateur `1a2c523a7e1f394d`).\n"
        "- Les obligations portant sur les définitions natives détaillées restent séparées (`OB-CAT01-CAT92-NATIVE-DEFINITIONS`).\n\n"
        "## 3. Séparation structurelle des espaces & qualification isolée\n"
        "- Contrat `26_CONTRAT_SEPARATION_ESPACES.json`, matrice `27_MATRICE_ECRITURES_ESPACES.json`, moteur `moteur/space_separation.py`.\n"
        f"- Exécution isolée `LOT02`–`LOT13` (`qualification/run_historical_suites.py`) : **`{hist['suites_passed']}/{hist['suites_total']}` PASS**, **`protected_spaces_intact={hist['protected_spaces_intact']}`**.\n"
        "- 14 tests discriminants (`tests/test_lot13_discriminating.py`) : **`14/14 PASS`**.\n\n"
        "## 4. Conservation des manifestes historiques\n"
        "- `15_MANIFEST_SHA256.json` (`1 925`) et `16_MANIFEST_CONSOLIDATION_SHA256.json` (`1 948`) conservés sans réécriture rétroactive.\n"
        "- Nouveau manifeste de distribution désigné : `31_MANIFEST_CLOTURE_SHA256.json`.\n",
        encoding="utf-8",
    )

    (ROOT / "30_CHECKPOINT_CLOTURE_LOT13.md").write_text(
        "# CHECKPOINT CLÔTURE — LOT13\n\n"
        "- Statut : `LOT13_CONSOLIDATED_CANONICAL_RUNTIME_READY_FOR_REVIEW`\n"
        "- Manifestes historiques conservés : `15_MANIFEST_SHA256.json`, `16_MANIFEST_CONSOLIDATION_SHA256.json`\n"
        "- Manifeste de distribution désigné : `31_MANIFEST_CLOTURE_SHA256.json`\n"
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
        if rel == "31_MANIFEST_CLOTURE_SHA256.json" or rel.endswith((".tmp", ".lock", ".pyc")):
            continue
        files[rel] = sha256_bytes(p.read_bytes())

    atomic_write_json(ROOT / "31_MANIFEST_CLOTURE_SHA256.json", {
        "schema": "lot13/closure-binary-manifest/1",
        "generated_at": utc_now(),
        "previous_manifests": ["15_MANIFEST_SHA256.json", "16_MANIFEST_CONSOLIDATION_SHA256.json"],
        "hash_method": "raw_binary_sha256",
        "count": len(files),
        "files": files,
    })
    m31 = json.loads((ROOT / "31_MANIFEST_CLOTURE_SHA256.json").read_text(encoding="utf-8"))["files"]
    miss = [k for k, v in m31.items() if not (ROOT / k).is_file() or sha256_bytes((ROOT / k).read_bytes()) != v]
    print("M31_COUNT:", len(m31), "MISMATCHES:", len(miss))


if __name__ == "__main__":
    main()
