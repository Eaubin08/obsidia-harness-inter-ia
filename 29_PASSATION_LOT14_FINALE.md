# PASSATION LOT14 — HARNESS INTER-IA CANONIQUE

- **Statut LOT13** : `LOT13_CONSOLIDATED_CANONICAL_RUNTIME_READY_FOR_REVIEW`
- **Runtime canonique unique** : `C:\Users\User\Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13`
- **Manifeste de distribution désigné** : `31_MANIFEST_CLOTURE_SHA256.json`
- **Commande PowerShell unique (0 crédit inférence IA)** :
  ```powershell
  Set-Location -LiteralPath 'C:\Users\User\Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13'; & '.\.venv\Scripts\python.exe' -B run_prequalification.py --max-seconds 1800
  ```
- **Périmètre LOT14 (RTK)** : intégrer RTK uniquement en lecture/filtrage complémentaire des sorties verbeuses pour A2/A3, sans dupliquer `LOT08_TER` ni `LOT13`, et sans installer de plugin global avant validation.
- **Gouvernance** : `KX108_MUTATION=FALSE`, `BRODY_MUTATION=FALSE`, `OTHER_RUNS_INTERRUPTED=FALSE`, `DEPLOYMENT=NONE`, `RELEASE=HOLD`.
