from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from tool.checker.project import format_project_report, inspect_workspace


class ProjectCheckTests(TestCase):
    def test_python_workspace_reports_virtualenv_hint(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pyproject.toml").write_text("[project]\nname='demo'\n", encoding="utf-8")

            findings = inspect_workspace(root)

            self.assertTrue(findings["python"])
            self.assertTrue(any("virtual environment" in item.message for item in findings["python"]))

    def test_empty_workspace_reports_no_markers(self) -> None:
        with TemporaryDirectory() as tmp:
            report = format_project_report(Path(tmp))

            self.assertIn("No Python or C/C++ project markers", report)
