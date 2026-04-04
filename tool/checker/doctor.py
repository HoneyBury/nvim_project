from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from tool.checker.health import inspect_config_health, inspect_mason_health, inspect_plugin_health
from tool.checker.project import format_project_report
from tool.manifest import load_tools_manifest
from tool.installer.manager import build_install_plan, resolve_tools
from tool.platform.system import SystemInfo, resolve_command


@dataclass(frozen=True)
class ToolStatus:
    name: str
    ok: bool
    resolved_command: str | None
    description: str


def gather_statuses(system_info: SystemInfo, groups: list[str], tools: list[str]) -> tuple[list[ToolStatus], list[str]]:
    manifest = load_tools_manifest()
    missing_entries: list[str] = []
    statuses: list[ToolStatus] = []
    for name in resolve_tools(groups, tools):
        tool_spec = manifest["tools"].get(name)
        if tool_spec is None:
            missing_entries.append(name)
            continue
        resolved = None
        for command in tool_spec.get("checks", []):
            path = resolve_command(command)
            if path:
                resolved = path
                break
        statuses.append(
            ToolStatus(
                name=name,
                ok=resolved is not None,
                resolved_command=resolved,
                description=tool_spec.get("description", ""),
            )
        )
    return statuses, missing_entries


def format_doctor_report(system_info: SystemInfo, groups: list[str], tools: list[str], workspace: Path | None = None) -> str:
    statuses, manifest_errors = gather_statuses(system_info, groups, tools)
    install_plan = build_install_plan(system_info, groups, tools)
    config_health = inspect_config_health(system_info)
    plugin_health = inspect_plugin_health()
    mason_health = inspect_mason_health(system_info)
    lines = [
        f"OS: {system_info.os_name}",
        f"Package manager: {system_info.package_manager or 'not detected'}",
        f"Neovim config target: {system_info.nvim_config_target}",
        f"Config health: [{config_health.state.upper()}] {config_health.detail}",
        f"Plugin health: [{plugin_health.state.upper()}] {plugin_health.detail}",
        f"Mason health: [{mason_health.state.upper()}] {mason_health.detail}",
        "",
        "Tool status:",
    ]
    for status in statuses:
        marker = "OK" if status.ok else "MISS"
        resolved = status.resolved_command or "-"
        lines.append(f"  [{marker}] {status.name:<13} {resolved}")
    if manifest_errors:
        lines.extend(["", "Unknown manifest entries:"])
        for name in manifest_errors:
            lines.append(f"  - {name}")
    if install_plan.commands:
        lines.extend(["", "Suggested install commands:"])
        for command in install_plan.commands:
            tools_label = ", ".join(command.tool_names)
            lines.append(f"  - {tools_label}: {command.render_shell()}")
    if install_plan.unresolved:
        lines.extend(["", "No installer mapping found for:"])
        for name in install_plan.unresolved:
            lines.append(f"  - {name}")
    if workspace is not None:
        lines.extend(["", "Workspace report:", format_project_report(workspace)])
    return "\n".join(lines)
