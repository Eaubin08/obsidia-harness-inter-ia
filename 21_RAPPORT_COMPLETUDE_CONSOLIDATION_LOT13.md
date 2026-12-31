# RAPPORT DE CONSOLIDATION FONCTIONNELLE ET AUTO-EXPLOITATION — LOT13

## Statut retenu
**`LOT13_PARTIAL_WITH_RESIDUAL_OBLIGATIONS`**

## 1. Conservation de la référence historique
- `15_MANIFEST_SHA256.json` (`1 925` entrées) : vérifié intact (`0` divergence) et conservé sans modification.

## 2. Qualification cumulative réelle (`LOT03`–`LOT12`)
- Suites exécutées depuis `runtimes/` et `tests/` : **`10/11` PASS** (`LOT03`, `LOT04`, `LOT05`, `LOT06`, `LOT07`, `LOT07_BIS`, `LOT08_TER`, `LOT10_CONVERGENCE`, `LOT11`, `LOT12` PASS ; `LOT09_BIS` FAIL sur `FileNotFoundError: 13_REGISTRE_AGENTS_INITIAUX.json`).

## 3. 92 catégories scientifiques & coopération fonctionnelle
- `17_REGISTRE_92_CATEGORIES_SCIENTIFIQUES.json` : 20 catégories patrimoniales vérifiées dans `LOT04` ; aucune définition scientifique manquante inventée ; obligation explicite `OB-CAT01-CAT92-SCIENTIFIC-DEFINITIONS` conservée.
- `18_MATRICE_COOPERATION_FONCTIONNELLE.json` : entrées/sorties/consommateurs/limites établis pour `LOT02`–`LOT13` + `obsidia-tooling v0.4.1`.

## 4. Auto-exploitation et missions autonomes A–H
- Campagne 14 étapes + 8 missions autonomes A–H (`moteur/self_exploitation.py`) : **`all_ok=True`**, **`llm_calls=0`**.

## 5. Préparation LOT14 — RTK
- Comparaison documentée dans `19_PREPARATION_LOT14_RTK.md` (aucun plugin global installé).
