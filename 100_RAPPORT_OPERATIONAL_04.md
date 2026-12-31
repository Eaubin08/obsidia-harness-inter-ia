# HARNESS OPERATIONAL-04 — TRANSPORT PORTABLE/FIXE ET CONTINUITÉ INTER-IA

## Gouvernance vérifiée
- `KX108_MUTATION=FALSE`
- `BRODY_MUTATION=FALSE`
- `OTHER_RUNS_INTERRUPTED=FALSE`
- `GLOBAL_CONFIG_MUTATION=FALSE`
- `FORCE_PUSH=FALSE`
- `DEPLOYMENT=NONE`
- `RELEASE=HOLD`
- `FREEZE=PENDING_FOUNDER_AUTHORITY`

## 1. Mutualisation dans `obsidia-tooling` (`integration/harness-lots01-14`)
- Module mutualisé : `obsidia_tooling/harness/portable_transport.py` (stdlib pure, zéro dépendance implicite Desktop/LOT04/auteur) + test `tests/test_harness_native09_op04_transport.py`.
- Suite isolée (`$env:TEMP\ot_isolated_venv`) : **64/64 unittest** + **4/4 pytest** = **68/68 PASS**.
- Commit distant vérifié : **`bdd393bc5f1283a10934ca61d14a333b01885221`** (sans fusion vers `main`).

## 2. Qualification du transport et de la continuité Inter-IA (`test_operational_04.py`)
- Environnement qualifié : `SIMULATED_TWO_SPACES_SAME_HOST` (distinct de deux machines physiques).
- Preuves dans [101_PREUVES_TRANSPORT_ET_CONTINUITE_OP04.json](file:///C:/Users/User/Desktop/HARNESS_INTER_IA_CANONIQUE_LOT13/101_PREUVES_TRANSPORT_ET_CONTINUITE_OP04.json) (`1/1 OK`, `2.421s`, **`llm_calls=0`**) :
  - Bundle transportable : `73` entrées vérifiées SHA-256 (`46` éléments sensibles/cachés exclus).
  - Interruption du transfert à `10` fichiers puis reprise incrémentale (`10` déjà valides ignorés, `73/73` vérifiés, divergence locale `moteur/lot22_quota_router.py` préservée en `.divergent_orig`).
  - Chaîne de passation : `AGY -> Harness -> Codex -> Harness -> Claude Code` (`SIMULATED_LOCAL_HANDOFF_WITH_REAL_DETERMINISTIC_ADAPTERS_NO_CLOUD_CALL`, anti-double exécution, refus écriture `.claude`).

## 3. Lanceurs PowerShell autonomes portable / fixe (0 crédit IA)
- **Export portable** : [scripts/sync_portable_to_bundle.ps1](file:///C:/Users/User/Desktop/HARNESS_INTER_IA_CANONIQUE_LOT13/scripts/sync_portable_to_bundle.ps1) (exécuté : `BUNDLE_READY 73 excluded= 46`).
- **Restauration & vérification sur le PC fixe** (à exécuter lorsque le PC fixe sera disponible) :
```powershell
powershell -ExecutionPolicy Bypass -File ".\scripts\restore_and_verify_fixed.ps1" -BundleDir "<CHEMIN_BUNDLE>" -TargetRoot "<CHEMIN_CIBLE_FIXE>"
```
- **Dépendances épinglées** : [requirements-pinned.txt](file:///C:/Users/User/Desktop/HARNESS_INTER_IA_CANONIQUE_LOT13/requirements-pinned.txt).
- **Manifeste cumulatif vérifié** : [102_MANIFEST_CUMULATIF_OP04_SHA256.json](file:///C:/Users/User/Desktop/HARNESS_INTER_IA_CANONIQUE_LOT13/102_MANIFEST_CUMULATIF_OP04_SHA256.json).
