# Usage Guide

English | [简体中文](USAGE.zh-CN.md)

This document reflects the current cross-platform workflow for `nvim-project`.

Supported operating systems:

- Linux
- macOS
- Windows

Recommended workflow:

1. Check prerequisites
2. Prepare offline dependency assets when needed
3. Bootstrap the isolated runtime
4. Verify the runtime
5. Run the smoke test
6. Start Neovim in `project-mode`

## 1. Check Prerequisites

Run:

```bash
python3 -m tool prereq-check --path . --project-mode
```

This checks:

- `python`
- `pip`
- `node`
- `nvim`
- `cmake`
- `ninja`
- `git`
- `curl`
- `ripgrep`
- `fd`

If a supported package manager is available, the report also shows suggested install commands.

## 2. Prepare Offline Dependency Assets

Preview the managed layout:

```bash
python3 -m tool cache-deps
```

Populate the cache:

```bash
python3 -m tool cache-deps --execute
```

Managed files and directories:

- `vendor/offline/selected-tools.txt`
- `vendor/offline/system/*.txt`
- `vendor/offline/mason/packages.txt`
- `vendor/offline/github/repos.txt`
- `vendor/offline/github/clone-urls.txt`
- `vendor/offline/github/release-assets.txt`
- `vendor/offline/pip/wheels/`
- `vendor/offline/npm/tarballs/`
- `vendor/offline/npm/cache/`
- `vendor/offline/github/releases/`

Current behavior:

- `pip` installs prefer local wheels when present
- `npm` installs prefer local tarballs when present
- `lazy.nvim` bootstrap prefers a local mirrored `folke/lazy.nvim.git` when present
- plugin git fetches can use a configured Git mirror URL template
- tools that declare GitHub Release assets can be cached into `vendor/offline/github/releases/`
- Mason registries can be redirected through environment variables
- if local assets are missing, the installer falls back to configured mirrors or default upstreams

Install behavior:

- when a cached GitHub Release asset exists for a declared tool, `install` and `bootstrap` prefer the local asset
- extracted binaries are installed into a user-local tools directory
- wrapper scripts are created in the user `scripts/bin` directory so the tool is invokable from PATH-compatible locations

Relevant environment variables:

- `NVIM_PROJECT_PIP_INDEX_URL`
- `NVIM_PROJECT_PIP_EXTRA_INDEX_URL`
- `NVIM_PROJECT_NPM_REGISTRY`
- `NVIM_PROJECT_GITHUB_URL_FORMAT`
- `NVIM_PROJECT_GITHUB_RELEASE_URL_FORMAT`
- `NVIM_PROJECT_GITHUB_REPO_ROOT`
- `NVIM_PROJECT_MASON_REGISTRIES`

## 3. Bootstrap

Preview the bootstrap flow:

```bash
python3 -m tool bootstrap --group common --group python --group cpp --group nvim --project-mode --skip-link
```

Execute it:

```bash
python3 -m tool bootstrap --group common --group python --group cpp --group nvim --execute --project-mode --skip-link
```

Shell helper:

```bash
./scripts/install.sh
```

PowerShell helper:

```powershell
./scripts/install.ps1
```

## 4. Verify

Run the offline verification pass:

```bash
python3 -m tool verify --path . --project-mode
```

This validates:

- Neovim config health
- plugin lockfile health
- Mason package health
- headless `init.lua` loading
- workspace-level Python / C++ checks

## 5. Smoke Test

Run the end-to-end smoke test:

```bash
python3 -m tool smoke-test --project-mode
```

This covers:

- Python example tests
- C++ example configure and build
- running the C++ example binary
- Python LSP attach check
- C++ LSP attach check

Platform-specific build behavior:

- Linux and macOS use `CMake + Ninja`
- Windows uses `Visual Studio 17 2022`

## 6. Launch Neovim

Run Neovim with the project-local runtime:

```bash
python3 -m tool run --project-mode --
```

Open a specific file:

```bash
python3 -m tool run --project-mode -- examples/python_app/src/demo/__init__.py
python3 -m tool run --project-mode -- examples/cpp_app/src/main.cpp
```

Shell helper:

```bash
./scripts/run.sh
```

PowerShell helper:

```powershell
./scripts/run.ps1
```

## Command Reference

### `prereq-check`

Focused prerequisite report.

```bash
python3 -m tool prereq-check --path . --project-mode
```

### `cache-deps`

Preview or populate the managed offline cache.

```bash
python3 -m tool cache-deps
python3 -m tool cache-deps --execute
```

### `check`

General tool availability report based on tool groups.

```bash
python3 -m tool check
python3 -m tool check --group python --group cpp
python3 -m tool check --tool black --tool debugpy
```

### `doctor`

Verbose environment report.

```bash
python3 -m tool doctor --path .
python3 -m tool doctor --path . --project-mode
```

### `status`

Shows the relationship between this repository and the system Neovim configuration.

```bash
python3 -m tool status --path .
python3 -m tool status --path . --project-mode
```

### `install`

Installs missing tools from manifests, preferring local offline assets when available.

```bash
python3 -m tool install --group common --group python --group cpp --group nvim
python3 -m tool install --group common --group python --execute
```

### `bootstrap`

End-to-end environment bootstrap.

```bash
python3 -m tool bootstrap --group common --group python --group cpp --group nvim
python3 -m tool bootstrap --group common --group python --group cpp --group nvim --execute --project-mode --skip-link
```

Common switches:

- `--project-mode`
- `--skip-link`
- `--skip-install`
- `--skip-sync`
- `--skip-mason`

### `run`

Starts Neovim with this project configuration.

```bash
python3 -m tool run --project-mode --
```

### `sync`

Runs Lazy plugin sync, optionally followed by Mason.

```bash
python3 -m tool sync --project-mode
python3 -m tool sync --project-mode --include-mason
```

### `mason-sync`

Runs only Mason-managed tool synchronization.

```bash
python3 -m tool mason-sync --project-mode
```

### `project-check`

Checks whether a workspace is ready for Python / C++ development.

```bash
python3 -m tool project-check --path examples/python_app
python3 -m tool project-check --path examples/cpp_app
```

### `verify`

Offline validation for the runtime and workspace.

```bash
python3 -m tool verify --path . --project-mode
```

### `smoke-test`

End-to-end regression run.

```bash
python3 -m tool smoke-test --project-mode
```

## Project Mode

`project-mode` is the default recommendation.

Characteristics:

- does not replace the system Neovim config
- keeps plugins, Mason tools, state, and cache under the repository
- keeps offline inventories under `vendor/offline/`
- makes CI and local validation consistent across platforms

Runtime paths:

- config: repository root
- data: `cache/bootstrap/data`
- state: `cache/bootstrap/state`
- cache: `cache/bootstrap/cache`

## System Link Mode

Only use this when you intentionally want this repository to become the default Neovim configuration:

```bash
python3 -m tool link --force
python3 -m tool sync --include-mason
```

## Python Workflow Notes

Recommended for real projects:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -U pip
```

Why:

- local interpreter detection works better
- `pyright` prefers `.venv` / `venv`
- `dap-python` can target the local interpreter

## C++ Workflow Notes

Recommended local build flow on Linux / macOS:

```bash
cmake -S . -B build -G Ninja
cmake --build build
```

To improve `clangd`, keep `compile_commands.json` available whenever possible.
