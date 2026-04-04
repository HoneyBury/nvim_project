# nvim-project

English | [简体中文](README.zh-CN.md)

Cross-platform Neovim environment bootstrapper for `Linux`, `macOS`, and `Windows`, focused on Python and C++ development.

## Goals

- Provide one Neovim setup that works across multiple operating systems
- Offer prerequisite checks, installation planning, verification, and smoke testing
- Support isolated `project-mode` instead of forcing takeover of the system `nvim` config
- Support mirror and offline dependency workflows for tools, plugins, and release assets
- Validate Python / C++ LSP, formatting, debugging, and example projects

## Current Status

This repository already includes:

- cross-platform CLI path and dependency discovery
- isolated `project-mode` runtime directories
- prerequisite checks for Python, Node, CMake, Ninja, LLVM, and related tooling
- offline dependency caching for `pip`, `npm`, plugin git mirrors, and selected GitHub Release assets
- local installation from cached GitHub Release assets when available
- GitHub Actions CI on Linux, macOS, and Windows

## Repository Layout

```text
nvim-project/
├── docs/                  # Documentation
├── examples/              # Python / C++ example projects
├── manifests/             # Tool and runtime manifests
├── nvim/                  # Neovim Lua configuration
├── scripts/               # Shell / PowerShell entry scripts
├── tests/                 # Python unit tests
├── tool/                  # Python CLI
└── vendor/offline/        # Offline dependency caches and inventories
```

## Recommended Flow

### 1. Check prerequisites

```bash
python3 -m tool prereq-check --path . --project-mode
```

This focuses on foundational dependencies such as:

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

See [docs/PREREQUISITES.md](docs/PREREQUISITES.md) for details.

### 2. Prepare offline dependency assets

Preview the managed offline layout:

```bash
python3 -m tool cache-deps
```

Download wheels, tarballs, git mirrors, and release assets:

```bash
python3 -m tool cache-deps --execute
```

The offline layout includes:

- selected tool inventory
- per-platform system package manifests
- Mason package inventory
- plugin repository inventories and clone URLs
- GitHub Release asset inventories
- local `pip` wheel cache
- local `npm` tarball and cache directories

### 3. Bootstrap the isolated runtime

```bash
python3 -m tool bootstrap --group common --group python --group cpp --group nvim --execute --project-mode --skip-link
```

If cached GitHub Release assets already exist locally, `install` and `bootstrap` prefer those offline assets.

Helper scripts:

```bash
./scripts/install.sh
```

Windows:

```powershell
./scripts/install.ps1
```

### 4. Verify

```bash
python3 -m tool verify --path . --project-mode
```

### 5. Run smoke tests

```bash
python3 -m tool smoke-test --project-mode
```

### 6. Launch Neovim

```bash
python3 -m tool run --project-mode --
```

## Offline And Mirror Controls

Supported environment variables:

- `NVIM_PROJECT_PIP_INDEX_URL`
- `NVIM_PROJECT_PIP_EXTRA_INDEX_URL`
- `NVIM_PROJECT_NPM_REGISTRY`
- `NVIM_PROJECT_GITHUB_URL_FORMAT`
- `NVIM_PROJECT_GITHUB_RELEASE_URL_FORMAT`
- `NVIM_PROJECT_GITHUB_REPO_ROOT`
- `NVIM_PROJECT_MASON_REGISTRIES`

Current behavior:

- `pip` can use a mirror or local wheel cache
- `npm` can use a mirror or local tarball cache
- `lazy.nvim` bootstrap and plugin git fetches can use a mirror URL template or local bare repositories
- selected tools can cache GitHub Release assets into `vendor/offline/github/releases/`
- cached GitHub Release assets can be installed into a user-local tools directory
- Mason registries can be redirected through environment variables

## Common Commands

```bash
python3 -m tool prereq-check --path . --project-mode
python3 -m tool cache-deps
python3 -m tool cache-deps --execute
python3 -m tool install --group common --group python --group cpp --group nvim
python3 -m tool bootstrap --group common --group python --group cpp --group nvim --execute --project-mode --skip-link
python3 -m tool verify --path . --project-mode
python3 -m tool smoke-test --project-mode
python3 -m tool project-check --path examples/python_app
python3 -m tool project-check --path examples/cpp_app
python3 -m tool run --project-mode --
```

## Modes

### Project Mode

Recommended by default.

Characteristics:

- does not replace the system Neovim configuration
- keeps plugins, Mason tools, state, cache, and offline artifacts inside the repository or user-local tool directories
- makes CI and local validation consistent across platforms

Runtime paths:

- config: repository root
- data: `cache/bootstrap/data`
- state: `cache/bootstrap/state`
- cache: `cache/bootstrap/cache`

### System Link Mode

Only use this when you intentionally want this repository to become your default Neovim config:

```bash
python3 -m tool link --force
python3 -m tool sync --include-mason
```

## CI / CD

GitHub Actions workflows:

- [`.github/workflows/ci.yml`](.github/workflows/ci.yml)
- [`.github/workflows/release.yml`](.github/workflows/release.yml)

`ci.yml` runs on:

- `ubuntu-latest`
- `macos-latest`
- `windows-latest`

Pipeline order:

1. unit tests
2. prerequisite check
3. bootstrap in `project-mode`
4. verify
5. smoke test

`release.yml` publishes source archives for tagged releases.

## Local Validation

Recommended local regression commands:

```bash
python3 -m unittest discover -s tests -v
python3 -m tool prereq-check --path . --project-mode
python3 -m tool cache-deps
python3 -m tool verify --path . --project-mode
python3 -m tool smoke-test --project-mode
```

## Documentation

- [Chinese README](README.zh-CN.md)
- [Usage Guide](docs/USAGE.md)
- [中文使用说明](docs/USAGE.zh-CN.md)
- [Offline Guide](docs/OFFLINE.md)
- [离线与镜像指南](docs/OFFLINE.zh-CN.md)
- [Prerequisites](docs/PREREQUISITES.md)
- [前置依赖说明](docs/PREREQUISITES.zh-CN.md)
- [Versioning Strategy](docs/VERSIONING.md)
- [版本策略](docs/VERSIONING.zh-CN.md)
