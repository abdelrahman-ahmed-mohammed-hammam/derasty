"""دراستي — Arabic RTL revision platform for Grade 1 secondary, Term 1.

Runs entirely from local JSON files. No database, no accounts, no browser storage,
no third-party frontend framework, no network access at request time.

The whole experience lives on one page. Legacy URLs are redirected to the matching
section so old bookmarks keep working without duplicating the interface.
"""
from __future__ import annotations

import logging
import os
from datetime import date

from flask import Flask, Response, abort, redirect, render_template, request, url_for

import content as store
import quiz as quiz_logic

app = Flask(__name__)
logging.basicConfig(
    level=getattr(logging, os.getenv("DERASTY_LOG_LEVEL", "INFO").upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("derasty")


def _subject_views() -> list[dict]:
    """Everything needed to render a subject panel, in one place."""
    views = []
    for subject in store.curriculum()["subjects"]:
        subject_id = subject["id"]
        views.append({
            **subject,
            "resource": store.resource_for(subject_id),
            "flow": store.notebooklm_for(subject_id),
            "quiz": store.quiz_for(subject_id),
            "videos": store.videos_for_subject(subject_id),
            "all_units": store.units(subject_id),
            "poster_image": store.poster_image_for(subject_id),
            "poster_thumb": store.poster_thumb_for(subject_id),
            "flow_videos": store.flow_videos(subject_id),
        })
    return views


def _stage_views() -> list[dict]:
    views = []
    for stage in store.stages():
        videos = store.videos_for_stage(stage["id"])
        subject_ids = sorted(
            {video["subject_id"] for video in videos},
            key=lambda item: list(store.SUBJECTS).index(item),
        )
        views.append({
            **stage,
            "video_count": len(videos),
            "subject_ids": subject_ids,
            "minutes": round(sum(video["duration_seconds"] for video in videos) / 60),
        })
    return views


def _page_context(
    *,
    active_subject_id: str | None = None,
    active_quiz_id: str | None = None,
    result: dict | None = None,
    weak: list[str] | None = None,
    selected_stage: str | None = None,
    selected_type: str | None = None,
) -> dict:
    subject_views = _subject_views()
    subject_ids = [subject["id"] for subject in subject_views]
    if active_subject_id not in subject_ids:
        active_subject_id = subject_ids[0]

    quizzes = store.quizzes()
    quiz_ids = [item["id"] for item in quizzes]
    if active_quiz_id not in quiz_ids:
        active_quiz_id = quiz_ids[0]
    active_quiz = next(item for item in quizzes if item["id"] == active_quiz_id)

    stage_ids = [stage["id"] for stage in store.stages()]
    if selected_stage not in stage_ids:
        selected_stage = ""
    if selected_type not in store.CONTENT_TYPES:
        selected_type = ""

    unit_labels = {unit["id"]: unit["title"] for unit in store.units(active_quiz["subject_id"])}
    weak_units = [
        {"id": unit_id, "title": unit_labels.get(unit_id, unit_id)}
        for unit_id in (weak or [])
    ]

    videos = store.videos()
    return {
        "subject_views": subject_views,
        "subject_views_by_id": {subject["id"]: subject for subject in subject_views},
        "stage_views": _stage_views(),
        "videos": videos,
        "active_subject_id": active_subject_id,
        "active_quiz": active_quiz,
        "active_quiz_id": active_quiz["id"],
        "result": result,
        "weak_units": weak_units,
        "selected_stage": selected_stage,
        "selected_type": selected_type,
        "total_minutes": round(sum(video["duration_seconds"] for video in videos) / 60),
        "index": store.content_index(),
        "extra": store.extra_videos(),
    }


@app.context_processor
def inject_globals() -> dict:
    curriculum = store.curriculum()
    videos = store.videos()
    quizzes = store.quizzes()
    return {
        "subject_names": store.SUBJECTS,
        "content_type_names": store.CONTENT_TYPES,
        "subjects": curriculum["subjects"],
        "posters_by_subject": {sid: store.poster_image_for(sid) for sid in store.SUBJECTS},
        "poster_thumbs": {sid: store.poster_thumb_for(sid) for sid in store.SUBJECTS},
        "curriculum": curriculum,
        "stages": store.stages(),
        "quizzes": quizzes,
        "notebooklm": store.notebooklm(),
        "resources": store.resources(),
        "canonical_url": url_for("home", _external=True),
        "site_image": url_for("static", filename="assets/arabic_notebooklm_mindmap.png", _external=True),
        "duration_text": store.duration_text,
        "new_video_count": len(store.new_videos()),
        "stats": {
            "videos": len(videos),
            "lessons": store.all_lessons_count(),
            "units": sum(len(subject.get("units", [])) for subject in curriculum["subjects"]),
            "quizzes": len(quizzes),
            "questions": sum(len(item["questions"]) for item in quizzes),
            "minutes": round(sum(video["duration_seconds"] for video in videos) / 60),
        },
    }


def get_subject_or_404(subject_id: str) -> dict:
    subject = store.subject(subject_id)
    if subject is None:
        abort(404)
    return subject


def get_stage_or_404(stage_id: str) -> dict:
    stage = store.stage(stage_id)
    if stage is None:
        abort(404)
    return stage


def get_quiz_or_404(quiz_id: str) -> dict:
    found = store.quiz_by_id(quiz_id)
    if found is None:
        abort(404)
    return found


def _home_url(params: dict | None = None, anchor: str = "") -> str:
    url = url_for("home", **(params or {}))
    return f"{url}#{anchor}" if anchor else url


@app.get("/")
def home():
    """الصفحة الوحيدة — كل المواد والمنهج والفيديو والاختبار والمصادر."""
    return render_template(
        "index.html",
        **_page_context(
            active_subject_id=request.args.get("subject"),
            active_quiz_id=request.args.get("quiz"),
            selected_stage=request.args.get("stage"),
            selected_type=request.args.get("type"),
        ),
    )


@app.get("/curriculum")
def curriculum():
    """رابط قديم — ينتقل إلى قسم المنهج داخل الصفحة الواحدة."""
    return redirect(_home_url(anchor="curriculum"), code=301)


@app.get("/subject/<subject_id>")
def subject_page(subject_id: str):
    """رابط قديم — يفتح بطاقة المادة داخل الصفحة الواحدة."""
    subject = get_subject_or_404(subject_id)
    return redirect(_home_url({"subject": subject["id"]}, "subjects"), code=302)


@app.get("/stages")
def stages_page():
    """رابط قديم — ينتقل إلى خطة المراحل."""
    return redirect(_home_url(anchor="stages"), code=301)


@app.get("/stage/<stage_id>")
def stage_page(stage_id: str):
    """رابط قديم — يفتح مكتبة الفيديو مصفّاة بالمرحلة."""
    stage = get_stage_or_404(stage_id)
    return redirect(_home_url({"stage": stage["id"]}, "videos"), code=302)


@app.get("/videos")
def videos_page():
    """رابط قديم — ينتقل إلى مكتبة الفيديو."""
    return redirect(_home_url(anchor="videos"), code=301)


@app.get("/sources")
def sources():
    """رابط قديم — ينتقل إلى قسم المصادر والتوثيق."""
    return redirect(_home_url(anchor="sources"), code=301)


@app.route("/quiz/<quiz_id>", methods=["GET", "POST"])
def quiz_page(quiz_id: str):
    """اختيار اختبار أو تصحيحه؛ العرض يظل داخل الصفحة الواحدة."""
    selected = get_quiz_or_404(quiz_id)
    if request.method == "GET":
        return redirect(_home_url({"quiz": selected["id"]}, "quiz"), code=302)

    answers = {question["id"]: request.form.get(question["id"], "") for question in selected["questions"]}
    result = quiz_logic.evaluate(selected, answers)
    return render_template(
        "index.html",
        **_page_context(
            active_subject_id=selected["subject_id"],
            active_quiz_id=selected["id"],
            result=result,
            weak=quiz_logic.weak_units(result),
        ),
    )


@app.get("/sw.js")
def service_worker():
    """Service worker served from the origin root so its scope covers all pages."""
    response = app.send_static_file("sw.js")
    response.headers["Service-Worker-Allowed"] = "/"
    response.headers["Cache-Control"] = "no-cache"
    return response


@app.get("/robots.txt")
def robots_txt():
    lines = [
        "User-agent: *",
        "Allow: /",
        f"Sitemap: {url_for('sitemap_xml', _external=True)}",
        "",
    ]
    return Response("\n".join(lines), mimetype="text/plain; charset=utf-8")


@app.get("/sitemap.xml")
def sitemap_xml():
    today = date.today().isoformat()
    location = url_for("home", _external=True)
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"  <url><loc>{location}</loc><lastmod>{today}</lastmod><priority>1.0</priority></url>\n"
        "</urlset>\n"
    )
    return Response(xml, mimetype="application/xml; charset=utf-8")


@app.errorhandler(404)
def not_found(_error):
    logger.info("404 on %s", request.path)
    return render_template("404.html"), 404


@app.errorhandler(500)
def server_error(error):
    original = getattr(error, "original_exception", error)
    logger.exception("Unhandled error on %s: %s", request.path, original)
    return render_template("500.html"), 500


if __name__ == "__main__":
    app.run(debug=os.getenv("DERASTY_DEBUG") == "1")
