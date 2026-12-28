"""把目录打包工作区里的专家文件夹提交到当前环境的 Codeup 分支。"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

from octop.infra.agents.experts.teacherbuddy_catalog import (
    teacherbuddy_expert_dir,
    teacherbuddy_share_dir,
)
from octop.infra.errors import ErrorCode, OctopError

PACKER_TEMPLATE = "codeup-folder-smith"
_ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_VERSION = re.compile(r"^\d+(?:\.\d+)*$")
_SKIP = {".env", "sessions", "MEMORY.md", "USER.md", ".git", "__pycache__", ".pack-stamps"}
_TOKEN_RE = re.compile(r"oauth2:[^@\s]*@")


def pin_market_expert(catalog: Any, expert_id: str) -> None:
    """创建前改读专家市场这一份，不读分享里的同名旧稿。"""
    root = teacherbuddy_expert_dir()
    if root is None:
        raise OctopError(ErrorCode.CODEUP_REJECTED, "还没有配置 TeacherBuddy 专家市场目录")
    folder = root / expert_id
    if not (folder / "manifest.json").is_file():
        raise OctopError(ErrorCode.NOT_FOUND, f"专家市场里没有 {expert_id}")
    catalog.pin_directory(folder)


def list_import_folders(server: Any, user: Any) -> dict[str, object]:
    _require_admin(user)
    workspace = _packer_workspace(server, user)
    root = workspace / "codeup-import"
    folders: list[dict[str, str]] = []
    if root.is_dir():
        for entry in sorted(path for path in root.iterdir() if path.is_dir()):
            try:
                _validate_expert(entry)
            except OctopError:
                continue
            info = _manifest_info(entry)
            folders.append(info)
    return {"folders": folders}


def import_expert(server: Any, user: Any, folder_id: str, *, confirm: bool) -> dict[str, object]:
    _require_admin(user)
    source = _packer_workspace(server, user) / "codeup-import" / folder_id
    _validate_expert(source)
    return _publish_tree(
        user,
        source=source,
        dest_name="catalog",
        message=f"导入专家 {folder_id}（{_username(user)}）",
        confirm=confirm,
        empty_label="专家市场",
    )


def publish_expert(server: Any, user: Any, expert_id: str, *, confirm: bool) -> dict[str, object]:
    _require_admin(user)
    root = teacherbuddy_expert_dir()
    if root is None:
        raise OctopError(ErrorCode.CODEUP_REJECTED, "还没有配置 TeacherBuddy 专家市场目录")
    source = root / expert_id
    _validate_expert(source)
    return _publish_tree(
        user,
        source=source,
        dest_name="catalog-user",
        message=f"发布专家 {expert_id} 到专家分享（{_username(user)}）",
        confirm=confirm,
        empty_label="专家分享",
    )


def _publish_tree(
    user: Any,
    *,
    source: Path,
    dest_name: str,
    message: str,
    confirm: bool,
    empty_label: str,
) -> dict[str, object]:
    repo = _repo_root()
    branch = _branch()
    incoming = _manifest_info(source)
    folder_id = incoming["id"]
    with _lock(repo):
        _align(repo, branch)
        dest = repo / dest_name / folder_id
        if dest.is_dir() and (dest / "manifest.json").is_file():
            current = _manifest_info(dest)
            if not _is_newer(incoming["version"], current["version"]):
                raise OctopError(
                    ErrorCode.CODEUP_REJECTED,
                    f"{empty_label}里已有 {folder_id}，版本 {current['version']}。这次是 {incoming['version']}，没有更高，不提交",
                )
            if not confirm:
                return {"status": "confirm", "current": current, "incoming": incoming, "branch": branch}
        saved = _git(repo, "rev-parse", "HEAD").strip()
        try:
            _replace_tree(source, dest)
            rel = dest.relative_to(repo).as_posix()
            _git(repo, "add", "-A", "--", rel)
            cached = subprocess.run(
                ["git", "-C", str(repo), "diff", "--cached", "--quiet", "--", rel],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
            )
            if cached.returncode == 0:
                _git(repo, "reset", "--hard", saved)
                return {"status": "unchanged", "id": folder_id, "version": incoming["version"], "branch": branch}
            _git(
                repo,
                "-c",
                "user.name=TeacherBuddy",
                "-c",
                "user.email=teacherbuddy@local",
                "commit",
                "-m",
                message,
            )
            _push(repo, branch)
        except Exception:
            _git(repo, "reset", "--hard", saved)
            rel = (repo / dest_name / folder_id).relative_to(repo).as_posix()
            subprocess.run(
                ["git", "-C", str(repo), "clean", "-fd", "--", rel],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
            )
            raise
    return {"status": "pushed", "id": folder_id, "version": incoming["version"], "branch": branch}


def _require_admin(user: Any) -> None:
    if not bool(getattr(user, "is_admin", False)):
        raise OctopError(ErrorCode.FORBIDDEN, "只有管理员可以导入或发布")


def _username(user: Any) -> str:
    return str(getattr(user, "username", "") or getattr(user, "id", ""))


def _packer_workspace(server: Any, user: Any) -> Path:
    registry = server.app_runtime.agent_registry
    rows = [
        row
        for row in registry.list_agents(user.id)
        if str(getattr(row, "template_name", "") or "") == PACKER_TEMPLATE
    ]
    if not rows:
        raise OctopError(ErrorCode.CODEUP_REJECTED, "还没有自己的目录打包专家")
    rows.sort(key=lambda row: int(getattr(row, "id", 0) or 0))
    workspace = registry.resolve_workspace_dir(rows[0].agent_id)
    if not isinstance(workspace, Path):
        workspace = Path(workspace)
    return workspace


def _validate_expert(folder: Path) -> None:
    if not folder.is_dir():
        raise OctopError(ErrorCode.CODEUP_REJECTED, f"找不到文件夹 {folder.name}")
    if _ID.fullmatch(folder.name) is None:
        raise OctopError(ErrorCode.CODEUP_REJECTED, f"目录名 {folder.name} 不是小写 id")
    manifest = folder / "manifest.json"
    agents = folder / "AGENTS.md"
    if not manifest.is_file() or not agents.is_file():
        raise OctopError(ErrorCode.CODEUP_REJECTED, f"{folder.name} 缺少 manifest.json 或 AGENTS.md")
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise OctopError(ErrorCode.CODEUP_REJECTED, f"{folder.name} 的 manifest.json 读不了") from exc
    if not isinstance(data, dict):
        raise OctopError(ErrorCode.CODEUP_REJECTED, f"{folder.name} 的 manifest.json 不是对象")
    if str(data.get("id") or "") != folder.name:
        raise OctopError(ErrorCode.CODEUP_REJECTED, f"{folder.name} 的 id 和目录名不一致")
    version = str(data.get("version") or "")
    if _VERSION.fullmatch(version) is None:
        raise OctopError(ErrorCode.CODEUP_REJECTED, f"{folder.name} 的 version 不是点分数字")
    skills = folder / "skills"
    if skills.is_dir():
        for child in skills.iterdir():
            if child.is_dir() and not (child / "SKILL.md").is_file():
                raise OctopError(ErrorCode.CODEUP_REJECTED, f"{folder.name} 的技能 {child.name} 缺少 SKILL.md")


def _manifest_info(folder: Path) -> dict[str, str]:
    data = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    label = data.get("label") if isinstance(data.get("label"), dict) else {}
    return {
        "id": str(data.get("id") or folder.name),
        "label_zh": str(label.get("zh") or ""),
        "version": str(data.get("version") or ""),
    }


def _is_newer(incoming: str, current: str) -> bool:
    def key(version: str) -> tuple[int, ...]:
        parts = tuple(int(part) for part in version.split("."))
        return parts

    left, right = key(incoming), key(current)
    width = max(len(left), len(right))
    left = left + (0,) * (width - len(left))
    right = right + (0,) * (width - len(right))
    return left > right


def _repo_root() -> Path:
    root = teacherbuddy_expert_dir()
    if root is None:
        raise OctopError(ErrorCode.CODEUP_REJECTED, "还没有配置 TeacherBuddy 专家市场目录")
    repo = root.parent
    if not (repo / ".git").exists():
        raise OctopError(ErrorCode.CODEUP_REJECTED, "专家市场目录不在一份 Git 克隆里")
    share = teacherbuddy_share_dir()
    if share is None or share.resolve().parent != repo.resolve():
        raise OctopError(ErrorCode.CODEUP_REJECTED, "专家分享目录要和专家市场在同一份克隆里")
    return repo.resolve()


def _branch() -> str:
    branch = os.environ.get("TeacherBuddy_CODEUP_BRANCH", "").strip()
    if branch not in {"dev", "master"}:
        raise OctopError(ErrorCode.CODEUP_REJECTED, "TeacherBuddy_CODEUP_BRANCH 只能是 dev 或 master")
    return branch


def _token() -> str:
    token = os.environ.get("TeacherBuddy_CODEUP_TOKEN", "").strip()
    if token:
        return token
    env_file = Path(__file__).resolve().parents[5] / "deploy" / "docker" / ".env"
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if line.startswith("TeacherBuddy_CODEUP_TOKEN="):
                token = line.split("=", 1)[1].strip().strip('"')
                break
    if not token:
        raise OctopError(ErrorCode.CODEUP_REJECTED, "没有 TeacherBuddy_CODEUP_TOKEN")
    return token


def _align(repo: Path, branch: str) -> None:
    porcelain = _git(repo, "status", "--porcelain").strip()
    if porcelain:
        raise OctopError(ErrorCode.CODEUP_REJECTED, "克隆里还有没提交的改动，这次不提交")
    remote = _remote_url(repo)
    _git(repo, "fetch", remote, branch)
    exists = subprocess.run(
        ["git", "-C", str(repo), "show-ref", "--verify", "--quiet", f"refs/heads/{branch}"],
        capture_output=True,
    )
    if exists.returncode == 0:
        ahead = _git(repo, "rev-list", "--count", f"FETCH_HEAD..{branch}").strip()
        if ahead not in {"", "0"}:
            raise OctopError(ErrorCode.CODEUP_REJECTED, "这份克隆有还没推送的提交，这次不提交")
    _git(repo, "checkout", "-B", branch, "FETCH_HEAD")


def _remote_url(repo: Path) -> str:
    url = _git(repo, "remote", "get-url", "origin").strip()
    if not url.startswith("https://"):
        return url
    rest = url[len("https://") :]
    if "@" in rest:
        rest = rest.split("@", 1)[1]
    return f"https://oauth2:{_token()}@{rest}"


def _push(repo: Path, branch: str) -> None:
    url = _remote_url(repo)
    _git(repo, "push", url, f"HEAD:{branch}")


def _replace_tree(source: Path, dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)

    def _ignore(_dir: str, names: list[str]) -> set[str]:
        return {name for name in names if name in _SKIP}

    shutil.copytree(source, dest, ignore=_ignore)


class _lock:
    def __init__(self, repo: Path) -> None:
        self.path = repo / ".git" / "teacherbuddy-codeup.lock"

    def __enter__(self) -> None:
        if self.path.is_file():
            age = time.time() - self.path.stat().st_mtime
            if age < 600:
                raise OctopError(ErrorCode.CODEUP_REJECTED, "正在有一次导入或发布，请稍后再试")
            self.path.unlink(missing_ok=True)
        self.path.write_text(str(time.time()), encoding="utf-8")

    def __exit__(self, *_exc: object) -> None:
        self.path.unlink(missing_ok=True)


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    text = _TOKEN_RE.sub("oauth2:***@", (proc.stdout or "") + (proc.stderr or ""))
    if proc.returncode != 0:
        detail = text.strip() or "git failed"
        code = ErrorCode.CODEUP_PUSH_FAILED if args and args[0] in {"push", "fetch", "commit"} else ErrorCode.CODEUP_REJECTED
        raise OctopError(code, detail)
    return text
