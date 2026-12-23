"""Compare the ranking systems on held-out CVs and write data/evaluation.json and data/calibration.json.

Weak labels: a job from the CV's own category is relevant. Titles and categories are never given to a
system, and track names inside the text are masked. Run: python ml/evaluate.py
"""
import hashlib
import json
import random
import re
import sys
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from app import embed, matching, parsing, skills  # noqa: E402

TRACKS = ["Data Analyst", "Data Science", "Python"]
MASK = re.compile(r"\b(?:data|business|product|bi|web|ml|machine learning|python|java|front[- ]?end|back[- ]?end|full[- ]?stack|software|devops|qa)"
                  r"[ /-]+(?:analysts?|scientists?|science|developers?|engineers?|programmers?)\b", re.I)
SAME, OTHER = 10, 40
SYSTEMS = {
    "B0": "Exact skill names", "B1": "TF-IDF + cosine", "B2": "Embedding + cosine",
    "M1": "Skill dictionary, exact", "M2": "M1 + partial credit", "M3": "M2 + meaning (tuned)",
}


def vectors(name, texts):
    """Saved between runs. The file name depends on the texts, so changed texts are never given old vectors."""
    path = ROOT / f"data/raw/{name}-{hashlib.sha256(json.dumps(texts).encode()).hexdigest()[:12]}.npy"
    if path.exists():
        return np.load(path)
    found = embed.Embedder().many(texts)
    np.save(path, found)
    return found


def lists(cvs, jobs, seed):
    """50 jobs per CV: 10 from its category, 40 from the others (half of them from the two close tracks)."""
    rng, out = random.Random(seed), []
    for cv in cvs:
        near = [j for j in jobs if jobs[j]["category"] in TRACKS and jobs[j]["category"] != cv["category"]]
        far = [j for j in jobs if jobs[j]["category"] not in TRACKS]
        same = [j for j in jobs if jobs[j]["category"] == cv["category"]]
        out.append(rng.sample(same, SAME) + rng.sample(near, OTHER // 2) + rng.sample(far, OTHER // 2))
    return out


def ndcg(scores, k=10):
    """The first SAME items are the relevant ones. Ties get the average of their possible positions."""
    scores = np.asarray(scores)
    better = (scores[None, :] > scores[:, None]).sum(1)
    equal = (scores[None, :] == scores[:, None]).sum(1)
    gain = np.where(np.arange(1, len(scores) + 1) <= k, 1 / np.log2(np.arange(2, len(scores) + 2)), 0)
    total = np.concatenate([[0], np.cumsum(gain)])
    return sum((total[b + e] - total[b]) / e for b, e in zip(better[:SAME], equal[:SAME])) / total[min(k, SAME)]


def interval(values, rng):
    means = np.asarray(values)[rng.integers(0, len(values), (2000, len(values)))].mean(1)
    return [round(float(x), 3) for x in (np.mean(values), *np.percentile(means, [2.5, 97.5]))]


def skill_score(cv, job, partial):
    result = matching.match(cv, {**job, "years": None, "degree": None}, partial=partial)
    return result["score"] if result else 0.0


def new_tracks(jobs, cvs, weight, low, high):
    """The six later tracks. Nothing is tuned here: the weight and the scale come from the first three.
    Each CV gets 50 jobs: 10 of its track and 5 of each other track."""
    mask = re.compile(MASK.pattern.replace("(?:data|", "(?:data|javascript|node(?:\\.?js)?|react|test|automation|", 1), re.I)
    count, pool = {}, []
    for job in jobs:
        count[job["category"]] = count.get(job["category"], 0) + 1
        if count[job["category"]] <= 60 and job["category"] not in ("Marketing", "Design"):
            pool.append(job)
    for row in pool + cvs:
        row["text"] = mask.sub("specialist", row["text"])
    job_vec, cv_vec = vectors("new_job_vectors", [j["text"] for j in pool]), vectors("new_cv_vectors", [c["text"] for c in cvs])
    tfidf = TfidfVectorizer(stop_words="english", sublinear_tf=True, min_df=2).fit([j["text"] for j in pool])
    job_tf, cv_tf = tfidf.transform([j["text"] for j in pool]), tfidf.transform([c["text"] for c in cvs])
    job_skills = [{"skills": skills.job_skills(j["text"])} for j in pool]
    groups, rng = {}, random.Random(4)
    for i, job in enumerate(pool):
        groups.setdefault(job["category"], []).append(i)
    values = {}
    for c, cv in enumerate(cvs):
        own = {"skills": skills.cv_skills(parsing.sections(cv["text"])), "years": 0, "degree": 0}
        options = rng.sample(groups[cv["category"]], SAME) + [i for g in groups if g != cv["category"] for i in rng.sample(groups[g], 5)]
        partial = np.array([skill_score(own, job_skills[i], True) for i in options])
        meaning = np.clip((job_vec[options] @ cv_vec[c] - low) / (high - low), 0, 1)
        row = values.setdefault(cv["category"], {"B1": [], "M3": []})
        row["B1"].append(ndcg((job_tf[options] @ cv_tf[c].T).toarray().ravel()))
        row["M3"].append(ndcg((1 - weight) * partial / 100 + weight * meaning))
    boot = np.random.default_rng(0)
    return {"cvs": len(cvs), "tracks": [{"category": k, **{s: interval(v, boot) for s, v in row.items()}} for k, row in values.items()]}


def main():
    jobs = json.loads((ROOT / "data/raw/jobs.json").read_text(encoding="utf-8"))
    # The file is already shuffled inside each category, so the first rows are a random sample.
    jobs_all, count, pool = jobs, {}, []
    for job in jobs:
        count[job["category"]] = count.get(job["category"], 0) + 1
        if count[job["category"]] <= (240 if job["category"] in TRACKS else 80):
            pool.append(job)
    jobs = pool
    cvs = json.loads((ROOT / "data/raw/cvs.json").read_text(encoding="utf-8"))
    main_cvs, extra_cvs = [c for c in cvs if c["category"] in TRACKS], [c for c in cvs if c["category"] not in TRACKS]
    every_job, cvs = jobs_all, main_cvs
    new_tracks_input = ([dict(j) for j in every_job], [dict(c) for c in extra_cvs])
    for row in jobs + cvs:
        row["text"] = MASK.sub("specialist", row["text"])
    job_vec, cv_vec = vectors("job_vectors", [j["text"] for j in jobs]), vectors("cv_vectors", [c["text"] for c in cvs])
    job_skills = [{"skills": skills.job_skills(j["text"])} for j in jobs]
    cv_skills = [{"skills": skills.cv_skills(parsing.sections(c["text"])), "years": 0, "degree": 0} for c in cvs]
    tfidf = TfidfVectorizer(stop_words="english", sublinear_tf=True, min_df=2)

    # Validation and test never share a CV or a job.
    rng = random.Random(1)
    def split(rows, share):
        parts = ({}, {})
        for category in dict.fromkeys(r["category"] for r in rows):
            index = [i for i, r in enumerate(rows) if r["category"] == category]
            rng.shuffle(index)
            cut = round(len(index) * share)
            for part, chosen in zip(parts, (index[:cut], index[cut:])):
                part.update({i: rows[i] for i in chosen})
        return parts
    val_cv, test_cv = split(cvs, 1 / 3)
    val_job, test_job = split(jobs, 1 / 3)
    tfidf.fit([r["text"] for r in [*val_cv.values(), *val_job.values()]])
    job_tf, cv_tf = tfidf.transform([j["text"] for j in jobs]), tfidf.transform([c["text"] for c in cvs])
    literal = [{s for s in j["skills"] if re.search(rf"(?<!\w){re.escape(skills.TAXONOMY[s]['en'])}(?!\w)", jobs[i]["text"], re.I)}
               for i, j in enumerate(job_skills)]

    def score(chosen_cvs, chosen_jobs, seed):
        out = []
        for (c, cv), options in zip(chosen_cvs.items(), lists(chosen_cvs.values(), chosen_jobs, seed)):
            text = cvs[c]["text"].lower()
            named = lambda s: re.search(rf"(?<!\w){re.escape(skills.TAXONOMY[s]['en'].lower())}(?!\w)", text)
            out.append({
                "B0": [sum(bool(named(s)) for s in literal[j]) / max(len(literal[j]), 1) for j in options],
                "B1": (job_tf[options] @ cv_tf[c].T).toarray().ravel(),
                "B2": job_vec[options] @ cv_vec[c],
                "M1": [skill_score(cv_skills[c], job_skills[j], False) for j in options],
                "M2": [skill_score(cv_skills[c], job_skills[j], True) for j in options],
            })
        return out

    val, test = score(val_cv, val_job, 2), score(test_cv, test_job, 3)
    low, high = np.percentile(np.concatenate([r["B2"] for r in val]), [5, 95])
    meaning = lambda r: np.clip((np.asarray(r["B2"]) - low) / (high - low), 0, 1)
    mix = lambda r, w: (1 - w) * np.asarray(r["M2"]) / 100 + w * meaning(r)
    tuning = {w: float(np.mean([ndcg(mix(r, w)) for r in val])) for w in (0, .1, .2, .27, .4, .5, .6, .7, .8, .9, 1)}
    best = max(tuning, key=tuning.get)
    for r in test:
        r["M3"] = mix(r, best)

    boot, each = np.random.default_rng(0), {s: np.array([ndcg(r[s]) for r in test]) for s in SYSTEMS}
    groups = np.array([c["category"] for c in test_cv.values()])
    report = {
        "cvs": len(test), "jobs": len(test_job), "list": SAME + OTHER, "random": round(SAME / (SAME + OTHER), 2),
        "systems": [{"id": s, "name": n, "ndcg": interval(each[s], boot),
                     "tracks": {t: round(float(each[s][groups == t].mean()), 3) for t in TRACKS}} for s, n in SYSTEMS.items()],
        "differences": [{"pair": f"{a} - {b}", "value": interval(each[a] - each[b], boot)}
                        for a, b in (("M2", "M1"), ("M2", "B0"), ("M2", "B1"), ("M2", "B2"), ("M3", "M2"), ("M3", "B1"), ("M3", "B2"))],
        "meaning_weight": best, "tuning": {str(k): round(v, 3) for k, v in tuning.items()},
        "no_skills": {"cvs": sum(not c["skills"] for c in cv_skills), "jobs": sum(not j["skills"] for j in job_skills)},
    }
    report["new_tracks"] = new_tracks(*new_tracks_input, best, low, high)
    (ROOT / "data/evaluation.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    (ROOT / "data/calibration.json").write_text(json.dumps({"low": float(low), "high": float(high)}), encoding="utf-8")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
