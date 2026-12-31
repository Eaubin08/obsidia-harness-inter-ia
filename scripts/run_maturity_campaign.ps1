param(
    [string]$Root = "C:\Users\User\Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13",
    [int]$MaxSeconds = 0,
    [int]$MaxDiskMb = 256,
    [string]$TargetBranch = "integration/capitalisation-scientifique"
)
$ErrorActionPreference = "Stop"
$py = Join-Path $Root ".venv\Scripts\python.exe"
if (!(Test-Path $py)) { $py = "python" }
$freeMb = [math]::Round((Get-PSDrive -Name ($Root.Substring(0,1))).Free / 1MB, 1)
if ($freeMb -lt $MaxDiskMb) { throw "Espace disque insuffisant: $freeMb Mo < $MaxDiskMb Mo" }

$maxS = if ($MaxSeconds -le 0) { "None" } else { [string]$MaxSeconds }
& $py -B -c "import json, pathlib, sys; sys.path.insert(0, r'$Root'); from obsidia_tooling.harness.maturity_qualification import build_maturity_contract, enqueue_qualification, evaluate_object_maturity, generate_architectural_map_md, run_qualification_queue, summarize_maturity_profiles
r = pathlib.Path(r'$Root')
(r/'116_CONTRAT_MATURITE_MULTIDIMENSIONNEL.json').write_text(json.dumps(build_maturity_contract(), indent=2, ensure_ascii=False), encoding='utf-8')
q = r/'117_FILE_QUALIFICATIONS_PERSISTANTE.json'
enqueue_qualification(q, qual_id='Q-OP01', scope='Harness_Inter_IA', command=[sys.executable, '-m', 'unittest', 'tests.test_operational_01'], cwd=str(r), source_sha256='op01', priority=95)
enqueue_qualification(q, qual_id='Q-OP03-LOT04', scope='P1', command=[sys.executable, '-m', 'unittest', 'tests.test_operational_03'], cwd=str(r), source_sha256='op03', priority=90)
enqueue_qualification(q, qual_id='Q-OP04-TRANSPORT', scope='Harness_Inter_IA', command=[sys.executable, '-m', 'unittest', 'tests.test_operational_04'], cwd=str(r), source_sha256='op04', priority=85)
enqueue_qualification(q, qual_id='Q-BRODY-ACTIVE-DEFERRED', scope='Brody', command=None, cwd=None, source_sha256='brody', priority=10, authority_required=True, authority_granted=False)
enqueue_qualification(q, qual_id='Q-KX108-FROZEN-AUTH', scope='P1', command=None, cwd=None, source_sha256='kx108', priority=10, authority_required=True, authority_granted=False)

max_s = $maxS
res = run_qualification_queue(queue_path=q, registry_path=r/'113_REGISTRE_CAPITALISATION_CHANTIERS.json', max_seconds=max_s, public_preuves_root=r/'vendor/obsidia-preuves-integration', target_branch='$TargetBranch')

profs = [
    evaluate_object_maturity(object_id='harness_operational', scope='Harness_Inter_IA', engine='harness', organ='orchestrator', family='governance', dimension_levels={'patrimoniale': 'QUALIFIE', 'fonctionnelle': 'EXPLOITE_REELLEMENT', 'operationnelle': 'EXPLOITE_REELLEMENT', 'probatoire': 'QUALIFIE'}),
    evaluate_object_maturity(object_id='obsidia_tooling.capitalisation', scope='Obsidia_Tooling', engine='tooling', organ='capitalisation', family='provenance', dimension_levels={'patrimoniale': 'QUALIFIE', 'scientifique': 'QUALIFIE', 'cooperative': 'CONSOMME_FONCTIONNELLEMENT', 'probatoire': 'QUALIFIE'}),
    evaluate_object_maturity(object_id='brody_readonly_audit', scope='Brody', engine='brody', organ='memory', family='cognitive', dimension_levels={'patrimoniale': 'PRESENT', 'probatoire': 'DECLARE'}),
]
summ = summarize_maturity_profiles(profs)
(r/'115_REGISTRE_QUALIFICATIONS_OP07.json').write_text(json.dumps({'run': res, 'maturity_summary': summ, 'profiles': profs}, indent=2, ensure_ascii=False), encoding='utf-8')
(r/'118_CARTOGRAPHIE_ARCHITECTURALE_ET_PREUVES_MANQUANTES.md').write_text(generate_architectural_map_md(summary=summ, missing_obligations=res['blocked_or_missing']), encoding='utf-8')
print(json.dumps({'executed': res['executed'], 'reused': res['reused'], 'failed': res['failed'], 'blocked': len(res['blocked_or_missing']), 'llm_calls': res['llm_calls'], 'published': res['publication']['published']}, ensure_ascii=False))"
