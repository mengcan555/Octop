"""按对话回读尘明已经扣掉的积分。不扣分，不把积分写回本地。"""

from __future__ import annotations

import json
import os
from typing import Any

from octop.infra.chenming_billing.point_query import _post, _query_url

_PUBLIC_KEY_ENV = "TeacherBuddy_CHENMING_USAGE_DEDUCT_PUBLIC_KEY"
_URL_ENV = "TeacherBuddy_CHENMING_POINT_SPEND_URL"
_BATCH = 200


def spend_url() -> str:
    """地址用 TeacherBuddy_CHENMING_POINT_SPEND_URL。没配时才把积分查询地址换成 point-spend。"""
    explicit = os.environ.get(_URL_ENV, "").strip()
    if explicit.startswith(("https://", "http://")):
        return explicit
    query = _query_url()
    if query.endswith("/point-query"):
        return query[: -len("point-query")] + "point-spend"
    return query


def query_spend(
    user_id: int,
    username: str,
    usage_rows: list[tuple[int, int]],
    tool_call_ids: list[str],
) -> dict[str, Any]:
    """usage_rows 是 (usage_log.id, ts)。只带回已扣的积分。尘明一次收 200 个 id，这里分批查完。"""
    public_key = os.environ.get(_PUBLIC_KEY_ENV, "").strip()
    chats = [{"id": int(row_id), "ts": int(ts)} for row_id, ts in usage_rows]
    media_ids = _clean_ids(tool_call_ids)
    if not public_key:
        return _empty(query_failed=False)
    chat_batches = _chunks(chats, _BATCH) or [[]]
    media_batches = _chunks(media_ids, _BATCH) or [[]]
    steps = max(len(chat_batches), len(media_batches))
    chat_lines: list[dict[str, int]] = []
    media_lines: list[dict[str, Any]] = []
    for index in range(steps):
        batch_chats = chat_batches[index] if index < len(chat_batches) else []
        batch_media = media_batches[index] if index < len(media_batches) else []
        picked = _query_batch(user_id, username, public_key, batch_chats, batch_media)
        if picked is None:
            return _empty(query_failed=True)
        chat_lines.extend(picked["chats"])
        media_lines.extend(picked["media"])
    total = sum(row["points"] for row in chat_lines) + sum(row["points"] for row in media_lines)
    return {
        "chats": chat_lines,
        "media": media_lines,
        "total": total,
        "query_failed": False,
    }


def _query_batch(
    user_id: int,
    username: str,
    public_key: str,
    chats: list[dict[str, int]],
    media_ids: list[str],
) -> dict[str, Any] | None:
    plain = json.dumps(
        {
            "userId": int(user_id),
            "username": username,
            "usageLogIds": [row["id"] for row in chats],
            "toolCallIds": media_ids,
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    try:
        from octop.infra.chenming_billing.cipher import encrypt_for_chenming

        cipher = encrypt_for_chenming(plain, public_key)
        payload = _post(spend_url(), cipher)
    except Exception:
        return None
    return _picked(payload, chats, media_ids)


def _picked(payload: dict[str, Any], chats: list[dict[str, int]], media_ids: list[str]) -> dict[str, Any]:
    data = payload.get("data") if payload.get("code") in (None, 200) else None
    raw_lines = data.get("lines") if isinstance(data, dict) else None
    by_id: dict[str, dict[str, Any]] = {}
    if isinstance(raw_lines, list):
        for item in raw_lines:
            if not isinstance(item, dict) or item.get("deducted") is not True:
                continue
            points = item.get("points")
            if isinstance(points, bool) or not isinstance(points, int) or points < 0:
                continue
            kind = str(item.get("kind") or "")
            line_id = str(item.get("id") or "")
            if line_id and kind in {"chat", "image", "video"}:
                by_id[f"{kind}:{line_id}"] = {"points": points, "kind": kind}
    chat_lines: list[dict[str, int]] = []
    for row in chats:
        hit = by_id.get(f"chat:{row['id']}")
        if hit:
            chat_lines.append({"id": row["id"], "ts": row["ts"], "points": hit["points"]})
    media_lines: list[dict[str, Any]] = []
    allowed = set(media_ids)
    for key, hit in by_id.items():
        if hit["kind"] == "chat":
            continue
        line_id = key.split(":", 1)[1]
        if line_id not in allowed:
            continue
        media_lines.append({"id": line_id, "kind": hit["kind"], "points": hit["points"]})
    total = sum(row["points"] for row in chat_lines) + sum(row["points"] for row in media_lines)
    return {
        "chats": chat_lines,
        "media": media_lines,
        "total": total,
        "query_failed": False,
    }


def _clean_ids(tool_call_ids: list[str]) -> list[str]:
    found: list[str] = []
    seen: set[str] = set()
    for raw in tool_call_ids:
        text = str(raw or "").strip()
        if not text or text in seen or len(text) > 128:
            continue
        seen.add(text)
        found.append(text)
    return found


def _chunks(items: list[Any], size: int) -> list[list[Any]]:
    return [items[start : start + size] for start in range(0, len(items), size)]


def _empty(*, query_failed: bool) -> dict[str, Any]:
    return {"chats": [], "media": [], "total": 0, "query_failed": query_failed}
