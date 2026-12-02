"""Offline tests: content integrity, pure correction logic, and the single-page UI."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app as flask_app
import content as store
import quiz as quiz_logic

ROOT = Path(__file__).resolve().parents[1]


class ContentTests(unittest.TestCase):
    def test_json_files_parse(self):
        for path in ROOT.glob("content/**/*.json"):
            with self.subTest(path=path.name):
                json.loads(path.read_text(encoding="utf-8"))

    def test_index_integrity(self):
        index = store.content_index()
        self.assertEqual(index["stats"]["files"], 6)
        self.assertEqual(index["stats"]["youtube_refs"], 22)
        self.assertEqual(index["stats"]["unique_ids"], 22)
        self.assertEqual(index["stats"]["duplicates"], 0)
        self.assertEqual(len(index["external_notebooks"]), 4)

    def test_extra_videos_are_verified_and_unique(self):
        original_ids = {v["id"] for v in store.content_index()["videos"]}
        added = store.new_videos()
        self.assertTrue(added)
        self.assertEqual(len(added), 19)
        self.assertEqual(len({v["id"] for v in added}), len(added))
        self.assertFalse({v["id"] for v in added} & original_ids)

        stage_ids = {s["id"] for s in store.stages()}
        for subject in store.curriculum()["subjects"]:
            sid = subject["id"]
            with self.subTest(subject=sid):
                subject_added = [v for v in added if v["subject_id"] == sid]
                self.assertGreaterEqual(len(subject_added), 3)
                valid_units = {u["id"] for u in store.units(sid)}
                for video in subject_added:
                    self.assertTrue(video["is_new"])
                    self.assertEqual(video["verification"]["method"], "youtube_oembed")
                    self.assertEqual(video["verification"]["status"], "verified")
                    self.assertIn(video["unit_id"], valid_units)
                    self.assertTrue(video["stage_ids"])
                    self.assertTrue(set(video["stage_ids"]) <= stage_ids)
                    self.assertTrue(video["title"])
                    self.assertTrue(video["channel"])
                    self.assertGreater(video["duration_seconds"], 0)
                    self.assertIn(video["id"], video["embed_url"])
                    self.assertIn(video["id"], video["watch_url"])

    def test_every_subject_has_materials_and_quiz(self):
        for subject in store.curriculum()["subjects"]:
            sid = subject["id"]
            with self.subTest(subject=sid):
                self.assertIsNotNone(store.resource_for(sid))
                self.assertIsNotNone(store.quiz_for(sid))
                self.assertTrue(store.units(sid))
                self.assertTrue(subject["book"]["url"].startswith("https://"))

    def test_poster_image_discovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(store, "ASSETS_DIR", Path(tmp)):
                self.assertIsNone(store.poster_image_for("math"))
                (Path(tmp) / "math_poster.png").write_bytes(b"png")
                self.assertEqual(store.poster_image_for("math"), "assets/math_poster.png")

    def test_attached_posters_except_math(self):
        for sid in store.SUBJECTS:
            with self.subTest(subject=sid):
                path = store.poster_image_for(sid)
                if sid == "math":
                    self.assertIsNone(path)
                    continue
                self.assertEqual(path, f"assets/{sid}_poster.png")
                asset = ROOT / "static" / path
                self.assertTrue(asset.is_file())
                self.assertGreater(asset.stat().st_size, 100_000)

    def test_poster_thumbnails_exist_except_math(self):
        for sid in store.SUBJECTS:
            with self.subTest(subject=sid):
                thumb = store.poster_thumb_for(sid)
                if sid == "math":
                    self.assertIsNone(thumb)
                    continue
                self.assertEqual(thumb, f"assets/{sid}_poster_thumb.webp")
                self.assertTrue((ROOT / "static" / thumb).is_file())

    def test_quiz_sources(self):
        for item in store.quizzes():
            with self.subTest(quiz=item["id"]):
                self.assertEqual(len(item["questions"]), 10)
                for question in item["questions"]:
                    self.assertIn(question["answer_index"], range(len(question["options"])))
                    self.assertTrue(question["explanation"])
                    self.assertTrue(question["source_ref"])

    def test_arabic_grammar_is_correct_and_ordered(self):
        quiz = store.quiz_by_id("arabic_01")
        question = next(q for q in quiz["questions"] if q["id"] == "a1")
        self.assertEqual(
            question["options"][question["answer_index"]],
            "ترفع المبتدأ ويسمى اسمها وتنصب الخبر ويسمى خبرها",
        )
        self.assertIn("ترفع المبتدأ ويسمى اسمها", question["explanation"])
        self.assertIn("تنصب الخبر ويسمى خبرها", question["explanation"])

        resource = store.resource_for("arabic")
        poster = resource["poster"]
        self.assertTrue(poster[0].startswith("كان وأخواتها"))
        self.assertIn("ترفع المبتدأ فيسمى اسمها", poster[0])
        self.assertIn("تنصب الخبر فيسمى خبرها", poster[0])
        self.assertTrue(poster[1].startswith("إن وأخواتها"))
        self.assertIn("تنصب المبتدأ فيسمى اسمها", poster[1])
        self.assertIn("ترفع الخبر فيسمى خبرها", poster[1])
        self.assertTrue(any(line.startswith("أفعال المقاربة") for line in poster))
        self.assertTrue(any(line.startswith("أفعال الرجاء") for line in poster))
        self.assertTrue(any(line.startswith("أفعال الشروع") for line in poster))

        wrong = "تنصب المبتدأ ويسمى اسمها وترفع الخبر ويسمى خبرها"
        self.assertNotIn(wrong, json.dumps(resource, ensure_ascii=False))
        self.assertNotIn(wrong, json.dumps(quiz, ensure_ascii=False))

    def test_notebooklm_artifact_links(self):
        data = store.notebooklm()
        self.assertEqual(data["owner_account"], "abdelrahman.king.of.all@gmail.com")
        self.assertEqual(data["sharing"], "anyone_with_link")
        old_ids = {
            "a43ad314-1cbb-482f-8319-b267ecb765c7",
            "3cbe048c-6388-4443-a4fe-45f020190b86",
            "4c4bda1b-5a53-415c-983e-17811cda1e4e",
            "74afa149-2cc8-4b61-93ca-2f50d2ee5f63",
            "dc734f7d-c395-403e-88b0-30f858d16094",
            "f7c95d2c-f381-4f33-9762-64669b48fe06",
        }
        for sid in store.SUBJECTS:
            with self.subTest(subject=sid):
                flow = store.notebooklm_for(sid)
                self.assertIsNotNone(flow)
                for key in ("notebook_url", "quiz_url", "mindmap_url"):
                    self.assertTrue(flow[key].startswith("https://notebook.google.com/notebook/"))
                    self.assertNotIn("authuser", flow[key])
                    self.assertFalse(any(old in flow[key] for old in old_ids))
                self.assertIn("/artifact/", flow["quiz_url"])
                self.assertIn("/artifact/", flow["mindmap_url"])
                self.assertEqual(len(flow["quiz_url"].rsplit("/", 1)[-1]), 36)
                self.assertEqual(len(flow["mindmap_url"].rsplit("/", 1)[-1]), 36)
                self.assertTrue(store.video_by_id(flow["explain_video_id"]))
                if flow["train_video_id"]:
                    self.assertTrue(store.video_by_id(flow["train_video_id"]))
                self.assertEqual(
                    store.resource_for(sid)["notebook_url"], flow["notebook_url"]
                )


class QuizLogicTests(unittest.TestCase):
    def test_perfect_score(self):
        for item in store.quizzes():
            answers = {q["id"]: str(q["answer_index"]) for q in item["questions"]}
            result = quiz_logic.evaluate(item, answers)
            self.assertEqual((result["score"], result["total"], result["percent"]), (10, 10, 100))

    def test_zero_score_and_missing_answers(self):
        item = store.quizzes()[0]
        answers = {q["id"]: str((q["answer_index"] + 1) % 4) for q in item["questions"]}
        result = quiz_logic.evaluate(item, answers)
        self.assertEqual(result["score"], 0)
        self.assertTrue(all(not d["is_correct"] for d in result["details"]))
        empty = quiz_logic.evaluate(item, {})
        self.assertEqual(empty["score"], 0)
        self.assertIsNone(empty["details"][0]["chosen"])

    def test_weak_units(self):
        item = store.quizzes()[0]
        answers = {q["id"]: str((q["answer_index"] + 1) % 4) for q in item["questions"]}
        result = quiz_logic.evaluate(item, answers)
        weak = quiz_logic.weak_units(result)
        self.assertTrue(weak)
        self.assertLessEqual(len(weak), 3)

    def test_out_of_range_answers_are_ignored(self):
        item = store.quizzes()[0]
        result = quiz_logic.evaluate(item, {q["id"]: "99" for q in item["questions"]})
        self.assertEqual(result["score"], 0)
        self.assertTrue(all(d["chosen"] is None for d in result["details"]))
        negative = quiz_logic.evaluate(item, {q["id"]: "-1" for q in item["questions"]})
        self.assertTrue(all(d["chosen"] is None for d in negative["details"]))


class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        flask_app.app.config["TESTING"] = True
        cls.client = flask_app.app.test_client()

    def test_single_page_renders_every_section(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        text = response.get_data(as_text=True)
        self.assertIn('dir="rtl"', text)
        for section in ("home", "subjects", "curriculum", "stages", "videos", "quiz", "sources"):
            self.assertIn(f'id="{section}"', text, section)
        self.assertIn("عبدالرحمن أحمد محمد همام", text)
        self.assertEqual(text.count('role="tab"'), len(store.SUBJECTS))
        for sid in store.SUBJECTS:
            self.assertIn(f'id="subject-tab-{sid}"', text)
            self.assertIn(f'id="subject-panel-{sid}"', text)
        self.assertEqual(text.count("data-video-card"), len(store.videos()) * 2)
        self.assertEqual(text.count('class="video-dialog"'), 1)

    def test_legacy_routes_redirect_to_single_page_anchors(self):
        cases = {
            "/curriculum": ("/#curriculum", 301),
            "/subject/arabic": ("/?subject=arabic#subjects", 302),
            "/stages": ("/#stages", 301),
            "/stage/november": ("/?stage=november#videos", 302),
            "/videos": ("/#videos", 301),
            "/sources": ("/#sources", 301),
            "/quiz/arabic_01": ("/?quiz=arabic_01#quiz", 302),
        }
        for path, (location, status) in cases.items():
            with self.subTest(path=path):
                response = self.client.get(path, follow_redirects=False)
                self.assertEqual(response.status_code, status)
                self.assertEqual(response.headers["Location"], location)

        for sid in store.SUBJECTS:
            self.assertEqual(
                self.client.get(f"/subject/{sid}", follow_redirects=False).headers["Location"],
                f"/?subject={sid}#subjects",
            )
        for stage in store.stages():
            self.assertEqual(
                self.client.get(f"/stage/{stage['id']}", follow_redirects=False).headers["Location"],
                f"/?stage={stage['id']}#videos",
            )

    def test_unknown_legacy_routes_return_404(self):
        self.assertEqual(self.client.get("/subject/unknown").status_code, 404)
        self.assertEqual(self.client.get("/stage/unknown").status_code, 404)
        self.assertEqual(self.client.get("/quiz/nope").status_code, 404)

    def test_quiz_post_correction_inside_single_page(self):
        item = store.quizzes()[0]
        form = {q["id"]: q["answer_index"] for q in item["questions"]}
        response = self.client.post("/quiz/arabic_01", data=form)
        self.assertEqual(response.status_code, 200)
        self.assertIn("10 / 10".encode(), response.data)
        self.assertIn("التصحيح التفصيلي".encode(), response.data)
        self.assertIn("التفسير:".encode(), response.data)
        self.assertIn("المرجع:".encode(), response.data)

    def test_quiz_post_with_bad_values_still_shows_safe_correction(self):
        item = store.quizzes()[0]
        form = {q["id"]: "99" for q in item["questions"]}
        response = self.client.post("/quiz/arabic_01", data=form)
        self.assertEqual(response.status_code, 200)
        text = response.get_data(as_text=True)
        self.assertIn("0 / 10", text)
        self.assertIn("لم تختر إجابة", text)
        self.assertIn("الإجابة الصحيحة", text)
        self.assertIn("التفسير:", text)

    def test_quiz_selection_and_subject_selection_from_query(self):
        english_quiz = store.quiz_for("english")
        quiz_response = self.client.get(f"/?quiz={english_quiz['id']}")
        self.assertEqual(quiz_response.status_code, 200)
        quiz_text = quiz_response.get_data(as_text=True)
        self.assertIn(english_quiz["title"], quiz_text)
        self.assertEqual(quiz_text.count('aria-current="true"'), 1)

        subject_response = self.client.get("/?subject=math")
        subject_text = subject_response.get_data(as_text=True)
        self.assertIn('data-active-subject="math"', subject_text)
        self.assertEqual(subject_text.count('aria-selected="true"'), 1)

        fallback = self.client.get("/?quiz=missing&subject=missing")
        self.assertEqual(fallback.status_code, 200)
        self.assertIn('data-active-subject="arabic"', fallback.get_data(as_text=True))

    def test_single_page_shows_all_subjects_videos_and_notebooklm_links(self):
        text = self.client.get("/").get_data(as_text=True)
        for sid, flow in store.notebooklm()["subjects"].items():
            with self.subTest(subject=sid):
                self.assertIn(store.resource_for(sid)["summary"], text)
                for key in ("notebook_url", "quiz_url", "mindmap_url"):
                    self.assertIn(flow[key], text, (sid, key))
        for video in store.videos():
            self.assertIn(video["embed_url"], text, video["id"])
        self.assertIn("جديد ٢٠٢٧", text)
        self.assertIn("ziMA-lsWPH4", text)
        self.assertIn("g3ciLqsggD8", text)

    def test_video_library_has_filters_for_every_group(self):
        text = self.client.get("/").get_data(as_text=True)
        for sid, name in store.SUBJECTS.items():
            self.assertIn(f'<option value="{sid}">{name}</option>', text)
        for stage in store.stages():
            self.assertIn(f'<option value="{stage["id"]}"', text)
        for key, name in store.CONTENT_TYPES.items():
            self.assertIn(f'<option value="{key}">{name}</option>', text)
        self.assertIn('id="video-search"', text)
        self.assertIn('id="video-more"', text)

    def test_seo_metadata(self):
        response = self.client.get("/")
        text = response.get_data(as_text=True)
        for tag in ('<link rel="canonical"', 'name="description"', 'name="author"',
                    'property="og:title"', 'property="og:description"',
                    'property="og:image"', 'name="twitter:card"',
                    'application/ld+json', 'عبدالرحمن أحمد محمد همام'):
            self.assertIn(tag, text, tag)
        self.assertIn("index, follow", text)

    def test_robots_and_single_url_sitemap(self):
        robots = self.client.get("/robots.txt")
        self.assertEqual(robots.status_code, 200)
        self.assertIn(b"Sitemap:", robots.data)
        sitemap = self.client.get("/sitemap.xml")
        self.assertEqual(sitemap.status_code, 200)
        self.assertIn(b"<urlset", sitemap.data)
        self.assertIn(b"<loc>http://localhost/</loc>", sitemap.data)
        for old_path in (b"/subject/", b"/quiz/", b"/sources", b"/curriculum"):
            self.assertNotIn(old_path, sitemap.data)

    def test_sources_section_documents_public_notebooks_and_new_videos(self):
        text = self.client.get("/").get_data(as_text=True)
        self.assertIn(store.notebooklm()["owner_account"], text)
        self.assertIn("متاحة للوصول لكل من لديه الرابط", text)
        self.assertIn(str(len(store.new_videos())), text)
        self.assertIn("فيديوهات مضافة حديثاً", text)
        self.assertIn("فهرس المحتوى المحلي", text)

    def test_404(self):
        response = self.client.get("/nope")
        self.assertEqual(response.status_code, 404)
        self.assertIn("لم نجد هذه الصفحة".encode(), response.data)

    def test_server_error_template(self):
        html = (ROOT / "templates" / "500.html").read_text(encoding="utf-8")
        self.assertIn("حدث خطأ مؤقت", html)
        self.assertIn("العودة إلى الصفحة الرئيسية", html)

    def test_math_poster_placeholder_and_other_posters_are_embedded(self):
        text = self.client.get("/").get_data(as_text=True)
        self.assertNotIn("assets/math_poster", text)
        self.assertIn("ملصق الرياضيات النصي", text)
        for sid in store.SUBJECTS:
            with self.subTest(subject=sid):
                poster = store.poster_image_for(sid)
                thumb = store.poster_thumb_for(sid)
                if poster:
                    self.assertIn(poster, text)
                    self.assertIn(thumb, text)
                else:
                    self.assertNotIn(f"{sid}_poster", text)

    def test_poster_gallery_uses_local_thumbnails(self):
        text = self.client.get("/").get_data(as_text=True)
        self.assertIn('class="poster-gallery"', text)
        for sid in store.SUBJECTS:
            with self.subTest(subject=sid):
                thumb = store.poster_thumb_for(sid)
                if thumb:
                    self.assertIn(thumb, text)
                else:
                    self.assertNotIn(f"{sid}_poster_thumb", text)
        self.assertIn("مخطّط بياني من NotebookLM Studio", text)

    def test_pwa_installability_and_versioned_assets(self):
        manifest = self.client.get("/static/manifest.webmanifest")
        self.assertEqual(manifest.status_code, 200)
        manifest_text = manifest.get_data(as_text=True)
        self.assertIn('"start_url": "/"', manifest_text)
        self.assertIn('"display": "standalone"', manifest_text)
        self.assertIn('"dir": "rtl"', manifest_text)
        self.assertIn('"theme_color": "#02111f"', manifest_text)
        for icon in ("icon-192.png", "icon-512.png", "icon-maskable-512.png"):
            self.assertIn(icon, manifest_text)
            self.assertTrue((ROOT / "static" / "icons" / icon).is_file())

        worker = self.client.get("/sw.js")
        self.assertEqual(worker.status_code, 200)
        self.assertEqual(worker.headers["Service-Worker-Allowed"], "/")
        self.assertEqual(worker.headers["Cache-Control"], "no-cache")
        self.assertIn(b"derasty-v4", worker.data)

        page = self.client.get("/").get_data(as_text=True)
        for asset in ("css/styles.css", "js/app.js", "js/pwa.js", "manifest.webmanifest"):
            self.assertIn(f"{asset}?v=4", page)
        self.assertIn('data-sw-url="/sw.js"', page)

    def test_no_local_storage_accounts_or_theme_toggle(self):
        for path in ROOT.glob("templates/*.html"):
            text = path.read_text(encoding="utf-8").lower()
            for word in ("localstorage", "sessionstorage", "login", "register"):
                self.assertNotIn(word, text, (path.name, word))
        for path in (ROOT / "static" / "js").glob("*.js"):
            text = path.read_text(encoding="utf-8").lower()
            self.assertNotIn("localstorage", text, path.name)
            self.assertNotIn("sessionstorage", text, path.name)
        app_source = (ROOT / "app.py").read_text(encoding="utf-8")
        self.assertNotIn("localStorage", app_source)
        base = (ROOT / "templates" / "base.html").read_text(encoding="utf-8")
        self.assertNotIn("theme-toggle", base)
        self.assertNotIn("sidebar", base.lower())


if __name__ == "__main__":
    unittest.main()
