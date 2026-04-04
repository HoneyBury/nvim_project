from unittest import TestCase

from tests.support import workspace_dir
from tool.python_env import find_local_python, python_candidates


class PythonEnvTests(TestCase):
    def test_find_local_python_prefers_dot_venv(self) -> None:
        with workspace_dir("python-env") as root:
            python_path = python_candidates(root)[0]
            python_path.parent.mkdir(parents=True)
            python_path.write_text("", encoding="utf-8")

            detected = find_local_python(root)

            self.assertEqual(detected, python_path)
