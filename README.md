# nvim-project

跨平台 Neovim 环境引导项目，面向 `Linux`、`macOS`、`Windows`，重点覆盖 Python 和 C++ 开发场景。

项目目标：

- 统一一套可跨平台运行的 Neovim 配置
- 提供前置依赖检查、安装规划、环境验证和端到端 smoke test
- 支持 `project-mode` 隔离运行，不强制接管系统默认 `nvim`
- 支持 Python / C++ 的 LSP、格式化、调试和示例工程验证

## 当前状态

当前仓库已经补齐以下能力：

- Windows / Linux / macOS 的 CLI 路径和依赖发现逻辑
- `project-mode` 下的隔离数据目录
- Python / Node / CMake / Ninja / LLVM 等基础依赖检查
- Windows 下 smoke test 的 Visual Studio 构建路径
- GitHub Actions 三平台 CI

## 目录结构

```text
nvim-project/
├── docs/                  # 使用说明与补充文档
├── examples/              # Python / C++ 示例工程
├── manifests/             # 工具、语言、Neovim 期望状态清单
├── nvim/                  # Neovim Lua 配置
├── scripts/               # Shell / PowerShell 快捷脚本
├── tests/                 # Python 单元测试
└── tool/                  # Python CLI
```

## 推荐使用顺序

### 1. 先检查前置依赖

```bash
python3 -m tool prereq-check --path . --project-mode
```

这个命令会重点检查：

- `python` / `pip`
- `node`
- `nvim`
- `cmake`
- `ninja`
- `git` / `curl` / `ripgrep` / `fd`

对应补充说明见 [docs/PREREQUISITES.md](D:/Program/nvim_project/docs/PREREQUISITES.md)。

### 2. 执行 bootstrap

```bash
python3 -m tool bootstrap --group common --group python --group cpp --group nvim --execute --project-mode --skip-link
```

或直接使用脚本：

```bash
./scripts/install.sh
```

Windows:

```powershell
./scripts/install.ps1
```

### 3. 做离线验证

```bash
python3 -m tool verify --path . --project-mode
```

### 4. 做端到端 smoke test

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

## project-mode 与接管模式

### project-mode

推荐默认使用。

特点：

- 不覆盖系统默认 Neovim 配置
- 插件、Mason、缓存都写入项目隔离目录
- 便于在三平台上做一致验证

相关目录：

- 配置根：仓库根目录
- 数据目录：`cache/bootstrap/data`
- 状态目录：`cache/bootstrap/state`
- 缓存目录：`cache/bootstrap/cache`

### 接管系统默认配置

确认这套配置满足需求后，再执行：

```bash
python3 -m tool link --force
python3 -m tool sync --include-mason
```

说明：

- 这会影响系统默认 `nvim`
- 已存在的配置目录会先备份
- 在 CI 和日常验证里，默认不建议直接接管

## 关键工具链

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

Neovim / formatting:

- `stylua`
- `shfmt`
- `taplo`

## 跨平台说明

### Linux / macOS

- C++ smoke test 默认走 `CMake + Ninja`
- Python 工具优先走 `pip`
- Node 工具优先走 `npm`

### Windows

- 基础工具优先识别用户级脚本目录与常见 LLVM 安装路径
- `winget` 只有在“可执行”时才会被识别为有效包管理器
- C++ smoke test 默认走 `Visual Studio 17 2022` 生成器
- Mason 管理的 `clangd` / `codelldb` / `stylua` 等工具优先放在 `project-mode` 数据目录下

## 脚本入口

Linux / macOS:

- [scripts/install.sh](D:/Program/nvim_project/scripts/install.sh)
- [scripts/run.sh](D:/Program/nvim_project/scripts/run.sh)
- [scripts/smoke.sh](D:/Program/nvim_project/scripts/smoke.sh)

Windows:

- [scripts/install.ps1](D:/Program/nvim_project/scripts/install.ps1)
- [scripts/run.ps1](D:/Program/nvim_project/scripts/run.ps1)
- [scripts/smoke.ps1](D:/Program/nvim_project/scripts/smoke.ps1)

这些脚本现在都会先做最基本的 Python 可用性判断；安装脚本还会先跑 `prereq-check`。

## CI / CD

仓库已配置 GitHub Actions：

- [ci.yml](D:/Program/nvim_project/.github/workflows/ci.yml)
  在 `ubuntu-latest`、`macos-latest`、`windows-latest` 上执行：
  `unittest` -> `prereq-check` -> `bootstrap --project-mode` -> `verify` -> `smoke-test`
- [release.yml](D:/Program/nvim_project/.github/workflows/release.yml)
  在打 `v*` tag 时打包源码归档并上传到 GitHub Release

## 本地验证

当前建议的本地回归命令：

```bash
python3 -m unittest discover -s tests -v
python3 -m tool prereq-check --path . --project-mode
python3 -m tool verify --path . --project-mode
python3 -m tool smoke-test --project-mode
```

## 补充文档

- [docs/PREREQUISITES.md](D:/Program/nvim_project/docs/PREREQUISITES.md)
- [docs/USAGE.md](D:/Program/nvim_project/docs/USAGE.md)
