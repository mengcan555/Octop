"""目录打包文件夹推进一份本地仓库。"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from octop.infra.agents.experts import teacherbuddy_codeup as codeup
from octop.infra.errors import OctopError


class _Row:
    def __init__(self, row_id: int, agent_id: str) -> None:
        self.id = row_id
        self.agent_id = agent_id
        self.template_name = "codeup-folder-smith"


class _Registry:
    def __init__(self, workspace: Path) -> None:
        self.workspace = workspace

    def list_agents(self, _user_id: int) -> list[_Row]:
        return [_Row(1, "packer")]

    def resolve_workspace_dir(self, _agent_id: str) -> Path:
        return self.workspace


class _Server:
    def __init__(self, workspace: Path) -> None:
        self.app_runtime = type("Runtime", (), {"agent_registry": _Registry(workspace)})()


class _User:
    is_admin = True
    id = 7
    username = "admin"


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


def _expert(folder: Path, version: str, label: str = "示例") -> None:
    folder.mkdir(parents=True)
    (folder / "manifest.json").write_text(
        json.dumps(
            {"id": folder.name, "version": version, "label": {"zh": label, "en": label}},
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (folder / "AGENTS.md").write_text("角色\n", encoding="utf-8")


@pytest.fixture()
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    bare = tmp_path / "bare.git"
    subprocess.run(["git", "init", "--bare", str(bare)], check=True, capture_output=True)
    subprocess.run(
        ["git", "--git-dir", str(bare), "symbolic-ref", "HEAD", "refs/heads/dev"],
        check=True,
        capture_output=True,
    )
    clone = tmp_path / "clone"
    subprocess.run(["git", "clone", str(bare), str(clone)], check=True, capture_output=True)
    _git(clone, "checkout", "-b", "dev")
    (clone / "catalog").mkdir()
    (clone / "catalog-user").mkdir()
    _git(clone, "add", "-A")
    _git(clone, "-c", "user.name=TeacherBuddy", "-c", "user.email=teacherbuddy@local", "commit", "-m", "init", "--allow-empty")
    _git(clone, "push", "-u", "origin", "dev")
    monkeypatch.setenv("TeacherBuddy_EXPERT_DIR", str(clone / "catalog"))
    monkeypatch.setenv("TeacherBuddy_EXPERT_SHARE_DIR", str(clone / "catalog-user"))
    monkeypatch.setenv("TeacherBuddy_CODEUP_BRANCH", "dev")
    monkeypatch.delenv("TeacherBuddy_CODEUP_TOKEN", raising=False)
    return clone


def test_import_then_confirm_overwrites_newer_version(repo: Path, tmp_path: Path) -> None:
    _expert(repo / "catalog" / "alpha", "1.0.0", "旧")
    _git(repo, "add", "-A")
    _git(repo, "-c", "user.name=TeacherBuddy", "-c", "user.email=teacherbuddy@local", "commit", "-m", "old")
    _git(repo, "push", "origin", "dev")
    workspace = tmp_path / "ws"
    _expert(workspace / "codeup-import" / "alpha", "1.0.1", "新")
    server = _Server(workspace)
    preview = codeup.import_expert(server, _User(), "alpha", confirm=False)
    assert preview["status"] == "confirm"
    assert preview["current"]["version"] == "1.0.0"
    assert preview["incoming"]["label_zh"] == "新"
    pushed = codeup.import_expert(server, _User(), "alpha", confirm=True)
    assert pushed["status"] == "pushed"
    saved = json.loads((repo / "catalog" / "alpha" / "manifest.json").read_text(encoding="utf-8"))
    assert saved["version"] == "1.0.1"


def test_same_version_is_refused(repo: Path, tmp_path: Path) -> None:
    _expert(repo / "catalog" / "alpha", "1.0.0")
    _git(repo, "add", "-A")
    _git(repo, "-c", "user.name=TeacherBuddy", "-c", "user.email=teacherbuddy@local", "commit", "-m", "old")
    _git(repo, "push", "origin", "dev")
    workspace = tmp_path / "ws"
    _expert(workspace / "codeup-import" / "alpha", "1.0.0")
    with pytest.raises(OctopError, match="没有更高"):
        codeup.import_expert(_Server(workspace), _User(), "alpha", confirm=True)


def test_new_folder_pushes_without_confirm(repo: Path, tmp_path: Path) -> None:
    workspace = tmp_path / "ws"
    _expert(workspace / "codeup-import" / "beta", "1.0.0", "贝塔")
    result = codeup.import_expert(_Server(workspace), _User(), "beta", confirm=False)
    assert result["status"] == "pushed"
    assert (repo / "catalog" / "beta" / "AGENTS.md").is_file()
