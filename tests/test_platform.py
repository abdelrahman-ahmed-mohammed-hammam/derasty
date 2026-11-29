"""Offline tests: content integrity, pure correction logic, and all 8 pages."""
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

    def test_eight_pages_render(self):
        paths = [
            "/", "/curriculum", "/subject/arabic", "/stages",
            "/stage/november", "/videos", "/quiz/arabic_01", "/sources",
        ]
        for path in paths:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200, path)
                self.assertIn("rtl".encode(), response.data)

    def test_all_subject_and_stage_pages(self):
        for sid in store.SUBJECTS:
            self.assertEqual(self.client.get(f"/subject/{sid}").status_code, 200)
        for stage in store.stages():
            self.assertEqual(self.client.get(f"/stage/{stage['id']}").status_code, 200)

    def test_quiz_post_correction(self):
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
        self.assertIn("لم تُختر إجابة صحيحة".encode(), response.data)
        self.assertIn("الصحيح:".encode(), response.data)

    def test_subject_pages_show_real_notebooklm_links(self):
        for sid, flow in store.notebooklm()["subjects"].items():
            response = self.client.get(f"/subject/{sid}")
            self.assertEqual(response.status_code, 200)
            for key in ("notebook_url", "quiz_url", "mindmap_url"):
                self.assertIn(flow[key].encode(), response.data, (sid, key))

    def test_home_shows_subjects_with_videos_and_own_sources(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        text = response.get_data(as_text=True)
        self.assertIn("عبدالرحمن أحمد محمد همام", text)
        self.assertEqual(text.count('class="subject-block card"'), len(store.SUBJECTS))
        for sid, flow in store.notebooklm()["subjects"].items():
            with self.subTest(subject=sid):
                self.assertIn(flow["notebook_url"], text)
                self.assertIn(flow["quiz_url"], text)
                self.assertIn(flow["mindmap_url"], text)
        for video in store.videos()[:5]:
            self.assertIn(video["embed_url"], text)
        self.assertIn("جديد ٢٠٢٧", text)
        for video in store.new_videos():
            self.assertIn(video["embed_url"], text)

    def test_seo_metadata(self):
        response = self.client.get("/")
        text = response.get_data(as_text=True)
        for tag in ('<link rel="canonical"', 'name="description"', 'name="author"',
                    'property="og:title"', 'property="og:description"',
                    'property="og:image"', 'name="twitter:card"',
                    'application/ld+json', 'عبدالرحمن أحمد محمد همام'):
            self.assertIn(tag, text, tag)
        self.assertIn("index, follow", text)

    def test_robots_and_sitemap(self):
        robots = self.client.get("/robots.txt")
        self.assertEqual(robots.status_code, 200)
        self.assertIn(b"Sitemap:", robots.data)
        sitemap = self.client.get("/sitemap.xml")
        self.assertEqual(sitemap.status_code, 200)
        self.assertIn(b"<urlset", sitemap.data)
        for path in ("/", "/subject/arabic", "/quiz/arabic_01", "/sources"):
            self.assertIn(path.encode(), sitemap.data)

    def test_sources_page_documents_public_notebooks_and_new_videos(self):
        response = self.client.get("/sources")
        text = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(store.notebooklm()["owner_account"], text)
        self.assertIn("متاحة للوصول لكل من لديه الرابط", text)
        self.assertIn(str(len(store.new_videos())), text)
        self.assertIn("فيديوهات مضافة حديثاً", text)

    def test_video_filters(self):
        response = self.client.get("/videos?subject=math&stage=midterm_review")
        self.assertEqual(response.status_code, 200)
        self.assertIn("ziMA-lsWPH4".encode(), response.data)
        newer = self.client.get("/videos?subject=arabic&stage=november")
        self.assertEqual(newer.status_code, 200)
        self.assertIn("g3ciLqsggD8".encode(), newer.data)

    def test_404(self):
        self.assertEqual(self.client.get("/subject/unknown").status_code, 404)
        self.assertEqual(self.client.get("/quiz/nope").status_code, 404)

    def test_server_error_template(self):
        html = (ROOT / "templates" / "500.html").read_text(encoding="utf-8")
        self.assertIn("حدث خطأ مؤقت", html)
        self.assertIn("العودة إلى الرئيسية", html)

    def test_optional_poster_image_renders(self):
        self.assertNotIn(b"poster-figure", self.client.get("/subject/math").data)
        response = self.client.get("/subject/arabic")
        self.assertIn(b"assets/arabic_poster.png", response.data)
        self.assertIn("مخطّط بياني من NotebookLM Studio".encode(), response.data)

    def test_posters_are_embedded_directly_on_home_and_sources(self):
        home = self.client.get("/").get_data(as_text=True)
        sources = self.client.get("/sources").get_data(as_text=True)
        self.assertIn('class="poster-figure subject-poster"', home)
        self.assertIn('class="poster-gallery"', sources)
        for sid in store.SUBJECTS:
            with self.subTest(subject=sid):
                thumb = store.poster_thumb_for(sid)
                if thumb:
                    self.assertIn(thumb, sources)
                else:
                    self.assertNotIn(f"{sid}_poster_thumb", sources)

    def test_no_local_storage_or_accounts(self):
        forbidden = ("localStorage", "sessionStorage", "login", "register")
        for path in ROOT.glob("templates/*.html"):
            text = path.read_text(encoding="utf-8").lower()
            for word in forbidden:
                self.assertNotIn(word.lower(), text, (path.name, word))
        self.assertNotIn("localStorage", (ROOT / "app.py").read_text(encoding="utf-8"))
        self.assertNotIn("theme-toggle", (ROOT / "templates/base.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
