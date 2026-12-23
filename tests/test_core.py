import io
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from app import career, matching, parsing, skills  # noqa: E402

CV = """{name}
{mail} | github.com/example
EXPERIENCE
Data intern, 2023 - 2025
PROJECTS
Churn model with Python and Scikit-learn, 85% recall
SKILLS
Python, SQL
EDUCATION
BSc, {school}, 2019 - 2023
"""
JOB = "Requirements:\nPython, machine learning, SQL, statistics\n1 year of experience\nBachelor degree\nNice to have:\nDocker"


def cv(name="Sara Ali", mail="s@example.com", school="Cairo University"):
    return CV.format(name=name, mail=mail, school=school)


class Skills(unittest.TestCase):
    def test_names_and_aliases_in_both_languages(self):
        self.assertEqual(set(skills.find("sklearn, Postgres وبايثون")), {"sklearn", "postgresql", "python"})
        self.assertEqual(set(skills.find("خبرة في تعلّم الآلة")), {"ml"})

    def test_ordinary_words_are_not_skills(self):
        self.assertEqual(skills.find("We excel at R&D, go home, rest and react quickly. The rest is easy."), {})
        self.assertEqual(set(skills.find("Excel, R, Go, REST")), {"excel", "r", "golang", "rest"})
        self.assertNotIn("java", skills.find("JavaScript"))

    def test_links_and_interests_are_not_evidence(self):
        found = skills.cv_skills([("header", "me@example.com | github.com/me | Python"), ("summary", "Interested in machine learning")])
        self.assertEqual(found, {"python": {"sections": ["header"], "evidence": "| | Python"}})

    def test_credit_has_a_direction(self):
        self.assertEqual(skills.credit("sklearn", "ml"), (0.7, "field"))
        self.assertEqual(skills.credit("ml", "sklearn"), (0.3, "general"))
        self.assertEqual(skills.credit("mysql", "postgresql"), (0.5, "alternative"))
        self.assertAlmostEqual(skills.credit("pytorch", "ml")[0], 0.49)
        self.assertEqual(skills.credit("docker", "statistics")[0], 0)

    def test_words_of_the_newer_tracks(self):
        self.assertEqual(skills.find("Courses, Spring 2024 and Spring semester. The chef met a puppet, in jest."), {})
        self.assertEqual(set(skills.find("Spring Boot, Node.js, C#, TypeScript")), {"spring", "nodejs", "csharp", "typescript"})
        self.assertEqual(skills.credit("vue", "react"), (0.5, "alternative"))

    def test_every_track_has_what_the_site_needs(self):
        self.assertEqual(set(career.JOBS), set(career.PROJECTS))

    def test_every_skill_has_both_names_and_no_loops(self):
        for id_, s in skills.TAXONOMY.items():
            self.assertTrue(s["en"] and s["ar"], id_)
            self.assertNotIn(id_, skills._above(id_))


class Matching(unittest.TestCase):
    def result(self, text=None, context=0.7):
        return matching.match(matching.cv_profile(text or cv()), matching.job_profile(JOB), context)

    def test_example_from_the_study(self):
        self.assertAlmostEqual(self.result()["score"], 72.75)

    def test_reasons_add_up(self):
        for job in (JOB, "We need Python and Tableau", "Kafka, AWS.\n5+ years of experience", "Statistics, R\nNice to have: Spark"):
            for context in (None, 0, 0.4, 1):
                r = matching.match(matching.cv_profile(cv()), matching.job_profile(job), context)
                self.assertAlmostEqual(sum(i["points"] for i in r["items"]), r["score"])
                self.assertAlmostEqual(sum(i["max"] for i in r["items"]), 100)
                self.assertTrue(0 <= r["score"] <= 100)

    def test_name_gender_and_university_do_not_change_anything_scored(self):
        base = cv()
        for other in (cv(name="Mohamed Hassan"), cv(name="Anna Schmidt", mail="a@example.org"), cv(school="Aswan University")):
            self.assertEqual(self.result(other), self.result(base))
            self.assertEqual(*(parsing.context_text(parsing.sections(x)) for x in (other, base)))  # the text the model reads

    def test_preferred_skills_weigh_less(self):
        self.assertEqual(skills.job_skills("Python\nDocker is a plus\nNice to have:\nAWS\nRequirements:\nSQL"),
                         {"python": 1.0, "docker": 0.4, "aws": 0.4, "sql": 1.0})

    def test_arabic_job(self):
        text = "مطلوب خبرة سنتين في بايثون وSQL وتحليل بيانات، ويفضل خبرة في باور بي آي. مؤهل بكالوريوس"
        self.assertEqual(skills.job_skills(text), {"python": 1.0, "sql": 1.0, "data_analysis": 1.0, "powerbi": 0.4})
        self.assertEqual((parsing.job_years(text), parsing.degree(text)), (2, 1))

    def test_one_line_can_have_required_and_preferred(self):
        self.assertEqual(skills.job_skills("Python is required. Docker is a plus."), {"python": 1.0, "docker": 0.4})

    def test_job_without_known_skills(self):
        self.assertIsNone(matching.match(matching.cv_profile(cv()), matching.job_profile("We need a friendly pastry chef in Cairo"), 1))

    def test_years(self):
        self.assertEqual(parsing.cv_years([("experience", "2019 - 2022"), ("experience", "2021 - 2023"), ("education", "2015 - 2019")]), 4)
        self.assertEqual(parsing.job_years("At least 3+ years of experience"), 3)
        self.assertIsNone(parsing.job_years("Our company is 20 years old"))


class Career(unittest.TestCase):
    def test_plan_respects_what_comes_first(self):
        steps = career.plan({"skills": {}}, {"sklearn": .9, "kubernetes": .8, "tableau": .1}, 10)
        order = [s["skill"] for s in steps]
        self.assertEqual(len(order), len(set(order)))
        for i, s in enumerate(order):
            self.assertTrue(set(skills.TAXONOMY[s]["first"]) <= set(order[:i]), s)

    def test_plan_is_empty_when_nothing_is_missing(self):
        self.assertEqual(career.plan({"skills": {"python": {}}}, {"python": 1}, 10), [])

    def test_readiness_parts_add_up(self):
        r = career.readiness(matching.cv_profile(cv()), {"python": .8, "ml": .6, "sql": .5})
        self.assertAlmostEqual(sum(p["points"] for p in r["parts"]), r["score"])


class Files(unittest.TestCase):
    def code(self, data):
        with self.assertRaises(parsing.BadInput) as e:
            parsing.file_to_text(data)
        return str(e.exception)

    def test_bad_files(self):
        self.assertEqual(self.code(b"hello"), "file_type")
        self.assertEqual(self.code(b"%PDF-1.4 broken"), "file_broken")
        self.assertEqual(self.code(b"PK broken"), "file_broken")
        self.assertEqual(self.code(b"%PDF-" + b"0" * parsing.MAX_FILE_BYTES), "file_big")

    def test_docx(self):
        from docx import Document
        doc, out = Document(), io.BytesIO()
        for line in cv().splitlines():
            doc.add_paragraph(line)
        doc.save(out)
        self.assertIn("sklearn", matching.cv_profile(parsing.file_to_text(out.getvalue()))["skills"])


if __name__ == "__main__":
    unittest.main()
