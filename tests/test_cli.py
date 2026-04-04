from pathlib import Path
from unittest import TestCase

from tool.cli import OFFLINE_DEFAULT_GROUPS, PREREQ_GROUPS, build_parser, should_link_system_config
from tool.platform.system import SystemInfo


class CliTests(TestCase):
    def test_prereq_groups_are_fixed(self) -> None:
        self.assertEqual(PREREQ_GROUPS, ["prereq"])

    def test_offline_groups_include_nvim(self) -> None:
        self.assertEqual(OFFLINE_DEFAULT_GROUPS, ["common", "python", "cpp", "nvim"])

    def test_parser_includes_prereq_check(self) -> None:
        args = build_parser().parse_args(["prereq-check"])

        self.assertEqual(args.command, "prereq-check")

    def test_parser_includes_cache_deps(self) -> None:
        args = build_parser().parse_args(["cache-deps"])

        self.assertEqual(args.command, "cache-deps")

    def test_project_mode_skips_linking(self) -> None:
        system_info = SystemInfo(
            os_name="macos",
            package_manager="brew",
            nvim_config_target=Path("/tmp/existing-nvim"),
            nvim_data_dir=Path("/tmp/existing-nvim-data"),
        )

        should_link, reason = should_link_system_config(system_info, skip_link=False, project_mode=True, force=False)

        self.assertFalse(should_link)
        self.assertIn("project-mode", reason or "")

    def test_existing_config_requires_force(self) -> None:
        existing_target = Path(__file__).resolve().parent
        system_info = SystemInfo(
            os_name="macos",
            package_manager="brew",
            nvim_config_target=existing_target,
            nvim_data_dir=existing_target / "nvim-data",
        )

        should_link, reason = should_link_system_config(system_info, skip_link=False, project_mode=False, force=False)

        self.assertFalse(should_link)
        self.assertIn("existing config", reason or "")
