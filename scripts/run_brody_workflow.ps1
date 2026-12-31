param(
    [Parameter(Mandatory=$true)]
    [ValidateSet("inventory","qualifications","experiments","ablations","resume","publish")]
    [string]$Action,
    [int]$TotalMaxSeconds = 1800,
    [int]$SliceSeconds = 300,
    [int]$MaxDiskMb = 1024,
    [string]$Root = ",
    [string]$TargetBranch = "integration/capitalisation-scientifique"
)

if ([string]::IsNullOrWhiteSpace($Root)) {
    $Root = Split-Path -Parent $PSScriptRoot
}
$ErrorActionPreference = "Stop"

# Invariants stricts
$env:BRODY_MUTATION = "FALSE"
$env:KX108_MUTATION = "FALSE"
$env:OTHER_RUNS_INTERRUPTED = "FALSE"
$env:AUTO_REPAIR_ALLOWED = "FALSE"
$env:FREEZE = "HOLD"
$env:RELEASE = "HOLD"

$py = Join-Path $Root ".venv\Scripts\python.exe"
if (!(Test-Path $py)) { throw "Interpreteur runtime Harness absent: $py" }

switch ($Action) {
    "inventory" {
        & $py -B (Join-Path $Root "scripts\build_brody_concordance.py")
        & $py -B (Join-Path $Root "scripts\build_brody_deep_heritage.py")
    }
    "qualifications" {
        powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Root "scripts\run_pc_fixe_autonomous.ps1") -BrodyOnly -TotalMaxSeconds $TotalMaxSeconds -SliceSeconds $SliceSeconds -MaxDiskMb $MaxDiskMb
    }
    "experiments" {
        & $py -B -c "import json, pathlib; q=json.loads((pathlib.Path(r'$Root')/'queues'/'PC_FIXE'/'Brody_queue.json').read_text(encoding='utf-8')); exps={k:v['state'] for k,v in q['items'].items() if k.startswith('BRODY-SCI-') or k.startswith('BRODY-CONTRACT-')}; print(json.dumps({'experiments_and_contracts': len(exps), 'items': exps}, indent=2, ensure_ascii=False))"
    }
    "ablations" {
        & $py -B -c "import json, pathlib; s=json.loads((pathlib.Path(r'$Root')/'137_CAPITALISATION_SCIENTIFIQUE_PROFONDE_BRODY.json').read_text(encoding='utf-8')); print(json.dumps(s['ablation_protocol'], indent=2, ensure_ascii=False))"
    }
    "resume" {
        powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Root "scripts\run_pc_fixe_autonomous.ps1") -BrodyOnly -TotalMaxSeconds $TotalMaxSeconds -SliceSeconds $SliceSeconds -MaxDiskMb $MaxDiskMb
    }
    "publish" {
        $preuvesDir = Join-Path $Root "vendor\obsidia-preuves-integration"
        Push-Location $preuvesDir
        try {
            git add capitalisation/Brody/
            $diff = git status --porcelain capitalisation/Brody/
            if ($diff) {
                git commit -m "capitalisation(Brody): mise a jour autonome (0 LLM)"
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
