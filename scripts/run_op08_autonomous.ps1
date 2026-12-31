param(
    [Parameter(Mandatory=$true)]
    [ValidateSet("diagnose-deps","install-deps","recover-heritage","resolve-anomalies","requalify","loop","status","stop","resume","publish")]
    [string]$Action,
    [int]$TotalMaxSeconds = 3600,
    [int]$SliceSeconds = 300,
    [int]$MaxDiskMb = 2048,
    [string]$Root = ",
    [string]$TargetBranch = "integration/capitalisation-scientifique"
)

if ([string]::IsNullOrWhiteSpace($Root)) {
    $Root = Split-Path -Parent $PSScriptRoot
}
$ErrorActionPreference = "Stop"

$env:KX108_MUTATION = "FALSE"
$env:BRODY_MUTATION = "FALSE"
$env:OTHER_RUNS_INTERRUPTED = "FALSE"
$env:GLOBAL_CONFIG_MUTATION = "FALSE"
$env:AUTO_REPAIR_METIER = "FALSE"
$env:FORCE_PUSH = "FALSE"
$env:DEPLOYMENT = "NONE"
$env:RELEASE = "HOLD"
$env:FREEZE = "PENDING_FOUNDER_AUTHORITY"

$py = Join-Path $Root ".venv\Scripts\python.exe"
if (!(Test-Path $py)) { throw "Interpreteur runtime Harness absent: $py" }
$logsDir = Join-Path $Root "logs"
New-Item -ItemType Directory -Force -Path $logsDir | Out-Null
$stopFile = Join-Path $logsDir "op08_autonomous.stop"
$pidFile = Join-Path $logsDir "op08_autonomous.pid"

switch ($Action) {
    "diagnose-deps" {
        & $py -B (Join-Path $Root "scripts\run_op08_resolution.py") --mode diagnose-deps --root $Root
    }
    "install-deps" {
        & $py -B (Join-Path $Root "scripts\run_op08_resolution.py") --mode install-deps --root $Root
    }
    "recover-heritage" {
        & $py -B (Join-Path $Root "scripts\run_op08_resolution.py") --mode recover-heritage --root $Root
    }
    "resolve-anomalies" {
        & $py -B (Join-Path $Root "scripts\run_op08_resolution.py") --mode resolve-anomalies --root $Root
    }
    "requalify" {
        & $py -B (Join-Path $Root "scripts\run_op08_resolution.py") --mode requalify --root $Root
        powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Root "scripts\run_pc_fixe_autonomous.ps1") -Chantiers @("Brody","Education","World_Physique") -TotalMaxSeconds $TotalMaxSeconds -SliceSeconds $SliceSeconds -MaxDiskMb $MaxDiskMb
    }
    "loop" {
        Remove-Item -LiteralPath $stopFile -Force -ErrorAction SilentlyContinue
        Set-Content -LiteralPath $pidFile -Value $PID -Encoding ascii
        try {
            & $py -B (Join-Path $Root "scripts\run_op08_resolution.py") --mode diagnose-deps --root $Root
            if (!(Test-Path $stopFile)) { & $py -B (Join-Path $Root "scripts\run_op08_resolution.py") --mode recover-heritage --root $Root }
            if (!(Test-Path $stopFile)) { & $py -B (Join-Path $Root "scripts\run_op08_resolution.py") --mode resolve-anomalies --root $Root }
            if (!(Test-Path $stopFile)) { & $py -B (Join-Path $Root "scripts\run_op08_resolution.py") --mode requalify --root $Root }
            if (!(Test-Path $stopFile)) {
                powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Root "scripts\run_pc_fixe_autonomous.ps1") -TotalMaxSeconds $TotalMaxSeconds -SliceSeconds $SliceSeconds -MaxDiskMb $MaxDiskMb
            }
        } finally {
            Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue
        }
    }
    "status" {
        & $py -B (Join-Path $Root "scripts\run_op08_resolution.py") --mode status --root $Root
        if (Test-Path $pidFile) { Write-Output ("PID_ACTIF=" + (Get-Content $pidFile)) }
    }
    "stop" {
        New-Item -ItemType File -Force -Path $stopFile | Out-Null
        New-Item -ItemType File -Force -Path (Join-Path $logsDir "autonomous_campaign_pc_fixe.stop") | Out-Null
        Write-Output "STOP_SIGNAL_SENT"
    }
    "resume" {
        Remove-Item -LiteralPath $stopFile -Force -ErrorAction SilentlyContinue
        powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Root "scripts\run_pc_fixe_autonomous.ps1") -TotalMaxSeconds $TotalMaxSeconds -SliceSeconds $SliceSeconds -MaxDiskMb $MaxDiskMb
    }
    "publish" {
        $preuvesDir = Join-Path $Root "vendor\obsidia-preuves-integration"
        Push-Location $preuvesDir
        try {
            git add capitalisation/
            $diff = git status --porcelain capitalisation/
            if ($diff) {
                git commit -m "capitalisation(OP08): resolution controlee et requalification incrementale (0 LLM)"
                git fetch origin $TargetBranch
                git merge --no-edit FETCH_HEAD
                git push origin $TargetBranch
            } else {
                Write-Output "AUCUNE_MODIFICATION_A_PUBLIER"
            }
        } finally {
            Pop-Location
        }
    }
}
