from __future__ import annotations

from pathlib import Path
import gzip
import os
import platform
import shutil
import stat
import tarfile
import zipfile

from tool.platform.system import user_bin_dir
from tool.sources import SourcesConfig


def cached_release_asset(tool_name: str, tool_spec: dict, sources: SourcesConfig) -> Path | None:
    release = tool_spec.get("github_release")
    if not release:
        return None
    asset_name = select_release_asset_name(release)
    if not asset_name:
        return None
    asset = sources.github_releases / tool_name / asset_name
    if asset.exists():
        return asset
    return None


def select_release_asset_name(release: dict) -> str | None:
    system_name = platform.system().lower()
    if system_name == "windows":
        os_name = "windows"
    elif system_name == "darwin":
        os_name = "macos"
    else:
        os_name = "linux"
    candidates = [release.get(f"asset_{os_name}"), release.get("asset")]
    for candidate in candidates:
        if candidate:
            tag = release.get("tag", "")
            version = tag[1:] if isinstance(tag, str) and tag.startswith("v") else tag
            return str(candidate).format(tag=tag, version=version)
    return None


def install_cached_release(tool_name: str, tool_spec: dict, sources: SourcesConfig) -> Path:
    asset = cached_release_asset(tool_name, tool_spec, sources)
    if asset is None:
        raise FileNotFoundError(f"No cached GitHub release asset found for {tool_name}")

    install_root = _install_root(tool_name)
    if install_root.exists():
        shutil.rmtree(install_root)
    install_root.mkdir(parents=True, exist_ok=True)

    executable_name = _executable_name(tool_name, tool_spec)
    extracted_root = install_root / "payload"
    extracted_root.mkdir(parents=True, exist_ok=True)

    if asset.suffix == ".gz" and not asset.name.endswith(".tar.gz"):
        binary = extracted_root / executable_name
        with gzip.open(asset, "rb") as src:
            with binary.open("wb") as dst:
                shutil.copyfileobj(src, dst)
        executable_path = binary
    elif asset.suffix in {".zip", ".vsix"}:
        with zipfile.ZipFile(asset) as archive:
            archive.extractall(extracted_root)
        executable_path = _locate_executable(extracted_root, tool_spec)
    elif asset.name.endswith(".tar.gz"):
        with tarfile.open(asset, "r:gz") as archive:
            archive.extractall(extracted_root)
        executable_path = _locate_executable(extracted_root, tool_spec)
    else:
        binary = extracted_root / executable_name
        shutil.copy2(asset, binary)
        executable_path = binary

    _mark_executable(executable_path)
    wrapper = _install_wrapper(tool_name, executable_path)
    return wrapper


def install_location(tool_name: str) -> Path:
    return _install_root(tool_name)


def _install_root(tool_name: str) -> Path:
    bin_dir = user_bin_dir()
    return bin_dir.parent / "nvim-project-tools" / tool_name


def _executable_name(tool_name: str, tool_spec: dict) -> str:
    checks = list(tool_spec.get("checks", []))
    for check in checks:
        if os.name == "nt" and check.endswith(".exe"):
            return check
        if not check.endswith(".exe"):
            return f"{check}.exe" if os.name == "nt" else check
    return f"{tool_name}.exe" if os.name == "nt" else tool_name


def _locate_executable(root: Path, tool_spec: dict) -> Path:
    checks = list(tool_spec.get("checks", []))
    candidates: list[str] = []
    for check in checks:
        candidates.append(check)
        if not check.endswith(".exe"):
            candidates.append(f"{check}.exe")
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if path.name in candidates:
            return path
    raise FileNotFoundError(f"Could not locate an executable matching {checks} in {root}")


def _mark_executable(path: Path) -> None:
    if os.name == "nt":
        return
    current_mode = path.stat().st_mode
    path.chmod(current_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def _install_wrapper(tool_name: str, executable_path: Path) -> Path:
    bin_dir = user_bin_dir()
    bin_dir.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        wrapper = bin_dir / f"{tool_name}.cmd"
        wrapper.write_text(f'@echo off\r\n"{executable_path}" %*\r\n', encoding="utf-8")
        return wrapper
    wrapper = bin_dir / tool_name
    wrapper.write_text(f'#!/usr/bin/env sh\nexec "{executable_path}" "$@"\n', encoding="utf-8")
    _mark_executable(wrapper)
    return wrapper
