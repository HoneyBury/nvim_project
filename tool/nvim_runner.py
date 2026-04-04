from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os
import shutil
import shlex
import subprocess

from tool.manifest import ROOT
from tool.platform.system import with_extra_search_paths


@dataclass(frozen=True)
class NvimInvocation:
    command: tuple[str, ...]
    env: dict[str, str]

    def render_shell(self) -> str:
        env_parts = []
        for key in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_CACHE_HOME", "NVIM_PROJECT_NO_BOOTSTRAP"):
            value = self.env.get(key)
            if value is not None:
                env_parts.append(f"{key}={shlex.quote(value)}")
        command = shlex.join(self.command)
        if env_parts:
            return " ".join([*env_parts, command])
        return command


def project_runtime_dirs() -> dict[str, Path]:
    cache_root = ROOT / "cache" / "bootstrap"
    return {
        "config": ROOT,
        "data": cache_root / "data",
        "state": cache_root / "state",
        "cache": cache_root / "cache",
    }


def _apply_project_mode(command: list[str], env: dict[str, str]) -> None:
    runtime_dirs = project_runtime_dirs()
    env["XDG_CONFIG_HOME"] = os.fspath(runtime_dirs["config"])
    env["XDG_DATA_HOME"] = os.fspath(runtime_dirs["data"])
    env["XDG_STATE_HOME"] = os.fspath(runtime_dirs["state"])
    env["XDG_CACHE_HOME"] = os.fspath(runtime_dirs["cache"])
    command.extend(["-i", "NONE", "-u", os.fspath(ROOT / "nvim" / "init.lua")])


def build_headless_invocation(commands: list[str], project_mode: bool = False, no_bootstrap: bool = False) -> NvimInvocation:
    nvim = shutil.which("nvim")
    if not nvim:
        raise FileNotFoundError("nvim is not available in PATH")

    env = with_extra_search_paths()
    if no_bootstrap:
        env["NVIM_PROJECT_NO_BOOTSTRAP"] = "1"
    command = [nvim, "--headless"]
    if project_mode:
        _apply_project_mode(command, env)
    command.extend(commands)
    return NvimInvocation(command=tuple(command), env=env)


def build_interactive_invocation(args: list[str] | None = None, project_mode: bool = False) -> NvimInvocation:
    nvim = shutil.which("nvim")
    if not nvim:
        raise FileNotFoundError("nvim is not available in PATH")

    env = with_extra_search_paths()
    command = [nvim]
    if project_mode:
        _apply_project_mode(command, env)
    if args:
        command.extend(args)
    return NvimInvocation(command=tuple(command), env=env)


def run_headless(
    commands: list[str],
    timeout: int,
    project_mode: bool = False,
    no_bootstrap: bool = False,
) -> subprocess.CompletedProcess[str]:
    invocation = build_headless_invocation(commands, project_mode=project_mode, no_bootstrap=no_bootstrap)
    return subprocess.run(
        list(invocation.command),
        check=True,
        timeout=timeout,
        env=invocation.env,
        capture_output=True,
        text=True,
    )
