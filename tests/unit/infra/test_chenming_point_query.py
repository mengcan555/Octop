"""尘明积分查询：明文加密后只提交 cipher。"""

from __future__ import annotations

import base64
import json
from typing import Any

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from octop.infra.chenming_billing import point_query


def _public_b64(private: rsa.RSAPrivateKey) -> str:
    der = private.public_key().public_bytes(
        serialization.Encoding.DER,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return base64.b64encode(der).decode("ascii")


def test_query_points_posts_encrypted_user(monkeypatch: Any) -> None:
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    captured: dict[str, Any] = {}

    class _Response:
        def __enter__(self) -> "_Response":
            return self

        def __exit__(self, *_exc: object) -> None:
            return None

        def read(self) -> bytes:
            body = {
                "code": 200,
                "data": {
                    "quota": {"canContinue": False, "message": "积分不足", "remainCount": 0},
                    "memberValidity": {"canContinue": True, "message": None},
                },
            }
            return json.dumps(body).encode("utf-8")

    def _urlopen(request: Any, timeout: int = 0) -> _Response:
        captured["url"] = request.full_url
        captured["body"] = json.loads(request.data.decode("utf-8"))
        captured["timeout"] = timeout
        return _Response()

    monkeypatch.setenv("TeacherBuddy_CHENMING_USAGE_DEDUCT_PUBLIC_KEY", _public_b64(private))
    monkeypatch.setenv("TeacherBuddy_CHENMING_POINT_QUERY_URL", "https://points.example/query")
    monkeypatch.setattr(point_query.urllib.request, "urlopen", _urlopen)

    result = point_query.query_points(18, "chenglin", 0)

    cipher = base64.b64decode(captured["body"]["cipher"])
    plain = private.decrypt(cipher, padding.PKCS1v15())
    assert json.loads(plain) == {"userId": 18, "username": "chenglin", "requireCount": 0}
    assert captured["url"] == "https://points.example/query"
    assert result["allow"] is False
    assert result["message"] == "积分不足"
    assert result["remain_count"] == 0


def test_query_points_posts_full_dev_url_by_default(monkeypatch: Any) -> None:
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    captured: dict[str, Any] = {}

    class _Response:
        def __enter__(self) -> "_Response":
            return self

        def __exit__(self, *_exc: object) -> None:
            return None

        def read(self) -> bytes:
            return b'{"code":200,"data":{"quota":{"canContinue":true,"remainCount":3},"memberValidity":{"canContinue":true}}}'

    def _urlopen(request: Any, timeout: int = 0) -> _Response:
        captured["url"] = request.full_url
        return _Response()

    monkeypatch.setenv("TeacherBuddy_CHENMING_USAGE_DEDUCT_PUBLIC_KEY", _public_b64(private))
    monkeypatch.delenv("TeacherBuddy_CHENMING_POINT_QUERY_URL", raising=False)
    monkeypatch.delenv("TeacherBuddyEnv", raising=False)
    monkeypatch.setattr(point_query.urllib.request, "urlopen", _urlopen)

    point_query.query_points(1, "a")

    assert (
        captured["url"]
        == "https://teacher-dev.chenmingedu.com/serverapi/businessService/priceProvider/point-query"
    )


def test_query_points_ignores_a_path_only_url(monkeypatch: Any) -> None:
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    captured: dict[str, Any] = {}

    class _Response:
        def __enter__(self) -> "_Response":
            return self

        def __exit__(self, *_exc: object) -> None:
            return None

        def read(self) -> bytes:
            return b'{"code":200,"data":{"quota":{"canContinue":true,"remainCount":1},"memberValidity":{"canContinue":true}}}'

    def _urlopen(request: Any, timeout: int = 0) -> _Response:
        captured["url"] = request.full_url
        return _Response()

    monkeypatch.setenv("TeacherBuddy_CHENMING_USAGE_DEDUCT_PUBLIC_KEY", _public_b64(private))
    monkeypatch.setenv("TeacherBuddy_CHENMING_POINT_QUERY_URL", "/chenming/point-query")
    monkeypatch.delenv("TeacherBuddyEnv", raising=False)
    monkeypatch.setattr(point_query.urllib.request, "urlopen", _urlopen)

    point_query.query_points(1, "a")

    assert captured["url"].startswith("https://teacher-dev.chenmingedu.com/serverapi/")


def test_query_points_allows_only_when_quota_can_continue_with_balance(monkeypatch: Any) -> None:
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    class _Response:
        def __enter__(self) -> "_Response":
            return self

        def __exit__(self, *_exc: object) -> None:
            return None

        def read(self) -> bytes:
            return b'{"code":200,"data":{"quota":{"canContinue":true,"remainCount":2},"memberValidity":{"canContinue":true}}}'

    monkeypatch.setenv("TeacherBuddy_CHENMING_USAGE_DEDUCT_PUBLIC_KEY", _public_b64(private))
    monkeypatch.setenv("TeacherBuddy_CHENMING_POINT_QUERY_URL", "https://points.example/query")
    monkeypatch.setattr(point_query.urllib.request, "urlopen", lambda *_a, **_k: _Response())

    result = point_query.query_points(1, "a")
    assert result["allow"] is True
    assert result["remain_count"] == 2


def test_query_points_blocks_when_member_has_no_rights(monkeypatch: Any) -> None:
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    class _Response:
        def __enter__(self) -> "_Response":
            return self

        def __exit__(self, *_exc: object) -> None:
            return None

        def read(self) -> bytes:
            return (
                b'{"code":200,"data":{"quota":{"canContinue":true,"remainCount":9},'
                b'"memberValidity":{"canContinue":false,"message":null}}}'
            )

    monkeypatch.setenv("TeacherBuddy_CHENMING_USAGE_DEDUCT_PUBLIC_KEY", _public_b64(private))
    monkeypatch.setenv("TeacherBuddy_CHENMING_POINT_QUERY_URL", "https://points.example/query")
    monkeypatch.setattr(point_query.urllib.request, "urlopen", lambda *_a, **_k: _Response())

    result = point_query.query_points(1, "a")
    assert result["allow"] is False
    assert result["remain_count"] is None
    assert result["message"] == "权益不足"


def test_query_points_blocks_when_public_key_missing(monkeypatch: Any) -> None:
    monkeypatch.delenv("TeacherBuddy_CHENMING_USAGE_DEDUCT_PUBLIC_KEY", raising=False)
    result = point_query.query_points(1, "a")
    assert result["configured"] is False
    assert result["allow"] is False
    assert result["message"] == "积分不足"
