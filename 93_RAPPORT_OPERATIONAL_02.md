# HARNESS OPERATIONAL-02 — RAPPORT D'EXPLOITATION AUTONOME

## Gouvernance vérifiée
- `KX108_MUTATION=FALSE`
- `BRODY_MUTATION=FALSE`
- `OTHER_RUNS_INTERRUPTED=FALSE`
- `GLOBAL_CONFIG_MUTATION=FALSE`
- `FORCE_PUSH=FALSE`
- `DEPLOYMENT=NONE`
- `RELEASE=HOLD`
- `FREEZE=PENDING_FOUNDER_AUTHORITY`

## 1. Obligations résiduelles LOT01, LOT03, LOT07 BIS, LOT19 et LOT26
Consignées dans [residual_obligations.json](file:///C:/Users/User/Desktop/HARNESS_INTER_IA_CANONIQUE_LOT13/campaigns_op02/CAMP-OP02-20261231T041845Z-a758c4/residual_obligations.json) :
- **LOT01** : `OBL-LOT01-12-ORIGINAUX` conservée `MANQUANT` (`source_accessible=false`, aucune source inventée).
- **LOT03** : `OBL-LOT03-LAB-GUARD` -> **`QUALIFIE`** (`5/5` refus, `3/3` autorisations, témoin sans hook OK via `moteur/push_guard.py`) ; `OBL-LOT03-9SUR11-CAS-ORIGINAUX`, `OBL-LOT03-NOVERIFY-BYPASS` et `OBL-LOT03-HOOKS-GLOBAUX` conservées `DIFFERE`.
- **LOT07 BIS** : `OBL-LOT07BIS-FAIL-CLOSED-UNKNOWN` -> **`QUALIFIE`** (cloud refusé si télémétrie `UNKNOWN`) ; `OBL-LOT07BIS-TELEMETRIE-FOURNISSEUR` conservée `MANQUANT` (`UNKNOWN`).
- **LOT19** : `OBL-LOT19-ECHECS-AMONT-CLASSES` -> **`QUALIFIE`** (`10/164` échecs upstream `cli-hub` conservés et classés : `ENV_HOME_RESOLUTION=7`, `WINDOWS_PATH_SEPARATOR_ASSERTION=2`, `ASSERTION_UNCLASSIFIED=1`).
- **LOT26** : `OBL-LOT26-FREEZE` conservée `DIFFERE` (autorité fondateur requise).

## 2. Campagne autonome de 30 minutes (`CAMP-OP02-20261231T041845Z-a758c4`)
- **Durée active** : `30m37s` (`55` cycles, tick `30s`), **budget disque** : `256 Mo` (pic observé : **`0.89 Mo`**).
- **Missions exécutées** : **220/220 PASS**, `FAIL=0`, `interruptions=0`, **`llm_calls_observable=0`**, `human_interventions=0`, `sealed=True`.
- **Délégations A0** : `220/220 COMPLETED` via `lot21_coordination.py` et `lot11_resources.py`.
- **Outils externes (4 niveaux : installé / reproduit / exécuté / consommé)** : [ext_tools_matrix.json](file:///C:/Users/User/Desktop/HARNESS_INTER_IA_CANONIQUE_LOT13/campaigns_op02/CAMP-OP02-20261231T041845Z-a758c4/ext_tools_matrix.json).
- **Adaptateurs Inter-IA** (`AGY`, `Claude Code`, `Codex`) : sondés par `--version` sans inférence, paquets générés sans écriture globale (écriture dans `.claude` refusée par `PermissionError`).

## 3. Mutualisation Tooling, distribution et synchronisation portable/fixe
- **Obsidia Tooling** (`https://github.com/Eaubin08/obsidia-tooling`, branche `integration/harness-lots01-14`) : SHA distant vérifié **`65d1c9cf3cf33728e82a33d28aee23485ac92878`** (`consumption_probe.py`, `push_guard.py`, `cli_probe.py`, `campaign_ledger.py` + `test_harness_native08_operational02.py` -> **63/63 unittest** + **4/4 pytest**).
- **Contrat de distribution** : [90_CONTRAT_DISTRIBUTION_OP02.json](file:///C:/Users/User/Desktop/HARNESS_INTER_IA_CANONIQUE_LOT13/90_CONTRAT_DISTRIBUTION_OP02.json).
- **Manifeste cumulatif final** : [92_MANIFEST_CUMULATIF_OP02_SHA256.json](file:///C:/Users/User/Desktop/HARNESS_INTER_IA_CANONIQUE_LOT13/92_MANIFEST_CUMULATIF_OP02_SHA256.json) (`2 011` références de base conservées, **`2 096` entrées totales, `0` divergence**).
- **Synchronisation portable/fixe** : préparée dans [91_SYNCHRONISATION_PORTABLE_FIXE.json](file:///C:/Users/User/Desktop/HARNESS_INTER_IA_CANONIQUE_LOT13/91_SYNCHRONISATION_PORTABLE_FIXE.json) (non exécutée sur le fixe).

## 4. Commande PowerShell de campagne autonome (sans crédit IA)
```powershell
Set-Location "C:\Users\User\Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
& ".\.venv\Scripts\python.exe" -B harness_campaign.py run --duration-seconds 1800 --tick-seconds 30 --max-disk-mb 256 --tooling-sha 65d1c9cf3cf33728e82a33d28aee23485ac92878
```
