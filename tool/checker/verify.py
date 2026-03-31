from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import shutil
import subprocess

from tool.checker.health import inspect_config_health, inspect_mason_health, inspect_plugin_health
from tool.checker.project import format_project_report
from tool.manifest import ROOT
from tool.nvim_runner import run_headless
from tool.platform.system import SystemInfo


@dataclass(frozen=True)
class VerifyItem:
    name: str
    state: str
    detail: str


def verify_initlua(timeout: int) -> VerifyItem:
    if not shutil.which("nvim"):
        return VerifyItem("nvim_init", "warn", "Neovim is not available in PATH")
    try:
        result = run_headless(["+qa"], timeout=timeout, project_mode=True, no_bootstrap=True)
    except subprocess.TimeoutExpired:
        return VerifyItem("nvim_init", "broken", f"Neovim init validation timed out after {timeout} seconds")
    except subprocess.CalledProcessError as exc:
        stderr = exc.stderr.strip() or exc.stdout.strip() or "unknown error"
        return VerifyItem("nvim_init", "broken", stderr)
    if result.stderr.strip():
        return VerifyItem("nvim_init", "warn", result.stderr.strip())
    return VerifyItem("nvim_init", "ok", "Neovim init.lua loads successfully in isolated validation mode")


def collect_verify_items(system_info: SystemInfo, workspace: Path, timeout: int) -> list[VerifyItem]:
    config_health = inspect_config_health(system_info)
    plugin_health = inspect_plugin_health()
    mason_health = inspect_mason_health(system_info)
    items = [
        VerifyItem("config_link", config_health.state, config_health.detail),
        VerifyItem("plugin_lockfile", plugin_health.state, plugin_health.detail),
        VerifyItem("mason_packages", mason_health.state, mason_health.detail),
        verify_initlua(timeout),
        VerifyItem("workspace", "info", format_project_report(workspace)),
    ]
    return items


def format_verify_report(system_info: SystemInfo, workspace: Path, timeout: int) -> str:
    items = collect_verify_items(system_info, workspace, timeout)
    lines = [f"Verification target: {workspace}", ""]
    for item in items:
        lines.append(f"[{item.state.upper()}] {item.name}: {item.detail}")
        if item.name == "workspace":
            lines.append("")
    return "\n".join(lines).rstrip()
