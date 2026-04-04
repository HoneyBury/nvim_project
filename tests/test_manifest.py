from unittest import TestCase

from tool.manifest import load_languages_manifest, load_sources_manifest, load_tools_manifest


class ManifestTests(TestCase):
    def test_tools_manifest_has_default_groups(self) -> None:
        manifest = load_tools_manifest()
        self.assertIn("prereq", manifest["groups"])
        self.assertIn("common", manifest["groups"])
        self.assertIn("python", manifest["groups"])
        self.assertIn("cpp", manifest["groups"])
        self.assertIn("nvim", manifest["groups"])
        for tool_name in ("nvim", "codelldb", "stylua", "shfmt", "taplo"):
            self.assertIn("github_release", manifest["tools"][tool_name])

    def test_languages_manifest_has_python_and_cpp(self) -> None:
        manifest = load_languages_manifest()
        self.assertIn("python", manifest)
        self.assertIn("cpp", manifest)

    def test_sources_manifest_has_offline_root(self) -> None:
        manifest = load_sources_manifest()
        self.assertIn("paths", manifest)
        self.assertIn("offline_root", manifest["paths"])
        self.assertIn("mirrors", manifest)
        self.assertIn("github", manifest["mirrors"])
        self.assertIn("mason", manifest["mirrors"])
