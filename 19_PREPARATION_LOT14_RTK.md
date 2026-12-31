# PRÉPARATION LOT14 — RTK (RÉDUCTION DE CONTEXTE ET FILTRAGE)

## 1. Exigences LOT14 (RTK)
Intégrer RTK uniquement pour les capacités complémentaires réellement utiles, sans dupliquer les moteurs `LOT08_TER` (contexte vérifié) ou `LOT13` (runtime canonique), et **sans installer de plugin global** à ce stade.

## 2. Capacités déjà couvertes par notre runtime canonique
| Besoin | Couverture actuelle dans `HARNESS_INTER_IA_CANONIQUE_LOT13` | Lacune / apport complémentaire RTK |
|---|---|---|
| Réduction du volume de contexte | `LOT08_TER` (`context_core.py` : unités ciblées, deltas) | Compression avancée de longs logs CLI avant passage LLM |
| Filtrage des sorties de commandes | `lot_bridges.py` / `lot10_securite.py` (JSON structuré + tail borné) | Filtrage générique de sorties verbeuses (`git`, `pytest`, `cargo`) |
| Compression des informations opérationnelles | `campaign_summary.json` / `redact_text_for_report` | Résumés compacts token-aware pour prompts A2/A3 |
| Conservation des erreurs importantes | `diagnostics[]` + `deferred_anomalies[]` + `stderr` | À préserver impérativement dans tout filtre RTK |
| Préservation des preuves | `receipt.json`, `proof_sha256`, `campaign_manifest_sha256.json` | Aucune compression ne doit altérer les preuves ou empreintes |
| Mesure du volume transmis aux LLM | `0` appel LLM en mode A0 ; volume cloud non mesuré (`UNKNOWN`) | Compteur explicite d'octets/tokens avant/après filtrage |

## 3. Décision d'architecture pour LOT14
- Conserver `LOT08_TER` comme propriétaire de l'intégrité/isolation du contexte.
- Conserver `LOT10`/`LOT13` comme propriétaires des preuves et receipts.
- N'intégrer RTK dans LOT14 qu'en tant qu'adaptateur filtrant en lecture seule sur les sorties verbeuses destinées aux appels A2/A3.
