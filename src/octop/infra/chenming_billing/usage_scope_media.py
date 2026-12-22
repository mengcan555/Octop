"""按 Token 统计页的时间、用户、专家、模型取出已发生的生图、生视频调用。"""

from __future__ import annotations

import json
from typing import Any

_PAGE = 200
_NAMES = frozenset({"generate_image", "generate_video"})
_RESULT_TYPES = frozenset({"image_gen_tool_result", "video_gen_tool_result"})


def media_ids_for_scope(
    usage_repo: Any,
    *,
    user_id: int | None,
    agent_id: str | None,
    window: str,
    timezone: str,
    source: str | None,
    model: str | None,
) -> tuple[dict[int, list[str]], dict[str, str]]:
    """返回每个用户的调用 id，以及调用属于哪条会话。按页取完，不截断。"""
    if not _include_source(source):
        return {}, {}
    _where, _params, start, end = usage_repo._scope_filter(
        user_id=None,
        agent_id=None,
        window=window,
        timezone=timezone,
        source=None,
        model=None,
    )
    where = [
        "m.created_at >= ?",
        "m.created_at < ?",
        "m.role = 'tool'",
        "("
        "m.message_json LIKE '%%generate_image%%' "
        "OR m.message_json LIKE '%%generate_video%%' "
        "OR m.message_json LIKE '%%image_gen_tool_result%%' "
        "OR m.message_json LIKE '%%video_gen_tool_result%%'"
        ")",
    ]
    params: list[Any] = [start, end]
    if user_id is not None:
        where.append("t.user_id = ?")
        params.append(user_id)
    if agent_id:
        where.append("t.agent_id = ?")
        params.append(agent_id)
    where_sql = " AND ".join(where)
    by_user: dict[int, list[str]] = {}
    thread_of: dict[str, str] = {}
    seen: set[str] = set()
    cursor = 0
    while True:
        with usage_repo._db.connect() as conn:
            rows = conn.execute(
                "SELECT m.message_json, m.thread_id, t.user_id FROM thread_messages m "
                "JOIN threads t ON t.thread_id = m.thread_id "
                f"WHERE {where_sql} "
                "ORDER BY m.created_at DESC, m.id DESC LIMIT ? OFFSET ?",
                [*params, _PAGE, cursor],
            ).fetchall()
        if not rows:
            break
        for row in rows:
            uid = int(row["user_id"] or 0)
            if uid <= 0:
                continue
            thread_id = str(row["thread_id"] or "")
            for call_id in _call_ids(str(row["message_json"]), model):
                if call_id in seen:
                    continue
                seen.add(call_id)
                by_user.setdefault(uid, []).append(call_id)
                if thread_id:
                    thread_of[call_id] = thread_id
        if len(rows) < _PAGE:
            break
        cursor += _PAGE
    return by_user, thread_of


def _include_source(source: str | None) -> bool:
    cleaned = str(source or "").strip().lower()
    return cleaned in {"", "all", "chat"}


def _call_ids(raw: str, model: str | None) -> list[str]:
    try:
        wire = json.loads(raw)
    except (ValueError, TypeError):
        return []
    data = wire.get("data") if isinstance(wire, dict) else None
    if not isinstance(data, dict):
        return []
    inner = _object(data.get("content"))
    call_id = _usable(data.get("tool_call_id") or inner.get("tool_call_id"))
    name = str(data.get("name") or inner.get("tool") or inner.get("name") or "")
    kind = str(inner.get("type") or "")
    if not call_id or (name not in _NAMES and kind not in _RESULT_TYPES):
        return []
    if not _model_ok(str(inner.get("model") or ""), str(inner.get("provider") or ""), model):
        return []
    return [call_id]


def _model_ok(model: str, provider: str, wanted: str | None) -> bool:
    target = str(wanted or "").strip()
    if not target or target.lower() == "all":
        return True
    found = model.strip()
    if not found:
        return False
    if found == target:
        return True
    owner = provider.strip() or "volcengine"
    if f"{owner}/{found}" == target:
        return True
    if "/" in target and target.rsplit("/", 1)[-1] == found:
        return True
    return False


def _object(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if not isinstance(raw, str) or not raw.lstrip().startswith("{"):
        return {}
    try:
        parsed = json.loads(raw)
    except (ValueError, TypeError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _usable(raw: Any) -> str:
    text = str(raw or "").strip()
    if not text or len(text) > 128:
        return ""
    return text
