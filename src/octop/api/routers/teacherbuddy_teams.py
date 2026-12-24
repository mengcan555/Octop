"""List TeacherBuddy team columns and create one team from the official share."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from octop.api.deps import current_user, get_server
from octop.infra.agents.teams.teacherbuddy_teams import (
    create_shared_team,
    list_team_dir,
    teacherbuddy_team_dir,
    teacherbuddy_team_share_dir,
)

router = APIRouter()


def _admin(user: Any) -> bool:
    return bool(getattr(user, "is_admin", False))


@router.get("/teacherbuddy-teams", summary="List TeacherBuddy team templates")
async def list_teacherbuddy_teams(
    user: Any = Depends(current_user),
) -> dict[str, Any]:
    if not _admin(user):
        return {"configured": False, "teams": []}
    return list_team_dir(teacherbuddy_team_dir())


@router.get("/teacherbuddy-shared-teams", summary="List TeacherBuddy official shared teams")
async def list_teacherbuddy_shared_teams(
    _: Any = Depends(current_user),
) -> dict[str, Any]:
    return list_team_dir(teacherbuddy_team_share_dir())


@router.post(
    "/teacherbuddy-shared-teams/{team_id}",
    summary="Create the caller's team from the official share",
)
async def add_teacherbuddy_shared_team(
    team_id: str,
    user: Any = Depends(current_user),
    server: Any = Depends(get_server),
) -> dict[str, Any]:
    return await create_shared_team(server, user, team_id)
