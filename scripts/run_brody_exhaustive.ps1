param(
    [int]$MaxSecondsPerQueue = 300,
    [int]$MaxDiskMb = 1024,
    [string]$Root = ",
    [string]$TargetBranch = "integration/capitalisation-scientifique",
    [switch]$Rebuild,
    [switch]$PushPreuves
)

if ([string]::IsNullOrWhiteSpace($Root)) {
    $Root = Split-Path -Parent $PSScriptRoot
}
$ErrorActionPreference = "Stop"

$env:BRODY_MUTATION = "FALSE"
$env:KX108_MUTATION = "FALSE"
$env:AUTO_REPAIR_ALLOWED = "FALSE"
$env:OTHER_RUNS_INTERRUPTED = "FALSE"
$env:FREEZE = "HOLD"
$env:RELEASE = "HOLD"

$py = Join-Path $Root ".venv\Scripts\python.exe"
if (!(Test-Path $py)) { throw "Interpreteur runtime Harness absent: $py" }
$freeMb = [math]::Round((Get-PSDrive -Name ($Root.Substring(0,1))).Free / 1MB, 1)
if ($freeMb -lt $MaxDiskMb) { throw "Espace disque insuffisant: $freeMb Mo < $MaxDiskMb Mo" }

if ($Rebuild) {
    & $py -B (Join-Path $Root "scripts\build_brody_12_queues.py") | Out-Null
}

$logsDir = Join-Path $Root "logs"
New-Item -ItemType Directory -Force -Path $logsDir | Out-Null

& $py -B -c "import json, pathlib, sys; sys.path.insert(0, r'$Root')
from obsidia_tooling.harness.exhaustive_brody_queues import run_12_exhaustive_queues
r = pathlib.Path(r'$Root')
res = run_12_exhaustive_queues(
    queue_dir=r/'queues'/'PC_FIXE'/'brody_exhaustive',
    registry_path=r/'113_REGISTRE_CAPITALISATION_CHANTIERS.json',
    public_preuves_root=r/'vendor/obsidia-preuves-integration',
    max_seconds_per_queue=$MaxSecondsPerQueue,
    target_branch='$TargetBranch',
)
(r/'logs'/'brody_12_exhaustive_report.json').write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding='utf-8')
print(json.dumps({k: {'executed': v['executed'], 'reused': v['reused'], 'failed': v['failed'], 'blocked': len(v['blocked_or_missing'])} for k, v in res['queues'].items()}, indent=2, ensure_ascii=False))"

if ($PushPreuves) {
    $preuvesDir = Join-Path $Root "vendor\obsidia-preuves-integration"
    Push-Location $preuvesDir
    try {
        git add capitalisation/Brody/
        $diff = git status --porcelain capitalisation/Brody/
        if ($diff) {
            git commit -m "capitalisation(Brody): execution 12 files exhaustives (0 LLM)"
            git fetch origin $TargetBranch
            git merge --no-edit FETCH_HEAD
            git push origin $TargetBranch
        }
    } finally {
        Pop-Location
    }
}
