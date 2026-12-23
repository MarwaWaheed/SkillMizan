"""Checks the state a visitor's browser sends: track, CV skills and score history.

It comes from outside, so only known skills, plain numbers and short texts get through.
"""
import json
import math

from . import career
from .parsing import BadInput
from .skills import TAXONOMY

MAX_HISTORY = 100
VECTOR = 384


def _text(value, limit=400):
    if not isinstance(value, str):
        raise ValueError
    return value[:limit]


def _number(value, low, high):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError
    return min(max(value, low), high)


def _some(value, high):
    return None if value is None else _number(value, 0, high)


def _cv(cv):
    vector = cv.get("vector")
    if vector is not None:
        vector = [_number(x, -1, 1) for x in vector]
        if len(vector) != VECTOR:
            raise ValueError
    found = {s: {"sections": [_text(x, 20) for x in i["sections"]][:10] or ["other"], "evidence": _text(i["evidence"])}
             for s, i in cv["skills"].items() if s in TAXONOMY}
    if not found:
        raise ValueError
    return {"skills": found, "years": _some(cv["years"], 60), "degree": _some(cv["degree"], 10),
            "quality": [{"code": _text(q["code"], 20), "ok": bool(q["ok"]), "evidence": _text(q.get("evidence") or "")} for q in cv["quality"][:20]],
            "sections": [_text(x, 20) for x in cv["sections"]][:20], "vector": vector}


def _history(items):
    return [{"at": _number(h["at"], 0, 1e11), "track": h["track"], "reason": h["reason"], "score": _number(h["score"], 0, 100)}
            for h in items[-MAX_HISTORY:] if h["track"] in career.JOBS and (h["reason"] in ("cv", "track") or h["reason"] in TAXONOMY)]


def check(state):
    try:
        if state["track"] not in career.JOBS:
            raise ValueError
        return {"track": state["track"], "cv": _cv(state["cv"]), "history": _history(state["history"])}
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise BadInput("no_cv") from exc


def check_history(text):
    """The history sent with a new CV. A damaged one only means starting again."""
    try:
        return _history(json.loads(text))
    except (KeyError, TypeError, ValueError, AttributeError, RecursionError):
        return []
