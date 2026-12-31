"""Actualise l'inventaire des lanceurs dans 00_GUIDE_LANCEURS_AUTONOMES.md et le copie sur le Bureau (0 LLM)."""
from __future__ import annotations

import pathlib
import shutil

HARNESS_ROOT = pathlib.Path(__file__).resolve().parents[1]
GUIDE_PATH = HARNESS_ROOT / "00_GUIDE_LANCEURS_AUTONOMES.md"
DESKTOP_GUIDE_PATH = pathlib.Path.home() / "Desktop" / "00_GUIDE_LANCEURS_AUTONOMES.md"
START_MARKER = "<!-- AUTO_LAUNCHERS_INVENTORY_START -->"
END_MARKER = "<!-- AUTO_LAUNCHERS_INVENTORY_END -->"


def update_guide() -> dict[str, object]:
    ps1_files = sorted(
        [
            str(p.relative_to(HARNESS_ROOT)).replace("\\", "/")
            for folder in ("scripts", "qualification")
            for p in (HARNESS_ROOT / folder).glob("*.ps1")
        ]
    )
    block_lines = [
        START_MARKER,
        "",
        "## 7. Inventaire automatique des scripts PowerShell détectés",
        "",
    ]
    for rel in ps1_files:
        block_lines.append(f"- `{rel}`")
    block_lines.extend(["", END_MARKER])
    block = "\n".join(block_lines)

    text = GUIDE_PATH.read_text(encoding="utf-8")
    if START_MARKER in text and END_MARKER in text:
        before = text.split(START_MARKER)[0]
        after = text.split(END_MARKER, 1)[1]
        new_text = before + block + after
    else:
        new_text = text.rstrip() + "\n\n" + block + "\n"

    GUIDE_PATH.write_text(new_text, encoding="utf-8")
    shutil.copy2(GUIDE_PATH, DESKTOP_GUIDE_PATH)
    return {
        "guide": str(GUIDE_PATH),
        "desktop_copy": str(DESKTOP_GUIDE_PATH),
        "ps1_count": len(ps1_files),
        "ps1_files": ps1_files,
    }


if __name__ == "__main__":
    import json
    print(json.dumps(update_guide(), indent=2, ensure_ascii=False))
