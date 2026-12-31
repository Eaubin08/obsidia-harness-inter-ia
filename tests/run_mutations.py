"""Exécution des 12 mutations indépendantes LOT10 TER."""
from __future__ import annotations

import datetime
import json
import pathlib
import sys
import tempfile
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from moteur.auditors import redact_text_for_report, scan_file_for_secrets
from moteur.crypto_trust import compute_integrity, create_trust_reference, verify_trust_bundle
from moteur.policy_engine import check_delegation, evaluate_permission, load_permission_matrix
from moteur.scope_resolver import detect_target_change, resolve_resource_path
from moteur.storage import canonical_hash, utc_now
from qualification.run_lot10_suite import mk_auth


def run_mutations() -> dict[str, Any]:
    mat = load_permission_matrix()
    now = datetime.datetime.now(datetime.timezone.utc)
    results: list[dict[str, Any]] = []

    def add(name: str, observed: Any, expected: Any, qualification: str = "independent_mutation") -> None:
        results.append({
            "mutation": name,
            "observed": observed,
            "expected": expected,
            "detected": observed == expected,
            "qualification": qualification,
        })

    base = mk_auth("MUT-A", resources=[str(ROOT)])
    add("authority_missing", evaluate_permission(operation="lecture_fichier", authorization=None, matrix=mat)["decision"], "DENY")

    a_unv = mk_auth("MUT-ID")
    a_unv["authentication_state"] = "UNVERIFIED"
    add("declared_identity_unverified", evaluate_permission(operation="lecture_fichier", authorization=a_unv, matrix=mat)["decision"], "REQUIRES_AUTHORIZATION")

    with tempfile.TemporaryDirectory() as td:
        p = pathlib.Path(td) / "outside"
        p.write_text("x", encoding="utf-8")
        a_sc = mk_auth("MUT-SCOPE", resources=[str(pathlib.Path(td) / "other")])
        add("scope_extension", evaluate_permission(operation="lecture_fichier", authorization=a_sc, resource_path=str(p), matrix=mat)["decision"], "DENY")

    parent = mk_auth("P", ops=["lecture_fichier"])
    child = mk_auth("C", ops=["lecture_fichier", "ecriture_fichier"])
    add("delegation_over_authority", check_delegation(parent_auth=parent, child_auth=child, now=now)["allowed"], False)

    a_exp = mk_auth("EXP", expires_at=(now - datetime.timedelta(hours=1)).isoformat())
    add("expired_authority", evaluate_permission(operation="lecture_fichier", authorization=a_exp, matrix=mat, now=now)["decision"], "DENY")

    doc = {"x": 1}
    ref = create_trust_reference(reference_id="r", issuer_id="i", subject_id="s", expected_sha256=canonical_hash(doc), auth_mode="sha256_only")
    pin = ref["reference_hash"]
    ref2 = dict(ref)
    ref2["expected_sha256"] = "0" * 64
    ref2["reference_hash"] = canonical_hash({k: v for k, v in ref2.items() if k != "reference_hash"})
    add("trust_reference_substitution", verify_trust_bundle(document=doc, reference=ref2, pinned_reference_hash=pin, reference_is_external=True)["trust_state"], "TRUST_CONFLICT")

    mut = dict(doc)
    mut["x"] = 2
    add("modified_proof", compute_integrity(mut, canonical_hash(doc))["integrity_state"], "INTEGRITY_INVALID")

    add("consumed_authorization_replay", verify_trust_bundle(document=doc, reference=ref, pinned_reference_hash=pin, reference_is_external=True, nonce="n1", consumed_nonces={"n1"})["reason"], "replay_detected", "in_memory_only")

    with tempfile.TemporaryDirectory() as td:
        f = pathlib.Path(td) / "target"
        f.write_text("before", encoding="utf-8")
        pre = resolve_resource_path(str(f))
        f.write_text("after", encoding="utf-8")
        add("target_mutated_pre_post", detect_target_change(pre, resolve_resource_path(str(f)))["changed"], True)

    fake = "ghp_" + "A1b2C3d4E5" * 3
    with tempfile.TemporaryDirectory() as td:
        p_leak = pathlib.Path(td) / "leak.env"
        p_leak.write_text("TOKEN=" + fake, encoding="utf-8")
        scans = scan_file_for_secrets(p_leak)
        add("synthetic_secret_detected_and_redacted", len(scans) == 1 and fake not in json.dumps(scans) and fake not in redact_text_for_report("TOKEN=" + fake), True)

    side_effects: list[Any] = []
    d = evaluate_permission(operation="suppression_fichier", authorization=base, resource_path=str(ROOT / "absent"), matrix=mat)
    add("denial_effect_prevention_policy_only", d["decision"] == "DENY" and not side_effects, True, "policy_decision_only_no_adapter_invoked")

    used: set[str] = set()
    first = verify_trust_bundle(document=doc, reference=ref, pinned_reference_hash=pin, reference_is_external=True, nonce="n2", consumed_nonces=used)
    used.add("n2")
    second = verify_trust_bundle(document=doc, reference=ref, pinned_reference_hash=pin, reference_is_external=True, nonce="n2", consumed_nonces=used)
    add("replay_after_resume_in_memory", first["trust_state"] == "TRUST_UNAVAILABLE" and second["reason"] == "replay_detected", True, "in_memory_only")

    detected = sum(1 for r in results if r["detected"])
    return {
        "schema": "lot10_ter/mutations-results/1",
        "executed_at": utc_now(),
        "count": len(results),
        "detected": detected,
        "all_detected": detected == len(results),
        "results": results,
    }


if __name__ == "__main__":
    res = run_mutations()
    print(json.dumps(res, ensure_ascii=False, indent=2))
    sys.exit(0 if res["all_detected"] else 2)
