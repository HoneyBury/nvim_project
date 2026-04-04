from __future__ import annotations

from dataclasses import dataclass
from itertools import groupby
from pathlib import Path
import os
import shlex
import subprocess

from tool.manifest import load_tools_manifest
from tool.installer.releases import cached_release_asset, install_cached_release, install_location
from tool.platform.system import SystemInfo, command_exists, running_as_admin
from tool.sources import load_sources_config


MULTI_PACKAGE_INSTALLERS = {"brew", "apt", "dnf", "pacman", "scoop", "npm", "pip"}
INSTALLER_ORDER = {
    "github-release": 0,
    "brew": 0,
    "apt": 1,
    "dnf": 2,
    "pacman": 3,
    "winget": 4,
    "scoop": 5,
    "npm": 6,
    "pip": 7,
}


@dataclass(frozen=True)
class InstallTask:
    tool_name: str
    installer: str
    package: str
    reason: str

    def render_command(self) -> list[str]:
        return render_installer_command(self.installer, [self.package])

    def render_shell(self) -> str:
        return shlex.join(self.render_command())


@dataclass(frozen=True)
class InstallCommand:
    installer: str
    packages: tuple[str, ...]
    tool_names: tuple[str, ...]

    def render_command(self) -> list[str]:
        return render_installer_command(self.installer, list(self.packages))

    def render_shell(self) -> str:
        return shlex.join(self.render_command())


@dataclass(frozen=True)
class InstallPlan:
    tasks: tuple[InstallTask, ...]
    commands: tuple[InstallCommand, ...]
    unresolved: tuple[str, ...]


def _system_prefix(executable: str) -> list[str]:
    if running_as_admin() or not command_exists("sudo"):
        return [executable]
    return ["sudo", executable]


def render_installer_command(installer: str, packages: list[str]) -> list[str]:
    sources = load_sources_config()
    manifest = load_tools_manifest()
    if installer == "github-release":
        if len(packages) != 1:
            raise ValueError("github-release commands support one package at a time")
        tool_name = packages[0]
        tool_spec = manifest["tools"].get(tool_name, {})
        asset = cached_release_asset(tool_name, tool_spec, sources)
        if asset is None:
            return ["github-release", tool_name, "<missing-cached-asset>"]
        return ["github-release", tool_name, os.fspath(asset)]
    if installer == "brew":
        return ["brew", "install", *packages]
    if installer == "apt":
        return [*_system_prefix("apt-get"), "install", "-y", *packages]
    if installer == "dnf":
        return [*_system_prefix("dnf"), "install", "-y", *packages]
    if installer == "pacman":
        return [*_system_prefix("pacman"), "-S", "--noconfirm", *packages]
    if installer == "winget":
        if len(packages) != 1:
            raise ValueError("winget commands support one package at a time")
        return ["winget", "install", "--id", packages[0], "-e"]
    if installer == "scoop":
        return ["scoop", "install", *packages]
    if installer == "npm":
        cmd = ["npm", "install", "-g"]
        tarballs = _npm_tarballs_for_packages(packages, sources.npm_tarballs)
        if sources.prefer_offline and tarballs:
            return [*cmd, *tarballs]
        if sources.npm_registry:
            cmd.extend(["--registry", sources.npm_registry])
        cmd.extend(["--cache", os.fspath(sources.npm_cache)])
        if sources.prefer_offline:
            cmd.append("--prefer-offline")
        return [*cmd, *packages]
    if installer == "pip":
        python_cmd = "python3" if command_exists("python3") else "python"
        cmd = [python_cmd, "-m", "pip", "install", "--user"]
        if sources.prefer_offline and _has_local_pip_wheels(sources.pip_wheels):
            cmd.extend(["--no-index", "--find-links", os.fspath(sources.pip_wheels)])
            return [*cmd, *packages]
        if sources.pip_index_url:
            cmd.extend(["--index-url", sources.pip_index_url])
        if sources.pip_extra_index_url:
            cmd.extend(["--extra-index-url", sources.pip_extra_index_url])
        return [*cmd, *packages]
    raise ValueError(f"Unsupported installer: {installer}")


def _has_local_pip_wheels(directory: Path) -> bool:
    return directory.exists() and any(directory.iterdir())


def _npm_tarballs_for_packages(packages: list[str], directory: Path) -> list[str]:
    if not directory.exists():
        return []
    resolved: list[str] = []
    for package in packages:
        normalized = package[1:] if package.startswith("@") else package
        normalized = normalized.replace("/", "-")
        matches = sorted(directory.glob(f"{normalized}-*.tgz"))
        if not matches:
            return []
        resolved.append(os.fspath(matches[-1]))
    return resolved


def _tool_missing(tool_spec: dict) -> bool:
    return not any(command_exists(command) for command in tool_spec.get("checks", []))


def _pick_installer(tool_name: str, tool_spec: dict, system_info: SystemInfo) -> tuple[str, str] | None:
    sources = load_sources_config()
    if sources.prefer_offline and cached_release_asset(tool_name, tool_spec, sources) is not None:
        return "github-release", tool_name
    if system_info.package_manager:
        package = tool_spec.get(system_info.package_manager)
        if package:
            return system_info.package_manager, package
    for fallback in ("npm", "pip"):
        package = tool_spec.get(fallback)
        if package:
            return fallback, package
    return None


def resolve_tools(groups: list[str], tool_names: list[str]) -> list[str]:
    manifest = load_tools_manifest()
    resolved: list[str] = []
    for group in groups:
        resolved.extend(manifest["groups"].get(group, []))
    resolved.extend(tool_names)
    ordered: list[str] = []
    seen: set[str] = set()
    for name in resolved:
        if name not in seen:
            seen.add(name)
            ordered.append(name)
    return ordered


def _build_commands(tasks: list[InstallTask]) -> list[InstallCommand]:
    ordered_tasks = sorted(tasks, key=lambda item: (INSTALLER_ORDER.get(item.installer, 99), item.installer, item.package))
    commands: list[InstallCommand] = []
    for installer, items_iter in groupby(ordered_tasks, key=lambda item: item.installer):
        items = list(items_iter)
        if installer not in MULTI_PACKAGE_INSTALLERS:
            for item in items:
                commands.append(
                    InstallCommand(
                        installer=installer,
                        packages=(item.package,),
                        tool_names=(item.tool_name,),
                    )
                )
            continue
        packages: list[str] = []
        tool_names: list[str] = []
        seen_packages: set[str] = set()
        seen_tools: set[str] = set()
        for item in items:
            if item.package in seen_packages:
                if item.tool_name not in seen_tools:
                    seen_tools.add(item.tool_name)
                    tool_names.append(item.tool_name)
                continue
            seen_packages.add(item.package)
            packages.append(item.package)
            if item.tool_name not in seen_tools:
                seen_tools.add(item.tool_name)
                tool_names.append(item.tool_name)
        commands.append(
            InstallCommand(
                installer=installer,
                packages=tuple(packages),
                tool_names=tuple(tool_names),
                )
            )
    return commands


def build_install_plan(system_info: SystemInfo, groups: list[str], tool_names: list[str]) -> InstallPlan:
    manifest = load_tools_manifest()
    missing: list[str] = []
    plan: list[InstallTask] = []
    for name in resolve_tools(groups, tool_names):
        tool_spec = manifest["tools"].get(name)
        if tool_spec is None:
            missing.append(name)
            continue
        if not _tool_missing(tool_spec):
            continue
        resolved = _pick_installer(name, tool_spec, system_info)
        if resolved is None:
            missing.append(name)
            continue
        installer, package = resolved
        plan.append(
            InstallTask(
                tool_name=name,
                installer=installer,
                package=package,
                reason=tool_spec.get("description", ""),
            )
        )
    commands = _build_commands(plan)
    return InstallPlan(tasks=tuple(plan), commands=tuple(commands), unresolved=tuple(missing))


def execute_plan(plan: InstallPlan) -> list[str]:
    manifest = load_tools_manifest()
    sources = load_sources_config()
    results: list[str] = []
    for command in plan.commands:
        if command.installer == "github-release":
            for tool_name in command.tool_names:
                tool_spec = manifest["tools"].get(tool_name, {})
                wrapper = install_cached_release(tool_name, tool_spec, sources)
                asset = cached_release_asset(tool_name, tool_spec, sources)
                location = install_location(tool_name)
                results.append(
                    f"{tool_name}: installed cached release asset {asset} into {location} with wrapper {wrapper}"
                )
            continue
        subprocess.run(command.render_command(), check=True)
        results.append(f"{', '.join(command.tool_names)}: completed via {command.installer}")
    return results
