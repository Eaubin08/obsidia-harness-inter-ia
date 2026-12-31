param(
    [Parameter(Mandatory=$true)]
    [ValidateSet("discover","analyze","resolve","collect","qualify","full","status","stop","resume","publish")]
    [string]$Action,
    [int]$SourceBatch = 25,
    [int]$MergeBatch = 1000,
    [int]$CollectFiles = 10,
    [int]$MaxSeconds = 1800,
    [int]$MaxDiskMb = 2048,
    [int]$MaxCpuPercent = 85,
    [int]$MinFreeRamMb = 1024,
    [string]$Root = "",
    [string]$TargetBranch = "integration/capitalisation-scientifique"
)
$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($Root)) {
    $Root = Split-Path -Parent $PSScriptRoot
}

$env:BRODY_MUTATION = "FALSE"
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

$freeMb = [math]::Round((Get-PSDrive -Name ($Root.Substring(0,1))).Free / 1MB, 1)
if ($freeMb -lt $MaxDiskMb) { throw "Espace disque insuffisant: $freeMb Mo < $MaxDiskMb Mo" }

switch ($Action) {
    { $_ -in "discover","analyze","resolve","collect","qualify","status" } {
        & $py -B (Join-Path $Root "scripts\run_op09_orchestrator.py") --action $Action --root $Root --source-batch $SourceBatch --merge-batch $MergeBatch --collect-files $CollectFiles --max-seconds $MaxSeconds
    }
    "full" {
        Remove-Item -LiteralPath $stopFile -Force -ErrorAction SilentlyContinue
        Set-Content -LiteralPath $pidFile -Value $PID -Encoding ascii
        $start = Get-Date
        try {
            while (((Get-Date) - $start).TotalSeconds -lt $MaxSeconds) {
                if (Test-Path $stopFile) { break }
                $os = Get-CimInstance Win32_OperatingSystem -ErrorAction SilentlyContinue
                $freeRamMb = if ($os) { [math]::Round($os.FreePhysicalMemory / 1024, 1) } else { 99999 }
                if ($freeRamMb -lt $MinFreeRamMb) { Start-Sleep -Seconds 20; continue }
                $cpu = (Get-CimInstance Win32_Processor -ErrorAction SilentlyContinue | Measure-Object -Property LoadPercentage -Average).Average
                if ($null -ne $cpu -and $cpu -gt $MaxCpuPercent) { Start-Sleep -Seconds 15; continue }
                $rem = [int]($MaxSeconds - ((Get-Date) - $start).TotalSeconds)
                if ($rem -le 0) { break }
                $slice = [Math]::Min(300, $rem)
                & $py -B (Join-Path $Root "scripts\run_op09_orchestrator.py") --action full --root $Root --source-batch $SourceBatch --merge-batch $MergeBatch --collect-files $CollectFiles --max-seconds $slice
                $rep = Get-Content (Join-Path $Root "144_OP09_LAST_RUN_REPORT.json") -Raw | ConvertFrom-Json
                $srcRem = $rep.sources_exploitation.remaining_sources
                Write-Host ("OP09_PROGRESS sources_analyzed=" + $rep.sources_exploitation.total_analyzed_cumulative + " remaining=" + $srcRem + " merge_total=" + $rep.merge_individual.processed_total + " cpu=" + $cpu + "% ram_free_mb=" + $freeRamMb)
                if ($srcRem -eq 0 -and $rep.merge_individual.processed_in_this_run -eq 0) { break }
            }
        } finally {
            Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue
        }
    }
    "stop" {
        New-Item -ItemType File -Force -Path $stopFile | Out-Null
        Write-Output "OP09_STOP_SIGNAL_SENT"
    }
    "resume" {
        Remove-Item -LiteralPath $stopFile -Force -ErrorAction SilentlyContinue
        & $PSCommandPath -Action full -SourceBatch $SourceBatch -MergeBatch $MergeBatch -CollectFiles $CollectFiles -MaxSeconds $MaxSeconds -MaxDiskMb $MaxDiskMb -Root $Root -TargetBranch $TargetBranch
    }
    "publish" {
        $preuvesDir = Join-Path $Root "vendor\obsidia-preuves-integration"
        Push-Location $preuvesDir
        try {
            git add capitalisation/Brody/
            $diff = git status --porcelain capitalisation/Brody/
            if ($diff) {
                git commit -m "capitalisation(OP09): exploitation patrimoniale integrale (0 LLM)"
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
