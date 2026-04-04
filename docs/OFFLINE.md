# Offline And Mirror Guide

English | [简体中文](OFFLINE.zh-CN.md)

This document covers restricted-network, mirror, and offline cache workflows.

## Scope

`nvim-project` can cache and reuse:

- `pip` wheels
- `npm` tarballs
- plugin git mirrors
- selected GitHub Release assets
- Mason package inventories

## Directory Layout

Managed offline content lives under `vendor/offline/`:

- `selected-tools.txt`
- `system/*.txt`
- `mason/packages.txt`
- `github/repos.txt`
- `github/clone-urls.txt`
- `github/release-assets.txt`
- `github/repos/`
- `github/releases/`
- `logs/cache-status.json`
- `pip/wheels/`
- `npm/tarballs/`
- `npm/cache/`

## Basic Workflow

Preview the layout and planned downloads:

```bash
python3 -m tool cache-deps
```

Populate the cache:

```bash
python3 -m tool cache-deps --execute
```

Retry only failed cache entries from the previous run:

```bash
python3 -m tool cache-deps --execute --resume-failures
```

Install from local assets when available:

```bash
python3 -m tool install --group common --group python --group cpp --group nvim --execute
```

Bootstrap against the isolated runtime:

```bash
python3 -m tool bootstrap --group common --group python --group cpp --group nvim --execute --project-mode --skip-link
```

## Incremental And Recoverable Behavior

- `cache-deps --execute` writes command status into `vendor/offline/logs/cache-status.json`
- a successful rerun skips entries that are already cached locally
- GitHub Release assets are skipped when the target asset file already exists
- git mirrors are skipped when the mirrored repository already exists locally
- `--resume-failures` retries only commands marked as failed in the status file
- failed commands are aggregated at the end so the run remains readable and easy to resume

## Mirror Environment Variables

- `NVIM_PROJECT_PIP_INDEX_URL`
- `NVIM_PROJECT_PIP_EXTRA_INDEX_URL`
- `NVIM_PROJECT_NPM_REGISTRY`
- `NVIM_PROJECT_GITHUB_URL_FORMAT`
- `NVIM_PROJECT_GITHUB_RELEASE_URL_FORMAT`
- `NVIM_PROJECT_GITHUB_REPO_ROOT`
- `NVIM_PROJECT_MASON_REGISTRIES`

## Current Resolution Rules

### `pip`

- prefer local wheels when present
- otherwise use configured mirror URLs
- otherwise fall back to default upstream

### `npm`

- prefer local tarballs when present
- otherwise use configured registry and local npm cache
- otherwise fall back to default upstream

### Plugin Git Repositories

- prefer local mirrored bare repositories when present
- otherwise use the configured git URL template
- otherwise fall back to GitHub

### GitHub Release Assets

- cache selected binary assets into `vendor/offline/github/releases/`
- when a cached asset exists, `install` and `bootstrap` prefer the local asset
- extracted binaries are installed into a user-local tools directory
- wrapper scripts are generated in the user scripts/bin directory

### Mason Registries

- use `NVIM_PROJECT_MASON_REGISTRIES` when set
- otherwise use default Mason behavior

## Operational Notes

- `cache-deps --execute` requires network access unless every needed asset already exists locally
- `install` does not yet validate checksum metadata for cached assets
- GitHub Release coverage is driven by `manifests/tools.toml`
- if you upgrade tool versions, refresh release asset names and rerun `cache-deps`
