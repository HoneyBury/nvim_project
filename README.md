# nvim-project

一个面向 `macOS`、`Linux`、`Windows` 的跨平台 Neovim 配置与环境引导项目，重点用于 Python 和 C++ 开发。

## 项目目标

- 统一一套适用于多平台的 Neovim 配置
- 提供环境安装、检查、配置链接、插件同步能力
- 支持并存模式，不覆盖现有 `~/.config/nvim`
- 支持 Python / C++ 的 LSP、格式化、调试和示例验证

## 快速开始

推荐先使用并存模式：

```bash
python3 -m tool status --path . --project-mode
python3 -m tool bootstrap --group common --group python --group cpp --group nvim --execute --project-mode --skip-link
python3 -m tool verify --path . --project-mode
./scripts/run.sh
```

如果想快速做一次端到端回归：

```bash
./scripts/smoke.sh
```

## 常用命令

```bash
python3 -m tool status --path . --project-mode
python3 -m tool bootstrap --group common --group python --group cpp --group nvim --execute --project-mode --skip-link
python3 -m tool verify --path . --project-mode
python3 -m tool smoke-test --project-mode
python3 -m tool run --project-mode --
python3 -m tool project-check --path examples/python_app
python3 -m tool project-check --path examples/cpp_app
```

## 详细文档

详细的前置依赖、脚本说明、CLI 参数、并存模式/接管模式、Python/C++ 工作流、已知问题说明见：

- [docs/USAGE.md](/Users/honeybury/workspace/nvim_project/docs/USAGE.md)

## 关键能力

- Python：`pyright`、`ruff`、`black`、`pytest`、`debugpy`
- C++：`clangd`、`clang-format`、`cmake`、`cmake-format`、`ninja`、`lldb`
- Neovim：`lazy.nvim`、`Telescope`、`nvim-tree`、`toggleterm`、`gitsigns`、`vim-fugitive`、`Treesitter`、`nvim-cmp`、`Conform`、`nvim-dap`
- 自检：`doctor`、`verify`、`project-check`、`smoke-test`

## 日常使用手感

- 简洁文件树：`<leader>e`
- 全局搜索：`<leader>fg`
- 跳转定义 / 引用：`gd` / `gr`
- 项目终端：`<leader>tt`
- Git 状态：`<leader>gs`
- 手动格式化：`<leader>f`
- 自动保存格式化：已开启

当前格式化覆盖：

- Python：`ruff` / `black`
- C / C++：`clang-format`
- Shell：`shfmt`
- TOML：`taplo`
- Lua：`stylua`
- CMake：`cmake-format`

## 项目结构

```text
nvim-project/
├── docs/              # 详细文档
├── examples/          # Python / C++ 示例工程
├── manifests/         # 工具、语言与 Neovim 清单
├── nvim/              # Neovim Lua 配置
├── scripts/           # Shell / PowerShell 快捷入口
├── tests/             # Python 单元测试
└── tool/              # Python CLI
```

## 当前建议

- 先用 [scripts/install.sh](/Users/honeybury/workspace/nvim_project/scripts/install.sh) 和 [scripts/run.sh](/Users/honeybury/workspace/nvim_project/scripts/run.sh) 在并存模式下体验
- 满意后再考虑执行 `python3 -m tool link --force` 接管系统默认 Neovim
