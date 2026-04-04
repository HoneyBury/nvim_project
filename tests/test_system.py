from unittest import TestCase
from unittest.mock import patch

from tool.platform.system import command_exists, detect_package_manager


class SystemTests(TestCase):
    def test_command_exists_checks_user_script_paths(self) -> None:
        with patch("tool.platform.system._extra_search_paths", return_value=["C:\\Users\\me\\Scripts"]):
            with patch("tool.platform.system.shutil.which", side_effect=[None, "C:\\Users\\me\\Scripts\\pytest.exe"]) as which:
                self.assertTrue(command_exists("pytest"))

        self.assertEqual(which.call_count, 2)

    def test_detect_package_manager_ignores_unusable_winget(self) -> None:
        with patch("tool.platform.system.command_exists", return_value=False):
            with patch("tool.platform.system.command_usable", side_effect=[False, False]):
                self.assertIsNone(detect_package_manager())
