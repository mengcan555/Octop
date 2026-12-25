"""把用户已创建的专家更新到官方分享目录里的更高版本。"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from octop.api.common.agent import assert_agent_owner
from octop.infra.agents.experts.teacherbuddy_catalog import (
    teacherbuddy_expert_dir,
    teacherbuddy_share_dir,
)
from octop.infra.agents.workspace.dir import system_files_path_from_config
from octop.infra.errors import ErrorCode, OctopError

_KEEP_NAMES = {"sessions", "auth", "_builtin_skills"}


def _version_parts(value: str) -> list[int]:
    parts: list[int] = []
    for piece in value.split("."):
        number = ""
        for char in piece:
            if char.isdigit():
                number += char
            else:
                break
        parts.append(int(number) if number else 0)
    return parts


def share_is_newer(share_version: str, installed_version: str) -> bool:
    """官方分享版本更高时为真。用户这份没有版本号，也算旧。"""
    share = share_version.strip()
    if not share:
        return False
    installed = installed_version.strip()
    if not installed:
        return True
    left = _version_parts(share)
    right = _version_parts(installed)
    width = max(len(left), len(right))
    left.extend([0] * (width - len(left)))
    right.extend([0] * (width - len(right)))
    return left > right


def _read_version(path: Path) -> str:
    if not path.is_file():
        return ""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return ""
    if not isinstance(data, dict):
        return ""
    return str(data.get("version") or "").strip()


def _system_dir(workspace: Path, cfg: dict[str, Any]) -> Path:
    prefix = system_files_path_from_config(cfg) or ".teacherbuddy"
    return workspace / prefix


def _installed_version(workspace: Path, system_dir: Path) -> str:
    for path in (system_dir / "manifest.json", workspace / "manifest.json"):
        version = _read_version(path)
        if version or path.is_file():
            return version
    return ""


def _expert_folder(root: Path | None, template_name: str) -> Path | None:
    if root is None or not template_name:
        return None
    folder = root / template_name
    if not (folder / "manifest.json").is_file():
        return None
    return folder


def update_source_dir(user: Any, template_name: str) -> Path | None:
    """管理员先用模板目录。那里没有这个专家，或当前用户不是管理员，再用官方分享。"""
    name = template_name.strip()
    if bool(getattr(user, "is_admin", False)):
        template = _expert_folder(teacherbuddy_expert_dir(), name)
        if template is not None:
            return template
    return _expert_folder(teacherbuddy_share_dir(), name)


def pending_updates(server: Any, user: Any) -> list[dict[str, str]]:
    registry = getattr(getattr(server, "app_runtime", None), "agent_registry", None)
    if registry is None:
        return []
    updates: list[dict[str, str]] = []
    for row in registry.list_agents(user.id):
        template_name = str(row.template_name or "").strip()
        share_dir = update_source_dir(user, template_name) if template_name else None
        if share_dir is None:
            continue
        share_version = _read_version(share_dir / "manifest.json")
        workspace = registry.resolve_workspace_dir(row.agent_id, persist_if_missing=False)
        installed = _installed_version(workspace, _system_dir(workspace, registry.get_config(row.agent_id)))
        if not share_is_newer(share_version, installed):
            continue
        updates.append(
            {
                "agent_id": row.agent_id,
                "template_name": template_name,
                "installed_version": installed,
                "share_version": share_version,
            }
        )
    return updates


def _copy_share(workspace: Path, system_dir: Path, share_dir: Path) -> set[str]:
    keep_skills: set[str] = set()
    for path in share_dir.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(share_dir).as_posix()
        if rel == "manifest.json":
            dest = system_dir / "manifest.json"
        elif rel.startswith("skills/"):
            dest = system_dir / rel
            parts = rel.split("/")
            if len(parts) > 1:
                keep_skills.add(parts[1])
        elif "/" not in rel and rel.endswith(".md"):
            dest = workspace / rel
        else:
            dest = system_dir / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dest)
    skills_root = system_dir / "skills"
    if skills_root.is_dir():
        for child in skills_root.iterdir():
            if not child.is_dir() or child.name in keep_skills or child.name in _KEEP_NAMES:
                continue
            shutil.rmtree(child)
    return keep_skills


def apply_share_update(server: Any, user: Any, agent_id: str) -> dict[str, str]:
    registry = getattr(getattr(server, "app_runtime", None), "agent_registry", None)
    if registry is None:
        raise OctopError(ErrorCode.INTERNAL, "agent registry is not ready")
    row = registry._repos.agent_repo.get(agent_id)
    if row is None:
        raise OctopError(ErrorCode.NOT_FOUND, "agent not found")
    assert_agent_owner(row, user)
    template_name = str(row.template_name or "").strip()
    share_dir = update_source_dir(user, template_name) if template_name else None
    if share_dir is None:
        raise OctopError(ErrorCode.NOT_FOUND, "official share expert not found")
    share_version = _read_version(share_dir / "manifest.json")
    workspace = registry.resolve_workspace_dir(agent_id, persist_if_missing=False)
    system_dir = _system_dir(workspace, registry.get_config(agent_id))
    installed = _installed_version(workspace, system_dir)
    if not share_is_newer(share_version, installed):
        raise OctopError(ErrorCode.UPDATE_TARGET_NOT_NEWER, "already up to date")
    _copy_share(workspace, system_dir, share_dir)
    return {
        "agent_id": agent_id,
        "template_name": template_name,
        "version": share_version,
    }
