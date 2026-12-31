param(
    [string]$Root = ",
    [string]$MachineId = "PC_PORTABLE"
)

if ([string]::IsNullOrWhiteSpace($Root)) {
    $Root = Split-Path -Parent $PSScriptRoot
}
$ErrorActionPreference = "Stop"
$py = Join-Path $Root ".venv\Scripts\python.exe"
if (!(Test-Path $py)) { $py = "python" }
& $py -B (Join-Path $Root "scripts\run_analysis_knowledge.py") $Root $MachineId
if ($LASTEXITCODE -ne 0) { throw "ANALYSIS_FAILED" }