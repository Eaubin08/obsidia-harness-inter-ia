# ANALYSE SÉCURITÉ D'EXPLOITATION — `active_worktree_mutation_detected:BRODY-NATIVE-verify_all`

> **Statut** : `BRODY_MUTATION=FALSE`, `AUTO_REPAIR_ALLOWED=FALSE`, `FREEZE=HOLD`. Aucune restauration ni suppression automatique effectuée sur le worktree actif.

## 1. Cause exacte identifiée
- Le script `C:\Users\Aubin\Desktop\BRODY_X138_R50_PORTABLE\proofs\verifiers\verify_all.py` définit `ROOT = os.path.dirname(os.path.abspath(__file__))` (l. 20) et écrit directement par rapport à `__file__` :
  - `PROOFKIT_REPORT.json` dans `proofs/verifiers/` (l. 92)
  - `V18_7/results/results_v18_7.json` (l. 50-51)
  - `V18_8/results/results_v18_8.json` (l. 70-71)
- Lors du pilote, `maturity_qualification.py` a redirigé `cwd` et `TEMP`/`TMP` vers un dossier temporaire (`isolated_copy=True`), mais `__file__` pointait toujours vers le worktree actif `BRODY_X138_R50_PORTABLE`.

## 2. Distinction mutation Harness vs modification concurrente
- `git -C BRODY_X138_R50_PORTABLE status --porcelain proofs/verifiers/` montre exactement : `?? proofs/verifiers/PROOFKIT_REPORT.json`.
- Il s'agit donc d'une **mutation produite par l'exécution du vérifieur lancé depuis le Harness** (horodatage `2026-12-31T09:05:08Z`), et non d'une modification concurrente d'un autre chantier actif (`OP32-B` / `F10_RF`).
- Le garde `active_worktree_guard` a détecté le delta `git status --porcelain` et interrompu la file immédiatement (`TEST_ECHOUE`, `worktree_integrity_violation=true`), empêchant toute propagation.

## 3. Renforcement effectif de l'isolation avant toute campagne longue
1. **Application de `assess_test_write_safety` à tous les scripts** (y compris `native_verifiers`, et non plus aux seuls `tests/test_*.py`).
2. **Support `isolated_mirror_subdirs` dans `maturity_qualification.py`** : copie uniquement le sous-répertoire minimal requis (ex. `proofs/verifiers`) dans le dossier temporaire `iso_dir` et exécute la copie dans `iso_dir`, de sorte que `__file__` lui-même soit isolé hors du worktree actif.
3. **Traçabilité du delta exact** (`worktree_mutation_delta`) dans `active_worktree_guard`, sans jamais restaurer ni supprimer automatiquement de fichiers métier.
