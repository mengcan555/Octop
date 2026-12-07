"""Browser session cookie for the dashboard access JWT.

The dashboard no longer keeps the access token in ``sessionStorage`` or
``localStorage``. The API sets an HttpOnly cookie, and later requests
(including WebSocket handshakes and EventSource) send it themselves.
"""

from __future__ import annotations

import base64
import json
import time
from typing import Any

from fastapi import Request, WebSocket
from fastapi.responses import Response

from octop.api.common.sso_cookie import request_is_https

ACCESS_TOKEN_COOKIE = "octop_access_token"
REMEMBER_COOKIE = "octop_remember"
USE_COOKIE_HEADER = "x-octop-use-cookie"
REMEMBER_HEADER = "x-octop-remember"
_COOKIE_PATH = "/"


def read_access_cookie(source: Request | WebSocket | Any) -> str | None:
    cookies = getattr(source, "cookies", None)
    if cookies is None:
        return None
    raw = cookies.get(ACCESS_TOKEN_COOKIE)
    if isinstance(raw, str) and raw.strip():
        return raw.strip()
    return None


def access_token_from_ws(websocket: WebSocket, query_token: str | None) -> str | None:
    """Query token wins so non-browser clients can still pass ``?token=``."""
    if query_token and query_token.strip():
        return query_token.strip()
    return read_access_cookie(websocket)


def wants_access_cookie(request: Request) -> bool:
    """Stamp a cookie only when the dashboard asked, or when renewing one."""
    if request.headers.get(USE_COOKIE_HEADER) == "1":
        return True
    return read_access_cookie(request) is not None


def remember_login(request: Request) -> bool:
    """Persistent cookie unless this request, or an earlier one, opted out."""
    header = request.headers.get(REMEMBER_HEADER)
    if header == "0":
        return False
    if header == "1":
        return True
    return request.cookies.get(REMEMBER_COOKIE) != "0"


def set_access_cookie(
    response: Response,
    request: Request,
    token: str,
    *,
    remember: bool,
    max_age: int,
) -> None:
    secure = request_is_https(request)
    response.set_cookie(
        ACCESS_TOKEN_COOKIE,
        token,
        max_age=max_age if remember else None,
        path=_COOKIE_PATH,
        httponly=True,
        secure=secure,
        samesite="lax",
    )
    response.set_cookie(
        REMEMBER_COOKIE,
        "1" if remember else "0",
        max_age=max_age if remember else None,
        path=_COOKIE_PATH,
        httponly=False,
        secure=secure,
        samesite="lax",
    )


def delete_access_cookie(response: Response, request: Request) -> None:
    secure = request_is_https(request)
    response.delete_cookie(
        ACCESS_TOKEN_COOKIE,
        path=_COOKIE_PATH,
        secure=secure,
        httponly=True,
        samesite="lax",
    )
    response.delete_cookie(
        REMEMBER_COOKIE,
        path=_COOKIE_PATH,
        secure=secure,
        httponly=False,
        samesite="lax",
    )


def max_age_for_token(token: str, expires_in: int | None) -> int:
    if isinstance(expires_in, int) and expires_in > 0:
        return expires_in
    exp = _jwt_exp(token)
    if exp is None:
        return 86400
    return max(1, exp - int(time.time()))


def access_token_from_json_body(response: Response) -> tuple[str, int | None] | None:
    content_type = response.headers.get("content-type", "")
    if "application/json" not in content_type:
        return None
    body = getattr(response, "body", b"") or b""
    if not isinstance(body, (bytes, bytearray)) or len(body) > 65536:
        return None
    try:
        payload = json.loads(body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None
    if not isinstance(payload, dict):
        return None
    token = payload.get("access_token")
    if not isinstance(token, str) or token.count(".") != 2:
        return None
    expires_in = payload.get("expires_in")
    ttl = expires_in if isinstance(expires_in, int) else None
    return token, ttl


def _jwt_exp(token: str) -> int | None:
    parts = token.split(".")
    if len(parts) < 2:
        return None
    try:
        padded = parts[1] + "=" * (-len(parts[1]) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")))
    except (json.JSONDecodeError, ValueError, UnicodeDecodeError):
        return None
    exp = payload.get("exp") if isinstance(payload, dict) else None
    return int(exp) if isinstance(exp, int) else None
