param(
    [string]$Root = "C:\Users\User\Desktop\HARNESS_INTER_IA_CANONIQUE_LOT13",
    [string]$TargetBranch = "integration/capitalisation-scientifique"
)
$ErrorActionPreference = "Stop"
$py = Join-Path $Root ".venv\Scripts\python.exe"
if (!(Test-Path $py)) { $py = "python" }
& $py -B -c "import json, pathlib, sys; sys.path.insert(0, r'$Root'); from obsidia_tooling.harness.capitalisation import record_capitalisation_checkpoint, prepare_preuves_publication, verify_contract_coherence
r = pathlib.Path(r'$Root')
coh = verify_contract_coherence(r/'vendor/obsidia-tooling-integration/schemas/CONTRAT_CAPITALISATION_V1.json', r/'vendor/obsidia-preuves-integration/capitalisation/CONTRAT_CAPITALISATION_V1.json')
reg = r / '113_REGISTRE_CAPITALISATION_CHANTIERS.json'
e = record_capitalisation_checkpoint(reg, chantier_id='P1', branch='integration/harness-lots01-14', commit='37269e9dde08153f40900633766cc2f9a2120f56', phase='P08', objective='Capitalisation automatique LOT01-26 et OPERATIONAL-06 (0 LLM)', capabilities_added_or_connected=['capitalisation_engine', 'daily_governance', 'portable_transport'], engines_and_organs=['harness_operational.py', 'obsidia_tooling.harness.capitalisation'], demonstrated_results=[{'name': 'cumulative_prequalification', 'evidence_level': 'QUALIFICATION', 'detail': '142/142 PASS CAMP-LOT13-20261231T052219Z-0fee59'}, {'name': 'daily_cockpit', 'evidence_level': 'REAL_EXPLOITATION', 'detail': '0 LLM calls'}], unmet_objectives=['Freeze effectif', 'Validation physique PC fixe'], failures_and_limits=['12 originaux LOT01 indisponibles', 'Télémétrie fournisseur UNKNOWN', 'RTK grep/ls/wc en échec sur hôte Windows'], remaining_obligations=['OBL-LOT01-12-ORIGINAUX', 'OBL-LOT03-9SUR11', 'OBL-LOT26-FREEZE'], architectural_changes=['Contrat commun capitalisation v1 inscrit dans Tooling et Obsidia Preuves'], metrics={'checks_passed': 142, 'manifest_entries': 2118, 'llm_calls': 0}, attested_relations=[{'producer': 'capitalisation.py', 'consumer': 'obsidia-preuves'}], proof_refs=[{'path': '111_MANIFEST_CUMULATIF_OP06_SHA256.json', 'sha256': 'cumulative_2118', 'evidence_level': 'QUALIFICATION'}])
pub = prepare_preuves_publication(entry=e, public_preuves_root=r/'vendor/obsidia-preuves-integration', target_branch='$TargetBranch')
print(json.dumps({'coherence': coh, 'entry_sha256': e['entry_sha256'], 'publication': pub}, ensure_ascii=False))"
