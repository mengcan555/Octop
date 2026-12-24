"""官方团队两栏：模板目录和分享目录，各由一个环境变量指定。"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from octop.infra.agents.experts.catalog import build_create_spec_from_expert
from octop.infra.agents.experts.teacherbuddy_catalog import teacherbuddy_share_dir
from octop.infra.agents.manager import AgentCreateSpec
from octop.infra.agents.teams.service import TEAM_KIND, TEAM_MANIFEST_WORKSPACE, TEAM_TEMPLATE_NAME
from octop.infra.errors import ErrorCode, OctopError
from octop.infra.utils.locale import resolve_user_locale

ENV_NAME = "TeacherBuddy_TEAM_DIR"
ENV_SHARE_NAME = "TeacherBuddy_TEAM_SHARE_DIR"


def _existing_dir(env_name: str) -> Path | None:
    raw = os.environ.get(env_name, "").strip().strip('"')
    if not raw:
        return None
    path = Path(raw)
    if not path.is_dir():
        return None
    return path


def teacherbuddy_team_dir() -> Path | None:
    """模板栏。没设、或路径打不开时，这一栏为空。"""
    return _existing_dir(ENV_NAME)


def teacherbuddy_team_share_dir() -> Path | None:
    """官方分享栏。没设、或路径打不开时，这一栏为空。"""
    return _existing_dir(ENV_SHARE_NAME)


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def _member_ids(data: dict[str, Any]) -> list[str]:
    raw = data.get("members")
    if not isinstance(raw, list):
        return []
    out: list[str] = []
    seen: set[str] = set()
    for item in raw:
        name = str(item or "").strip()
        if not name or name in seen or name.startswith(".") or "/" in name or "\\" in name:
            continue
        seen.add(name)
        out.append(name)
    return out


def _folder(root: Path, team_id: str) -> Path | None:
    name = team_id.strip()
    if not name or name.startswith(".") or "/" in name or "\\" in name or name in {".", ".."}:
        return None
    folder = (root / name).resolve()
    try:
        folder.relative_to(root.resolve())
    except ValueError:
        return None
    if not folder.is_dir():
        return None
    return folder


def _card(folder: Path) -> dict[str, Any] | None:
    data = _read_json(folder / "manifest.json")
    if data is None or not (folder / "AGENTS.md").is_file():
        return None
    members = _member_ids(data)
    if len(members) < 2:
        return None
    label = data.get("label") if isinstance(data.get("label"), dict) else {}
    description = data.get("description") if isinstance(data.get("description"), dict) else {}
    welcome = data.get("welcome_message") if isinstance(data.get("welcome_message"), dict) else {}
    return {
        "id": str(data.get("id") or folder.name),
        "version": str(data.get("version") or ""),
        "label": label,
        "description": description,
        "welcome_message": welcome,
        "members": members,
    }


def list_team_dir(root: Path | None) -> dict[str, object]:
    """按该目录自己的 manifest 列卡片，不跟另一栏合并。"""
    if root is None:
        return {"configured": False, "teams": []}
    teams: list[dict[str, Any]] = []
    for entry in sorted(path for path in root.iterdir() if path.is_dir()):
        card = _card(entry)
        if card is not None:
            teams.append(card)
    teams.sort(key=lambda item: str(item.get("id") or ""))
    return {"configured": True, "teams": teams}


def _text(value: object, locale: str) -> str:
    if isinstance(value, dict):
        return str(value.get(locale) or value.get("zh") or value.get("en") or "").strip()
    return str(value or "").strip()


def _expert_ready(expert_id: str) -> bool:
    root = teacherbuddy_share_dir()
    if root is None:
        return False
    folder = root / expert_id
    return folder.is_dir() and (folder / "manifest.json").is_file()


def _existing_member(registry: Any, user_id: int, expert_id: str) -> str | None:
    for row in registry._repos.agent_repo.list_by_user(user_id):
        if str(getattr(row, "kind", "") or "") == TEAM_KIND:
            continue
        if str(getattr(row, "template_name", "") or "").strip() == expert_id:
            return str(row.agent_id)
    return None


async def _rollback(registry: Any, team_id: str | None, created_member_ids: list[str]) -> None:
    if team_id:
        try:
            await registry.delete(team_id)
        except Exception:
            pass
    for agent_id in created_member_ids:
        try:
            await registry.delete(agent_id)
        except Exception:
            pass


async def create_shared_team(server: Any, user: Any, team_id: str) -> dict[str, Any]:
    """从官方分享建成当前用户自己的一间团队。缺的成员按官方专家补上。"""
    root = teacherbuddy_team_share_dir()
    if root is None:
        raise OctopError(ErrorCode.NOT_FOUND, "official team directory is not configured")
    folder = _folder(root, team_id)
    card = _card(folder) if folder is not None else None
    if folder is None or card is None:
        raise OctopError(ErrorCode.NOT_FOUND, "official team not found")
    missing = [expert_id for expert_id in card["members"] if not _expert_ready(expert_id)]
    if missing:
        raise OctopError(
            ErrorCode.NOT_FOUND,
            "official team member is not in the shared expert directory",
            details={"member_ids": missing},
        )
    registry = server.app_runtime.agent_registry
    catalog = server.expert_catalog
    if catalog is None:
        raise OctopError(ErrorCode.NOT_FOUND, "expert catalog is not loaded")
    catalog.refresh()
    locale = resolve_user_locale(user_repo=server.services.user_repo, user_id=user.id)
    created_member_ids: list[str] = []
    member_agent_ids: list[str] = []
    team_agent_id: str | None = None
    try:
        for expert_id in card["members"]:
            found = _existing_member(registry, int(user.id), expert_id)
            if found:
                member_agent_ids.append(found)
                continue
            expert = catalog.get(expert_id)
            if expert is None:
                raise OctopError(ErrorCode.NOT_FOUND, f"official expert {expert_id!r} not found")
            spec = build_create_spec_from_expert(
                expert_id=expert_id,
                expert=expert,
                user_id=int(user.id),
                locale=locale,
            )
            row = await registry.create(spec)
            created_member_ids.append(str(row.agent_id))
            member_agent_ids.append(str(row.agent_id))
        team_name = _text(card["label"], locale) or str(card["id"])
        team_row = await registry.create(
            AgentCreateSpec(
                name=team_name,
                user_id=int(user.id),
                description=_text(card["description"], locale),
                welcome_message=_text(card["welcome_message"], locale) or None,
                icon_name="users",
                template_name=TEAM_TEMPLATE_NAME,
                kind=TEAM_KIND,
                member_ids=member_agent_ids,
                mcp_servers=[],
            )
        )
        team_agent_id = str(team_row.agent_id)
        await _write_host_files(registry, team_row, folder, card, member_agent_ids)
    except Exception:
        await _rollback(registry, team_agent_id, created_member_ids)
        raise
    saved = registry.get_row(team_agent_id) or team_row
    return registry.teams.team_payload(saved, viewer_user_id=user.id)


async def _write_host_files(
    registry: Any,
    team_row: Any,
    folder: Path,
    card: dict[str, Any],
    member_agent_ids: list[str],
) -> None:
    workspace = registry._backend_workspace_for_row(team_row)
    current: dict[str, Any] = {}
    reader = getattr(workspace, "aread_text", None)
    if reader is not None:
        try:
            text = await reader(TEAM_MANIFEST_WORKSPACE)
        except Exception:
            text = None
        if text and str(text).strip():
            try:
                parsed = json.loads(str(text))
            except json.JSONDecodeError:
                parsed = None
            if isinstance(parsed, dict):
                current = parsed
    current["kind"] = TEAM_KIND
    current["members"] = list(member_agent_ids)
    current["official_team_id"] = str(card["id"])
    current["official_team_version"] = str(card["version"])
    manifest = (json.dumps(current, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    agents = (folder / "AGENTS.md").read_bytes()
    await workspace.aupload_many(
        [
            ("AGENTS.md", agents),
            (TEAM_MANIFEST_WORKSPACE, manifest),
        ]
    )
