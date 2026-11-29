"""دراستي — Arabic RTL revision platform for Grade 1 secondary, Term 1.

Runs entirely from local JSON files. No database, no accounts, no browser storage,
no third-party frontend framework, no network access at request time.
"""
from __future__ import annotations

import logging
import os
from datetime import date

from flask import Flask, Response, abort, render_template, request, url_for

import content as store
import quiz as quiz_logic

app = Flask(__name__)
logging.basicConfig(
    level=getattr(logging, os.getenv("DERASTY_LOG_LEVEL", "INFO").upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("derasty")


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
        "canonical_url": request.base_url,
        "site_image": url_for("static", filename="assets/arabic_notebooklm_mindmap.png", _external=True),
        "duration_text": store.duration_text,
        "new_video_count": len(store.new_videos()),
        "stats": {
            "videos": len(videos),
            "lessons": store.all_lessons_count(),
            "quizzes": len(quizzes),
            "minutes": round(sum(v["duration_seconds"] for v in videos) / 60),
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
    """الصفحة ١ — الرئيسية."""
    return render_template(
        "home.html",
        videos_by_subject={sid: store.videos_for_subject(sid) for sid in store.SUBJECTS},
    )


@app.get("/curriculum")
def curriculum():
    """الصفحة ٢ — المنهج الكامل."""
    return render_template("curriculum.html", curriculum=store.curriculum())


@app.get("/subject/<subject_id>")
def subject_page(subject_id: str):
    """الصفحة ٣ — صفحة المادة."""
    subject = get_subject_or_404(subject_id)
    return render_template(
        "subject.html",
        subject=subject,
        resource=store.resource_for(subject_id),
        videos=store.videos_for_subject(subject_id),
        quiz=store.quiz_for(subject_id),
        units=store.units(subject_id),
        flow=store.notebooklm_for(subject_id),
        flow_videos=store.flow_videos(subject_id),
        poster_image=store.poster_image_for(subject_id),
    )


@app.get("/stages")
def stages_page():
    """الصفحة ٤ — مراحل المراجعة (أكتوبر / نوفمبر / منتصف العام)."""
    return render_template("stages.html")


@app.get("/stage/<stage_id>")
def stage_page(stage_id: str):
    """الصفحة ٥ — مراجعة مرحلة واحدة."""
    stage = get_stage_or_404(stage_id)
    videos = store.videos_for_stage(stage_id)
    subject_ids = sorted({v["subject_id"] for v in videos}, key=lambda s: list(store.SUBJECTS).index(s))
    return render_template(
        "stage.html",
        stage=stage,
        videos=videos,
        subject_ids=subject_ids,
    )


@app.get("/videos")
def videos_page():
    """الصفحة ٦ — مكتبة الفيديو القابلة للتصفية."""
    subject_id = request.args.get("subject", "")
    stage_id = request.args.get("stage", "")
    content_type = request.args.get("type", "")
    videos = store.videos()
    if subject_id in store.SUBJECTS:
        videos = [v for v in videos if v["subject_id"] == subject_id]
    if store.stage(stage_id):
        videos = [v for v in videos if stage_id in v["stage_ids"]]
    if content_type in store.CONTENT_TYPES:
        videos = [v for v in videos if v["content_type"] == content_type]
    return render_template(
        "videos.html",
        videos=videos,
        selected_subject=subject_id,
        selected_stage=stage_id,
        selected_type=content_type,
        total_minutes=round(sum(v["duration_seconds"] for v in videos) / 60),
    )


@app.route("/quiz/<quiz_id>", methods=["GET", "POST"])
def quiz_page(quiz_id: str):
    """الصفحة ٧ — الاختبار مع تصحيح فوري وتفسير موثّق."""
    selected = get_quiz_or_404(quiz_id)
    result = None
    weak = []
    if request.method == "POST":
        answers = {q["id"]: request.form.get(q["id"], "") for q in selected["questions"]}
        result = quiz_logic.evaluate(selected, answers)
        weak = quiz_logic.weak_units(result)
    unit_labels = {u["id"]: u["title"] for u in store.units(selected["subject_id"])}
    return render_template(
        "quiz.html",
        quiz=selected,
        quizzes=store.quizzes(),
        result=result,
        weak_units=[{"id": u, "title": unit_labels.get(u, u)} for u in weak],
        unit_labels=unit_labels,
        flow=store.notebooklm_for(selected["subject_id"]),
    )


@app.get("/sources")
def sources():
    """الصفحة ٨ — المصادر والتوثيق."""
    return render_template(
        "sources.html",
        curriculum=store.curriculum(),
        index=store.content_index(),
        resources=store.resources(),
        extra=store.extra_videos(),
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
    urls = [("/", "1.0")]
    urls.extend((f"/subject/{sid}", "0.9") for sid in store.SUBJECTS)
    urls.extend((f"/quiz/{item['id']}", "0.7") for item in store.quizzes())
    urls.extend((f"/stage/{stage['id']}", "0.6") for stage in store.stages())
    urls.extend((path, "0.5") for path in ("/curriculum", "/stages", "/videos", "/sources"))
    entries = "\n".join(
        f"  <url><loc>{url_for('home', _external=True).rstrip('/')}{path}</loc>"
        f"<lastmod>{today}</lastmod><priority>{priority}</priority></url>"
        for path, priority in urls
    )
    xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{entries}\n</urlset>\n'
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
