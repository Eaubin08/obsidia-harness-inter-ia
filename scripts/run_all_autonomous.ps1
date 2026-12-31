param(
    [string[]]$Chantiers = @("Universal_World_Graph","Brody","Obsidure","Education"),
    [int]$SliceSeconds = 600,
    [int]$TotalMaxSeconds = 14400,
    [int]$MaxDiskMb = 2048,
    [int]$MaxCpuPercent = 85,
    [int]$MinFreeRamMb = 1024,
    [string]$Root = ",
    [string]$TargetBranch = "integration/capitalisation-scientifique",
    [switch]$PushPreuves
)

if ([string]::IsNullOrWhiteSpace($Root)) {
    $Root = Split-Path -Parent $PSScriptRoot
}
$ErrorActionPreference = "Stop"
$logsDir = Join-Path $Root "logs"
New-Item -ItemType Directory -Force -Path $logsDir | Out-Null
$pidFile = Join-Path $logsDir "autonomous_campaign.pid"
$stopFile = Join-Path $logsDir "autonomous_campaign.stop"
$reportFile = Join-Path $logsDir "autonomous_campaign_report.json"
Remove-Item -LiteralPath $stopFile -Force -ErrorAction SilentlyContinue
Set-Content -LiteralPath $pidFile -Value $PID -Encoding ascii

$start = Get-Date
$cycles = @()
try {
    while (((Get-Date) - $start).TotalSeconds -lt $TotalMaxSeconds) {
        if (Test-Path $stopFile) { break }
        $freeMb = [math]::Round((Get-PSDrive -Name ($Root.Substring(0,1))).Free / 1MB, 1)
        if ($freeMb -lt $MaxDiskMb) { Write-Warning "Budget disque atteint ($freeMb Mo < $MaxDiskMb Mo)"; break }
        $os = Get-CimInstance Win32_OperatingSystem -ErrorAction SilentlyContinue
        $freeRamMb = if ($os) { [math]::Round($os.FreePhysicalMemory / 1024, 1) } else { 99999 }
        if ($freeRamMb -lt $MinFreeRamMb) {
            Write-Warning "RAM libre faible ($freeRamMb Mo < $MinFreeRamMb Mo), pause 30s..."
            Start-Sleep -Seconds 30
            continue
        }
        $cpu = (Get-CimInstance Win32_Processor -ErrorAction SilentlyContinue | Measure-Object -Property LoadPercentage -Average).Average
        if ($null -ne $cpu -and $cpu -gt $MaxCpuPercent) {
            Write-Warning "CPU eleve ($cpu% > $MaxCpuPercent%), priorite aux runs actifs (pause 20s)..."
            Start-Sleep -Seconds 20
            continue
        }

        $remainingTotal = [int]($TotalMaxSeconds - ((Get-Date) - $start).TotalSeconds)
        if ($remainingTotal -le 0) { break }
        $slice = [Math]::Min($SliceSeconds, $remainingTotal)

        foreach ($c in $Chantiers) {
            if (Test-Path $stopFile) { break }
            $raw = & (Join-Path $Root "scripts\run_chantier_queue.ps1") -Chantier $c -MaxSeconds $slice -MaxDiskMb $MaxDiskMb -Root $Root -TargetBranch $TargetBranch
            $parsed = $raw | ConvertFrom-Json
            $cycles += [pscustomobject]@{
                timestamp_utc = (Get-Date).ToUniversalTime().ToString("o")
                chantier = $c
                result = $parsed.$c
            }
            $cycles | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $reportFile -Encoding utf8
        }
        # Verifier s'il reste des items executables dans les files ciblees
        $py = Join-Path $Root ".venv\Scripts\python.exe"
        if (!(Test-Path $py)) { $py = "python" }
        $pendingCode = @"
import json, pathlib, sys
r = pathlib.Path(sys.argv[1]) / 'queues'
states = ('TEST_DISPONIBLE_NON_EXECUTE', 'PREUVE_OBSOLETE', 'PREUVE_A_CORROBORER')
print(sum(1 for c in sys.argv[2:] for it in json.loads((r / (c + '_queue.json')).read_text(encoding='utf-8-sig'))['items'].values() if it['state'] in states))
"@
        $pending = & $py -B -c $pendingCode $Root @Chantiers

        if ($LASTEXITCODE -ne 0) {
            throw "PENDING_COUNT_FAILED"
        }

        if ("$pending" -notmatch '^\d+$') {
            throw "PENDING_COUNT_INVALID"
        }

        Write-Host "QUALIFICATIONS_RESTANTES=$pending"

        if ([int]$pending -eq 0) { break }
    }

    if ($PushPreuves) {
        $preuvesDir = Join-Path $Root "vendor\obsidia-preuves-integration"
        if (Test-Path (Join-Path $preuvesDir ".git")) {
            Push-Location $preuvesDir
            try {
                git add capitalisation/
                $diff = git status --porcelain capitalisation/
                if ($diff) {
                    git commit -m "capitalisation: mise a jour autonome par chantier (0 LLM)"
                    git fetch origin $TargetBranch
                    git merge --no-edit FETCH_HEAD
                    git push origin $TargetBranch
                }
            } finally {
                Pop-Location
            }
        }
    }
} finally {
    Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue
}
Write-Output ("AUTONOMOUS_CAMPAIGN_DONE cycles=" + $cycles.Count + " report=" + $reportFile)