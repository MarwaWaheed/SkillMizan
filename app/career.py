"""Career readiness, and the ordered learning plan."""
from . import more_jobs, skills
from .skills import TAXONOMY

TRACKS = {
    "analyst": {"en": "Data Analyst", "ar": "محلل بيانات", "category": "Data Analyst", "words": "data analytics, داتا اناليست, تحليل بيانات"},
    "ml": {"en": "Data Scientist / ML Engineer", "ar": "عالم بيانات / مهندس تعلم آلة", "category": "Data Science", "words": "ai engineer, artificial intelligence, computer vision, nlp, ذكاء اصطناعي, داتا ساينس, علم بيانات"},
    "backend": {"en": "Python Backend Developer", "ar": "مطور Backend بـ Python", "category": "Python", "words": "back-end, django, باك اند, بايثون, مهندس برمجيات, software engineer"},
    "data_engineer": {"en": "Data Engineer", "ar": "مهندس بيانات", "category": "Data Engineer", "words": "etl, big data, داتا انجنير, هندسة بيانات"},
    "business": {"en": "Business Analyst", "ar": "محلل أعمال", "category": "Business Analyst", "words": "system analyst, ba, بيزنس اناليست, تحليل اعمال"},
    "devops": {"en": "DevOps Engineer", "ar": "مهندس DevOps", "category": "DevOps", "words": "sre, cloud, ديف اوبس"},
    "javascript": {"en": "JavaScript Developer", "ar": "مطور JavaScript", "category": "JavaScript", "words": "js, react, جافا سكريبت"},
    "java": {"en": "Java Developer", "ar": "مطور Java", "category": "Java", "words": "spring, backend, جافا, software engineer, مهندس برمجيات"},
    "qa": {"en": "Software Tester (QA)", "ar": "مختبر برمجيات (QA)", "category": "QA", "words": "tester, manual qa, quality, تستر, اختبار, جودة"},
}
CORE = 15  # how many of the most requested skills describe a track
HAS = 0.7  # credit from which a skill counts as covered for the plan
WEIGHTS = {"skills": 45, "projects": 25, "experience": 15, "quality": 15}
PROJECTS = {
    "analyst": [("Sales dashboard from a public dataset, with a one-page summary of what you found", "لوحة مبيعات من بيانات مفتوحة، ومعاها صفحة واحدة بأهم النتايج"),
                ("Analyse an A/B test and explain the decision", "حلل تجربة A/B واشرح القرار")],
    "ml": [("Compare three models on one dataset against a simple baseline", "قارن 3 نماذج على نفس البيانات مع Baseline بسيط"),
           ("Put a trained model behind an API and test it", "شغّل نموذج متدرب ورا API واختبره")],
    "backend": [("Booking API with login, PostgreSQL and tests", "API للحجوزات بتسجيل دخول وPostgreSQL واختبارات"),
                ("Run the same API with Docker and automatic checks on every push", "شغّل نفس الـ API بـ Docker مع فحص أوتوماتيك لكل تعديل")],
    "data_engineer": [("Daily pipeline that loads a public API into PostgreSQL", "Pipeline يومي بينقل بيانات من API مفتوح لـ PostgreSQL"),
                      ("Schedule it with Airflow and add data quality checks", "جدوله بـ Airflow وضيف فحوصات لجودة البيانات")],
    "business": [("Requirements document and user stories for a clinic booking app", "وثيقة متطلبات وUser Stories لتطبيق حجز عيادات"),
                 ("Draw a real process in BPMN, find the bottleneck and suggest a fix", "ارسم عملية حقيقية بـ BPMN، وحدد التعطيل، واقترح حل")],
    "devops": [("Build, test and deploy a small app with a CI/CD pipeline", "ابني واختبر وانشر تطبيق صغير بـ CI/CD"),
               ("Create its servers with Terraform and watch them with Grafana", "اعمل السيرفرات بـ Terraform وراقبها بـ Grafana")],
    "javascript": [("Task board in React and TypeScript, with tests", "لوحة مهام بـ React وTypeScript، ومعاها اختبارات"),
                   ("Connect it to your own Node.js API and publish it", "وصلها بـ API من عملك بـ Node.js وانشرها")],
    "java": [("Library API with Spring Boot, PostgreSQL and JUnit tests", "API لمكتبة بـ Spring Boot وPostgreSQL واختبارات JUnit"),
             ("Run it with Docker and document its endpoints", "شغّله بـ Docker ووثّق الـ endpoints")],
    "qa": [("Test plan, test cases and bug reports for a public website", "خطة اختبار وحالات اختبار وتقارير أخطاء لموقع معروف"),
           ("Automate its five most important cases with Selenium or Playwright", "حوّل أهم 5 حالات لاختبار أوتوماتيك بـ Selenium أو Playwright")],
}


PROJECTS |= more_jobs.PROJECTS
JOBS = {**TRACKS, **more_jobs.JOBS}  # everything a person can choose


def core(demand):
    """The most requested skills of a track, with their share of job posts."""
    ranked = sorted(((s, v) for s, v in demand.items() if not TAXONOMY[s]["soft"]), key=lambda x: -x[1])
    return dict(ranked[:CORE])


def suggest(owned, demand, count=4):
    """The jobs whose most requested skills are best covered by the skills in a CV."""
    def covered(job):
        wanted = core(demand[job]["skills"])
        return sum(skills.best_credit(owned, s)[0] * v for s, v in wanted.items()) / sum(wanted.values())
    return sorted(JOBS, key=covered, reverse=True)[:count]


def readiness(cv, demand):
    wanted, owned = core(demand), list(cv["skills"])
    covered = sum(skills.best_credit(owned, s)[0] * v for s, v in wanted.items()) / sum(wanted.values())
    used = [s for s, info in cv["skills"].items() if "projects" in info["sections"] and skills.best_credit(list(wanted), s)[0] > 0]
    checks = cv["quality"]
    values = {"skills": covered, "projects": min(1, len(used) / 5), "experience": min(1, cv["years"]),
              "quality": sum(c["ok"] for c in checks) / len(checks)}
    parts = [{"part": p, "points": values[p] * w, "max": w} for p, w in WEIGHTS.items()]
    return {"score": sum(p["points"] for p in parts), "parts": parts}


def plan(cv, wanted, hours_per_week):
    """Order the missing skills so that nothing comes before what it builds on.

    `wanted` is {skill: importance}. Within that rule, the most important skill comes first.
    """
    owned = list(cv["skills"])
    has = lambda s: skills.best_credit(owned, s)[0] >= HAS
    need, stack = {}, [(s, v) for s, v in wanted.items() if not has(s)]
    while stack:
        skill, value = stack.pop()
        if need.get(skill, -1) >= value:
            continue
        need[skill] = value
        stack += [(first, value) for first in TAXONOMY[skill]["first"] if not has(first)]
    steps, done, hours = [], set(), 0
    while len(done) < len(need):
        ready = [s for s in need if s not in done and all(f in done or f not in need for f in TAXONOMY[s]["first"])]
        skill = max(ready, key=lambda s: (need[s], s))
        done.add(skill)
        start, hours = hours, hours + TAXONOMY[skill]["hours"]
        steps.append({"skill": skill, "hours": TAXONOMY[skill]["hours"], "from_week": int(start // hours_per_week) + 1,
                      "to_week": max(int(start // hours_per_week) + 1, -(-hours // hours_per_week)),
                      "extra": skill not in wanted, "importance": need[skill]})
    return steps
