from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from tool.python_env import find_local_python


class PythonEnvTests(TestCase):
    def test_find_local_python_prefers_dot_venv(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            python_path = root / ".venv" / "bin" / "python"
            python_path.parent.mkdir(parents=True)
            python_path.write_text("", encoding="utf-8")

            detected = find_local_python(root)

            self.assertEqual(detected, python_path)
