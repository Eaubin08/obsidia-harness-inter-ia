param(
    [ValidateSet("Harness_Inter_IA","P1","Brody","Obsidure","Education","Universal_World_Graph","ALL")]
    [string]$Chantier = "Harness_Inter_IA",
    [int]$MaxSeconds = 0,
    [int]$MaxDiskMb = 2048,
    [string]$Root = "C:\Users\User\Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13",
    [string]$TargetBranch = "integration/capitalisation-scientifique"
)
$ErrorActionPreference = "Stop"
$py = Join-Path $Root ".venv\Scripts\python.exe"
if (!(Test-Path $py)) { $py = "python" }
$freeMb = [math]::Round((Get-PSDrive -Name ($Root.Substring(0,1))).Free / 1MB, 1)
if ($freeMb -lt $MaxDiskMb) { throw "Espace disque insuffisant: $freeMb Mo < $MaxDiskMb Mo" }

$maxS = if ($MaxSeconds -le 0) { "None" } else { [string]$MaxSeconds }
& $py -B -c "import json, pathlib, sys; sys.path.insert(0, r'$Root')
from obsidia_tooling.harness.maturity_qualification import run_qualification_queue
r = pathlib.Path(r'$Root')
targets = ['Harness_Inter_IA','P1','Brody','Obsidure','Education','Universal_World_Graph'] if '$Chantier' == 'ALL' else ['$Chantier']
out = {}
for c in targets:
    qp = r / 'queues' / f'{c}_queue.json'
    if not qp.exists():
        out[c] = {'error': 'queue_not_found'}
        continue
    out[c] = run_qualification_queue(queue_path=qp, registry_path=r/'113_REGISTRE_CAPITALISATION_CHANTIERS.json', max_seconds=$maxS, public_preuves_root=r/'vendor/obsidia-preuves-integration', target_branch='$TargetBranch')
print(json.dumps(out, indent=2, ensure_ascii=False))"
