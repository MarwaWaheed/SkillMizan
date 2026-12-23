"""SkillMizan API and site. Run: python -m app.main, then open http://localhost:8100

The server keeps nothing about visitors. Their skills and scores live in their own
browser, which sends them along with each request (see person.py).
"""
import json
import time
from pathlib import Path
from typing import Any

import numpy as np
from fastapi import Body, FastAPI, File, Form, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import career, embed, matching, parsing, person
from .job_link import read_job
from .parsing import BadInput
from .skills import TAXONOMY

ROOT = Path(__file__).parents[1]
PORT = 8100
read = lambda name: json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))
DEMAND, JOBS, CALIBRATION, EVALUATION = read("demand.json"), read("jobs.json"), read("calibration.json"), read("evaluation.json")
JOB_VECTORS = np.load(ROOT / "data/job_vectors.npy")
EMBEDDER = embed.load()

app = FastAPI(title="SkillMizan")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver", "*.vercel.app"])


@app.exception_handler(BadInput)
def bad_input(_, exc):
    return JSONResponse({"error": str(exc)}, 400)


@app.middleware("http")
async def limits(request: Request, call_next):
    size = request.headers.get("content-length", "0")
    if not size.isdigit() or int(size) > parsing.MAX_FILE_BYTES + 100_000:
        return JSONResponse({"error": "file_big"}, 413)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


def meaning(a, b):
    """Similarity in meaning on a 0-1 scale set from the validation data. Raw e5 values are all close to 0.8."""
    return float(np.clip((np.dot(a, b) - CALIBRATION["low"]) / (CALIBRATION["high"] - CALIBRATION["low"]), 0, 1))


def view(state):
    """What the page shows, and the state the browser keeps."""
    cv, demand = state["cv"], DEMAND[state["track"]]["skills"]
    return {"track": state["track"], "cv": {k: v for k, v in cv.items() if k != "vector"},
            "readiness": career.readiness(cv, demand), "history": state["history"], "state": state,
            "core": [{"skill": s, "demand": v, "credit": matching.skills.best_credit(list(cv["skills"]), s)[0]}
                     for s, v in career.core(demand).items()]}


def record(state, reason):
    """Add the current score to the history, then show the result."""
    score = career.readiness(state["cv"], DEMAND[state["track"]]["skills"])["score"]
    state["history"] = [*state["history"], {"at": time.time(), "track": state["track"], "reason": reason, "score": score}][-person.MAX_HISTORY:]
    return view(state)


@app.get("/api/setup")
def setup():
    return {"tracks": {k: {x: v[x] for x in ("en", "ar", "words")} | {"category": v.get("category")} for k, v in career.JOBS.items()}, "projects": career.PROJECTS, "meaning": EMBEDDER is not None,
            "skills": {k: {x: v[x] for x in ("en", "ar", "link", "soft")} for k, v in TAXONOMY.items()},
            "demand": {k: {x: d[x] for x in ("posts", "from", "to")} for k, d in DEMAND.items()}}


@app.post("/api/me")
def me(state: Any = Body(None, embed=True)):
    try:
        return view(person.check(state))
    except BadInput:
        return {"cv": None}


@app.post("/api/suggest")
def suggest(file: UploadFile = File()):
    """Jobs close to the skills in this CV. Nothing is saved."""
    cv = matching.cv_profile(parsing.file_to_text(file.file.read(parsing.MAX_FILE_BYTES + 1)))
    if not cv["skills"]:
        raise BadInput("no_skills")
    return {"tracks": career.suggest(list(cv["skills"]), DEMAND)}


@app.post("/api/cv")
def upload(file: UploadFile = File(), track: str = Form(), history: str = Form("[]")):
    if track not in career.JOBS:
        raise BadInput("bad_request")
    cv = matching.cv_profile(parsing.file_to_text(file.file.read(parsing.MAX_FILE_BYTES + 1)), EMBEDDER)
    if not cv["skills"]:
        raise BadInput("no_skills")
    cv["vector"] = [round(float(x), 6) for x in cv["vector"]] if cv["vector"] is not None else None
    return record({"track": track, "cv": cv, "history": person.check_history(history)}, "cv")


@app.post("/api/track")
def change_track(track: str = Body(embed=True), state: Any = Body(None, embed=True)):
    if track not in career.JOBS:
        raise BadInput("bad_request")
    return record({**person.check(state), "track": track}, "track")


@app.post("/api/learned")
def learned(skill: str = Body(embed=True), state: Any = Body(None, embed=True)):
    state = person.check(state)
    if skill not in TAXONOMY:
        raise BadInput("bad_request")
    if skill in state["cv"]["skills"]:
        return view(state)
    state["cv"]["skills"][skill] = {"sections": ["self"], "evidence": ""}
    return record(state, skill)


def _report(cv, track, job, context):
    result = matching.match(cv, job, context)
    if not result:
        raise BadInput("job_no_skills")
    return {**result, "gaps": matching.gaps(result, DEMAND[track]["skills"]),
            "soft": [s for s in job["skills"] if TAXONOMY[s]["soft"]]}


@app.post("/api/match")
def match(job: str = Body("", embed=True), job_id: str = Body("", embed=True), state: Any = Body(None, embed=True)):
    state = person.check(state)
    track, cv = state["track"], state["cv"]
    if job_id:
        index = next((i for i, j in enumerate(JOBS) if j["id"] == job_id), None)
        if index is None:
            raise BadInput("bad_request")
        context = meaning(cv["vector"], JOB_VECTORS[index]) if cv["vector"] else None
        return _report(cv, track, JOBS[index], context) | {"title": JOBS[index]["title"]}
    wanted = matching.job_profile(parsing.check_job(job), EMBEDDER)
    return _report(cv, track, wanted, meaning(cv["vector"], wanted["vector"]) if cv["vector"] and wanted["vector"] is not None else None)


@app.post("/api/job-link")
def job_link(url: str = Body(embed=True)):
    return {"job": read_job(url)}


@app.post("/api/recommend")
def recommend(state: Any = Body(None, embed=True)):
    cv = person.check(state)["cv"]
    ranked = []
    for i, job in enumerate(JOBS):
        result = matching.match(cv, job, meaning(cv["vector"], JOB_VECTORS[i]) if cv["vector"] else None)
        if result:
            hits = sorted((x for x in result["items"] if x["part"] == "skills"), key=lambda x: -x["points"])
            ranked.append({"id": job["id"], "title": job["title"], "track": job["track"], "years": job["years"], "score": result["score"],
                           "have": [x["skill"] for x in hits if x["credit"] >= .7][:4], "miss": [x["skill"] for x in hits if x["credit"] == 0][:3]})
    ranked.sort(key=lambda x: -x["score"])
    return {"jobs": ranked[:12]}


@app.post("/api/plan")
def plan(hours: int = Body(10, embed=True), state: Any = Body(None, embed=True)):
    state = person.check(state)
    track, cv = state["track"], state["cv"]
    core = dict(list(career.core(DEMAND[track]["skills"]).items())[:10])
    return {"steps": career.plan(cv, core, min(max(hours, 3), 40)), "track": track,
            "close": [t for t in career.suggest(list(cv["skills"]), DEMAND, 5) if t != track][:4]}


@app.get("/api/evaluation")
def evaluation():
    return EVALUATION


@app.get("/")
def home():
    return FileResponse(ROOT / "web/index.html")


app.mount("/", StaticFiles(directory=ROOT / "web"))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=PORT)
