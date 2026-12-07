"""Set and clear the dashboard access-token cookie on the raw ASGI response.

``BaseHTTPMiddleware`` turns the route's JSON into a stream before an outer
middleware can read ``response.body``, so this layer watches the ASGI
messages themselves.
"""

from __future__ import annotations

import json
from http.cookies import SimpleCookie
from typing import Any
from urllib.parse import quote

from starlette.datastructures import MutableHeaders
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from octop.api.common.access_cookie import (
    ACCESS_TOKEN_COOKIE,
    delete_access_cookie,
    max_age_for_token,
    remember_login,
    set_access_cookie,
    wants_access_cookie,
)
from octop.api.deps import ACCESS_TOKEN_RESPONSE_HEADER

_INSTALL_ATTR = "_octop_access_cookie_installed"
_JSON_LIMIT = 65536


def install(app: Any) -> None:
    if getattr(app, _INSTALL_ATTR, False):
        return
    setattr(app, _INSTALL_ATTR, True)
    app.add_middleware(AccessCookieMiddleware)


class AccessCookieMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] not in ("http", "websocket"):
            await self.app(scope, receive, send)
            return
        # Present the portal cookie as the credential the original code already reads.
        scope = _promote_cookie(scope)
        if scope["type"] == "websocket":
            await self.app(scope, receive, send)
            return
        request = Request(scope)
        path = request.url.path
        if path != "/api/auth/logout" and not wants_access_cookie(request):
            await self.app(scope, receive, send)
            return

        state: dict[str, Any] = {"mode": "peek", "body": b"", "start": None}

        async def send_wrapper(message: Message) -> None:
            if message["type"] != "http.response.start" and state["mode"] == "pass":
                await send(message)
                return
            if message["type"] == "http.response.start":
                headers = MutableHeaders(raw=message["headers"])
                status = int(message["status"])
                if status == 401 and request.cookies.get(ACCESS_TOKEN_COOKIE):
                    _merge_set_cookie(headers, _deleted(request))
                if path == "/api/auth/logout" and status < 400:
                    _merge_set_cookie(headers, _deleted(request))
                    await send(message)
                    state["mode"] = "pass"
                    return
                renewed = headers.get(ACCESS_TOKEN_RESPONSE_HEADER)
                if isinstance(renewed, str) and renewed.count(".") == 2:
                    _merge_set_cookie(headers, _issued(request, renewed, None))
                    await send(message)
                    state["mode"] = "pass"
                    return
                content_type = headers.get("content-type", "")
                if "application/json" in content_type:
                    state["start"] = message
                    state["mode"] = "buffer"
                    return
                await send(message)
                state["mode"] = "pass"
                return
            if message["type"] != "http.response.body" or state["mode"] != "buffer":
                await send(message)
                return
            chunk = message.get("body", b"")
            if chunk:
                state["body"] += chunk
            more = bool(message.get("more_body", False))
            if more and len(state["body"]) <= _JSON_LIMIT:
                return
            start = state["start"]
            headers = MutableHeaders(raw=start["headers"])
            overflow = len(state["body"]) > _JSON_LIMIT
            if not overflow:
                token = _token_in(state["body"])
                if token is not None:
                    _merge_set_cookie(headers, _issued(request, token[0], token[1]))
            await send(start)
            await send(
                {
                    "type": "http.response.body",
                    "body": state["body"],
                    "more_body": overflow and more,
                }
            )
            state["mode"] = "pass"

        await self.app(scope, receive, send_wrapper)


def _promote_cookie(scope: Scope) -> Scope:
    """Copy ``octop_access_token`` into ``Authorization`` and, for websockets, ``?token=``.

    The original handlers keep reading those two places. This layer does not change them.
    """
    headers = list(scope.get("headers") or [])
    token = _cookie_from_headers(headers)
    if not token:
        return scope
    promoted = dict(scope)
    promoted["headers"] = headers
    if not _has_header(headers, b"authorization"):
        headers.append((b"authorization", b"Bearer " + token.encode("latin-1")))
    if scope["type"] == "websocket" and not _query_has(scope.get("query_string", b"") or b"", b"token"):
        extra = b"token=" + quote(token, safe="").encode("ascii")
        query = scope.get("query_string", b"") or b""
        promoted["query_string"] = extra if not query else query + b"&" + extra
    return promoted


def _cookie_from_headers(headers: list[tuple[bytes, bytes]]) -> str | None:
    jar = SimpleCookie()
    for key, value in headers:
        if key.lower() == b"cookie":
            jar.load(value.decode("latin-1"))
    morsel = jar.get(ACCESS_TOKEN_COOKIE)
    if morsel is None:
        return None
    token = morsel.value.strip()
    return token or None


def _has_header(headers: list[tuple[bytes, bytes]], name: bytes) -> bool:
    return any(key.lower() == name for key, _value in headers)


def _query_has(query: bytes, name: bytes) -> bool:
    return any(part.split(b"=", 1)[0] == name for part in query.split(b"&") if part)


def _issued(request: Request, token: str, expires_in: int | None) -> Response:
    response = Response()
    set_access_cookie(
        response,
        request,
        token,
        remember=remember_login(request),
        max_age=max_age_for_token(token, expires_in),
    )
    return response


def _deleted(request: Request) -> Response:
    response = Response()
    delete_access_cookie(response, request)
    return response


def _merge_set_cookie(headers: MutableHeaders, source: Response) -> None:
    for key, value in source.raw_headers:
        if key.lower() == b"set-cookie":
            headers.append("set-cookie", value.decode("latin-1"))


def _token_in(body: bytes) -> tuple[str, int | None] | None:
    if not body or len(body) > _JSON_LIMIT:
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
