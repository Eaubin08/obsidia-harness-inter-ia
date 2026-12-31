"""HARNESS OPERATIONAL-02 — campagne autonome déterministe (0 appel d'inférence IA).

Commande :
  python -B harness_campaign.py run --duration-seconds 1800 --max-disk-mb 256
  python -B harness_campaign.py run --resume <dossier_campagne>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import obsidia_tooling as ot

from adaptateurs.inter_ia_adapters import SUPPORTED_PROVIDERS, prepare_inter_ia_context_packet, write_lab_context_file
from moteur import ext_tools_bridge as bridge
from moteur.campaign_ledger import atomic_write_json, run_timed_campaign
from moteur.campaign_sealing import seal_campaign_directory
from moteur.cli_probe import probe_cli
from moteur.consumption_probe import ConsumptionProbe
from moteur.lot11_resources import declare_machine, probe_machine_resources, release_resources, reserve_resources
from moteur.lot12_obligations import evaluate_closure_completeness
from moteur.lot14_io_optimizer import optimize_io
from moteur.lot15_graphify import build_patrimonial_graph
from moteur.lot16_superpowers import verify_completion_evidence, verify_tdd_cycle
from moteur.lot17_ponytail import evaluate_yagni_complexity, find_existing_capability, verify_behavior_preserved
from moteur.lot18_floorplan import build_architecture_floorplan
from moteur.lot19_cli_anything import execute_typed_cli
from moteur.lot21_coordination import (
    complete_and_handoff_task,
    dispatch_coordinated_task,
    register_environment_agent,
    resume_coordinated_tasks,
)
from moteur.lot22_quota_router import select_execution_tier
from moteur.lot23_machine_sync import build_safe_sync_manifest
from moteur.lot25_monitoring import evaluate_mission_health, record_heartbeat
from moteur.lot26_global_freeze import build_freeze_decision_dossier
from moteur.push_guard import ZERO_SHA, evaluate_ref_update, run_lab_guard_qualification
from moteur.storage import canonical_hash, load_store, utc_now

PY = sys.executable
_SAMPLE: dict[str, Any] = {}


def real_output() -> str:
    """Sortie réelle d'une commande de qualification (mise en cache pour le processus)."""
    if "txt" not in _SAMPLE:
        p = subprocess.run([PY, "-B", "-m", "unittest", "tests.test_lot17_ponytail", "-v"], cwd=str(ROOT), capture_output=True, text=True, timeout=120)
        _SAMPLE["txt"] = (p.stdout + p.stderr)
        _SAMPLE["rc"] = p.returncode
    return _SAMPLE["txt"]


# ----------------------------------------------------------------------------- missions
def m_inventory(ctx: dict[str, Any]) -> dict[str, Any]:
    snap = ot.build_runtime_snapshot(root=ROOT, runtime_roots=("moteur",))
    base_count = len(snap["by_sha"])
    sc = ctx["scratch"] / "inv"
    shutil.copytree(ROOT / "moteur", sc / "moteur", ignore=shutil.ignore_patterns("__pycache__"))
    s1 = ot.build_runtime_snapshot(root=sc, runtime_roots=("moteur",))
    (sc / "moteur" / "zz_new.py").write_text(f"X = {ctx['cycle']}\n", encoding="utf-8")
    p = sc / "moteur" / "storage.py"
    p.write_text(p.read_text(encoding="utf-8") + f"\n# change {ctx['cycle']}\n", encoding="utf-8")
    s2 = ot.build_runtime_snapshot(root=sc, runtime_roots=("moteur",))
    added = len(set(s2["by_sha"]) - set(s1["by_sha"]))
    removed = len(set(s1["by_sha"]) - set(s2["by_sha"]))
    return {"ok": base_count > 20 and added == 2 and removed == 1, "unique_shas": base_count, "added": added, "removed": removed}


def m_graph(ctx: dict[str, Any]) -> dict[str, Any]:
    g = build_patrimonial_graph(root=ROOT, source_rel="moteur", runtime_roots=("moteur",))
    fp = build_architecture_floorplan(ROOT, include_dirs=("moteur", "adaptateurs"))
    return {"ok": g["node_count"] > 10 and g["llm_calls"] == 0 and fp["component_count"] > 20 and fp["attested_functional_relations"] == [],
            "graph_nodes": g["node_count"], "graph_edges": g["edge_count"], "components": fp["component_count"],
            "candidate_relations_not_attested": g["metrics"]["candidate_edges_count"]}


def m_reuse(ctx: dict[str, Any]) -> dict[str, Any]:
    reg = [{"name": p.stem, "owner": "harness.moteur", "tags": ["moteur"]} for p in sorted((ROOT / "moteur").glob("*.py"))]
    reg += [{"name": p.stem, "owner": "obsidia_tooling.harness", "tags": ["tooling"]} for p in sorted((ROOT / "vendor" / "obsidia-tooling-integration" / "obsidia_tooling" / "harness").glob("*.py"))]
    hit = find_existing_capability("quota router", registry=reg)
    hit2 = find_existing_capability("campaign sealing", registry=reg)
    miss = find_existing_capability("zzqx unknownthing", registry=reg)
    return {"ok": hit["reuse_found"] and "quota_router" in hit["matches"][0]["name"] and hit2["reuse_found"] and not miss["reuse_found"], "registry_size": len(reg)}


def m_io(ctx: dict[str, Any]) -> dict[str, Any]:
    raw = real_output()
    failing = "Traceback (most recent call last):\n  File \"x.py\", line 1\nAssertionError: boom\nFAILED (failures=1)\n" + "noise line\n" * 200
    per_mode: dict[str, Any] = {}
    ok = True
    for label, text, rc in (("pass_output", raw, 0), ("failing_output", failing, 1)):
        for mode in ("B", "C", "D", "E", "F"):
            r = optimize_io(raw_text=text, returncode=rc, mode=mode)
            keep_err = ("AssertionError" in r["output_text"]) if label == "failing_output" and mode != "E" else True
            ok = ok and r["preservation"]["preserved"] and keep_err
            per_mode[f"{label}:{mode}"] = {"applied": r["mode_applied"], "bytes_read": r["metrics"]["bytes_read"],
                                           "bytes_transmitted": r["metrics"]["bytes_transmitted_to_llm"], "preserved": r["preservation"]["preserved"]}
    return {"ok": ok, "modes": per_mode, "rtk_applied_C_or_D": any(v["applied"] in ("C", "D") for v in per_mode.values())}


def m_resources(ctx: dict[str, Any]) -> dict[str, Any]:
    st = ctx["scratch"] / "res.json"
    declare_machine(st, workspace_root=ctx["scratch"])
    kw = dict(chantier_id="CH-R", agent_id="a0", cpu_slots=1, ram_mb=64.0)
    a = reserve_resources(st, mission_id="R1", **kw)
    b = reserve_resources(st, mission_id="R2", **kw)
    c = reserve_resources(st, mission_id="R3", **kw)
    d = reserve_resources(st, mission_id="R1", **kw)
    release_resources(st, reservation_id="RES-R1")
    e = reserve_resources(st, mission_id="R3", **kw)
    return {"ok": a["ok"] and b["ok"] and (not c["ok"]) and c["reason"] == "chantier_concurrency_limit_reached" and (not d["ok"]) and d["reason"] == "mission_already_reserved" and e["ok"]}


_WORKER = '''
import json, pathlib, sys, time
d = pathlib.Path(sys.argv[1]); mode = sys.argv[2]
eff = d / "effects"; eff.mkdir(exist_ok=True)
st = d / "state.json"
done = json.loads(st.read_text())["done"] if st.exists() else []
for i in range(3):
    if i in done:
        continue
    marker = eff / f"step{i}.txt"
    if marker.exists():           # effet déjà produit avant l'interruption : réconcilier, ne pas rejouer
        done.append(i); st.write_text(json.dumps({"done": done})); continue
    with (d / "exec.log").open("a") as fh:
        fh.write(f"step{i}\\n")
    marker.write_text(f"effect {i}")
    if mode == "slow" and i == 1:
        time.sleep(60)            # fenêtre d'interruption : effet produit, état non enregistré
    done.append(i); st.write_text(json.dumps({"done": done}))
'''


def m_kill_resume(ctx: dict[str, Any]) -> dict[str, Any]:
    d = ctx["scratch"] / "kr"
    d.mkdir()
    w = d / "worker.py"
    w.write_text(_WORKER, encoding="utf-8")
    p = subprocess.Popen([PY, str(w), str(d), "slow"])
    deadline = time.time() + 20
    while time.time() < deadline and not (d / "effects" / "step1.txt").exists():
        time.sleep(0.05)
    killed_mid = p.poll() is None
    p.kill()
    p.wait()
    r = subprocess.run([PY, str(w), str(d), "fast"], timeout=30)
    log = (d / "exec.log").read_text().split()
    state = json.loads((d / "state.json").read_text())
    return {"ok": killed_mid and r.returncode == 0 and sorted(log) == ["step0", "step1", "step2"] and state["done"] == [0, 1, 2] and len(list((d / "effects").iterdir())) == 3,
            "exec_log": log, "killed_while_running": killed_mid}


def m_authority(ctx: dict[str, Any]) -> dict[str, Any]:
    marker = ctx["scratch"] / "effect.txt"
    code = f"open(r'{marker}', 'w').write('x')"
    den = execute_typed_cli(capability_id="t.deny", command=[PY, "-c", code], authority_decision="DENY")
    hold = execute_typed_cli(capability_id="t.hold", command=[PY, "-c", code], authority_decision="HOLD")
    no_effect = not marker.exists()
    allow = execute_typed_cli(capability_id="t.allow", command=[PY, "-c", code], authority_decision="ALLOW")
    cloud_unknown = select_execution_tier(deterministic_available=False, native_specialized_available=False, local_model_available=False, remaining_quota_pct=None)
    cloud_reserve = select_execution_tier(deterministic_available=False, native_specialized_available=False, local_model_available=False, remaining_quota_pct=5.0)
    push = evaluate_ref_update(local_ref="refs/heads/a", local_sha="a" * 40, remote_ref="refs/heads/main", remote_sha="b" * 40, fast_forward=True)
    return {"ok": (not den["executed"]) and (not hold["executed"]) and no_effect and allow["executed"] and marker.exists()
            and (not cloud_unknown["allowed"]) and (not cloud_reserve["allowed"]) and push["decision"] == "DENY",
            "deny_invocations": 0, "no_effect_when_denied": no_effect}


def m_obligations(ctx: dict[str, Any]) -> dict[str, Any]:
    store = {"obligations": {
        "O1": {"state": "QUALIFIE", "source_accessible": True, "object_kind": "contract"},
        "O2": {"state": "MANQUANT", "source_accessible": False, "object_kind": "contract"}}}
    refused = evaluate_closure_completeness(store)
    store["obligations"]["O2"] = {"state": "QUALIFIE", "source_accessible": True, "object_kind": "contract"}
    allowed = evaluate_closure_completeness(store)
    return {"ok": (not refused["closure_allowed"]) and refused["blocker_count"] == 1 and allowed["closure_allowed"]}


def m_tdd(ctx: dict[str, Any]) -> dict[str, Any]:
    d = ctx["scratch"] / "tdd"
    d.mkdir()
    (d / "calc.py").write_text("def add(a, b):\n    return a - b\n", encoding="utf-8")
    (d / "test_calc.py").write_text("import unittest\nfrom calc import add\nclass T(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(add(2, 3), 5)\nif __name__ == '__main__':\n    unittest.main()\n", encoding="utf-8")
    red = subprocess.run([PY, "-B", "test_calc.py"], cwd=str(d), capture_output=True, text=True)
    (d / "calc.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    green = subprocess.run([PY, "-B", "test_calc.py"], cwd=str(d), capture_output=True, text=True)
    v = verify_tdd_cycle(red_exit_code=red.returncode, green_exit_code=green.returncode, red_command="test_calc.py", green_command="test_calc.py",
                         red_observed_output=red.stderr + red.stdout, green_observed_output=green.stderr + green.stdout)
    neg = verify_tdd_cycle(red_exit_code=green.returncode, green_exit_code=green.returncode, red_command="x", green_command="x",
                           red_observed_output="ok", green_observed_output="ok")
    comp = verify_completion_evidence(command="test_calc.py", exit_code=green.returncode, passed_count=1, failed_count=0)
    return {"ok": v["passed"] and v["evidence_mode"] == "OBSERVED_EXECUTION" and (not neg["passed"]) and comp["passed"], "red_rc": red.returncode, "green_rc": green.returncode}


def m_behavior(ctx: dict[str, Any]) -> dict[str, Any]:
    orig = "def f(n):\n    t = 0\n    for i in range(n + 1):\n        t += i\n    return t\n"
    simp = "def f(n):\n    return n * (n + 1) // 2\n"
    bad = "def f(n):\n    return n * n // 2\n"
    def run(src: str) -> list[int]:
        ns: dict[str, Any] = {}
        exec(compile(src, "<m>", "exec"), ns)
        return [ns["f"](k) for k in range(0, 30)]
    good = verify_behavior_preserved(before_outputs=run(orig), after_outputs=run(simp))
    regress = verify_behavior_preserved(before_outputs=run(orig), after_outputs=run(bad))
    safe = evaluate_yagni_complexity(simp, behavior_preserved=good["preserved"])
    unsafe = evaluate_yagni_complexity(bad, behavior_preserved=regress["preserved"])
    return {"ok": good["preserved"] and (not regress["preserved"]) and safe["simplification_safe"] and (not unsafe["simplification_safe"])}


def m_coord(ctx: dict[str, Any]) -> dict[str, Any]:
    st = ctx["scratch"] / "coord.json"
    register_environment_agent(st, agent_id="a1", environment="agy", family="A0", session_id="S1", machine_id="M", workspace_scope="ws-1")
    register_environment_agent(st, agent_id="a2", environment="codex", family="A0", session_id="S2", machine_id="M", workspace_scope="ws-2")
    cross = dispatch_coordinated_task(st, task_id="T1", agent_id="a1", mission_id="X", workspace_scope="ws-2", context_digest="d")
    ok1 = dispatch_coordinated_task(st, task_id="T1", agent_id="a1", mission_id="X", workspace_scope="ws-1", context_digest="d")
    dup = dispatch_coordinated_task(st, task_id="T1", agent_id="a1", mission_id="X", workspace_scope="ws-1", context_digest="d")
    ok2 = dispatch_coordinated_task(st, task_id="T2", agent_id="a2", mission_id="Y", workspace_scope="ws-2", context_digest="d")
    running = len(resume_coordinated_tasks(st))
    complete_and_handoff_task(st, task_id="T1", output_artifact={"r": 1})
    return {"ok": (not cross["dispatched"]) and cross["reason"] == "workspace_isolation_mismatch" and ok1["dispatched"] and (not dup["dispatched"])
            and ok2["dispatched"] and running == 2 and len(resume_coordinated_tasks(st)) == 1}


def m_monitor(ctx: dict[str, Any]) -> dict[str, Any]:
    st = ctx["scratch"] / "mon.json"
    child = subprocess.Popen([PY, "-c", "import time; time.sleep(30)"])
    record_heartbeat(st, mission_id="live", state="RUNNING", progress_pct=10.0, pid_alive=(child.poll() is None))
    alive = evaluate_mission_health(st, mission_id="live")["health"]
    stale = evaluate_mission_health(st, mission_id="live", stale_after_seconds=5.0, now_epoch=time.time() + 600)["health"]
    child.kill()
    child.wait()
    record_heartbeat(st, mission_id="dead", state="RUNNING", progress_pct=10.0, pid_alive=(child.poll() is None))
    stopped = evaluate_mission_health(st, mission_id="dead")["health"]
    unknown = evaluate_mission_health(st, mission_id="never")["health"]
    return {"ok": alive == "ALIVE" and stale == "STALE_SIGNAL_UNCONFIRMED" and stopped == "CONFIRMED_STOPPED" and unknown == "UNKNOWN",
            "note": "STALE simulé par now_epoch explicite ; CONFIRMED_STOPPED observé sur processus réellement tué"}


def _make_junction(link: pathlib.Path, target: pathlib.Path) -> bool:
    if os.name == "nt":
        return subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True).returncode == 0
    try:
        os.symlink(target, link)
        return True
    except OSError:
        return False


def m_sync(ctx: dict[str, Any]) -> dict[str, Any]:
    d = ctx["scratch"] / "sync"
    (d / "target").mkdir(parents=True)
    (d / "ok.json").write_text("{}", encoding="utf-8")
    (d / "secret_token.json").write_text('{"k":"v"}', encoding="utf-8")
    made = _make_junction(d / "evil.json", d / "target")
    m = build_safe_sync_manifest(d)
    return {"ok": made and "ok.json" in m["entries"] and "secret_token.json" in m["excluded_sensitive"]
            and "evil.json" in m["blocked_links_and_junctions"] and "evil.json" not in m["entries"], "junction_created": made}


def m_git_guard(ctx: dict[str, Any]) -> dict[str, Any]:
    r = run_lab_guard_qualification(ctx["scratch"] / "guard")
    return {"ok": r["ok"], "denied": f"{r['denied_cases_passed']}/{r['denied_cases_total']}", "allowed": f"{r['allowed_cases_passed']}/{r['allowed_cases_total']}",
            "control_ok": r["control_without_hook_force_push_succeeds"], "uncovered_no_verify_bypass": r["UNCOVERED_BYPASS_no_verify"]["push_succeeded"]}


def m_floorplan_ext(ctx: dict[str, Any]) -> dict[str, Any]:
    cc = bridge.copy_code_tree(ctx["scratch"] / "fp")
    own = len(list((cc / "moteur").glob("*.py")))
    r = bridge.floorplan_external(cc)
    return {"ok": r["ok"] and r["python_files_reported"] == own, "external_python_files": r["python_files_reported"], "own_count": own}


def m_graphify_ext(ctx: dict[str, Any]) -> dict[str, Any]:
    cc = bridge.copy_code_tree(ctx["scratch"] / "gf")
    own = len(list((cc / "moteur").glob("*.py")))
    r = bridge.graphify_external(cc / "moteur")
    return {"ok": r["ok"] and r.get("files") == own, "files": r.get("files"), "own_count": own, "nodes": r.get("nodes"), "edges": r.get("edges"), "communities": r.get("communities")}


def m_rtk_ext(ctx: dict[str, Any]) -> dict[str, Any]:
    r = bridge.rtk_external(ctx["scratch"] / "rtk")
    return {"ok": r["ok"], "core_ok": r["core_commands_ok"], "proxy_failed": r["native_proxy_commands_failed"]}


def m_ponytail_ext(ctx: dict[str, Any]) -> dict[str, Any]:
    r = bridge.ponytail_external()
    return {"ok": r["ok"] and (r["pass"] or 0) > 0 and r["fail"] == 0, "tests": r["tests"], "pass": r["pass"]}


def m_cli_anything(ctx: dict[str, Any]) -> dict[str, Any]:
    r = bridge.cli_anything_external(full_tests=False)
    return {"ok": r["ok"], "registry_total": r["registry_consumed_by_lot19"]["total_available"], "authority_granted": r["registry_consumed_by_lot19"]["authority_granted_any"]}


def m_telemetry(ctx: dict[str, Any]) -> dict[str, Any]:
    probes = {"agy": probe_cli(["agy"]), "claude_code": probe_cli(["claude"]), "codex": probe_cli(["codex"])}
    res = probe_machine_resources(ROOT)
    return {"ok": True, "clis": {k: {"detected": v["detected"], "rc": v.get("returncode"), "version": v.get("version_output", "")[:60]} for k, v in probes.items()},
            "provider_quota_tokens": "UNKNOWN", "host_resources_keys": sorted(res)[:6]}


def m_adapters(ctx: dict[str, Any]) -> dict[str, Any]:
    raw = real_output()
    io = optimize_io(raw_text=raw, returncode=0, mode="B")
    names = {"agy": ["agy"], "claude_code": ["claude"], "codex": ["codex"]}
    out: dict[str, Any] = {}
    ok = True
    for prov in SUPPORTED_PROVIDERS:
        v = probe_cli(names[prov])
        pkt = prepare_inter_ia_context_packet(provider=prov, mission_id=f"M-{ctx['cycle']}", objective="exploitation campagne OP02", raw_diagnostic=raw)
        w = write_lab_context_file(prov, ctx["scratch"] / "adapters" / prov, pkt, io["output_text"])
        try:
            write_lab_context_file(prov, ctx["scratch"] / ".claude" / prov, pkt, "x")
            blocked_global = False
        except PermissionError:
            blocked_global = True
        ok = ok and pkt["llm_calls"] == 0 and blocked_global and pathlib.Path(w["path"]).exists()
        out[prov] = {"cli_detected": v["detected"], "version_rc": v.get("returncode"), "context_file": pathlib.Path(w["path"]).name,
                     "context_bytes": w["bytes"], "global_write_blocked": blocked_global, "inference_invoked": False}
    return {"ok": ok, "providers": out}


MISSIONS = [
    ("inventory_incremental", m_inventory), ("dependency_graph", m_graph), ("capability_reuse", m_reuse), ("io_optimization", m_io),
    ("resource_contention", m_resources), ("kill_resume_no_double_effect", m_kill_resume), ("authority_denials", m_authority),
    ("obligation_gating", m_obligations), ("tdd_observed", m_tdd), ("behavior_preservation", m_behavior), ("coordination_isolation", m_coord),
    ("monitoring_process_identity", m_monitor), ("sync_boundaries_junction", m_sync), ("git_push_guard_lab", m_git_guard),
    ("floorplan_external", m_floorplan_ext), ("graphify_external", m_graphify_ext), ("rtk_external", m_rtk_ext),
    ("ponytail_external", m_ponytail_ext), ("cli_anything_registry", m_cli_anything), ("telemetry_probe", m_telemetry), ("adapters_exploitation", m_adapters),
]


# ----------------------------------------------------------------------------- phase 0 et mesures
def _write_once(path: pathlib.Path, builder) -> Any:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    obj = builder()
    atomic_write_json(path, obj)
    return obj


def phase0(camp_dir: pathlib.Path, scratch: pathlib.Path) -> dict[str, Any]:
    def ext() -> dict[str, Any]:
        cc = bridge.copy_code_tree(scratch / "p0")
        return {
            "schema": "operational-02/ext-tools-phase0/1",
            "rtk": bridge.rtk_external(scratch / "p0rtk"),
            "floorplan": bridge.floorplan_external(cc),
            "graphify": bridge.graphify_external(cc / "moteur"),
            "ponytail_full": bridge.ponytail_external(["tests/correctness.test.js", "tests/behavior.test.js"]),
            "superpowers_inventory": bridge.superpowers_inventory(),
            "superpowers_node_tests": bridge.superpowers_node_tests(),
            "cli_anything": bridge.cli_anything_external(full_tests=True),
            "commits": {n: bridge.git_commit(bridge.LAB / n) for n in ("superpowers", "ponytail", "floorplan", "cli-anything")},
        }
    scratch.mkdir(parents=True, exist_ok=True)
    e = _write_once(camp_dir / "phase0_ext_tools.json", ext)
    g = _write_once(camp_dir / "phase0_lab_git_guard.json", lambda: run_lab_guard_qualification(scratch / "p0guard"))
    t = _write_once(camp_dir / "phase0_telemetry.json", lambda: {
        "schema": "operational-02/telemetry/1",
        "clis": {"agy": probe_cli(["agy"]), "claude_code": probe_cli(["claude"]), "codex": probe_cli(["codex"])},
        "provider_quota_tokens_credits": "UNKNOWN",
        "reason": "aucune source de télémétrie fournisseur lisible sans inférence ni lecture de secrets ; non inventée",
        "router_policy": {"unknown_telemetry_cloud_allowed": select_execution_tier(deterministic_available=False, native_specialized_available=False, local_model_available=False, remaining_quota_pct=None)["allowed"]},
    })
    shutil.rmtree(scratch, ignore_errors=True)
    return {"ext": e, "guard": g, "telemetry": t}


def residual_register(p0: dict[str, Any]) -> dict[str, Any]:
    ext, guard = p0["ext"], p0["guard"]
    up = ext["cli_anything"]["upstream_tests"]
    obl = {
        "OBL-LOT01-12-ORIGINAUX": {"state": "MANQUANT", "source_accessible": False, "object_kind": "contract",
                                   "note": "Aucun registre local n'identifie les 12 originaux (seul le nombre est consigné). Liste/chemins à fournir par le fondateur ; aucune source inventée."},
        "OBL-LOT03-LAB-GUARD": {"state": "QUALIFIE" if guard["ok"] else "ATTENDU", "source_accessible": True, "object_kind": "contract",
                                "note": f"hook pre-push qualifié en dépôt isolé : refus {guard['denied_cases_passed']}/{guard['denied_cases_total']}, autorisations {guard['allowed_cases_passed']}/{guard['allowed_cases_total']}, témoin sans hook OK"},
        "OBL-LOT03-9SUR11-CAS-ORIGINAUX": {"state": "DIFFERE", "source_accessible": False, "object_kind": "contract",
                                           "note": "La liste des 11 cas d'origine du garde Git n'est pas disponible localement ; correspondance 1:1 non établie."},
        "OBL-LOT03-NOVERIFY-BYPASS": {"state": "DIFFERE", "source_accessible": True, "object_kind": "contract",
                                      "note": "git push --no-verify contourne un hook local ; contrôle côté serveur/protection de branche requis (hors périmètre autorisé)."},
        "OBL-LOT03-HOOKS-GLOBAUX": {"state": "DIFFERE", "source_accessible": True, "object_kind": "contract", "note": "DEPLOYMENT=NONE : aucun hook global déployé."},
        "OBL-LOT07BIS-FAIL-CLOSED-UNKNOWN": {"state": "QUALIFIE", "source_accessible": True, "object_kind": "contract",
                                             "note": "Télémétrie inconnue => cloud refusé par défaut (lot22) ; quotas non inventés."},
        "OBL-LOT07BIS-TELEMETRIE-FOURNISSEUR": {"state": "MANQUANT", "source_accessible": False, "object_kind": "contract",
                                                "note": "Quotas/tokens/crédits fournisseur non observables sans inférence : UNKNOWN."},
        "OBL-LOT19-ECHECS-AMONT-CLASSES": {"state": "QUALIFIE", "source_accessible": True, "object_kind": "contract",
                                           "note": f"{up['failed']}/{up['tests']} échecs amont conservés et classés {up['categories']} ; adaptateur natif LOT10 qualifié séparément"},
        "OBL-LOT26-FREEZE": {"state": "DIFFERE", "source_accessible": True, "object_kind": "contract", "note": "Freeze effectif soumis à l'autorité du fondateur."},
        "OBL-EXT-OUTILS-4-NIVEAUX": {"state": "QUALIFIE" if all([ext["rtk"]["ok"], ext["floorplan"]["ok"], ext["graphify"]["ok"], ext["ponytail_full"]["ok"], ext["superpowers_inventory"]["ok"]]) else "ATTENDU",
                                     "source_accessible": True, "object_kind": "contract", "note": "installés / reproduits / exécutés / consommés : voir matrice"},
    }
    closure = evaluate_closure_completeness({"obligations": {k: {kk: vv for kk, vv in v.items() if kk != "note"} for k, v in obl.items()}})
    resolved = sum(1 for v in obl.values() if v["state"] in ("QUALIFIE", "EXCLU_JUSTIFIE"))
    return {"schema": "operational-02/residual-obligations/1", "obligations": obl, "resolved": resolved, "open_or_deferred": len(obl) - resolved,
            "closure_allowed": closure["closure_allowed"], "closure_blockers": closure["blocker_count"]}


def measures(camp_dir: pathlib.Path, state: dict[str, Any], probe_report: dict[str, Any], coord: pathlib.Path) -> dict[str, Any]:
    entries = [json.loads(l) for l in (camp_dir / "ledger.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    by: dict[str, dict[str, int]] = {}
    for e in entries:
        b = by.setdefault(e["mission"], {"runs": 0, "ok": 0})
        b["runs"] += 1
        b["ok"] += 1 if e["ok"] else 0
    econ: dict[str, dict[str, int]] = {}
    for e in entries:
        if e["mission"] == "io_optimization":
            for k, v in e["details"].get("modes", {}).items():
                a = econ.setdefault(k, {"bytes_read": 0, "bytes_transmitted": 0})
                a["bytes_read"] += v["bytes_read"]
                a["bytes_transmitted"] += v["bytes_transmitted"]
    for a in econ.values():
        a["reduction_pct"] = round(100.0 * (1 - a["bytes_transmitted"] / a["bytes_read"]), 2) if a["bytes_read"] else 0.0
    tasks = load_store(coord).get("tasks", {})
    return {
        "schema": "operational-02/measures/1",
        "missions_by_type": by,
        "operations_delegated_to_a0_agent_completed": sum(1 for t in tasks.values() if t.get("status") == "COMPLETED"),
        "operations_delegated_total": len(tasks),
        "llm_calls_observable": 0,
        "llm_calls_note": "Aucune mission n'invoque d'API d'inférence ; les CLI fournisseur ne sont lancées qu'avec --version. Télémétrie fournisseur : UNKNOWN.",
        "human_interventions_during_campaign": 0,
        "context_economy_by_mode": econ,
        "context_economy_note": "Octets de sortie de commandes réelles transmis vs lus ; aucune économie de crédits fournisseur déclarée (UNKNOWN).",
        "durable_effects": {"ledger_lines": len(entries), "campaign_dir_bytes_peak": state["disk_peak_bytes"], "interruptions_detected": state["interruptions"], "process_runs": state["runs"]},
        "elapsed_active_s": round(state["elapsed_active_s"], 1),
        "missions_total": state["missions_run"], "missions_failed": state["failed"],
        "modules_with_calls": len(probe_report["module_call_counts"]),
    }


def tool_matrix(p0: dict[str, Any], probe_report: dict[str, Any], by: dict[str, dict[str, int]]) -> dict[str, Any]:
    def consumed(mission: str) -> dict[str, Any]:
        b = by.get(mission, {"runs": 0, "ok": 0})
        return {"consumed_runs": b["runs"], "consumed_ok": b["ok"], "level": "CONSUMED_BY_RUNTIME_MISSION" if b["ok"] > 0 else "NOT_CONSUMED"}
    e = p0["ext"]
    io_rtk = any(m for m in ["io_optimization"] if by.get(m, {}).get("ok"))
    return {
        "schema": "operational-02/external-tools-4-levels/1",
        "levels": ["1_installed", "2_native_reproduced", "3_external_executed", "4_consumed_by_runtime"],
        "RTK": {"1_installed": {"version": e["rtk"]["version"], "path": "vendor/rtk/rtk.exe", "license": "Apache-2.0"},
                "2_native_reproduced": "moteur/lot14_io_optimizer.py mode B (sélection native)",
                "3_external_executed": {"core_ok": e["rtk"]["core_commands_ok"], "proxy_failed": e["rtk"]["native_proxy_commands_failed"]},
                "4_consumed_by_runtime": {**consumed("io_optimization"), "via": "optimize_io modes C/D -> rtk pipe (mode_applied observé dans le grand livre)"}, "rtk_ext": consumed("rtk_external")},
        "Graphify": {"1_installed": {"package": "graphifyy 0.9.139", "license": "Apache-2.0", "env": "vendor/ext_tools_lab/graphify_venv"},
                     "2_native_reproduced": "moteur/lot15_graphify.py (graphe patrimonial typé, relations candidates non attestées)",
                     "3_external_executed": e["graphify"], "4_consumed_by_runtime": {**consumed("graphify_external"), "via": "réconciliation du nombre de fichiers externe vs moteur propre"}},
        "Superpowers": {"1_installed": {"version": "7.1.0", "commit": e["commits"]["superpowers"], "license": "MIT"},
                        "2_native_reproduced": "moteur/lot16_superpowers.py (portes TDD/débogage/vérification/plan/worktree)",
                        "3_external_executed": {"skills_inventory_reconciled_15_of_15": e["superpowers_inventory"]["ok"], "node_tests": e["superpowers_node_tests"]["status"],
                                                "note": "SKILL.md est du guidage pour LLM : aucun runtime autonome exécutable sans harnais LLM"},
                        "4_consumed_by_runtime": {**consumed("tdd_observed"), "via": "portes natives exécutées sur cycle RED/GREEN réel"}},
        "Ponytail": {"1_installed": {"version": "5.4.0", "commit": e["commits"]["ponytail"], "license": "MIT"},
                     "2_native_reproduced": "moteur/lot17_ponytail.py (YAGNI AST, réutilisation, sonde comportementale)",
                     "3_external_executed": e["ponytail_full"], "4_consumed_by_runtime": {**consumed("behavior_preservation"), "ext_runs": consumed("ponytail_external")}},
        "Floorplan": {"1_installed": {"commit": e["commits"]["floorplan"], "license": "MIT"},
                      "2_native_reproduced": "moteur/lot18_floorplan.py (carte structurelle + hygiène)",
                      "3_external_executed": e["floorplan"], "4_consumed_by_runtime": {**consumed("floorplan_external"), "via": "réconciliation du nombre de fichiers Python"}},
        "CLI-Anything": {"1_installed": {"commit": e["commits"]["cli-anything"], "license": "Apache-2.0", "cli": "cli-hub (venv isolé)"},
                         "2_native_reproduced": "moteur/lot19_cli_anything.py (découverte typée + exécution sous autorité LOT10)",
                         "3_external_executed": {"cli_hub_help_rc": e["cli_anything"]["cli_hub_help"]["returncode"], "upstream_tests": {k: e["cli_anything"]["upstream_tests"][k] for k in ("tests", "passed", "failed", "categories")}},
                         "4_consumed_by_runtime": {**consumed("cli_anything_registry"), "authority": "aucune autorité conférée"}},
        "Obsidia_Tooling": {"1_installed": {"version": "0.4.8 branche integration/harness-lots01-14"},
                            "3_external_executed": "snapshot/AST/hash exécutés par missions", "4_consumed_by_runtime": consumed("inventory_incremental")},
        "tooling_modules_called_in_campaign": [m for m in probe_report["module_call_counts"] if m.startswith("obsidia_tooling/")][:20],
    }


def run(args: argparse.Namespace) -> int:
    base = ROOT / "campaigns_op02"
    camp_dir = pathlib.Path(args.resume) if args.resume else base / f"CAMP-OP02-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}-{hashlib.sha256(os.urandom(8)).hexdigest()[:6]}"
    camp_dir.mkdir(parents=True, exist_ok=True)
    cid = camp_dir.name
    if (camp_dir / "campaign_manifest_sha256.json").exists():
        print(f"campagne déjà scellée : {cid}")
        return 0
    free_mb = shutil.disk_usage(camp_dir).free / 1048576
    if free_mb < args.max_disk_mb:
        print(f"espace disque insuffisant ({free_mb:.0f} Mo)")
        return 3
    print(f"[{cid}] démarrage durée={args.duration_seconds}s budget disque={args.max_disk_mb}Mo (0 appel IA)", flush=True)

    p0 = phase0(camp_dir, camp_dir / "scratch_p0")
    coord, resst = camp_dir / "coordination.json", camp_dir / "resources.json"
    if not resst.exists():
        declare_machine(resst, workspace_root=camp_dir)
    if not coord.exists():
        register_environment_agent(coord, agent_id="a0-campaign", environment="a0-deterministic", family="A0", session_id=cid, machine_id="dynamic", workspace_scope="camp")

    run_num = 1
    if (camp_dir / "campaign_state.json").exists():
        run_num = int(json.loads((camp_dir / "campaign_state.json").read_text(encoding="utf-8")).get("runs", 0)) + 1

    probe = ConsumptionProbe([ROOT / "moteur", ROOT / "adaptateurs", ROOT / "vendor" / "obsidia-tooling-integration" / "obsidia_tooling"])
    wrapped = []
    for name, fn in MISSIONS:
        def make(n: str, f):
            def run_one(ctx: dict[str, Any]) -> dict[str, Any]:
                tid = f"T{ctx['cycle']:05d}-R{run_num}-{n}"
                d = dispatch_coordinated_task(coord, task_id=tid, agent_id="a0-campaign", mission_id=n, workspace_scope="camp", context_digest=canonical_hash({"n": n, "c": ctx["cycle"]}))
                if not d["dispatched"]:
                    return {"ok": False, "reason": d["reason"]}
                r = reserve_resources(resst, chantier_id="CH-OP02", mission_id=tid, agent_id="a0-campaign", cpu_slots=1, ram_mb=64.0)
                if not r["ok"]:
                    complete_and_handoff_task(coord, task_id=tid, output_artifact={"ok": False, "reason": r["reason"]})
                    return {"ok": False, "reason": r["reason"]}
                tier = select_execution_tier(deterministic_available=True, native_specialized_available=True, local_model_available=False, remaining_quota_pct=None)
                probe.context = n
                try:
                    out = f(ctx)
                finally:
                    release_resources(resst, reservation_id=f"RES-{tid}")
                complete_and_handoff_task(coord, task_id=tid, output_artifact={"ok": out.get("ok")})
                out["tier"] = tier["tier"]
                return out
            return run_one
        wrapped.append((name, make(name, fn)))

    probe.start()
    try:
        state = run_timed_campaign(camp_dir=camp_dir, duration_seconds=args.duration_seconds, tick_seconds=args.tick_seconds,
                                   max_disk_bytes=int(args.max_disk_mb * 1048576), missions=wrapped, campaign_id=cid)
    finally:
        probe.stop()

    report = probe.report()
    report["sessions_note"] = f"Consommation mesurée sur la dernière session de processus uniquement (runs={state['runs']}, interruptions={state['interruptions']})."
    ms = measures(camp_dir, state, report, coord)
    matrix = tool_matrix(p0, report, ms["missions_by_type"])
    resid = residual_register(p0)
    ledger_bytes = (camp_dir / "ledger.jsonl").read_bytes()
    failed_missions = state["failed"]
    final_state = "PASS" if state["status"] == "COMPLETED" and failed_missions == 0 else "FAIL"
    freeze = build_freeze_decision_dossier(runtime_root=ROOT, lot01_to_15_checks={"campaign": cid, "checks": state["missions_run"], "passed": state["passed"], "fail": failed_missions},
                                           lot16_to_25_checks={"checks": state["missions_run"], "passed": state["passed"], "fail": failed_missions},
                                           residual_limitations=[k for k, v in resid["obligations"].items() if v["state"] not in ("QUALIFIE", "EXCLU_JUSTIFIE")],
                                           tooling_remote_sha=args.tooling_sha)
    summary = {"schema": "operational-02/campaign-summary/1", "campaign_id": cid, "executed_at": utc_now(), "checks": state["missions_run"], "passed": state["passed"],
               "failed": failed_missions, "skipped": 0, "final_state": final_state, "campaign_status": state["status"], "elapsed_active_s": round(state["elapsed_active_s"], 1),
               "interruptions": state["interruptions"], "runs": state["runs"], "disk_peak_mb": round(state["disk_peak_bytes"] / 1048576, 3),
               "llm_calls": 0, "offline_no_ai_api": True}
    cp = {"campaign_id": cid, "phase": "done", "updated_at": utc_now(), "state": final_state, "final": True}
    extra = {"consumption_report.json": report, "measures.json": ms, "ext_tools_matrix.json": matrix, "residual_obligations.json": resid,
             "freeze_dossier_op02.json": freeze, "ledger_digest.json": {"lines": len(ledger_bytes.splitlines()), "sha256": hashlib.sha256(ledger_bytes).hexdigest()}}
    seal = seal_campaign_directory(camp_dir, campaign_id=cid, final_state=final_state, summary_payload=summary, checkpoint_payload=cp, extra_results=extra)
    print(f"[{cid}] missions={state['missions_run']} PASS={state['passed']} FAIL={failed_missions} statut={state['status']} interruptions={state['interruptions']} "
          f"disque_pic={state['disk_peak_bytes']/1048576:.2f}Mo état={final_state} scellé={seal['sealed']}", flush=True)
    return 0 if (final_state == "PASS" and seal["sealed"]) else 2


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Campagne autonome OPERATIONAL-02 (aucune inférence IA)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--duration-seconds", type=float, default=1800.0)
    r.add_argument("--tick-seconds", type=float, default=15.0)
    r.add_argument("--max-disk-mb", type=float, default=256.0)
    r.add_argument("--resume", default=None)
    r.add_argument("--tooling-sha", default="UNKNOWN")
    a = ap.parse_args(argv)
    return run(a)


if __name__ == "__main__":
    sys.exit(main())
