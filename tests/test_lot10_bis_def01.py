"""Tests de vérification LOT10 BIS (DEF01 manifestes binaires & UTF-8 invalide, DEF02 S102, DEF03 contre-exemples)."""
from __future__ import annotations

import json
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from moteur.auditors import run_git_guard_audit, run_native_config_audit
from moteur.storage import canonical_hash, sha256_bytes


def run_def01_tests() -> dict:
    # 1. Test octets UTF-8 invalides : errors="replace" rend les octets indistinguables, sha256_bytes les distingue
    b1 = b"LOT10\x80\x81\x82DATA"
    b2 = b"LOT10\xfe\xff\xfdDATA"
    legacy_h1 = canonical_hash(b1.decode("utf-8", errors="replace"))
    legacy_h2 = canonical_hash(b2.decode("utf-8", errors="replace"))
    bin_h1 = sha256_bytes(b1)
    bin_h2 = sha256_bytes(b2)
    utf8_invalid_collision_in_legacy = (legacy_h1 == legacy_h2)
    utf8_invalid_distinguished_by_binary = (bin_h1 != bin_h2)

    # 2. Vérifier la correspondance du manifeste historique 34_MANIFEST_SHA256.json
    hist_path = ROOT / "34_MANIFEST_SHA256.json"
    hist = json.loads(hist_path.read_text(encoding="utf-8"))
    hist_files = hist.get("files", {})
    hist_matched = 0
    hist_modified_in_lot10bis = []
    for rel, expected in hist_files.items():
        fp = ROOT / rel
        if not fp.exists():
            continue
        actual_hist = canonical_hash(fp.read_bytes().decode("utf-8", errors="replace"))
        if actual_hist == expected:
            hist_matched += 1
        else:
            hist_modified_in_lot10bis.append(rel)

    # 3. Vérifier le manifeste binaire désigné dans 05_CONTRAT_DISTRIBUTION.json
    contract_p = ROOT / "05_CONTRAT_DISTRIBUTION.json"
    designated = None
    if contract_p.exists():
        designated = (json.loads(contract_p.read_text(encoding="utf-8")).get("designated_manifest") or "").strip() or None
    if designated and (ROOT / designated).exists():
        bin_path = ROOT / designated
    else:
        bin_path = ROOT / ("21_MANIFEST_SHA256.json" if (ROOT / "21_MANIFEST_SHA256.json").exists() else "16_MANIFEST_SHA256.json")
    bin_m = json.loads(bin_path.read_text(encoding="utf-8"))
    bin_files = bin_m.get("files", {})
    bin_matched = 0
    bin_mismatches = []
    for rel, expected in bin_files.items():
        fp = ROOT / rel
        if not fp.exists():
            bin_mismatches.append({"file": rel, "reason": "missing"})
            continue
        actual_bin = sha256_bytes(fp.read_bytes())
        if actual_bin == expected:
            bin_matched += 1
        else:
            bin_mismatches.append({"file": rel, "reason": "hash_mismatch"})

    # 4. Vérifier le manifeste binaire de la dernière campagne (si présente)
    camp_dirs = sorted((ROOT / "campaigns").glob("CAMP-LOT10*"))
    latest_camp_id = None
    if camp_dirs:
        latest_camp = camp_dirs[-1]
        latest_camp_id = latest_camp.name
        cm_path = latest_camp / "campaign_manifest_sha256.json"
        if cm_path.exists():
            camp_m = json.loads(cm_path.read_text(encoding="utf-8"))
            camp_files = camp_m.get("files") if isinstance(camp_m.get("files"), dict) else camp_m
            camp_bin_ok = all(
                sha256_bytes((latest_camp / fname).read_bytes()) == expected
                for fname, expected in camp_files.items()
            )
        else:
            camp_bin_ok = True
    else:
        camp_bin_ok = True

    # 5. Vérifier détection modification binaire sur copie isolée
    with tempfile.TemporaryDirectory() as td:
        tmp_f = pathlib.Path(td) / "bin_sample.bin"
        tmp_f.write_bytes(b1)
        h_orig = sha256_bytes(tmp_f.read_bytes())
        tmp_f.write_bytes(b2)
        h_mut = sha256_bytes(tmp_f.read_bytes())
        binary_mutation_detected = (h_orig != h_mut)

    return {
        "utf8_invalid_collision_in_legacy": utf8_invalid_collision_in_legacy,
        "utf8_invalid_distinguished_by_binary": utf8_invalid_distinguished_by_binary,
        "binary_mutation_detected": binary_mutation_detected,
        "historical_manifest_total": len(hist_files),
        "historical_unchanged_matched": hist_matched,
        "historical_modified_in_lot10bis": hist_modified_in_lot10bis,
        "binary_manifest_total": len(bin_files),
        "binary_manifest_matched": bin_matched,
        "binary_manifest_mismatches": bin_mismatches,
        "latest_campaign_id": latest_camp_id,
        "campaign_binary_manifest_ok": camp_bin_ok,
        "all_ok": (
            utf8_invalid_collision_in_legacy
            and utf8_invalid_distinguished_by_binary
            and binary_mutation_detected
            and bin_matched == len(bin_files)
            and len(bin_mismatches) == 0
            and camp_bin_ok
        ),
    }


if __name__ == "__main__":
    res = run_def01_tests()
    print(json.dumps(res, indent=2, ensure_ascii=False))
    sys.exit(0 if res["all_ok"] else 1)
