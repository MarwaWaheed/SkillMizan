"""Local storage (SQLite). The CV file and its full text are never saved."""
import json
import sqlite3
import time
from contextlib import closing
from pathlib import Path

PATH = Path(__file__).parents[1] / "data/local.db"


def _open(path=None):
    db = sqlite3.connect(path or PATH)
    db.executescript("""
      CREATE TABLE IF NOT EXISTS profile (id TEXT PRIMARY KEY, track TEXT, cv TEXT);
      CREATE TABLE IF NOT EXISTS snapshot (n INTEGER PRIMARY KEY, id TEXT, at REAL, track TEXT, reason TEXT, score REAL, parts TEXT);
    """)
    return db


def save(user, track, cv, reason, readiness):
    with closing(_open()) as db, db:
        db.execute("INSERT INTO profile VALUES (?,?,?) ON CONFLICT(id) DO UPDATE SET track=excluded.track, cv=excluded.cv", (user, track, json.dumps(cv)))
        db.execute("INSERT INTO snapshot (id, at, track, reason, score, parts) VALUES (?,?,?,?,?,?)",
                   (user, time.time(), track, reason, readiness["score"], json.dumps(readiness["parts"])))


def load(user):
    with closing(_open()) as db:
        row = db.execute("SELECT track, cv FROM profile WHERE id=?", (user,)).fetchone()
        return (row[0], json.loads(row[1])) if row else None


def history(user):
    with closing(_open()) as db:
        rows = db.execute("SELECT at, track, reason, score, parts FROM snapshot WHERE id=? ORDER BY n", (user,)).fetchall()
    return [{"at": a, "track": t, "reason": r, "score": s, "parts": json.loads(p)} for a, t, r, s, p in rows]


def forget(user):
    with closing(_open()) as db, db:
        db.execute("DELETE FROM profile WHERE id=?", (user,))
        db.execute("DELETE FROM snapshot WHERE id=?", (user,))
