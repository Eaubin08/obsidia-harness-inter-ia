param(
    [string]$SourceRoot = "C:\Users\User\Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13",
    [string]$BundleDir = "$env:TEMP\harness_portable_bundle_op04"
)
$ErrorActionPreference = "Stop"
$py = Join-Path $SourceRoot ".venv\Scripts\python.exe"
if (!(Test-Path $py)) { $py = "python" }
& $py -B -c "import json, pathlib, sys; sys.path.insert(0, r'$SourceRoot'); from obsidia_tooling.harness.portable_transport import export_portable_bundle; m = export_portable_bundle(source_root=pathlib.Path(r'$SourceRoot'), bundle_dir=pathlib.Path(r'$BundleDir'), include_dirs=('moteur','adaptateurs','tests','scripts'), include_files=('harness_operational.py','harness_campaign.py','run_prequalification.py','requirements-pinned.txt')); print('BUNDLE_READY', m['entry_count'], 'excluded=', m['excluded_count'])"
