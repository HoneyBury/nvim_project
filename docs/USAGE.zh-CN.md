# 使用说明

[English](USAGE.md) | 简体中文

本文档描述当前 `nvim-project` 的跨平台使用方式。

支持平台：

- Linux
- macOS
- Windows

推荐流程：

1. 检查前置依赖
2. 需要时准备离线依赖资产
3. 执行隔离运行时 bootstrap
4. 验证运行时
5. 运行 smoke test
6. 在 `project-mode` 下启动 Neovim

## 1. 检查前置依赖

执行：

```bash
python3 -m tool prereq-check --path . --project-mode
```

重点检查：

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

如果支持的包管理器可用，报告里也会给出建议安装命令。

## 2. 准备离线依赖资产

先查看离线目录规划：

```bash
python3 -m tool cache-deps
```

再执行下载：

```bash
python3 -m tool cache-deps --execute
```

统一管理的文件和目录：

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

当前行为：

- 如果本地 wheel 存在，`pip` 安装优先使用本地 wheel
- 如果本地 tarball 存在，`npm` 安装优先使用本地 tarball
- 如果本地存在 `folke/lazy.nvim.git`，`lazy.nvim` bootstrap 优先走本地仓库
- 插件 Git 拉取可通过 URL 模板重定向到镜像源
- 已声明 GitHub Release 资产的工具可缓存到 `vendor/offline/github/releases/`
- Mason registry 可通过环境变量重定向
- 如果本地资源不存在，则回退到配置的镜像源或默认上游

安装行为：

- 如果某个工具已声明 GitHub Release 资产且本地缓存存在，`install` 和 `bootstrap` 会优先使用本地资产
- 解包后的二进制会安装到用户本地工具目录
- 用户 `scripts/bin` 目录下会生成包装入口，便于后续通过 PATH 调用

相关环境变量：

- `NVIM_PROJECT_PIP_INDEX_URL`
- `NVIM_PROJECT_PIP_EXTRA_INDEX_URL`
- `NVIM_PROJECT_NPM_REGISTRY`
- `NVIM_PROJECT_GITHUB_URL_FORMAT`
- `NVIM_PROJECT_GITHUB_RELEASE_URL_FORMAT`
- `NVIM_PROJECT_GITHUB_REPO_ROOT`
- `NVIM_PROJECT_MASON_REGISTRIES`

## 3. Bootstrap

预览完整流程：

```bash
python3 -m tool bootstrap --group common --group python --group cpp --group nvim --project-mode --skip-link
```

正式执行：

```bash
python3 -m tool bootstrap --group common --group python --group cpp --group nvim --execute --project-mode --skip-link
```

Shell 脚本：

```bash
./scripts/install.sh
```

PowerShell 脚本：

```powershell
./scripts/install.ps1
```

## 4. Verify

执行离线验证：

```bash
python3 -m tool verify --path . --project-mode
```

验证内容包括：

- Neovim 配置健康状态
- 插件 lockfile 状态
- Mason 包状态
- `init.lua` 的 headless 加载
- 工作区级别的 Python / C++ 检查

## 5. Smoke Test

执行端到端 smoke test：

```bash
python3 -m tool smoke-test --project-mode
```

覆盖内容：

- Python 示例测试
- C++ 示例配置和构建
- 运行 C++ 示例二进制
- Python LSP 挂载检查
- C++ LSP 挂载检查

平台差异：

- Linux 和 macOS 使用 `CMake + Ninja`
- Windows 使用 `Visual Studio 17 2022`

## 6. 启动 Neovim

在项目隔离运行时下启动：

```bash
python3 -m tool run --project-mode --
```

打开指定文件：

```bash
python3 -m tool run --project-mode -- examples/python_app/src/demo/__init__.py
python3 -m tool run --project-mode -- examples/cpp_app/src/main.cpp
```

Shell 脚本：

```bash
./scripts/run.sh
```

PowerShell 脚本：

```powershell
./scripts/run.ps1
```

## 命令参考

### `prereq-check`

前置依赖检查。

```bash
python3 -m tool prereq-check --path . --project-mode
```

### `cache-deps`

预览或填充统一管理的离线缓存。

```bash
python3 -m tool cache-deps
python3 -m tool cache-deps --execute
```

### `check`

按工具组做通用可用性检查。

```bash
python3 -m tool check
python3 -m tool check --group python --group cpp
python3 -m tool check --tool black --tool debugpy
```

### `doctor`

详细环境报告。

```bash
python3 -m tool doctor --path .
python3 -m tool doctor --path . --project-mode
```

### `status`

显示当前仓库与系统 Neovim 配置之间的关系。

```bash
python3 -m tool status --path .
python3 -m tool status --path . --project-mode
```

### `install`

根据 manifest 安装缺失工具，优先使用本地离线资产。

```bash
python3 -m tool install --group common --group python --group cpp --group nvim
python3 -m tool install --group common --group python --execute
```

### `bootstrap`

完整环境引导命令。

```bash
python3 -m tool bootstrap --group common --group python --group cpp --group nvim
python3 -m tool bootstrap --group common --group python --group cpp --group nvim --execute --project-mode --skip-link
```

常用参数：

- `--project-mode`
- `--skip-link`
- `--skip-install`
- `--skip-sync`
- `--skip-mason`

### `run`

使用当前项目配置启动 Neovim。

```bash
python3 -m tool run --project-mode --
```

### `sync`

执行 Lazy 插件同步，可选顺带执行 Mason。

```bash
python3 -m tool sync --project-mode
python3 -m tool sync --project-mode --include-mason
```

### `mason-sync`

仅执行 Mason 管理工具同步。

```bash
python3 -m tool mason-sync --project-mode
```

### `project-check`

检查某个工作区是否适合直接开始 Python / C++ 开发。

```bash
python3 -m tool project-check --path examples/python_app
python3 -m tool project-check --path examples/cpp_app
```

### `verify`

离线验证运行时和工作区。

```bash
python3 -m tool verify --path . --project-mode
```

### `smoke-test`

端到端回归测试。

```bash
python3 -m tool smoke-test --project-mode
```

## Project Mode

`project-mode` 是默认推荐方式。

特点：

- 不替换系统默认 Neovim 配置
- 插件、Mason、状态和缓存保存在仓库内部
- 离线清单保存在 `vendor/offline/`
- 便于三平台和 CI 保持一致验证

运行目录：

- config: 仓库根目录
- data: `cache/bootstrap/data`
- state: `cache/bootstrap/state`
- cache: `cache/bootstrap/cache`

## System Link Mode

只有在你明确想让当前仓库接管默认 Neovim 配置时才使用：

```bash
python3 -m tool link --force
python3 -m tool sync --include-mason
```

## Python 工作流建议

对于真实 Python 项目，建议：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -U pip
```

原因：

- 本地解释器识别更稳定
- `pyright` 会优先识别 `.venv` / `venv`
- `dap-python` 可以直接指向本地解释器

## C++ 工作流建议

Linux / macOS 下推荐：

```bash
cmake -S . -B build -G Ninja
cmake --build build
```

为了让 `clangd` 工作更好，建议尽量提供 `compile_commands.json`。
