"""Optimiseur déterministe des entrées/sorties LOT14 (modes A-F, conservation stricte et mutualisation RTK)."""
from __future__ import annotations

import os
import pathlib
import re
import subprocess
import time
from typing import Any

from moteur.storage import sha256_bytes, utc_now

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_RTK_BIN = ROOT / "vendor" / "rtk" / ("rtk.exe" if os.name == "nt" else "rtk")

MODES = ("A", "B", "C", "D", "E", "F")

NON_TRANSFORMABLE_KINDS = frozenset({
    "contract",
    "scientific_source",
    "evaluation_corpus",
    "oracle",
    "manifest",
    "cryptographic_proof",
    "learning_data",
    "checkpoint",
    "original_instruction",
    "raw_qualification_result",
})

CRITICAL_LINE_RE = re.compile(
    r"(ERROR|Traceback|Exception|FAIL|DENY|HOLD|BLOCKED|SKIP|WARNING|FATAL|AssertionError|CAMP-|proof_sha256|receipt|OB-|AUTH-)",
    re.IGNORECASE,
)


def rtk_available(rtk_bin: pathlib.Path | None = None) -> bool:
    p = rtk_bin or DEFAULT_RTK_BIN
    return p.is_file()


def verify_preservation(*, raw_text: str, returncode: int, optimized_text: str, is_raw_mode: bool = False) -> dict[str, Any]:
    """Vérifie qu'aucune information obligatoire (code de sortie, erreurs, preuves, IDs) n'a disparu."""
    missing: list[str] = []
    if (not is_raw_mode) and returncode != 0 and f"rc={returncode}" not in optimized_text and str(returncode) not in optimized_text:
        missing.append(f"returncode:{returncode}")

    critical_lines = [ln.strip() for ln in raw_text.splitlines() if CRITICAL_LINE_RE.search(ln)]
    for cl in critical_lines[:40]:
        # Check key token presence
        m = CRITICAL_LINE_RE.search(cl)
        tok = m.group(1) if m else cl[:24]
        if tok.lower() not in optimized_text.lower():
            missing.append(f"critical_marker:{tok}")
            break

    # Interdiction absolue de transformer un échec en PASS
    raw_has_fail = returncode != 0 or ("FAIL" in raw_text and "FAIL=0" not in raw_text)
    if raw_has_fail and "PASS" in optimized_text and "FAIL" not in optimized_text and returncode != 0:
        missing.append("false_pass_detected")

    return {
        "preserved": len(missing) == 0,
        "missing": missing,
        "critical_lines_detected": len(critical_lines),
    }


def _invoke_rtk_pipe(raw_text: str, *, rtk_bin: pathlib.Path | None = None, timeout: float = 10.0) -> dict[str, Any]:
    bin_path = rtk_bin or DEFAULT_RTK_BIN
    if not bin_path.is_file():
        return {"ok": False, "reason": "rtk_unavailable", "stdout": ""}
    try:
        p = subprocess.run(
            [str(bin_path), "pipe"],
            input=raw_text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        if p.returncode != 0:
            return {"ok": False, "reason": f"rtk_nonzero_exit:{p.returncode}", "stdout": p.stdout}
        return {"ok": True, "reason": "rtk_ok", "stdout": p.stdout}
    except Exception as exc:
        return {"ok": False, "reason": f"rtk_error:{exc}", "stdout": ""}


def _native_compact_lines(raw_text: str, *, returncode: int) -> str:
    """Sélection déterministe native (LOT08_TER / LOT13) conservant erreurs, preuves et en-tête/pied."""
    lines = raw_text.splitlines()
    if len(lines) <= 12:
        body = raw_text
    else:
        kept: list[str] = []
        seen: set[str] = set()
        for ln in lines[:3] + [l for l in lines if CRITICAL_LINE_RE.search(l)] + lines[-3:]:
            if ln not in seen:
                seen.add(ln)
                kept.append(ln)
        body = "\n".join(kept)
    prefix = f"[rc={returncode}] " if returncode != 0 else ""
    return prefix + body


def optimize_io(
    *,
    raw_text: str,
    returncode: int = 0,
    mode: str = "E",
    artifact_kind: str = "command_output",
    rtk_bin: pathlib.Path | None = None,
    force_preserve_fail_for_test: bool = False,
) -> dict[str, Any]:
    """Optimise une sortie selon le mode A-F tout en gardant la preuve brute et la conservation."""
    if mode not in MODES:
        raise ValueError(f"unknown_mode:{mode}")

    t_wall0 = time.perf_counter()
    t_cpu0 = time.process_time()

    raw_bytes = raw_text.encode("utf-8", errors="replace")
    raw_sha = sha256_bytes(raw_bytes)
    raw_len = len(raw_bytes)

    # Exclusion par défaut de toute transformation destructive sur les artefacts protégés
    if artifact_kind in NON_TRANSFORMABLE_KINDS and mode in ("B", "C", "D", "F"):
        wall_ms = round((time.perf_counter() - t_wall0) * 1000.0, 3)
        cpu_ms = round((time.process_time() - t_cpu0) * 1000.0, 3)
        return {
            "schema": "lot14/io-optimization-result/1",
            "mode_requested": mode,
            "mode_applied": "A",
            "artifact_kind": artifact_kind,
            "transformation_refused": True,
            "reason": f"protected_artifact_kind:{artifact_kind}",
            "returncode": returncode,
            "raw_sha256": raw_sha,
            "raw_accessible": True,
            "output_text": raw_text,
            "preservation": {"preserved": True, "missing": []},
            "metrics": {
                "bytes_read": raw_len,
                "bytes_retained": raw_len,
                "bytes_transmitted_to_llm": raw_len if mode != "E" else 0,
                "reduction_rate": 0.0,
                "wall_ms": wall_ms,
                "cpu_ms": cpu_ms,
                "credits_saved": "UNKNOWN",
            },
            "authority_conferred": "NONE",
            "executed_at": utc_now(),
        }

    applied_mode = mode
    fallback_reason: str | None = None
    candidate_text = raw_text

    if mode == "A":
        candidate_text = raw_text
    elif mode == "B":
        candidate_text = _native_compact_lines(raw_text, returncode=returncode)
    elif mode == "C":
        rtk_res = _invoke_rtk_pipe(raw_text, rtk_bin=rtk_bin)
        if rtk_res["ok"] and rtk_res["stdout"].strip():
            candidate_text = (f"[rc={returncode}] " if returncode != 0 else "") + rtk_res["stdout"]
        else:
            applied_mode = "B"
            fallback_reason = rtk_res["reason"]
            candidate_text = _native_compact_lines(raw_text, returncode=returncode)
    elif mode == "D":
        native_sel = _native_compact_lines(raw_text, returncode=returncode)
        rtk_res = _invoke_rtk_pipe(native_sel, rtk_bin=rtk_bin)
        if rtk_res["ok"] and rtk_res["stdout"].strip():
            candidate_text = (f"[rc={returncode}] " if returncode != 0 else "") + rtk_res["stdout"]
        else:
            applied_mode = "B"
            fallback_reason = rtk_res["reason"]
            candidate_text = native_sel
    elif mode == "E":
        candidate_text = _native_compact_lines(raw_text, returncode=returncode)
    elif mode == "F":
        candidate_text = _native_compact_lines(raw_text, returncode=returncode)

    if force_preserve_fail_for_test:
        candidate_text = "PASS_MASKED"

    pres = verify_preservation(raw_text=raw_text, returncode=returncode, optimized_text=candidate_text, is_raw_mode=(applied_mode == "A"))
    if not pres["preserved"]:
        # Fallback immédiat à la sortie brute si une information obligatoire a été perdue
        applied_mode = "A_FALLBACK_RAW"
        fallback_reason = f"preservation_failed:{pres['missing']}"
        candidate_text = raw_text
        pres = verify_preservation(raw_text=raw_text, returncode=returncode, optimized_text=candidate_text, is_raw_mode=True)

    out_bytes = candidate_text.encode("utf-8", errors="replace")
    out_len = len(out_bytes)
    transmitted = 0 if mode == "E" else out_len
    reduction = round(max(0.0, 1.0 - (transmitted / raw_len)) if raw_len > 0 else 0.0, 4)

    wall_ms = round((time.perf_counter() - t_wall0) * 1000.0, 3)
    cpu_ms = round((time.process_time() - t_cpu0) * 1000.0, 3)

    return {
        "schema": "lot14/io-optimization-result/1",
        "mode_requested": mode,
        "mode_applied": applied_mode,
        "fallback_reason": fallback_reason,
        "artifact_kind": artifact_kind,
        "transformation_refused": False,
        "returncode": returncode,
        "raw_sha256": raw_sha,
        "raw_accessible": True,
        "output_text": candidate_text,
        "preservation": pres,
        "metrics": {
            "bytes_read": raw_len,
            "bytes_retained": out_len,
            "bytes_transmitted_to_llm": transmitted,
            "reduction_rate": reduction,
            "wall_ms": wall_ms,
            "cpu_ms": cpu_ms,
            "credits_saved": "UNKNOWN",
        },
        "authority_conferred": "NONE",
        "executed_at": utc_now(),
    }
