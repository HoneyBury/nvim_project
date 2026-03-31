# 使用说明

## 项目定位

这个项目用于管理一套面向 `macOS`、`Linux`、`Windows` 的跨平台 Neovim 配置，并提供：

- Neovim 配置本体
- Python / C++ 开发工具安装与检查
- 隔离运行模式，不覆盖已有 `~/.config/nvim`
- 一键验证脚本与示例工程

默认推荐使用“并存模式”。
也就是：先在项目自己的隔离目录中安装插件与工具，确认没有问题后，再决定是否接管系统默认 Neovim 配置。

## 目录说明

```text
nvim-project/
├── docs/                  # 详细文档
├── examples/              # Python / C++ 示例项目
├── manifests/             # 工具、语言、Neovim 期望状态清单
├── nvim/                  # Neovim Lua 配置
├── scripts/               # Shell / PowerShell 快捷脚本
├── tests/                 # Python 单元测试
└── tool/                  # Python CLI
```

## 前置依赖

### 必需依赖

在首次运行前，需要确保系统里至少有这些基础命令：

- `git`
- `python3`
- `nvim`

如果你准备让 CLI 帮你自动安装其他开发工具，建议本机还具备可用的系统包管理器：

- macOS: `brew`
- Ubuntu / Debian: `apt`
- Fedora: `dnf`
- Arch: `pacman`
- Windows: `winget` 或 `scoop`

### 推荐依赖

如果希望获得完整体验，建议系统中具备：

- `node`
- `ripgrep`
- `fd`
- `cmake`
- `ninja`
- `shfmt`
- `taplo`

如果你会经常编辑 `CMakeLists.txt`、`*.cmake` 之类文件，也建议补上：

- `cmake-format`

说明：

- 项目会尽量自动处理缺失项。
- 在 `project-mode` 下，部分 Python / LSP / DAP 工具会优先通过 Mason 安装，而不是直接写入系统 Python。
- 对 Homebrew Python 这类启用 PEP 668 的环境，这一点尤其重要。

## 两种运行模式

### 1. 并存模式，推荐

特点：

- 不覆盖系统 `~/.config/nvim`
- 所有插件、Mason 工具、缓存都落在项目自己的隔离目录
- 适合先试用、调试、验证

相关目录：

- 配置根：项目目录本身
- 数据目录：`cache/bootstrap/data`
- 状态目录：`cache/bootstrap/state`
- 缓存目录：`cache/bootstrap/cache`

### 2. 接管模式

特点：

- 把系统默认 Neovim 配置目录链接到当前项目
- 之后直接执行 `nvim` 就是在使用这套配置

风险：

- 会影响你当前默认 Neovim
- 如果本机已经有自己的 `~/.config/nvim`，需要使用 `--force`

## 快速开始

### 并存模式快速开始

```bash
python3 -m tool status --path . --project-mode
python3 -m tool bootstrap --group common --group python --group cpp --group nvim --execute --project-mode --skip-link
python3 -m tool verify --path . --project-mode
./scripts/run.sh
```

如果只想一条脚本跑完安装：

```bash
./scripts/install.sh
```

安装完成后，建议再跑一轮端到端检查：

```bash
./scripts/smoke.sh
```

### 接管系统默认 Neovim

只有在你确认这套配置已经满足需求时，再执行：

```bash
python3 -m tool link --force
python3 -m tool sync --include-mason
```

说明：

- `link --force` 会先备份你现有的配置目录
- 如果你不加 `--force` 且目标目录已存在，CLI 会拒绝覆盖

## CLI 命令说明

### `check`

检查请求的工具是否存在，并给出建议安装命令。

```bash
python3 -m tool check
python3 -m tool check --group python --group cpp
python3 -m tool check --tool black --tool debugpy
```

### `doctor`

输出更完整的环境报告，包括：

- 系统平台
- 包管理器
- Neovim 配置链接状态
- 插件锁文件状态
- Mason 工具状态
- 当前工作区健康检查

```bash
python3 -m tool doctor --path .
python3 -m tool doctor --path . --project-mode
```

### `status`

专门查看“当前项目”和“系统默认 Neovim 配置”的关系，适合并存模式使用。

```bash
python3 -m tool status --path .
python3 -m tool status --path . --project-mode
```

### `install`

只负责安装命令行工具，不执行 Neovim 插件同步。

```bash
python3 -m tool install --group common --group python --group cpp --group nvim
python3 -m tool install --group common --group python --execute
```

### `bootstrap`

完整引导命令。
默认预览，不会真正执行；需要加 `--execute`。

```bash
python3 -m tool bootstrap --group common --group python --group cpp --group nvim
python3 -m tool bootstrap --group common --group python --group cpp --group nvim --execute --project-mode --skip-link
```

常见参数：

- `--project-mode`：使用隔离运行目录
- `--skip-link`：不链接系统默认 Neovim 配置
- `--skip-install`：跳过系统工具安装
- `--skip-sync`：跳过插件同步
- `--skip-mason`：跳过 Mason 工具安装

### `run`

使用本项目配置启动 Neovim。

```bash
python3 -m tool run --project-mode --
python3 -m tool run --project-mode -- path/to/file.py
python3 -m tool run --project-mode -- examples/cpp_app/src/main.cpp
```

也可以直接用脚本：

```bash
./scripts/run.sh
./scripts/run.sh examples/python_app/src/demo/__init__.py
```

### `sync`

同步 Lazy 插件；可选顺带同步 Mason。

```bash
python3 -m tool sync --project-mode
python3 -m tool sync --project-mode --include-mason
```

### `mason-sync`

只同步 Mason 托管工具。

```bash
python3 -m tool mason-sync --project-mode
```

### `verify`

离线验证配置本体是否可加载，以及关键资源是否齐全。

```bash
python3 -m tool verify --path .
python3 -m tool verify --path . --project-mode
```

### `project-check`

检查一个具体工作区是否适合直接开始 Python / C++ 开发。

```bash
python3 -m tool project-check --path examples/python_app
python3 -m tool project-check --path examples/cpp_app
```

### `smoke-test`

运行项目内置的端到端回归，包括：

- Python 示例测试
- C++ 示例配置与构建
- C++ 可执行程序运行
- Python / C++ 文件的 LSP 挂载检查

```bash
python3 -m tool smoke-test --project-mode
```

## 脚本说明

### `scripts/install.sh`

用途：

- 在并存模式下完成一次完整 bootstrap
- 不覆盖你现有系统 Neovim 配置

执行：

```bash
./scripts/install.sh
```

### `scripts/run.sh`

用途：

- 用这套项目配置启动 Neovim

执行：

```bash
./scripts/run.sh
./scripts/run.sh examples/python_app/src/demo/__init__.py
```

### `scripts/smoke.sh`

用途：

- 运行端到端回归检查

执行：

```bash
./scripts/smoke.sh
```

### PowerShell 脚本

Windows 下可使用：

- `scripts/install.ps1`
- `scripts/run.ps1`
- `scripts/smoke.ps1`

## Python 工作流建议

### 推荐方式

对于真实 Python 项目，建议始终使用项目本地虚拟环境：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -U pip
```

这样做的好处：

- `pyright` 会优先识别 `.venv` / `venv`
- `dap-python` 会优先使用本地解释器
- 项目依赖与系统 Python 隔离

### 说明

在你的当前机器上：

- `pytest` 命令可直接使用
- 但 `python3 -m pytest` 可能不可用，因为它是通过 Homebrew 安装的应用，而不是装进当前 Python 模块环境里的包

所以更推荐：

```bash
pytest
```

而不是：

```bash
python3 -m pytest
```

## C++ 工作流建议

推荐使用 `CMake + Ninja`：

```bash
cmake -S . -B build -G Ninja
cmake --build build
```

为了让 `clangd` 工作得更好，建议确保项目根目录或构建目录里存在：

- `compile_commands.json`

示例项目已经启用了：

```cmake
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)
```

如果你平时会频繁改 `CMakeLists.txt`、工具链文件或 Conan 相关构建脚本，推荐一起装上：

```bash
python3 -m tool check --tool cmake-format
```

这样 `<leader>f` 和保存时格式化就能直接覆盖 CMake 文件。

## 常用 Neovim 键位

- `<leader>ff`：查找文件
- `<leader>fg`：全局搜索
- `<leader>fw`：搜索当前单词
- `<leader>fr`：恢复上一次 Telescope 搜索
- `<leader>e`：切换文件树
- `<leader>fe`：在文件树中定位当前文件
- `gd`：跳转定义
- `gD`：跳转声明
- `gi`：跳转实现
- `gr`：查看引用
- `K`：悬浮信息
- `<leader>f`：格式化
- `<leader>tt`：切换项目根目录终端
- `<leader>tf`：切换浮动终端
- `<esc><esc>`：从终端输入模式回到普通模式
- `<leader>gs`：打开 Git 状态
- `<leader>gp`：预览当前 hunk
- `<leader>gb`：查看当前行 blame
- `[h` / `]h`：跳转上一个 / 下一个 hunk
- `<leader>dc`：继续调试
- `<leader>db`：切换断点
- `<leader>du`：切换 DAP UI

## 当前编辑体验

这套配置现在更贴近“终端内完成日常开发”的用法：

- 左侧是基础文件树，不追求花哨，但会显示 Git 状态
- 搜索和跳转仍然以 `Telescope + LSP` 为主
- 终端内可以直接开项目根目录 shell，方便跑 `cmake`、`conan`、`pytest`、二进制程序
- Git 既有轻量行内标记，也有完整 `:Git` 工作流
- 保存时会自动格式化，手动也可以随时按 `<leader>f`

当前格式化覆盖文件类型：

- `python`
- `c`
- `cpp`
- `lua`
- `sh` / `bash` / `zsh`
- `toml`
- `cmake`

## 已知情况

### `pyright` 在 headless smoke-test 中出现 `EMFILE`

现状：

- 这是当前已知的 watcher 告警噪音
- 目前不会阻止 `pyright` 客户端挂载
- 对正常交互式编辑影响有限

影响：

- `smoke-test` 输出里可能会看到这类告警
- 但只要最后能看到 `pyright` 已挂载，就不算阻塞问题

### 系统默认 Neovim 还没有接管

如果你在 `status` / `verify` 中看到：

- `Config target exists but is not linked to this project`

这在并存模式下是正常的，不是故障。

## 推荐日常使用方式

### 日常开发

```bash
./scripts/run.sh
```

### 升级插件和工具

```bash
python3 -m tool sync --project-mode --include-mason
```

### 重新做健康检查

```bash
python3 -m tool verify --path . --project-mode
python3 -m tool smoke-test --project-mode
```

### 决定接管系统默认 Neovim 后

```bash
python3 -m tool link --force
python3 -m tool sync --include-mason
```
