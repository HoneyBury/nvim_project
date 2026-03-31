from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path

from tool.manifest import ROOT, load_nvim_manifest
from tool.platform.system import SystemInfo, command_exists


@dataclass(frozen=True)
class ConfigHealth:
    state: str
    detail: str


@dataclass(frozen=True)
class PluginHealth:
    state: str
    detail: str


@dataclass(frozen=True)
class MasonHealth:
    state: str
    detail: str


def inspect_config_health(system_info: SystemInfo) -> ConfigHealth:
    source = ROOT / "nvim"
    target = system_info.nvim_config_target
    lockfile = source / "lazy-lock.json"

    if not source.exists():
        return ConfigHealth("broken", f"Source config directory is missing: {source}")

    if target.is_symlink():
        try:
            if target.resolve() == source.resolve():
                if lockfile.exists():
                    return ConfigHealth("ok", f"Config is linked and lockfile is present at {lockfile}")
                return ConfigHealth("warn", "Config is linked, but lazy-lock.json has not been generated yet")
        except OSError:
            return ConfigHealth("warn", f"Config target exists but could not be resolved: {target}")
        return ConfigHealth("warn", f"Config target points somewhere else: {target}")

    if target.exists():
        return ConfigHealth("warn", f"Config target exists but is not linked to this project: {target}")

    return ConfigHealth("warn", f"Config is not linked yet. Expected target: {target}")


def inspect_plugin_health() -> PluginHealth:
    manifest = load_nvim_manifest()
    lockfile = ROOT / manifest["plugins"]["lockfile"]
    expected = set(manifest["plugins"].get("expected", []))
    if not lockfile.exists():
        return PluginHealth("warn", f"Plugin lockfile is missing: {lockfile}")
    try:
        payload = json.loads(lockfile.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return PluginHealth("broken", f"Plugin lockfile is not valid JSON: {exc}")
    present = set(payload.keys())
    missing = sorted(expected - present)
    if missing:
        return PluginHealth("warn", f"Lockfile exists but is missing plugin entries: {', '.join(missing)}")
    return PluginHealth("ok", f"Plugin lockfile contains {len(expected)} expected plugin entries")


def inspect_mason_health(system_info: SystemInfo) -> MasonHealth:
    manifest = load_nvim_manifest()
    packages_dir = system_info.nvim_data_dir / "mason" / "packages"
    expected = (
        set(manifest["mason"].get("lsp", []))
        | set(manifest["mason"].get("dap", []))
        | set(manifest["mason"].get("tools", []))
    )
    command_map = manifest["mason"].get("commands", {})
    if not packages_dir.exists():
        unresolved = [name for name in sorted(expected) if not command_exists(command_map.get(name, name))]
        if unresolved:
            return MasonHealth(
                "warn",
                f"Mason packages directory does not exist yet: {packages_dir}. Missing commands: {', '.join(unresolved)}",
            )
        return MasonHealth("ok", f"Mason directory is absent, but required tools are already available in PATH")
    missing = []
    for name in sorted(expected):
        if (packages_dir / name).exists():
            continue
        if command_exists(command_map.get(name, name)):
            continue
        missing.append(name)
    if missing:
        return MasonHealth("warn", f"Mason is missing packages: {', '.join(missing)}")
    return MasonHealth("ok", f"Mason packages are installed in {packages_dir}")
