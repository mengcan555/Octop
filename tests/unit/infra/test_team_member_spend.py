"""专家的团队会话只回读房间里这位专家已经扣过的用量。"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from octop.infra.chenming_billing.team_member_spend import (
    member_room_id,
    usage_rows_for_point_spend,
)


class _Repo:
    def __init__(self) -> None:
        self.calls: list[tuple[Any, ...]] = []

    def ids_for_thread(self, user_id: int, thread_id: str, agent_id: str | None = None):
        self.calls.append((user_id, thread_id, agent_id))
        return [(7, 100)]


def _world():
    threads = {
        "room1": SimpleNamespace(user_id=3, agent_id="host"),
        "room1~expertA": SimpleNamespace(user_id=3, agent_id="expertA"),
        "plain": SimpleNamespace(user_id=3, agent_id="expertA"),
    }
    agents = {
        "host": SimpleNamespace(kind="team"),
        "expertA": SimpleNamespace(kind="expert"),
    }
    return threads, agents


def test_member_thread_reads_room_rows_for_that_expert() -> None:
    threads, agents = _world()
    repo = _Repo()
    rows = usage_rows_for_point_spend(
        repo,
        user_id=3,
        thread_id="room1~expertA",
        agent_id="expertA",
        get_thread=threads.get,
        get_agent=agents.get,
    )
    assert rows == [(7, 100)]
    assert repo.calls == [(3, "room1", "expertA")]


def test_plain_thread_reads_itself() -> None:
    threads, agents = _world()
    repo = _Repo()
    usage_rows_for_point_spend(
        repo,
        user_id=3,
        thread_id="plain",
        agent_id="expertA",
        get_thread=threads.get,
        get_agent=agents.get,
    )
    assert repo.calls == [(3, "plain", None)]


def test_other_users_room_is_not_used() -> None:
    threads, agents = _world()
    assert (
        member_room_id(
            "room1~expertA",
            "expertA",
            get_thread=threads.get,
            get_agent=agents.get,
            user_id=9,
        )
        == ""
    )


def test_expert_host_is_not_a_team_room() -> None:
    threads, agents = _world()
    agents["host"] = SimpleNamespace(kind="expert")
    assert (
        member_room_id(
            "room1~expertA",
            "expertA",
            get_thread=threads.get,
            get_agent=agents.get,
            user_id=3,
        )
        == ""
    )
