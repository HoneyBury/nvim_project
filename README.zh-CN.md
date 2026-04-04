# nvim-project

[English](README.md) | 简体中文

这是一个面向 `Linux`、`macOS`、`Windows` 的跨平台 Neovim 环境引导项目，重点覆盖 Python 和 C++ 开发场景。

## 项目目标

- 提供一套可跨平台运行的 Neovim 配置
- 提供前置依赖检查、安装规划、环境验证和 smoke test
- 支持隔离的 `project-mode`，不强制接管系统默认 `nvim`
- 验证 Python / C++ 的 LSP、格式化、调试和示例工程

## 当前状态

当前仓库已经具备：

- 跨平台 CLI 路径与依赖发现逻辑
- `project-mode` 的隔离运行目录
- Python、Node、CMake、Ninja、LLVM 等前置依赖检查
- Windows 下基于 Visual Studio 生成器的 C++ smoke test
- Linux / macOS / Windows 三平台 GitHub Actions CI

## 仓库结构

```text
nvim-project/
├── docs/                  # 文档
├── examples/              # Python / C++ 示例工程
├── manifests/             # 工具与运行时清单
├── nvim/                  # Neovim Lua 配置
├── scripts/               # Shell / PowerShell 脚本入口
├── tests/                 # Python 单元测试
└── tool/                  # Python CLI
```

## 推荐使用顺序

### 1. 检查前置依赖

```bash
python3 -m tool prereq-check --path . --project-mode
```

这个命令会重点检查：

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

详细说明见 [docs/PREREQUISITES.zh-CN.md](docs/PREREQUISITES.zh-CN.md)。

### 2. 执行 bootstrap

```bash
python3 -m tool bootstrap --group common --group python --group cpp --group nvim --execute --project-mode --skip-link
```

也可以直接使用脚本：

```bash
./scripts/install.sh
```

Windows:

```powershell
./scripts/install.ps1
```

### 2.5. 准备离线依赖目录

创建并管理本地离线依赖目录：

```bash
python3 -m tool cache-deps
```

把 `pip wheel` 和 `npm tarball` 下载到 `vendor/offline/`：

```bash
python3 -m tool cache-deps --execute
```

这个离线目录会统一管理：

- 当前选中的工具清单
- 各平台系统包清单
- Mason 包清单
- GitHub 插件仓库清单和克隆地址清单
- 本地 pip wheel 缓存
- 本地 npm tarball 与 cache 目录

可用的镜像与离线环境变量：

- `NVIM_PROJECT_PIP_INDEX_URL`
- `NVIM_PROJECT_PIP_EXTRA_INDEX_URL`
- `NVIM_PROJECT_NPM_REGISTRY`
- `NVIM_PROJECT_GITHUB_URL_FORMAT`
- `NVIM_PROJECT_GITHUB_RELEASE_URL_FORMAT`
- `NVIM_PROJECT_GITHUB_REPO_ROOT`
- `NVIM_PROJECT_MASON_REGISTRIES`

当前支持：

- `pip` 走镜像或本地 wheel 缓存
- `npm` 走镜像或本地 tarball 缓存
- `lazy.nvim` 和插件 Git 下载走镜像模板或本地裸仓库
- GitHub Release 资产可走镜像模板和本地缓存目录
- Mason 走可配置 registry
- `install` 和 `bootstrap` 在本地已有缓存时可优先使用 GitHub Release 离线资产

### 3. 做离线验证

```bash
python3 -m tool verify --path . --project-mode
```

### 4. 运行 smoke test

```bash
python3 -m tool smoke-test --project-mode
```

### 5. 启动 Neovim

```bash
python3 -m tool run --project-mode --
```

## 常用命令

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

## 运行模式

### Project Mode

默认推荐使用。

特点：

- 不覆盖系统默认 Neovim 配置
- 插件、Mason、状态和缓存都保存在仓库内部
- 便于三平台本地和 CI 做一致验证

运行目录：

- config: 仓库根目录
- data: `cache/bootstrap/data`
- state: `cache/bootstrap/state`
- cache: `cache/bootstrap/cache`

### System Link Mode

只有在你明确要把当前仓库接管为系统默认 Neovim 配置时才使用：

```bash
python3 -m tool link --force
python3 -m tool sync --include-mason
```

## 工具链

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

格式化与 Neovim 配套工具：

- `stylua`
- `shfmt`
- `taplo`

## 平台差异

### Linux / macOS

- C++ smoke test 使用 `CMake + Ninja`
- Python 工具通常通过 `pip`
- Node 工具通常通过 `npm`

### Windows

- CLI 会额外识别用户级脚本目录和常见 LLVM 安装目录
- `winget` 只有在真正可执行时才会被当作可用包管理器
- C++ smoke test 使用 `Visual Studio 17 2022`
- Mason 管理的工具优先放在 `project-mode` 的数据目录里

## 脚本入口

Linux / macOS:

- `scripts/install.sh`
- `scripts/run.sh`
- `scripts/smoke.sh`

Windows:

- `scripts/install.ps1`
- `scripts/run.ps1`
- `scripts/smoke.ps1`

安装脚本现在会：

- 先检查 Python 是否可用
- 先跑 `prereq-check`
- 再执行 bootstrap

## CI / CD

GitHub Actions 工作流：

- [`.github/workflows/ci.yml`](.github/workflows/ci.yml)
- [`.github/workflows/release.yml`](.github/workflows/release.yml)

`ci.yml` 会在以下平台运行：

- `ubuntu-latest`
- `macos-latest`
- `windows-latest`

流水线顺序：

1. 单元测试
2. 前置依赖检查
3. `project-mode` bootstrap
4. verify
5. smoke test

`release.yml` 会在打 tag 后发布源码归档。

## 本地验证

建议的本地回归命令：

```bash
python3 -m unittest discover -s tests -v
python3 -m tool prereq-check --path . --project-mode
python3 -m tool verify --path . --project-mode
python3 -m tool smoke-test --project-mode
```

## 文档

- [English README](README.md)
- [Usage Guide](docs/USAGE.md)
- [中文使用说明](docs/USAGE.zh-CN.md)
- [Prerequisites](docs/PREREQUISITES.md)
- [前置依赖说明](docs/PREREQUISITES.zh-CN.md)
