"""usage_log 插入成功后通知尘明扣费。失败不抛回聊天。"""

from __future__ import annotations

import json
import logging
import os
import urllib.error
import urllib.request
from typing import Any

from octop.infra.chenming_billing.cipher import encrypt_for_chenming
from octop.infra.db.repos._base import now_ts

logger = logging.getLogger(__name__)

_URL_ENV = "TeacherBuddy_CHENMING_USAGE_DEDUCT_URL"
_PUBLIC_KEY_ENV = "TeacherBuddy_CHENMING_USAGE_DEDUCT_PUBLIC_KEY"
_TIMEOUT_S = 10

_CREATE_PENDING = """
CREATE TABLE IF NOT EXISTS chenming_usage_deduct_pending (
  usage_log_id INTEGER PRIMARY KEY,
  status TEXT NOT NULL DEFAULT 'pending',
  created_at INTEGER NOT NULL
)
"""


def request_usage_deduct(usage_repo: Any, usage_log_id: int) -> None:
    """待扣先落库，再 POST 密文。地址或公钥空着时什么都不做。"""
    from octop.infra.chenming_billing.media import flush_failed_media

    flush_failed_media()
    try:
        _deduct_one(usage_repo, int(usage_log_id))
    except Exception:
        logger.exception("chenming usage deduct failed usage_log_id=%s", usage_log_id)


def retry_pending_usage_deducts(usage_repo: Any) -> None:
    """再调仍未扣的 usage_log.id。这次没有挂到定时入口。"""
    url, public_key = _settings()
    if not url or not public_key:
        return
    db = getattr(usage_repo, "_db", None)
    if db is None:
        return
    try:
        with db.connect() as conn:
            _ensure_pending(conn)
            rows = conn.execute(
                "SELECT usage_log_id FROM chenming_usage_deduct_pending WHERE status = 'pending'"
            ).fetchall()
        for row in rows:
            request_usage_deduct(usage_repo, int(row["usage_log_id"]))
    except Exception:
        logger.exception("chenming usage deduct retry failed")


def _deduct_one(usage_repo: Any, usage_log_id: int) -> None:
    url, public_key = _settings()
    if not url or not public_key or usage_log_id <= 0:
        return
    db = getattr(usage_repo, "_db", None)
    if db is None:
        logger.warning("chenming usage deduct skipped, usage repo has no database")
        return
    with db.connect() as conn:
        _ensure_pending(conn)
        conn.execute(
            """
            INSERT INTO chenming_usage_deduct_pending (usage_log_id, status, created_at)
            VALUES (?, 'pending', ?)
            ON CONFLICT(usage_log_id) DO NOTHING
            """,
            (usage_log_id, now_ts()),
        )
        status = conn.execute(
            "SELECT status FROM chenming_usage_deduct_pending WHERE usage_log_id = ?",
            (usage_log_id,),
        ).fetchone()
        if status is not None and str(status["status"]) == "done":
            return
        usage = _load_usage(conn, usage_log_id)
    if usage is None:
        logger.warning("chenming usage deduct missing usage_log id=%s", usage_log_id)
        return
    cipher = encrypt_for_chenming(_payload(usage), public_key)
    if _post(url, cipher):
        with db.connect() as conn:
            conn.execute(
                "UPDATE chenming_usage_deduct_pending SET status = 'done' WHERE usage_log_id = ?",
                (usage_log_id,),
            )


def _settings() -> tuple[str, str]:
    return os.environ.get(_URL_ENV, "").strip(), os.environ.get(_PUBLIC_KEY_ENV, "").strip()


def _ensure_pending(conn: Any) -> None:
    conn.execute(_CREATE_PENDING)


def _load_usage(conn: Any, usage_log_id: int) -> dict[str, Any] | None:
    row = conn.execute(
        """
        SELECT id, ts, user_id, model, source, username,
               uncached_input_tokens, cache_read_tokens, cache_write_tokens,
               output_tokens, reasoning_tokens
        FROM usage_log
        WHERE id = ?
        """,
        (usage_log_id,),
    ).fetchone()
    if row is None:
        return None
    username = str(row["username"] or "")
    if not username:
        username = _login_name(conn, int(row["user_id"]))
    return {
        "usageLogId": int(row["id"]),
        "username": username,
        "userId": int(row["user_id"]),
        "model": str(row["model"] or ""),
        "ts": int(row["ts"]),
        "source": str(row["source"] or ""),
        "uncachedInputTokens": int(row["uncached_input_tokens"] or 0),
        "cacheReadTokens": int(row["cache_read_tokens"] or 0),
        "cacheWriteTokens": int(row["cache_write_tokens"] or 0),
        "outputTokens": int(row["output_tokens"] or 0),
        "reasoningTokens": int(row["reasoning_tokens"] or 0),
    }


def _login_name(conn: Any, user_id: int) -> str:
    try:
        found = conn.execute("SELECT username FROM users WHERE id = ?", (user_id,)).fetchone()
    except Exception:
        return ""
    if found is None:
        return ""
    return str(found["username"] or "")


def _payload(usage: dict[str, Any]) -> str:
    return json.dumps(usage, ensure_ascii=False, separators=(",", ":"))


def post_cipher_payload(payload: str) -> bool:
    """把一段 JSON 加密后 POST。地址或公钥空着、加密失败、HTTP 非 2xx 都返回 False。"""
    url, public_key = _settings()
    if not url or not public_key:
        return False
    try:
        cipher = encrypt_for_chenming(payload, public_key)
    except Exception:
        logger.exception("chenming usage cipher failed")
        return False
    return _post(url, cipher)


def _post(url: str, cipher: str) -> bool:
    body = json.dumps({"cipher": cipher}).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=_TIMEOUT_S) as response:
            return 200 <= int(response.status) < 300
    except urllib.error.HTTPError:
        return False
