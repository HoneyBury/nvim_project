# 前置依赖

[English](PREREQUISITES.md) | 简体中文

如果你想在执行 bootstrap 之前先得到一份聚焦于基础依赖的报告，可以先运行：

```bash
python3 -m tool prereq-check --path . --project-mode
```

`prereq-check` 会报告：

- 当前操作系统与包管理器
- 基础运行时和构建工具是否可用
- 如果宿主包管理器可用，则给出建议安装命令
- `project-mode` 下的工作区状态

重点覆盖的基础依赖包括：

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

推荐顺序：

```bash
python3 -m tool prereq-check --path . --project-mode
python3 -m tool cache-deps
python3 -m tool bootstrap --group common --group python --group cpp --group nvim --execute --project-mode --skip-link
python3 -m tool verify --path . --project-mode
python3 -m tool smoke-test --project-mode
```
