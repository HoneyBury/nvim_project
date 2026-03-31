from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os
import shutil
import subprocess

from tool.manifest import ROOT
from tool.nvim_runner import run_headless


KNOWN_NON_FATAL_PATTERNS = (
    "vim/_watch.lua:73: EMFILE",
)


@dataclass(frozen=True)
class SmokeResult:
    name: str
    ok: bool
    detail: str


def _run(command: list[str], cwd: Path | None = None, env: dict[str, str] | None = None) -> SmokeResult:
    try:
        completed = subprocess.run(
            command,
            cwd=cwd or ROOT,
            env=env,
            check=True,
            capture_output=True,
            text=True,
        )
    except FileNotFoundError:
        return SmokeResult(" ".join(command[:2]), False, f"Command not found: {command[0]}")
    except subprocess.CalledProcessError as exc:
        detail = exc.stderr.strip() or exc.stdout.strip() or "command failed"
        return SmokeResult(" ".join(command[:2]), False, detail)
    detail = completed.stdout.strip() or "ok"
    return SmokeResult(" ".join(command[:2]), True, detail)


def _nvim_lsp_check(target: Path, language_server: str, project_mode: bool) -> SmokeResult:
    commands = [
        f"+e {target}",
        "+sleep 1500m",
        f"+lua print(vim.inspect(vim.tbl_map(function(c) return c.name end, vim.lsp.get_clients({{bufnr=0}}))))",
        "+qa",
    ]
    try:
        completed = run_headless(commands, timeout=30, project_mode=project_mode)
    except subprocess.CalledProcessError as exc:
        detail = exc.stderr.strip() or exc.stdout.strip() or "nvim headless run failed"
        return SmokeResult(f"lsp:{language_server}", False, detail)
    except subprocess.TimeoutExpired:
        return SmokeResult(f"lsp:{language_server}", False, "Timed out while waiting for LSP to attach")
    output = "\n".join(part for part in (completed.stdout.strip(), completed.stderr.strip()) if part)
    cleaned = output
    for pattern in KNOWN_NON_FATAL_PATTERNS:
        if pattern in cleaned:
            lines = [line for line in cleaned.splitlines() if pattern not in line and "stack traceback:" not in line and "\t" not in line]
            cleaned = "\n".join(line for line in lines if line.strip()).strip()
    if language_server in output:
        return SmokeResult(f"lsp:{language_server}", True, cleaned or output)
    return SmokeResult(f"lsp:{language_server}", False, cleaned or output or f"{language_server} did not attach")


def run_smoke_test(project_mode: bool) -> list[SmokeResult]:
    results: list[SmokeResult] = []

    env = os.environ.copy()
    env["PYTHONPATH"] = os.fspath(ROOT / "examples" / "python_app" / "src")
    results.append(_run(["pytest", "examples/python_app/tests"], env=env))

    cpp_build = ROOT / "examples" / "cpp_app" / "build"
    results.append(
        _run(["cmake", "-S", "examples/cpp_app", "-B", os.fspath(cpp_build), "-G", "Ninja"])
    )
    results.append(_run(["cmake", "--build", os.fspath(cpp_build)]))
    results.append(_run([os.fspath(cpp_build / "demo_cpp")]))

    results.append(
        _nvim_lsp_check(
            ROOT / "examples" / "python_app" / "src" / "demo" / "__init__.py",
            "pyright",
            project_mode=project_mode,
        )
    )
    results.append(
        _nvim_lsp_check(
            ROOT / "examples" / "cpp_app" / "src" / "main.cpp",
            "clangd",
            project_mode=project_mode,
        )
    )
    return results


def format_smoke_report(project_mode: bool) -> tuple[str, bool]:
    results = run_smoke_test(project_mode)
    ok = all(item.ok for item in results)
    lines = [f"Smoke test mode: {'project-mode' if project_mode else 'system-mode'}", ""]
    for item in results:
        marker = "OK" if item.ok else "FAIL"
        lines.append(f"[{marker}] {item.name}")
        lines.append(f"  {item.detail}")
    return "\n".join(lines), ok
