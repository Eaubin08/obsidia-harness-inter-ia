# PÉRIMÈTRES PATRIMONIAUX CORRIGÉS — INVENTAIRE & COMMANDES FINALES

*(Aucune exécution lancée dans les chantiers actifs ; les 142 tests du Harness restent attribués à `Harness_Inter_IA`.)*

## 1. Inventaire authentique par périmètre (`122_INVENTAIRE_PERIMETRES_CORRIGES.json`)
| Périmètre | Sources authentiques | Fichiers scannés | Contenus uniques (SHA-256) | Doublons | Code | Fichiers tests | Volume (Mo) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Harness_Inter_IA** | `HARNESS_INTER_IA_CANONIQUE_LOT13` (`moteur`, `adaptateurs`, `tests`) | 69 | 69 | 0 | 68 | 21 (142 tests) | 0.47 |
| **P1** | `OBSIDIA_CONSOLIDATION_P1_TMP`, `P1_GITHUB_SYNC`, `obsidia-convergence`, `P1_KIT_DEPLOYMENT_01` | 6 507 | 5 004 | 1 503 | 3 000 | 935 | 2 087.56 |
| **Obsidure** | `obsidia-obsidure` (`reconciliation/fixe-20261202`) + `OBSIDIA_REORGANISATION\OBSIDURE` | 9 624 | 7 455 | 2 169 | 2 700 | 994 | 375.95 |
| **Brody** | `BRODY_X138`, `brody-world-physique-obsidien-`, `OBSIDIA_HISTORICAL_RECOVERY_MASTER`, `OBSIDIA_M1_M53_RUNTIME_RECOVERY` | 17 742 | 15 634 | 2 108 | 4 876 | 1 645 | 1 565.13 |
| **Éducation** | `OBSIDIA_WP_EDUCATION_R00_20261224`, `OBSIDIA_UNIFIED` | 25 000 *(plafond scan)* | 15 752 | 9 248 | 1 483 | 396 | 1 199.26 |
| **Universal_World_Graph** | `universal-world-graph` (`main`) + `uwg` | 3 099 | 2 900 | 199 | 753 | 148 | 6 632.75 |

## 2. Fiches de maturité et preuves réutilisées
- `123_FICHES_MATURITE_CORRIGEES.json` : `Harness_Inter_IA` réutilise la preuve `CAMP-LOT13-20261231T052219Z-0fee59` (`reused=1, executed=0`).
- `P1`, `Obsidure`, `Brody` maintenus en attente d'autorisation / clôture de leurs runs actifs ; `Education` et `Universal_World_Graph` prêts en file différée.

## 3. Commandes PowerShell finales par chantier (0 crédit IA)
```powershell
Set-Location "C:\Users\User\Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"

# Harness_Inter_IA (réutilise 142/142 sans rejeu inutile)
powershell -ExecutionPolicy Bypass -File ".\scripts\run_chantier_queue.ps1" -Chantier Harness_Inter_IA -MaxSeconds 0 -MaxDiskMb 1024

# P1 (véritable runtime P1, après clôture du run actif P1, budget 4 Go)
powershell -ExecutionPolicy Bypass -File ".\scripts\run_chantier_queue.ps1" -Chantier P1 -MaxSeconds 0 -MaxDiskMb 4096

# Obsidure (budget 2 Go)
powershell -ExecutionPolicy Bypass -File ".\scripts\run_chantier_queue.ps1" -Chantier Obsidure -MaxSeconds 0 -MaxDiskMb 2048

# Brody (après clôture du run actif Brody, budget 4 Go)
powershell -ExecutionPolicy Bypass -File ".\scripts\run_chantier_queue.ps1" -Chantier Brody -MaxSeconds 0 -MaxDiskMb 4096

# Éducation (budget 4 Go)
powershell -ExecutionPolicy Bypass -File ".\scripts\run_chantier_queue.ps1" -Chantier Education -MaxSeconds 0 -MaxDiskMb 4096

# Universal World Graph (patrimoine 6.63 Go -> budget libre 10 Go)
powershell -ExecutionPolicy Bypass -File ".\scripts\run_chantier_queue.ps1" -Chantier Universal_World_Graph -MaxSeconds 0 -MaxDiskMb 10240
```
