"""按 Token 统计页的筛选回读已扣积分。不扣分，不写回本地。

筛选和账本是同一套。账本翻到哪一页，积分就查哪一页。合计按这套条件逐页加完，不另设条数上限。
"""

from __future__ import annotations

from typing import Any

from octop.infra.chenming_billing.point_spend import query_spend
from octop.infra.chenming_billing.usage_scope_media import media_ids_for_scope

_BATCH = 200


def points_for_usage_scope(
    server: Any,
    *,
    user_id: int | None,
    agent_id: str | None,
    window: str,
    source: str | None,
    model: str | None,
    limit: int = 10,
    offset: int = 0,
    query: str | None = None,
) -> dict[str, Any]:
    """和用量账本同一套条件、同一页。合计含生图、生视频。"""
    usage_repo = server.services.usage_repo
    try:
        page_rows, _matched = usage_repo.list_ledger_page(
            user_id=user_id,
            agent_id=agent_id or None,
            window=window,
            timezone=_timezone(server),
            source=source,
            model=model,
            query=query,
            limit=limit,
            offset=offset,
        )
    except ValueError:
        return _empty(query_failed=True)
    page_ids = {int(row.id) for row in page_rows}
    points: dict[str, int] = {}
    sessions: dict[str, int] = {}
    id_thread: dict[int, str] = {}
    total = 0
    cursor = 0
    while True:
        try:
            rows, matched = usage_repo.list_ledger_page(
                user_id=user_id,
                agent_id=agent_id or None,
                window=window,
                timezone=_timezone(server),
                source=source,
                model=model,
                query=query,
                limit=_BATCH,
                offset=cursor,
            )
        except ValueError:
            return _empty(query_failed=True)
        if not rows:
            break
        by_user: dict[int, list[tuple[int, int]]] = {}
        for row in rows:
            uid = int(row.user_id or 0)
            if uid <= 0:
                continue
            by_user.setdefault(uid, []).append((int(row.id), 0))
            id_thread[int(row.id)] = str(row.thread_id or "")
        for uid, usage_rows in by_user.items():
            result = query_spend(uid, _username(server, uid), usage_rows, [])
            if result.get("query_failed"):
                return _empty(query_failed=True)
            for item in result.get("chats") or []:
                added = _points_of(item)
                row_id = item.get("id")
                if added is None or isinstance(row_id, bool) or not isinstance(row_id, int):
                    continue
                total += added
                _add_session(sessions, id_thread.get(row_id, ""), added)
                if row_id in page_ids:
                    points[str(row_id)] = added
        cursor += len(rows)
        if cursor >= matched:
            break
    try:
        media_by_user, thread_of = media_ids_for_scope(
            usage_repo,
            user_id=user_id,
            agent_id=agent_id or None,
            window=window,
            timezone=_timezone(server),
            source=source,
            model=model,
        )
    except ValueError:
        return _empty(query_failed=True)
    image = 0
    video = 0
    for uid, call_ids in media_by_user.items():
        username = _username(server, uid)
        for start in range(0, len(call_ids), _BATCH):
            result = query_spend(uid, username, [], call_ids[start : start + _BATCH])
            if result.get("query_failed"):
                return _empty(query_failed=True)
            for item in result.get("media") or []:
                added = _points_of(item)
                if added is None:
                    continue
                kind = str(item.get("kind") or "")
                if kind == "image":
                    image += added
                elif kind == "video":
                    video += added
                _add_session(sessions, thread_of.get(str(item.get("id") or ""), ""), added)
    return {
        "total": total + image + video,
        "image": image,
        "video": video,
        "query_failed": False,
        "points": points,
        "sessions": sessions,
    }


def _add_session(sessions: dict[str, int], thread_id: str, points: int) -> None:
    if thread_id and points > 0:
        sessions[thread_id] = sessions.get(thread_id, 0) + points


def _points_of(item: dict[str, Any]) -> int | None:
    value = item.get("points")
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


def _timezone(server: Any) -> str:
    config = getattr(server, "config", None)
    tz = getattr(config, "default_timezone", None) if config is not None else None
    return str(tz or "UTC")


def _username(server: Any, user_id: int) -> str:
    manager = getattr(server, "user_manager", None)
    user = manager.get_by_id(user_id) if manager is not None else None
    name = getattr(user, "username", None) if user is not None else None
    text = str(name or "").strip()
    return text or str(user_id)


def _empty(*, query_failed: bool) -> dict[str, Any]:
    return {
        "total": 0,
        "image": 0,
        "video": 0,
        "query_failed": query_failed,
        "points": {},
        "sessions": {},
    }
