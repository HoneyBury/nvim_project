from unittest import TestCase

from tool.manifest import load_languages_manifest, load_tools_manifest


class ManifestTests(TestCase):
    def test_tools_manifest_has_default_groups(self) -> None:
        manifest = load_tools_manifest()
        self.assertIn("prereq", manifest["groups"])
        self.assertIn("common", manifest["groups"])
        self.assertIn("python", manifest["groups"])
        self.assertIn("cpp", manifest["groups"])
        self.assertIn("nvim", manifest["groups"])

    def test_languages_manifest_has_python_and_cpp(self) -> None:
        manifest = load_languages_manifest()
        self.assertIn("python", manifest)
        self.assertIn("cpp", manifest)
