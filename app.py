"""دراستي — Arabic RTL revision platform for Grade 1 secondary, Term 1.

Runs entirely from local JSON files. No database, no accounts, no browser storage,
no third-party frontend framework, no network access at request time.

The platform is split into focused pages: a landing page, a subjects directory,
one page per subject, the curriculum, the review stages, the video library, the
quiz hub with one page per quiz, and the sources page. The old subject URL
redirects to the subject page, and the old stage URL opens the filtered video
library.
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

NAV_SECTIONS = {
    "home": "home",
    "subjects_page": "subjects",
    "subject_page": "subjects",
    "curriculum_page": "curriculum",
    "stages_page": "stages",
    "videos_page": "videos",
    "quizzes_page": "quiz",
    "quiz_page": "quiz",
    "sources_page": "sources",
}


def _subject_view(subject: dict) -> dict:
    """Everything needed to render one subject page."""
    subject_id = subject["id"]
    return {
        **subject,
        "resource": store.resource_for(subject_id),
        "flow": store.notebooklm_for(subject_id),
        "quiz": store.quiz_for(subject_id),
        "videos": store.videos_for_subject(subject_id),
        "all_units": store.units(subject_id),
        "poster_image": store.poster_image_for(subject_id),
        "poster_thumb": store.poster_thumb_for(subject_id),
        "flow_videos": store.flow_videos(subject_id),
    }


def _subject_views() -> list[dict]:
    return [_subject_view(subject) for subject in store.curriculum()["subjects"]]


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


def _selected_video_filters() -> dict:
    selected_subject = request.args.get("subject", "")
    if selected_subject not in store.SUBJECTS:
        selected_subject = ""
    selected_stage = request.args.get("stage", "")
    if selected_stage not in {stage["id"] for stage in store.stages()}:
        selected_stage = ""
    selected_type = request.args.get("type", "")
    if selected_type not in store.CONTENT_TYPES:
        selected_type = ""
    return {
        "selected_subject": selected_subject,
        "selected_stage": selected_stage,
        "selected_type": selected_type,
        "selected_query": request.args.get("q", ""),
    }


def _canonical_url() -> str:
    endpoint = request.endpoint
    if not endpoint or endpoint == "static":
        return url_for("home", _external=True)
    return url_for(endpoint, **(request.view_args or {}), _external=True)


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
        "canonical_url": _canonical_url(),
        "nav_section": NAV_SECTIONS.get(request.endpoint or "", ""),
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


@app.get("/")
def home():
    """Landing page: the platform map and a quick start."""
    return render_template("index.html", subject_views=_subject_views())


@app.get("/subjects")
def subjects_page():
    """Directory of the six subjects."""
    return render_template("subjects.html", subject_views=_subject_views())


@app.get("/subjects/<subject_id>")
def subject_page(subject_id: str):
    """One subject: study flow, videos, resources, and curriculum units."""
    subject = get_subject_or_404(subject_id)
    return render_template("subject.html", sv=_subject_view(subject))


@app.get("/curriculum")
def curriculum_page():
    """The full official curriculum, unit by unit."""
    return render_template("curriculum.html", subject_views=_subject_views())


@app.get("/stages")
def stages_page():
    """The review plan from October to the mid-year break."""
    return render_template("stages.html", stage_views=_stage_views())


@app.get("/videos")
def videos_page():
    """Searchable, filterable video library."""
    return render_template(
        "videos.html",
        videos=store.videos(),
        total_minutes=round(sum(video["duration_seconds"] for video in store.videos()) / 60),
        **_selected_video_filters(),
    )


@app.get("/quiz")
def quizzes_page():
    """Quiz hub listing every local quiz."""
    return render_template("quizzes.html")


@app.route("/quiz/<quiz_id>", methods=["GET", "POST"])
def quiz_page(quiz_id: str):
    """One quiz, with in-page correction on POST."""
    selected = get_quiz_or_404(quiz_id)
    flow = store.notebooklm_for(selected["subject_id"])
    result = None
    weak_units: list[dict] = []
    if request.method == "POST":
        answers = {
            question["id"]: request.form.get(question["id"], "")
            for question in selected["questions"]
        }
        result = quiz_logic.evaluate(selected, answers)
        unit_labels = {
            unit["id"]: unit["title"] for unit in store.units(selected["subject_id"])
        }
        weak_units = [
            {"id": unit_id, "title": unit_labels.get(unit_id, unit_id)}
            for unit_id in quiz_logic.weak_units(result)
        ]
    return render_template(
        "quiz.html",
        active_quiz=selected,
        active_quiz_id=selected["id"],
        flow=flow,
        result=result,
        weak_units=weak_units,
    )


@app.get("/sources")
def sources_page():
    """Where the content came from, and the privacy note."""
    return render_template("sources.html")


@app.get("/subject/<subject_id>")
def legacy_subject_page(subject_id: str):
    """Old subject URL — permanently moved to the dedicated subject page."""
    subject = get_subject_or_404(subject_id)
    return redirect(url_for("subject_page", subject_id=subject["id"]), code=301)


@app.get("/stage/<stage_id>")
def stage_page(stage_id: str):
    """Old stage URL — opens the video library filtered by that stage."""
    stage = get_stage_or_404(stage_id)
    return redirect(url_for("videos_page", stage=stage["id"]), code=302)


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
    pages = [
        (url_for("home", _external=True), "1.0"),
        (url_for("subjects_page", _external=True), "0.9"),
        (url_for("curriculum_page", _external=True), "0.9"),
        (url_for("stages_page", _external=True), "0.8"),
        (url_for("videos_page", _external=True), "0.8"),
        (url_for("quizzes_page", _external=True), "0.8"),
        (url_for("sources_page", _external=True), "0.6"),
    ]
    pages.extend(
        (url_for("subject_page", subject_id=subject_id, _external=True), "0.7")
        for subject_id in store.SUBJECTS
    )
    pages.extend(
        (url_for("quiz_page", quiz_id=item["id"], _external=True), "0.6")
        for item in store.quizzes()
    )
    entries = "\n".join(
        f"  <url><loc>{location}</loc><lastmod>{today}</lastmod><priority>{priority}</priority></url>"
        for location, priority in pages
    )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{entries}\n"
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
