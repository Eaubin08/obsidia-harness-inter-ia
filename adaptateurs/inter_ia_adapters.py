"""Adaptateurs Inter-IA (AGY, Claude Code, Codex) sans modification de configuration globale."""
from __future__ import annotations

import pathlib
import shutil
from typing import Any

from moteur.lot14_io_optimizer import optimize_io
from moteur.lot22_quota_router import select_execution_tier
from moteur.storage import canonical_hash, utc_now

SUPPORTED_PROVIDERS = ("agy", "claude_code", "codex")
PROVIDER_CONTEXT_FILENAME = {"agy": "AGENTS.md", "claude_code": "CLAUDE.md", "codex": "AGENTS.md"}
FORBIDDEN_GLOBAL_DIRS = {".claude", ".codex", ".gemini", ".agy", ".antigravity", ".config"}


def write_lab_context_file(provider: str, lab_dir: pathlib.Path, packet: dict[str, Any], projected_text: str) -> dict[str, Any]:
    """Écrit le contexte préparé dans un espace de laboratoire, jamais dans une configuration globale fournisseur."""
    if provider not in SUPPORTED_PROVIDERS:
        raise ValueError(f"Unsupported provider: {provider}")
    resolved = lab_dir.resolve()
    if any(part.lower() in FORBIDDEN_GLOBAL_DIRS for part in resolved.parts) or resolved == pathlib.Path.home().resolve():
        raise PermissionError(f"refused: global provider configuration path {resolved}")
    resolved.mkdir(parents=True, exist_ok=True)
    target = resolved / PROVIDER_CONTEXT_FILENAME[provider]
    body = (
        f"# Contexte Harness pour {provider}\n\n"
        f"- mission: {packet['mission_id']}\n- objectif: {packet['objective']}\n"
        f"- niveau d'exécution: {packet['execution_tier']} (llm_calls={packet['llm_calls']})\n"
        f"- paquet sha256: {packet['packet_sha256']}\n\n## Sortie filtrée (erreurs et codes conservés)\n\n```\n{projected_text}\n```\n"
    )
    target.write_text(body, encoding="utf-8")
    import hashlib
    return {"path": str(target), "bytes": len(body.encode("utf-8")), "sha256": hashlib.sha256(body.encode("utf-8")).hexdigest()}


def detect_provider_cli(provider: str) -> dict[str, Any]:
    """Vérifie la disponibilité en lecture seule d'un binaire CLI sans toucher aux configs globales."""
    if provider not in SUPPORTED_PROVIDERS:
        raise ValueError(f"Unsupported provider: {provider}")
    candidates = {
        "agy": ["agy", "antigravity"],
        "claude_code": ["claude"],
        "codex": ["codex"],
    }[provider]
    found = next((shutil.which(c) for c in candidates if shutil.which(c)), None)
    return {
        "provider": provider,
        "cli_detected": bool(found),
        "cli_path": found,
        "global_config_mutated": False,
    }


def prepare_inter_ia_context_packet(
    *,
    provider: str,
    mission_id: str,
    objective: str,
    raw_diagnostic: str,
    deterministic_available: bool = True,
    remaining_quota_pct: float | None = None,
) -> dict[str, Any]:
    """Prépare un paquet de contexte filtré (LOT14) avec routage A0 prioritaire (LOT22)."""
    if provider not in SUPPORTED_PROVIDERS:
        raise ValueError(f"Unsupported provider: {provider}")
    routing = select_execution_tier(
        deterministic_available=deterministic_available,
        native_specialized_available=True,
        local_model_available=False,
        remaining_quota_pct=remaining_quota_pct,
    )
    filtered = optimize_io(raw_text=raw_diagnostic, returncode=0, mode="B")
    out_txt = filtered.get("output_text", raw_diagnostic)
    packet = {
        "schema": "operational-01/inter-ia-packet/1",
        "provider": provider,
        "mission_id": mission_id,
        "objective": objective,
        "execution_tier": routing["tier"],
        "routing_allowed": routing["allowed"],
        "llm_calls": 0 if routing["tier"] == "deterministic_a0" else 1,
        "context_bytes": len(out_txt.encode("utf-8")),
        "raw_bytes": len(raw_diagnostic.encode("utf-8")),
        "preserved": filtered.get("preservation", {}).get("preserved", False),
        "global_config_mutated": False,
        "created_at": utc_now(),
    }
    packet["packet_sha256"] = canonical_hash({"provider": provider, "mission_id": mission_id, "tier": routing["tier"]})
    return packet
