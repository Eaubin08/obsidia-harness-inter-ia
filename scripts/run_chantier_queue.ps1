param(
    [ValidateSet("Harness_Inter_IA","P1","Brody","Obsidure","Education","World_Physique","GPS_Defense_Aviation","Universal_World_Graph","ALL")]
    [string]$Chantier = "Universal_World_Graph",
    [int]$MaxSeconds = 0,
    [int]$MaxDiskMb = 1024,
    [string]$Root = ",
    [string]$TargetBranch = "integration/capitalisation-scientifique",
    [string]$MachineProfile = "",
    [switch]$RebuildQueues
)

if ([string]::IsNullOrWhiteSpace($Root)) {
    $Root = Split-Path -Parent $PSScriptRoot
}
$ErrorActionPreference = "Stop"
$py = Join-Path $Root ".venv\Scripts\python.exe"
if (!(Test-Path $py)) { $py = "python" }
$freeMb = [math]::Round((Get-PSDrive -Name ($Root.Substring(0,1))).Free / 1MB, 1)
if ($freeMb -lt $MaxDiskMb) { throw "Espace disque insuffisant: $freeMb Mo < $MaxDiskMb Mo" }

if ($RebuildQueues) {
    if ($MachineProfile) {
        & $py -B (Join-Path $Root "scripts\build_real_queues.py") --machine-profile $MachineProfile | Out-Null
    } else {
        & $py -B (Join-Path $Root "scripts\build_real_queues.py") | Out-Null
    }
}

$logsDir = Join-Path $Root "logs"
New-Item -ItemType Directory -Force -Path $logsDir | Out-Null
$maxS = if ($MaxSeconds -le 0) { "None" } else { [string]$MaxSeconds }
& $py -B -c "import json, pathlib, sys; sys.path.insert(0, r'$Root')
from obsidia_tooling.harness.maturity_qualification import run_qualification_queue
r = pathlib.Path(r'$Root')
mp = '$MachineProfile'.strip()
qdir = (r / 'queues' / mp) if mp else (r / 'queues')
default_targets = ['Brody','Education','World_Physique','Harness_Inter_IA'] if mp == 'PC_FIXE' else ['Universal_World_Graph','Brody','Obsidure','Education','Harness_Inter_IA','P1']
targets = default_targets if '$Chantier' == 'ALL' else ['$Chantier']
out = {}
for c in targets:
    qp = qdir / f'{c}_queue.json'
    if not qp.exists():
        out[c] = {'error': 'queue_not_found', 'queue_path': str(qp)}
        continue
    res = run_qualification_queue(
        queue_path=qp,
        registry_path=r/'113_REGISTRE_CAPITALISATION_CHANTIERS.json',
        max_seconds=$maxS,
        min_free_disk_mb=$MaxDiskMb,
        public_preuves_root=r/'vendor/obsidia-preuves-integration',
        target_branch='$TargetBranch',
        chantier_id=c,
        shared_proofs_index_path=qdir / 'shared_proofs_index.json',
    )
    out[c] = res
    suffix = f'_{mp}' if mp else ''
    (r/'logs'/f'queue_status_{c}{suffix}.json').write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding='utf-8')
print(json.dumps(out, indent=2, ensure_ascii=False))"