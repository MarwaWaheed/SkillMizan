import io
import re
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from docx import Document  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import store  # noqa: E402
from app.main import app  # noqa: E402

LINES = ["Sara Ali", "s@example.com", "EXPERIENCE", "Data intern, 2024 - 2025", "PROJECTS", "Churn model with Python and Scikit-learn",
         "SKILLS", "Python, SQL, pandas", "EDUCATION", "BSc, Cairo University"]


class Api(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        store.PATH = Path(self.dir.name) / "test.db"
        self.web = TestClient(app)

    def saved(self, query):
        with closing(store._open()) as db:
            return db.execute(query).fetchone()[0]

    def file(self, lines=LINES):
        doc, out = Document(), io.BytesIO()
        for line in lines:
            doc.add_paragraph(line)
        doc.save(out)
        return {"file": ("cv.docx", out.getvalue())}

    def upload(self, web=None):
        return (web or self.web).post("/api/cv", files=self.file(), data={"track": "ml"})

    def test_suggestions_fit_the_cv_and_save_nothing(self):
        for skills, job in (("Python, SQL, pandas, statistics, machine learning", "ml"), ("SEO, Google Ads, copywriting, social media", "marketing"),
                            ("Recruitment, sourcing, onboarding, employer branding", "hr"), ("Swift, Xcode, iOS SDK, MVVM", "ios")):
            answer = self.web.post("/api/suggest", files=self.file(["SKILLS", skills, "EDUCATION", "BSc in a field, Cairo University, 2020 - 2024"]))
            self.assertIn(job, answer.json()["tracks"], skills)
        self.assertEqual(self.saved("SELECT count(*) FROM profile"), 0)

    def test_whole_journey(self):
        self.assertIsNone(self.web.get("/api/me").json()["cv"])
        first = self.upload().json()
        self.assertNotIn("vector", first["cv"])
        result = self.web.post("/api/match", json={"job": "We need Python, Docker and machine learning. 1 year of experience."}).json()
        self.assertAlmostEqual(sum(i["points"] for i in result["items"]), result["score"])
        jobs = self.web.get("/api/recommend").json()["jobs"]
        self.assertEqual([j["score"] for j in jobs], sorted((j["score"] for j in jobs), reverse=True))
        same = self.web.post("/api/match", json={"job_id": jobs[0]["id"]}).json()
        self.assertAlmostEqual(same["score"], jobs[0]["score"])
        step = self.web.get("/api/plan").json()["steps"][0]["skill"]
        after = self.web.post("/api/learned", json={"skill": step}).json()
        self.assertGreaterEqual(after["readiness"]["score"], first["readiness"]["score"])
        self.assertEqual(len(after["history"]), 2)
        self.web.delete("/api/me")
        self.assertIsNone(self.web.get("/api/me").json()["cv"])
        self.assertEqual(self.saved("SELECT count(*) FROM snapshot"), 0)

    def test_every_track_works(self):
        self.upload()
        for track in self.web.get("/api/setup").json()["tracks"]:
            answer = self.web.post("/api/track", json={"track": track}).json()
            self.assertEqual((answer["track"], len(answer["readiness"]["parts"])), (track, 4))
            self.assertTrue(self.web.get("/api/plan").json()["steps"], track)

    def test_arabic_job_is_not_punished_for_its_language(self):
        self.upload()
        result = self.web.post("/api/match", json={"job": "مطلوب خبرة في بايثون وتعلم الآلة وSQL للعمل على مشاريع تحليل البيانات"}).json()
        self.assertNotIn("context", [i["part"] for i in result["items"]])
        self.assertAlmostEqual(sum(i["points"] for i in result["items"]), result["score"])

    def test_people_do_not_see_each_other(self):
        self.upload()
        self.assertIsNone(TestClient(app).get("/api/me").json()["cv"])

    def test_contact_details_are_not_saved(self):
        self.upload()
        saved = self.saved("SELECT cv FROM profile")
        for private in ("Sara", "s@example.com", "Cairo"):
            self.assertNotIn(private, saved)

    def test_errors_are_codes_with_text_on_the_page(self):
        self.assertEqual(self.web.get("/api/recommend").json(), {"error": "no_cv"})
        self.assertEqual(self.web.post("/api/cv", files={"file": ("a.txt", b"hi")}, data={"track": "ml"}).json(), {"error": "file_type"})
        self.assertEqual(self.web.post("/api/job-link", json={"url": "https://localhost/"}).json(), {"error": "link_blocked"})
        text = (ROOT / "web/text.js").read_text(encoding="utf-8")
        code = "".join((ROOT / f"app/{f}.py").read_text(encoding="utf-8") for f in ("main", "parsing", "job_link"))
        for name in set(re.findall(r'(?:BadInput\(|"error": )"(\w+)"', code)):
            self.assertIn(f"e_{name}: [", text)

    def test_other_hosts_are_refused(self):
        self.assertEqual(self.web.get("/api/setup", headers={"host": "evil.example"}).status_code, 400)


if __name__ == "__main__":
    unittest.main()
