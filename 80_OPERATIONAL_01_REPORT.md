# HARNESS OPERATIONAL-01 — RAPPORT DE MISE EN EXPLOITATION RÉELLE

## Verdict
`HARNESS_OPERATIONAL_01_QUALIFIED`

## Gouvernance vérifiée
- `KX108_MUTATION=FALSE`
- `BRODY_MUTATION=FALSE`
- `OTHER_RUNS_INTERRUPTED=FALSE`
- `GLOBAL_CONFIG_MUTATION=FALSE`
- `FORCE_PUSH=FALSE`
- `DEPLOYMENT=NONE`
- `RELEASE=HOLD`
- `FREEZE=PENDING_FOUNDER_AUTHORITY`

## 1. Lanceur opérationnel unique (`harness_operational.py`)
Commandes disponibles sans appel LLM :
- `declare-chantier`, `prepare-mission`, `run-a-to-j`, `status` (avec `--max-seconds` et `--max-disk-mb`).
- Commande PowerShell de rejeu autonome :
```powershell
Set-Location "C:\Users\User\Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
& ".\.venv\Scripts\python.exe" -B harness_operational.py run-a-to-j --max-seconds 300 --max-disk-mb 256
& ".\.venv\Scripts\python.exe" -B run_prequalification.py --max-seconds 1800
```

## 2. Missions opérationnelles A à J (0 appel LLM)
Exécution observée (`0.445s`, `10/10` PASS, `llm_calls=0`, télémétrie fournisseur `UNKNOWN`) :
- **A** : inventaire incrémental `obsidia_tooling.build_runtime_snapshot` détectant l'ajout réel de fichier (`1 -> 2`).
- **B** : détection de capacités réutilisables via `lot17_ponytail.find_existing_capability` sur `moteur/`.
- **C** : cartographie `lot15_graphify` + `lot18_floorplan` sur `moteur/` et `adaptateurs/`.
- **D** : réunification fidèle de 2 variantes divergentes avec empreintes SHA-256 distinctes conservées.
- **E** : réservation `lot11_resources` -> exécution typée `lot19_cli_anything` (ALLOW) -> optimisation I/O `lot14_io_optimizer` -> preuve `lot16_superpowers` -> libération.
- **F** : persistance/reprise de plan (`step1 -> step2`) et blocage mécanique de double exécution (`lot21_coordination`).
- **G** : exécution cumulative de 2 missions indépendantes isolées par `workspace_scope`.
- **H** : détection d'obligation manquante (`lot12_obligations`) et refus de clôture (`closure_allowed=False`).
- **I** : sélection `deterministic_a0` (`lot22_quota_router`) à `0` appel LLM même sous télémétrie `UNKNOWN`.
- **J** : audit lecture seule sur `C:\Users\User\Desktop\BRODY_X138` sans modification (`mutation_detected=False`).

## 3. Adoption Inter-IA et Synchronisation portable/fixe
- **Adaptateurs Inter-IA** (`adaptateurs/inter_ia_adapters.py`) : CLI détectés en lecture seule (`agy.EXE`, `claude.EXE`, `codex.CMD`), `global_config_mutated=False`, contexte filtré LOT14 avec préservation garantie et priorité `deterministic_a0`.
- **Synchronisation portable/fixe** (`lot23_machine_sync.py`) : identifiant machine dynamique par SHA-256 sans identité figée, blocage des symlinks/jonctions Windows/secrets, manifeste `82_MANIFEST_OPERATIONAL_01_SHA256.json`.

## 4. Qualifications vérifiées après dernière modification
- **Campagne canonique** : `[CAMP-LOT13-20261231T035807Z-e33813]` -> **138/138 PASS**, `FAIL=0`, `duration=112.768s`, `sealed=True`.
- **Obsidia Tooling** (`integration/harness-lots01-14`, commit `8310bfc675fa309c5742952a308469222f67b70a`) : `62/62 unittest` + `4/4 pytest` = **66/66 PASS**.
- **Matrice complétude LOT01–26** (`81_MATRICE_COMPLETUDE_LOT01_26.json`) : 27 entrées importables, avec conservation explicite des limites historiques/upstream (`LOT01`, `LOT03`, `LOT07_BIS`, `LOT19`, `LOT26`).
