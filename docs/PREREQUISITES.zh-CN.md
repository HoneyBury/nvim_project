# 前置依赖

[English](PREREQUISITES.md) | 简体中文

如果你希望在执行 bootstrap 之前先获得一份聚焦基础运行时和构建工具的报告，可以先执行：

```bash
python3 -m tool prereq-check --path . --project-mode
```

## `prereq-check` 会报告什么

- 当前操作系统和包管理器
- 基础运行时与构建工具是否可用
- 如果支持的包管理器可用，则给出建议安装命令
- `project-mode` 下的工作区状态

核心前置依赖包括：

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

## 推荐执行顺序

```bash
python3 -m tool prereq-check --path . --project-mode
python3 -m tool cache-deps
python3 -m tool bootstrap --group common --group python --group cpp --group nvim --execute --project-mode --skip-link
python3 -m tool verify --path . --project-mode
python3 -m tool smoke-test --project-mode
```

## 说明

- 如果你的网络环境受限，建议尽早执行 `cache-deps`，先把离线清单和缓存目录准备好
- 如果本地已经存在离线资产，后续 `install` 和 `bootstrap` 会优先使用这些缓存
- 本地开发和 CI 都建议使用 `project-mode`，这样不会接管系统默认的 Neovim 配置
