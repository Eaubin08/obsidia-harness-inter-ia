"""Construit les files de qualifications exécutables par profil machine et sources déclarées dynamiquement (0 LLM)."""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys
from typing import Any

HARNESS_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(HARNESS_ROOT) not in sys.path:
    sys.path.insert(0, str(HARNESS_ROOT))

from obsidia_tooling.harness.lot23_machine_sync import declare_machine_profile
from obsidia_tooling.harness.maturity_qualification import enqueue_qualification
from obsidia_tooling.harness.pc_fixe_adapter import (
    BRODY_HOLD_FOUNDER_ITEMS,
    COMMON_LOGICAL_SCOPES,
    PRESERVED_F10_OP32_QUEUES,
    assess_test_write_safety,
    compute_qualification_uid,
    inspect_brody_heritage,
    inspect_common_source,
    inspect_gps_scope,
)


def _file_sha16(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def _resolve_runtime_python() -> str:
    harness_py = HARNESS_ROOT / ".venv" / "Scripts" / "python.exe"
    return str(harness_py) if harness_py.exists() else sys.executable


def _resolve_declared_path(spec: dict[str, Any], home: pathlib.Path) -> pathlib.Path:
    if spec.get("absolute_path"):
        return pathlib.Path(spec["absolute_path"])
    if spec.get("relative_to_home"):
        return home / spec["relative_to_home"]
    raise ValueError(f"Source specification missing path: {spec}")


def build_pc_fixe_queues(
    *,
    sources_config_path: pathlib.Path,
    queue_dir: pathlib.Path,
    discovery_path: pathlib.Path | None = None,
    preserve_existing: bool = True,
) -> dict[str, Any]:
    home = pathlib.Path.home()
    cfg = json.loads(sources_config_path.read_text(encoding="utf-8"))
    machine_profile = declare_machine_profile(runtime_root=HARNESS_ROOT)
    origin_machine = cfg.get("machine_profile", "PC_FIXE")
    qual_machine = f"{origin_machine}:{machine_profile['machine_id']}"
    harness_py = _resolve_runtime_python()
    exec_ctx_hash = hashlib.sha256(
        f"{harness_py}:{machine_profile['python']}:isolated_copy=True".encode("utf-8")
    ).hexdigest()[:16]

    common_spec = cfg["common_physical_source"]
    common_root = _resolve_declared_path(common_spec, home)
    common_inv = inspect_common_source(common_root, runtime_python=harness_py)
    common_commit = common_inv["git"].get("commit") or common_spec.get("expected_commit", "unknown")
    pkg_avail = common_inv["package_availability"]

    queue_dir.mkdir(parents=True, exist_ok=True)
    summary: dict[str, Any] = {
        "machine_profile": origin_machine,
        "qualification_machine": qual_machine,
        "queue_dir": str(queue_dir),
        "portable_queues_preserved": True,
        "scopes": {},
    }

    scope_counts: dict[str, dict[str, int]] = {
        s: {"executable": 0, "missing_deps": 0, "blocked": 0} for s in COMMON_LOGICAL_SCOPES
    }

    for idx, tinfo in enumerate(common_inv["real_tests"]):
        rel = tinfo["rel_path"]
        tf = common_root / rel
        src_sha = _file_sha16(tf)
        imports = tinfo["third_party_imports"]
        missing = [f"python_pkg:{p}" for p in imports if not pkg_avail.get(p, False)]
        safety = assess_test_write_safety(tf, common_root)
        unsafe_write = not safety["safe_for_active_worktree"]
        deps_hash = hashlib.sha256(",".join(sorted(imports) or ["stdlib"]).encode("utf-8")).hexdigest()[:16]
        uid = compute_qualification_uid(
            source_id=common_spec["source_id"],
            source_commit=common_commit,
            scenario=rel,
            source_sha256=src_sha,
            deps_hash=deps_hash,
            exec_context_hash=exec_ctx_hash,
        )
        for scope in tinfo["scopes"]:
            q_path = queue_dir / f"{scope}_queue.json"
            prefix = {"Brody": "BRODY", "Education": "EDU", "World_Physique": "WP"}[scope]
            preconds = [
                "isolated_copy",
                "no_global_pip",
                "no_jarvis_openjarvis_env",
                "BRODY_MUTATION=FALSE",
                "KX108_MUTATION=FALSE",
            ]
            if unsafe_write:
                preconds.append("UNSAFE_WRITE_BLOCKED_ON_ACTIVE_WORKTREE:" + ",".join(safety["risks"]))
            enqueue_qualification(
                q_path,
                qual_id=f"{prefix}-{idx+1:03d}-{tf.stem}",
                qual_uid=uid,
                scope=scope,
                command=[harness_py, "-B", "-m", "pytest", "-p", "no:cacheprovider", "-q", rel],
                cwd=str(common_root),
                source_sha256=src_sha,
                deps_hash=deps_hash,
                params_hash="pc_fixe_isolated_v1",
                exec_context_hash=exec_ctx_hash,
                origin_machine=origin_machine,
                qualification_machine=qual_machine,
                priority=85 if (not missing and not unsafe_write) else 20,
                authority_required=unsafe_write,
                authority_granted=not unsafe_write,
                missing_dependencies=missing or None,
                isolated_copy=True,
                preconditions=preconds,
                preserve_existing=preserve_existing,
            )
            if unsafe_write:
                scope_counts[scope]["blocked"] += 1
            elif missing:
                scope_counts[scope]["missing_deps"] += 1
            else:
                scope_counts[scope]["executable"] += 1

    for scope in COMMON_LOGICAL_SCOPES:
        summary["scopes"][scope] = scope_counts[scope]

    # Complément patrimonial BRODY_X138_R50_PORTABLE (sans reset, sans plafond, preuves historiques réutilisées)
    brody_spec = cfg.get("brody_heritage_source")
    if brody_spec:
        brody_root = _resolve_declared_path(brody_spec, home)
        brody_inv = inspect_brody_heritage(brody_root, runtime_python=harness_py)
        brody_commit = brody_inv["git"].get("commit") or brody_spec.get("expected_commit", "unknown")
        b_pkg = brody_inv["package_availability"]
        q_brody = queue_dir / "Brody_queue.json"

        # Plan de résolution contrôlée des dépendances manquantes
        plan_rel = cfg.get("runtime_policy", {}).get("controlled_deps_plan")
        if plan_rel:
            plan_path = HARNESS_ROOT / plan_rel
            plan_path.parent.mkdir(parents=True, exist_ok=True)
            plan_path.write_text(
                json.dumps(brody_inv["controlled_dependency_plan"], indent=2, ensure_ascii=False),
                encoding="utf-8",
            )

        b_stats = {"historical_reused": 0, "native_verifiers": 0, "executable": 0, "missing_deps": 0, "unsafe_write_blocked": 0, "hold_preserved": 0}

        # 1. Preuves historiques vérifiées réutilisées (0 rejeu inutile)
        hist_proofs = [
            ("BRODY-HIST-AUDIT-21-ROUTES", "audit/legacy_root/audit_regression_report.json", "21/21 routes PASS readonly KX108_ONLY"),
            ("BRODY-HIST-F10-RF-CHECKPOINT", "F10_RF_POST_QUALIFICATION_CHECKPOINT.json", "X138-X144 396/400 + Lot E KX108"),
            ("BRODY-HIST-F10-RF-MATRIX", "F10_RF_CUMULATIVE_FUNCTIONAL_MATRIX.json", "MILLION 1M/1M PASS, HARD 20k/20k PASS, W14-W20 12/12, X101 4/4, ablations 12/14"),
        ]
        for qid, art_rel, detail in hist_proofs:
            art_sha = brody_inv["historical_proof_artifacts"].get(art_rel)
            if art_sha:
                enqueue_qualification(
                    q_brody,
                    qual_id=qid,
                    scope="Brody",
                    command=None,
                    cwd=str(brody_root),
                    source_sha256=art_sha[:16],
                    deps_hash="historical_verified",
                    params_hash=detail[:64],
                    origin_machine=origin_machine,
                    qualification_machine=qual_machine,
                    priority=98,
                    existing_proof={
                        "passed": True,
                        "source_sha256": art_sha[:16],
                        "deps_hash": "historical_verified",
                        "params_hash": detail[:64],
                        "corroborated": True,
                        "provenance": art_rel,
                        "detail": detail,
                    },
                    preserve_existing=preserve_existing,
                )
                b_stats["historical_reused"] += 1

        # 2. Vérifieurs natifs prioritaires (P1: 95) avec isolation __file__ via isolated_mirror_subdirs
        for v_rel in brody_inv["native_verifiers"]:
            vf = brody_root / v_rel
            v_sha = _file_sha16(vf)
            mirror_sub = str(vf.parent.relative_to(brody_root)).replace("\\", "/") if vf.parent != brody_root else None
            safety = assess_test_write_safety(vf, brody_root)
            unsafe_no_mirror = (not safety["safe_for_active_worktree"]) and (mirror_sub is None)
            enqueue_qualification(
                q_brody,
                qual_id=f"BRODY-NATIVE-{vf.stem}",
                qual_uid=compute_qualification_uid(
                    source_id=brody_spec["source_id"],
                    source_commit=brody_commit,
                    scenario=v_rel,
                    source_sha256=v_sha,
                    deps_hash="stdlib",
                    exec_context_hash=exec_ctx_hash,
                ),
                scope="Brody",
                command=[harness_py, "-B", v_rel],
                cwd=str(brody_root),
                source_sha256=v_sha,
                deps_hash="stdlib",
                params_hash="pc_fixe_native_verifier_v2",
                exec_context_hash=exec_ctx_hash,
                origin_machine=origin_machine,
                qualification_machine=qual_machine,
                priority=95 if not unsafe_no_mirror else 15,
                authority_required=unsafe_no_mirror,
                authority_granted=not unsafe_no_mirror,
                isolated_copy=True,
                isolated_mirror_subdirs=[mirror_sub] if mirror_sub else None,
                preconditions=["isolated_copy", "isolated_mirror_subdirs" if mirror_sub else "direct_root_checked", "BRODY_MUTATION=FALSE", "KX108_MUTATION=FALSE"],
                preserve_existing=preserve_existing,
            )
            b_stats["native_verifiers"] += 1

        # 3. Tests réels BRODY_X138_R50_PORTABLE sans plafond patrimonial, avec garde écriture worktree
        core_dirs = ("tests/orchestration", "tests/cognition", "tests/memory", "tests/learning", "tests/ir", "tests/translator", "tests/linguistic", "tests/non_sovereignty", "tests/gates", "tests/periphery")
        for idx, tinfo in enumerate(brody_inv["real_tests"]):
            rel = tinfo["rel_path"]
            tf = brody_root / rel
            src_sha = _file_sha16(tf)
            imports = tinfo["third_party_imports"]
            missing = [f"python_pkg:{p}" for p in imports if not b_pkg.get(p, False)]
            unsafe_write = not tinfo["safe_for_active_worktree"]
            deps_hash = hashlib.sha256(",".join(sorted(imports) or ["stdlib"]).encode("utf-8")).hexdigest()[:16]
            uid = compute_qualification_uid(
                source_id=brody_spec["source_id"],
                source_commit=brody_commit,
                scenario=rel,
                source_sha256=src_sha,
                deps_hash=deps_hash,
                exec_context_hash=exec_ctx_hash,
            )
            prio = 90 if rel.startswith(core_dirs) else 70
            if missing or unsafe_write:
                prio = 15
            preconds = ["isolated_copy", "no_global_pip", "no_jarvis_openjarvis_env", "BRODY_MUTATION=FALSE", "KX108_MUTATION=FALSE"]
            if unsafe_write:
                preconds.append("UNSAFE_WRITE_BLOCKED_ON_ACTIVE_WORKTREE:" + ",".join(tinfo["write_risks"]))
            enqueue_qualification(
                q_brody,
                qual_id=f"BRODY-R50-{idx+1:04d}-{tf.stem}",
                qual_uid=uid,
                scope="Brody",
                command=[harness_py, "-B", "-m", "pytest", "-p", "no:cacheprovider", "-q", rel],
                cwd=str(brody_root),
                source_sha256=src_sha,
                deps_hash=deps_hash,
                params_hash="pc_fixe_brody_r50_v1",
                exec_context_hash=exec_ctx_hash,
                origin_machine=origin_machine,
                qualification_machine=qual_machine,
                priority=prio,
                authority_required=unsafe_write,
                authority_granted=not unsafe_write,
                missing_dependencies=missing or None,
                isolated_copy=True,
                preconditions=preconds,
                preserve_existing=preserve_existing,
            )
            if unsafe_write:
                b_stats["unsafe_write_blocked"] += 1
            elif missing:
                b_stats["missing_deps"] += 1
            else:
                b_stats["executable"] += 1

        # 4. Préservation explicite F10_RF, OP32-B, oracles et HOLD fondateur
        for qname in PRESERVED_F10_OP32_QUEUES:
            if brody_inv["preserved_queues"].get(qname):
                enqueue_qualification(
                    q_brody,
                    qual_id=f"BRODY-PRESERVE-{qname.replace('.json', '')}",
                    scope="Brody",
                    command=None,
                    cwd=str(brody_root),
                    source_sha256="preserved_active_queue",
                    priority=10,
                    authority_required=True,
                    authority_granted=False,
                    preconditions=["PRESERVE_F10_RF_AND_OP32B_ACTIVE"],
                    preserve_existing=preserve_existing,
                )
                b_stats["hold_preserved"] += 1

        for hold_id in BRODY_HOLD_FOUNDER_ITEMS:
            enqueue_qualification(
                q_brody,
                qual_id=f"BRODY-HOLD-{hold_id}",
                scope="Brody",
                command=None,
                cwd=str(brody_root),
                source_sha256="founder_hold",
                priority=10,
                authority_required=True,
                authority_granted=False,
                preconditions=["FOUNDER_HOLD_KX108_ONLY"],
                preserve_existing=preserve_existing,
            )
            b_stats["hold_preserved"] += 1

        summary["brody_heritage"] = {
            "source_id": brody_spec["source_id"],
            "scientific_oracle_files": brody_inv["counts"]["scientific_oracle_files"],
            "stats": b_stats,
        }

    # GPS inventorié séparément, raccordements confirmés, campagnes non lancées
    gps_spec = cfg.get("separate_sources", {}).get("GPS_Defense_Aviation")
    if gps_spec:
        gps_root = _resolve_declared_path(gps_spec, home)
        gps_inv = inspect_gps_scope(gps_root, runtime_python=harness_py)
        q_gps = queue_dir / "GPS_Defense_Aviation_queue.json"
        for idx, tinfo in enumerate(gps_inv["tests"]):
            rel = tinfo["rel_path"]
            tf = gps_root / rel
            src_sha = _file_sha16(tf)
            uid = compute_qualification_uid(
                source_id=gps_spec["source_id"],
                source_commit=gps_inv["git"].get("commit") or "unknown",
                scenario=rel,
                source_sha256=src_sha,
                deps_hash="pytest",
                exec_context_hash=exec_ctx_hash,
            )
            enqueue_qualification(
                q_gps,
                qual_id=f"GPS-{idx+1:03d}-{tf.stem}",
                qual_uid=uid,
                scope="GPS_Defense_Aviation",
                command=[harness_py, "-B", "-m", "pytest", "-p", "no:cacheprovider", "-q", rel],
                cwd=str(gps_root),
                source_sha256=src_sha,
                deps_hash="pytest",
                params_hash="gps_inventory_only_v1",
                exec_context_hash=exec_ctx_hash,
                origin_machine=origin_machine,
                qualification_machine=qual_machine,
                priority=50,
                authority_required=True,
                authority_granted=bool(gps_spec.get("execute_campaigns", False)),
                isolated_copy=True,
                preconditions=["GPS_INVENTORY_ONLY", "GPS_CAMPAIGNS_ON_HOLD"],
                preserve_existing=preserve_existing,
            )
        summary["scopes"]["GPS_Defense_Aviation"] = {
            "executable": 0,
            "missing_deps": 0,
            "blocked": len(gps_inv["tests"]),
            "connections_confirmed": gps_inv["connections_confirmed"],
        }

    # Harness_Inter_IA
    q_har = queue_dir / "Harness_Inter_IA_queue.json"
    enqueue_qualification(
        q_har,
        qual_id="HARNESS-CUMULATIVE-142",
        qual_uid=compute_qualification_uid(
            source_id="obsidia-harness-inter-ia",
            source_commit="main",
            scenario="run_prequalification.py",
            source_sha256="harness_prequal",
            deps_hash="harness_venv",
            exec_context_hash=exec_ctx_hash,
        ),
        scope="Harness_Inter_IA",
        command=[harness_py, "-B", "run_prequalification.py", "--max-seconds", "1800"],
        cwd=str(HARNESS_ROOT),
        source_sha256="harness_prequal",
        deps_hash="harness_venv",
        params_hash="pc_fixe_v1",
        exec_context_hash=exec_ctx_hash,
        origin_machine=origin_machine,
        qualification_machine=qual_machine,
        priority=100,
        preserve_existing=preserve_existing,
    )
    summary["scopes"]["Harness_Inter_IA"] = {"executable": 1, "missing_deps": 0, "blocked": 0}
    return summary


def build_all_queues(
    *,
    machine_profile: str | None = None,
    sources_config: pathlib.Path | None = None,
    discovery_path: pathlib.Path | None = None,
    queue_dir: pathlib.Path | None = None,
    preserve_existing: bool = True,
) -> dict[str, Any]:
    """Point d'entrée dynamique : sélectionne PC_FIXE si profil/registre présent, sans écraser les files du portable."""
    default_pc_fixe_cfg = HARNESS_ROOT / "registres" / "pc_fixe_sources.json"
    default_discovery = HARNESS_ROOT / "133_DISCOVERY_PC_FIXE.json"

    if machine_profile is None:
        machine_profile = "PC_FIXE" if (sources_config or default_pc_fixe_cfg.exists() or default_discovery.exists()) else "PORTABLE"

    if machine_profile.upper() == "PC_FIXE":
        cfg_path = sources_config or default_pc_fixe_cfg
        q_dir = queue_dir or (HARNESS_ROOT / "queues" / "PC_FIXE")
        disc_path = discovery_path or (default_discovery if default_discovery.exists() else None)
        return build_pc_fixe_queues(
            sources_config_path=cfg_path,
            queue_dir=q_dir,
            discovery_path=disc_path,
            preserve_existing=preserve_existing,
        )

    raise ValueError(
        f"Profil machine '{machine_profile}' : utiliser --sources-config et --queue-dir explicites pour ne pas écraser les files historiques."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Construit les files de qualification par profil machine (non destructif).")
    parser.add_argument("--machine-profile", default=None, help="Profil machine (ex: PC_FIXE)")
    parser.add_argument("--sources-config", type=pathlib.Path, default=None, help="Fichier JSON de déclaration des sources")
    parser.add_argument("--discovery", type=pathlib.Path, default=None, help="Registre de découverte machine")
    parser.add_argument("--queue-dir", type=pathlib.Path, default=None, help="Dossier cible des files (séparé par machine)")
    parser.add_argument("--no-preserve-existing", action="store_true", help="Ne pas réutiliser les preuves déjà enregistrées")
    args = parser.parse_args()
    res = build_all_queues(
        machine_profile=args.machine_profile,
        sources_config=args.sources_config,
        discovery_path=args.discovery,
        queue_dir=args.queue_dir,
        preserve_existing=not args.no_preserve_existing,
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
