from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from tool.sources import load_sources_config


class SourcesTests(TestCase):
    def test_load_sources_config_includes_github_and_mason_defaults(self) -> None:
        config = load_sources_config()

        self.assertTrue(config.github_repos.name == "repos")
        self.assertTrue(config.github_releases.name == "releases")
        self.assertIsInstance(config.mason_registries, tuple)

    def test_environment_overrides_github_and_mason_settings(self) -> None:
        env = {
            "NVIM_PROJECT_GITHUB_URL_FORMAT": "https://mirror.example/%s",
            "NVIM_PROJECT_GITHUB_RELEASE_URL_FORMAT": "https://mirror.example/{repo}/{tag}/{asset}",
            "NVIM_PROJECT_GITHUB_REPO_ROOT": str(Path("cache") / "mirrors"),
            "NVIM_PROJECT_MASON_REGISTRIES": "github:org/one,github:org/two",
        }
        with patch.dict("os.environ", env, clear=False):
            config = load_sources_config()

        self.assertEqual(config.github_url_format, "https://mirror.example/%s")
        self.assertEqual(config.github_release_url_format, "https://mirror.example/{repo}/{tag}/{asset}")
        self.assertEqual(config.github_repo_root.name, "mirrors")
        self.assertEqual(config.mason_registries, ("github:org/one", "github:org/two"))
