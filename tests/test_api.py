import io
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from docx import Document  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

LINES = ["Sara Ali", "s@example.com", "EXPERIENCE", "Data intern, 2024 - 2025", "PROJECTS", "Churn model with Python and Scikit-learn",
         "SKILLS", "Python, SQL, pandas", "EDUCATION", "BSc, Cairo University"]


class Api(unittest.TestCase):
    def setUp(self):
        self.web, self.state = TestClient(app), None

    def ask(self, path, **body):
        """What the page does: send the state along and keep the new one."""
        answer = self.web.post("/api/" + path, json={**body, "state": self.state}).json()
        self.state = answer.get("state", self.state)
        return answer

    def file(self, lines=LINES):
        doc, out = Document(), io.BytesIO()
        for line in lines:
            doc.add_paragraph(line)
        doc.save(out)
        return {"file": ("cv.docx", out.getvalue())}

    def upload(self, history="[]"):
        answer = self.web.post("/api/cv", files=self.file(), data={"track": "ml", "history": history}).json()
        self.state = answer["state"]
        return answer

    def test_suggestions_fit_the_cv(self):
        for skills, job in (("Python, SQL, pandas, statistics, machine learning", "ml"), ("SEO, Google Ads, copywriting, social media", "marketing"),
                            ("Recruitment, sourcing, onboarding, employer branding", "hr"), ("Swift, Xcode, iOS SDK, MVVM", "ios")):
            answer = self.web.post("/api/suggest", files=self.file(["SKILLS", skills, "EDUCATION", "BSc in a field, Cairo University, 2020 - 2024"]))
            self.assertIn(job, answer.json()["tracks"], skills)

    def test_whole_journey(self):
        self.assertIsNone(self.ask("me")["cv"])
        first = self.upload()
        self.assertNotIn("vector", first["cv"])
        result = self.ask("match", job="We need Python, Docker and machine learning. 1 year of experience.")
        self.assertAlmostEqual(sum(i["points"] for i in result["items"]), result["score"])
        jobs = self.ask("recommend")["jobs"]
        self.assertEqual([j["score"] for j in jobs], sorted((j["score"] for j in jobs), reverse=True))
        self.assertAlmostEqual(self.ask("match", job_id=jobs[0]["id"])["score"], jobs[0]["score"])
        after = self.ask("learned", skill=self.ask("plan")["steps"][0]["skill"])
        self.assertGreaterEqual(after["readiness"]["score"], first["readiness"]["score"])
        self.assertEqual([h["reason"] for h in self.ask("me")["history"]][0], "cv")
        self.assertEqual(len(self.upload(json.dumps(self.state["history"]))["history"]), 3)

    def test_every_track_works(self):
        self.upload()
        for track in self.web.get("/api/setup").json()["tracks"]:
            answer = self.ask("track", track=track)
            self.assertEqual((answer["track"], len(answer["readiness"]["parts"])), (track, 4))
            self.assertTrue(self.ask("plan")["steps"], track)

    def test_arabic_job_is_not_punished_for_its_language(self):
        self.upload()
        result = self.ask("match", job="مطلوب خبرة في بايثون وتعلم الآلة وSQL للعمل على مشاريع تحليل البيانات")
        self.assertNotIn("context", [i["part"] for i in result["items"]])
        self.assertAlmostEqual(sum(i["points"] for i in result["items"]), result["score"])

    def test_the_server_keeps_nothing(self):
        before = {p: p.stat().st_mtime for p in (ROOT / "data").glob("*")}
        answer = self.web.post("/api/cv", files=self.file(), data={"track": "ml"})
        self.assertNotIn("set-cookie", answer.headers)
        self.assertIsNone(self.web.post("/api/me", json={"state": None}).json()["cv"])
        self.assertEqual(before, {p: p.stat().st_mtime for p in (ROOT / "data").glob("*")})

    def test_contact_details_are_left_out(self):
        self.upload()
        for private in ("Sara", "s@example.com", "Cairo"):
            self.assertNotIn(private, json.dumps(self.state))

    def test_damaged_state_is_refused(self):
        self.upload()
        good = self.state
        self.assertEqual(self.ask("me")["readiness"], self.ask("me")["readiness"])
        for bad in ("x", 5, [], {}, {**good, "track": "nope"}, {**good, "track": []}, {**good, "cv": None}, {**good, "history": 3},
                    {**good, "cv": {**good["cv"], "skills": {"made_up": {}}}}, {**good, "cv": {**good["cv"], "skills": {"python": 1}}},
                    {**good, "cv": {**good["cv"], "vector": [1]}}, {**good, "cv": {**good["cv"], "years": "9"}}):
            self.assertEqual(self.web.post("/api/plan", json={"state": bad}).json(), {"error": "no_cv"}, str(bad)[:80])
            self.assertIsNone(self.web.post("/api/me", json={"state": bad}).json()["cv"])

    def test_errors_are_codes_with_text_on_the_page(self):
        self.assertEqual(self.ask("recommend"), {"error": "no_cv"})
        self.assertEqual(self.web.post("/api/cv", files={"file": ("a.txt", b"hi")}, data={"track": "ml"}).json(), {"error": "file_type"})
        self.assertEqual(self.web.post("/api/job-link", json={"url": "https://localhost/"}).json(), {"error": "link_blocked"})
        text = (ROOT / "web/text.js").read_text(encoding="utf-8")
        code = "".join((ROOT / f"app/{f}.py").read_text(encoding="utf-8") for f in ("main", "parsing", "job_link", "person"))
        for name in set(re.findall(r'(?:BadInput\(|"error": )"(\w+)"', code)):
            self.assertIn(f"e_{name}: [", text)

    def test_other_hosts_are_refused(self):
        self.assertEqual(self.web.get("/api/setup", headers={"host": "evil.example"}).status_code, 400)


if __name__ == "__main__":
    unittest.main()
