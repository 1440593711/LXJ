from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from .crypto import decrypt_text, encrypt_text


def _instance_dir() -> Path:
    here = Path(__file__).resolve()
    p = here.parents[1] / "instance"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _safe_read_json(path: Path) -> Any:
    try:
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def _safe_write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _enc_path(name: str) -> Path:
    return _instance_dir() / name


def load_diary_entries() -> List[Dict[str, Any]]:
    path = _enc_path("diary.json")
    raw = _safe_read_json(path)
    if not isinstance(raw, list):
        return []
    out: List[Dict[str, Any]] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        out.append(
            {
                "id": item.get("id", ""),
                "date": item.get("date", ""),
                "mood": item.get("mood", ""),
                "content": decrypt_text(item.get("content_enc", "")),
                "ts": item.get("ts", ""),
            }
        )
    return out


def append_diary_entry(entry: Dict[str, Any]) -> None:
    path = _enc_path("diary.json")
    raw = _safe_read_json(path)
    if not isinstance(raw, list):
        raw = []
    raw.append(
        {
            "id": entry.get("id", ""),
            "date": entry.get("date", ""),
            "mood": entry.get("mood", ""),
            "content_enc": encrypt_text(entry.get("content", "")),
            "ts": entry.get("ts", ""),
        }
    )
    _safe_write_json(path, raw)


def delete_diary_entry(entry_id: str) -> bool:
    path = _enc_path("diary.json")
    raw = _safe_read_json(path)
    if not isinstance(raw, list):
        return False

    target_id = str(entry_id or "").strip()
    if not target_id:
        return False

    kept = [item for item in raw if not (isinstance(item, dict) and str(item.get("id", "")) == target_id)]
    if len(kept) == len(raw):
        return False

    _safe_write_json(path, kept)
    return True


def stats_increment(path_name: str, key: str, inc: int = 1) -> Dict[str, int]:
    path = _enc_path(path_name)
    raw = _safe_read_json(path)
    if not isinstance(raw, dict):
        raw = {}
    raw[key] = int(raw.get(key, 0)) + int(inc)
    _safe_write_json(path, raw)
    return {k: int(v) for k, v in raw.items()}


def stats_read(path_name: str) -> Dict[str, int]:
    raw = _safe_read_json(_enc_path(path_name))
    if not isinstance(raw, dict):
        return {}
    return {k: int(v) for k, v in raw.items()}

