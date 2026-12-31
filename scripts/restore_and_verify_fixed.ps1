param(
    [Parameter(Mandatory=$true)][string]$BundleDir,
    [Parameter(Mandatory=$true)][string]$TargetRoot,
    [string]$ToolingRepo = "https://github.com/Eaubin08/obsidia-tooling.git",
    [string]$ToolingBranch = "integration/harness-lots01-14"
)
$ErrorActionPreference = "Stop"
New-Item -ItemType Directory -Force -Path $TargetRoot | Out-Null
$venv = Join-Path $TargetRoot ".venv"
if (!(Test-Path "$venv\Scripts\python.exe")) {
    python -m venv $venv
}
$py = "$venv\Scripts\python.exe"
& "$venv\Scripts\pip.exe" install --quiet "git+$ToolingRepo@$ToolingBranch#egg=obsidia-tooling[harness-crypto]"
& $py -B -c "import json, pathlib; from obsidia_tooling.harness.portable_transport import restore_bundle_incremental; from obsidia_tooling.harness.lot23_machine_sync import declare_machine_profile; r = restore_bundle_incremental(bundle_dir=pathlib.Path(r'$BundleDir'), target_root=pathlib.Path(r'$TargetRoot')); prof = declare_machine_profile(runtime_root=pathlib.Path(r'$TargetRoot')); print(json.dumps({'restore': r, 'machine': prof}, ensure_ascii=False))"
