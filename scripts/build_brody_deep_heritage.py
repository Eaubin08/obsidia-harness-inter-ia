"""Construit la cartographie profonde (78 familles, organes, contrats) et la capitalisation scientifique Brody, et complète Brody_queue.json (0 LLM)."""
from __future__ import annotations

import json
import pathlib
import sys
from typing import Any

HARNESS_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(HARNESS_ROOT) not in sys.path:
    sys.path.insert(0, str(HARNESS_ROOT))

from obsidia_tooling.harness.deep_heritage_discovery import discover_brody_deep_heritage
from obsidia_tooling.harness.maturity_qualification import enqueue_qualification
from obsidia_tooling.harness.pc_fixe_adapter import compute_qualification_uid


def run_deep_heritage_build(
    *,
    brody_root: pathlib.Path,
    downloads_root: pathlib.Path,
    out_carto: pathlib.Path,
    out_science: pathlib.Path,
    queue_path: pathlib.Path,
) -> dict[str, Any]:
    deep = discover_brody_deep_heritage(brody_root=brody_root, downloads_root=downloads_root)

    carto_payload = {
        "schema": "obsidia/brody-deep-cartography/1",
        "families_78_count": deep["families_78_count"],
        "families_is_ceiling": deep["families_is_ceiling"],
        "transversal_organs_count": deep["transversal_organs_count"],
        "transversal_organs": deep["transversal_organs"],
        "cognitive_chain_stages": deep["cognitive_chain_stages"],
        "pipeline_and_ucr25_matches": deep["pipeline_and_ucr25_matches"],
        "merge_history_00_10": deep["merge_history_00_10"],
        "capabilities_78": deep["capabilities_78"],
    }
    out_carto.write_text(json.dumps(carto_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    science_payload = {
        "schema": "obsidia/brody-deep-scientific/1",
        "scientific_sources_present_count": deep["scientific_sources_present_count"],
        "scientific_sources_missing": deep["scientific_sources_missing"],
        "scientific_sources": deep["scientific_sources"],
        "contracts_status": deep["contracts_status"],
        "ablation_protocol": deep["ablation_protocol"],
        "oracle_six_layers": deep["oracle_six_layers"],
        "cross_coverage_grid": deep["cross_coverage_grid"],
    }
    out_science.write_text(json.dumps(science_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    # Compléter Brody_queue.json (sans reset) avec contrats, expériences, ablations et sources manquantes
    added = {"contracts": 0, "experiments": 0, "ablations": 0, "missing_sci": 0}
    for c in deep["contracts_status"]:
        cid = c["contract_id"]
        enqueue_qualification(
            queue_path,
            qual_id=f"BRODY-CONTRACT-{cid}",
            qual_uid=compute_qualification_uid(
                source_id="brody-contracts",
                source_commit="3b4975bc",
                scenario=cid,
                source_sha256="contract_v1",
                deps_hash="stdlib",
                exec_context_hash="pc_fixe_deep_v1",
            ),
            scope="Brody",
            command=None,
            cwd=str(brody_root),
            source_sha256="contract_v1",
            deps_hash="stdlib",
            params_hash=c["owner_symbol"][:64],
            origin_machine="PC_FIXE",
            qualification_machine="PC_FIXE",
            priority=91,
            deferred=True,
            preconditions=[f"CONTRACT_OWNER:{c['owner_symbol']}", f"STATUS:{c['status']}"],
            preserve_existing=True,
        )
        added["contracts"] += 1

    for src_name, info in deep["scientific_sources"].items():
        if info["status"] == "MISSING":
            enqueue_qualification(
                queue_path,
                qual_id=f"BRODY-SCI-MISSING-{src_name.replace('.', '_')}",
                scope="Brody",
                command=None,
                cwd=str(brody_root),
                source_sha256="missing_no_reconstruction",
                origin_machine="PC_FIXE",
                qualification_machine="PC_FIXE",
                priority=5,
                missing_dependencies=[f"SCIENTIFIC_SOURCE_MISSING:{src_name}"],
                preconditions=["NO_RECONSTRUCTION_IF_MISSING"],
                preserve_existing=True,
            )
            added["missing_sci"] += 1
        elif src_name in ("X88_MANIFEST.json", "X110_MANIFEST.json", "X110_ABLATIONS.csv", "arbres_34.canon.json", "scientific_cross_index.json"):
            enqueue_qualification(
                queue_path,
                qual_id=f"BRODY-SCI-EXP-{src_name.replace('.', '_')}",
                scope="Brody",
                command=None,
                cwd=str(brody_root),
                source_sha256=info["sha256_16"] or "present",
                origin_machine="PC_FIXE",
                qualification_machine="PC_FIXE",
                priority=88,
                existing_proof={
                    "passed": True,
                    "source_sha256": info["sha256_16"] or "present",
                    "deps_hash": "default",
                    "params_hash": "default",
                    "corroborated": True,
                    "provenance": info["path"],
                    "historical_only": True,
                },
                preserve_existing=True,
            )
            added["experiments"] += 1

    for variant in deep["ablation_protocol"]["variants"]:
        enqueue_qualification(
            queue_path,
            qual_id=f"BRODY-ABL-PROTOCOL-{variant}",
            scope="Brody",
            command=None,
            cwd=str(brody_root),
            source_sha256=f"ablation_{variant}",
            origin_machine="PC_FIXE",
            qualification_machine="PC_FIXE",
            priority=86,
            deferred=True,
            preconditions=["PROTOCOL_BASE_A_B_AB", "PAYLOAD_12_14_VS_VISIBLE_2_14_DISTINCT"],
            preserve_existing=True,
        )
        added["ablations"] += 1

    return {
        "out_carto": str(out_carto),
        "out_science": str(out_science),
        "families_78_count": deep["families_78_count"],
        "transversal_organs_count": deep["transversal_organs_count"],
        "pipeline_and_ucr25_matches": len(deep["pipeline_and_ucr25_matches"]),
        "scientific_sources_present": deep["scientific_sources_present_count"],
        "scientific_sources_missing": deep["scientific_sources_missing"],
        "queue_complemented": added,
    }


if __name__ == "__main__":
    res = run_deep_heritage_build(
        brody_root=pathlib.Path(r"C:\Users\Aubin\Desktop\BRODY_X138_R50_PORTABLE"),
        downloads_root=pathlib.Path(r"C:\Users\Aubin\Downloads"),
        out_carto=HARNESS_ROOT / "136_CARTOGRAPHIE_PROFONDE_BRODY_78_FAMILLES.json",
        out_science=HARNESS_ROOT / "137_CAPITALISATION_SCIENTIFIQUE_PROFONDE_BRODY.json",
        queue_path=HARNESS_ROOT / "queues" / "PC_FIXE" / "Brody_queue.json",
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))
