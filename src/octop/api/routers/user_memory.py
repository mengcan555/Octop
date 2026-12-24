"""Reload TeacherBuddy user memory from the database.

The database is updated elsewhere. This module only refreshes the in-process
``UserManager`` cache so later requests see the current role and permissions.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Body, Depends
from pydantic import BaseModel, Field

from octop.api.deps import get_server, require_permission
from octop.infra.users.identity import User
from octop.infra.utils.locale import normalize_locale

router = APIRouter()


class UserMemoryRefreshBody(BaseModel):
    user_ids: list[int] | None = Field(
        default=None,
        description="User ids to reload into memory. Omit to rebuild the whole cache.",
    )


def _cached_user_from_row(row: Any) -> User:
    return User(
        id=row.id,
        username=row.username,
        role=str(row.role),
        display_name=row.display_name,
        locale=normalize_locale(row.locale),
        permissions=list(row.permissions),
    )


def _drop_cached_user_id(users: dict[str, User], user_id: int) -> None:
    stale = [name for name, user in users.items() if user.id == user_id]
    for name in stale:
        users.pop(name, None)


def _result_from_row(row: Any) -> dict[str, Any]:
    if row.disabled:
        return {
            "id": row.id,
            "username": row.username,
            "cached": False,
            "reason": "disabled",
        }
    user = _cached_user_from_row(row)
    return {
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "permissions": list(user.permissions),
        "cached": True,
        "user": user,
    }


async def refresh_user_memory(
    server: Any,
    user_ids: list[int] | None = None,
) -> list[dict[str, Any]]:
    """Reload cached users from current database rows. Does not write user records."""
    manager = server.user_manager
    repo = server.services.user_repo
    async with manager._lock:
        users: dict[str, User] = manager._users
        refreshed: list[dict[str, Any]] = []
        if user_ids is None:
            rows = repo.list(include_disabled=True)
            users.clear()
            for row in rows:
                item = _result_from_row(row)
                cached_user = item.pop("user", None)
                if cached_user is not None:
                    users[cached_user.username] = cached_user
                refreshed.append(item)
            return refreshed

        seen: set[int] = set()
        for user_id in user_ids:
            if user_id in seen:
                continue
            seen.add(user_id)
            _drop_cached_user_id(users, user_id)
            row = repo.get(user_id)
            if row is None:
                refreshed.append({"id": user_id, "cached": False, "reason": "not_found"})
                continue
            item = _result_from_row(row)
            cached_user = item.pop("user", None)
            if cached_user is not None:
                users[cached_user.username] = cached_user
            refreshed.append(item)
        return refreshed


@router.post("/refresh", summary="Reload user memory from the database")
async def refresh_user_memory_api(
    body: UserMemoryRefreshBody = Body(default_factory=UserMemoryRefreshBody),
    _: Any = Depends(require_permission("users")),
    server: Any = Depends(get_server),
) -> dict[str, Any]:
    users = await refresh_user_memory(server, body.user_ids)
    return {
        "refreshed": sum(1 for item in users if item.get("cached")),
        "users": users,
    }
