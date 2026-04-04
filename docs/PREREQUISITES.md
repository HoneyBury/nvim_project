# Prerequisites

English | [简体中文](PREREQUISITES.zh-CN.md)

Run the dedicated prerequisite check before bootstrap when you want a focused report for foundational runtime and build tools:

```bash
python3 -m tool prereq-check --path . --project-mode
```

## What `prereq-check` Reports

- detected OS and package manager
- availability of foundational runtime and build tools
- suggested install commands when a supported package manager is available
- workspace status in `project-mode`

Core prerequisites:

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

## Recommended Order

```bash
python3 -m tool prereq-check --path . --project-mode
python3 -m tool cache-deps
python3 -m tool bootstrap --group common --group python --group cpp --group nvim --execute --project-mode --skip-link
python3 -m tool verify --path . --project-mode
python3 -m tool smoke-test --project-mode
```

## Notes

- if you work in a restricted network, run `cache-deps` early so the offline inventories are ready
- if local offline assets already exist, later `install` and `bootstrap` steps prefer those cached assets
- `project-mode` is recommended for both local development and CI because it avoids taking over the system Neovim configuration
