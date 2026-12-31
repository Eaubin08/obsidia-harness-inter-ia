param(
    [Parameter(Mandatory=$true)]
    [ValidateSet("discover","analyze","collect-scenarios","qualify","status")]
    [string]$Action,
    [int]$MaxSeconds = 3600,
    [int]$MaxDiskMb = 2048,
    [string]$Root = ",
    [string]$TargetBranch = "integration/capitalisation-scientifique"
)

if ([string]::IsNullOrWhiteSpace($Root)) {
    $Root = Split-Path -Parent $PSScriptRoot
}
$ErrorActionPreference = "Stop"

$env:BRODY_MUTATION = "FALSE"
$env:KX108_MUTATION = "FALSE"
$env:OTHER_RUNS_INTERRUPTED = "FALSE"
$env:AUTO_REPAIR_METIER = "FALSE"
$env:RELEASE = "HOLD"

$py = Join-Path $Root ".venv\Scripts\python.exe"
if (!(Test-Path $py)) { throw "Interpreteur runtime Harness absent: $py" }
$freeMb = [math]::Round((Get-PSDrive -Name ($Root.Substring(0,1))).Free / 1MB, 1)
if ($freeMb -lt $MaxDiskMb) { throw "Espace disque insuffisant: $freeMb Mo < $MaxDiskMb Mo" }

switch ($Action) {
    "discover" {
        & $py -B (Join-Path $Root "scripts\build_brody_integral_coverage.py")
    }
    "analyze" {
        & $py -B (Join-Path $Root "scripts\run_analysis_knowledge.py") $Root "PC_FIXE"
        & $py -B (Join-Path $Root "scripts\run_op08_resolution.py") --mode diagnose-deps --root $Root
    }
    "collect-scenarios" {
        & $py -B (Join-Path $Root "scripts\build_brody_integral_coverage.py")
    }
    "qualify" {
        & $py -B -c "import json, pathlib, sys; sys.path.insert(0, r'$Root')
from obsidia_tooling.harness.maturity_qualification import run_qualification_queue
r = pathlib.Path(r'$Root')
qdir = r / 'queues' / 'PC_FIXE' / 'brody_integral'
reg = r / '113_REGISTRE_CAPITALISATION_CHANTIERS.json'
pub = r / 'vendor' / 'obsidia-preuves-integration'
res_merge = run_qualification_queue(queue_path=qdir/'brody_merge_concordance_queue.json', registry_path=reg, max_seconds=min(300, $MaxSeconds), public_preuves_root=pub, target_branch='$TargetBranch', chantier_id='Brody', min_free_disk_mb=$MaxDiskMb)
res_scen = run_qualification_queue(queue_path=qdir/'brody_scenarios_collectable_queue.json', registry_path=reg, max_seconds=$MaxSeconds, public_preuves_root=pub, target_branch='$TargetBranch', chantier_id='Brody', min_free_disk_mb=$MaxDiskMb, shared_proofs_index_path=r/'queues'/'PC_FIXE'/'shared_proofs_index.json')
print(json.dumps({'merge': {'executed': res_merge['executed'], 'reused': res_merge['reused']}, 'scenarios': {'executed': res_scen['executed'], 'reused': res_scen['reused'], 'failed': res_scen['failed'], 'stopped_reason': res_scen['stopped_reason']}}, indent=2, ensure_ascii=False))"
    }
    "status" {
        Get-Content (Join-Path $Root "143_ETAT_EXHAUSTIF_COUVERTURE_BRODY.json") | Select-Object -First 45
    }
}
