param(
    [string]$Root = $(Split-Path -Parent $PSScriptRoot),
    [string]$MachineId = "PC_PORTABLE"
)
$ErrorActionPreference = "Stop"
$py = Join-Path $Root ".venv\Scripts\python.exe"
if (!(Test-Path $py)) { $py = "python" }
& $py -B (Join-Path $Root "scripts\run_analysis_knowledge.py") $Root $MachineId
if ($LASTEXITCODE -ne 0) { throw "ANALYSIS_FAILED" }