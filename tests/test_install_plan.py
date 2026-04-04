from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import zipfile

from tool.installer.manager import build_install_plan
from tool.installer.releases import install_cached_release
from tool.platform.system import SystemInfo
from tool.sources import SourcesConfig
from tests.support import workspace_dir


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
        self.assertTrue({"clangd", "clang-format"}.issubset(set(llvm_commands[0].tool_names)))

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

    def test_cached_github_release_is_preferred_when_available(self) -> None:
        with workspace_dir("install-release-plan") as root:
            releases = root / "vendor" / "offline" / "github" / "releases" / "shfmt"
            releases.mkdir(parents=True, exist_ok=True)
            (releases / "shfmt_v3.13.0_windows_amd64.exe").write_text("", encoding="utf-8")
            config = SourcesConfig(
                prefer_offline=True,
                offline_root=root / "vendor" / "offline",
                pip_wheels=root / "vendor" / "offline" / "pip" / "wheels",
                npm_tarballs=root / "vendor" / "offline" / "npm" / "tarballs",
                npm_cache=root / "vendor" / "offline" / "npm" / "cache",
                system_manifests=root / "vendor" / "offline" / "system",
                mason_inventory=root / "vendor" / "offline" / "mason",
                github_cache=root / "vendor" / "offline" / "github",
                github_repos=root / "vendor" / "offline" / "github" / "repos",
                github_releases=root / "vendor" / "offline" / "github" / "releases",
                logs=root / "vendor" / "offline" / "logs",
                pip_index_url=None,
                pip_extra_index_url=None,
                npm_registry=None,
                github_url_format=None,
                github_release_url_format=None,
                github_repo_root=None,
                mason_registries=(),
            )
            system_info = SystemInfo(
                os_name="windows",
                package_manager="winget",
                nvim_config_target=Path("/tmp/nvim"),
                nvim_data_dir=Path("/tmp/nvim-data"),
            )
            with patch("tool.installer.manager.load_sources_config", return_value=config):
                with patch("tool.installer.manager.command_exists", return_value=False):
                    with patch("tool.installer.releases.platform.system", return_value="Windows"):
                        plan = build_install_plan(system_info, [], ["shfmt"])

            self.assertEqual(len(plan.commands), 1)
            self.assertEqual(plan.commands[0].installer, "github-release")
            self.assertEqual(plan.commands[0].packages, ("shfmt",))

    def test_install_cached_release_creates_wrapper_from_zip_asset(self) -> None:
        with workspace_dir("install-release-zip") as root:
            releases = root / "vendor" / "offline" / "github" / "releases" / "stylua"
            releases.mkdir(parents=True, exist_ok=True)
            asset = releases / "stylua-windows-x86_64.zip"
            with zipfile.ZipFile(asset, "w") as archive:
                archive.writestr("stylua.exe", "fake binary")
            config = SourcesConfig(
                prefer_offline=True,
                offline_root=root / "vendor" / "offline",
                pip_wheels=root / "vendor" / "offline" / "pip" / "wheels",
                npm_tarballs=root / "vendor" / "offline" / "npm" / "tarballs",
                npm_cache=root / "vendor" / "offline" / "npm" / "cache",
                system_manifests=root / "vendor" / "offline" / "system",
                mason_inventory=root / "vendor" / "offline" / "mason",
                github_cache=root / "vendor" / "offline" / "github",
                github_repos=root / "vendor" / "offline" / "github" / "repos",
                github_releases=root / "vendor" / "offline" / "github" / "releases",
                logs=root / "vendor" / "offline" / "logs",
                pip_index_url=None,
                pip_extra_index_url=None,
                npm_registry=None,
                github_url_format=None,
                github_release_url_format=None,
                github_repo_root=None,
                mason_registries=(),
            )
            tool_spec = {
                "checks": ["stylua"],
                "github_release": {
                    "repo": "JohnnyMorganz/StyLua",
                    "tag": "v2.2.0",
                    "asset_windows": "stylua-windows-x86_64.zip",
                },
            }
            fake_bin = root / "user-bin"
            with patch("tool.installer.releases.user_bin_dir", return_value=fake_bin):
                with patch("tool.installer.releases.platform.system", return_value="Windows"):
                    with patch("tool.installer.releases.os.name", "nt"):
                        wrapper = install_cached_release("stylua", tool_spec, config)

            self.assertTrue(wrapper.exists())
            self.assertEqual(wrapper.name, "stylua.cmd")
            self.assertIn("stylua.exe", wrapper.read_text(encoding="utf-8"))
