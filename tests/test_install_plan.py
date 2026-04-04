from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
import io
import tarfile
import zipfile
import gzip

from tool.installer.manager import build_install_plan
from tool.installer.releases import install_cached_release
from tool.platform.system import SystemInfo
from tool.sources import SourcesConfig
from tests.support import workspace_dir


class InstallPlanTests(TestCase):
    def _sources_config(self, root: Path) -> SourcesConfig:
        return SourcesConfig(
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
            config = self._sources_config(root)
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
            config = self._sources_config(root)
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

    def test_install_cached_release_extracts_tar_gz_asset(self) -> None:
        with workspace_dir("install-release-targz") as root:
            releases = root / "vendor" / "offline" / "github" / "releases" / "nvim"
            releases.mkdir(parents=True, exist_ok=True)
            asset = releases / "nvim-linux-x86_64.tar.gz"
            payload = b"fake nvim binary"
            with tarfile.open(asset, "w:gz") as archive:
                info = tarfile.TarInfo("nvim-linux-x86_64/bin/nvim")
                info.size = len(payload)
                archive.addfile(info, io.BytesIO(payload))
            config = self._sources_config(root)
            tool_spec = {
                "checks": ["nvim"],
                "github_release": {
                    "repo": "neovim/neovim",
                    "tag": "v0.11.5",
                    "asset_linux": "nvim-linux-x86_64.tar.gz",
                },
            }
            fake_bin = root / "user-bin"
            with patch("tool.installer.releases.user_bin_dir", return_value=fake_bin):
                with patch("tool.installer.releases.platform.system", return_value="Linux"):
                    with patch("tool.installer.releases.os.name", "posix"):
                        wrapper = install_cached_release("nvim", tool_spec, config)

            self.assertTrue(wrapper.exists())
            self.assertEqual(wrapper.name, "nvim")
            self.assertIn('exec "', wrapper.read_text(encoding="utf-8"))

    def test_install_cached_release_extracts_gz_asset(self) -> None:
        with workspace_dir("install-release-gz") as root:
            releases = root / "vendor" / "offline" / "github" / "releases" / "taplo"
            releases.mkdir(parents=True, exist_ok=True)
            asset = releases / "taplo-full-linux-x86_64.gz"
            with gzip.open(asset, "wb") as handle:
                handle.write(b"fake taplo binary")
            config = self._sources_config(root)
            tool_spec = {
                "checks": ["taplo"],
                "github_release": {
                    "repo": "tamasfe/taplo",
                    "tag": "0.10.0",
                    "asset_linux": "taplo-full-linux-x86_64.gz",
                },
            }
            fake_bin = root / "user-bin"
            with patch("tool.installer.releases.user_bin_dir", return_value=fake_bin):
                with patch("tool.installer.releases.platform.system", return_value="Linux"):
                    with patch("tool.installer.releases.os.name", "posix"):
                        wrapper = install_cached_release("taplo", tool_spec, config)

            self.assertTrue(wrapper.exists())
            self.assertEqual(wrapper.name, "taplo")
            self.assertIn("taplo", wrapper.read_text(encoding="utf-8"))

    def test_install_cached_release_extracts_vsix_asset(self) -> None:
        with workspace_dir("install-release-vsix") as root:
            releases = root / "vendor" / "offline" / "github" / "releases" / "codelldb"
            releases.mkdir(parents=True, exist_ok=True)
            asset = releases / "codelldb-x86_64-windows.vsix"
            with zipfile.ZipFile(asset, "w") as archive:
                archive.writestr("extension/adapter/codelldb.exe", "fake codelldb binary")
            config = self._sources_config(root)
            tool_spec = {
                "checks": ["codelldb", "codelldb.exe"],
                "github_release": {
                    "repo": "vadimcn/vscode-lldb",
                    "tag": "v1.10.0",
                    "asset_windows": "codelldb-x86_64-windows.vsix",
                },
            }
            fake_bin = root / "user-bin"
            with patch("tool.installer.releases.user_bin_dir", return_value=fake_bin):
                with patch("tool.installer.releases.platform.system", return_value="Windows"):
                    with patch("tool.installer.releases.os.name", "nt"):
                        wrapper = install_cached_release("codelldb", tool_spec, config)

            self.assertTrue(wrapper.exists())
            self.assertEqual(wrapper.name, "codelldb.cmd")
            self.assertIn("codelldb.exe", wrapper.read_text(encoding="utf-8"))
