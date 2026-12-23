"""Turn the raw jobs into what the site needs: demand per track, and a pool of job profiles without their text.

Run: python ml/build_site_data.py
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from app import career, embed, matching, more_jobs, parsing  # noqa: E402

PER_TRACK, PER_JOB = 100, 30  # the extra jobs get fewer posts in the pool


def main():
    jobs = json.loads((ROOT / "data/raw/jobs.json").read_text(encoding="utf-8"))
    jobs += json.loads((ROOT / "data/raw/more_jobs.json").read_text(encoding="utf-8"))
    with ProcessPoolExecutor(6) as workers:
        profiles = list(workers.map(matching.job_profile, [j["text"] for j in jobs], chunksize=100))
    demand, pool, texts, used = {}, [], [], set()
    for key, track in career.JOBS.items():
        mine = [(j, p) for j, p in zip(jobs, profiles) if j["category"] == track.get("category", key)]
        for _, p in mine:
            p["skills"] = {s: v for s, v in p["skills"].items() if s not in more_jobs.IGNORE.get(key, ())}
        mine = [(j, p) for j, p in mine if p["skills"]]
        count = {}
        for _, profile in mine:
            for s in profile["skills"]:
                count[s] = count.get(s, 0) + 1
        demand[key] = {"posts": len(mine), "from": min(j["published"][:7] for j, _ in mine), "to": max(j["published"][:7] for j, _ in mine),
                       "skills": {s: round(n / len(mine), 3) for s, n in sorted(count.items(), key=lambda x: -x[1])}}
        rich = [(j, p) for j, p in mine if len(p["skills"]) >= 4 and j["id"] not in used][:PER_TRACK if key in career.TRACKS else PER_JOB]
        used |= {j["id"] for j, _ in rich}
        for j, p in rich:
            pool.append({"id": j["id"], "title": parsing.CONTACT.sub("", j["title"]).strip(), "track": key,
                         **{k: p[k] for k in ("skills", "years", "degree")}})
            texts.append(j["text"])
    np.save(ROOT / "data/job_vectors.npy", embed.Embedder().many(texts))
    (ROOT / "data/demand.json").write_text(json.dumps(demand, indent=1), encoding="utf-8")
    (ROOT / "data/jobs.json").write_text(json.dumps(pool, ensure_ascii=False), encoding="utf-8")
    for k, d in demand.items():
        print(k, d["posts"], d["from"], d["to"], list(d["skills"].items())[:12])
    print(len(pool), "jobs")


if __name__ == "__main__":
    main()
