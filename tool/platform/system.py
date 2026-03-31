from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import platform
import shutil


PACKAGE_MANAGERS = ("brew", "apt", "dnf", "pacman", "winget", "scoop")


@dataclass(frozen=True)
class SystemInfo:
    os_name: str
    package_manager: str | None
    nvim_config_target: Path
    nvim_data_dir: Path


def command_exists(command: str) -> bool:
    return shutil.which(command) is not None


def running_as_admin() -> bool:
    if os.name == "nt":
        return False
    geteuid = getattr(os, "geteuid", None)
    if geteuid is None:
        return False
    return geteuid() == 0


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
    if command_exists("winget"):
        return "winget"
    if command_exists("scoop"):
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
