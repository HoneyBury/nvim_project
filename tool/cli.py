from __future__ import annotations

import argparse
from dataclasses import replace
from datetime import datetime
from pathlib import Path
import os
import re
import shutil
import subprocess
import sys

from tool.checker.doctor import format_doctor_report
from tool.checker.health import inspect_config_health, inspect_mason_health, inspect_plugin_health
from tool.checker.project import format_project_report
from tool.checker.smoke import format_smoke_report
from tool.checker.verify import format_verify_report
from tool.installer.manager import build_install_plan, execute_plan, resolve_tools
from tool.manifest import ROOT, load_nvim_manifest
from tool.nvim_runner import build_headless_invocation, build_interactive_invocation, project_runtime_dirs, run_headless
from tool.offline import build_offline_plan, execute_offline_plan, format_offline_report
from tool.platform.system import collect_system_info


DEFAULT_GROUPS = ["common", "python", "cpp"]
OFFLINE_DEFAULT_GROUPS = ["common", "python", "cpp", "nvim"]
PREREQ_GROUPS = ["prereq"]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Cross-platform Neovim environment manager")
    subparsers = parser.add_subparsers(dest="command", required=True)

    check_parser = subparsers.add_parser("check", help="Check required tools")
    add_group_arguments(check_parser)
    check_parser.add_argument("--tool", action="append", default=[], help="Additional tool name from the manifest")

    doctor_parser = subparsers.add_parser("doctor", help="Verbose environment report")
    add_group_arguments(doctor_parser)
    doctor_parser.add_argument("--tool", action="append", default=[], help="Additional tool name from the manifest")
    doctor_parser.add_argument("--path", default=".", help="Workspace path to inspect in the report")
    doctor_parser.add_argument("--project-mode", action="store_true", help="Inspect the isolated project-mode runtime directories")

    prereq_parser = subparsers.add_parser("prereq-check", help="Check foundational runtime and build prerequisites")
    prereq_parser.add_argument("--path", default=".", help="Workspace path to inspect in the report")
    prereq_parser.add_argument("--project-mode", action="store_true", help="Inspect the isolated project-mode runtime directories")

    offline_parser = subparsers.add_parser("cache-deps", help="Create and manage a local offline dependency cache layout")
    add_group_arguments(offline_parser)
    offline_parser.add_argument("--tool", action="append", default=[], help="Additional tool name from the manifest")
    offline_parser.add_argument("--execute", action="store_true", help="Download pip wheels and npm tarballs into the offline cache")
    offline_parser.add_argument(
        "--resume-failures",
        action="store_true",
        help="Retry only commands that previously failed in the offline cache status file",
    )

    install_parser = subparsers.add_parser("install", help="Plan or install missing tools")
    add_group_arguments(install_parser)
    install_parser.add_argument("--tool", action="append", default=[], help="Additional tool name from the manifest")
    install_parser.add_argument("--execute", action="store_true", help="Run the planned installation commands")

    link_parser = subparsers.add_parser("link", help="Link project config into the system Neovim directory")
    link_parser.add_argument("--force", action="store_true", help="Backup existing config and replace it")

    status_parser = subparsers.add_parser("status", help="Show coexistence status between this project and the system Neovim config")
    status_parser.add_argument("--path", default=".", help="Workspace path to inspect")
    status_parser.add_argument("--project-mode", action="store_true", help="Inspect the isolated project-mode runtime directories")

    run_parser = subparsers.add_parser("run", help="Launch Neovim with this project's config")
    run_parser.add_argument("--project-mode", action="store_true", help="Run with project-local XDG directories instead of the system config")
    run_parser.add_argument("nvim_args", nargs=argparse.REMAINDER, help="Arguments passed to nvim after --")

    sync_parser = subparsers.add_parser("sync", help="Sync Neovim plugins in headless mode")
    sync_parser.add_argument("--headless-timeout", type=int, default=120, help="Timeout in seconds for headless sync")
    sync_parser.add_argument("--include-mason", action="store_true", help="Also install Mason-managed tools after plugin sync")
    sync_parser.add_argument("--project-mode", action="store_true", help="Run Neovim with project-local XDG directories")

    mason_parser = subparsers.add_parser("mason-sync", help="Install Mason-managed tools in headless mode")
    mason_parser.add_argument("--headless-timeout", type=int, default=180, help="Timeout in seconds for Mason install")
    mason_parser.add_argument("--project-mode", action="store_true", help="Run Neovim with project-local XDG directories")

    project_parser = subparsers.add_parser("project-check", help="Inspect the current project for Python/C++ readiness")
    project_parser.add_argument("--path", default=".", help="Workspace path to inspect")

    verify_parser = subparsers.add_parser("verify", help="Run offline self-checks for the Neovim environment and workspace")
    verify_parser.add_argument("--path", default=".", help="Workspace path to inspect")
    verify_parser.add_argument("--headless-timeout", type=int, default=20, help="Timeout in seconds for offline Neovim validation")
    verify_parser.add_argument("--project-mode", action="store_true", help="Inspect the isolated project-mode runtime directories")

    smoke_parser = subparsers.add_parser("smoke-test", help="Run end-to-end checks against the bundled example projects")
    smoke_parser.add_argument("--project-mode", action="store_true", help="Run Neovim checks in isolated project-mode")

    bootstrap_parser = subparsers.add_parser("bootstrap", help="Plan or execute the full Neovim environment bootstrap flow")
    add_group_arguments(bootstrap_parser)
    bootstrap_parser.add_argument("--tool", action="append", default=[], help="Additional tool name from the manifest")
    bootstrap_parser.add_argument("--execute", action="store_true", help="Run install, link and sync steps")
    bootstrap_parser.add_argument("--force", action="store_true", help="Replace an existing Neovim config during link")
    bootstrap_parser.add_argument("--skip-install", action="store_true", help="Skip dependency installation")
    bootstrap_parser.add_argument("--skip-link", action="store_true", help="Skip linking the Neovim config")
    bootstrap_parser.add_argument("--skip-sync", action="store_true", help="Skip plugin synchronization")
    bootstrap_parser.add_argument("--skip-mason", action="store_true", help="Skip Mason-managed tool installation")
    bootstrap_parser.add_argument("--headless-timeout", type=int, default=120, help="Timeout in seconds for headless sync")
    bootstrap_parser.add_argument("--project-mode", action="store_true", help="Run Neovim with project-local XDG directories")

    return parser


def add_group_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--group",
        action="append",
        default=[],
        help="Manifest group to include. Defaults to common, python and cpp.",
    )


def resolve_groups(groups: list[str]) -> list[str]:
    return groups or DEFAULT_GROUPS


def effective_groups(groups: list[str], tools: list[str]) -> list[str]:
    if groups:
        return groups
    if tools:
        return []
    return DEFAULT_GROUPS


def effective_offline_groups(groups: list[str], tools: list[str]) -> list[str]:
    if groups:
        return groups
    if tools:
        return []
    return OFFLINE_DEFAULT_GROUPS


def runtime_system_info(project_mode: bool):
    system_info = collect_system_info()
    if not project_mode:
        return system_info
    runtime_dirs = project_runtime_dirs()
    return replace(system_info, nvim_data_dir=runtime_dirs["data"] / system_info.nvim_data_dir.name)


def should_link_system_config(system_info, skip_link: bool, project_mode: bool, force: bool) -> tuple[bool, str | None]:
    if skip_link:
        return False, "link step was skipped explicitly"
    target = system_info.nvim_config_target
    if project_mode:
        return False, "project-mode keeps this setup isolated from your existing Neovim config"
    if target.is_symlink():
        try:
            if target.resolve() == (ROOT / "nvim").resolve():
                return True, None
        except OSError:
            pass
    if target.exists() and not force:
        return False, f"existing config detected at {target}; pass --force only when you are ready to replace it"
    return True, None


def _mason_managed_tools() -> set[str]:
    manifest = load_nvim_manifest()
    mason = manifest.get("mason", {})
    return set(mason.get("lsp", [])) | set(mason.get("dap", [])) | set(mason.get("tools", []))


def bootstrap_install_inputs(groups: list[str], tools: list[str], project_mode: bool) -> tuple[list[str], list[str], list[str]]:
    resolved_groups = effective_groups(groups, tools)
    if not project_mode:
        return resolved_groups, tools, []
    requested = resolve_tools(resolved_groups, tools)
    mason_managed = _mason_managed_tools()
    filtered = [name for name in requested if name not in mason_managed]
    skipped = [name for name in requested if name in mason_managed]
    return [], filtered, skipped


def _nvim_error_output(result: subprocess.CompletedProcess[str]) -> str | None:
    combined = "\n".join(part for part in (result.stdout.strip(), result.stderr.strip()) if part).strip()
    if not combined:
        return None
    if "Error detected while processing" in combined:
        return combined
    if re.search(r"\bE\d{3,4}:", combined):
        return combined
    return None


def command_check(groups: list[str], tools: list[str]) -> int:
    system_info = collect_system_info()
    print(format_doctor_report(system_info, effective_groups(groups, tools), tools))
    return 0


def command_prereq_check(path: str, project_mode: bool) -> int:
    system_info = runtime_system_info(project_mode)
    workspace = Path(path).expanduser().resolve()
    print(format_doctor_report(system_info, PREREQ_GROUPS, [], workspace))
    return 0


def command_install(groups: list[str], tools: list[str], execute: bool) -> int:
    system_info = collect_system_info()
    plan = build_install_plan(system_info, effective_groups(groups, tools), tools)
    if plan.unresolved:
        print("Unresolved tools:")
        for name in plan.unresolved:
            print(f"  - {name}")
        print("")
    if not plan.commands:
        print("Nothing to install. All requested tools are already available.")
        return 0
    print("Installation plan:")
    for command in plan.commands:
        print(f"  - {', '.join(command.tool_names)}: {command.render_shell()}")
    if not execute:
        print("\nUse --execute to run these commands.")
        return 0
    results = execute_plan(plan)
    if results:
        print("\nInstall results:")
        for result in results:
            print(f"  - {result}")
    print("\nInstall commands completed.")
    return 0


def command_cache_deps(groups: list[str], tools: list[str], execute: bool, resume_failures: bool) -> int:
    selected_groups = effective_offline_groups(groups, tools)
    print(format_offline_report(selected_groups, tools))
    if not execute:
        return 0
    plan = build_offline_plan(selected_groups, tools)
    if not plan.commands:
        print("\nOffline directory structure and inventories are ready. Nothing to download.")
        return 0
    result = execute_offline_plan(plan, resume_failures=resume_failures)
    print("\nOffline cache results:")
    print(f"  - completed: {len(result.completed)}")
    print(f"  - skipped: {len(result.skipped)}")
    print(f"  - status file: {result.status_file}")
    print("\nOffline cache download commands completed.")
    return 0


def command_link(force: bool) -> int:
    system_info = collect_system_info()
    source = ROOT / "nvim"
    target = system_info.nvim_config_target
    target.parent.mkdir(parents=True, exist_ok=True)

    if target.is_symlink() and target.resolve() == source.resolve():
        print(f"Config already linked: {target}")
        return 0

    if target.exists() or target.is_symlink():
        if not force:
            print(f"Target already exists: {target}")
            print("Re-run with --force to back it up and replace it.")
            return 1
        backup = target.with_name(f"{target.name}.bak-{datetime.now().strftime('%Y%m%d%H%M%S')}")
        target.rename(backup)
        print(f"Backed up existing config to: {backup}")

    if target.exists() or target.is_symlink():
        target.unlink()

    try:
        target.symlink_to(source, target_is_directory=True)
    except OSError:
        if system_info.os_name != "windows":
            raise
        subprocess.run(
            [
                "cmd",
                "/c",
                "mklink",
                "/J",
                os.fspath(target),
                os.fspath(source),
            ],
            check=True,
        )
    print(f"Linked {source} -> {target}")
    return 0


def command_status(path: str, project_mode: bool) -> int:
    system_info = runtime_system_info(project_mode)
    workspace = Path(path).expanduser().resolve()
    config_health = inspect_config_health(system_info)
    plugin_health = inspect_plugin_health()
    mason_health = inspect_mason_health(system_info)
    runtime_dirs = project_runtime_dirs()

    print(f"Workspace: {workspace}")
    print(f"System Neovim target: {system_info.nvim_config_target}")
    print(f"Config status: [{config_health.state.upper()}] {config_health.detail}")
    print(f"Plugin status: [{plugin_health.state.upper()}] {plugin_health.detail}")
    print(f"Mason status: [{mason_health.state.upper()}] {mason_health.detail}")
    print(f"Mode: {'project-mode' if project_mode else 'system-mode'}")
    print("")
    print("Project-mode runtime directories:")
    print(f"  - config: {runtime_dirs['config']}")
    print(f"  - data: {runtime_dirs['data']}")
    print(f"  - state: {runtime_dirs['state']}")
    print(f"  - cache: {runtime_dirs['cache']}")
    print("")
    print("Recommended next step:")
    if project_mode:
        print("  - Use `python3 -m tool bootstrap --execute --project-mode --skip-link` to keep installing into the isolated runtime.")
    elif config_health.state != "ok":
        print("  - Use `python3 -m tool run --project-mode` to test this config without replacing your current Neovim setup.")
    else:
        print("  - Your system config already points at this project. You can run `python3 -m tool sync --include-mason` next.")
    return 0


def command_run(project_mode: bool, nvim_args: list[str]) -> int:
    args = list(nvim_args)
    if args and args[0] == "--":
        args = args[1:]
    try:
        invocation = build_interactive_invocation(args=args, project_mode=project_mode)
    except FileNotFoundError:
        print("Neovim is not installed or not available in PATH.")
        return 1
    completed = subprocess.run(list(invocation.command), env=invocation.env)
    return completed.returncode


def command_sync(timeout: int, include_mason: bool, project_mode: bool) -> int:
    if not shutil.which("nvim"):
        print("Neovim is not installed or not available in PATH.")
        return 1
    commands = ["+Lazy! sync", "+qa"]
    try:
        result = run_headless(commands, timeout=timeout, project_mode=project_mode)
    except subprocess.CalledProcessError as exc:
        print(exc.stderr.strip() or exc.stdout.strip() or "Neovim sync failed.")
        return 1
    except subprocess.TimeoutExpired:
        print(f"Neovim sync timed out after {timeout} seconds.")
        return 1
    error_output = _nvim_error_output(result)
    if error_output:
        print(error_output)
        return 1
    print("Plugin sync completed.")
    if include_mason:
        return command_mason_sync(timeout=max(timeout, 180), project_mode=project_mode)
    return 0


def command_mason_sync(timeout: int, project_mode: bool) -> int:
    if not shutil.which("nvim"):
        print("Neovim is not installed or not available in PATH.")
        return 1
    try:
        result = run_headless(["+MasonToolsInstallSync", "+qa"], timeout=timeout, project_mode=project_mode)
    except subprocess.CalledProcessError as exc:
        print(exc.stderr.strip() or exc.stdout.strip() or "Mason tool sync failed.")
        return 1
    except subprocess.TimeoutExpired:
        print(f"Mason tool sync timed out after {timeout} seconds.")
        return 1
    error_output = _nvim_error_output(result)
    if error_output:
        print(error_output)
        return 1
    print("Mason-managed tools synchronized.")
    return 0


def command_bootstrap(
    groups: list[str],
    tools: list[str],
    execute: bool,
    force: bool,
    skip_install: bool,
    skip_link: bool,
    skip_sync: bool,
    skip_mason: bool,
    timeout: int,
    project_mode: bool,
) -> int:
    install_groups, install_tools, skipped_install_tools = bootstrap_install_inputs(groups, tools, project_mode)
    system_info = collect_system_info()
    should_link, link_reason = should_link_system_config(system_info, skip_link, project_mode, force)
    if not execute:
        print("Bootstrap preview:")
        if skip_install:
            print("  - install: skipped")
        else:
            plan = build_install_plan(system_info, install_groups, install_tools)
            if plan.commands:
                for command in plan.commands:
                    print(f"  - install ({', '.join(command.tool_names)}): {command.render_shell()}")
            else:
                print("  - install: nothing missing")
            if plan.unresolved:
                print(f"  - unresolved: {', '.join(plan.unresolved)}")
            if skipped_install_tools:
                print(f"  - install via Mason in project-mode: {', '.join(skipped_install_tools)}")
        if should_link:
            print(f"  - link: {system_info.nvim_config_target}")
        else:
            print(f"  - link: skipped ({link_reason})")
        if skip_sync:
            print("  - sync: skipped")
        else:
            sync_invocation = build_headless_invocation(["+Lazy! sync", "+qa"], project_mode=project_mode)
            print(f"  - sync: {sync_invocation.render_shell()}")
        if skip_mason:
            print("  - mason: skipped")
        else:
            mason_invocation = build_headless_invocation(["+MasonToolsInstallSync", "+qa"], project_mode=project_mode)
            print(f"  - mason: {mason_invocation.render_shell()}")
        print("\nUse --execute to apply these steps.")
        return 0

    if not skip_install:
        result = command_install(install_groups, install_tools, execute=True)
        if result != 0:
            return result
        if skipped_install_tools:
            print(f"Skipping system install for Mason-managed tools in project-mode: {', '.join(skipped_install_tools)}")
    if should_link:
        result = command_link(force)
        if result != 0:
            return result
    elif link_reason:
        print(f"Link step skipped: {link_reason}")
    if not skip_sync:
        result = command_sync(timeout, include_mason=False, project_mode=project_mode)
        if result != 0:
            return result
    if not skip_mason:
        result = command_mason_sync(timeout=max(timeout, 180), project_mode=project_mode)
        if result != 0:
            return result
    print("Bootstrap completed.")
    return 0


def command_project_check(path: str) -> int:
    root = Path(path).expanduser().resolve()
    print(format_project_report(root))
    return 0


def command_verify(path: str, timeout: int) -> int:
    system_info = collect_system_info()
    workspace = Path(path).expanduser().resolve()
    print(format_verify_report(system_info, workspace, timeout))
    return 0


def command_smoke_test(project_mode: bool) -> int:
    report, ok = format_smoke_report(project_mode)
    print(report)
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "check":
        return command_check(args.group, args.tool)
    if args.command == "doctor":
        system_info = runtime_system_info(args.project_mode)
        workspace = Path(args.path).expanduser().resolve()
        print(format_doctor_report(system_info, effective_groups(args.group, args.tool), args.tool, workspace))
        return 0
    if args.command == "prereq-check":
        return command_prereq_check(args.path, args.project_mode)
    if args.command == "cache-deps":
        return command_cache_deps(args.group, args.tool, args.execute, args.resume_failures)
    if args.command == "install":
        return command_install(args.group, args.tool, args.execute)
    if args.command == "link":
        return command_link(args.force)
    if args.command == "status":
        return command_status(args.path, args.project_mode)
    if args.command == "run":
        return command_run(args.project_mode, args.nvim_args)
    if args.command == "sync":
        return command_sync(args.headless_timeout, args.include_mason, args.project_mode)
    if args.command == "mason-sync":
        return command_mason_sync(args.headless_timeout, args.project_mode)
    if args.command == "project-check":
        return command_project_check(args.path)
    if args.command == "verify":
        if args.project_mode:
            system_info = runtime_system_info(True)
            workspace = Path(args.path).expanduser().resolve()
            print(format_verify_report(system_info, workspace, args.headless_timeout))
            return 0
        return command_verify(args.path, args.headless_timeout)
    if args.command == "smoke-test":
        return command_smoke_test(args.project_mode)
    if args.command == "bootstrap":
        return command_bootstrap(
            args.group,
            args.tool,
            args.execute,
            args.force,
            args.skip_install,
            args.skip_link,
            args.skip_sync,
            args.skip_mason,
            args.headless_timeout,
            args.project_mode,
        )
    raise RuntimeError(f"Unhandled command: {args.command}")


if __name__ == "__main__":
    sys.exit(main())
