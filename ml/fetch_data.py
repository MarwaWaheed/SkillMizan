"""Download the public Djinni dataset (MIT, about 380 MB) and keep a small sample in data/raw.

Company names are not kept. Run: python ml/fetch_data.py
"""
import json
import random
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pyarrow.compute as pc
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).parents[1]))
from app.more_jobs import JOBS as MORE  # noqa: E402

RAW = Path(__file__).parents[1] / "data/raw"
URL = "https://huggingface.co/datasets/lang-uk/recruitment-dataset-{}-english/resolve/refs%2Fconvert%2Fparquet/default/train/0000.parquet"
TRACKS = ["Data Analyst", "Data Science", "Python"]
NEW = ["Data Engineer", "Business Analyst", "DevOps", "JavaScript", "Java", "QA"]
OTHERS = ["Marketing", "Design"]


def download(name):
    path = RAW / f"{name}.parquet"
    if not path.exists():
        urllib.request.urlretrieve(URL.format(name), path.with_suffix(".part"))
        path.with_suffix(".part").rename(path)
    return path


def rows(path, columns, text, wanted):
    """A random sample per category, without repeated or very short texts."""
    table = pq.read_table(path, columns=list(columns))
    out, seen, rng = [], set(), random.Random(7)
    for category, count in wanted.items():
        part = table.filter(pc.equal(table["Primary Keyword"], category)).to_pylist()
        rng.shuffle(part)
        kept = 0
        for row in part:
            key = re.sub(r"\W+", "", row[text] or "").lower()[:200]
            if kept < count and len(row[text] or "") >= 400 and key not in seen:
                seen.add(key)
                kept += 1
                out.append({new: row[old] for old, new in columns.items()})
    return out


def by_title(path, count):
    """Posts for the extra jobs, chosen by their title. Kept apart so that the evaluation sample never changes."""
    table = pq.read_table(path, columns=["id", "Position", "Long Description", "Published"])
    titles, order = table["Position"].to_pylist(), list(range(table.num_rows))
    random.Random(7).shuffle(order)
    out = []
    for key, job in MORE.items():
        pattern, seen = re.compile(job["title"], re.I), set()
        found = [i for i in order if pattern.search(titles[i] or "")][:count * 2]  # twice as many, to replace repeated posts
        for row in table.take(found).to_pylist():
            text = row["Long Description"] or ""
            start = re.sub(r"\W+", "", text).lower()[:200]
            if len(seen) < count and len(text) >= 400 and start not in seen:
                seen.add(start)
                out.append({"id": row["id"], "title": row["Position"], "text": text, "category": key, "published": row["Published"]})
    return out


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(2) as pool:
        jobs, cvs = pool.map(download, ("job-descriptions", "candidate-profiles"))
    more = by_title(jobs, 300)
    jobs = rows(jobs, {"id": "id", "Position": "title", "Long Description": "text", "Primary Keyword": "category", "Published": "published"},
                "Long Description", {**{t: 600 for t in TRACKS + NEW}, **{o: 150 for o in OTHERS}})
    cvs = rows(cvs, {"id": "id", "Position": "title", "CV": "text", "Primary Keyword": "category"}, "CV", {**{t: 300 for t in TRACKS}, **{t: 100 for t in NEW}})
    for name, data in (("jobs", jobs), ("cvs", cvs), ("more_jobs", more)):
        (RAW / f"{name}.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        print(name, len(data), {c: sum(r["category"] == c for r in data) for c in dict.fromkeys(r["category"] for r in data)})


if __name__ == "__main__":
    main()
