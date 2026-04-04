# nvim-project

[English](README.md) | 简体中文

这是一个面向 `Linux`、`macOS`、`Windows` 的跨平台 Neovim 环境引导项目，重点覆盖 Python 和 C++ 开发场景。

## 项目目标

- 提供一套可跨平台运行的 Neovim 配置
- 提供前置依赖检查、安装规划、环境验证和 smoke test
- 支持隔离的 `project-mode`，不强制接管系统默认 `nvim`
- 支持镜像源和离线依赖工作流，覆盖工具、插件和 Release 资产
- 验证 Python / C++ 的 LSP、格式化、调试和示例工程

## 当前状态

当前仓库已经具备：

- 跨平台 CLI 路径与依赖发现逻辑
- `project-mode` 隔离运行目录
- Python、Node、CMake、Ninja、LLVM 等前置依赖检查
- `pip`、`npm`、插件 Git 镜像、GitHub Release 资产的离线缓存能力
- 本地已缓存 GitHub Release 资产时的离线安装能力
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
├── tool/                  # Python CLI
└── vendor/offline/        # 离线依赖缓存和清单
```

## 推荐使用顺序

### 1. 检查前置依赖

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

详细说明见 [docs/PREREQUISITES.zh-CN.md](docs/PREREQUISITES.zh-CN.md)。

### 2. 准备离线依赖资产

先查看离线目录规划：

```bash
python3 -m tool cache-deps
```

再执行下载：

```bash
python3 -m tool cache-deps --execute
```

离线目录会统一管理：

- 选中工具清单
- 各平台系统包清单
- Mason 包清单
- 插件仓库清单与克隆地址清单
- GitHub Release 资产清单
- 本地 `pip` wheel 缓存
- 本地 `npm` tarball 与 cache 目录

### 3. 执行 bootstrap

```bash
python3 -m tool bootstrap --group common --group python --group cpp --group nvim --execute --project-mode --skip-link
```

如果本地已经存在缓存的 GitHub Release 资产，`install` 和 `bootstrap` 会优先使用这些离线资产。

辅助脚本：

```bash
./scripts/install.sh
```

Windows：

```powershell
./scripts/install.ps1
```

### 4. 做验证

```bash
python3 -m tool verify --path . --project-mode
```

### 5. 跑 smoke test

```bash
python3 -m tool smoke-test --project-mode
```

### 6. 启动 Neovim

```bash
python3 -m tool run --project-mode --
```

## 离线与镜像配置

支持的环境变量：

- `NVIM_PROJECT_PIP_INDEX_URL`
- `NVIM_PROJECT_PIP_EXTRA_INDEX_URL`
- `NVIM_PROJECT_NPM_REGISTRY`
- `NVIM_PROJECT_GITHUB_URL_FORMAT`
- `NVIM_PROJECT_GITHUB_RELEASE_URL_FORMAT`
- `NVIM_PROJECT_GITHUB_REPO_ROOT`
- `NVIM_PROJECT_MASON_REGISTRIES`

当前行为：

- `pip` 可走镜像或本地 wheel 缓存
- `npm` 可走镜像或本地 tarball 缓存
- `lazy.nvim` 和插件 Git 下载可走镜像模板或本地裸仓库
- 部分工具可把 GitHub Release 资产缓存到 `vendor/offline/github/releases/`
- 已缓存的 GitHub Release 资产可安装到用户本地工具目录
- Mason registry 可通过环境变量重定向

## 常用命令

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

## 运行模式

### Project Mode

默认推荐。

特点：

- 不替换系统默认 Neovim 配置
- 插件、Mason、状态、缓存和离线资产保存在仓库内部或用户本地工具目录
- 便于三平台本地环境和 CI 保持一致

运行目录：

- config: 仓库根目录
- data: `cache/bootstrap/data`
- state: `cache/bootstrap/state`
- cache: `cache/bootstrap/cache`

### System Link Mode

只有在你明确要让当前仓库接管系统默认 Neovim 配置时才使用：

```bash
python3 -m tool link --force
python3 -m tool sync --include-mason
```

## CI / CD

GitHub Actions 工作流：

- [`.github/workflows/ci.yml`](.github/workflows/ci.yml)
- [`.github/workflows/release.yml`](.github/workflows/release.yml)

`ci.yml` 运行平台：

- `ubuntu-latest`
- `macos-latest`
- `windows-latest`

流水线顺序：

1. 单元测试
2. 前置依赖检查
3. `project-mode` bootstrap
4. verify
5. smoke test

`release.yml` 会为打标签的版本发布源码归档。

## 本地回归

建议执行：

```bash
python3 -m unittest discover -s tests -v
python3 -m tool prereq-check --path . --project-mode
python3 -m tool cache-deps
python3 -m tool verify --path . --project-mode
python3 -m tool smoke-test --project-mode
```

## 文档

- [English README](README.md)
- [Usage Guide](docs/USAGE.md)
- [中文使用说明](docs/USAGE.zh-CN.md)
- [Offline Guide](docs/OFFLINE.md)
- [离线与镜像指南](docs/OFFLINE.zh-CN.md)
- [Prerequisites](docs/PREREQUISITES.md)
- [前置依赖说明](docs/PREREQUISITES.zh-CN.md)
- [Versioning Strategy](docs/VERSIONING.md)
- [版本策略](docs/VERSIONING.zh-CN.md)
