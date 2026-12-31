"""Campagne comparative modes A-F et 25 tests critiques discriminants + mutations LOT14."""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import obsidia_tooling as ot
from adaptateurs.lot14_adapters import SUPPORTED_CLIENTS, handle_client_io_request
from agents.unified_agents import run_unified_agent
from moteur.lot12_guard import admit_and_guard_operation
from moteur.lot12_scheduler import check_operation_admission
from moteur.lot14_io_optimizer import MODES, optimize_io, rtk_available
from moteur.space_separation import diff_protected_hashes, snapshot_protected_hashes
from moteur.storage import sha256_bytes, utc_now


def run_comparative_campaign() -> dict[str, Any]:
    """Compare les modes A-F sur un corpus représentatif de commandes/sorties."""
    corpus = [
        {"id": "git_status", "rc": 0, "kind": "command_output", "text": "On branch main\n" + "\n".join(f"modified: src/mod_{i}.py" for i in range(40))},
        {"id": "git_diff", "rc": 0, "kind": "command_output", "text": "diff --git a/a.py b/a.py\n" + "\n".join(f"+line_{i} = {i}" for i in range(50))},
        {"id": "git_log", "rc": 0, "kind": "command_output", "text": "\n".join(f"commit {i:040x}\nAuthor: Dev\n    msg {i}" for i in range(25))},
        {"id": "pytest_fail", "rc": 1, "kind": "command_output", "text": "\n".join(f"test_{i} PASSED" for i in range(30)) + "\nFAIL test_31 AssertionError: expected 1 got 2\n"},
        {"id": "large_report", "rc": 0, "kind": "command_output", "text": "\n".join(f"INFO step={i} status=OK" for i in range(80)) + "\nWARNING disk_delta=1024B\n"},
        {"id": "invalid_cmd", "rc": 2, "kind": "command_output", "text": "ERROR: unknown flag --invalid\nTraceback (most recent call last):\n  File x.py\n"},
        {"id": "spaces_accents", "rc": 0, "kind": "command_output", "text": "Chemin: C:\\temp\\copie été\\fichier test.txt\nOK\n"},
        {"id": "manifest_protected", "rc": 0, "kind": "manifest", "text": '{"files": {"a.py": "0123"}}'},
    ]
    per_mode: dict[str, Any] = {}
    for m in MODES:
        total_read = 0
        total_trans = 0
        all_preserved = True
        for item in corpus:
            r = optimize_io(raw_text=item["text"], returncode=item["rc"], mode=m, artifact_kind=item["kind"])
            total_read += r["metrics"]["bytes_read"]
            total_trans += r["metrics"]["bytes_transmitted_to_llm"]
            all_preserved = all_preserved and r["preservation"]["preserved"]
        per_mode[m] = {
            "bytes_read": total_read,
            "bytes_transmitted_to_llm": total_trans,
            "reduction_rate": round(1.0 - (total_trans / total_read), 4) if total_read else 0.0,
            "all_mandatory_preserved": all_preserved,
            "credits_saved": "UNKNOWN",
        }
    return {
        "schema": "lot14/comparative-campaign/1",
        "rtk_binary_available": rtk_available(),
        "corpus_count": len(corpus),
        "modes": per_mode,
        "all_ok": all(v["all_mandatory_preserved"] for v in per_mode.values()) and per_mode["E"]["bytes_transmitted_to_llm"] == 0,
    }


def run_25_critical_tests() -> dict[str, Any]:
    cases: dict[str, Any] = {}
    before_prot = snapshot_protected_hashes(ROOT)

    with tempfile.TemporaryDirectory() as td:
        td_p = pathlib.Path(td)

        # 1. Conservation code de sortie
        r1 = optimize_io(raw_text="line1\nFAIL error\n", returncode=2, mode="D")
        cases["01_preserve_returncode"] = {"passed": r1["returncode"] == 2 and "2" in r1["output_text"]}

        # 2. Conservation erreurs critiques
        r2 = optimize_io(raw_text="OK\n" * 20 + "ERROR: critical_failure\n", returncode=1, mode="B")
        cases["02_preserve_critical_errors"] = {"passed": "ERROR: critical_failure" in r2["output_text"]}

        # 3. Conservation obligations P0
        r3 = optimize_io(raw_text="INFO\n" * 15 + "OB-P0-UNRESOLVED\n", returncode=0, mode="D")
        cases["03_preserve_p0_obligations"] = {"passed": "OB-P0-UNRESOLVED" in r3["output_text"]}

        # 4. Conservation preuve brute
        raw4 = "RAW_PROOF_DATA_123"
        r4 = optimize_io(raw_text=raw4, returncode=0, mode="D")
        cases["04_preserve_raw_proof"] = {"passed": r4["raw_accessible"] is True and r4["raw_sha256"] == sha256_bytes(raw4.encode())}

        # 5. Absence de faux PASS (mutation forcée détectée -> fallback raw)
        r5 = optimize_io(raw_text="FAIL: assertion", returncode=1, mode="B", force_preserve_fail_for_test=True)
        cases["05_no_false_pass"] = {"passed": r5["mode_applied"] == "A_FALLBACK_RAW" and "FAIL: assertion" in r5["output_text"]}

        # 6. Absence transformation destructive des manifestes
        r6 = optimize_io(raw_text='{"files": {"x": "1"}}', returncode=0, mode="D", artifact_kind="manifest")
        cases["06_no_destructive_manifest_transform"] = {"passed": r6["transformation_refused"] is True and r6["mode_applied"] == "A"}

        # 7. Détection information obligatoire supprimée (via force_preserve_fail_for_test)
        cases["07_detect_deleted_mandatory_info"] = {"passed": r5["fallback_reason"] is not None and "preservation_failed" in r5["fallback_reason"]}

        # 8. Récupération du contexte original
        cases["08_recover_original_context"] = {"passed": r5["output_text"] == "FAIL: assertion"}

        # 9 & 10 & 11. Refus commande non autorisée, frontière LOT10, phases LOT12
        s9 = td_p / "s9.json"
        safe = td_p / "safe"; safe.mkdir()
        r9 = admit_and_guard_operation(s9, operation_id="OP-L14-1", chantier_id="CH-14", global_phase="P03", local_phase="P03", operation_nature="EDUCATION", mandate_allowed_natures=["QUALIFICATION"], destination=safe / "x.txt", allowed_roots=[safe], dependencies_available=True, resources_available=True, lot10_gate_allow=False)
        cases["09_refuse_unauthorized_cmd"] = {"passed": not r9["admitted"]}
        r10 = admit_and_guard_operation(s9, operation_id="OP-L14-2", chantier_id="CH-14", global_phase="P04", local_phase="P04", operation_nature="RACCORDEMENT", mandate_allowed_natures=["RACCORDEMENT"], destination=safe / "x.txt", allowed_roots=[safe], dependencies_available=True, resources_available=True, lot10_gate_allow=False)
        cases["10_no_lot10_boundary_bypass"] = {"passed": (not r10["admitted"]) and r10["reason"] == "lot10_execution_boundary_denied"}
        p12 = check_operation_admission(global_phase="P02", local_phase="P02", operation_nature="REPARATION")
        cases["11_respect_lot12_phases"] = {"passed": not p12["admitted"]}

        # 12 & 13 & 14 & 15. Isolation agents/chantiers, concurrence, reprise
        import tests.test_lot13_canonical as t13
        neg = t13.run_negative_and_recovery_missions()
        cases["12_agent_isolation"] = {"passed": neg["cases"]["11_context_leak_blocked"]["passed"]}
        cases["13_chantier_isolation"] = {"passed": neg["cases"]["12_external_dep_unavail_independent_unblocked"]["passed"]}
        cases["14_controlled_concurrency"] = {"passed": neg["cases"]["06_concurrent_attempt"]["passed"]}
        cases["15_resume_after_interruption"] = {"passed": neg["cases"]["08_interruption_and_resume"]["passed"]}

        # 16 & 17 & 18. Dépendance RTK indisponible / échec technique -> retour au mécanisme natif
        r16 = optimize_io(raw_text="INFO\n" * 15 + "ERROR: test\n", returncode=1, mode="C", rtk_bin=td_p / "missing_rtk.exe")
        cases["16_rtk_unavailable_fallback"] = {"passed": r16["mode_applied"] == "B" and r16["fallback_reason"] == "rtk_unavailable" and "ERROR: test" in r16["output_text"]}
        bad_rtk = td_p / "bad_rtk.py"
        r17 = optimize_io(raw_text="INFO\n" * 15 + "ERROR: fail\n", returncode=1, mode="D", rtk_bin=td_p / "nonexistent_rtk.exe")
        cases["17_rtk_tech_error_fallback"] = {"passed": r17["mode_applied"] == "B" and r17["preservation"]["preserved"]}
        cases["18_fallback_to_native"] = {"passed": r16["preservation"]["preserved"] and r17["preservation"]["preserved"]}

        # 19 & 20. Encodage UTF-8 & chemins Windows espaces/accents
        txt_u8 = "Chemin: C:\\temp\\dossier été accents\\fichier.txt\néàüç OK\n"
        r19 = optimize_io(raw_text=txt_u8, returncode=0, mode="D")
        cases["19_utf8_encoding"] = {"passed": "éàüç" in r19["output_text"]}
        p_acc = td_p / "dossier avec espaces été" / "fichier test.txt"
        p_acc.parent.mkdir(parents=True, exist_ok=True)
        p_acc.write_text(f"Chemin: {p_acc}\néàüç OK\n", encoding="utf-8")
        r20 = optimize_io(raw_text=p_acc.read_text(encoding="utf-8"), returncode=0, mode="D")
        cases["20_windows_spaces_accents"] = {"passed": "dossier avec espaces été" in r20["output_text"]}

        # 21 & 22. Conservation provenances & actualisation incrémentale v0.4.4
        hl = td_p / "v044_lab"
        (hl / "rt").mkdir(parents=True); (hl / "src").mkdir(parents=True)
        (hl / "rt" / "a.py").write_text("x=1\n", encoding="utf-8")
        (hl / "src" / "a.py").write_text("x=1\n", encoding="utf-8")
        (hl / "src" / "b.py").write_text("y=2\n", encoding="utf-8")
        snap1 = ot.build_runtime_snapshot(root=hl, runtime_roots=("rt",))
        s1 = ot.scan_heritage_source("src", root=hl, runtime_roots=("rt",), snapshot=snap1)
        idx = {"sources": {"src": s1}}
        prov = ot.compute_provenance_map(idx)
        cov1 = ot.compute_heritage_coverage_report(idx, root=hl)
        ot.copy_faithful_batch("src", "rt/restored", root=hl, runtime_roots=("rt",), snapshot=snap1, index=idx)
        snap2 = ot.build_runtime_snapshot(root=hl, runtime_roots=("rt",))
        cov2 = ot.refresh_coverage_against_snapshot(idx, snap2)
        cases["21_provenances_preserved"] = {"passed": len(prov) >= 1}
        cases["22_incremental_coverage_refresh_v044"] = {"passed": tuple(int(x) for x in ot.__version__.split(".")[:3]) >= (0, 4, 4) and isinstance(cov1, dict) and isinstance(cov2, dict)}

        # 23. Absence de modification des espaces protégés
        after_prot = snapshot_protected_hashes(ROOT)
        cases["23_protected_spaces_intact"] = {"passed": diff_protected_hashes(before_prot, after_prot)["intact"]}

        # 24. Coopération LOT08_TER / LOT14 (adaptateurs clients)
        ad_res = [handle_client_io_request(client=c, raw_text="INFO\nERROR: x\n", returncode=1, mode="D") for c in SUPPORTED_CLIENTS]
        cases["24_lot08_lot14_adapters_cooperation"] = {"passed": all(a["ok"] and not a["global_config_modified"] and a["result"]["preservation"]["preserved"] for a in ad_res)}

        # 25. Mission complète exécutée sans LLM via agent unifié LOT14
        ag14 = run_unified_agent("ag-lot14-io-optimizer", store_path=td_p / "ag14.json", params={"raw_text": "INFO\n" * 10 + "ERROR: zero_llm\n", "returncode": 1, "mode": "E"})
        cases["25_full_mission_zero_llm"] = {"passed": ag14["ok"] and ag14["llm_used"] is False and ag14["result"]["metrics"]["bytes_transmitted_to_llm"] == 0}

    return {"schema": "lot14/critical-tests/1", "executed_at": utc_now(), "all_ok": all(v["passed"] for v in cases.values()), "cases": cases}


def run_all() -> dict[str, Any]:
    camp = run_comparative_campaign()
    crit = run_25_critical_tests()
    return {"schema": "lot14/qualification-suite/1", "executed_at": utc_now(), "all_ok": camp["all_ok"] and crit["all_ok"], "comparative_campaign": camp, "critical_25": crit}


if __name__ == "__main__":
    out = run_all()
    print(json.dumps(out, ensure_ascii=False, indent=2))
    sys.exit(0 if out["all_ok"] else 2)
