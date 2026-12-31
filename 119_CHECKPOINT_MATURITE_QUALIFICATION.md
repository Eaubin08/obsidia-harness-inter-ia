# CHECKPOINT — INVENTAIRE, MATURITÉ MULTIDIMENSIONNELLE & FILE AUTONOME DE QUALIFICATIONS

- **Runtime canonique** : `C:\Users\User\Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13`
- **Obsidia Tooling** (`integration/harness-lots01-14`) : SHA distant vérifié **`0cdfd6c6674d4069974db48896c33499fc949ad4`** (`70/70 unittest` + `4/4 pytest`)
- **Obsidia Preuves** (`integration/capitalisation-scientifique`) : SHA distant vérifié **`166802c433c166cd33e644a544a06d9f84b371bc`** (`capitalisation/P1/CP_0001.md`)
- **Livrables locaux produits** :
  - `115_REGISTRE_QUALIFICATIONS_OP07.json` (`executed=3, reused=0, failed=0, blocked=2, llm_calls=0`)
  - `116_CONTRAT_MATURITE_MULTIDIMENSIONNEL.json` (8 périmètres, 12 dimensions, 10 niveaux, 9 statuts de file, règle `UNKNOWN_DENOMINATOR`)
  - `117_FILE_QUALIFICATIONS_PERSISTANTE.json`
  - `118_CARTOGRAPHIE_ARCHITECTURALE_ET_PREUVES_MANQUANTES.md`
- **Instructions de lancement autonome (portable et fixe, 0 crédit IA, sans timeout arbitraire)** :
```powershell
Set-Location "<CHEMIN_HARNESS_SUR_PORTABLE_OU_FIXE>"
powershell -ExecutionPolicy Bypass -File ".\scripts\run_maturity_campaign.ps1" -MaxSeconds 0 -MaxDiskMb 256
```
*(Utiliser `-MaxSeconds 14400` par exemple pour une campagne de 4 heures, ou `0` pour exécuter toute la file sans limite de durée ; les items `Brody` / `KX108` restent bloqués sans toucher aux chantiers actifs.)*
- **Gouvernance** : `KX108_MUTATION=FALSE`, `BRODY_MUTATION=FALSE`, `OTHER_RUNS_INTERRUPTED=FALSE`, `GLOBAL_CONFIG_MUTATION=FALSE`, `FORCE_PUSH=FALSE`, `DEPLOYMENT=NONE`, `RELEASE=HOLD`.
