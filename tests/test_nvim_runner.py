from unittest import TestCase
from unittest.mock import patch

from tool.nvim_runner import build_headless_invocation, build_interactive_invocation


class NvimRunnerTests(TestCase):
    @patch("tool.nvim_runner.shutil.which", return_value="/usr/bin/nvim")
    def test_project_mode_sets_xdg_paths(self, _mock_which) -> None:
        invocation = build_headless_invocation(["+qa"], project_mode=True)

        self.assertIn("XDG_CONFIG_HOME", invocation.env)
        self.assertIn("-u", invocation.command)

    @patch("tool.nvim_runner.shutil.which", return_value="/usr/bin/nvim")
    def test_default_mode_uses_plain_headless_command(self, _mock_which) -> None:
        invocation = build_headless_invocation(["+qa"], project_mode=False)

        self.assertTrue(invocation.command[0].endswith("nvim"))
        self.assertNotIn("-u", invocation.command)

    @patch("tool.nvim_runner.shutil.which", return_value="/usr/bin/nvim")
    def test_interactive_project_mode_sets_custom_init(self, _mock_which) -> None:
        invocation = build_interactive_invocation(args=["README.md"], project_mode=True)

        self.assertIn("-u", invocation.command)
        self.assertIn("XDG_CONFIG_HOME", invocation.env)
        self.assertEqual(invocation.command[-1], "README.md")
