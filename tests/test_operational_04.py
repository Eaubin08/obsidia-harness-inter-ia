import json
import pathlib
import tempfile
import unittest

from adaptateurs.inter_ia_adapters import prepare_inter_ia_context_packet, write_lab_context_file
from moteur.lot16_superpowers import advance_plan_step, create_plan_state, resume_plan_state
from moteur.lot21_coordination import complete_and_handoff_task, dispatch_coordinated_task, register_environment_agent
from moteur.lot23_machine_sync import declare_machine_profile
from obsidia_tooling.harness.portable_transport import export_portable_bundle, restore_bundle_incremental

ROOT = pathlib.Path(__file__).resolve().parents[1]


def run_transport_and_inter_ia_qualification() -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        t = pathlib.Path(tmp)
        bundle = t / "bundle_op04"
        env2 = t / "env2_fixed_sim"

        # 1. Export transportable réel depuis le runtime canonique
        exp = export_portable_bundle(
            source_root=ROOT,
            bundle_dir=bundle,
            include_dirs=("moteur", "adaptateurs", "tests", "scripts"),
            include_files=("harness_operational.py", "harness_campaign.py", "run_prequalification.py", "requirements-pinned.txt"),
        )

        # Divergence locale simulée sur env2
        (env2 / "moteur").mkdir(parents=True, exist_ok=True)
        (env2 / "moteur" / "lot22_quota_router.py").write_text("# divergent local edit\n", encoding="utf-8")

        # 2. Transfert interrompu à mi-chemin puis reprise incrémentale + vérification SHA-256
        r1 = restore_bundle_incremental(bundle_dir=bundle, target_root=env2, max_files_this_pass=10)
        r2 = restore_bundle_incremental(bundle_dir=bundle, target_root=env2)

        # 3. Continuité structurée AGY -> Harness -> Codex -> Harness -> Claude Code (0 appel cloud)
        shared = t / "shared_state"
        shared.mkdir()
        plan_p = shared / "mission_plan.json"
        coord_p = shared / "coordination.json"
        create_plan_state(plan_p, plan_id="M-OP04", goal="Continuité Inter-IA", steps=["AGY_AUDIT", "CODEX_BUILD", "CLAUDE_VERIFY"])

        register_environment_agent(coord_p, agent_id="agy-1", environment="agy", family="A0", session_id="S-AGY", machine_id="env1", workspace_scope="op04")
        register_environment_agent(coord_p, agent_id="codex-1", environment="codex", family="A0", session_id="S-CODEX", machine_id="env2", workspace_scope="op04")
        register_environment_agent(coord_p, agent_id="claude-1", environment="claude", family="A0", session_id="S-CLAUDE", machine_id="env2", workspace_scope="op04")

        d_agy = dispatch_coordinated_task(coord_p, task_id="T-STEP1", agent_id="agy-1", mission_id="M-OP04", workspace_scope="op04", context_digest="h1")
        advance_plan_step(plan_p, step_index=0, evidence={"cmd": "agy_a0", "exit_code": 0})
        complete_and_handoff_task(coord_p, task_id="T-STEP1", output_artifact={"handoff_to": "codex-1"})

        res1 = resume_plan_state(plan_p)
        d_codex = dispatch_coordinated_task(coord_p, task_id="T-STEP2", agent_id="codex-1", mission_id="M-OP04", workspace_scope="op04", context_digest="h2")
        dup_codex = dispatch_coordinated_task(coord_p, task_id="T-STEP2", agent_id="codex-1", mission_id="M-OP04", workspace_scope="op04", context_digest="h2")
        advance_plan_step(plan_p, step_index=1, evidence={"cmd": "codex_a0", "exit_code": 0})
        complete_and_handoff_task(coord_p, task_id="T-STEP2", output_artifact={"handoff_to": "claude-1"})

        res2 = resume_plan_state(plan_p)
        d_claude = dispatch_coordinated_task(coord_p, task_id="T-STEP3", agent_id="claude-1", mission_id="M-OP04", workspace_scope="op04", context_digest="h3")
        advance_plan_step(plan_p, step_index=2, evidence={"cmd": "claude_a0", "exit_code": 0})
        complete_and_handoff_task(coord_p, task_id="T-STEP3", output_artifact={"completed": True})

        packets = {}
        global_refused = True
        for prov in ("agy", "codex", "claude_code"):
            pkt = prepare_inter_ia_context_packet(provider=prov, mission_id="M-OP04", objective="Continuité Inter-IA", raw_diagnostic="INFO ok\n")
            w = write_lab_context_file(prov, shared / "ctx" / prov, pkt, "INFO ok\n")
            packets[prov] = {"tier": pkt["execution_tier"], "llm_calls": pkt["llm_calls"], "file_written": pathlib.Path(w["path"]).exists()}
            try:
                write_lab_context_file(prov, shared / ".claude" / prov, pkt, "x")
                global_refused = False
            except PermissionError:
                pass

        prof = declare_machine_profile(runtime_root=env2)
        all_ok = (
            exp["entry_count"] >= 40
            and r1["interrupted"] and (not r1["complete"])
            and r2["complete"] and len(r2["missing_or_mismatch"]) == 0
            and "moteur/lot22_quota_router.py" in r2["divergent_preserved"]
            and d_agy["dispatched"] and d_codex["dispatched"] and (not dup_codex["dispatched"]) and d_claude["dispatched"]
            and res1["next_step"]["title"] == "CODEX_BUILD"
            and res2["next_step"]["title"] == "CLAUDE_VERIFY"
            and global_refused
            and all(v["llm_calls"] == 0 and v["file_written"] for v in packets.values())
        )
        return {
            "schema": "operational-04/transport-continuity-proof/1",
            "environment_kind": "SIMULATED_TWO_SPACES_SAME_HOST",
            "all_ok": all_ok,
            "llm_calls": 0,
            "bundle_entries": exp["entry_count"],
            "interrupted_pass_copied": r1["copied"],
            "resumed_pass_skipped_valid": r2["skipped_already_valid"],
            "resumed_pass_verified": r2["verified"],
            "divergent_preserved": r2["divergent_preserved"],
            "handoff_chain": ["AGY", "Harness", "Codex", "Harness", "Claude Code"],
            "handoff_mode": "SIMULATED_LOCAL_HANDOFF_WITH_REAL_DETERMINISTIC_ADAPTERS_NO_CLOUD_CALL",
            "global_write_refused": global_refused,
            "machine_profile": prof,
        }


class Operational04Tests(unittest.TestCase):
    def test_transport_and_inter_ia_continuity(self) -> None:
        res = run_transport_and_inter_ia_qualification()
        self.assertTrue(res["all_ok"], res)
        self.assertEqual(res["llm_calls"], 0)
        self.assertEqual(res["environment_kind"], "SIMULATED_TWO_SPACES_SAME_HOST")
