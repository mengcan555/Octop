"""List the TeacherBuddy skill columns and copy one skill into the caller's package."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends

from octop.api.deps import get_server, require_permission
from octop.api.routers.skill_packages import _package_payload_with_creator, _store
from octop.infra.errors import ErrorCode, OctopError
from octop.infra.server import OctopServer
from octop.infra.skills.teacherbuddy_skill_catalog import (
    apply_skill_update,
    install_official_skill,
    list_skill_dir,
    pending_skill_updates,
    teacherbuddy_share_dir,
    teacherbuddy_skill_dir,
)
from octop.infra.users.identity import User

router = APIRouter()


def _admin(user: User) -> bool:
    return bool(getattr(user, "is_admin", False))


async def _install(server: OctopServer, user: User, root: Path | None, skill_id: str) -> dict[str, Any]:
    store = _store(server)
    row = await asyncio.to_thread(
        install_official_skill,
        store,
        created_by=str(user.id),
        root=root,
        skill_id=skill_id,
    )
    return _package_payload_with_creator(server, store, row)


@router.get("/teacherbuddy-skills", summary="List TeacherBuddy skill templates")
async def list_teacherbuddy_skills(
    user: User = Depends(require_permission("skill_packages")),
) -> dict[str, Any]:
    if not _admin(user):
        return {"configured": False, "skills": []}
    return list_skill_dir(teacherbuddy_skill_dir())


@router.get("/teacherbuddy-shared-skills", summary="List TeacherBuddy official shared skills")
async def list_teacherbuddy_shared_skills(
    _: User = Depends(require_permission("skill_packages")),
) -> dict[str, Any]:
    return list_skill_dir(teacherbuddy_share_dir())


@router.post("/teacherbuddy-skills/{skill_id}", summary="Add one template skill as the caller's package")
async def add_teacherbuddy_skill(
    skill_id: str,
    server: OctopServer = Depends(get_server),
    user: User = Depends(require_permission("skill_packages")),
) -> dict[str, Any]:
    if not _admin(user):
        raise OctopError(ErrorCode.FORBIDDEN, "skill templates are only available to an admin")
    return await _install(server, user, teacherbuddy_skill_dir(), skill_id)


@router.post(
    "/teacherbuddy-shared-skills/{skill_id}",
    summary="Add one official shared skill as the caller's package",
)
async def add_teacherbuddy_shared_skill(
    skill_id: str,
    server: OctopServer = Depends(get_server),
    user: User = Depends(require_permission("skill_packages")),
) -> dict[str, Any]:
    return await _install(server, user, teacherbuddy_share_dir(), skill_id)


@router.get(
    "/teacherbuddy-skill-updates",
    summary="List the current user's skills that have a newer official share",
)
async def list_teacherbuddy_skill_updates(
    server: OctopServer = Depends(get_server),
    user: User = Depends(require_permission("skill_packages")),
) -> dict[str, Any]:
    store = _store(server)
    updates = await asyncio.to_thread(pending_skill_updates, store, str(user.id))
    return {"updates": updates}


@router.post(
    "/teacherbuddy-skill-updates/{package_id}/{skill_id}",
    summary="Update one owned skill from the official share directory",
)
async def update_teacherbuddy_skill(
    package_id: str,
    skill_id: str,
    server: OctopServer = Depends(get_server),
    user: User = Depends(require_permission("skill_packages")),
) -> dict[str, str]:
    store = _store(server)
    return await asyncio.to_thread(
        apply_skill_update,
        store,
        user_id=str(user.id),
        package_id=package_id,
        skill_id=skill_id,
    )
