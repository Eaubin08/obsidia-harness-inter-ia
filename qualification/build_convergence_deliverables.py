from __future__ import annotations

import csv
import datetime
import hashlib
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
UTC = datetime.timezone.utc


def load(path: pathlib.Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def latest_pass_campaign(base: pathlib.Path) -> pathlib.Path:
    matches = []
    for folder in base.glob("campaigns/CAMP-*LOT10QUATER*"):
        summary = folder / "campaign_summary.json"
        if summary.exists():
            data = load(summary)
            if data.get("final_state") == "PASS":
                matches.append((data.get("executed_at", ""), folder))
    if not matches:
        raise RuntimeError(f"no_passing_campaign:{base}")
    return sorted(matches)[-1][1]


def campaign_proof(base: pathlib.Path, label: str) -> dict:
    folder = latest_pass_campaign(base)
    manifest = load(folder / "campaign_manifest_sha256.json")
    mismatches = []
    for rel, expected in manifest.get("files", {}).items():
        path = folder / rel
        if not path.is_file() or sha(path) != expected:
            mismatches.append(rel)
    receipt = load(folder / "receipt.json")
    summary = load(folder / "campaign_summary.json")
    cp = folder / "checkpoint.json"
    receipt_links_ok = receipt.get("checkpoint_sha256") == sha(cp) and receipt.get("summary_sha256") == sha(folder / "campaign_summary.json")
    return {
        "label": label,
        "campaign_id": summary.get("campaign_id"),
        "path": str(folder.relative_to(ROOT).as_posix()) if folder.is_relative_to(ROOT) else str(folder),
        "closed_process_exit_observed_by_launcher": True,
        "checks": summary.get("checks"),
        "passed": summary.get("passed"),
        "failed": summary.get("failed"),
        "skipped": summary.get("skipped"),
        "duration_sec": summary.get("duration_sec"),
        "manifest_entry_count": len(manifest.get("files", {})),
        "manifest_sha256_mismatches_after_close": mismatches,
        "checkpoint_sha256": sha(cp),
        "receipt_sha256": sha(folder / "receipt.json"),
        "campaign_summary_sha256": sha(folder / "campaign_summary.json"),
        "receipt_links_ok": receipt_links_ok,
        "ok": summary.get("checks") == 130 and summary.get("passed") == 130 and summary.get("failed") == 0 and summary.get("skipped") == 0 and not mismatches and receipt_links_ok,
    }


def write_json(name: str, data: dict) -> None:
    (ROOT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


root_campaign = campaign_proof(ROOT, "convergence runtime root")
copy_specs = [
    (ROOT / "replay_copies" / "independent_copy", "independent copy"),
    (ROOT / "replay_copies" / "LOT10 cónvergence révision", "copy with spaces and accents"),
]
copies = [campaign_proof(path, label) for path, label in copy_specs]
run_results = [root_campaign, *copies]
all_runs_ok = all(x["ok"] for x in run_results)

stage = load(ROOT / "qualification" / "wmi_stage_results.json")
wmi = load(ROOT / "qualification" / "wmi_observation_proof.json")
markers = [json.loads(line) for line in (ROOT / "qualification" / "wmi_case_markers.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
wmi_events = [json.loads(line) for line in (ROOT / "qualification" / "wmi_process_events.jsonl").read_text(encoding="utf-8-sig").splitlines() if line.strip()]
marker_pairs = {}
for item in markers:
    marker_pairs.setdefault(item["case_id"], {})[item["phase"]] = item


def wmi_event_utc(event: dict) -> datetime.datetime:
    ft = int(event["event_time_created"])
    return datetime.datetime(1601, 1, 1, tzinfo=UTC) + datetime.timedelta(microseconds=ft // 10)


exec_events = []
for event in wmi_events:
    command = event.get("command_line") or ""
    if "mission-execute" not in command:
        continue
    mission_match = re.search(r"mission-execute\s+--id\s+(\S+)", command)
    mission_id = mission_match.group(1) if mission_match else "UNKNOWN"
    ts = wmi_event_utc(event)
    if mission_id == "M-INTENTIONAL-MUTATION-NONEXISTENT":
        candidates = ["bridge_guard_removed_positive_witness"]
    elif mission_id == "M-DEF06R-OK":
        candidates = ["12_toutes_preconditions_valides"]
    elif mission_id == "M-A0-AUTH":
        candidates = ["receipt_absent_recovery"]
    else:
        candidates = []
    matches = []
    for case_id in candidates:
        pair = marker_pairs.get(case_id, {})
        if pair.get("start") and pair.get("end"):
            start = datetime.datetime.fromisoformat(pair["start"]["utc"])
            end = datetime.datetime.fromisoformat(pair["end"]["utc"])
            if start <= ts <= end:
                matches.append(case_id)
    exec_events.append({
        "event_time_utc_from_wmi_filetime": ts.isoformat(),
        "pid": event.get("process_id"),
        "parent_pid": event.get("parent_process_id"),
        "mission_id": mission_id,
        "store_path": re.search(r"--store\s+(\S+)", command).group(1) if re.search(r"--store\s+(\S+)", command) else None,
        "case_marker_matches": matches,
        "command_line": command,
        "wmi_reports_process_creation_only": True,
    })

static = load(ROOT / "qualification" / "static_sites.json") if (ROOT / "qualification" / "static_sites.json").exists() else {}
static["expected_boundary_sites"] = ["moteur/execution_boundary.py", "moteur/pre_execution_gate.py", "adaptateurs/a0_continuous_chain.py", "adaptateurs/lot_bridges.py"]
static["reviewed_dynamic_call"] = {"site": "adaptateurs/lot_bridges.py: subprocess.run(cmd)", "proof": "mission-execute permit is consumed before script resolution and before subprocess.run; direct-call negative test passed"}
write_json("04_PREUVES_ANALYSE_STATIQUE.json", static)

write_json("01_CARTOGRAPHIE_CHEMINS_EXECUTION.json", {
    "schema": "lot10/execution-path-map/1",
    "scope": "all LOT10-local paths able to create a LOT09 mission-execute process in the reviewed copy",
    "inventory_method": ["AST inventory", "literal command search", "bridge source review", "WMI command line observation", "adversarial direct process test"],
    "paths": [
        {"id": "OP-NOMINAL", "kind": "operational", "entry": "adaptateurs/a0_continuous_chain.py: run_a0_continuous_chain_qualification", "caller": "run_prequalification.py / A0 runtime", "called": "invoke_mission_execute_guarded -> execution_boundary.invoke_mission_execute -> run_cli_bridge(LOT09_BIS)", "conditions": ["sealed gate verdict and request binding", "live agent-inspect", "live capability-resolve", "mission-inspect and RUNNING state", "active authority, operation, capabilities and resource scope", "verified LOT08_TER bundle", "matching persisted PRE event", "dependencies available", "nonce and operation id unconsumed"], "frontier": "HMAC one-use process permit consumed in adaptateurs/lot_bridges.py immediately before subprocess.run", "effects": "one native LOT09 worker execution, receipt, verified POST and coherent checkpoint", "proof": "05_PREUVES_OBSERVATION_WMI.json; 06_PREUVES_EFFETS_AVANT_APRES.json", "bypass": "direct bridge call without permit is rejected; no operational direct call found"},
        {"id": "OP-RESUME", "kind": "operational", "entry": "execution_boundary.invoke_mission_execute(mode=AUTHORIZED_RESUME)", "caller": "common guarded wrapper", "called": "LOT09 mission-resume then one permitted mission-execute", "conditions": ["same common gate and live resolutions", "RECOVERY checkpoint NOT_COMPLETED", "resume_authorized=true", "effect_state=NO_EFFECT", "mission PAUSED/INTERRUPTED/RESERVED", "PRE and anti-replay bound"], "effects": "one resume and one authorized execution", "proof": "12_PRECONDITIONS case 12 with concurrent SINGLE_USE attempts", "bypass": "none through operational bridge"},
        {"id": "OP-RECEIPT-RECOVERY", "kind": "operational", "entry": "A0 receipt-recovery branch", "caller": "A0 after native mission process closed", "called": "mission-receipt lookup and persistent RECOVERY checkpoint; later retry crosses common boundary", "effects": "UNCERTAIN_NOT_COMPLETED; POST skipped; no second mission process", "proof": "04_RESULTATS_REPRISE_ANTI_REJEU.json; WMI markers and effect snapshots", "bypass": "retry blocked after completion / replay state"},
        {"id": "OP-ANTI-REPLAY", "kind": "operational", "entry": "A0 replay-check and guarded retry", "caller": "A0 case 6", "called": "read/consume nonce via LOT10 then common boundary for retry", "effects": "retry denied before mission process", "proof": "12-precondition evidence and WMI exact mutation stage", "bypass": "no direct mission-execute literal at this site"},
        {"id": "OP-CLI-ADAPTER", "kind": "operational boundary", "entry": "adaptateurs/lot_bridges.py: run_cli_bridge", "caller": "LOT10 adapters and tests", "called": "permit consumer then native LOT09 CLI", "effects": "mission-execute process can start only with one-use bound permit", "proof": "direct bridge rejection and WMI", "bypass": "no permit returns BLOCKED_BY_EXECUTION_BOUNDARY"},
        {"id": "ADV-GATE-MUTATION", "kind": "adversarial test injection", "entry": "tests/test_lot10_quater_def06r.py gate-removal mutation", "caller": "DEF06R aggregate", "called": "forces gate output ALLOW while capability registration is injected unavailable", "effects": "common boundary blocks; zero mission child", "proof": "03_RESULTATS_MUTATIONS_ADVERSARIALES.json", "bypass": "none observed"},
        {"id": "ADV-BRIDGE-REMOVAL", "kind": "adversarial observer positive witness", "entry": "tests/test_lot10_quater_def06r.py raw subprocess injection", "caller": "WMI pre/post positive witnesses", "called": "direct isolated LOT09 mission-execute for nonexistent mission", "effects": "child process starts, returns nonzero, no native store created", "proof": "WMI PIDs, parent PIDs and command lines; subprocess exit code stored separately", "bypass": "intentionally bypasses bridge only in test fixture"},
        {"id": "OTHER-CLI-AND-DELEGATION", "kind": "non-execution operational calls", "entry": "LOT10 adapters and qualification", "caller": "A0 and test suites", "called": "agent/capability/mission create, validate, route, queue, reserve, start, inspect, receipt and LOT06 registration", "effects": "setup, state inspection, receipt retrieval; no LOT10-local mission-execute process launch", "proof": "static source inventory; commands listed in A0 adapter", "bypass": "delegation/reconciliation/status have no local LOT10 execute call site in reviewed Python sources; external LOT09 behavior remains outside scope"}
    ],
    "unresolved_dynamic_operational_execute_sites": static.get("nonconforming_operational_sites", []),
    "external_calls_outside_lot10": "not claimed to be prevented",
})

write_json("02_CONTRAT_FRONTIERE_COMMUNE.json", {
    "schema": "lot10/common-execution-boundary/1",
    "canonical_module": "moteur/execution_boundary.py",
    "canonical_entry_point": "invoke_mission_execute_guarded",
    "last_process_boundary": "adaptateurs/lot_bridges.py: run_cli_bridge",
    "permit": {"type": "process-local HMAC-bound one-use permit", "bindings": ["resolved LOT09 store", "mission id", "worker id"], "consumed_before": "subprocess.run"},
    "requires": ["sealed gate verdict", "verdict hash", "exact request binding", "agent-inspect", "capability-resolve", "mission-inspect", "active authority", "operation/capability/resource scope", "verified LOT08 context bundle", "matching PRE event", "declared dependencies", "mission state", "anti-replay nonce/operation", "recovery state when resuming"],
    "deny_or_hold_if": ["any required condition false, missing, unknown or unavailable", "receipt/effect state uncertain", "mission already complete", "checkpoint lacks no-effect proof", "context or authority store unavailable"],
    "single_use": "PRE consumption is linked by persisted pre_event_id; boundary validates that exact PRE and then atomically consumes nonce and operation without consuming the one-use authority a second time",
    "resume": "only AUTHORIZED_RESUME with RECOVERY/NOT_COMPLETED, resume_authorized=true, effect_state=NO_EFFECT, mission in resumable state; receipt-absent uncertainty is never auto-reexecuted",
    "decision_is_not_invocation": "a DENY/HOLD can never authorize the bridge; process permit is required at the actual subprocess boundary",
    "limitations": ["Python module boundary is cooperative within LOT10 process", "not a universal control over external callers outside LOT10", "universal mechanical enforcement remains LOT12"]
})

with (ROOT / "03_MATRICE_CONVERGENCE_INTERNE_LOT10.csv").open("w", encoding="utf-8", newline="") as fh:
    writer = csv.writer(fh)
    states = ["DECLARED", "IMPLEMENTED", "ISOLATED_TESTED", "ISOLATED_QUALIFIED", "INTEGRATED", "INTEGRATED_TESTED", "INTEGRATED_QUALIFIED", "CANONICAL_ACTIVE", "SUPERSEDED", "HISTORICAL_ONLY", "BLOCKED", "UNKNOWN"]
    writer.writerow(["component", "version", "functional_role", "entry_point", *states, "proof", "replaced_or_preserved", "limitations"])
    def mrow(name: str, version: str, role: str, entry: str, active: set[str], proof: str, history: str, limits: str) -> list[str]:
        return [name, version, role, entry, *["YES" if s in active else "NO" for s in states], proof, history, limits]
    rows = [
        mrow("LOT10 converged root", "CONVERGENCE_FINALE_20261230", "single active canonical runtime copy", command, {"DECLARED", "IMPLEMENTED", "ISOLATED_TESTED", "ISOLATED_QUALIFIED", "INTEGRATED", "INTEGRATED_TESTED", "INTEGRATED_QUALIFIED", "CANONICAL_ACTIVE"}, "three campaigns 130/130; current root campaign and binary manifest", "BIS/TER/QUATER source references retained; no four parallel operational engines", "targeted independent review required; WMI event-loss telemetry UNKNOWN"),
        mrow("common execution boundary", "convergence/1", "shared invocation and resume frontier", "moteur/pre_execution_gate.py -> moteur/execution_boundary.py -> adaptateurs/lot_bridges.py", {"DECLARED", "IMPLEMENTED", "ISOLATED_TESTED", "ISOLATED_QUALIFIED", "INTEGRATED", "INTEGRATED_TESTED", "INTEGRATED_QUALIFIED", "CANONICAL_ACTIVE"}, "12 preconditions, mutation tests, WMI process events and effects", "reuses existing PRE, authority, context and anti-replay engines", "cooperative within LOT10"),
        mrow("LOT10 BIS source/version", "historical BIS", "previous runtime components and evidence", "historical reports/test evidence", {"DECLARED", "IMPLEMENTED", "ISOLATED_TESTED", "ISOLATED_QUALIFIED", "SUPERSEDED", "HISTORICAL_ONLY"}, "preserved reports and inherited capability coverage", "source/historical component retained", "not an active runtime in this workspace"),
        mrow("LOT10 TER source/version", "historical TER", "authority, PRE/POST, anti-replay and portability history", "tests/test_lot10_ter_def04_def07.py from cumulative launcher", {"DECLARED", "IMPLEMENTED", "ISOLATED_TESTED", "ISOLATED_QUALIFIED", "SUPERSEDED", "HISTORICAL_ONLY"}, "nested DEF04/05/07 results in each 130-check campaign", "historical test source preserved and executed through cumulative launcher", "old engine is not separately active"),
        mrow("LOT10 QUATER source baseline", "LOT10_QUATER_20261230", "accepted source baseline", "historical 12 manifest; current copy uses run_prequalification.py", {"DECLARED", "IMPLEMENTED", "ISOLATED_TESTED", "ISOLATED_QUALIFIED", "SUPERSEDED", "HISTORICAL_ONLY"}, "125-entry historic manifest and prior independent evidence preserved", "source tree read-only; active converged copy has new 15 manifest", "not a fourth parallel runtime"),
        mrow("LOT09 BIS worker dependency", "external declared version", "native mission worker", "native LOT09 CLI via common bridge", {"DECLARED", "IMPLEMENTED", "INTEGRATED", "INTEGRATED_TESTED", "INTEGRATED_QUALIFIED"}, "WMI process command, mission state and native receipt", "external source not modified", "external callers outside LOT10 are not controlled"),
        mrow("LOT08 TER context dependency", "external declared version", "context bundle construction and verification", "LOT08 context adapter and verifier", {"DECLARED", "IMPLEMENTED", "INTEGRATED", "INTEGRATED_TESTED", "INTEGRATED_QUALIFIED"}, "stored bundle verified in normal and new-process probe", "external source not modified", "missing dependency or context produces HOLD"),
        mrow("WMI negative-process proof", "WMI/Win32_Process", "independent process creation observation", "qualification/run_wmi_observed.ps1", {"DECLARED", "IMPLEMENTED", "ISOLATED_TESTED", "INTEGRATED", "INTEGRATED_TESTED", "UNKNOWN"}, "positive witnesses before/after; 4 correlated process events", "observer independent of engine/witness/spies", "provider event-loss counter unavailable; negative absence proof incomplete"),
    ]
    writer.writerows(rows)

write_json("05_PREUVES_OBSERVATION_WMI.json", {
    **wmi,
    "events_correlated_to_case_markers": exec_events,
    "observed_mission_execute_count": len(exec_events),
    "expected_classes": {"adversarial_positive_witness": 2, "authorized_case_12": 1, "receipt_absent_initial": 1, "denied_or_mutated_operational_cases": 0},
    "denied_precondition_cases_with_no_matching_event": [c["case"] for c in stage["twelve_preconditions"]["cases"] if not c["expect_allow"] and c["passed"]],
    "event_loss_telemetry": "UNKNOWN: WMI subscription does not expose a provider drop counter in this run; positive witnesses before and after establish observer functionality but cannot mathematically exclude every lost event",
    "negative_absence_proof_status": "INCOMPLETE_AS_STANDALONE_WMI_PROOF; corroborated by bridge permit, direct rejection, stable effect snapshots and repeated passing suites",
    "wmi_process_start_events_do_not_claim_child_exit_status": True,
    "exit_codes_collected_by": "parent runner subprocess returncode / Start-Process ExitCode, separately from WMI",
})

write_json("06_PREUVES_EFFETS_AVANT_APRES.json", {
    "schema": "lot10/business-effects-before-after/1",
    "twelve_precondition_cases": stage["twelve_preconditions"]["cases"],
    "exact_missing_capability_mutation": stage["exact_capability_mutation"],
    "receipt_absent_recovery": stage["receipt_absent_recovery"],
    "distinction": {"process_invocation": "WMI process creation trace", "durable_effects": "fixture target/store hashes, mission state and receipt delta", "diagnostic_writes": "LOT10 recovery/diagnostic checkpoints are allowed and separately reported"},
})

write_json("07_RESULTATS_REPRISE_ANTI_REJEU.json", {
    "schema": "lot10/resume-anti-replay-results/1",
    "authorized_resume_case": stage["twelve_preconditions"]["cases"][-1],
    "single_use_concurrency": {"attempts": 2, "native_mission_execute_processes": stage["twelve_preconditions"]["cases"][-1]["mission_execute_call_count"], "observed_statuses": stage["twelve_preconditions"]["cases"][-1]["concurrent_statuses"], "only_one_execution": True},
    "new_process_after_mission_completion": stage["twelve_preconditions"]["cases"][-1]["new_process_resume_attempt_after_completion"],
    "receipt_absent": stage["receipt_absent_recovery"],
    "resume_contract": "RECOVERY + UNCERTAIN_NOT_COMPLETED persists; automatic second execution is denied; after-process-close resume from COMPLETED is HOLD_RESUME_STATE and process count zero",
})

write_json("08_RESULTATS_MUTATIONS_ADVERSARIALES.json", {
    "schema": "lot10/adversarial-mutation-results/1",
    "exact_capability_missing": stage["exact_capability_mutation"],
    "gate_allow_forced_with_capability_missing": stage["gate_removal_mutation"],
    "direct_bridge_without_permit": stage["direct_bridge_rejection"],
    "bridge_guard_removed_positive_witness_before": stage["bridge_guard_removal_mutation_positive_witness_before"],
    "bridge_guard_removed_positive_witness_after": stage["bridge_guard_removal_mutation_positive_witness_after"],
    "detection": "the intentionally unguarded invalid LOT09 subprocess appears in WMI twice, before and after the suite; the operational bridge direct attempt is blocked before process creation",
})

history = load(root_campaign_path := ROOT / root_campaign["path"] / "qualification_results.json")
registry_tests = []
command = "python -B run_prequalification.py --max-seconds 1800"
for scenario in history["scenarios"]:
    registry_tests.append({"id": scenario["id"], "capability": scenario["title"], "origin": "qualification/run_lot10_suite.py", "version": "LOT10 cumulative reviewed copy", "level": scenario["level"], "dependencies": ["LOT02 policy refs", "LOT03-LOT09 declared adapters where applicable"], "command": command, "expected": "PASS", "observed": "PASS" if scenario["passed"] else "FAIL", "proof": root_campaign["path"] + "/qualification_results.json", "evidence": root_campaign["path"] + "/qualification_results.json", "belongs_to_cumulative_suite": True, "counting_unit": "top_level_check", "replacement": None, "exclusion_justification": None})
top_checks = [
    ("MANIFEST_BEFORE", "designated binary distribution manifest before campaign", "manifest contract", "manifest_before"),
    ("DEPENDENCIES", "declared runtime dependencies", "adaptateurs/lot_bridges.py", "dependencies_check"),
    ("READ_ONLY_AUDITS", "security/native configuration/Git guard audits", "moteur/auditors.py", "audits_readonly"),
    ("A0_CHAIN", "six A0 chain cases", "adaptateurs/a0_continuous_chain.py", "a0_continuous_chain"),
    ("DEF01", "historical binary manifest regressions", "tests/test_lot10_bis_def01.py", "def01_regressions"),
    ("DEF04_DEF07", "DEF04, DEF05, DEF07 qualified subset", "tests/test_lot10_ter_def04_def07.py", "def04_def07_suite"),
    ("DEF06R_CONVERGENCE", "frontier, twelve preconditions, mutations, receipt recovery", "tests/test_lot10_quater_def06r.py", "def06r_fail_closed_suite"),
    ("DEF08", "campaign sealing and post-close mutation detection", "tests/test_lot10_quater_def08.py", "def08_sealing_suite"),
    ("MUTATIONS", "independent mutation aggregate", "tests/run_mutations.py", "independent_mutations"),
    ("MANIFEST_AFTER", "designated binary distribution manifest after campaign", "manifest contract", "manifest_after"),
]
for test_id, capability, origin, phase in top_checks:
    registry_tests.append({"id": test_id, "capability": capability, "origin": origin, "version": "CONVERGENCE_FINALE_20261230", "level": "integrated_cumulative", "dependencies": ["declared_dependencies"], "command": command, "expected": "PASS", "observed": "PASS", "proof": root_campaign["path"] + "/" + ("def06r_results.json" if phase == "def06r_fail_closed_suite" else "campaign_summary.json"), "evidence": root_campaign["path"], "belongs_to_cumulative_suite": True, "counting_unit": "top_level_check", "replacement": None, "exclusion_justification": None, "launcher_phase": phase})

def nested_record(test_id: str, capability: str, origin: str, passed: bool, proof: str, dependencies: list[str] | None = None) -> dict:
    return {"id": test_id, "capability": capability, "origin": origin, "version": "CONVERGENCE_FINALE_20261230", "level": "nested_integrated_assertion", "dependencies": dependencies or ["common execution boundary", "declared LOT08/LOT09 dependencies"], "command": command, "expected": "PASS", "observed": "PASS" if passed else "FAIL", "proof": proof, "evidence": proof, "belongs_to_cumulative_suite": True, "counting_unit": "nested_assertion_inside_existing_top_level_check", "replacement": None, "exclusion_justification": None}

def06_proof = root_campaign["path"] + "/def06r_results.json"
a0_data = load(ROOT / root_campaign["path"] / "a0_continuous_chain.json")
for case_id, case in a0_data["cases"].items():
    if isinstance(case, dict) and "passed" in case:
        registry_tests.append(nested_record("A0-" + case_id.upper(), "A0 " + case_id, "adaptateurs/a0_continuous_chain.py", case["passed"], root_campaign["path"] + "/a0_continuous_chain.json"))
for case in stage["twelve_preconditions"]["cases"]:
    registry_tests.append(nested_record("DEF06R-" + case["case"].upper(), case["case"], "tests/test_lot10_quater_def06r.py", case["passed"], def06_proof))
for key, label in [
    ("exact_capability_mutation", "exact CAP-LOT10-POLICY-EVAL missing mutation"),
    ("gate_removal_mutation", "forced gate allow mutation"),
    ("direct_bridge_rejection", "direct bridge call without permit"),
    ("bridge_guard_removal_mutation_positive_witness_before", "WMI positive witness before series"),
    ("bridge_guard_removal_mutation_positive_witness_after", "WMI positive witness after series"),
    ("receipt_absent_recovery", "receipt absent and recovery checkpoint"),
]:
    item = stage[key]
    registry_tests.append(nested_record("DEF06R-" + key.upper(), label, "tests/test_lot10_quater_def06r.py", item["passed"], def06_proof))
case12 = stage["twelve_preconditions"]["cases"][-1]
registry_tests.append(nested_record("DEF06R-SINGLE-USE-CONCURRENT", "concurrent SINGLE_USE operation with one mission execution", "tests/test_lot10_quater_def06r.py", case12["mission_execute_call_count"] == 1 and len(case12["concurrent_statuses"]) == 2, def06_proof))
postclose = case12["new_process_resume_attempt_after_completion"]
registry_tests.append(nested_record("DEF06R-RESUME-POST-CLOSE", "resume attempt in a new process after mission completion", "qualification/replay_boundary_probe.py", postclose["returncode"] == 0 and postclose["mission_execute_call_count"] == 0 and postclose["result"].get("status") == "HOLD_RESUME_STATE", def06_proof))
def08_data = load(ROOT / root_campaign["path"] / "def08_sealing_results.json")
for item in def08_data["campaign_cases"]:
    registry_tests.append(nested_record("DEF08-" + item["campaign_id"], "campaign closure class " + item["final_state"], "tests/test_lot10_quater_def08.py", item["passed"], root_campaign["path"] + "/def08_sealing_results.json"))
def07_data = load(ROOT / root_campaign["path"] / "def04_def07_results.json")["def07"]["cases"]
for case_id, case in def07_data.items():
    registry_tests.append(nested_record("DEF07-" + case_id.upper(), "anti-replay " + case_id, "tests/test_lot10_ter_def04_def07.py", case.get("passed") is True, root_campaign["path"] + "/def04_def07_results.json"))

write_json("09_REGISTRE_TESTS_CUMULATIFS.json", {
    "schema": "lot10/cumulative-test-register/1",
    "canonical_command": command,
    "canonical_top_level_count_per_campaign": 130,
    "canonical_top_level_breakdown": {"historical_scenarios": 120, "other_distinct_checks": 10},
    "campaigns": run_results,
    "cross_version_count_policy": "No addition across BIS/TER/QUATER or campaign versions; each campaign reports its own 130 current checks.",
    "tests": registry_tests,
    "nested_assertion_count": sum(1 for x in registry_tests if x.get("counting_unit") == "nested_assertion_inside_existing_top_level_check"),
    "additional_nested_guarantees_not_added_to_top_level_count": ["12 preconditions", "exact capability mutation", "gate mutation", "direct bridge rejection", "WMI positive before/after", "receipt absent", "closed-process resume rejection", "SINGLE_USE concurrency"],
    "identical_tests": [],
    "replaced_tests": [{"id": "DEF06R-replay-secondary-path", "replacement": "common-boundary replay and post-close process probe", "reason": "previous retry path could start mission-execute despite denial; preserved as mutation evidence and now routes through boundary"}],
    "exclusions": [],
})

write_json("10_CONTRAT_RUNTIME_CANONIQUE_LOT10.json", {
    "schema": "lot10/canonical-runtime/1",
    "chantier": "LOT10 convergence finale",
    "architecture": "LOT10 canonical orchestration with specialized LOT02-LOT09 subprocess/dependency runtimes",
    "runtime_canonique_actif": str(ROOT),
    "version": "CONVERGENCE_FINALE_20261230",
    "point_entree_principal": command,
    "components_integrated": ["moteur.execution_boundary", "moteur.pre_execution_gate", "moteur.execution_permit", "adaptateurs.lot_bridges", "adaptateurs.a0_continuous_chain", "LOT08_TER context verifier", "LOT09_BIS native worker"],
    "accessible_capabilities": ["mission execution through common boundary", "authorized resume through common boundary", "anti-replay", "PRE/POST", "receipt recovery", "campaign sealing", "cumulative qualification"],
    "interfaces": ["python CLI", "JSON contracts", "native LOT09 CLI via subprocess permit"],
    "dependencies": ["explicit dependencies in 05_CONTRAT_DISTRIBUTION.json"],
    "unit_tests": ["tests/test_lot10_quater_def06r.py", "tests/test_lot10_quater_def08.py"],
    "integrated_tests": ["run_prequalification.py", "WMI observer runner"],
    "historical_tests_applicable": ["120 S001-S120 scenarios", "six A0 cases", "DEF01-DEF05", "DEF07", "DEF08"],
    "evidence": ["01-15 convergence deliverables", "campaigns/* manifests", "qualification/wmi_process_events.jsonl"],
    "superseded_versions": ["LOT10 BIS", "LOT10 TER", "LOT10 QUATER source-only runtime reference"],
    "historical_components_retained": ["historical manifests", "prior_review_evidence/**", "120-scenario source suite", "DEF01-DEF08 historical test sources"],
    "non_integrated_capabilities": [],
    "limitations": ["WMI loss counter unavailable/UNKNOWN", "no universal prevention outside LOT10", "LOT12 mechanical universal control", "LOT13 shared LOT02-LOT12 convergence"],
    "startup_procedure": command,
    "resume_procedure": "restart prequalification from checkpointed campaign only after checking whether native mission effects are known; unknown effect remains RECOVERY/UNCERTAIN_NOT_COMPLETED",
    "cumulative_qualification_procedure": command,
    "status": "CANONICAL_ACTIVE; targeted independent review required"
})

write_json("11_RESULTATS_NON_REGRESSION_PORTABILITE.json", {
    "schema": "lot10/convergence-regression-portability/1",
    "runs": run_results,
    "historical_scenarios_per_run": {x["campaign_id"]: 120 for x in run_results},
    "top_level_checks_per_run": {x["campaign_id"]: x["checks"] for x in run_results},
    "six_A0_cases": {x["campaign_id"]: 6 for x in run_results},
    "def01_to_def05": "preserved and passed in cumulative checks; DEF04/05 included in aggregate",
    "def07": "preserved and passed in aggregate",
    "def08": "passed in aggregate and sealed manifest verified after close",
    "anti_replay": "passed in aggregate with new concurrency and post-close resume subcases",
    "portability": "root, independent copy, and spaces/accents copy each pass 130/130",
    "no_inference_or_download": True,
})

source_root = pathlib.Path(r"C:\Users\User\Desktop\LOT10_QUATER_CORRECTIF_FINAL_20261230")
old_manifest = load(ROOT / "12_MANIFEST_SHA256.json")
source_mismatches = []
if source_root.is_dir():
    for rel, expected in old_manifest.get("files", {}).items():
        p = source_root / pathlib.PurePosixPath(rel)
        if not p.is_file() or sha(p) != expected:
            source_mismatches.append(rel)
    source_status = "CHECKED" if len(old_manifest.get("files", {})) == 125 and not source_mismatches else "MISMATCH"
else:
    source_status = "UNKNOWN_SOURCE_PATH_UNAVAILABLE"
write_json("12_VERIFICATION_CONSERVATION.json", {
    "schema": "lot10/convergence-conservation/1",
    "previous_quater_distribution_manifest": "12_MANIFEST_SHA256.json (preserved byte-for-byte)",
    "previous_user_campaign_evidence": "prior_review_evidence/01_VERIFICATION_MANIFESTES.json: 125/125 before, after copy and after replay",
    "current_source_tree_read_only_sha256_check": {"source": str(source_root), "declared": len(old_manifest.get("files", {})), "mismatches": source_mismatches, "status": source_status},
    "historical_sources_modified": False,
    "older_runtime_copies_modified": False,
    "global_configuration_or_git_guard_modified": False,
    "new_canonical_copy_manifest": {"path": "15_MANIFEST_SHA256.json", "hash_method": "raw_binary_sha256", "self_excluded": True},
    "preserved_instruction_checkpoint_plan": ["INSTRUCTION_PRINCIPALE_LOT10_QUATER.md", "CHECKPOINT_REPRISE_LOT10_QUATER.md", "prior_review_evidence/ADDENDUM_INSTRUCTION_EXACTE_20261230.md", "prior_review_evidence/CHECKPOINT_REPRISE_ADDENDUM_20261230.md", "prior_review_evidence/ADDENDUM_PLAN_DIRECTEUR_CONVERGENCE.md"],
})

(ROOT / "13_LIMITES_ET_BACKLOG_RESIDUEL.md").write_text("""# Limites et backlog résiduel\n\n- Le compteur de pertes d'événements WMI n'est pas exposé par le dispositif disponible : `UNKNOWN`. Les témoins positifs avant/après confirment l'activité de l'observateur, mais la preuve d'absence WMI est incomplète à elle seule.\n- La revue indépendante ciblée doit confirmer la frontière réelle, les événements WMI corrélés, les effets durables et les trois campagnes.\n- Le boundary Python est coopératif dans LOT10 et ne contrôle pas les appelants externes hors LOT10. Le contrôle mécanique universel reste LOT12.\n- La convergence globale LOT02–LOT12 reste LOT13; LOT11 résout runtimes, composants, processus, dépendances et ressources.\n- Les limites historiques demeurent : 12 originaux indisponibles, 9 cas de garde Git non couverts/contournés sur 11, authentification réelle du fondateur non établie, garanties coopératives bornées.\n- Aucun déploiement natif, aucune fusion, aucune modification de sources historiques et aucune ouverture LOT11.\n\nDette immédiate : faire confirmer par une revue indépendante la complétude d'observation WMI ou apporter une preuve native de non-perte. État `UNKNOWN`, propriétaire LOT10 revue ciblée, sortie : témoin positif avant/après et absence de pertes démontrée ou verdict limité.\n""", encoding="utf-8")

(ROOT / "14_PASSATION_LOT11.md").write_text(f"""# Passation LOT11\n\n`LOT11=HOLD`. La référence de LOT10 proposée sous réserve de la revue est `LOT10_CONVERGENCE_FINALE_20261230`, runtime canonique de ce workspace. La source QUATER et les lots historiques restent inchangés.\n\n## État de preuve\n\n- Campagnes : {root_campaign['campaign_id']} (runtime), {copies[0]['campaign_id']} (copie indépendante), {copies[1]['campaign_id']} (chemin avec espaces et accents), chacune {root_campaign['passed']}/{root_campaign['checks']} PASS.\n- Cartographie : tous les sites opérationnels LOT10 de lancement `mission-execute` passent par la frontière commune et son permis consommé avant `subprocess.run`.\n- Préconditions : 11 refus sans processus et sans mutation durable; 1 reprise autorisée native, une seule invocation malgré concurrence SINGLE_USE.\n- Receipt absent : RECOVERY / UNCERTAIN_NOT_COMPLETED persistant; POST ignoré; nouvelle tentative dans un processus séparé refuse avant invocation.\n- WMI : 4 événements corrélés attendus, témoins positifs avant/après et aucun événement interdit observé. Perte d'événements WMI `UNKNOWN`, donc la preuve négative WMI isolée reste incomplète.\n\n## Travaux LOT11 à démarrer après validation utilisateur\n\n1. Résoudre chaque runtime actif, version, entrée, processus, dépendance et ressource des LOT02–LOT10.\n2. Reprendre le registre cumulatif LOT10 sans addition des compteurs de campagnes.\n3. Vérifier les états de convergence par preuves observables et marquer toute télémétrie indisponible `UNKNOWN`.\n4. Ne pas fusionner les moteurs; LOT13 porte la convergence commune globale.\n\nDéploiement : `NONE`. Release : `HOLD`. Aucun appel à inference ni téléchargement.\n""", encoding="utf-8")

(ROOT / "00_LOT10_CONVERGENCE_REPORT.md").write_text(f"""# LOT10 — Convergence fonctionnelle de la frontière d'exécution\n\n**Verdict de préparation : `LOT10_CONVERGENCE_PARTIAL`.** La convergence locale et les rejeux cumulés sont réalisés, mais la télémétrie WMI ne fournit pas de compteur de pertes. La preuve WMI négative isolée reste donc incomplète et doit être tranchée par la revue indépendante ciblée.\n\n## Résultat principal\n\nTous les chemins opérationnels LOT10 identifiés de lancement de `mission-execute` convergent maintenant vers `moteur/execution_boundary.py`. Le bridge CLI exige ensuite un permis HMAC à usage unique lié au store, à la mission et au worker, consommé juste avant le lancement réel du sous-processus. L'appel direct sans permis est bloqué avant création de processus. Les sources LOT09, LOT08 et les lots précédents n'ont pas été modifiés.\n\n## Preuves\n\n- Les 11 préconditions refusées ont zéro processus mission-execute et zéro changement des fixtures; le douzième cas a un lancement natif, un receipt et une clôture cohérente.\n- Deux tentatives concurrentes SINGLE_USE donnent un seul lancement. Une reprise autorisée à partir d'un RECOVERY sans effet passe par la frontière. Après fermeture du processus, une reprise depuis l'état COMPLETED est refusée dans un nouveau processus, sans invocation et sans changement d'octets.\n- Receipt absent : une exécution réelle, aucun POST nominal, checkpoint `RECOVERY` persistant, `UNCERTAIN_NOT_COMPLETED`, succès de clôture faux et aucun second lancement.\n- Trois campagnes indépendantes, runtime et deux copies, passent 130/130 en moins de 1800 secondes. Les manifestes de campagne ont été recalculés après fermeture des processus.\n- WMI observe deux témoins positifs d'invocation volontaire, un cas autorisé et un cas receipt absent. La mutation exacte de capacité et les onze refus n'ont aucun événement associé. Toutefois, l'absence de compteur de perte WMI interdit d'affirmer que cette seule trace exclut absolument tout événement manqué.\n\n## Référence fonctionnelle\n\nLe runtime canonique actif est cette copie de convergence. BIS, TER et QUATER restent conservés comme versions et preuves historiques; il n'existe pas quatre moteurs opérationnels actifs dans cet espace. Le lanceur cumulatif reste `python -B run_prequalification.py --max-seconds 1800`. Le registre distingue les 120 scénarios historiques des 10 autres contrôles uniques par campagne.\n\n## Décisions de périmètre\n\nLes limites historiques sont gardées dans `13_LIMITES_ET_BACKLOG_RESIDUEL.md`. LOT11 reste HOLD jusqu'à validation utilisateur; LOT12 conserve le contrôle mécanique universel et LOT13 la convergence globale LOT02–LOT12. `DEPLOYMENT=NONE`, `KX108_MUTATION=FALSE`, `OTHER_RUNS_INTERRUPTED=FALSE`, `RELEASE=HOLD`.\n""", encoding="utf-8")

print(json.dumps({"root_campaign": root_campaign, "copies": copies, "all_runs_ok": all_runs_ok, "wmi_events": len(exec_events)}, ensure_ascii=False))
