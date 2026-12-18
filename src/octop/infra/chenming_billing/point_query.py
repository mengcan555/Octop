"""发送前向尘明查询积分。只查询，不扣分。"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any

from octop.infra.chenming_billing.cipher import encrypt_for_chenming

_PUBLIC_KEY_ENV = "TeacherBuddy_CHENMING_USAGE_DEDUCT_PUBLIC_KEY"
_URL_ENV = "TeacherBuddy_CHENMING_POINT_QUERY_URL"
_DEV_URL = (
    "https://teacher-dev.chenmingedu.com/serverapi/businessService/priceProvider/point-query"
)
_PROD_URL = "https://teacher.chenmingedu.com/serverapi/businessService/priceProvider/point-query"
_TIMEOUT_S = 10


def query_points(user_id: int, username: str, require_count: int = 0) -> dict[str, Any]:
    """用当前用户查尘明积分。没有权益直接拒绝；有权益后再看积分余额。"""
    public_key = os.environ.get(_PUBLIC_KEY_ENV, "").strip()
    if not public_key:
        return _result(configured=False, allow=False, message="积分不足")
    plain = json.dumps(
        {
            "userId": int(user_id),
            "username": username,
            "requireCount": int(require_count),
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    try:
        cipher = encrypt_for_chenming(plain, public_key)
        payload = _post(_query_url(), cipher)
    except Exception:
        return _result(configured=True, allow=False, query_failed=True, message="积分不足")
    return _decide(payload)


def _query_url() -> str:
    """尘明查询地址必须是完整的 http(s) URL，不能只用 /point-query 这种路径。"""
    explicit = os.environ.get(_URL_ENV, "").strip()
    if explicit.startswith(("https://", "http://")):
        return explicit
    runtime = os.environ.get("TeacherBuddyEnv", "").strip().lower()
    if runtime in {"prd", "prod", "production"}:
        return _PROD_URL
    return _DEV_URL


def _post(url: str, cipher: str) -> dict[str, Any]:
    body = json.dumps({"cipher": cipher}).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=_TIMEOUT_S) as response:
            raw = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(detail or exc.reason) from exc
    parsed = json.loads(raw)
    if not isinstance(parsed, dict):
        raise RuntimeError("point query response is not an object")
    return parsed


def _decide(payload: dict[str, Any]) -> dict[str, Any]:
    """先看权益。memberValidity.canContinue 不是 true 就直接拒绝；通过后再看积分。"""
    if payload.get("code") not in (None, 200):
        return _result(configured=True, allow=False, query_failed=True, message="积分不足")
    data = payload.get("data")
    data = data if isinstance(data, dict) else {}
    member = data.get("memberValidity")
    member = member if isinstance(member, dict) else {}
    if member.get("canContinue") is not True:
        return _result(configured=True, allow=False, message="权益不足")
    quota = data.get("quota")
    quota = quota if isinstance(quota, dict) else {}
    remain = quota.get("remainCount")
    remain_count = remain if isinstance(remain, int) and not isinstance(remain, bool) else None
    if quota.get("canContinue") is True and remain_count is not None and remain_count > 0:
        return _result(configured=True, allow=True, remain_count=remain_count)
    return _result(
        configured=True,
        allow=False,
        remain_count=remain_count,
        message="积分不足",
    )


def _result(
    *,
    configured: bool,
    allow: bool,
    remain_count: int | None = None,
    message: str | None = None,
    query_failed: bool = False,
) -> dict[str, Any]:
    return {
        "configured": configured,
        "allow": allow,
        "remain_count": remain_count,
        "message": message,
        "query_failed": query_failed,
    }
