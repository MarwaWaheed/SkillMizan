"""The match score. Every point has a reason, and the reasons add up to the score."""
from . import parsing, skills
from .skills import TAXONOMY

WEIGHTS = {"skills": 55, "experience": 15, "education": 10, "context": 20}


def cv_profile(text, embedder=None):
    pairs = parsing.sections(text)
    context = parsing.context_text(pairs)
    return {"skills": skills.cv_skills(pairs), "years": parsing.cv_years(pairs), "degree": parsing.degree(text),
            "quality": parsing.quality(text, pairs), "sections": sorted({s for s, _ in pairs}),
            "vector": embedder.one(context) if embedder else None}


def job_profile(text, embedder=None):
    return {"skills": skills.job_skills(text), "years": parsing.job_years(text), "degree": parsing.job_degree(text),
            "vector": embedder.one(text) if embedder else None}


def match(cv, job, context=None, weights=WEIGHTS, partial=True):
    """`context` is the 0-1 similarity in meaning, or None when it is not available.

    A part the job does not mention is dropped and its weight is shared among the others.
    """
    needs = {s: w for s, w in job["skills"].items() if not TAXONOMY[s]["soft"]}
    values = {}
    if needs:
        values["skills"] = None
    if job["years"]:
        values["experience"] = min(1.0, cv["years"] / job["years"])
    if job["degree"]:
        values["education"] = min(1.0, cv["degree"] / job["degree"])
    if context is not None:
        values["context"] = context
    if not needs:
        return None
    scale = 100 / sum(weights[k] for k in values)

    owned, items, unit = list(cv["skills"]), [], weights["skills"] * scale / sum(needs.values())
    for id_, weight in needs.items():
        share, kind, source = skills.best_credit(owned, id_)
        if not partial and share < 1:
            share, kind, source = 0, "missing", None
        items.append({"part": "skills", "skill": id_, "required": weight == 1, "credit": round(share, 2), "kind": kind, "via": source,
                      "points": share * weight * unit, "max": weight * unit})
    for part, value in values.items():
        if part != "skills":
            items.append({"part": part, "points": value * weights[part] * scale, "max": weights[part] * scale,
                          "have": cv["years"] if part == "experience" else cv["degree"] if part == "education" else None,
                          "need": job["years"] if part == "experience" else job["degree"] if part == "education" else None})
    return {"score": sum(i["points"] for i in items), "items": items}


def gaps(result, demand):
    """What to learn first: importance in this job x demand in the field x what is still missing."""
    out = []
    for item in result["items"]:
        if item["part"] == "skills" and item["credit"] < 1:
            share = demand.get(item["skill"], 0)
            out.append({**item, "demand": share, "gain": item["max"] - item["points"],
                        "priority": (1 if item["required"] else 0.4) * (0.1 + share) * (1 - item["credit"])})
    return sorted(out, key=lambda x: -x["priority"])
