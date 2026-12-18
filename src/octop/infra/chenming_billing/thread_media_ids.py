"""从一条对话的工具消息里取出生图、生视频调用 id。不读进聊天页。"""

from __future__ import annotations

import json
from typing import Any

_NAMES = frozenset({"generate_image", "generate_video"})
_RESULT_TYPES = frozenset({"image_gen_tool_result", "video_gen_tool_result"})
_LIMIT = 200


def media_call_ids(db: Any, thread_id: str) -> list[str]:
    """最多 200 个。同一调用只留一个，新的优先。"""
    found: list[str] = []
    seen: set[str] = set()
    for raw in _media_tool_json(db, thread_id):
        for call_id in _call_ids(raw):
            if call_id in seen:
                continue
            seen.add(call_id)
            found.append(call_id)
            if len(found) >= _LIMIT:
                return found
    return found


def _media_tool_json(db: Any, thread_id: str, *, limit: int = 2000) -> list[str]:
    """这条对话里生图、生视频消息的原文，新的在前。百分号写成两个，避免被当成占位符。"""
    if db is None or not thread_id or limit <= 0:
        return []
    with db.connect() as conn:
        rows = conn.execute(
            "SELECT message_json FROM thread_messages "
            "WHERE thread_id = ? AND role IN ('tool', 'ai', 'assistant') "
            "AND ("
            "message_json LIKE '%%generate_image%%' "
            "OR message_json LIKE '%%generate_video%%' "
            "OR message_json LIKE '%%image_gen_tool_result%%' "
            "OR message_json LIKE '%%video_gen_tool_result%%'"
            ") "
            "ORDER BY seq DESC LIMIT ?",
            (thread_id, limit),
        ).fetchall()
    return [str(row["message_json"]) for row in rows]


def _call_ids(raw: str) -> list[str]:
    try:
        wire = json.loads(raw)
    except (ValueError, TypeError):
        return []
    data = wire.get("data") if isinstance(wire, dict) else None
    if not isinstance(data, dict):
        data = wire if isinstance(wire, dict) else None
    if not isinstance(data, dict):
        return []
    inner = _object(data.get("content"))
    found: list[str] = []
    call_id = _usable(data.get("tool_call_id") or inner.get("tool_call_id"))
    name = str(data.get("name") or inner.get("tool") or inner.get("name") or "")
    kind = str(inner.get("type") or "")
    if call_id and (name in _NAMES or kind in _RESULT_TYPES):
        found.append(call_id)
    for call in data.get("tool_calls") or []:
        if not isinstance(call, dict):
            continue
        fn = call.get("function") if isinstance(call.get("function"), dict) else {}
        tool_name = str(call.get("name") or fn.get("name") or "")
        tool_id = _usable(call.get("id"))
        if tool_id and tool_name in _NAMES and tool_id not in found:
            found.append(tool_id)
    return found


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
