import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from tests.support import workspace_dir
from tool.installer.manager import render_installer_command
from tool.offline import _external_command, build_offline_plan, execute_offline_plan
from tool.sources import SourcesConfig


class OfflineTests(TestCase):
    def _config(self, root: Path) -> SourcesConfig:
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

    def test_build_offline_plan_writes_layout_and_inventories(self) -> None:
        with workspace_dir("offline-plan") as root:
            config = self._config(root)

            plan = build_offline_plan(["python", "cpp", "nvim"], [], config=config)

            self.assertTrue(plan.directories)
            self.assertTrue(all(path.exists() for path in plan.directories))
            self.assertTrue((config.offline_root / "selected-tools.txt").exists())
            self.assertTrue((config.mason_inventory / "packages.txt").exists())
            self.assertTrue((config.github_cache / "repos.txt").exists())
            self.assertTrue((config.github_cache / "clone-urls.txt").exists())
            self.assertTrue((config.github_cache / "release-assets.txt").exists())
            self.assertEqual(plan.status_file, config.logs / "cache-status.json")
            self.assertTrue(any(command.name.startswith("git-mirror:") for command in plan.commands))
            self.assertTrue(any(command.name.startswith("github-release:") for command in plan.commands))

    def test_render_pip_command_prefers_local_wheels(self) -> None:
        with workspace_dir("offline-pip") as root:
            wheels = root / "vendor" / "offline" / "pip" / "wheels"
            wheels.mkdir(parents=True)
            (wheels / "pytest-9.0.2-py3-none-any.whl").write_text("", encoding="utf-8")
            config = SourcesConfig(
                prefer_offline=True,
                offline_root=root / "vendor" / "offline",
                pip_wheels=wheels,
                npm_tarballs=root / "vendor" / "offline" / "npm" / "tarballs",
                npm_cache=root / "vendor" / "offline" / "npm" / "cache",
                system_manifests=root / "vendor" / "offline" / "system",
                mason_inventory=root / "vendor" / "offline" / "mason",
                github_cache=root / "vendor" / "offline" / "github",
                github_repos=root / "vendor" / "offline" / "github" / "repos",
                github_releases=root / "vendor" / "offline" / "github" / "releases",
                logs=root / "vendor" / "offline" / "logs",
                pip_index_url="https://example.invalid/simple",
                pip_extra_index_url=None,
                npm_registry=None,
                github_url_format=None,
                github_release_url_format=None,
                github_repo_root=None,
                mason_registries=(),
            )
            with patch("tool.installer.manager.load_sources_config", return_value=config):
                with patch("tool.installer.manager.command_exists", side_effect=lambda name: name == "python3"):
                    command = render_installer_command("pip", ["pytest"])

            self.assertIn("--no-index", command)
            self.assertIn("--find-links", command)
            self.assertNotIn("--index-url", command)

    def test_render_npm_command_prefers_local_tarballs(self) -> None:
        with workspace_dir("offline-npm") as root:
            tarballs = root / "vendor" / "offline" / "npm" / "tarballs"
            tarballs.mkdir(parents=True)
            (tarballs / "pyright-1.1.0.tgz").write_text("", encoding="utf-8")
            config = SourcesConfig(
                prefer_offline=True,
                offline_root=root / "vendor" / "offline",
                pip_wheels=root / "vendor" / "offline" / "pip" / "wheels",
                npm_tarballs=tarballs,
                npm_cache=root / "vendor" / "offline" / "npm" / "cache",
                system_manifests=root / "vendor" / "offline" / "system",
                mason_inventory=root / "vendor" / "offline" / "mason",
                github_cache=root / "vendor" / "offline" / "github",
                github_repos=root / "vendor" / "offline" / "github" / "repos",
                github_releases=root / "vendor" / "offline" / "github" / "releases",
                logs=root / "vendor" / "offline" / "logs",
                pip_index_url=None,
                pip_extra_index_url=None,
                npm_registry="https://registry.example.invalid",
                github_url_format=None,
                github_release_url_format=None,
                github_repo_root=None,
                mason_registries=(),
            )
            with patch("tool.installer.manager.load_sources_config", return_value=config):
                command = render_installer_command("npm", ["pyright"])

            self.assertEqual(command[:3], ["npm", "install", "-g"])
            self.assertTrue(any(item.endswith(".tgz") for item in command[3:]))

    def test_build_offline_plan_includes_github_release_assets_when_declared(self) -> None:
        with workspace_dir("offline-release") as root:
            config = self._config(root)
            config = SourcesConfig(**{**config.__dict__, "github_release_url_format": "https://mirror.example/{repo}/{tag}/{asset}"})
            tools_manifest = {
                "groups": {"custom": ["demo-bin"]},
                "tools": {
                    "demo-bin": {
                        "github_release": {
                            "repo": "example/demo-bin",
                            "tag": "v1.2.3",
                            "asset": "demo-{version}.zip",
                        }
                    }
                },
            }
            nvim_manifest = {"mason": {"lsp": [], "dap": [], "tools": []}}
            with patch("tool.offline.load_tools_manifest", return_value=tools_manifest):
                with patch("tool.offline.load_nvim_manifest", return_value=nvim_manifest):
                    plan = build_offline_plan(["custom"], [], config=config)

            release_commands = [command for command in plan.commands if command.name == "github-release:demo-bin"]
            self.assertEqual(len(release_commands), 1)
            self.assertIn("https://mirror.example/example/demo-bin/v1.2.3/demo-1.2.3.zip", release_commands[0].render_shell())

    def test_external_command_prefers_cmd_on_windows(self) -> None:
        with patch("tool.offline.os.name", "nt"):
            with patch("tool.offline.resolve_command", side_effect=lambda name: f"C:/bin/{name}" if name == "npm.cmd" else None):
                self.assertEqual(_external_command("npm"), "C:/bin/npm.cmd")

    def test_execute_offline_plan_skips_successful_cached_targets_on_rerun(self) -> None:
        with workspace_dir("offline-resume") as root:
            config = self._config(root)
            target = config.github_releases / "demo" / "demo.zip"
            target.parent.mkdir(parents=True, exist_ok=True)
            command = ("curl", "-L", "--fail", "--output", str(target), "https://example.invalid/demo.zip")
            status_file = config.logs / "cache-status.json"
            status_file.parent.mkdir(parents=True, exist_ok=True)
            status_file.write_text(
                json.dumps(
                    {
                        "commands": {
                            "github-release:demo": {
                                "status": "success",
                                "signature": "\0".join(command),
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )
            target.write_text("cached", encoding="utf-8")
            plan = build_offline_plan([], [], config=config)
            plan = type(plan)(
                directories=plan.directories,
                commands=(
                    type(plan.commands[0])(
                        key="github-release:demo",
                        name="github-release:demo",
                        command=command,
                        target=target,
                    ),
                ),
                inventories=plan.inventories,
                status_file=status_file,
            )
            with patch("tool.offline.subprocess.run") as run_mock:
                result = execute_offline_plan(plan)

            run_mock.assert_not_called()
            self.assertEqual(result.completed, ())
            self.assertEqual(result.skipped, ("github-release:demo",))

    def test_execute_offline_plan_resume_failures_only_retries_failed_commands(self) -> None:
        with workspace_dir("offline-failures") as root:
            config = self._config(root)
            status_file = config.logs / "cache-status.json"
            status_file.parent.mkdir(parents=True, exist_ok=True)
            status_file.write_text(
                json.dumps(
                    {
                        "commands": {
                            "github-release:failed": {"status": "failed"},
                            "github-release:ok": {"status": "success"},
                        }
                    }
                ),
                encoding="utf-8",
            )
            target = config.github_releases / "demo" / "demo.zip"
            failed_target = config.github_releases / "failed" / "failed.zip"
            failed_target.parent.mkdir(parents=True, exist_ok=True)
            target.parent.mkdir(parents=True, exist_ok=True)
            plan = build_offline_plan([], [], config=config)
            command_type = type(plan.commands[0]) if plan.commands else None
            plan = type(plan)(
                directories=plan.directories,
                commands=(
                    command_type(
                        key="github-release:failed",
                        name="github-release:failed",
                        command=("curl", "--output", str(failed_target), "https://example.invalid/failed.zip"),
                        target=failed_target,
                    ),
                    command_type(
                        key="github-release:ok",
                        name="github-release:ok",
                        command=("curl", "--output", str(target), "https://example.invalid/ok.zip"),
                        target=target,
                    ),
                ),
                inventories=plan.inventories,
                status_file=status_file,
            )
            with patch("tool.offline.subprocess.run") as run_mock:
                result = execute_offline_plan(plan, resume_failures=True)

            run_mock.assert_called_once()
            self.assertEqual(result.completed, ("github-release:failed",))
            self.assertEqual(result.skipped, ("github-release:ok",))
