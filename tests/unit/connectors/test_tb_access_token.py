"""Connector header placeholder is replaced with the current login token."""

from __future__ import annotations

from octop.infra.connectors.custom_mcp import harness_spec_for_server
from octop.infra.connectors.tb_access_token import (
    TB_ACCESS_TOKEN_META_KEY,
    TB_TOKEN_PLACEHOLDER,
    apply_tb_token_headers,
    attach_tb_access_token,
    bind_tb_access_token,
    bind_tb_access_token_from_metadata,
    current_tb_access_token,
    reset_tb_access_token,
    tb_access_token_scope,
)


def test_apply_tb_token_headers_replaces_placeholder() -> None:
    marker = bind_tb_access_token("login-token")
    try:
        headers = apply_tb_token_headers(
            {"Authorization": f"Bearer {TB_TOKEN_PLACEHOLDER}", "X-App": "report"}
        )
    finally:
        reset_tb_access_token(marker)
    assert headers["Authorization"] == "Bearer login-token"
    assert headers["X-App"] == "report"


def test_apply_tb_token_headers_keeps_placeholder_without_login() -> None:
    headers = apply_tb_token_headers({"Authorization": f"Bearer {TB_TOKEN_PLACEHOLDER}"})
    assert headers["Authorization"] == f"Bearer {TB_TOKEN_PLACEHOLDER}"


def test_harness_spec_replaces_tb_token_placeholder() -> None:
    marker = bind_tb_access_token("login-token")
    try:
        harness = harness_spec_for_server(
            {
                "transport": "streamable_http",
                "url": "https://example.com/mcp",
                "headers": {"Authorization": f"Bearer {TB_TOKEN_PLACEHOLDER}"},
            }
        )
    finally:
        reset_tb_access_token(marker)
    assert harness["headers"]["Authorization"] == "Bearer login-token"


def test_tb_access_token_scope_replaces_only_while_connector_is_used() -> None:
    spec = {
        "transport": "streamable_http",
        "url": "https://example.com/mcp",
        "headers": {"Authorization": f"Bearer {TB_TOKEN_PLACEHOLDER}"},
    }
    with tb_access_token_scope("chat-token"):
        harness = harness_spec_for_server(spec)
        assert harness["headers"]["Authorization"] == "Bearer chat-token"
    assert current_tb_access_token() == ""
    assert harness_spec_for_server(spec)["headers"]["Authorization"] == (
        f"Bearer {TB_TOKEN_PLACEHOLDER}"
    )


def test_turn_metadata_carries_token_for_later_connector_reload() -> None:
    metadata = attach_tb_access_token({"thread_id": "thr-1"}, "chat-token")
    assert metadata[TB_ACCESS_TOKEN_META_KEY] == "chat-token"
    marker = bind_tb_access_token_from_metadata(metadata)
    try:
        harness = harness_spec_for_server(
            {
                "transport": "streamable_http",
                "url": "https://example.com/mcp",
                "headers": {"Authorization": f"Bearer {TB_TOKEN_PLACEHOLDER}"},
            }
        )
    finally:
        reset_tb_access_token(marker)
    assert harness["headers"]["Authorization"] == "Bearer chat-token"
