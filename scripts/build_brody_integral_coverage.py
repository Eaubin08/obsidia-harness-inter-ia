"""Construit la couverture intégrale Brody (scénarios AST, unités MERGE01/02, dénominateur 10 états, 0 LLM)."""
from __future__ import annotations

import json
import pathlib
import sys

HARNESS_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(HARNESS_ROOT) not in sys.path:
    sys.path.insert(0, str(HARNESS_ROOT))

from obsidia_tooling.harness.brody_integral_corpus import (
    build_merge_concordance_units,
    build_scenarios_collectable_queue,
    compute_integral_brody_coverage,
)


def main() -> None:
    home = pathlib.Path.home()
    brody_r50 = home / "Desktop" / "BRODY_X138_R50_PORTABLE"
    common_wp = home / "Desktop" / "brody-world-physique-obsidien-" / "brody-wp8001-8080-isolated-20261213"
    downloads = home / "Downloads"

    default_py = str(HARNESS_ROOT / ".venv" / "Scripts" / "python.exe")
    vision_py = str(HARNESS_ROOT / ".venv_vision_py311" / "Scripts" / "python.exe")
    if not pathlib.Path(vision_py).exists():
        vision_py = default_py

    out_dir = HARNESS_ROOT / "queues" / "PC_FIXE" / "brody_integral"
    out_dir.mkdir(parents=True, exist_ok=True)

    scen_sum = build_scenarios_collectable_queue(
        sources=[
            ("BRODY_X138_R50_PORTABLE", brody_r50, "3b4975bc"),
            ("brody-wp8001-8080-isolated-20261213", common_wp, "b0671e8a"),
        ],
        out_queue_path=out_dir / "brody_scenarios_collectable_queue.json",
        default_python=default_py,
        vision_python=vision_py,
    )
    merge_sum = build_merge_concordance_units(
        downloads_root=downloads,
        out_queue_path=out_dir / "brody_merge_concordance_queue.json",
    )
    cov = compute_integral_brody_coverage(
        harness_root=HARNESS_ROOT,
        discovery_path=HARNESS_ROOT / "133_DISCOVERY_PC_FIXE.json",
        scenarios_summary=scen_sum,
        merge_summary=merge_sum,
    )
    (HARNESS_ROOT / "143_ETAT_EXHAUSTIF_COUVERTURE_BRODY.json").write_text(
        json.dumps(cov, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps({
        "ten_state_summary": cov["ten_state_summary"],
        "denominator_complete": cov["denominator_complete"],
        "merge01_by_status": merge_sum["merge01_by_status"],
        "merge02_by_triage": merge_sum["merge02_by_triage"],
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
