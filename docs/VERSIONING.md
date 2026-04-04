# Versioning Strategy

English | [简体中文](VERSIONING.zh-CN.md)

This project now uses manifest-driven version metadata for selected binary tools.

## Source Of Truth

The primary file is:

- `manifests/tools.toml`

For tools that use cached GitHub Release assets, each tool declares:

- `repo`
- `tag`
- platform-specific asset names

## Update Rules

When updating a binary tool version:

1. Update the `tag` in `manifests/tools.toml`
2. Update every platform asset name that changed
3. Run `python3 -m tool cache-deps`
4. Run `python3 -m unittest discover -s tests -v`
5. Run `python3 -m tool verify --path . --project-mode`
6. Run `python3 -m tool smoke-test --project-mode`

## Current Release-Metadata Tools

- `nvim`
- `codelldb`
- `stylua`
- `shfmt`
- `taplo`

## Recommendations

- prefer stable upstream tags
- avoid updating multiple binary tools blindly in one change without rerunning cache planning
- keep Linux, macOS, and Windows asset names aligned in the same commit
- if a tool changes archive format, add or update integration tests before merging
