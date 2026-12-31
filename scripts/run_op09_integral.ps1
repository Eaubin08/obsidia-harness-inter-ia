param(
    [Parameter(Mandatory=$true)]
    [ValidateSet("patrimony","discover","analyze","concord","resolve","collect","qualify","repair-controlled","capitalize","export-index","merge-indexes","full","live","status","stop","resume","publish")]
    [string]$Action,
    [ValidateSet("PC_FIXE","PC_PORTABLE")]
    [string]$MachineId = "PC_FIXE",
    [int]$SourceBatch = 15,
    [int]$MergeBatch = 500,
    [int]$CollectFiles = 5,
    [int]$MaxSeconds = 1800,
    [int]$MaxDiskMb = 2048,
    [string]$Root = "",
    [string]$IndexPath = "",
    [string]$TargetBranch = "integration/capitalisation-scientifique"
)
$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($Root)) {
    $Root = Split-Path -Parent $PSScriptRoot
}

$env:BRODY_MUTATION = "FALSE"
$env:P1_RUNTIME_MUTATION = "FALSE"
$env:KX108_MUTATION = "FALSE"
$env:OTHER_RUNS_INTERRUPTED = "FALSE"
$env:GLOBAL_CONFIG_MUTATION = "FALSE"
$env:AUTO_REPAIR_METIER = "FALSE"
$env:FORCE_PUSH = "FALSE"
$env:DEPLOYMENT = "NONE"
$env:RELEASE = "HOLD"

$py = Join-Path $Root ".venv\Scripts\python.exe"
if (!(Test-Path $py)) { throw "Interpreteur runtime Harness absent: $py" }
$logsDir = Join-Path $Root "logs"
New-Item -ItemType Directory -Force -Path $logsDir | Out-Null
$stopFile = Join-Path $logsDir "op09_integral.stop"
$pidFile = Join-Path $logsDir "op09_integral.pid"
$liveFile = Join-Path $logsDir "op09_live_status.json"

$freeMb = [math]::Round((Get-PSDrive -Name ($Root.Substring(0,1))).Free / 1MB, 1)
if ($freeMb -lt $MaxDiskMb) { throw "Espace disque insuffisant: $freeMb Mo < $MaxDiskMb Mo" }

switch ($Action) {
    { $_ -in "patrimony","discover","analyze","concord","resolve","collect","qualify","repair-controlled","capitalize","export-index","merge-indexes","status" } {
        $extraArgs = @("--action", $Action, "--root", $Root, "--machine", $MachineId, "--source-batch", $SourceBatch, "--merge-batch", $MergeBatch, "--collect-files", $CollectFiles, "--max-seconds", $MaxSeconds)
        if (-not [string]::IsNullOrWhiteSpace($IndexPath)) {
            $extraArgs += @("--index-path", $IndexPath)
        }
        & $py -B (Join-Path $Root "scripts\run_op09_orchestrator.py") @extraArgs
    }
    "full" {
        Remove-Item -LiteralPath $stopFile -Force -ErrorAction SilentlyContinue
        Set-Content -LiteralPath $pidFile -Value $PID -Encoding ascii
        try {
            & $py -B (Join-Path $Root "scripts\run_op09_orchestrator.py") --action full --root $Root --machine $MachineId --source-batch $SourceBatch --merge-batch $MergeBatch --collect-files $CollectFiles --max-seconds $MaxSeconds
        } finally {
            Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue
        }
    }
    "live" {
        $os = Get-CimInstance Win32_OperatingSystem -ErrorAction SilentlyContinue
        $freeRamMb = if ($os) { [math]::Round($os.FreePhysicalMemory / 1024, 1) } else { -1 }
        $cpu = (Get-CimInstance Win32_Processor -ErrorAction SilentlyContinue | Measure-Object -Property LoadPercentage -Average).Average
        $liveJson = if (Test-Path $liveFile) { Get-Content $liveFile -Raw | ConvertFrom-Json } else { $null }
        [pscustomobject]@{
            cpu_percent = $cpu
            ram_free_mb = $freeRamMb
            disk_free_mb = $freeMb
            pid_active = if (Test-Path $pidFile) { Get-Content $pidFile } else { $null }
            live_status = $liveJson
        } | ConvertTo-Json -Depth 6
    }
    "stop" {
        New-Item -ItemType File -Force -Path $stopFile | Out-Null
        Write-Output "OP09_STOP_SIGNAL_SENT"
    }
    "resume" {
        Remove-Item -LiteralPath $stopFile -Force -ErrorAction SilentlyContinue
        & $PSCommandPath -Action full -MachineId $MachineId -SourceBatch $SourceBatch -MergeBatch $MergeBatch -CollectFiles $CollectFiles -MaxSeconds $MaxSeconds -MaxDiskMb $MaxDiskMb -Root $Root -TargetBranch $TargetBranch
    }
    "publish" {
        $preuvesDir = Join-Path $Root "vendor\obsidia-preuves-integration"
        Push-Location $preuvesDir
        try {
            git add capitalisation/Brody/
            $diff = git status --porcelain capitalisation/Brody/
            if ($diff) {
                git commit -m "capitalisation(OP09-BIS): mutualisation P1 et boucle continue (0 LLM)"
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
