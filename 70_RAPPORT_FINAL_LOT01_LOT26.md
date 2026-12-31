# RAPPORT CUMULATIF FINAL — HARNESS INTER-IA LOT01–LOT26

## Verdict d'auteur
`HARNESS_LOT01_LOT26_CANONICAL_READY_FOR_INDEPENDENT_REVIEW`

## Gouvernance vérifiée
- `KX108_MUTATION=FALSE`
- `BRODY_MUTATION=FALSE`
- `OTHER_RUNS_INTERRUPTED=FALSE`
- `GLOBAL_CONFIG_MUTATION=FALSE`
- `FORCE_PUSH=FALSE`
- `DEPLOYMENT=NONE`
- `RELEASE=HOLD`
- `FREEZE=PENDING_FOUNDER_AUTHORITY`

## Commande unique de qualification autonome (sans crédit IA)
```powershell
& "C:\Users\User\Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13\.venv\Scripts\python.exe" -B "C:\Users\User\Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13\run_prequalification.py" --max-seconds 1800
```

## Résultats observés après dernière modification
- **Campagne canonique LOT01–LOT26** : `[CAMP-LOT13-20261230T223318Z-4990c2]` -> **137/137 PASS**, `FAIL=0`, `duration=119.541s`, `state=PASS`, `sealed=True`.
  - Inclut les 135 contrôles historiques/canoniques LOT01–LOT15 + `lot16_to_26_results` (15/15 tests unitaires LOT16–LOT26) + `a0_self_exploitation_lot16_26` (0 appel LLM).
- **Obsidia Tooling (`integration/harness-lots01-14`)** : SHA distant vérifié **`555624817db596a049bd86acdaacc122bc39044d`** :
  - `pytest` (`test_heritage_tool.py` + `test_packaging_install.py`) : **4/4 PASSED** en `0.68s`.
  - `unittest discover` (`test_harness_native01`..`06`) : **50/50 OK** en `16.598s`.
- **Outils externes en environnements isolés** :
  - `rtk-oss v1.4.0` (`vendor/rtk/rtk.exe`) : exécuté (`git`, `json`, `err`, `test`, `gain`).
  - `graphifyy 0.9.139` (`vendor/ext_tools_lab/graphify_venv`) : AST + clustering + `explain` exécutés.
  - `superpowers 7.1.0` (`vendor/ext_tools_lab/superpowers`) : 15/15 skills valides + gates déterministes LOT16.
  - `ponytail 5.4.0` (`vendor/ext_tools_lab/ponytail`) : 25/25 PASS (`node --test`).
  - `floorplan` (`94f81b46`) : 39/39 PASS (`node --test`).
  - `CLI-Anything` (`34f51953`) : `cli-hub` `154 passed, 10 failed` (échecs amont Windows/analytics conservés séparément de l'adaptateur LOT10 fail-closed).

## Dossier de revue indépendante
Les évaluateurs indépendants disposent de :
- `run_prequalification.py` (campagne scellée `CAMP-LOT13-20261230T223318Z-4990c2`),
- `71_SYNTHESE_MATRICES_ET_REGISTRES_LOT01_LOT26.json`,
- `60_DOSSIER_FREEZE_LOT26.json`,
- `73_MANIFEST_FINAL_LOT01_LOT26_SHA256.json`.
