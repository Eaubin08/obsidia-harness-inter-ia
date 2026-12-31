# 00 — GUIDE DES LANCEURS AUTONOMES DU HARNESS INTER-IA (0 LLM)

> **Usage quotidien sans IA** : ce guide permet au fondateur d'exécuter, suivre, interrompre proprement, reprendre et capitaliser l'intégralité des campagnes du Harness depuis PowerShell, sans AGY, Codex ni Claude Code.  
> **Portabilité Portable / Fixe** : tous les exemples utilisent `$env:USERPROFILE` afin de fonctionner quel que soit le nom d'utilisateur Windows.

---

## 1. Répartition physique réelle (Portable vs PC Fixe)

| Machine | Périmètres disponibles localement | Statut / Règle |
| :--- | :--- | :--- |
| **PC Portable** | `Harness_Inter_IA` (runtime canonique), `P1` (chantier actif), `Universal_World_Graph` (principal), `Brody` (patrimoine historique / Noël local), `Obsidure` (sources locales `G575`), `Education` (`R00` partiel) | **Ne jamais interrompre `P1`**. Exécuter `Brody`, `Obsidure` et `Education` en **copie isolée** (`isolated_copy=true`). |
| **PC Fixe** | Source physique commune `brody-wp8001-8080-isolated-20261213` (`Brody`, `Education`, `World_Physique`) + `GPS_Defense_Aviation` (`obsidia-gps-c41`, inventorié séparément) + `Harness_Inter_IA` | Files séparées dans `queues\PC_FIXE\` (`queues\*.json` du portable intégralement conservées). Aucun `pip` global, aucun emprunt Jarvis/OpenJarvis. |

---

## 2. État des commandes : Validées vs Préconditions vs Indisponibles

| Catégorie | Commandes / Lanceurs | Statut |
| :--- | :--- | :--- |
| **Opérationnelles validées** | `scripts\run_chantier_queue.ps1`, `scripts\run_all_autonomous.ps1`, `scripts\build_real_queues.py`, `scripts\update_launchers_guide.py`, `run_prequalification.py`, `harness_campaign.py` | **Prêtes à l'emploi** (0 LLM, reprise persistante). |
| **Soumises à préconditions** | `scripts\run_maturity_campaign.ps1`, `scripts\run_capitalisation.ps1`, `scripts\sync_portable_to_bundle.ps1`, `scripts\restore_and_verify_fixed.ps1`, `qualification\run_wmi_observed.ps1` | Exigent un disque minimal, un bundle exporté, ou l'absence de conflit avec un run actif. |
| **Indisponibles / Bloquées** | `P1_queue.json` (campagne active protégée), `EDU-PC-FIXE-PATRIMOINE-PRINCIPAL`, `BRODY-PC-FIXE-TRAVAUX-RECENTS`, `OBSIDURE-REMOTE-REPO-SYNC`, matériel GNSS passif & Lean `L-02/L-06` | Maintenues en `EXECUTION_INTERDITE_OU_SOUMISE_AUTORITE`, `QUALIFICATION_DIFFERE` ou `DEPENDANCE_MANQUANTE`. |

---

## 3. Fiches détaillées des lanceurs PowerShell

### A. `scripts\run_chantier_queue.ps1` *(Validé — Lanceur individuel ou ciblé par chantier)*
- **Fonction exacte** : exécute la file persistante d'un chantier (ou de tous les chantiers autorisés), réutilise les preuves valides (`PREUVE_EXISTANTE_VALIDE`), isole les écritures si `isolated_copy=true`, sauvegarde après chaque test et capitalise dans le registre propre du chantier (`113_REGISTRE_CAPITALISATION_CHANTIERS.json` + `vendor\obsidia-preuves-integration\capitalisation\<Chantier>\`).
- **Chantiers supportés** : `Universal_World_Graph`, `Brody`, `Obsidure`, `Education`, `Harness_Inter_IA`, `P1`, `ALL`.
- **Préconditions / Dépendances** : `.venv\Scripts\python.exe` présent, file `queues\<Chantier>_queue.json` générée (`-RebuildQueues` la régénère).
- **Paramètres** :
  - `-Chantier` *(défaut `Universal_World_Graph`)*
  - `-MaxSeconds` *(défaut `0` = sans limite)*
  - `-MaxDiskMb` *(défaut `1024` Mo libres minimum)*
  - `-Root` *(défaut automatique : racine du repo Harness)*
  - `-TargetBranch` *(défaut `integration/capitalisation-scientifique`)*
  - `-RebuildQueues` *(switch : reconstruit les files depuis les tests réels locaux)*
- **Budgets** : disque libre `>= MaxDiskMb` ; durée bornée par `MaxSeconds` si `> 0` ; CPU/RAM gérés par `run_all_autonomous.ps1`.
- **Commande prête à copier-coller (exemple Portable & Fixe)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_chantier_queue.ps1" -Chantier Universal_World_Graph -MaxSeconds 1800 -MaxDiskMb 1024
```
- **Reconstruire les files réelles (après ajout de tests sur Portable ou Fixe)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_chantier_queue.ps1" -Chantier Universal_World_Graph -MaxSeconds 60 -RebuildQueues
```

---

### B. `scripts\run_all_autonomous.ps1` *(Validé — Campagne cumulative multi-heures sans LLM)*
- **Fonction exacte** : enchaîne les campagnes par tranches (`-SliceSeconds`) sur les chantiers locaux autorisés (`Universal_World_Graph`, `Brody`, `Obsidure`, `Education`), respecte la priorité aux processus déjà actifs (pause si CPU > `-MaxCpuPercent` ou RAM libre < `-MinFreeRamMb`), écrit un rapport périodique, et pousse uniquement vers `integration/capitalisation-scientifique` si `-PushPreuves` est activé.
- **Préconditions / Dépendances** : files `queues\*_queue.json` présentes ; aucun verrou bloquant.
- **Paramètres** :
  - `-Chantiers` *(défaut `@("Universal_World_Graph","Brody","Obsidure","Education")`)*
  - `-SliceSeconds` *(défaut `600` s par tranche et par chantier)*
  - `-TotalMaxSeconds` *(défaut `14400` s = 4 heures)*
  - `-MaxDiskMb` *(défaut `2048` Mo libres minimum)*
  - `-MaxCpuPercent` *(défaut `85` %)*
  - `-MinFreeRamMb` *(défaut `1024` Mo libres minimum)*
  - `-TargetBranch` *(défaut `integration/capitalisation-scientifique`)*
  - `-PushPreuves` *(switch : commit/fetch/merge/push sur la branche autorisée d'Obsidia Preuves)*
- **Commande cumulative prête à copier-coller (4 heures, autonome, hors session IA)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_all_autonomous.ps1" -TotalMaxSeconds 14400 -SliceSeconds 600 -MaxDiskMb 2048 -MaxCpuPercent 85 -MinFreeRamMb 1024 -PushPreuves
```
- **Suivi de l'avancement (dans un second terminal PowerShell)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
Get-Content "$Harness\logs\autonomous_campaign_report.json" -Tail 40
Get-Content "$Harness\logs\queue_status_Universal_World_Graph.json"
```
- **Reprise après interruption** : relancer exactement la même commande ; tous les tests déjà passés ont l'état `PREUVE_EXISTANTE_VALIDE` dans `queues\*_queue.json` et sont réutilisés sans ré-exécution.
- **Arrêt propre sans interrompre P1 ou Brody** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
New-Item -ItemType File -Force -Path "$Harness\logs\autonomous_campaign.stop" | Out-Null
```

---

### B bis. `scripts\run_pc_fixe_autonomous.ps1` *(Validé — Campagne autonome PC_FIXE sur source commune + patrimoine Brody, 0 LLM)*
- **Fonction exacte** : exécute les files `queues\PC_FIXE\` (`Brody`, `Education`, `World_Physique`, `Harness_Inter_IA`) sans réinitialiser les acquis, en bloquant les tests à risque d'écriture sur worktree actif (`UNSAFE_WRITE_BLOCKED_ON_ACTIVE_WORKTREE`), en contrôlant les dépendances manquantes via `registres\controlled_deps_plan.json`, en réutilisant les preuves partagées (`queues\PC_FIXE\shared_proofs_index.json`) et les preuves historiques `BRODY_X138_R50_PORTABLE`, et en préservant `F10_RF`, `OP32-B` et `GPS_Defense_Aviation`.
- **Préconditions / Dépendances** : `.venv\Scripts\python.exe` du Harness ; `registres\pc_fixe_sources.json` présent (`-RebuildQueues` complète les files `PC_FIXE` sans écraser les preuves existantes).
- **Exploitation cumulative Brody par matrice de concordance (`A0–A8`, 0 LLM, sans campagne générale préalable)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
& "$Harness\.venv\Scripts\python.exe" -B "$Harness\scripts\build_brody_concordance.py"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_pc_fixe_autonomous.ps1" -BrodyOnly -TotalMaxSeconds 14400 -SliceSeconds 600 -MaxDiskMb 2048 -MaxCpuPercent 85 -MinFreeRamMb 1024 -PushPreuves
```
- **Enchaînement exhaustif des 12 files typées Brody (`scripts\run_brody_exhaustive.ps1`, 0 LLM)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_brody_exhaustive.ps1" -MaxSecondsPerQueue 300 -MaxDiskMb 1024
```
- **Enchaînement exhaustif avec reconstruction des 12 files et publication Preuves** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_brody_exhaustive.ps1" -MaxSecondsPerQueue 600 -MaxDiskMb 2048 -Rebuild -PushPreuves
```
- **Commandes séparées Brody (`scripts\run_brody_workflow.ps1` : inventaire, qualifications, expériences, ablations, reprise, publication)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_brody_workflow.ps1" -Action inventory
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_brody_workflow.ps1" -Action qualifications -TotalMaxSeconds 300 -SliceSeconds 300
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_brody_workflow.ps1" -Action experiments
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_brody_workflow.ps1" -Action ablations
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_brody_workflow.ps1" -Action resume -TotalMaxSeconds 14400 -SliceSeconds 600
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_brody_workflow.ps1" -Action publish
```
- **Campagne ciblée exclusivement Brody (pilote 5 minutes = 300 s, sans plafond patrimonial)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_pc_fixe_autonomous.ps1" -BrodyOnly -TotalMaxSeconds 300 -SliceSeconds 300 -MaxDiskMb 1024 -MaxCpuPercent 85 -MinFreeRamMb 1024
```
- **Campagne ciblée exclusivement Brody (autonome longue 4 heures = 14400 s)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_pc_fixe_autonomous.ps1" -BrodyOnly -TotalMaxSeconds 14400 -SliceSeconds 600 -MaxDiskMb 2048 -MaxCpuPercent 85 -MinFreeRamMb 1024 -PushPreuves
```
- **Campagne pilote locale multi-chantiers (5 minutes = 300 s, sans push)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_pc_fixe_autonomous.ps1" -TotalMaxSeconds 300 -SliceSeconds 75 -MaxDiskMb 1024 -MaxCpuPercent 85 -MinFreeRamMb 1024
```
- **Campagne autonome longue multi-chantiers (4 heures = 14400 s, reprise persistante)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_pc_fixe_autonomous.ps1" -TotalMaxSeconds 14400 -SliceSeconds 600 -MaxDiskMb 2048 -MaxCpuPercent 85 -MinFreeRamMb 1024 -PushPreuves
```
- **Arrêt propre PC_FIXE** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
New-Item -ItemType File -Force -Path "$Harness\logs\autonomous_campaign_pc_fixe.stop" | Out-Null
```

---

### B ter. `scripts\run_op08_autonomous.ps1` *(Validé — HARNESS OPERATIONAL-08 : Résolution contrôlée & Requalification incrémentale, 0 LLM)*
- **Commandes séparées prêtes à exécuter** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"

# 1. Diagnostic des dépendances
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op08_autonomous.ps1" -Action diagnose-deps
# 2. Installation contrôlée en environnement isolé (.venv_vision_py311)
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op08_autonomous.ps1" -Action install-deps
# 3. Récupération patrimoniale (file persistante)
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op08_autonomous.ps1" -Action recover-heritage
# 4. Résolution & triage des anomalies (0 mutation métier)
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op08_autonomous.ps1" -Action resolve-anomalies
# 5. Requalification ciblée des items réactivés
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op08_autonomous.ps1" -Action requalify -TotalMaxSeconds 1800 -SliceSeconds 300
# 6. Boucle cumulative autonome OP08
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op08_autonomous.ps1" -Action loop -TotalMaxSeconds 14400 -SliceSeconds 600
# 7. Suivi, Arrêt propre, Reprise, Publication GitHub
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op08_autonomous.ps1" -Action status
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op08_autonomous.ps1" -Action stop
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op08_autonomous.ps1" -Action resume -TotalMaxSeconds 14400 -SliceSeconds 600
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op08_autonomous.ps1" -Action publish
```

- **Couverture intégrale Brody (`scripts\run_brody_integral.ps1` : 16 627 scénarios AST + unités MERGE01/02, 0 LLM)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"

# 1. Découverte & collecte granulaire (scénarios AST + MERGE01/02)
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_brody_integral.ps1" -Action discover
# 2. Analyse des résultats & dépendances sur tout le corpus
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_brody_integral.ps1" -Action analyze
# 3. Collecte dédiée des scénarios
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_brody_integral.ps1" -Action collect-scenarios
# 4. Qualification autonome longue sur scénarios & unités MERGE (4 heures)
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_brody_integral.ps1" -Action qualify -MaxSeconds 14400 -MaxDiskMb 2048
# 5. Suivi du bilan 10 états
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_brody_integral.ps1" -Action status
```

---

### B quater. `scripts\run_op09_integral.ps1` *(Validé — HARNESS OPERATIONAL-09 : Exploitation patrimoniale intégrale, 0 LLM)*
- **Point d'entrée unique (`$PSScriptRoot` corrigé, reprise persistante, 0 plafond patrimonial)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"

# 1. Pilote court continu OP09 BIS (3 sources, 50 lignes MERGE, 2 collectes natives, 45 s)
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op09_integral.ps1" -Action full -SourceBatch 3 -MergeBatch 50 -CollectFiles 2 -MaxSeconds 45

# 2. Campagne intégrale autonome OP09 BIS (4 heures, échéance monotone, reprise incrémentale)
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op09_integral.ps1" -Action full -SourceBatch 15 -MergeBatch 500 -CollectFiles 10 -MaxSeconds 14400

# 3. Surveillance live native (CPU, RAM, disque, phase, offsets, PID actif)
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op09_integral.ps1" -Action live

# 4. Commandes unitaires & contrôle (découverte, analyse, résolution, collecte, qualification, statut, arrêt, reprise, publication)
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op09_integral.ps1" -Action discover -SourceBatch 15
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op09_integral.ps1" -Action analyze -MergeBatch 500
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op09_integral.ps1" -Action resolve
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op09_integral.ps1" -Action collect -CollectFiles 10
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op09_integral.ps1" -Action qualify -MaxSeconds 1800
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op09_integral.ps1" -Action status
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op09_integral.ps1" -Action stop
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op09_integral.ps1" -Action resume -MaxSeconds 14400
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op09_integral.ps1" -Action publish
```

---

### C. `scripts\run_maturity_campaign.ps1` *(Soumis à préconditions)*
- **Fonction exacte** : évalue les profils de maturité multidimensionnels et génère `115_REGISTRE_QUALIFICATIONS_OP07.json`, `116_CONTRAT_MATURITE_MULTIDIMENSIONNEL.json` et `118_CARTOGRAPHIE_ARCHITECTURALE_ET_PREUVES_MANQUANTES.md`.
- **Paramètres** : `-Root`, `-MaxSeconds`, `-MaxDiskMb` *(défaut `256`)*, `-TargetBranch`.
- **Commande** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_maturity_campaign.ps1" -Root "$Harness" -MaxSeconds 1800 -MaxDiskMb 512
```

---

### D. `scripts\run_capitalisation.ps1` *(Soumis à préconditions)*
- **Fonction exacte** : vérifie la cohérence du contrat `CONTRAT_CAPITALISATION_V1.json` entre `obsidia-tooling` et `obsidia-preuves`, puis enregistre un checkpoint dans `113_REGISTRE_CAPITALISATION_CHANTIERS.json`.
- **Paramètres** : `-Root`, `-TargetBranch`.
- **Commande** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_capitalisation.ps1" -Root "$Harness"
```

---

### E. `scripts\sync_portable_to_bundle.ps1` et `scripts\restore_and_verify_fixed.ps1` *(Continuité Portable ↔ Fixe — Soumis à préconditions)*
- **Fonction exacte** :
  - `sync_portable_to_bundle.ps1` : exporte un bundle transportable vérifié par SHA-256 sans secrets ni `.venv`.
  - `restore_and_verify_fixed.ps1` : restaure le bundle sur le PC fixe, crée un `.venv` isolé, installe `obsidia-tooling` (`integration/harness-lots01-14`) et déclare dynamiquement le profil machine.
- **Commandes (Portable puis PC Fixe)** :
```powershell
# 1. Sur le Portable (export vers un dossier ou clé USB)
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\sync_portable_to_bundle.ps1" -SourceRoot "$Harness" -BundleDir "$env:TEMP\harness_portable_bundle"

# 2. Sur le PC Fixe (restauration et déclaration machine)
$Target = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_FIXE"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\restore_and_verify_fixed.ps1" -BundleDir "D:\harness_portable_bundle" -TargetRoot "$Target"
```

---

### F. `qualification\run_wmi_observed.ps1` *(Soumis à préconditions — Observation WMI LOT10)*
- **Fonction exacte** : observe les créations de processus `Win32_Process` via WMI pendant la validation `DEF06-R` et génère `qualification\wmi_observation_proof.json`.
- **Commande** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\qualification\run_wmi_observed.ps1"
```

---

### G. `scripts\run_analysis_knowledge.ps1` *(Validé — Analyse autonome des résultats existants, 0 LLM)*
- **Fonction exacte** : classe déterministement les échecs et blocages (`9` causes), calcule le bilan scientifique par chantier, génère la file de traitement des anomalies (`130_FILE_TRAITEMENT_ANOMALIES.json`, `5` catégories) et le bilan (`131_BILAN_SCIENTIFIQUE_RESULTATS_EXISTANTS.json`, `132_CHECKPOINT_ANALYSE_RESULTATS.md`), sans relancer aucun test ni appeler de LLM.
- **Commande prête à copier-coller** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_analysis_knowledge.ps1" -MachineId "PC_PORTABLE"
```

---

### H. Qualification cumulative du Harness et actualisation de Tooling *(Validées)*
- **Qualification cumulative `142/142` du Harness (`run_prequalification.py`)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
& "$Harness\.venv\Scripts\python.exe" -B "$Harness\run_prequalification.py" --max-seconds 1800
```
- **Actualiser `obsidia-tooling` dans l'environnement local (sans toucher au Python global)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
& "$Harness\.venv\Scripts\pip.exe" install --no-deps --upgrade "git+https://github.com/Eaubin08/obsidia-tooling.git@integration/harness-lots01-14"
```
- **Actualiser ce guide et sa copie Bureau après ajout/modification de lanceurs** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
& "$Harness\.venv\Scripts\python.exe" -B "$Harness\scripts\update_launchers_guide.py"
```

---

## 4. Localisation des résultats, preuves et checkpoints
- **Files persistantes** : `queues\<Chantier>_queue.json`
- **Registre cumulatif local** : `113_REGISTRE_CAPITALISATION_CHANTIERS.json`
- **Rapports de campagne et statuts** : `logs\autonomous_campaign_report.json`, `logs\queue_status_<Chantier>.json`
- **Preuves publiables (`obsidia-preuves`)** : `vendor\obsidia-preuves-integration\capitalisation\<Chantier>\` (`checkpoints_cumulatifs.json`, `CP_*.md`, `FICHE_SCIENTIFIQUE.md`)
- **Guide miroir Bureau** : `$env:USERPROFILE\Desktop\00_GUIDE_LANCEURS_AUTONOMES.md`

---

## 5. Publication GitHub autorisée (sans force-push ni push direct sur `main` Tooling/Preuves)
- **`obsidia-tooling`** : branche `integration/harness-lots01-14` uniquement.
- **`obsidia-preuves`** : branche `integration/capitalisation-scientifique` uniquement.
- **`obsidia-harness-inter-ia`** : branche `main` (distribution canonique du Harness).

---

## 6. Erreurs fréquentes et solutions

| Symptôme | Cause probable | Solution immédiate |
| :--- | :--- | :--- |
| `Espace disque insuffisant` | Disque libre < `-MaxDiskMb` | Libérer de l'espace ou baisser `-MaxDiskMb` (ex. `512`). |
| `executed=0` / `TEST_ABSENT` | File non régénérée ou tests absents sur cette machine | Lancer avec `-RebuildQueues` ; si les sources sont sur le PC fixe, le statut `QUALIFICATION_DIFFERE` est normal. |
| `ModuleNotFoundError: obsidia_tooling` | Python global utilisé au lieu du `.venv` du Harness | Utiliser `$Harness\.venv\Scripts\python.exe`. |
| `EXECUTION_INTERDITE_OU_SOUMISE_AUTORITE` sur `P1` | Campagne P1 active protégée | Comportement normal (`OTHER_RUNS_INTERRUPTED=FALSE`) ; ne pas forcer avant clôture de P1. |

---

## 6 bis. Lanceurs OPERATIONAL-10 (Couverture patrimoniale, scientifique et fonctionnelle intégrale — 0 LLM)

Toutes les commandes ci-dessous sont directement exécutables depuis PowerShell avec `$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"` et `-Root "$Harness"` :

1. **Découverte intégrale sur PC fixe (Phase 01 ou Phases 01–03 patrimoniales sans pytest)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op09_integral.ps1" -Action patrimony -MachineId PC_FIXE -SourceBatch 0 -MergeBatch 500 -MaxSeconds 1800 -Root "$Harness"
```
2. **Découverte intégrale sur PC portable (Phases 01–03 patrimoniales sans pytest)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op09_integral.ps1" -Action patrimony -MachineId PC_PORTABLE -SourceBatch 0 -MergeBatch 0 -MaxSeconds 1800 -Root "$Harness"
```
3. **Analyse intégrale des résultats (artefacts scientifiques, oracles, dénominateurs 13D)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op09_integral.ps1" -Action analyze -MachineId PC_FIXE -MaxSeconds 1800 -Root "$Harness"
```
4. **Concordance historique et fonctionnelle (MERGE01 / MERGE02 individuels)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op09_integral.ps1" -Action concord -MachineId PC_FIXE -MergeBatch 1000 -MaxSeconds 1800 -Root "$Harness"
```
5. **Export des index entre machines (sans secrets ni runtimes)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op09_integral.ps1" -Action export-index -MachineId PC_PORTABLE -Root "$Harness"
```
6. **Fusion non destructive des index patrimoniaux (provenance machine distincte)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op09_integral.ps1" -Action merge-indexes -MachineId PC_FIXE -IndexPath "$Harness\queues\PC_PORTABLE\op10\op10_export_index_PC_PORTABLE.json" -Root "$Harness"
```
7. **Qualification ciblée (Phase 05, exécution groupée isolée)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op09_integral.ps1" -Action qualify -MachineId PC_FIXE -MaxSeconds 1800 -Root "$Harness"
```
8. **Campagne autonome cumulative autorisée (boucle monotone multi-phases)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op09_integral.ps1" -Action full -MachineId PC_FIXE -SourceBatch 15 -MergeBatch 500 -MaxSeconds 3600 -Root "$Harness"
```
9. **Suivi live (indicateurs OP10, CPU/RAM/disque, PID, débit/min, `llm_calls=0`)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op09_integral.ps1" -Action live -Root "$Harness"
```
10. **Arrêt propre (signal coopératif sans interruption brutale)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op09_integral.ps1" -Action stop -Root "$Harness"
```
11. **Reprise persistante (efface `.stop` et reprend au curseur exact)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op09_integral.ps1" -Action resume -MachineId PC_FIXE -MaxSeconds 3600 -Root "$Harness"
```
12. **Capitalisation et publication GitHub (`obsidia-preuves` sur `integration/capitalisation-scientifique`)** :
```powershell
$Harness = Join-Path $env:USERPROFILE "Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op09_integral.ps1" -Action capitalize -MachineId PC_FIXE -Root "$Harness"
powershell -NoProfile -ExecutionPolicy Bypass -File "$Harness\scripts\run_op09_integral.ps1" -Action publish -Root "$Harness"
```

<!-- AUTO_LAUNCHERS_INVENTORY_START -->

## 7. Inventaire automatique des scripts PowerShell détectés

- `qualification/run_wmi_observed.ps1`
- `scripts/restore_and_verify_fixed.ps1`
- `scripts/run_all_autonomous.ps1`
- `scripts/run_analysis_knowledge.ps1`
- `scripts/run_brody_exhaustive.ps1`
- `scripts/run_brody_integral.ps1`
- `scripts/run_brody_workflow.ps1`
- `scripts/run_capitalisation.ps1`
- `scripts/run_chantier_queue.ps1`
- `scripts/run_maturity_campaign.ps1`
- `scripts/run_op08_autonomous.ps1`
- `scripts/run_op09_integral.ps1`
- `scripts/run_pc_fixe_autonomous.ps1`
- `scripts/sync_portable_to_bundle.ps1`

<!-- AUTO_LAUNCHERS_INVENTORY_END -->
