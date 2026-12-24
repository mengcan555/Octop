"""tests/integration/test_user_memory_api.py"""

from __future__ import annotations


async def test_refresh_memory_reloads_external_db_change(env):
    client, srv, auth = env
    created = await client.post(
        "/api/users",
        headers=auth,
        json={
            "username": "carol",
            "password": "TestPass12",
            "role": "user",
            "permissions": ["experts"],
        },
    )
    assert created.status_code == 201, created.text
    uid = created.json()["id"]

    token = (
        await client.post("/api/auth/login", json={"username": "carol", "password": "TestPass12"})
    ).json()["access_token"]
    user_auth = {"Authorization": f"Bearer {token}"}
    before = await client.get("/api/auth/me", headers=user_auth)
    assert before.status_code == 200
    assert before.json()["permissions"] == ["experts"]

    srv.services.user_repo.set_permissions(uid, ["experts", "browser"])
    stale = await client.get("/api/auth/me", headers=user_auth)
    assert stale.json()["permissions"] == ["experts"]

    refreshed = await client.post(
        "/api/user-memory/refresh",
        headers=auth,
        json={"user_ids": [uid]},
    )
    assert refreshed.status_code == 200, refreshed.text
    payload = refreshed.json()
    assert payload["refreshed"] == 1
    assert payload["users"][0]["permissions"] == ["experts", "browser"]

    after = await client.get("/api/auth/me", headers=user_auth)
    assert after.json()["permissions"] == ["experts", "browser"]
    row = srv.services.user_repo.get(uid)
    assert row is not None
    assert row.permissions == ["experts", "browser"]
