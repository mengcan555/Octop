"""TeacherBuddy 两栏技能：模板目录和官方分享目录，各由一个环境变量指定。"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from octop.infra.agents.experts.teacherbuddy_update import share_is_newer
from octop.infra.db.repos.skill_packages import SkillPackageRow
from octop.infra.errors import ErrorCode, OctopError
from octop.infra.skills.skill_package_store import SkillPackageStore
from octop.infra.skills.skill_packages import SkillPackageError, read_skill_directory
from octop.infra.utils.frontmatter import parse_frontmatter

ENV_NAME = "TeacherBuddy_SKILL_DIR"
ENV_SHARE_NAME = "TeacherBuddy_SKILL_SHARE_DIR"
_DESC_LIMIT = 280
_NAME_LIMIT = 80


def _existing_dir(env_name: str) -> Path | None:
    raw = os.environ.get(env_name, "").strip().strip('"')
    if not raw:
        return None
    path = Path(raw)
    if not path.is_dir():
        return None
    return path


def teacherbuddy_skill_dir() -> Path | None:
    """模板栏。没设、或路径打不开时，这一栏为空。"""
    return _existing_dir(ENV_NAME)


def teacherbuddy_share_dir() -> Path | None:
    """官方分享栏。没设、或路径打不开时，这一栏为空。"""
    return _existing_dir(ENV_SHARE_NAME)


def _text(meta: dict[str, Any], key: str) -> str:
    value = meta.get(key)
    if isinstance(value, str):
        return " ".join(value.split())
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(value)
    return ""


def _clip(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[: limit - 1] + "…"


def _skill_folder(root: Path, skill_id: str) -> Path | None:
    name = skill_id.strip()
    if not name or name.startswith(".") or "/" in name or "\\" in name or name in {".", ".."}:
        return None
    folder = (root / name).resolve()
    try:
        folder.relative_to(root.resolve())
    except ValueError:
        return None
    if not folder.is_dir() or not (folder / "SKILL.md").is_file():
        return None
    return folder


def _card(folder: Path) -> dict[str, str] | None:
    try:
        text = (folder / "SKILL.md").read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    meta, _body = parse_frontmatter(text)
    skill_id = folder.name
    name = (
        _text(meta, "displayName")
        or _text(meta, "display_name")
        or _text(meta, "name")
        or skill_id
    )
    description = _text(meta, "summary") or _text(meta, "description")
    return {
        "id": skill_id,
        "version": _text(meta, "version"),
        "name": _clip(name, _NAME_LIMIT),
        "description": _clip(description, _DESC_LIMIT),
    }


def list_skill_dir(root: Path | None) -> dict[str, object]:
    """按该目录根上的 SKILL.md 列卡片，不跟另一栏合并。"""
    if root is None:
        return {"configured": False, "skills": []}
    skills: list[dict[str, str]] = []
    for entry in sorted(path for path in root.iterdir() if path.is_dir()):
        card = _card(entry)
        if card is not None:
            skills.append(card)
    skills.sort(key=lambda item: item["id"])
    return {"configured": True, "skills": skills}


def _free_name(store: SkillPackageStore, base: str) -> str:
    name = base.strip() or "skill"
    if store.repo.get_by_name(name) is None:
        return name
    for index in range(2, 100):
        candidate = _clip(f"{name} ({index})", _NAME_LIMIT)
        if store.repo.get_by_name(candidate) is None:
            return candidate
    raise OctopError(ErrorCode.SLASH_BAD_ARGS, "skill package name is already used")


def install_official_skill(
    store: SkillPackageStore,
    *,
    created_by: str,
    root: Path | None,
    skill_id: str,
) -> SkillPackageRow:
    """把官方目录里的一只技能拷进当前用户新建的技能包。官方目录本身不改。"""
    if root is None:
        raise OctopError(ErrorCode.NOT_FOUND, "official skill directory is not configured")
    folder = _skill_folder(root, skill_id)
    if folder is None:
        raise OctopError(ErrorCode.NOT_FOUND, "official skill not found")
    card = _card(folder)
    if card is None:
        raise OctopError(ErrorCode.SLASH_BAD_ARGS, "SKILL.md must be UTF-8 text")
    try:
        files = read_skill_directory(folder)
    except SkillPackageError as exc:
        raise OctopError(ErrorCode.SLASH_BAD_ARGS, str(exc)) from exc
    row = store.create(
        name=_free_name(store, card["name"]),
        description=card["description"],
        created_by=created_by,
    )
    try:
        store.write_skill(row.id, folder.name, files)
    except Exception:
        store.delete_package(row.id)
        raise
    refreshed = store.repo.get(row.id)
    if refreshed is None:
        raise RuntimeError(f"skill package {row.id} missing after create")
    return refreshed


def _frontmatter_version(skill_md: Path) -> str:
    try:
        text = skill_md.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return ""
    meta, _body = parse_frontmatter(text)
    return _text(meta, "version")


def _owned_packages(store: SkillPackageStore, user_id: str) -> list[SkillPackageRow]:
    owner = str(user_id)
    return [row for row in store.repo.list_visible(owner) if str(row.created_by) == owner]


def pending_skill_updates(store: SkillPackageStore, user_id: str) -> list[dict[str, str]]:
    """用户自己包里的技能目录名对上官方分享，分享的 version 更高才列出。"""
    root = teacherbuddy_share_dir()
    if root is None:
        return []
    updates: list[dict[str, str]] = []
    for row in _owned_packages(store, user_id):
        skills_dir = store.package_skills_dir(row.id)
        if not skills_dir.is_dir():
            continue
        for skill_dir in sorted(path for path in skills_dir.iterdir() if path.is_dir()):
            if not (skill_dir / "SKILL.md").is_file():
                continue
            share = _skill_folder(root, skill_dir.name)
            if share is None:
                continue
            share_version = _frontmatter_version(share / "SKILL.md")
            installed_version = _frontmatter_version(skill_dir / "SKILL.md")
            if not share_is_newer(share_version, installed_version):
                continue
            updates.append(
                {
                    "package_id": row.id,
                    "skill_id": skill_dir.name,
                    "installed_version": installed_version,
                    "share_version": share_version,
                }
            )
    return updates


def apply_skill_update(
    store: SkillPackageStore,
    *,
    user_id: str,
    package_id: str,
    skill_id: str,
) -> dict[str, str]:
    """用官方分享里的同名目录覆盖用户包里的这只技能。包 id 不变。"""
    row = store.repo.get(package_id)
    if row is None or str(row.created_by) != str(user_id):
        raise OctopError(ErrorCode.NOT_FOUND, "skill package not found")
    root = teacherbuddy_share_dir()
    folder = _skill_folder(root, skill_id) if root is not None else None
    if folder is None:
        raise OctopError(ErrorCode.NOT_FOUND, "official skill not found")
    if not store.has_skill(package_id, skill_id):
        raise OctopError(ErrorCode.NOT_FOUND, "skill not found")
    share_version = _frontmatter_version(folder / "SKILL.md")
    installed_md = store.package_skills_dir(package_id) / skill_id / "SKILL.md"
    installed_version = _frontmatter_version(installed_md)
    if not share_is_newer(share_version, installed_version):
        raise OctopError(ErrorCode.UPDATE_TARGET_NOT_NEWER, "already up to date")
    try:
        files = read_skill_directory(folder)
    except SkillPackageError as exc:
        raise OctopError(ErrorCode.SLASH_BAD_ARGS, str(exc)) from exc
    store.write_skill(package_id, skill_id, files)
    return {
        "package_id": package_id,
        "skill_id": skill_id,
        "version": share_version,
    }
