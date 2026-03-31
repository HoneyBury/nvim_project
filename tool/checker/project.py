from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from tool.platform.system import command_exists
from tool.python_env import find_local_python


@dataclass(frozen=True)
class ProjectFinding:
    level: str
    message: str


def _has_any(root: Path, names: tuple[str, ...]) -> bool:
    return any((root / name).exists() for name in names)


def inspect_workspace(root: Path) -> dict[str, list[ProjectFinding]]:
    findings: dict[str, list[ProjectFinding]] = {"python": [], "cpp": []}

    has_python_project = _has_any(root, ("pyproject.toml", "requirements.txt", "setup.py", "setup.cfg"))
    if has_python_project:
        findings["python"].append(ProjectFinding("info", "Detected a Python project layout."))
        local_python = find_local_python(root)
        if local_python is None:
            findings["python"].append(ProjectFinding("warn", "No local virtual environment found (.venv or venv)."))
        else:
            findings["python"].append(ProjectFinding("info", f"Local Python environment detected: {local_python}"))
        for command, label in (
            ("pyright", "Pyright"),
            ("ruff", "Ruff"),
            ("black", "Black"),
            ("pytest", "Pytest"),
        ):
            if not command_exists(command):
                findings["python"].append(ProjectFinding("warn", f"{label} is not available in PATH."))

    has_cpp_project = _has_any(root, ("CMakeLists.txt", "compile_commands.json", "compile_flags.txt"))
    if has_cpp_project:
        findings["cpp"].append(ProjectFinding("info", "Detected a C/C++ project layout."))
        if not (root / "compile_commands.json").exists():
            findings["cpp"].append(ProjectFinding("warn", "Missing compile_commands.json. clangd works best with it."))
        if not _has_any(root, (".clang-format", "_clang-format")):
            findings["cpp"].append(ProjectFinding("warn", "No .clang-format file found in the workspace root."))
        for command, label in (
            ("clangd", "clangd"),
            ("clang-format", "clang-format"),
            ("cmake", "CMake"),
            ("ninja", "Ninja"),
        ):
            if not command_exists(command):
                findings["cpp"].append(ProjectFinding("warn", f"{label} is not available in PATH."))

    return findings


def format_project_report(root: Path) -> str:
    findings = inspect_workspace(root)
    lines = [f"Workspace: {root}"]
    if not findings["python"] and not findings["cpp"]:
        lines.append("No Python or C/C++ project markers were detected.")
        lines.append("Add pyproject.toml, requirements.txt, CMakeLists.txt, or compile_commands.json to enable richer checks.")
        return "\n".join(lines)

    for section in ("python", "cpp"):
        if not findings[section]:
            continue
        lines.append("")
        lines.append(f"{section.upper()} checks:")
        for finding in findings[section]:
            lines.append(f"  [{finding.level.upper()}] {finding.message}")
    return "\n".join(lines)
