"""生图、生视频成功后另发一笔扣费。不写 usage_log，不算价。"""

from __future__ import annotations

import json
import logging
import re
import threading
import time
from contextvars import ContextVar
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

_BILLING_USER: ContextVar[int] = ContextVar("chenming_media_billing_user", default=0)
_BILLING_AGENT: ContextVar[str] = ContextVar("chenming_media_billing_agent", default="")
_AGENT_NAMES: dict[str, str] = {}
_LOCK = threading.Lock()
_ARGS: dict[str, str] = {}
_NAMES: dict[str, str] = {}
_CALL_INDEX: dict[str, str] = {}
_LAST_CALL = ""
_PENDING: list[Any] = []
_SENT: set[str] = set()
_FAILED: list[str] = []
_SENT_LIMIT = 10000
_PENDING_LIMIT = 200
_REPLAY_INTERVAL = 300
_REPLAY_LOOKBACK = 48 * 3600
_REPLAY_AT = 0.0

_IMAGE = "generate_image"
_VIDEO = "generate_video"
_RESOLUTIONS = {"480p", "720p", "1080p", "4k"}
_VIDEO_DEFAULT_SECONDS = 5
_VIDEO_DEFAULT_RESOLUTION = "720p"
_TASK_ID = re.compile(r"^cgt-[A-Za-z0-9-]{8,80}$")
_TOKEN_FILL_LIMIT = 40


def remember_billing_user(user_id: Any, agent_id: Any = None) -> None:
    """这一轮对话的 TeacherBuddy users.id，以及正在跑的专家。后面的工具结果凭它扣费。"""
    try:
        uid = int(user_id)
    except (TypeError, ValueError):
        uid = 0
    if uid > 0:
        _BILLING_USER.set(uid)
        _flush_pending(uid)
    expert = str(agent_id).strip() if agent_id is not None else ""
    if expert and expert != "None":
        _BILLING_AGENT.set(expert)
    elif agent_id is not None:
        _BILLING_AGENT.set("")


def observe_media_chunk(chunk: Any) -> None:
    """从本轮工具调用里取出成功的生图、生视频。历史回放没有对应的 tool_call_chunk，不送。"""
    if not isinstance(chunk, dict):
        return
    kind = chunk.get("type")
    if kind == "tool_call_chunk":
        _note_call(chunk)
        return
    if kind != "tool_result":
        return
    user_id = _BILLING_USER.get()
    for message in _messages(chunk):
        if user_id <= 0:
            _stash(message)
            continue
        _bill_message(message, user_id)


def flush_failed_media() -> None:
    """上一笔 POST 失败的，借 token 扣费的时机再送一次。并补最近对话里没送到的生成。"""
    _load_failed()
    with _LOCK:
        pending = list(_FAILED)
        _FAILED.clear()
    kept: list[str] = []
    for payload in pending:
        if not _post_payload(payload):
            kept.append(payload)
    if kept:
        with _LOCK:
            _FAILED.extend(kept)
    _store_failed()
    _replay_recent()
    _backfill_agents()


def _note_call(chunk: dict[str, Any]) -> None:
    """后段参数经常没有 id。按 index 接回同一调用，参考图才进 referenceKind。"""
    global _LAST_CALL
    raw = chunk.get("id")
    if not isinstance(raw, str) or not raw.strip():
        raw = chunk.get("tool_call_id")
    index = chunk.get("index")
    index_key = "" if index is None else str(index)
    call_id = raw.strip() if isinstance(raw, str) and raw.strip() else ""
    if call_id and index_key:
        _CALL_INDEX[index_key] = call_id
    elif not call_id and index_key:
        call_id = _CALL_INDEX.get(index_key, "")
    if not call_id:
        call_id = _LAST_CALL
    if not call_id:
        return
    _LAST_CALL = call_id
    name = chunk.get("name")
    if isinstance(name, str) and name.strip():
        _NAMES[call_id] = name.strip()
    args = chunk.get("args")
    if isinstance(args, dict):
        _ARGS[call_id] = json.dumps(args, ensure_ascii=False)
        return
    if isinstance(args, str) and args:
        _ARGS[call_id] = _ARGS.get(call_id, "") + args
        return
    _ARGS.setdefault(call_id, "")


def _bill_message(message: Any, user_id: int) -> None:
    call_id = _call_id(message)
    if not call_id or call_id not in _ARGS:
        return
    name = _message_name(message) or _NAMES.get(call_id, "")
    payload = _media_payload(
        call_id=call_id,
        name=name,
        content=_content(message),
        args_text=_ARGS.get(call_id, ""),
        user_id=user_id,
    )
    _ARGS.pop(call_id, None)
    _NAMES.pop(call_id, None)
    if payload is None:
        return
    with _LOCK:
        if call_id in _SENT:
            return
        if len(_SENT) >= _SENT_LIMIT:
            _SENT.clear()
        _SENT.add(call_id)
    threading.Thread(target=_send, args=(call_id, payload), daemon=True).start()


def _send(call_id: str, payload: str) -> None:
    if _post_payload(payload):
        _store_failed()
        return
    with _LOCK:
        _SENT.discard(call_id)
        _FAILED.append(payload)
    _store_failed()
    logger.warning("chenming media deduct kept for retry tool_call_id=%s", call_id)


def _post_payload(payload: str) -> bool:
    from octop.infra.chenming_billing.deduct import post_cipher_payload

    try:
        return post_cipher_payload(payload)
    except Exception:
        logger.exception("chenming media deduct failed")
        return False


def _media_payload(
    *,
    call_id: str,
    name: str,
    content: Any,
    args_text: str,
    user_id: int,
    agent_id: str = "",
) -> str | None:
    envelope = _envelope(content)
    if envelope is None:
        return None
    result_type = str(envelope.get("type") or "")
    if result_type == "image_gen_tool_result":
        kind = _IMAGE
        count = _path_count(envelope.get("images"))
        seconds = 0
    elif result_type == "video_gen_tool_result":
        kind = _VIDEO
        count = 0
        seconds = _duration(args_text)
    else:
        return None
    if name and name not in {_IMAGE, _VIDEO}:
        return None
    if str(envelope.get("provider") or "") != "volcengine":
        return None
    if envelope.get("is_error") is True:
        return None
    status = str(envelope.get("status") or "").lower()
    if status in {"failed", "error", "cancelled"}:
        return None
    if kind == _IMAGE and count <= 0:
        return None
    if kind == _VIDEO and seconds <= 0:
        return None
    model = str(envelope.get("model") or "").strip()
    if not model:
        return None
    expert = agent_id.strip() if isinstance(agent_id, str) else ""
    if not expert:
        expert = _BILLING_AGENT.get()
    body = {
        "toolCallId": call_id,
        "userId": user_id,
        "username": "",
        "agentId": expert,
        "agentName": _agent_name(expert),
        "provider": "volcengine",
        "model": model,
        "imageCount": count,
        "videoSeconds": seconds,
        "videoTokens": _video_tokens(envelope) if kind == _VIDEO else 0,
        "resolution": _resolution(args_text, kind),
        "outputSize": _output_size(args_text, kind),
        "referenceKind": _reference_kind(args_text, kind),
        "hasReference": _reference_kind(args_text, kind) != "none",
        "ts": int(time.time()),
        "source": kind,
    }
    return json.dumps(body, ensure_ascii=False, separators=(",", ":"))


def _reference_kind(args_text: str, kind: str) -> str:
    args = _args(args_text)
    if kind == _VIDEO and _video_reference(args):
        return "video"
    if _image_reference(args):
        return "image"
    return "none"


def _image_reference(args: dict[str, Any]) -> bool:
    return _present(args.get("reference_images")) or _present(args.get("first_frame")) or _present(
        args.get("last_frame")
    )


def _video_reference(args: dict[str, Any]) -> bool:
    return (
        _present(args.get("reference_videos"))
        or _present(args.get("reference_video"))
        or _present(args.get("video"))
    )


def _present(value: Any) -> bool:
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, list):
        return any(_present(item) for item in value)
    return bool(value)


def _output_size(args_text: str, kind: str) -> str:
    if kind != _IMAGE:
        return ""
    raw = _args(args_text).get("size")
    if not isinstance(raw, str):
        return ""
    text = raw.strip().lower().replace(" ", "")
    if text in {"large", "2k", "4k", "uhd"}:
        return "large"
    numbers = [int(piece) for piece in _digits(text)]
    if numbers and max(numbers) >= 2048:
        return "large"
    return ""


def _digits(text: str) -> list[str]:
    found: list[str] = []
    current = ""
    for char in text:
        if char.isdigit():
            current += char
            continue
        if current:
            found.append(current)
            current = ""
    if current:
        found.append(current)
    return found


def _video_tokens(envelope: dict[str, Any]) -> int:
    """价目按 token 卖视频时用输出 token。成功包没带这个数时，用火山任务号再查一次。查不到就送 0，不按画面估算。"""
    found = _tokens_in(envelope.get("usage"), envelope)
    execution = envelope.get("execution")
    if isinstance(execution, dict):
        found = found or _tokens_in(execution.get("usage"), execution)
    if found > 0:
        return found
    if not isinstance(execution, dict):
        return 0
    if str(envelope.get("provider") or execution.get("provider") or "") != "volcengine":
        return 0
    task_id = str(execution.get("provider_task_id") or "").strip()
    if _TASK_ID.fullmatch(task_id) is None:
        return 0
    return _ark_task_tokens(task_id, str(execution.get("provider_instance") or "").strip())


def _tokens_in(*sources: Any) -> int:
    for source in sources:
        if not isinstance(source, dict):
            continue
        for key in ("completion_tokens", "output_tokens", "total_tokens"):
            parsed = _positive_int(source.get(key))
            if parsed > 0:
                return parsed
    return 0


def _ark_task_tokens(task_id: str, instance: str) -> int:
    key, base = _volc_credential(instance)
    if not key or not base:
        return 0
    url = base.rstrip("/") + "/contents/generations/tasks/" + task_id
    try:
        import httpx

        response = httpx.get(
            url,
            headers={"Authorization": "Bearer " + key},
            timeout=10,
            follow_redirects=False,
        )
        if response.status_code != 200:
            logger.warning("chenming media video token lookup HTTP %s task_id=%s", response.status_code, task_id)
            return 0
        payload = response.json()
    except Exception:
        logger.exception("chenming media video token lookup failed task_id=%s", task_id)
        return 0
    usage = payload.get("usage") if isinstance(payload, dict) else None
    return _tokens_in(usage)


def _positive_int(raw: Any) -> int:
    try:
        value = int(raw)
    except (TypeError, ValueError):
        try:
            value = int(float(raw))
        except (TypeError, ValueError):
            return 0
    return value if value > 0 else 0


def _resolution(args_text: str, kind: str) -> str:
    raw = _args(args_text).get("resolution")
    text = raw.strip() if isinstance(raw, str) else ""
    if text in _RESOLUTIONS:
        return text
    if kind == _VIDEO and text == "":
        return _VIDEO_DEFAULT_RESOLUTION
    return ""


def _duration(args_text: str) -> int:
    raw = _args(args_text).get("duration")
    if raw is None or raw == "":
        return _VIDEO_DEFAULT_SECONDS
    try:
        seconds = int(raw)
    except (TypeError, ValueError):
        try:
            seconds = int(float(raw))
        except (TypeError, ValueError):
            return _VIDEO_DEFAULT_SECONDS
    if seconds <= 0:
        return _VIDEO_DEFAULT_SECONDS
    return seconds


def _path_count(rows: Any) -> int:
    if not isinstance(rows, list):
        return 0
    count = 0
    for row in rows:
        if isinstance(row, dict):
            path = row.get("path")
            if isinstance(path, str) and path.strip():
                count += 1
    return count


def _args(args_text: str) -> dict[str, Any]:
    try:
        parsed = json.loads(args_text) if args_text else {}
    except (ValueError, TypeError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _envelope(content: Any) -> dict[str, Any] | None:
    if isinstance(content, dict):
        return content if "type" in content else None
    if isinstance(content, list):
        for item in content:
            found = _envelope(item)
            if found is not None and str(found.get("type") or "").endswith("_gen_tool_result"):
                return found
        return None
    if not isinstance(content, str):
        return None
    text = content.strip()
    if not text or text[0] not in "{[":
        return None
    try:
        parsed = json.loads(text)
    except (ValueError, TypeError):
        return None
    return _envelope(parsed)


def _messages(chunk: dict[str, Any]) -> list[Any]:
    messages = chunk.get("messages")
    if isinstance(messages, list):
        return messages
    return [chunk]


def _call_id(message: Any) -> str:
    raw = message.get("tool_call_id") if isinstance(message, dict) else getattr(message, "tool_call_id", None)
    if isinstance(raw, str) and raw.strip():
        return raw.strip()
    return ""


def _message_name(message: Any) -> str:
    raw = message.get("name") if isinstance(message, dict) else getattr(message, "name", None)
    if isinstance(raw, str) and raw.strip():
        return raw.strip()
    return ""


def _content(message: Any) -> Any:
    if isinstance(message, dict):
        return message.get("content")
    return getattr(message, "content", None)


def _stash(message: Any) -> None:
    call_id = _call_id(message)
    if not call_id or call_id not in _ARGS:
        return
    with _LOCK:
        if len(_PENDING) >= _PENDING_LIMIT:
            del _PENDING[0]
        _PENDING.append(message)


def _flush_pending(user_id: int) -> None:
    with _LOCK:
        pending = list(_PENDING)
        _PENDING.clear()
    for message in pending:
        _bill_message(message, user_id)


def _home() -> Path:
    from octop.infra.utils.paths import PathLayout

    return PathLayout.from_env().root


def _failed_path() -> Path:
    return _home() / "chenming_media_failed.jsonl"


def _mark_path() -> Path:
    return _home() / "chenming_media_replay.json"


def _load_failed() -> None:
    path = _failed_path()
    if not path.is_file():
        return
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        logger.exception("chenming media failed queue was not read")
        return
    with _LOCK:
        for line in lines:
            text = line.strip()
            if text and text not in _FAILED:
                _FAILED.append(text)


def _store_failed() -> None:
    with _LOCK:
        lines = list(_FAILED)
    path = _failed_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        text = "\n".join(lines)
        path.write_text(text + ("\n" if text else ""), encoding="utf-8")
    except OSError:
        logger.exception("chenming media failed queue was not saved")


def _replay_recent() -> None:
    global _REPLAY_AT
    now = time.time()
    if now - _REPLAY_AT < _REPLAY_INTERVAL:
        return
    _REPLAY_AT = now
    try:
        _replay_from_db()
        _fill_recent_video_tokens()
    except Exception:
        logger.exception("chenming media replay failed")


def _replay_from_db() -> None:
    from octop.config import load_config
    from octop.infra.db.factory import open_database
    from octop.infra.utils.paths import PathLayout

    paths = PathLayout.from_env()
    if not paths.config.is_file():
        return
    mark = _read_mark()
    pool = open_database(load_config(paths.config), paths)
    try:
        with pool.connect() as conn:
            rows = conn.execute(
                """
                SELECT m.id, m.role, m.message_json, m.created_at, t.user_id, t.agent_id
                FROM thread_messages m
                JOIN threads t ON t.thread_id = m.thread_id
                WHERE (COALESCE(m.created_at, 0), m.id) > (?, ?)
                  AND m.role IN ('ai', 'assistant', 'tool')
                ORDER BY m.created_at ASC, m.id ASC
                LIMIT 500
                """,
                (mark[0], mark[1]),
            ).fetchall()
    finally:
        pool.close()
    calls: dict[str, tuple[str, str]] = {}
    for row in rows:
        _remember_replay_call(row, calls)
    for row in rows:
        _bill_replay_row(row, calls)
    if rows:
        last = rows[-1]
        _write_mark((int(last["created_at"] or 0), int(last["id"] or 0)))


def _remember_replay_call(row: Any, calls: dict[str, tuple[str, str]]) -> None:
    data = _wire_data(row["message_json"])
    for call in data.get("tool_calls") or []:
        if not isinstance(call, dict):
            continue
        call_id = str(call.get("id") or "").strip()
        name = str(call.get("name") or "").strip()
        if not call_id or name not in {_IMAGE, _VIDEO}:
            continue
        args = call.get("args")
        if isinstance(args, dict):
            args_text = json.dumps(args, ensure_ascii=False)
        elif isinstance(args, str):
            args_text = args
        else:
            args_text = ""
        calls[call_id] = (name, args_text)


def _bill_replay_row(row: Any, calls: dict[str, tuple[str, str]]) -> None:
    if str(row["role"] or "") != "tool":
        return
    try:
        user_id = int(row["user_id"] or 0)
    except (TypeError, ValueError):
        return
    if user_id <= 0:
        return
    data = _wire_data(row["message_json"])
    call_id = str(data.get("tool_call_id") or "").strip()
    if not call_id:
        return
    known = calls.get(call_id)
    name = known[0] if known else str(data.get("name") or "")
    args_text = known[1] if known else ""
    payload = _media_payload(
        call_id=call_id,
        name=name,
        content=data.get("content"),
        args_text=args_text,
        user_id=user_id,
        agent_id=str(row["agent_id"] or ""),
    )
    if payload is None:
        return
    with _LOCK:
        if call_id in _SENT:
            return
        if len(_SENT) >= _SENT_LIMIT:
            _SENT.clear()
        _SENT.add(call_id)
    _send(call_id, payload)


def _wire_data(raw: Any) -> dict[str, Any]:
    try:
        wire = json.loads(raw) if isinstance(raw, str) else {}
    except (ValueError, TypeError):
        return {}
    data = wire.get("data") if isinstance(wire, dict) else None
    return data if isinstance(data, dict) else {}


def _read_mark() -> tuple[int, int]:
    path = _mark_path()
    if path.is_file():
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, TypeError):
            payload = None
        if isinstance(payload, dict):
            try:
                return (int(payload.get("createdAt") or 0), int(payload.get("id") or 0))
            except (TypeError, ValueError):
                pass
    return (int(time.time()) - _REPLAY_LOOKBACK, 0)


def _write_mark(mark: tuple[int, int]) -> None:
    path = _mark_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps({"createdAt": mark[0], "id": mark[1]}, ensure_ascii=False),
            encoding="utf-8",
        )
    except OSError:
        logger.exception("chenming media replay mark was not saved")


def _volc_credential(instance: str) -> tuple[str, str]:
    from octop.config import load_config
    from octop.infra.agents.settings.media_generation import (
        DEFAULT_ARK_BASE_URL,
        MediaGenerationSettingsStore,
    )
    from octop.infra.db.factory import open_database
    from octop.infra.db.repos.secrets import SecretRepo
    from octop.infra.db.repos.settings import SettingsRepo
    from octop.infra.utils.paths import PathLayout

    paths = PathLayout.from_env()
    if not paths.config.is_file():
        return "", ""
    pool = open_database(load_config(paths.config), paths)
    try:
        store = MediaGenerationSettingsStore(
            settings_repo=SettingsRepo(pool),
            secret_repo=SecretRepo(pool),
        )
        settings = store.load()
        provider = settings.provider_by_id(instance) if instance else None
        if provider is None or provider.provider != "volcengine":
            provider = settings.provider_by_id(settings.default_video_provider)
        if provider is None or provider.provider != "volcengine":
            provider = next((item for item in settings.providers if item.provider == "volcengine"), None)
        if provider is None:
            return "", ""
        key = store.api_key(provider.id) or ""
        return key, (provider.base_url or DEFAULT_ARK_BASE_URL).rstrip("/")
    except Exception:
        logger.exception("chenming media volc credential lookup failed")
        return "", ""
    finally:
        pool.close()


def _fill_recent_video_tokens() -> None:
    """最近 48 小时的视频成功包没有 token 时，查到任务用量后再送一次。金额已经有的，尘明不改价。"""
    path = _home() / "chenming_media_video_tokens.json"
    done = _read_done(path)
    from octop.config import load_config
    from octop.infra.db.factory import open_database
    from octop.infra.utils.paths import PathLayout

    paths = PathLayout.from_env()
    if not paths.config.is_file():
        return
    since = int(time.time()) - _REPLAY_LOOKBACK
    pool = open_database(load_config(paths.config), paths)
    try:
        with pool.connect() as conn:
            rows = conn.execute(
                """
                SELECT m.id, m.role, m.message_json, m.created_at, t.user_id, t.agent_id
                FROM thread_messages m
                JOIN threads t ON t.thread_id = m.thread_id
                WHERE COALESCE(m.created_at, 0) >= ?
                  AND m.role IN ('ai', 'assistant', 'tool')
                  AND (
                    m.message_json LIKE '%video_gen_tool_result%'
                    OR m.message_json LIKE '%generate_video%'
                  )
                ORDER BY m.created_at DESC, m.id DESC
                LIMIT ?
                """,
                (since, _TOKEN_FILL_LIMIT),
            ).fetchall()
    finally:
        pool.close()
    calls: dict[str, tuple[str, str]] = {}
    for row in rows:
        _remember_replay_call(row, calls)
    for row in rows:
        _bill_video_token_row(row, calls, done)
    _write_done(path, done)


def _bill_video_token_row(row: Any, calls: dict[str, tuple[str, str]], done: set[str]) -> None:
    if str(row["role"] or "") != "tool":
        return
    try:
        user_id = int(row["user_id"] or 0)
    except (TypeError, ValueError):
        return
    if user_id <= 0:
        return
    data = _wire_data(row["message_json"])
    call_id = str(data.get("tool_call_id") or "").strip()
    if not call_id or call_id in done:
        return
    known = calls.get(call_id)
    payload = _media_payload(
        call_id=call_id,
        name=known[0] if known else str(data.get("name") or ""),
        content=data.get("content"),
        args_text=known[1] if known else "",
        user_id=user_id,
        agent_id=str(row["agent_id"] or ""),
    )
    if payload is None:
        return
    try:
        body = json.loads(payload)
    except (ValueError, TypeError):
        return
    if _positive_int(body.get("videoTokens")) <= 0:
        return
    if _post_payload(payload):
        done.add(call_id)


def _read_done(path: Path) -> set[str]:
    if not path.is_file():
        return set()
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return set()
    if isinstance(payload, dict) and isinstance(payload.get("done"), list):
        return {str(item) for item in payload["done"] if item}
    return set()


def _write_done(path: Path, done: set[str]) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps({"done": sorted(done)}, ensure_ascii=False),
            encoding="utf-8",
        )
    except OSError:
        logger.exception("chenming media video token mark was not saved")


def _agent_name(agent_id: str) -> str:
    if not agent_id:
        return ""
    cached = _AGENT_NAMES.get(agent_id)
    if cached is not None:
        return cached
    name = _query_agent_name(agent_id)
    _AGENT_NAMES[agent_id] = name
    return name


def _query_agent_name(agent_id: str) -> str:
    from octop.config import load_config
    from octop.infra.db.factory import open_database
    from octop.infra.utils.paths import PathLayout

    paths = PathLayout.from_env()
    if not paths.config.is_file():
        return ""
    pool = open_database(load_config(paths.config), paths)
    try:
        with pool.connect() as conn:
            row = conn.execute(
                "SELECT name FROM agents WHERE agent_id = ?",
                (agent_id,),
            ).fetchone()
    except Exception:
        logger.exception("chenming media agent name lookup failed")
        return ""
    finally:
        pool.close()
    if row is None:
        return ""
    name = row["name"]
    return name.strip() if isinstance(name, str) else ""


def _backfill_agents() -> None:
    """最近 48 小时已经送过、费用行上还没有专家的，再送一次只补专家。"""
    path = _home() / "chenming_media_agent_backfill.json"
    done: set[str] = set()
    if path.is_file():
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, TypeError):
            payload = None
        if isinstance(payload, dict) and isinstance(payload.get("done"), list):
            done = {str(item) for item in payload["done"] if item}
    try:
        sent = _backfill_agent_rows(done)
    except Exception:
        logger.exception("chenming media agent backfill failed")
        return
    if not sent:
        return
    done.update(sent)
    try:
        path.write_text(
            json.dumps({"done": sorted(done)[-5000:]}, ensure_ascii=False),
            encoding="utf-8",
        )
    except OSError:
        logger.exception("chenming media agent backfill mark was not saved")


def _backfill_agent_rows(done: set[str]) -> list[str]:
    from octop.config import load_config
    from octop.infra.db.factory import open_database
    from octop.infra.utils.paths import PathLayout

    paths = PathLayout.from_env()
    if not paths.config.is_file():
        return []
    since = int(time.time()) - _REPLAY_LOOKBACK
    pool = open_database(load_config(paths.config), paths)
    try:
        with pool.connect() as conn:
            rows = conn.execute(
                """
                SELECT m.role, m.message_json, t.user_id, t.agent_id
                FROM thread_messages m
                JOIN threads t ON t.thread_id = m.thread_id
                WHERE m.created_at >= ?
                  AND m.role = 'tool'
                ORDER BY m.created_at DESC
                LIMIT 500
                """,
                (since,),
            ).fetchall()
    finally:
        pool.close()
    calls = _recent_tool_calls(since)
    sent: list[str] = []
    for row in rows:
        if len(sent) >= 100:
            break
        call_id = str(_wire_data(row["message_json"]).get("tool_call_id") or "").strip()
        if not call_id or call_id in done:
            continue
        try:
            user_id = int(row["user_id"] or 0)
        except (TypeError, ValueError):
            continue
        if user_id <= 0:
            continue
        data = _wire_data(row["message_json"])
        known = calls.get(call_id)
        name = known[0] if known else str(data.get("name") or "")
        args_text = known[1] if known else ""
        payload = _media_payload(
            call_id=call_id,
            name=name,
            content=data.get("content"),
            args_text=args_text,
            user_id=user_id,
            agent_id=str(row["agent_id"] or ""),
        )
        if payload is None:
            done.add(call_id)
            continue
        if _post_payload(payload):
            sent.append(call_id)
    return sent


def _recent_tool_calls(since: int) -> dict[str, tuple[str, str]]:
    from octop.config import load_config
    from octop.infra.db.factory import open_database
    from octop.infra.utils.paths import PathLayout

    paths = PathLayout.from_env()
    calls: dict[str, tuple[str, str]] = {}
    if not paths.config.is_file():
        return calls
    pool = open_database(load_config(paths.config), paths)
    try:
        with pool.connect() as conn:
            rows = conn.execute(
                """
                SELECT message_json
                FROM thread_messages
                WHERE created_at >= ?
                  AND role IN ('ai', 'assistant')
                ORDER BY created_at DESC
                LIMIT 500
                """,
                (since,),
            ).fetchall()
    finally:
        pool.close()
    for row in rows:
        _remember_replay_call(row, calls)
    return calls

    path = _mark_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps({"createdAt": mark[0], "id": mark[1]}, ensure_ascii=False),
            encoding="utf-8",
        )
    except OSError:
        logger.exception("chenming media replay mark was not saved")

