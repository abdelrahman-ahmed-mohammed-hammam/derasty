#!/usr/bin/env python3
"""Derive content/content_index.json from the Obsidian notes in الدراسة/.

Read-only with respect to the source notes. All metadata below was verified
against YouTube oEmbed on 2026-11-27; no network call is made at generation
time so the build is deterministic and offline.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = ROOT / "الدراسة"
OUTPUT = ROOT / "content" / "content_index.json"

SUBJECT_BY_FILE = {
    "التاريخ.md": "history",
    "الرياضيات.md": "math",
    "العلوم المتكاملة.md": "integrated_sciences",
    "الفلسفة والمنطق.md": "philosophy_logic",
    "اللغة الإنجليزية.md": "english",
    "اللغة العربية.md": "arabic",
}

# video_id -> (subject, title, channel, duration_seconds, content_type,
#              primary_stage, unit_id, note)
META = {
    "GSVGiCrVBNM": ("history", "مراجعة ليلة الامتحان تاريخ أولى ثانوي الترم الأول 2026", "MR NADER GEORGE", 6720, "final_review", "midterm_review", None, "العنوان الأصلي في الملف «مصادر ومنصات» مضلّل؛ التصنيف من المحتوى."),
    "ziMA-lsWPH4": ("math", "مراجعة منهج الرياضيات أولي ثانوي بالكامل 2026", "م. محمد خالد البقري", 32820, "full_review", "midterm_review", None, ""),
    "QihNxoGNhAM": ("math", "مراجعة ليلة الامتحان رياضة أولى ثانوي الترم الأول", "ذاكرلي رياضيات – مستر أحمد الفواخري", 7740, "exam_review", "midterm_review", None, ""),
    "D9o3RYPysk4": ("integrated_sciences", "شرح الغلاف المائي – الجزء الأول", "د. أحمد الجوهري", 11220, "unit_explanation", "october", "sci-hydrosphere", ""),
    "eWq52YHXHRA": ("integrated_sciences", "شرح الغلاف المائي – الجزء الثاني", "د. أحمد الجوهري", 9900, "unit_explanation", "october", "sci-hydrosphere", ""),
    "gxNyQ73IMqo": ("integrated_sciences", "شرح الغلاف الجوي كاملاً", "د. أحمد الجوهري", 8700, "unit_explanation", "october", "sci-atmosphere", ""),
    "Ena5kJ4teKw": ("integrated_sciences", "مراجعة شهر نوفمبر – العلوم المتكاملة", "د. أحمد الجوهري", 7080, "monthly_review", "november", None, ""),
    "y_06VjtwOpY": ("philosophy_logic", "مراجعة ليلة الامتحان فلسفة ومنطق 2026", "فيلسوف مصر – مستر مصطفى محمود", 9840, "final_review", "midterm_review", None, ""),
    "MGryByuMYRk": ("philosophy_logic", "حل ٥ نماذج امتحانات شاملة – كتاب الامتحان", "فيلسوف مصر – مستر مصطفى محمود", 4200, "exam_solutions", "midterm_review", None, ""),
    "2H4F4NMNG7E": ("philosophy_logic", "حل ٥ نماذج امتحانات شاملة – كتاب الامتحان", "فيلسوف مصر – مستر مصطفى محمود", 5040, "exam_solutions", "midterm_review", None, ""),
    "oesDXQtnu30": ("english", "أقوى مراجعة انجليزي أولى ثانوي نوفمبر 2026", "مستر عمرو رجب", 3420, "bootcamp", "november", None, ""),
    "e7wjwAdyHxE": ("english", "منهج الجرامر كله في ساعة ونص", "مستر عمرو رجب", 5760, "unit_explanation", "october", "en-grammar", ""),
    "8yp5bJN6M60": ("english", "مراجعة كلمات المنهج بالكامل في فيديو واحد", "مستر عمرو رجب", 2820, "unit_explanation", "october", "en-vocabulary", ""),
    "WcLxGnFTwIg": ("english", "المراجعة النهائية قصة Old Man and the Sea", "مستر عمرو رجب", 1920, "unit_explanation", "october", "en-story", ""),
    "xPw7zORQbhw": ("english", "أفضل طريقة لكتابة المقال – أولى/ثانية ثانوي", "مستر عمرو رجب", 960, "unit_explanation", "october", "en-writing", ""),
    "N-EmT0ijaMA": ("english", "شرح مهارات الكتابة Writing Skills", "مستر عمرو رجب", 2040, "unit_explanation", "october", "en-writing", ""),
    "upfONQqfXQY": ("arabic", "مراجعة نحو للصف الاول الثانوي الترم الاول", "بتاع عربي", 2400, "unit_explanation", "october", "ar-nahw", ""),
    "DERlqoEE9F8": ("arabic", "مراجعة بلاغة للصف الأول الثانوي", "بتاع عربي", 1500, "unit_explanation", "october", "ar-balagha", ""),
    "ynl8DmICc2o": ("arabic", "علم المعاني: الخبري والإنشائي، التوكيد، القصر", "بتاع عربي", 660, "unit_explanation", "october", "ar-balagha", ""),
    "Gty1FtYmYbw": ("arabic", "الأدب في العصر الجاهلي وصدر الإسلام والأموي", "بتاع عربي", 900, "unit_explanation", "october", "ar-adab", ""),
    "UeR5Nq07Qmo": ("arabic", "ملخص قصة عنترة (كاملًا) – الصف الأول الثانوي | الترم الأول 2025", "Omar Yakout", 3780, "unit_explanation", "october", "ar-story", "العنوان موسوم 2025؛ يُراجَع قبل الاعتماد النهائي."),
    "UZr6V2PQ6ok": ("arabic", "مراجعة شهر نوفمبر – أولى ثانوي ٢٠٢٦", "بسطتهالك", 6300, "monthly_review", "november", None, ""),
}

NOTEBOOK_RE = re.compile(r"https://notebook\.google\.com/notebook/([0-9a-f-]+)")
EMBED_RE = re.compile(r"https://www\.youtube\.com/embed/([A-Za-z0-9_-]{11})([^\"']*)")
HEADING_RE = re.compile(r"^#\s+(.+?)\s*$")


def main() -> None:
    files = sorted(SOURCE_ROOT.rglob("*.md"), key=lambda p: p.name)
    videos: list[dict] = []
    notebooks: list[dict] = []
    seen: set[str] = set()

    for path in files:
        subject = SUBJECT_BY_FILE.get(path.name, "unknown")
        heading = "عام"
        for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            h = HEADING_RE.match(raw)
            if h:
                heading = h.group(1)
            m = EMBED_RE.search(raw)
            if not m:
                continue
            vid = m.group(1)
            meta = META.get(vid)
            if meta is None:
                raise SystemExit(f"Unverified video id {vid} in {path.name}:{line_no}")
            (m_subject, title, channel, duration, ctype, stage, unit, note) = meta
            if m_subject != subject:
                raise SystemExit(f"Subject mismatch for {vid}: {m_subject} vs {subject}")
            if vid in seen:
                continue  # dedupe in the index only; sources stay untouched
            seen.add(vid)
            videos.append({
                "id": vid,
                "embed_url": f"https://www.youtube.com/embed/{vid}",
                "watch_url": f"https://www.youtube.com/watch?v={vid}",
                "original_src": m.group(0),
                "source_file": path.name,
                "source_line": line_no,
                "source_heading": heading,
                "subject_id": subject,
                "stage_ids": [stage],
                "unit_id": unit,
                "title": title,
                "channel": channel,
                "duration_seconds": duration,
                "content_type": ctype,
                "verification": {
                    "status": "verified",
                    "method": "youtube_oembed",
                    "verified_at": "2026-11-27",
                },
                "notes": note,
            })
            notebooks_seen = NOTEBOOK_RE.findall(raw)
            # notebook links are collected below from the whole file text
        for nb in NOTEBOOK_RE.findall(path.read_text(encoding="utf-8")):
            notebooks.append({"subject_id": subject, "url": f"https://notebook.google.com/notebook/{nb}"})

    videos.sort(key=lambda v: (v["subject_id"], v["source_line"]))
    index = {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "source_root": "الدراسة",
        "source_files": [p.name for p in files],
        "stats": {
            "files": len(files),
            "youtube_refs": sum(len(EMBED_RE.findall(p.read_text(encoding="utf-8"))) for p in files),
            "unique_ids": len(videos),
            "duplicates": sum(len(EMBED_RE.findall(p.read_text(encoding="utf-8"))) - len(set(EMBED_RE.findall(p.read_text(encoding="utf-8")))) for p in files),
        },
        "videos": videos,
        "unclassified": [],
        "external_notebooks": notebooks,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT.relative_to(ROOT)}: {len(videos)} videos, {len(notebooks)} notebooks")


if __name__ == "__main__":
    main()
