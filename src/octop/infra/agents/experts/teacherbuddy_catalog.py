"""TeacherBuddy 两栏：模板目录和官方分享目录，各由一个环境变量指定。"""

from __future__ import annotations

import json
import os
from pathlib import Path

ENV_NAME = "TeacherBuddy_EXPERT_DIR"
ENV_SHARE_NAME = "TeacherBuddy_EXPERT_SHARE_DIR"


def _existing_dir(env_name: str) -> Path | None:
    raw = os.environ.get(env_name, "").strip().strip('"')
    if not raw:
        return None
    path = Path(raw)
    if not path.is_dir():
        return None
    return path


def teacherbuddy_expert_dir() -> Path | None:
    """模板栏。没设、或路径打不开时，这一栏为空。"""
    return _existing_dir(ENV_NAME)


def teacherbuddy_share_dir() -> Path | None:
    """官方分享栏。没设、或路径打不开时，这一栏为空。"""
    return _existing_dir(ENV_SHARE_NAME)


def catalog_extra_roots(market_dir: Path) -> list[Path]:
    """市场缓存，再加上官方分享、模板。同一个 id 先遇到的留下，所以分享在前。"""
    roots = [market_dir]
    for extra in (teacherbuddy_share_dir(), teacherbuddy_expert_dir()):
        if extra is not None:
            roots.append(extra)
    return roots


def list_expert_dir(root: Path | None) -> dict[str, object]:
    """按该目录自己的 manifest 列卡片，不跟另一栏合并。"""
    if root is None:
        return {"configured": False, "experts": []}
    experts: list[dict[str, object]] = []
    for entry in sorted(path for path in root.iterdir() if path.is_dir()):
        manifest_path = entry / "manifest.json"
        if not manifest_path.is_file():
            continue
        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(data, dict):
            continue
        expert_id = str(data.get("id") or entry.name)
        skills_dir = entry / "skills"
        skill_count = 0
        if skills_dir.is_dir():
            skill_count = sum(
                1 for child in skills_dir.iterdir() if child.is_dir() and (child / "SKILL.md").is_file()
            )
        experts.append(
            {
                "id": expert_id,
                "version": str(data.get("version") or ""),
                "label": data.get("label") if isinstance(data.get("label"), dict) else {},
                "description": data.get("description") if isinstance(data.get("description"), dict) else {},
                "welcome_message": data.get("welcome_message")
                if isinstance(data.get("welcome_message"), dict)
                else {},
                "icon_name": data.get("icon_name"),
                "icon_url": data.get("icon_url"),
                "color": data.get("color"),
                "scene": str(data.get("scene") or ""),
                "quick_prompts": data.get("quick_prompts") if isinstance(data.get("quick_prompts"), list) else [],
                "skill_count": skill_count,
            }
        )
    experts.sort(key=lambda item: str(item.get("id") or ""))
    return {"configured": True, "experts": experts}
