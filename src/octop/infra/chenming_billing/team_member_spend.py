"""专家的团队会话回读积分。只读团队房间里已经扣过的用量，不新记账。"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from octop.infra.agents.teams.service import is_team_agent


def usage_rows_for_point_spend(
    usage_repo: Any,
    *,
    user_id: int,
    thread_id: str,
    agent_id: str,
    get_thread: Callable[[str], Any],
    get_agent: Callable[[str], Any],
) -> list[tuple[int, int]]:
    """普通对话读本条。专家的团队会话改读房间里这位专家的用量。"""
    room_id = member_room_id(
        thread_id,
        agent_id,
        get_thread=get_thread,
        get_agent=get_agent,
        user_id=user_id,
    )
    if room_id:
        return usage_repo.ids_for_thread(user_id, room_id, agent_id)
    return usage_repo.ids_for_thread(user_id, thread_id)


def member_room_id(
    thread_id: str,
    agent_id: str,
    *,
    get_thread: Callable[[str], Any],
    get_agent: Callable[[str], Any],
    user_id: int,
) -> str:
    """`{房间id}~{专家id}` 且房间属于这个用户的团队时，返回房间 id。否则返回空。"""
    speaker = (agent_id or "").strip()
    thread = (thread_id or "").strip()
    suffix = f"~{speaker}"
    if not speaker or not thread.endswith(suffix):
        return ""
    room_id = thread[: -len(suffix)]
    if not room_id:
        return ""
    room = get_thread(room_id)
    if room is None or int(getattr(room, "user_id", 0) or 0) != int(user_id):
        return ""
    host_id = str(getattr(room, "agent_id", "") or "")
    if not host_id or not is_team_agent(get_agent(host_id)):
        return ""
    return room_id
