"""Construit les files de qualifications exécutables par chantier à partir des sources réelles locales (0 LLM)."""
from __future__ import annotations

import hashlib
import json
import pathlib
import sys

HARNESS_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(HARNESS_ROOT) not in sys.path:
    sys.path.insert(0, str(HARNESS_ROOT))

from obsidia_tooling.harness.maturity_qualification import enqueue_qualification


def _file_sha16(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def _discover_tests(base_dir: pathlib.Path, sub_rel: str | None = None, limit: int | None = None) -> list[pathlib.Path]:
    search_root = (base_dir / sub_rel) if sub_rel else base_dir
    if not search_root.is_dir():
        return []
    found: list[pathlib.Path] = []
    for p in sorted(search_root.rglob("test_*.py")):
        parts = set(p.parts)
        if parts & {".venv", ".git", "__pycache__", "node_modules", ".pytest_cache"}:
            continue
        found.append(p)
        if limit is not None and len(found) >= limit:
            break
    return found


def _reset_queue(queue_path: pathlib.Path) -> None:
    if queue_path.exists():
        queue_path.unlink()


def build_all_queues() -> dict[str, dict[str, int]]:
    home = pathlib.Path.home()
    desktop = home / "Desktop"
    harness_py = str(HARNESS_ROOT / ".venv" / "Scripts" / "python.exe")
    if not pathlib.Path(harness_py).exists():
        harness_py = sys.executable

    queues_dir = HARNESS_ROOT / "queues"
    queues_dir.mkdir(parents=True, exist_ok=True)
    summary: dict[str, dict[str, int]] = {}

    # 1. Universal World Graph (chantier principal local portable)
    uwg_dir = desktop / "universal-world-graph"
    q_uwg = queues_dir / "Universal_World_Graph_queue.json"
    _reset_queue(q_uwg)
    uwg_py = str(uwg_dir / ".venv" / "Scripts" / "python.exe")
    if not pathlib.Path(uwg_py).exists():
        uwg_py = harness_py
    uwg_tests = _discover_tests(uwg_dir, "tests")
    for idx, tf in enumerate(uwg_tests):
        rel = str(tf.relative_to(uwg_dir))
        enqueue_qualification(
            q_uwg,
            qual_id=f"UWG-{idx+1:03d}-{tf.stem}",
            scope="Universal_World_Graph",
            command=[uwg_py, "-B", "-m", "pytest", "-p", "no:cacheprovider", "-q", rel],
            cwd=str(uwg_dir),
            source_sha256=_file_sha16(tf),
            priority=95,
            isolated_copy=False,
            preconditions=["universal-world-graph_local_present"],
        )
    summary["Universal_World_Graph"] = {"executable": len(uwg_tests), "deferred_or_blocked": 0}

    # 2. Education (périmètre partiel local + obligation explicite PC fixe)
    edu_dir = desktop / "OBSIDIA_WP_EDUCATION_R00_20261224"
    q_edu = queues_dir / "Education_queue.json"
    _reset_queue(q_edu)
    edu_tests = _discover_tests(edu_dir, "education")
    for idx, tf in enumerate(edu_tests):
        rel = str(tf.relative_to(edu_dir))
        enqueue_qualification(
            q_edu,
            qual_id=f"EDU-{idx+1:03d}-{tf.stem}",
            scope="Education",
            command=[harness_py, "-B", "-m", "pytest", "-p", "no:cacheprovider", "-q", rel],
            cwd=str(edu_dir),
            source_sha256=_file_sha16(tf),
            priority=85,
            isolated_copy=True,
            preconditions=["isolated_copy", "OBSIDIA_WP_EDUCATION_R00_20261224_local_present"],
        )
    enqueue_qualification(
        q_edu,
        qual_id="EDU-PC-FIXE-PATRIMOINE-PRINCIPAL",
        scope="Education",
        command=None,
        cwd=None,
        source_sha256="pc_fixe_education_principal",
        priority=10,
        deferred=True,
        missing_dependencies=["PC_FIXE_EDUCATION_PRINCIPAL_NON_DISPONIBLE_SUR_PORTABLE"],
    )
    summary["Education"] = {"executable": len(edu_tests), "deferred_or_blocked": 1}

    # 3. Brody (versions locales accessibles sur portable en copie isolée + obligation PC fixe)
    brody_dir = desktop / "BRODY_X138"
    q_brody = queues_dir / "Brody_queue.json"
    _reset_queue(q_brody)
    brody_tests = (
        _discover_tests(brody_dir, "apps/openjarvis_obsidia_bridge/tests")
        + _discover_tests(brody_dir, "combinatorial_coverage_layer")
        + [p for p in [brody_dir / "tests" / "stress_test_gps_spoofing.py"] if p.exists()]
    )
    for idx, tf in enumerate(brody_tests):
        rel = str(tf.relative_to(brody_dir))
        enqueue_qualification(
            q_brody,
            qual_id=f"BRODY-LOCAL-{idx+1:03d}-{tf.stem}",
            scope="Brody",
            command=[harness_py, "-B", "-m", "pytest", "-p", "no:cacheprovider", "-q", rel],
            cwd=str(brody_dir),
            source_sha256=_file_sha16(tf),
            priority=80,
            isolated_copy=True,
            preconditions=["isolated_copy", "BRODY_MUTATION=FALSE"],
        )
    enqueue_qualification(
        q_brody,
        qual_id="BRODY-PC-FIXE-TRAVAUX-RECENTS",
        scope="Brody",
        command=None,
        cwd=None,
        source_sha256="pc_fixe_brody_recent",
        priority=10,
        deferred=True,
        missing_dependencies=["PC_FIXE_BRODY_PRINCIPAL_RECENT"],
    )
    summary["Brody"] = {"executable": len(brody_tests), "deferred_or_blocked": 1}

    # 4. Obsidure (sources locales présentes en copie isolée + dépendance dépôt distant)
    obs_dir = desktop / "OBSIDIA_REORGANISATION" / "OBSIDURE" / "SOURCES_GIT_WORKTREES" / "G575_OBSIDURE_PC2_VERIFY"
    q_obs = queues_dir / "Obsidure_queue.json"
    _reset_queue(q_obs)
    obs_tests = (
        _discover_tests(obs_dir, "periphery")
        + _discover_tests(obs_dir, "combinatorial_coverage_layer")
    )
    for idx, tf in enumerate(obs_tests):
        rel = str(tf.relative_to(obs_dir))
        enqueue_qualification(
            q_obs,
            qual_id=f"OBSIDURE-{idx+1:03d}-{tf.stem}",
            scope="Obsidure",
            command=[harness_py, "-B", "-m", "pytest", "-p", "no:cacheprovider", "-q", rel],
            cwd=str(obs_dir),
            source_sha256=_file_sha16(tf),
            priority=80,
            isolated_copy=True,
            preconditions=["isolated_copy", "G575_OBSIDURE_PC2_VERIFY_local_present"],
        )
    enqueue_qualification(
        q_obs,
        qual_id="OBSIDURE-REMOTE-REPO-SYNC",
        scope="Obsidure",
        command=None,
        cwd=None,
        source_sha256="obsidia_obsidure_remote",
        priority=10,
        missing_dependencies=["Eaubin08/obsidia-obsidure_local_clone"],
    )
    summary["Obsidure"] = {"executable": len(obs_tests), "deferred_or_blocked": 1}

    # 5. P1 (protégé pendant le run actif)
    q_p1 = queues_dir / "P1_queue.json"
    _reset_queue(q_p1)
    enqueue_qualification(
        q_p1,
        qual_id="P1-ACTIVE-CAMPAIGN-PROTECTED",
        scope="P1",
        command=None,
        cwd=str(home / "OBSIDIA_CONSOLIDATION_P1_TMP"),
        source_sha256="p1_active_protected",
        priority=95,
        authority_required=True,
        authority_granted=False,
        preconditions=["OTHER_RUNS_INTERRUPTED=FALSE", "KX108_MUTATION=FALSE"],
    )
    summary["P1"] = {"executable": 0, "deferred_or_blocked": 1}

    # 6. Harness Inter-IA
    q_har = queues_dir / "Harness_Inter_IA_queue.json"
    if not q_har.exists():
        enqueue_qualification(
            q_har,
            qual_id="HARNESS-CUMULATIVE-142",
            scope="Harness_Inter_IA",
            command=[harness_py, "-B", "run_prequalification.py", "--max-seconds", "1800"],
            cwd=str(HARNESS_ROOT),
            source_sha256="harness_prequal",
            priority=100,
        )
    summary["Harness_Inter_IA"] = {"executable": 1, "deferred_or_blocked": 0}
    return summary


if __name__ == "__main__":
    print(json.dumps(build_all_queues(), indent=2, ensure_ascii=False))
