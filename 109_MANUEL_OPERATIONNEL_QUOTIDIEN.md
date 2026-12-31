# MANUEL OPÉRATIONNEL QUOTIDIEN — HARNESS INTER-IA LOT01–LOT26

## 1. Commande d'exploitation quotidienne unique (0 crédit IA)
```powershell
Set-Location "C:\Users\User\Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
& ".\.venv\Scripts\python.exe" -B harness_operational.py daily --store "$env:TEMP\op06_daily\store.json" --chantier-id "MON_CHANTIER" --phase "P01"
```
Autres commandes disponibles sur le même point d'entrée :
- `run-a-to-j` : exécute les 10 missions opérationnelles réelles (0 appel LLM).
- `declare-chantier`, `prepare-mission`, `status`.
- Campagne cumulative complète sans LLM : `.\.venv\Scripts\python.exe -B run_prequalification.py --max-seconds 1800`.
- Campagne longue autonome : `.\.venv\Scripts\python.exe -B harness_campaign.py run --duration-seconds 1800 --tick-seconds 30 --max-disk-mb 256 --tooling-sha 37269e9dde08153f40900633766cc2f9a2120f56`.

## 2. Protocole d'adoption AGY, Codex et Claude Code
1. Toujours invoquer `harness_operational.py daily` pour obtenir mécaniquement la phase courante, les capacités autorisées, les contraintes (`KX108_MUTATION=FALSE`, `BRODY_MUTATION=FALSE`, `RELEASE=HOLD`) et `llm_needed`.
2. Exécuter d'abord les moteurs déterministes et agents A0 (`tier=deterministic_a0`).
3. N'escalader vers un LLM que si `llm_needed=True` (exception non couverte ou conception nouvelle). Ne jamais autoriser un appel cloud si la télémétrie est `UNKNOWN` sans dérogation explicite.
4. Écrire les paquets de contexte uniquement via `adaptateurs/inter_ia_adapters.py` en répertoire de travail isolé (jamais `.claude`, `.codex`, `.gemini`, `.agy`).

## 3. Contrat d'intégration continue native
Toute nouvelle capacité générique doit :
1. Disposer d'un module sans dépendance implicite Desktop/auteur ;
2. Être qualifiée par un test positif et négatif ;
3. Être raccordée à `harness_operational.py` ou `run_prequalification.py` ;
4. Être mutualisée et testée en venv isolé dans `Eaubin08/obsidia-tooling` (`integration/harness-lots01-14`, sans jamais fusionner `main` ni `force-push`).
