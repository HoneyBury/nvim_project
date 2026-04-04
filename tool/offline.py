from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json
import os
import platform
import re
import shlex
import subprocess
import time

from tool.manifest import load_nvim_manifest, load_tools_manifest
from tool.platform.system import resolve_command, with_extra_search_paths
from tool.sources import SourcesConfig, load_sources_config


@dataclass(frozen=True)
class OfflineCommand:
    key: str
    name: str
    command: tuple[str, ...]
    target: Path | None = None

    def render_shell(self) -> str:
        return subprocess.list2cmdline(list(self.command)) if os.name == "nt" else " ".join(self.command)


@dataclass(frozen=True)
class OfflinePlan:
    directories: tuple[Path, ...]
    commands: tuple[OfflineCommand, ...]
    inventories: tuple[Path, ...]
    status_file: Path


@dataclass(frozen=True)
class OfflineExecutionResult:
    completed: tuple[str, ...]
    skipped: tuple[str, ...]
    failed: tuple[str, ...]
    status_file: Path


def ensure_offline_layout(config: SourcesConfig | None = None) -> tuple[Path, ...]:
    cfg = config or load_sources_config()
    directories = (
        cfg.offline_root,
        cfg.pip_wheels,
        cfg.npm_tarballs,
        cfg.npm_cache,
        cfg.system_manifests,
        cfg.mason_inventory,
        cfg.github_cache,
        cfg.github_repos,
        cfg.github_releases,
        cfg.logs,
    )
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)
    return directories


def build_offline_plan(groups: list[str], tool_names: list[str], config: SourcesConfig | None = None) -> OfflinePlan:
    cfg = config or load_sources_config()
    directories = ensure_offline_layout(cfg)
    resolved = _resolve_tools(groups, tool_names)
    tools_manifest = load_tools_manifest()
    pip_packages: list[str] = []
    npm_packages: list[str] = []
    for name in resolved:
        spec = tools_manifest["tools"].get(name, {})
        pip_package = spec.get("pip")
        npm_package = spec.get("npm")
        if pip_package and pip_package not in pip_packages:
            pip_packages.append(pip_package)
        if npm_package and npm_package not in npm_packages:
            npm_packages.append(npm_package)

    commands: list[OfflineCommand] = []
    if pip_packages:
        commands.append(
            OfflineCommand(
                key="pip-download",
                name="pip-download",
                command=(
                    _python_command(),
                    "-m",
                    "pip",
                    "download",
                    "--dest",
                    os.fspath(cfg.pip_wheels),
                    *pip_packages,
                ),
            )
        )
    for package in npm_packages:
        commands.append(
            OfflineCommand(
                key=f"npm-pack:{package}",
                name=f"npm-pack:{package}",
                command=(
                    _external_command("npm"),
                    "pack",
                    package,
                    "--pack-destination",
                    os.fspath(cfg.npm_tarballs),
                ),
            )
        )

    inventories = write_offline_inventories(cfg, groups, tool_names)
    for repo in _github_repositories():
        commands.append(_github_sync_command(repo, cfg))
    for asset in _github_release_assets(resolved, tools_manifest, cfg):
        commands.append(
            OfflineCommand(
                key=f"github-release:{asset['tool']}",
                name=f"github-release:{asset['tool']}",
                command=(
                    _external_command("curl"),
                    "-L",
                    "--fail",
                    "--output",
                    os.fspath(asset["target"]),
                    asset["url"],
                ),
                target=Path(asset["target"]),
            )
        )
    return OfflinePlan(
        directories=directories,
        commands=tuple(commands),
        inventories=tuple(inventories),
        status_file=cfg.logs / "cache-status.json",
    )


def execute_offline_plan(plan: OfflinePlan, *, resume_failures: bool = False) -> OfflineExecutionResult:
    env = with_extra_search_paths()
    status = _load_execution_status(plan.status_file)
    failures: list[str] = []
    completed: list[str] = []
    skipped: list[str] = []
    for command in plan.commands:
        if _should_skip_command(command, status, resume_failures=resume_failures):
            skipped.append(command.name)
            _update_command_status(
                status,
                command,
                "skipped",
                message=_skip_message(command, status, resume_failures=resume_failures),
            )
            continue
        attempts = 3 if _is_retryable(command.name) else 1
        last_error: Exception | None = None
        for attempt in range(1, attempts + 1):
            _cleanup_partial_outputs(command)
            try:
                subprocess.run(list(command.command), check=True, env=env)
                last_error = None
                completed.append(command.name)
                _update_command_status(status, command, "success", attempts=attempt)
                break
            except FileNotFoundError as exc:
                missing = command.command[0] if command.command else "<unknown>"
                _update_command_status(
                    status,
                    command,
                    "failed",
                    attempts=attempt,
                    message=f"missing executable: {missing}",
                )
                _save_execution_status(plan.status_file, status)
                raise RuntimeError(
                    f"Offline cache command '{command.name}' could not start because '{missing}' was not found in PATH"
                ) from exc
            except subprocess.CalledProcessError as exc:
                last_error = exc
                _update_command_status(
                    status,
                    command,
                    "failed",
                    attempts=attempt,
                    message=f"exit status {exc.returncode}",
                )
                if attempt < attempts:
                    time.sleep(min(5, attempt * 2))
                    continue
        if last_error is not None:
            failures.append(f"{command.name}: exit status {getattr(last_error, 'returncode', 'unknown')}")
        _save_execution_status(plan.status_file, status)
    _save_execution_status(plan.status_file, status)
    if failures:
        joined = "\n".join(f"  - {failure}" for failure in failures)
        raise RuntimeError(f"Offline cache execution finished with failed commands:\n{joined}")
    return OfflineExecutionResult(
        completed=tuple(completed),
        skipped=tuple(skipped),
        failed=tuple(failures),
        status_file=plan.status_file,
    )


def format_offline_report(groups: list[str], tool_names: list[str]) -> str:
    plan = build_offline_plan(groups, tool_names)
    lines = ["Offline dependency layout:", ""]
    for directory in plan.directories:
        lines.append(f"  [DIR] {directory}")
    lines.extend(["", "Managed inventories:"])
    for path in plan.inventories:
        lines.append(f"  [FILE] {path}")
    lines.extend(["", f"Status file: {plan.status_file}"])
    if not plan.commands:
        lines.extend(["", "No downloadable packages or repository mirrors were selected for offline caching."])
        return "\n".join(lines)
    lines.extend(["", "Download commands:"])
    for command in plan.commands:
        lines.append(f"  - {command.name}: {command.render_shell()}")
    lines.append("")
    lines.append(
        "Use --execute to download pip wheels, npm tarballs, git mirrors, and release assets into the offline directory."
    )
    lines.append("Re-run the same command to incrementally fill only missing items, or use --resume-failures to retry just failed entries.")
    return "\n".join(lines)


def write_offline_inventories(config: SourcesConfig, groups: list[str], tool_names: list[str]) -> list[Path]:
    tools_manifest = load_tools_manifest()
    nvim_manifest = load_nvim_manifest()
    resolved = _resolve_tools(groups, tool_names)
    paths: list[Path] = []

    selected_path = config.offline_root / "selected-tools.txt"
    selected_path.write_text("\n".join(resolved) + ("\n" if resolved else ""), encoding="utf-8")
    paths.append(selected_path)

    for os_name, package_manager in (("linux", "apt"), ("linux", "dnf"), ("linux", "pacman"), ("macos", "brew"), ("windows", "winget"), ("windows", "scoop")):
        package_lines: list[str] = []
        seen: set[str] = set()
        for name in resolved:
            spec = tools_manifest["tools"].get(name, {})
            package = spec.get(package_manager)
            if not package or package in seen:
                continue
            seen.add(package)
            package_lines.append(f"{name} = {package}")
        path = config.system_manifests / f"{os_name}-{package_manager}.txt"
        path.write_text("\n".join(package_lines) + ("\n" if package_lines else ""), encoding="utf-8")
        paths.append(path)

    mason_expected = (
        sorted(set(nvim_manifest.get("mason", {}).get("lsp", [])))
        + sorted(set(nvim_manifest.get("mason", {}).get("dap", [])))
        + sorted(set(nvim_manifest.get("mason", {}).get("tools", [])))
    )
    mason_path = config.mason_inventory / "packages.txt"
    mason_path.write_text("\n".join(mason_expected) + ("\n" if mason_expected else ""), encoding="utf-8")
    paths.append(mason_path)

    github_repos = _github_repositories()
    github_repos_path = config.github_cache / "repos.txt"
    github_repos_path.write_text("\n".join(github_repos) + ("\n" if github_repos else ""), encoding="utf-8")
    paths.append(github_repos_path)

    github_urls_path = config.github_cache / "clone-urls.txt"
    github_urls_path.write_text(
        "\n".join(_github_clone_url(repo, config) for repo in github_repos) + ("\n" if github_repos else ""),
        encoding="utf-8",
    )
    paths.append(github_urls_path)

    release_assets = _github_release_assets(resolved, tools_manifest, config)
    release_assets_path = config.github_cache / "release-assets.txt"
    release_assets_path.write_text(
        "\n".join(f"{asset['tool']} = {asset['url']} -> {asset['target'].name}" for asset in release_assets)
        + ("\n" if release_assets else ""),
        encoding="utf-8",
    )
    paths.append(release_assets_path)
    return paths


def _resolve_tools(groups: list[str], tool_names: list[str]) -> list[str]:
    manifest = load_tools_manifest()
    ordered: list[str] = []
    seen: set[str] = set()
    for group in groups:
        for name in manifest["groups"].get(group, []):
            if name in seen:
                continue
            seen.add(name)
            ordered.append(name)
    for name in tool_names:
        if name in seen:
            continue
        seen.add(name)
        ordered.append(name)
    return ordered


def _python_command() -> str:
    return "python3" if os.name != "nt" else "python"


def _external_command(name: str) -> str:
    candidates = [name]
    if os.name == "nt":
        candidates = [f"{name}.cmd", f"{name}.exe", name]
    for candidate in candidates:
        resolved = resolve_command(candidate)
        if resolved:
            return resolved
    return name


def _load_execution_status(path: Path) -> dict[str, object]:
    if not path.exists():
        return {"commands": {}}
    return json.loads(path.read_text(encoding="utf-8"))


def _save_execution_status(path: Path, status: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    status["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    path.write_text(json.dumps(status, indent=2, sort_keys=True), encoding="utf-8")


def _command_signature(command: OfflineCommand) -> str:
    return "\0".join(command.command)


def _command_state(status: dict[str, object], command: OfflineCommand) -> dict[str, object] | None:
    commands = status.get("commands", {})
    if not isinstance(commands, dict):
        return None
    entry = commands.get(command.key)
    return entry if isinstance(entry, dict) else None


def _command_outputs_present(command: OfflineCommand) -> bool:
    if command.target is not None:
        return command.target.exists()
    if command.name.startswith(("git-mirror:", "git-update:")):
        target = _git_target(command)
        return target is not None and (target / "HEAD").exists()
    return False


def _should_skip_command(command: OfflineCommand, status: dict[str, object], *, resume_failures: bool) -> bool:
    entry = _command_state(status, command)
    previous_status = str(entry.get("status", "")) if entry else ""
    if resume_failures:
        return previous_status != "failed"
    if previous_status == "success":
        if _command_outputs_present(command):
            return True
        if entry and entry.get("signature") == _command_signature(command):
            return True
    return False


def _skip_message(command: OfflineCommand, status: dict[str, object], *, resume_failures: bool) -> str:
    if resume_failures:
        return "not selected by --resume-failures"
    entry = _command_state(status, command)
    if entry and entry.get("status") == "success":
        return "already cached locally"
    return "skipped"


def _update_command_status(
    status: dict[str, object],
    command: OfflineCommand,
    command_status: str,
    *,
    attempts: int = 0,
    message: str | None = None,
) -> None:
    commands = status.setdefault("commands", {})
    if not isinstance(commands, dict):
        raise RuntimeError("Offline status file is invalid: commands must be an object")
    previous = commands.get(command.key)
    previous_status = previous.get("status") if isinstance(previous, dict) else None
    entry = {
        "name": command.name,
        "status": previous_status if command_status == "skipped" and previous_status in {"success", "failed"} else command_status,
        "signature": _command_signature(command),
        "command": list(command.command),
        "rendered": _render_command(command.command),
        "attempts": attempts,
        "target": os.fspath(command.target) if command.target else _fallback_target(command),
        "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    if message:
        if command_status == "skipped":
            entry["skip_reason"] = message
        else:
            entry["message"] = message
    commands[command.key] = entry


def _render_command(command: tuple[str, ...]) -> str:
    return subprocess.list2cmdline(list(command)) if os.name == "nt" else shlex.join(command)


def _fallback_target(command: OfflineCommand) -> str | None:
    target = _git_target(command)
    return os.fspath(target) if target else None


def _git_target(command: OfflineCommand) -> Path | None:
    if not command.name.startswith(("git-mirror:", "git-update:")):
        return None
    if command.name.startswith("git-update:") and "-C" in command.command:
        index = command.command.index("-C") + 1
        if index < len(command.command):
            return Path(command.command[index])
    if command.name.startswith("git-mirror:") and command.command:
        return Path(command.command[-1])
    return None


def _is_retryable(command_name: str) -> bool:
    return command_name.startswith(("pip-download", "npm-pack:", "git-mirror:", "git-update:", "github-release:"))


def _cleanup_partial_outputs(command: OfflineCommand) -> None:
    if command.name.startswith("git-mirror:") and command.command:
        target = _git_target(command) or Path(command.command[-1])
        if target.exists():
            import shutil

            shutil.rmtree(target, ignore_errors=True)
        return
    if command.name.startswith("github-release:") and "--output" in command.command:
        output_index = command.command.index("--output") + 1
        if output_index < len(command.command):
            target = Path(command.command[output_index])
            if target.exists():
                target.unlink(missing_ok=True)


def _github_repositories() -> list[str]:
    specs_path = Path(__file__).resolve().parent.parent / "nvim" / "lua" / "plugins" / "specs.lua"
    text = specs_path.read_text(encoding="utf-8")
    matches = sorted(set(re.findall(r'["\']([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)["\']', text)))
    bootstrap_repo = "folke/lazy.nvim"
    if bootstrap_repo not in matches:
        matches.insert(0, bootstrap_repo)
    return matches


def _github_clone_url(repo: str, config: SourcesConfig) -> str:
    if config.github_url_format:
        return config.github_url_format % repo
    repo_root = config.github_repo_root or config.github_repos
    if repo_root.exists():
        return (repo_root / f"{repo}.git").as_uri()
    return f"https://github.com/{repo}.git"


def _github_mirror_source_url(repo: str, config: SourcesConfig) -> str:
    if config.github_url_format:
        return config.github_url_format % repo
    return f"https://github.com/{repo}.git"


def _github_sync_command(repo: str, config: SourcesConfig) -> OfflineCommand:
    target = config.github_repos / f"{repo}.git"
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        return OfflineCommand(
            key=f"git-repo:{repo}",
            name=f"git-update:{repo}",
            command=(_external_command("git"), "-C", os.fspath(target), "remote", "update", "--prune"),
            target=target,
        )
    return OfflineCommand(
        key=f"git-repo:{repo}",
        name=f"git-mirror:{repo}",
        command=(_external_command("git"), "clone", "--mirror", _github_mirror_source_url(repo, config), os.fspath(target)),
        target=target,
    )


def _github_release_assets(resolved_tools: list[str], tools_manifest: dict, config: SourcesConfig) -> list[dict[str, object]]:
    assets: list[dict[str, object]] = []
    for name in resolved_tools:
        spec = tools_manifest["tools"].get(name, {})
        release = spec.get("github_release")
        if not release:
            continue
        repo = release.get("repo")
        tag = release.get("tag")
        asset_name = _select_release_asset(release)
        if not repo or not tag or not asset_name:
            continue
        target = config.github_releases / name / asset_name
        target.parent.mkdir(parents=True, exist_ok=True)
        assets.append(
            {
                "tool": name,
                "repo": repo,
                "tag": tag,
                "asset": asset_name,
                "url": _github_release_url(repo, tag, asset_name, config),
                "target": target,
            }
        )
    return assets


def _select_release_asset(release: dict) -> str | None:
    system_name = platform.system().lower()
    if system_name == "windows":
        os_name = "windows"
    elif system_name == "darwin":
        os_name = "macos"
    else:
        os_name = "linux"
    candidates = [
        release.get(f"asset_{os_name}"),
        release.get("asset"),
    ]
    for candidate in candidates:
        if candidate:
            tag = release.get("tag", "")
            version = tag[1:] if isinstance(tag, str) and tag.startswith("v") else tag
            return str(candidate).format(tag=tag, version=version)
    return None


def _github_release_url(repo: str, tag: str, asset_name: str, config: SourcesConfig) -> str:
    if config.github_release_url_format:
        return config.github_release_url_format.format(repo=repo, tag=tag, asset=asset_name)
    return f"https://github.com/{repo}/releases/download/{tag}/{asset_name}"
