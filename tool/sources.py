from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os
import re

from tool.manifest import ROOT, load_sources_manifest


def _resolve_path(value: str) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path
    return ROOT / path


@dataclass(frozen=True)
class SourcesConfig:
    prefer_offline: bool
    offline_root: Path
    pip_wheels: Path
    npm_tarballs: Path
    npm_cache: Path
    system_manifests: Path
    mason_inventory: Path
    github_cache: Path
    github_repos: Path
    github_releases: Path
    logs: Path
    pip_index_url: str | None
    pip_extra_index_url: str | None
    npm_registry: str | None
    github_url_format: str | None
    github_release_url_format: str | None
    github_repo_root: Path | None
    mason_registries: tuple[str, ...]


def load_sources_config() -> SourcesConfig:
    manifest = load_sources_manifest()
    sources = manifest.get("sources", {})
    paths = manifest.get("paths", {})
    mirrors = manifest.get("mirrors", {})
    pip = mirrors.get("pip", {})
    npm = mirrors.get("npm", {})
    github = mirrors.get("github", {})
    mason = mirrors.get("mason", {})
    return SourcesConfig(
        prefer_offline=bool(sources.get("prefer_offline", True)),
        offline_root=_resolve_path(paths.get("offline_root", "vendor/offline")),
        pip_wheels=_resolve_path(paths.get("pip_wheels", "vendor/offline/pip/wheels")),
        npm_tarballs=_resolve_path(paths.get("npm_tarballs", "vendor/offline/npm/tarballs")),
        npm_cache=_resolve_path(paths.get("npm_cache", "vendor/offline/npm/cache")),
        system_manifests=_resolve_path(paths.get("system_manifests", "vendor/offline/system")),
        mason_inventory=_resolve_path(paths.get("mason_inventory", "vendor/offline/mason")),
        github_cache=_resolve_path(paths.get("github_cache", "vendor/offline/github")),
        github_repos=_resolve_path(paths.get("github_repos", "vendor/offline/github/repos")),
        github_releases=_resolve_path(paths.get("github_releases", "vendor/offline/github/releases")),
        logs=_resolve_path(paths.get("logs", "vendor/offline/logs")),
        pip_index_url=_coalesce_env("NVIM_PROJECT_PIP_INDEX_URL", pip.get("index_url")),
        pip_extra_index_url=_coalesce_env("NVIM_PROJECT_PIP_EXTRA_INDEX_URL", pip.get("extra_index_url")),
        npm_registry=_coalesce_env("NVIM_PROJECT_NPM_REGISTRY", npm.get("registry")),
        github_url_format=_coalesce_env("NVIM_PROJECT_GITHUB_URL_FORMAT", github.get("url_format")),
        github_release_url_format=_coalesce_env("NVIM_PROJECT_GITHUB_RELEASE_URL_FORMAT", github.get("release_url_format")),
        github_repo_root=_optional_path(_coalesce_env("NVIM_PROJECT_GITHUB_REPO_ROOT", github.get("repo_root"))),
        mason_registries=_mason_registries(mason.get("registries", [])),
    )


def _coalesce_env(env_name: str, manifest_value: str | None) -> str | None:
    value = os.environ.get(env_name)
    if value:
        return value
    if manifest_value:
        return manifest_value
    return None


def _optional_path(value: str | None) -> Path | None:
    if not value:
        return None
    return _resolve_path(value)


def _mason_registries(manifest_value: list[str]) -> tuple[str, ...]:
    env_value = os.environ.get("NVIM_PROJECT_MASON_REGISTRIES")
    if env_value:
        separators = ",;\n\r" if os.pathsep == ":" else f"{re.escape(os.pathsep)},\n\r"
        items = [item.strip() for item in re.split(rf"[{separators}]+", env_value) if item.strip()]
        return tuple(items)
    return tuple(item for item in manifest_value if item)
