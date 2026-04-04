# Prerequisites

English | [简体中文](PREREQUISITES.zh-CN.md)

Run the dedicated prerequisite check before bootstrap when you want a focused report for foundational tools such as `python`, `pip`, `node`, `nvim`, `cmake`, and `ninja`:

```bash
python3 -m tool prereq-check --path . --project-mode
```

The `prereq-check` command reports:

- Detected OS and package manager
- Availability of foundational runtime and build tools
- Suggested install commands when a supported package manager is available
- Workspace status in project-mode

Recommended order:

```bash
python3 -m tool prereq-check --path . --project-mode
python3 -m tool cache-deps
python3 -m tool bootstrap --group common --group python --group cpp --group nvim --execute --project-mode --skip-link
python3 -m tool verify --path . --project-mode
python3 -m tool smoke-test --project-mode
```
