from __future__ import annotations

from pathlib import Path
import tomllib


ROOT = Path(__file__).resolve().parent.parent
MANIFEST_DIR = ROOT / "manifests"


def load_toml(name: str) -> dict:
    with (MANIFEST_DIR / name).open("rb") as handle:
        return tomllib.load(handle)


def load_tools_manifest() -> dict:
    return load_toml("tools.toml")


def load_languages_manifest() -> dict:
    return load_toml("languages.toml")


def load_nvim_manifest() -> dict:
    return load_toml("nvim.toml")


def load_sources_manifest() -> dict:
    return load_toml("sources.toml")
