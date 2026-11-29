"""Loading and indexing of local JSON content. No database, no network at runtime."""
from __future__ import annotations

import json
import logging
from functools import lru_cache
from pathlib import Path

BASE = Path(__file__).resolve().parent
CONTENT_DIR = BASE / "content"
QUIZ_DIR = CONTENT_DIR / "quizzes"
EXTRA_VIDEO_FILE = CONTENT_DIR / "extra_videos.json"
ASSETS_DIR = BASE / "static" / "assets"
logger = logging.getLogger(__name__)

SUBJECTS = {
    "arabic": "اللغة العربية",
    "english": "اللغة الإنجليزية",
    "math": "الرياضيات",
    "integrated_sciences": "العلوم المتكاملة",
    "philosophy_logic": "الفلسفة والمنطق",
    "history": "التاريخ",
}

CONTENT_TYPES = {
    "unit_explanation": "شرح وحدة",
    "monthly_review": "مراجعة شهرية",
    "bootcamp": "معسكر مكثّف",
    "full_review": "مراجعة شاملة",
    "exam_review": "مراجعة ليلة الامتحان",
    "final_review": "مراجعة نهائية",
    "exam_solutions": "حل نماذج",
}


def _load(path: Path):
    try:
        with path.open(encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        logger.error("Cannot load %s: %s", path, exc)
        raise RuntimeError(f"تعذّر تحميل ملف المحتوى: {path.name}") from exc


@lru_cache(maxsize=1)
def content_index() -> dict:
    return _load(CONTENT_DIR / "content_index.json")


@lru_cache(maxsize=1)
def extra_videos() -> dict:
    """Newer 2026/2027 videos added after the original study-notes index."""
    return _load(EXTRA_VIDEO_FILE)


@lru_cache(maxsize=1)
def curriculum() -> dict:
    return _load(CONTENT_DIR / "curriculum.json")


@lru_cache(maxsize=1)
def resources() -> dict:
    return _load(CONTENT_DIR / "resources.json")


@lru_cache(maxsize=1)
def notebooklm() -> dict:
    return _load(CONTENT_DIR / "notebooklm.json")


def notebooklm_for(subject_id: str) -> dict | None:
    """Real NotebookLM notebook and artifact links for one subject."""
    return notebooklm()["subjects"].get(subject_id)


def flow_videos(subject_id: str) -> dict:
    """The explanation and training videos chosen for a subject's study flow."""
    flow = notebooklm_for(subject_id) or {}
    return {
        "explain": video_by_id(flow.get("explain_video_id", "")),
        "train": video_by_id(flow.get("train_video_id", "")),
    }


def videos() -> list[dict]:
    """All videos, with the newer verified additions shown first."""
    return extra_videos()["videos"] + content_index()["videos"]


def new_videos() -> list[dict]:
    return extra_videos()["videos"]


def video_by_id(video_id: str) -> dict | None:
    return next((v for v in videos() if v["id"] == video_id), None)


def videos_for_subject(subject_id: str) -> list[dict]:
    return [v for v in videos() if v["subject_id"] == subject_id]


def videos_for_unit(unit_id: str) -> list[dict]:
    return [v for v in videos() if v["unit_id"] == unit_id]


def subject(subject_id: str) -> dict | None:
    return next((s for s in curriculum()["subjects"] if s["id"] == subject_id), None)


def stages() -> list[dict]:
    return curriculum()["stages"]


def stage(stage_id: str) -> dict | None:
    return next((s for s in stages() if s["id"] == stage_id), None)


def videos_for_stage(stage_id: str) -> list[dict]:
    return [v for v in videos() if stage_id in v["stage_ids"]]


def units(subject_id: str) -> list[dict]:
    s = subject(subject_id)
    if not s:
        return []
    result = list(s.get("units", []))
    result.extend(s.get("cross_cutting", []))
    return result


def unit(subject_id: str, unit_id: str) -> dict | None:
    return next((u for u in units(subject_id) if u["id"] == unit_id), None)


def resource_for(subject_id: str) -> dict | None:
    return resources()["subjects"].get(subject_id)


def poster_image_for(subject_id: str) -> str | None:
    """Path of a supplied NotebookLM Studio poster, or None when not added yet."""
    filename = f"{subject_id}_poster.png"
    return f"assets/{filename}" if (ASSETS_DIR / filename).is_file() else None


def poster_thumb_for(subject_id: str) -> str | None:
    """Small local copy for lists and galleries; falls back to the full poster."""
    thumb = f"{subject_id}_poster_thumb.webp"
    if (ASSETS_DIR / thumb).is_file():
        return f"assets/{thumb}"
    return poster_image_for(subject_id)


def quizzes() -> list[dict]:
    result = []
    for path in sorted(QUIZ_DIR.glob("*.json")):
        result.append(_load(path))
    return result


def quiz_for(subject_id: str) -> dict | None:
    return next((q for q in quizzes() if q["subject_id"] == subject_id), None)


def quiz_by_id(quiz_id: str) -> dict | None:
    return next((q for q in quizzes() if q["id"] == quiz_id), None)


def duration_text(seconds: int) -> str:
    minutes = round(seconds / 60)
    if minutes < 60:
        return f"{minutes} دقيقة"
    hours, mins = divmod(minutes, 60)
    return f"{hours} ساعة و{mins} دقيقة" if mins else f"{hours} ساعة"


def all_lessons_count() -> int:
    return sum(len(u.get("lessons", [])) for s in curriculum()["subjects"] for u in s["units"])
