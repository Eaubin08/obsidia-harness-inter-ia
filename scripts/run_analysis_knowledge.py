"""Analyse autonome des résultats existants (0 LLM, sans relance de campagne)."""
from __future__ import annotations

import json
import pathlib
import sys

HARNESS_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(HARNESS_ROOT) not in sys.path:
    sys.path.insert(0, str(HARNESS_ROOT))

from obsidia_tooling.harness.results_knowledge import analyze_existing_results


def main() -> None:
    root = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else HARNESS_ROOT
    machine_id = sys.argv[2] if len(sys.argv) > 2 else "PC_PORTABLE"

    rep = analyze_existing_results(
        queues_dir=(root / "queues" / "PC_FIXE" if machine_id == "PC_FIXE" else root / "queues"),
        campaign_report_path=root / "logs" / ("autonomous_campaign_pc_fixe_report.json" if machine_id == "PC_FIXE" else "autonomous_campaign_report.json"),
        registry_path=root / "113_REGISTRE_CAPITALISATION_CHANTIERS.json",
        machine_id=machine_id,
    )

    triage_doc = {
        "schema": "obsidia/anomaly-triage-queue/1",
        "generated_at": rep["generated_at"],
        "machine_provenance": machine_id,
        "llm_calls": 0,
        "auto_repair_allowed": False,
        "triage_counts": rep["triage_counts"],
        "triage_queues": rep["triage_queues"],
        "pc_fixe_continuity": rep["pc_fixe_continuity"],
    }
    (root / "130_FILE_TRAITEMENT_ANOMALIES.json").write_text(
        json.dumps(triage_doc, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (root / "131_BILAN_SCIENTIFIQUE_RESULTATS_EXISTANTS.json").write_text(
        json.dumps(rep, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    lines = [
        "# BILAN SCIENTIFIQUE DE L EXPLOITATION AUTONOME DES RESULTATS EXISTANTS (0 LLM)",
        "",
        f"- **Machine** : {machine_id} | **Date UTC** : {rep['generated_at']} | **SHA-256** : `{rep['report_sha256']}`",
        f"- **Campagne source** : {rep['campaign_summary']['total_passages']} passages, {rep['campaign_summary']['total_executed_events']} exécutions, {rep['campaign_summary']['total_repeated_reuses']} réutilisations cumulées, {rep['campaign_summary']['total_failed_signals']} signaux d'échec, **0 LLM**.",
        "- **Règle d'honnêteté** : *une file épuisée sur le portable ne constitue jamais une qualification intégrale du patrimoine complet (PC fixe inclus).*",
        "",
        "## 1. Bilan chiffré par chantier",
        "",
        "| Chantier | Qualif. distinctes | Preuves valides | Échecs | Bloqués / Différés | Passages | Réutilisations | Checkpoints |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for sc, st in rep["per_chantier"].items():
        lines.append(
            f"| **{sc}** | {st['total_distinct_qualifications']} | {st['passed_valid_proofs']} | {st['failed']} | {st['blocked_or_deferred']} | {st['campaign_passages']} | {st['campaign_repeated_reuses']} | {st['checkpoint_count']} |"
        )

    lines.extend(["", "## 2. Classification déterministe des échecs et blocages (9 causes)", ""])
    for cause, cnt in rep["grouped_by_cause_counts"].items():
        if cnt > 0:
            lines.append(f"- `{cause}` : **{cnt}**")

    lines.extend(["", "## 3. File de traitement des anomalies (5 catégories, sans réparation auto)", ""])
    for b, cnt in rep["triage_counts"].items():
        lines.append(f"- `{b}` : **{cnt}**")

    lines.extend(["", "## 4. Continuité Portable / Fixe (obligations conservées)", ""])
    for ob in rep["pc_fixe_continuity"]:
        lines.append(f"- `{ob['scope']}` / `{ob['qual_id']}` : {ob['missing_dependencies']} (statut portable: `{ob['portable_status']}`)")

    md = "\n".join(lines) + "\n"
    (root / "132_CHECKPOINT_ANALYSE_RESULTATS.md").write_text(md, encoding="utf-8")
    preuves_bilan = root / "vendor" / "obsidia-preuves-integration" / "capitalisation" / "BILAN_ANALYSE_RESULTATS_EXISTANTS.md"
    preuves_bilan.write_text(md, encoding="utf-8")

    print(
        json.dumps(
            {
                "report_sha256": rep["report_sha256"],
                "campaign_summary": rep["campaign_summary"],
                "triage_counts": rep["triage_counts"],
                "grouped_by_cause_counts": rep["grouped_by_cause_counts"],
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
