"""Find skills in text, and say how much one skill counts towards another."""
import json
import re
from functools import lru_cache
from pathlib import Path

from .parsing import CONTACT

TAXONOMY = json.loads((Path(__file__).parents[1] / "data/taxonomy.json").read_text(encoding="utf-8"))

# How much a skill the person has counts towards the skill the job asks for.
EXACT, TOOL_TO_FIELD, ALTERNATIVE, FIELD_TO_TOOL = 1.0, 0.7, 0.5, 0.3

# These are also ordinary words, so they only count with this exact spelling.
STRICT = {"R", "Excel", "React", "REST", "rest", "Go", "BI", "bi", "ML", "ml", "ELK", "elk", "DAX", "dax", "Looker", "Oracle", "oracle",
          "Spring", "Puppet", "Chef", "Jest", "Cypress", "Playwright", "SOAP", "Flink",
          "Ruby", "Rust", "Swift", "Rails", "Unity", "Flutter", "Dart", "Sales", "SOC", "UI", "UX", "MVP", "Upwork"}


def _pattern(name):
    if re.search("[\u0600-\u06ff]", name):
        # "وبتحليل بيانات" and "تحليل البيانات" are the same skill
        words = [re.sub("^ال(?=.{3})", "", w) for w in _arabic(name).split()]
        return r"(?<!\w)(?:و|ف)?(?:ب|ك|ل)?" + r"\s+".join("(?:ال)?" + re.escape(w) for w in words) + r"(?!\w)"
    if name == "R":
        return r"(?<![\w&/.'-])R(?![\w&'./-]*\w)"
    if name == "Spring":  # the season: "Spring 2024", "Spring semester"
        return r"(?<![\w.])Spring(?![\w+#]|,?\s*(?:19|20)\d\d|\s+(?:semester|term|break|internship|season)\b)"
    if name == "Go":
        return r"(?<!\w)Go(?=\s*(?:[,;/()]|$|and\b|or\b))"
    body = re.escape(name).replace(r"\ ", r"[\s-]+")
    return rf"(?<![\w.]){body}(?![\w+#])"


def _arabic(text):
    text = re.sub("([\u0621-\u064a])(?=[A-Za-z])", r"\1 ", text)  # "وSQL" is two words
    return re.sub("[\u064b-\u0652\u0640]", "", text).translate(str.maketrans("أإآى", "اااي"))


def _build():
    """Group the names by first letter, longest first, so each word is compared with a few names only."""
    index, arabic, upper = {}, [], ("rest", "bi", "ml", "elk", "dax")
    for id_, skill in TAXONOMY.items():
        for name in {skill["en"], skill["ar"], *skill["aliases"]}:
            strict = name in STRICT
            if strict:
                name = name.upper() if name in upper else "Oracle" if name == "oracle" else name
            item = (len(name), re.compile(_pattern(name), re.M if strict else re.M | re.I), id_)
            if re.search("[\u0600-\u06ff]", name):
                arabic.append(item)
            else:
                index.setdefault(name[0].lower(), []).append(item)
    longest = lambda items: sorted(items, key=lambda x: -x[0])
    return {k: longest(v) for k, v in index.items()}, longest(arabic)


INDEX, ARABIC = _build()
WORD, ARABIC_LETTER = re.compile(r"(?<!\w)\w"), re.compile("[\u0600-\u06ff]")


def find(text):
    """Return {skill id: the exact words found}, in order. The longest name wins, so
    "machine learning algorithms" is Machine Learning and not also Algorithms."""
    text, out, end = _arabic(text), {}, 0
    for word in WORD.finditer(text):
        start = word.start()
        if start < end:
            continue
        options = ARABIC if ARABIC_LETTER.match(text, start) else INDEX.get(text[start].lower(), ())
        for _, pattern, id_ in options:
            m = pattern.match(text, start)
            if m:
                out.setdefault(id_, m.group(0))
                end = m.end()
                break
    return out


# Interest is not evidence of a skill.
INTEREST = re.compile(r"\b(?:interested in|passionate about|eager to|want(?:s|ing)? to|looking to|hope to|willing to learn)\b|مهتم|أرغب|حابب", re.I)


def cv_skills(pairs):
    """Skills with the sections they appear in and one line of evidence for each.
    Contact details are removed first: a GitHub link is not the skill Git, and evidence is saved."""
    out = {}
    for section, line in pairs:
        line = " ".join(CONTACT.sub(" ", line).split())
        if INTEREST.search(line):
            continue
        for id_ in find(line):
            item = out.setdefault(id_, {"sections": [], "evidence": line[:160]})
            if section not in item["sections"]:
                item["sections"].append(section)
                if section in ("projects", "experience") and item["sections"][0] not in ("projects", "experience"):
                    item["evidence"] = line[:160]
    return out


PREFERRED = re.compile(r"nice to have|would be (?:a |an )?(?:plus|advantage)|will be (?:a |an )?(?:plus|advantage)|preferred|is a plus|as a plus|\bbonus\b|optional|يفضل|ميزة إضافية", re.I)
SENTENCE = re.compile(r"(?<=[.!?؟;])\s+|[،,]?\s*(?=\bو?يفضل\b)")
REQUIRED_HEAD = re.compile(r"^(?:requirements?|required|must have|qualifications|responsibilities|we offer|what we offer|about|المتطلبات|المسؤوليات)\b", re.I)


def job_skills(text):
    """{skill id: 1.0 when required, 0.4 when only preferred}. A short "nice to have" line starts a preferred list."""
    out, preferred_block = {}, False
    for line in text.splitlines():
        clean = line.strip(" \t•·▪●*#-–:")
        if not clean:
            continue
        preferred = bool(PREFERRED.search(clean))
        if preferred and len(clean.split()) <= 6 and not find(clean):
            preferred_block = True
        elif REQUIRED_HEAD.match(clean):
            preferred_block = False
        for part in SENTENCE.split(clean):  # "Python is required. Docker is a plus." has both kinds
            weight = 0.4 if preferred_block or PREFERRED.search(part) else 1.0
            for id_ in find(part):
                out[id_] = max(out.get(id_, 0), weight)
    return out


@lru_cache(maxsize=None)
def _above(id_):
    """Broader skills with the share that carries up, e.g. PyTorch -> Deep Learning 0.7 -> Machine Learning 0.49."""
    out = {}
    for parent in TAXONOMY[id_]["parents"]:
        out[parent] = max(out.get(parent, 0), TOOL_TO_FIELD)
        for higher, share in _above(parent).items():
            out[higher] = max(out.get(higher, 0), share * TOOL_TO_FIELD)
    return out


@lru_cache(maxsize=None)
def credit(has, needs):
    """(share, kind) that having one skill gives towards another. Not symmetric on purpose."""
    if has == needs:
        return EXACT, "exact"
    a, b = TAXONOMY[has], TAXONOMY[needs]
    options = [(_above(has).get(needs, 0), "field")]
    if a["group"] and a["group"] == b["group"]:
        options.append((ALTERNATIVE, "alternative"))
    if has in b["parents"]:
        options.append((FIELD_TO_TOOL, "general"))
    return max(options)


def best_credit(owned, needs):
    """The strongest single skill the person has for this requirement."""
    best = max(((*credit(h, needs), h) for h in owned), default=(0, "", None), key=lambda x: x[0])
    return best if best[0] > 0 else (0, "missing", None)
