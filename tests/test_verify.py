from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from tests.support import workspace_dir
from tool.checker.health import inspect_mason_health, inspect_plugin_health
from tool.checker.verify import format_verify_report
from tool.platform.system import SystemInfo


class VerifyTests(TestCase):
    def test_plugin_health_warns_without_lockfile(self) -> None:
        with patch("tool.checker.health.ROOT", Path("/tmp/nonexistent-nvim-project")):
            health = inspect_plugin_health()

        self.assertEqual(health.state, "warn")

    def test_mason_health_warns_when_packages_missing(self) -> None:
        with workspace_dir("verify-mason-missing") as tmp:
            system_info = SystemInfo(
                os_name="linux",
                package_manager="apt",
                nvim_config_target=tmp / "nvim",
                nvim_data_dir=tmp / "nvim-data",
            )

            health = inspect_mason_health(system_info)

        self.assertEqual(health.state, "warn")

    def test_mason_health_accepts_tools_from_path(self) -> None:
        with workspace_dir("verify-mason-path") as tmp:
            system_info = SystemInfo(
                os_name="linux",
                package_manager="apt",
                nvim_config_target=tmp / "nvim",
                nvim_data_dir=tmp / "nvim-data",
            )
            with patch("tool.checker.health.command_exists", return_value=True):
                health = inspect_mason_health(system_info)

        self.assertEqual(health.state, "ok")

    def test_verify_report_contains_workspace_path(self) -> None:
        with workspace_dir("verify-report") as workspace:
            system_info = SystemInfo(
                os_name="linux",
                package_manager="apt",
                nvim_config_target=workspace / "nvim",
                nvim_data_dir=workspace / "nvim-data",
            )
            with patch("tool.checker.verify.verify_initlua") as verify_init:
                verify_init.return_value = type(
                    "VerifyItemStub",
                    (),
                    {"name": "nvim_init", "state": "ok", "detail": "ok"},
                )()
                report = format_verify_report(system_info, workspace, timeout=5)

            self.assertIn(str(workspace), report)
