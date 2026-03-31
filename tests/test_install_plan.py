from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from tool.installer.manager import build_install_plan
from tool.platform.system import SystemInfo


class InstallPlanTests(TestCase):
    def test_brew_plan_deduplicates_shared_packages(self) -> None:
        system_info = SystemInfo(
            os_name="macos",
            package_manager="brew",
            nvim_config_target=Path("/tmp/nvim"),
            nvim_data_dir=Path("/tmp/nvim-data"),
        )

        with patch("tool.installer.manager.command_exists", return_value=False):
            plan = build_install_plan(system_info, ["cpp"], [])

        llvm_commands = [command for command in plan.commands if command.installer == "brew" and "llvm" in command.packages]
        self.assertLessEqual(len(llvm_commands), 1)
        self.assertTrue({"clangd", "clang-format", "lldb"}.issubset(set(llvm_commands[0].tool_names)))

    def test_python_tools_are_grouped_for_pip(self) -> None:
        system_info = SystemInfo(
            os_name="linux",
            package_manager=None,
            nvim_config_target=Path("/tmp/nvim"),
            nvim_data_dir=Path("/tmp/nvim-data"),
        )

        with patch("tool.installer.manager.command_exists", return_value=False):
            plan = build_install_plan(system_info, [], ["black", "debugpy", "pytest"])

        self.assertEqual(len(plan.commands), 1)
        self.assertEqual(plan.commands[0].installer, "pip")
        self.assertEqual(set(plan.commands[0].packages), {"black", "debugpy", "pytest"})
