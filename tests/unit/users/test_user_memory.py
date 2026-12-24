"""User memory refresh reads the database and updates the process cache only."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from octop.api.routers.user_memory import refresh_user_memory
from octop.config import OctopConfig
from octop.infra.db.migrate import run_migrations
from octop.infra.db.pool import SqlitePool
from octop.infra.db.services import build_shared_services
from octop.infra.users.identity import Role
from octop.infra.users.manager import UserManager
from octop.infra.utils.paths import PathLayout


@pytest.fixture
async def server(tmp_path: Path) -> SimpleNamespace:
    paths = PathLayout(tmp_path / ".octop")
    paths.ensure_root()
    db = SqlitePool(paths.db)
    run_migrations(db)
    services = build_shared_services(db=db, paths=paths, config=OctopConfig())
    manager = UserManager(services)
    return SimpleNamespace(services=services, user_manager=manager)


async def test_refresh_user_memory_reloads_external_permission_change(
    server: SimpleNamespace,
) -> None:
    user = await server.user_manager.create(
        username="alice",
        password="TestPass12",
        role=Role.USER,
        permissions=["experts"],
    )
    cached = server.user_manager.get("alice")
    assert cached is not None
    assert cached.permissions == ["experts"]

    server.services.user_repo.set_permissions(user.id, ["experts", "browser"])
    stale = server.user_manager.get("alice")
    assert stale is not None
    assert stale.permissions == ["experts"]

    refreshed = await refresh_user_memory(server, [user.id])
    assert refreshed == [
        {
            "id": user.id,
            "username": "alice",
            "role": "user",
            "permissions": ["experts", "browser"],
            "cached": True,
        }
    ]
    current = server.user_manager.get("alice")
    assert current is not None
    assert current.permissions == ["experts", "browser"]
    row = server.services.user_repo.get(user.id)
    assert row is not None
    assert row.permissions == ["experts", "browser"]


async def test_refresh_user_memory_drops_disabled_user(server: SimpleNamespace) -> None:
    user = await server.user_manager.create(username="bob", password="TestPass12", role=Role.USER)
    assert server.user_manager.get("bob") is not None
    server.services.user_repo.set_disabled(user.id, True)

    refreshed = await refresh_user_memory(server, [user.id])
    assert refreshed == [{"id": user.id, "username": "bob", "cached": False, "reason": "disabled"}]
    assert server.user_manager.get("bob") is None
    assert server.user_manager.get_by_id(user.id) is None
