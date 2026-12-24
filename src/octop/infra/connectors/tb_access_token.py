"""Replace ``{{TB_TOKEN}}`` in connector headers with the current login token.

The connector stores only the placeholder. The real TeacherBuddy access token
is filled in when the connector is actually used: probe, chat MCP load, or a
later turn reload.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar, Token
from typing import Any

TB_TOKEN_PLACEHOLDER = "{{TB_TOKEN}}"
TB_ACCESS_TOKEN_META_KEY = "octop_tb_access_token"

_CURRENT_TOKEN: ContextVar[str] = ContextVar("tb_access_token", default="")


def bind_tb_access_token(token: str | None) -> Token[str]:
    return _CURRENT_TOKEN.set((token or "").strip())


def reset_tb_access_token(marker: Token[str]) -> None:
    _CURRENT_TOKEN.reset(marker)


def current_tb_access_token() -> str:
    return _CURRENT_TOKEN.get()


@contextmanager
def tb_access_token_scope(token: str | None) -> Iterator[str]:
    """Bind *token* for the current connector call, then restore the previous value."""
    resolved = (token or "").strip() or current_tb_access_token()
    marker = bind_tb_access_token(resolved)
    try:
        yield resolved
    finally:
        reset_tb_access_token(marker)


def apply_tb_token_headers(headers: dict[str, Any] | None) -> dict[str, str]:
    """Return headers with ``{{TB_TOKEN}}`` replaced by the current login token."""
    source = {str(key): str(value) for key, value in dict(headers or {}).items()}
    token = current_tb_access_token()
    if not token:
        return source
    return {
        key: value.replace(TB_TOKEN_PLACEHOLDER, token) if TB_TOKEN_PLACEHOLDER in value else value
        for key, value in source.items()
    }


def attach_tb_access_token(
    metadata: dict[str, Any] | None,
    token: str | None = None,
) -> dict[str, Any]:
    """Copy the current login token onto turn metadata for later connector use."""
    out = dict(metadata or {})
    value = (token or "").strip() or current_tb_access_token()
    if value:
        out[TB_ACCESS_TOKEN_META_KEY] = value
    return out


def bind_tb_access_token_from_metadata(metadata: Any) -> Token[str]:
    """Bind the turn token when the processor starts using connectors."""
    token = ""
    if isinstance(metadata, dict):
        raw = metadata.get(TB_ACCESS_TOKEN_META_KEY)
        if isinstance(raw, str):
            token = raw.strip()
    if not token:
        token = current_tb_access_token()
    return bind_tb_access_token(token)
