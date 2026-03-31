from __future__ import annotations

from pathlib import Path
import os


def python_candidates(root: Path) -> list[Path]:
    if os.name == "nt":
        return [
            root / ".venv" / "Scripts" / "python.exe",
            root / "venv" / "Scripts" / "python.exe",
        ]
    return [
        root / ".venv" / "bin" / "python",
        root / "venv" / "bin" / "python",
    ]


def find_local_python(root: Path) -> Path | None:
    for candidate in python_candidates(root):
        if candidate.exists():
            return candidate
    return None
