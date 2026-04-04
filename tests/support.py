from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import shutil
import uuid

from tool.manifest import ROOT


@contextmanager
def workspace_dir(prefix: str):
    base = ROOT / "cache" / "test-workspaces"
    base.mkdir(parents=True, exist_ok=True)
    root = base / f"{prefix}-{uuid.uuid4().hex[:8]}"
    root.mkdir(parents=True, exist_ok=True)
    try:
        yield root
    finally:
        shutil.rmtree(root, ignore_errors=True)
