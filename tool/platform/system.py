from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sysconfig


PACKAGE_MANAGERS = ("brew", "apt", "dnf", "pacman", "winget", "scoop")


@dataclass(frozen=True)
class SystemInfo:
    os_name: str
    package_manager: str | None
    nvim_config_target: Path
    nvim_data_dir: Path


def resolve_command(command: str) -> str | None:
    resolved = shutil.which(command)
    if resolved is not None:
        return resolved
    search_path = os.pathsep.join(_extra_search_paths())
    if not search_path:
        return None
    return shutil.which(command, path=search_path)


def command_exists(command: str) -> bool:
    return resolve_command(command) is not None


def _extra_search_paths() -> list[str]:
    candidates: list[str] = []
    for scheme in ("posix_user", "nt_user"):
        try:
            scripts_dir = sysconfig.get_path("scripts", scheme)
        except (KeyError, ValueError):
            continue
        if scripts_dir:
            candidates.append(scripts_dir)
    if os.name != "nt":
        local_bin = Path.home() / ".local" / "bin"
        candidates.append(os.fspath(local_bin))
    else:
        llvm_bin = Path("C:/Program Files/LLVM/bin")
        if llvm_bin.exists():
            candidates.append(os.fspath(llvm_bin))
    deduped: list[str] = []
    seen: set[str] = set()
    for candidate in candidates:
        if not candidate or candidate in seen:
            continue
        seen.add(candidate)
        deduped.append(candidate)
    return deduped


def user_bin_dir() -> Path:
    candidates: list[str] = []
    for scheme in ("posix_user", "nt_user"):
        try:
            scripts_dir = sysconfig.get_path("scripts", scheme)
        except (KeyError, ValueError):
            continue
        if scripts_dir:
            candidates.append(scripts_dir)
    fallback = sysconfig.get_path("scripts")
    if fallback:
        candidates.append(fallback)
    for candidate in candidates:
        if candidate:
            return Path(candidate)
    if os.name == "nt":
        return Path.home() / "AppData" / "Roaming" / "Python" / "Scripts"
    return Path.home() / ".local" / "bin"


def with_extra_search_paths(env: dict[str, str] | None = None) -> dict[str, str]:
    merged = dict(os.environ if env is None else env)
    extra_paths = [path for path in _extra_search_paths() if path]
    if not extra_paths:
        return merged
    existing = merged.get("PATH", "")
    merged["PATH"] = os.pathsep.join([*extra_paths, existing]) if existing else os.pathsep.join(extra_paths)
    return merged


def running_as_admin() -> bool:
    if os.name == "nt":
        return False
    geteuid = getattr(os, "geteuid", None)
    if geteuid is None:
        return False
    return geteuid() == 0


def command_usable(command: str, version_args: tuple[str, ...] = ("--version",)) -> bool:
    resolved = resolve_command(command)
    if resolved is None:
        return False
    try:
        subprocess.run(
            [resolved, *version_args],
            check=True,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return True


def detect_os() -> str:
    system = platform.system().lower()
    if system == "darwin":
        return "macos"
    if system == "windows":
        return "windows"
    if system == "linux":
        return "linux"
    return system


def detect_package_manager() -> str | None:
    if command_exists("brew"):
        return "brew"
    if command_exists("apt-get"):
        return "apt"
    if command_exists("dnf"):
        return "dnf"
    if command_exists("pacman"):
        return "pacman"
    if command_usable("winget"):
        return "winget"
    if command_usable("scoop"):
        return "scoop"
    return None


def nvim_config_target() -> Path:
    home = Path.home()
    os_name = detect_os()
    if os_name == "windows":
        local_app_data = Path.home() / "AppData" / "Local"
        return local_app_data / "nvim"
    return home / ".config" / "nvim"


def nvim_data_dir() -> Path:
    home = Path.home()
    os_name = detect_os()
    if os_name == "windows":
        return home / "AppData" / "Local" / "nvim-data"
    return home / ".local" / "share" / "nvim"


def collect_system_info() -> SystemInfo:
    return SystemInfo(
        os_name=detect_os(),
        package_manager=detect_package_manager(),
        nvim_config_target=nvim_config_target(),
        nvim_data_dir=nvim_data_dir(),
    )
