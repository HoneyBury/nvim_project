# nvim-project

English | [简体中文](README.zh-CN.md)

Cross-platform Neovim environment bootstrapper for `Linux`, `macOS`, and `Windows`, focused on Python and C++ development.

## Goals

- Provide one Neovim setup that works across multiple operating systems
- Offer prerequisite checks, installation planning, verification, and smoke testing
- Support isolated `project-mode` instead of forcing takeover of the system `nvim` config
- Validate Python / C++ LSP, formatting, debugging, and example projects

## Current Status

This repository already includes:

- cross-platform CLI path and dependency discovery
- isolated `project-mode` runtime directories
- prerequisite checks for Python, Node, CMake, Ninja, LLVM, and related tooling
- Windows-specific C++ smoke-test handling through Visual Studio generators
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
└── tool/                  # Python CLI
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

### 2. Bootstrap the isolated runtime

```bash
python3 -m tool bootstrap --group common --group python --group cpp --group nvim --execute --project-mode --skip-link
```

Or use the helper scripts:

```bash
./scripts/install.sh
```

Windows:

```powershell
./scripts/install.ps1
```

### 2.5. Prepare offline dependency assets

Create and manage the local offline cache layout:

```bash
python3 -m tool cache-deps
```

Download pip wheels and npm tarballs into `vendor/offline/`:

```bash
python3 -m tool cache-deps --execute
```

The generated offline directory tracks:

- selected tool inventory
- per-platform system package manifests
- Mason package inventory
- GitHub plugin repository inventory and clone URLs
- local pip wheel cache
- local npm tarball and cache directories

Mirror and offline source controls:

- `NVIM_PROJECT_PIP_INDEX_URL`
- `NVIM_PROJECT_PIP_EXTRA_INDEX_URL`
- `NVIM_PROJECT_NPM_REGISTRY`
- `NVIM_PROJECT_GITHUB_URL_FORMAT`
- `NVIM_PROJECT_GITHUB_RELEASE_URL_FORMAT`
- `NVIM_PROJECT_GITHUB_REPO_ROOT`
- `NVIM_PROJECT_MASON_REGISTRIES`

With these settings:

- `pip` can use a mirror or local wheel cache
- `npm` can use a mirror or local tarball cache
- `lazy.nvim` bootstrap and plugin git fetches can use a mirror URL template or local bare repositories
- GitHub Release assets can use a mirror URL template and local cache directory
- Mason can use alternate registries
- `install` and `bootstrap` can prefer cached GitHub Release assets when they are already present locally

### 3. Verify

```bash
python3 -m tool verify --path . --project-mode
```

### 4. Run smoke tests

```bash
python3 -m tool smoke-test --project-mode
```

### 5. Launch Neovim

```bash
python3 -m tool run --project-mode --
```

## Common Commands

```bash
python3 -m tool prereq-check --path . --project-mode
python3 -m tool status --path . --project-mode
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
- keeps plugins, Mason tools, state, and cache inside the repository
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

## Toolchain

Python:

- `pyright`
- `ruff`
- `black`
- `pytest`
- `debugpy`

C++:

- `clangd`
- `clang-format`
- `cmake`
- `cmake-format`
- `ninja`
- `codelldb`

Formatting and Neovim support:

- `stylua`
- `shfmt`
- `taplo`

## Platform Notes

### Linux / macOS

- C++ smoke tests use `CMake + Ninja`
- Python tools generally come from `pip`
- Node-based tools generally come from `npm`

### Windows

- the CLI detects user-level script directories and common LLVM install paths
- `winget` is only treated as valid when it is actually executable
- C++ smoke tests use `Visual Studio 17 2022`
- Mason-managed tools are kept under the `project-mode` runtime directory

## Scripts

Linux / macOS:

- `scripts/install.sh`
- `scripts/run.sh`
- `scripts/smoke.sh`

Windows:

- `scripts/install.ps1`
- `scripts/run.ps1`
- `scripts/smoke.ps1`

Install scripts now:

- check Python availability first
- run `prereq-check`
- then run bootstrap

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
python3 -m tool verify --path . --project-mode
python3 -m tool smoke-test --project-mode
```

## Documentation

- [Chinese README](README.zh-CN.md)
- [Usage Guide](docs/USAGE.md)
- [中文使用说明](docs/USAGE.zh-CN.md)
- [Prerequisites](docs/PREREQUISITES.md)
- [前置依赖说明](docs/PREREQUISITES.zh-CN.md)
