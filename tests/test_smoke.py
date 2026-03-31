from unittest import TestCase
from unittest.mock import patch

from tool.checker.smoke import SmokeResult, format_smoke_report


class SmokeTests(TestCase):
    def test_smoke_report_success(self) -> None:
        results = [
            SmokeResult("pytest", True, "ok"),
            SmokeResult("lsp:pyright", True, "{ 'pyright' }"),
        ]
        with patch("tool.checker.smoke.run_smoke_test", return_value=results):
            report, ok = format_smoke_report(project_mode=True)

        self.assertTrue(ok)
        self.assertIn("Smoke test mode: project-mode", report)
        self.assertIn("[OK] pytest", report)
