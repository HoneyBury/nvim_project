# 版本策略

[English](VERSIONING.md) | 简体中文

当前项目对部分二进制工具采用 manifest 驱动的版本元数据管理方式。

## 单一事实来源

核心文件是：

- `manifests/tools.toml`

对于使用 GitHub Release 离线资产的工具，需要声明：

- `repo`
- `tag`
- 各平台对应的资产名

## 更新规则

当你要升级某个二进制工具版本时：

1. 修改 `manifests/tools.toml` 中的 `tag`
2. 同步修改所有变化的平台资产名
3. 执行 `python3 -m tool cache-deps`
4. 执行 `python3 -m unittest discover -s tests -v`
5. 执行 `python3 -m tool verify --path . --project-mode`
6. 执行 `python3 -m tool smoke-test --project-mode`

## 当前带 Release 元数据的工具

- `nvim`
- `codelldb`
- `stylua`
- `shfmt`
- `taplo`

## 建议

- 优先使用稳定上游 tag
- 不要在一次改动里盲目批量升级多个二进制工具而不重新做缓存规划
- Linux、macOS、Windows 的资产名应在同一次提交里保持一致
- 如果某个工具的压缩包格式发生变化，先补或更新集成测试再合并
