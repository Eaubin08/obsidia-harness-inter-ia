# INVENTAIRE EXHAUSTIF SANS PLAFOND & BILAN DES FILES (48 452 UNIQUES / 98 136 SCÉNARIOS)

*(Aucun plafond arbitraire de fichiers, volumes ou profondeur ; P1 et Brody non interrompus.)*

## 1. Inventaire incrémental sans plafond (`126_INVENTAIRE_EXHAUSTIF_SANS_PLAFOND.json`)
- **Contenus uniques globaux (inter-chantiers)** : **`48 452`** empreintes SHA-256 uniques (`10 104` partagées entre plusieurs chantiers, provenances conservées).
- **Cache incrémental persistant** : `125_INVENTAIRE_INCREMENTAL_CACHE.json` (`123 170` fichiers indexés).

| Périmètre | Fichiers totaux | Uniques (intra) | Doublons (intra) | Code | Fichiers tests | Scénarios `test_*` | Volume (Mo) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Harness_Inter_IA** | 69 | 69 | 0 | 68 | 21 | **142** *(PASS)* | 0.47 |
| **P1** | 6 507 | 5 004 | 1 503 | 3 000 | 935 | **10 810** | 2 087.57 |
| **Obsidure** | 9 624 | 7 455 | 2 169 | 2 700 | 994 | **13 228** | 375.95 |
| **Brody** | 17 742 | 15 634 | 2 108 | 4 876 | 1 645 | **18 184** | 1 565.13 |
| **Éducation** *(plafond 25k levé)* | **86 357** | **32 947** | 53 410 | 16 214 | 5 928 | **55 099** | 3 323.79 |
| **Universal_World_Graph** | 3 099 | 2 900 | 199 | 753 | 148 | **673** | 6 632.75 |

## 2. Bilan réel des files (`127_BILAN_FILES_ET_MATURITE_EXHAUSTIF.json`)
- **Total scénarios recensés** : **`98 136`**.
- **Preuves réutilisables** : `142` (`Harness_Inter_IA`).
- **Tests exécutables immédiatement (hors runs actifs)** : **`55 772`** (`55 099` Éducation + `673` Universal World Graph).
- **Tests bloqués par runs actifs / autorité requise** : **`42 222`** (`10 810` P1 + `13 228` Obsidure + `18 184` Brody).
- **Règle permanente de non-plafonnement & 14 champs sémantiques** inscrite dans `CONTRAT_CAPITALISATION_V1.json` (Tooling + Obsidia Preuves) avec cohérence vérifiée (`coherent=True`).
