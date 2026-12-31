# HARNESS OPERATIONAL-03 — EXPLOITATION MÉTIER RÉELLE ET PRÉPARATION OPERATIONAL-04

## Gouvernance vérifiée
- `KX108_MUTATION=FALSE`
- `BRODY_MUTATION=FALSE`
- `OTHER_RUNS_INTERRUPTED=FALSE`
- `GLOBAL_CONFIG_MUTATION=FALSE`
- `FORCE_PUSH=FALSE`
- `DEPLOYMENT=NONE`
- `RELEASE=HOLD`
- `FREEZE=PENDING_FOUNDER_AUTHORITY`

## 1. Exploitation métier réelle sur copie isolée (`LOT04_PATRIMOINE_INTER_IA_20261229`)
Exécutée par [operational_business_runner.py](file:///C:/Users/User/Desktop/HARNESS_INTER_IA_CANONIQUE_LOT13/moteur/operational_business_runner.py) et qualifiée par [test_operational_03.py](file:///C:/Users/User/Desktop/HARNESS_INTER_IA_CANONIQUE_LOT13/tests/test_operational_03.py) (`1/1 OK`, `3.929s`) et [97_PREUVES_EXPLOITATION_METIER_OP03.json](file:///C:/Users/User/Desktop/HARNESS_INTER_IA_CANONIQUE_LOT13/97_PREUVES_EXPLOITATION_METIER_OP03.json) (`3.846s`, `llm_calls=0`) :
- **Intégrité du chantier source** : `source_untouched=True` (empreintes SHA-256 avant/après identiques sur `LOT04_PATRIMOINE_INTER_IA_20261229`).
- **Enchaînement fractal P01 -> P08** : refus sur simple déclaration (`declaration_only_refused=True`), refus de réparation prématurée en `P02` (`premature_repair_p02_denied=True`), enregistrement d'anomalie différée (`ANO-0001`), détection d'obligation manquante (`missing_obl_blocks_closure=True`), réparation autorisée uniquement en `P07` (`repair_p07_allowed=True`), stabilisation `S3` (`STABLE`).

## 2. Adoption effective par AGY & consommation des 7 outils externes
- **AGY A0** (`agy-a0-orchestrator`) : `tier=deterministic_a0`, `llm_calls=0`, persistance/reprise (`plan_resumed_next=reunify`), blocage anti-double exécution (`double_exec_blocked=True`), écriture contexte laboratoire hors configuration globale (`context_bytes=306`).
- **Outils externes consommés réellement** : `rtk=True`, `floorplan=True`, `graphify=True`, `ponytail=True`, `superpowers=True`, `cli_anything=True`, `obsidia_tooling_calls=67`, `modules_called_count=16`, `edges_count=27`.

## 3. Conservation LOT01–LOT26 & Mutualisation Tooling
- **Matrice de complétude** : [96_MATRICE_COMPLETUDE_OP03.json](file:///C:/Users/User/Desktop/HARNESS_INTER_IA_CANONIQUE_LOT13/96_MATRICE_COMPLETUDE_OP03.json) (`27` entrées : `22` `SATISFAIT`, `5` partielles/en attente conservées sans clôture artificielle).
- **Obsidia Tooling** (`Eaubin08/obsidia-tooling`, branche `integration/harness-lots01-14`) : commit distant vérifié **`65d1c9cf3cf33728e82a33d28aee23485ac92878`** (`63/63 unittest` + `4/4 pytest`).
- **Synchronisation portable/fixe OPERATIONAL-04** : [91_SYNCHRONISATION_PORTABLE_FIXE.json](file:///C:/Users/User/Desktop/HARNESS_INTER_IA_CANONIQUE_LOT13/91_SYNCHRONISATION_PORTABLE_FIXE.json).
- **Manifeste cumulatif final** : [98_MANIFEST_CUMULATIF_OP03_SHA256.json](file:///C:/Users/User/Desktop/HARNESS_INTER_IA_CANONIQUE_LOT13/98_MANIFEST_CUMULATIF_OP03_SHA256.json).

## 4. Commandes PowerShell autonomes (0 crédit IA)
```powershell
Set-Location "C:\Users\User\Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
& ".\.venv\Scripts\python.exe" -m unittest discover -s tests -p "test_operational_03.py" -v
& ".\.venv\Scripts\python.exe" -B harness_campaign.py run --duration-seconds 1800 --tick-seconds 30 --max-disk-mb 256 --tooling-sha 65d1c9cf3cf33728e82a33d28aee23485ac92878
```
