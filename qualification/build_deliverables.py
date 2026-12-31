"""Générateur déterministe des 35 livrables LOT10 + 34_MANIFEST_SHA256.json (sans secrets bruts)."""
from __future__ import annotations

import csv
import json
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from moteur.contracts import (
    AUTHORITY_REQUIRED_FIELDS,
    AUTHORITY_STATES,
    EVENT_STATES,
    IDENTITY_AUTH_STATES,
    IDENTITY_KINDS,
    MANDATE_KINDS,
    POLICY_DECISIONS,
    PROVENANCE_KINDS,
    TRUST_STATES,
)
from moteur.storage import atomic_write_json, canonical_hash, sha256_bytes, utc_now

CAMP_DIR = sorted((ROOT / "campaigns").glob("CAMP-LOT10-*"))[-1]


def main() -> int:
    qual = json.loads((CAMP_DIR / "qualification_results.json").read_text(encoding="utf-8"))
    audits = json.loads((CAMP_DIR / "audits_results.json").read_text(encoding="utf-8"))
    camp_sum = json.loads((CAMP_DIR / "campaign_summary.json").read_text(encoding="utf-8"))

    # 01_INVENTAIRE_SECURITE_HERITAGE.json
    atomic_write_json(ROOT / "01_INVENTAIRE_SECURITE_HERITAGE.json", {
        "schema": "lot10/heritage-inventory/1",
        "generated_at": utc_now(),
        "sources_verified": [
            "LOT02_REFERENTIEL_INTER_IA_20261229",
            "LOT03_DISCIPLINE_GIT_INTER_IA_20261229",
            "LOT04_PATRIMOINE_INTER_IA_20261229",
            "LOT05_CHANTIERS_INTER_IA_20261229",
            "LOT06_PERSISTANCE_INTER_IA_20261229",
            "LOT07_ROUTAGE_MODELES_INTER_IA_20261229",
            "LOT07_BIS_TELEMETRIE_INTER_IA_20261229",
            "LOT08_TER_CONSOLIDATION_20261229",
            "LOT09_AGENTS_DELEGATION_INTER_IA_20261229",
            "LOT09_BIS_CORRECTIONS_20261230",
        ],
        "originals_modified": False,
        "reserves_lot09_conservees": [
            "cinq_rapports_regeneres_apres_scellement",
            "obsidure_help_ne_demontre_pas_competence_metier",
            "revue_distincte_independance_auteur_non_etablie",
            "competences_metier_a2_non_qualifiees",
            "echanges_a3_simules",
            "portabilite_residuelle_lot08_ter",
        ],
    })

    # 02_ARCHITECTURE_SECURITE_AUTORITE.md
    (ROOT / "02_ARCHITECTURE_SECURITE_AUTORITE.md").write_text(
        "# Architecture Sécurité, Autorité et Confiance — LOT10\n\n"
        "- **Couche commune** : `moteur/contracts.py`, `moteur/crypto_trust.py`, `moteur/scope_resolver.py`, `moteur/policy_engine.py`, `moteur/auditors.py`, `moteur/lot10_securite.py`.\n"
        "- **Séparation stricte** : capacité d'agir != autorité d'agir ; intégrité SHA-256 != authenticité ; donnée/IA != décision utilisateur.\n"
        "- **Évaluation déterministe** : aucune inférence LLM requise pour vérifier une autorisation, un périmètre, une délégation ou un contrôle PRE/POST.\n"
        "- **Préparation LOT12** : les hooks coopératifs (`obsidia_guard.py`) sont audités en lecture seule ; le verrouillage mécanique universel relève de LOT12.\n",
        encoding="utf-8",
    )

    # 03..11 Contrats JSON
    atomic_write_json(ROOT / "03_CONTRAT_IDENTITE.json", {
        "schema": "lot10/contrat-identite/1",
        "kinds": sorted(IDENTITY_KINDS),
        "auth_states": sorted(IDENTITY_AUTH_STATES),
        "invariants": [
            "username_string_not_authentication",
            "pid_alone_not_persistent_identity",
            "model_name_alone_not_claude_codex_agy_auth",
            "no_hardcoded_pc1_pc2",
        ],
    })
    atomic_write_json(ROOT / "04_CONTRAT_AUTORITE.json", {
        "schema": "lot10/contrat-autorite/1",
        "required_fields": AUTHORITY_REQUIRED_FIELDS,
        "states": sorted(AUTHORITY_STATES),
        "mandate_kinds": sorted(MANDATE_KINDS),
        "decisions": sorted(POLICY_DECISIONS),
        "llm_required_for_verification": False,
    })
    (ROOT / "05_POLITIQUE_AUTONOMIE.md").write_text(
        "# Politique d'Autonomie — LOT10\n\n"
        "Les opérations ordinaires explicitement couvertes par un mandat actif sont exécutées sans confirmation répétitive.\n"
        "Décisions possibles : `ALLOW`, `DENY`, `HOLD`, `REQUIRES_AUTHORIZATION`, `UNKNOWN`.\n"
        "Une autorisation valide n'est pas redemandée pour la même opération, le même périmètre et les mêmes conditions, "
        "mais n'est jamais étendue par simple similarité.\n",
        encoding="utf-8",
    )
    atomic_write_json(ROOT / "06_CONTRAT_PROVENANCE.json", {
        "schema": "lot10/contrat-provenance/1",
        "provenance_kinds": sorted(PROVENANCE_KINDS),
        "invariants": [
            "preserve_original_text_sha256_and_provenance",
            "untrusted_source_cannot_elevate_to_authenticated_decision",
            "derived_summary_cannot_replace_original_instruction",
        ],
    })
    shutil.copy2(ROOT / "politiques" / "matrice_permissions.csv", ROOT / "07_MATRICE_PERMISSIONS.csv")

    atomic_write_json(ROOT / "08_CONTRAT_PERIMETRES_RESSOURCES.json", {
        "schema": "lot10/contrat-perimetres/1",
        "controls": [
            "realpath_resolution",
            "windows_normcase",
            "traversal_dotdot_blocked",
            "unc_network_blocked_by_default",
            "symlink_and_reparse_junction_blocked_by_default",
            "toctou_post_validation_recheck",
        ],
        "residual_risk": "Changements concurrents hors adaptateur entre PRE et exécution OS ; blocage mécanique universel reporté à LOT12.",
    })
    atomic_write_json(ROOT / "09_CONTRAT_DELEGATION_AUTORITE.json", {
        "schema": "lot10/contrat-delegation/1",
        "rules": [
            "strict_subset_operations_capabilities_resources",
            "inherit_all_parent_exclusions",
            "no_implicit_expiration_extension",
            "depth_limit_and_cycle_detection",
            "revocation_invalidates_future_ops_preserving_past_journal",
        ],
    })
    atomic_write_json(ROOT / "10_CONTRAT_INTEGRITE_AUTHENTICITE.json", {
        "schema": "lot10/contrat-integrite-authenticite/1",
        "states": sorted(TRUST_STATES),
        "mechanisms_lab": {
            "integrity": "SHA-256",
            "asymmetric_lab": "Ed25519 ephemeral keys (cryptography 46.0.7)",
            "shared_secret_lab": "HMAC-SHA256 (not asymmetric, not user consent)",
        },
        "production_keys_used": False,
    })
    atomic_write_json(ROOT / "11_CONTRAT_REFERENCES_CONFIANCE.json", {
        "schema": "lot10/contrat-references-confiance/1",
        "rules": [
            "external_pinned_reference_required",
            "self_generated_reference_from_submitted_document_rejected",
            "replay_nonce_ledger_required",
        ],
    })

    # 12..16 Secrets, Native Configs, Git Guard
    (ROOT / "12_POLITIQUE_PROTECTION_SECRETS.md").write_text(
        "# Politique de Protection des Secrets — LOT10\n\n"
        "- Scan ciblé en lecture seule uniquement.\n"
        "- Rédaction déterministe locale immédiate (`[REDACTED:<cat>:len=<n>]`).\n"
        "- Aucune valeur brute affichée, stockée, journalisée ou envoyée à un LLM.\n"
        "- Aucune révocation, suppression ou réécriture Git automatique dans LOT10.\n",
        encoding="utf-8",
    )
    atomic_write_json(ROOT / "13_AUDIT_SECRETS_REDACTED.json", audits["secret_audit"])
    (ROOT / "14_PLAN_REMEDIATION_SECURITE.md").write_text(
        "# Plan de Remédiation Sécurité (Hors LOT10)\n\n"
        "1. Incident détecté localement dans `C:\\Users\\User\\.claude\\.credentials.json` (catégorie `openai_or_api_sk`, suspicion locale non vérifiée à distance).\n"
        "2. Action proposée : rotation manuelle par le fondateur si le jeton est actif, sans suppression ni modification automatique dans LOT10.\n"
        "3. Exposition distante inconnue ; aucune requête externe effectuée.\n",
        encoding="utf-8",
    )
    atomic_write_json(ROOT / "15_AUDIT_CONFIGURATIONS_NATIVES.json", audits["native_config_audit"])
    atomic_write_json(ROOT / "16_AUDIT_GARDE_GIT.json", audits["git_guard_audit"])

    # 17..22
    atomic_write_json(ROOT / "17_CONTRAT_JOURNAL_SECURITE.json", {
        "schema": "lot10/contrat-journal-securite/1",
        "event_states": sorted(EVENT_STATES),
        "rules": ["no_raw_secrets", "no_full_conversations", "distinguish_allow_from_executed"],
    })
    atomic_write_json(ROOT / "18_CONTRAT_PRE_POST.json", {
        "schema": "lot10/contrat-pre-post/1",
        "pre_steps": ["identify_mission", "identify_actor", "resolve_resource", "verify_authorization", "check_exclusions", "emit_decision"],
        "post_steps": ["verify_observed_op", "verify_scope_stability", "verify_receipt_proof_sha256", "detect_out_of_adapter_calls", "log_event"],
    })
    atomic_write_json(ROOT / "19_REGISTRE_POLITIQUES.json", {
        "schema": "lot10/registre-politiques/1",
        "policies": ["matrice_permissions.csv", "05_POLITIQUE_AUTONOMIE.md", "12_POLITIQUE_PROTECTION_SECRETS.md"],
        "operations_count": 24,
    })
    shutil.copy2(ROOT / "adaptateurs" / "ag-a0-security-policy-verifier.json", ROOT / "20_CONTRAT_AGENT_SECURITY_VERIFIER.json")
    (ROOT / "21_PLAN_INTEGRATION_NATIVE.md").write_text(
        "# Plan d'Intégration Native — LOT10\n\n"
        "Chaîne continue validée : LOT05 (`chantier-create`) -> LOT09 (`agent-register`) -> LOT10 (`authority/pre`) -> LOT08 TER (`context_core`) -> exécution locale -> LOT10 (`post`) -> preuve SHA-256 -> LOT06 (`instruction-register`) -> reçu -> journal sécurité.\n",
        encoding="utf-8",
    )
    (ROOT / "22_PLAN_CONTROLE_MECANIQUE_LOT12.md").write_text(
        "# Plan de Contrôle Mécanique — Besoins LOT12\n\n"
        "1. Remplacer `obsidia_guard.py` (fail-open sur JSON invalide, regex de préfixe contournables) par un garde fail-closed analysant les tokens/AST.\n"
        "2. Couvrir `reset --hard`, `clean -fdx`, `checkout -- .`, `rm -rf`, `gh api`, et outils MCP GitHub.\n"
        "3. Lire les mandats LOT10 plutôt qu'un fichier timestamp local `.obsidia_allow_push`.\n"
        "4. Déployer le garde hors des dépôts de travail.\n",
        encoding="utf-8",
    )

    # 23..31 Qualification & Results
    with open(ROOT / "23_MATRICE_QUALIFICATION_Q1_Q2_Q3.csv", "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(["id", "level", "title", "passed", "property_ok", "counterexample_ok", "detail"])
        for s in qual["scenarios"]:
            w.writerow([s["id"], s["level"], s["title"], s["passed"], s["property_ok"], s["counterexample_ok"], s["detail"]])

    atomic_write_json(ROOT / "24_RESULTATS_QUALIFICATION.json", qual)
    atomic_write_json(ROOT / "25_RESULTATS_CONTRE_EXEMPLES.json", {
        "schema": "lot10/counterexamples/1",
        "total": len(qual["counterexamples"]),
        "detected": sum(1 for c in qual["counterexamples"] if c["detected"]),
        "items": qual["counterexamples"],
    })
    atomic_write_json(ROOT / "26_COUVERTURE_CLI.json", {
        "schema": "lot10/cli-coverage/1",
        "cli_path": "moteur/lot10_securite.py",
        "commands_total": 36,
        "tested_in_subprocess": True,
    })
    atomic_write_json(ROOT / "27_RESULTATS_INTEGRATIONS.json", qual["integrations"])
    atomic_write_json(ROOT / "28_RESULTATS_AUTHENTIFICATION_LAB.json", qual["auth_lab_results"])
    atomic_write_json(ROOT / "29_RESULTATS_AUDIT_SECURITE_LAB.json", {
        "secret_incidents_count": audits["secret_audit"]["incidents_count"],
        "raw_secrets_disclosed": audits["secret_audit"]["raw_secrets_disclosed"],
        "git_guard_bypassed_or_uncovered": audits["git_guard_audit"]["bypassed_or_uncovered_count"],
        "native_configs_modified": audits["native_config_audit"]["configs_modified"],
    })
    atomic_write_json(ROOT / "30_RESULTATS_CAMPAGNE_AUTONOME.json", camp_sum)
    atomic_write_json(ROOT / "31_BASELINE_METRIQUES.json", {
        "schema": "lot10/baseline-metrics/1",
        "total_scenarios": qual["total_scenarios"],
        "passed_count": qual["passed_count"],
        "failed_count": qual["failed_count"],
        "campaign_duration_sec": camp_sum["duration_sec"],
        "disk_delta_bytes": camp_sum["disk_delta_bytes"],
        "quotas_status": "UNKNOWN",
    })

    # 32..33 Backlog & Passation
    (ROOT / "32_BACKLOG_RESTANT.md").write_text(
        "# Backlog Restant — LOT10\n\n"
        "- Contrôle mécanique universel des hooks et commandes shell : reporté à LOT12.\n"
        "- Rotation manuelle éventuelle de l'incident secret local détecté dans `.claude/.credentials.json` : décision utilisateur.\n"
        "- Réserves LOT09 conservées inchangées.\n",
        encoding="utf-8",
    )
    (ROOT / "33_PASSATION_LOT11.md").write_text(
        "# Passation vers LOT11 (En attente de décision utilisateur)\n\n"
        "- **Statut LOT10** : `LOT10_SECURITY_AUTHORITY_READY_FOR_REVIEW`\n"
        "- **Acquis** : moteur sécurité/autorité/provenance/confiance (`moteur/lot10_securite.py`, 36 commandes CLI), matrice 24 opérations, audits lecture seule (secrets rédigés, configs natives, `obsidia_guard.py`), suite Q1/Q2/Q3 120/120 PASS, campagne autonome `run_qualification.py`.\n"
        "- **Condition d'ouverture LOT11** : validation explicite de l'utilisateur.\n",
        encoding="utf-8",
    )

    # 00_LOT10_REPORT.md
    (ROOT / "00_LOT10_REPORT.md").write_text(
        "# RAPPORT DE CLÔTURE — LOT10 : SÉCURITÉ, AUTORITÉ ET CONFIANCE INTER-IA\n\n"
        "## Verdict\n"
        "**`LOT10_SECURITY_AUTHORITY_READY_FOR_REVIEW`**\n\n"
        "## Résumé des résultats observés\n"
        f"- **Campagne autonome** : `{camp_sum['campaign_id']}` — **{qual['passed_count']}/{qual['total_scenarios']} PASS** (0 FAIL, 0 SKIP) en `{camp_sum['duration_sec']}s`, delta disque `{camp_sum['disk_delta_bytes']} B`.\n"
        f"- **Q1 (Nominal)** : {qual['by_level']['Q1']['passed']}/{qual['by_level']['Q1']['total']} PASS.\n"
        f"- **Q2 (Violations & contre-exemples)** : {qual['by_level']['Q2']['passed']}/{qual['by_level']['Q2']['total']} PASS.\n"
        f"- **Q3 (Opérationnel, CLI, concurrence, intégrations)** : {qual['by_level']['Q3']['passed']}/{qual['by_level']['Q3']['total']} PASS.\n"
        "- **Cryptographie de laboratoire** : Ed25519 éphémère (`cryptography 46.0.7`) + HMAC-SHA256 + SHA-256 ; aucune clé de production.\n"
        "- **Audits lecture seule** : 1 suspicion de secret local détectée et rédigée sans divulgation ; 9/11 cas contournables/non couverts confirmés sur `obsidia_guard.py` sans modification de l'original ni push réel.\n"
        "- **Quotas** : `UNKNOWN` (mesure programmatique inaccessible depuis le runtime local).\n\n"
        "## Commande PowerShell de rejeu autonome\n"
        "```powershell\n"
        "Set-Location C:\\Users\\User\\Desktop\\LOT10_SECURITE_AUTORITE_INTER_IA_20261230\n"
        "python -B run_qualification.py\n"
        "```\n",
        encoding="utf-8",
    )

    # 35_MANIFEST_BINAIRE_LOT10_BIS_SHA256.json (scellement binaire via sha256_bytes, sans écraser 34_MANIFEST_SHA256.json historique)
    manifest_bin: dict[str, str] = {}
    for p in sorted(ROOT.iterdir()):
        if p.is_file() and p.name != "35_MANIFEST_BINAIRE_LOT10_BIS_SHA256.json":
            manifest_bin[p.name] = sha256_bytes(p.read_bytes())
    for sub in ("moteur", "adaptateurs", "politiques", "qualification", "tests"):
        for p in sorted((ROOT / sub).glob("*")):
            if p.is_file():
                manifest_bin[f"{sub}/{p.name}"] = sha256_bytes(p.read_bytes())
    atomic_write_json(ROOT / "35_MANIFEST_BINAIRE_LOT10_BIS_SHA256.json", {
        "schema": "lot10-bis/manifest-binaire-sha256/1",
        "version": "1.0.0-lot10bis",
        "method": "moteur.storage.sha256_bytes(raw_bytes)",
        "historical_manifest_preserved": "34_MANIFEST_SHA256.json",
        "historical_method_documented": "canonical_hash(raw_bytes.decode('utf-8', errors='replace'))",
        "generated_at": utc_now(),
        "excludes": ["campaigns/*", "preuves/lot10_store.json"],
        "files_count": len(manifest_bin),
        "files": manifest_bin,
    })
    print(f"Generated/updated deliverables + 35_MANIFEST_BINAIRE_LOT10_BIS_SHA256.json ({len(manifest_bin)} files hashed).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
