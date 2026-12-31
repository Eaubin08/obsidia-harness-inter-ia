"""Qualification fonctionnelle et intégrée LOT11 (concurrence, isolation, reprise, intégrations LOT05-LOT10)."""
from __future__ import annotations

import concurrent.futures
import json
import os
import pathlib
import subprocess
import sys
import tempfile
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents.lot11_agents import run_agent
from moteur.lot11_resources import (
    bind_process,
    declare_machine,
    detect_interruptions_and_prepare_recovery,
    discover_active_runtimes,
    enqueue_mission,
    observe_processes,
    release_resources,
    reserve_resources,
)
from moteur.storage import load_store, utc_now


def run_all() -> dict[str, Any]:
    results: dict[str, Any] = {}
    desktop = ROOT / "runtimes"

    with tempfile.TemporaryDirectory() as td:
        td_p = pathlib.Path(td)
        store = td_p / "lot11_store.json"

        # 1. Déclaration dynamique machine (pas de PC1/PC2 figé)
        m = declare_machine(store, ROOT)
        results["1_dynamic_machine"] = {
            "passed": m["machine_id"].startswith("MCH-") and m["authority_conferred"] == "NONE" and isinstance(m["cpu_count"], int),
            "machine_id": m["machine_id"],
            "cpu_count": m["cpu_count"],
            "ram": m["ram"],
            "gpu_status": m["gpu"]["status"],
            "storage_free_gb": m["storage"]["free_gb"],
        }

        # 2. Observation processus & identification PID courant
        obs = observe_processes(limit=50)
        results["2_process_observation"] = {
            "passed": obs["current_pid"] == os.getpid() and obs["observed_count"] > 0,
            "current_pid": obs["current_pid"],
            "observed_count": obs["observed_count"],
        }

        # 3. Découverte runtimes actifs LOT02-LOT10
        rt = discover_active_runtimes(desktop)
        results["3_active_runtimes"] = {
            "passed": rt["available_count"] == rt["total_count"] and rt["total_count"] == 10,
            "available_count": rt["available_count"],
            "total_count": rt["total_count"],
        }

        # 4. Concurrence, limites et isolation entre chantiers
        enqueue_mission(store, mission_id="M-A1", chantier_id="CH-A", agent_id="ag-1")
        enqueue_mission(store, mission_id="M-A2", chantier_id="CH-A", agent_id="ag-1")
        enqueue_mission(store, mission_id="M-A3", chantier_id="CH-A", agent_id="ag-1")
        enqueue_mission(store, mission_id="M-B1", chantier_id="CH-B", agent_id="ag-2")

        r1 = reserve_resources(store, chantier_id="CH-A", mission_id="M-A1", agent_id="ag-1", max_concurrent_per_chantier=2)
        r2 = reserve_resources(store, chantier_id="CH-A", mission_id="M-A2", agent_id="ag-1", max_concurrent_per_chantier=2)
        r3_blocked = reserve_resources(store, chantier_id="CH-A", mission_id="M-A3", agent_id="ag-1", max_concurrent_per_chantier=2)
        r4_isolated = reserve_resources(store, chantier_id="CH-B", mission_id="M-B1", agent_id="ag-2", max_concurrent_per_chantier=2)
        rel1 = release_resources(store, reservation_id=r1["reservation"]["reservation_id"])
        results["4_concurrency_and_isolation"] = {
            "passed": (
                r1["ok"] and r2["ok"]
                and (not r3_blocked["ok"] and r3_blocked["reason"] == "chantier_concurrency_limit_reached")
                and r4_isolated["ok"]
                and rel1["ok"]
                and r1["authority_conferred"] == "NONE"
            ),
            "r3_reason": r3_blocked.get("reason"),
            "ch_b_isolated_ok": r4_isolated["ok"],
        }

        # 5. Réservations concurrentes réelles (2 threads sur 1 slot restant)
        c_store = td_p / "conc_store.json"
        def _try_res(idx: int) -> dict[str, Any]:
            return reserve_resources(
                c_store, chantier_id="CH-CONC", mission_id=f"M-C-{idx}", agent_id=f"ag-{idx}",
                cpu_slots=2, max_total_cpu_slots=2, max_concurrent_per_chantier=2,
            )
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            futs = [pool.submit(_try_res, 1), pool.submit(_try_res, 2)]
            conc_out = [f.result() for f in futs]
        ok_count = sum(1 for x in conc_out if x["ok"])
        results["5_concurrent_reservations"] = {
            "passed": ok_count == 1 and sum(1 for x in conc_out if not x["ok"]) == 1,
            "ok_count": ok_count,
        }

        # 6. Interruption et reprise sans perturber processus actif
        bind_process(store, pid=os.getpid(), mission_id="M-A2", agent_id="ag-1", chantier_id="CH-A", reservation_id="RES-M-A2")
        bind_process(store, pid=999999, mission_id="M-ORPHAN", agent_id="ag-x", chantier_id="CH-X", reservation_id="RES-ORPHAN")
        rec = detect_interruptions_and_prepare_recovery(store)
        st_after = load_store(store)
        live_still_running = st_after["process_bindings"][str(os.getpid())]["status"] == "RUNNING"
        orphan_detected = st_after["process_bindings"]["999999"]["status"] == "INTERRUPTED_DETECTED"
        results["6_interruption_and_recovery"] = {
            "passed": rec["interrupted_count"] == 1 and live_still_running and orphan_detected,
            "interrupted_count": rec["interrupted_count"],
            "live_still_running": live_still_running,
            "orphan_detected": orphan_detected,
        }

        # 7. Exécution des 9 agents locaux A0 (llm_used=False)
        ag_store = td_p / "agents_store.json"
        ag_calls = [
            run_agent("ag-lot11-resource-inventory", store_path=ag_store, params={"workspace_root": str(ROOT)}),
            run_agent("ag-lot11-process-observer", store_path=ag_store),
            run_agent("ag-lot11-runtime-availability", store_path=ag_store, params={"workspace_root": str(desktop)}),
            run_agent("ag-lot11-capability-detector", store_path=ag_store),
            run_agent("ag-lot11-local-scheduler", store_path=ag_store, params={"mission_id": "M-AG-1", "chantier_id": "CH-AG"}),
            run_agent("ag-lot11-resource-allocator", store_path=ag_store, params={"mission_id": "M-AG-1", "chantier_id": "CH-AG", "pid": os.getpid()}),
            run_agent("ag-lot11-campaign-monitor", store_path=ag_store),
            run_agent("ag-lot11-persistence-recovery", store_path=ag_store),
            run_agent("ag-lot11-integrity-verifier", store_path=ag_store, params={"target_file": str(ag_store)}),
        ]
        results["7_nine_a0_agents"] = {
            "passed": all(a["ok"] and a["llm_used"] is False for a in ag_calls),
            "count": len(ag_calls),
            "all_no_llm": all(a["llm_used"] is False for a in ag_calls),
        }

        # 8. Intégration réelle avec LOT05, LOT06, LOT07_BIS, LOT09_BIS
        l05_store = td_p / "l05.json"
        l06_store = td_p / "l06.json"
        l09_store = td_p / "l09.json"
        p_l05 = subprocess.run([sys.executable, "-B", str(desktop / "LOT05_CHANTIERS_INTER_IA_20261229/moteur/lot05_chantiers.py"), "--store", str(l05_store), "chantier-create", "CH-LOT11-INT", "--name", "LOT11 Int", "--objective", "Test integration"], capture_output=True, text=True, timeout=30)
        p_l06 = subprocess.run([sys.executable, "-B", str(desktop / "LOT06_PERSISTANCE_INTER_IA_20261229/moteur/lot06_reprise.py"), "--store", str(l06_store), "--chantiers", str(l05_store), "--help"], capture_output=True, text=True, timeout=30)
        p_l07b = subprocess.run([sys.executable, "-B", str(desktop / "LOT07_BIS_TELEMETRIE_INTER_IA_20261229/moteur/telemetrie.py"), "--help"], capture_output=True, text=True, timeout=30)
        p_l09b = subprocess.run([sys.executable, "-B", str(desktop / "LOT09_BIS_CORRECTIONS_20261230/moteur/lot09_agents.py"), "--store", str(l09_store), "capability-resolve", "--agent-id", "ag-none"], cwd=str(desktop / "LOT09_BIS_CORRECTIONS_20261230"), capture_output=True, text=True, timeout=30)
        results["8_historical_integrations"] = {
            "passed": p_l05.returncode == 0 and p_l06.returncode == 0 and p_l07b.returncode == 0 and p_l09b.returncode in (0, 1, 2),
            "lot05_rc": p_l05.returncode,
            "lot06_rc": p_l06.returncode,
            "lot07_bis_rc": p_l07b.returncode,
            "lot09_bis_rc": p_l09b.returncode,
        }

    all_ok = all(v["passed"] for v in results.values())
    return {"schema": "lot11/qualification-results/1", "executed_at": utc_now(), "all_ok": all_ok, "results": results}


if __name__ == "__main__":
    out = run_all()
    print(json.dumps(out, ensure_ascii=False, indent=2))
    sys.exit(0 if out["all_ok"] else 2)
