"""List the TeacherBuddy template column and the official-share column."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from octop.api.deps import current_user, get_server
from octop.infra.agents.experts.teacherbuddy_catalog import (
    list_expert_dir,
    teacherbuddy_expert_dir,
    teacherbuddy_share_dir,
)
from octop.infra.agents.experts.teacherbuddy_update import apply_share_update, pending_updates

router = APIRouter()


@router.get("/teacherbuddy-experts", summary="List TeacherBuddy expert templates")
async def list_teacherbuddy_experts(
    user: Any = Depends(current_user),
) -> dict[str, Any]:
    if not bool(getattr(user, "is_admin", False)):
        return {"configured": False, "experts": []}
    return list_expert_dir(teacherbuddy_expert_dir())


@router.get("/teacherbuddy-shared-experts", summary="List TeacherBuddy official shared experts")
async def list_teacherbuddy_shared_experts(
    _: Any = Depends(current_user),
) -> dict[str, Any]:
    return list_expert_dir(teacherbuddy_share_dir())


@router.get("/teacherbuddy-expert-updates", summary="List the current user's experts that have a newer official share")
async def list_teacherbuddy_expert_updates(
    user: Any = Depends(current_user),
    server: Any = Depends(get_server),
) -> dict[str, Any]:
    return {"updates": pending_updates(server, user)}


@router.post(
    "/teacherbuddy-expert-updates/{agent_id}",
    summary="Update one owned expert from the official share directory",
)
async def update_teacherbuddy_expert(
    agent_id: str,
    user: Any = Depends(current_user),
    server: Any = Depends(get_server),
) -> dict[str, str]:
    return apply_share_update(server, user, agent_id)
