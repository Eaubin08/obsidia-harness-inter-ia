# PRÉPARATION LOT15 — GRAPHIFY ET GRAPHES PATRIMONIAUX

## 1. Capacités de graphes déjà couvertes avant d'introduire Graphify
- **`obsidia-tooling v0.4.4`** : `ast_structural_summary` (AST Python), `classify_dependencies`, `compute_inter_pack_candidates` (graphe de relations candidates), `compute_provenance_map`.
- **`LOT08_TER`** : graphes/bundles de contexte vérifiés et isolation par agent/mission.
- **`LOT12`** : taxonomie scientifique (`CAT28` Graphes de dépendances, `CAT29` Graphes AST, `CAT30` Graphes sémantiques, `CAT31` Graphes relationnels, `CAT32` Graphes de scènes, `CAT33` Topologies), `RUNTIME_CONNECTION_MATRIX`.
- **`LOT13`** : matrice de coopération fonctionnelle (`18_MATRICE_COOPERATION_FONCTIONNELLE.json`).

## 2. Apport complémentaire à qualifier dans LOT15
- Graphify ne devra être intégré que pour les capacités réellement complémentaires (visualisation/requêtage multi-langages, communautés/centralité) sans dupliquer `obsidia-tooling` ni `LOT08_TER`.
