"""Read a CV or a job post: text, sections, years of experience, education, quality checks."""
import io
import re
from datetime import date

MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_PAGES = 10
MAX_TEXT = 20_000
MIN_JOB = 30

SECTIONS = {
    "summary": r"summary|profile|about me|objective|نبذة|ملخص|الهدف",
    "experience": r"(?:work |professional |practical )?experience|employment(?: history)?|internships?|training|الخبرات?|خبرات|التدريب",
    "projects": r"(?:personal |academic |graduation |selected )?projects?|المشاريع|مشاريع|مشروع التخرج",
    "education": r"education|academic background|التعليم|المؤهلات",
    "skills": r"(?:technical |core |key )?skills|technologies|tools|المهارات|مهارات",
    "certificates": r"certificat(?:es|ions?)|courses|الشهادات|الدورات|دورات",
    "other": r"languages|interests|references|hobbies|volunteer(?:ing)?|اللغات|الهوايات",
}
HEADING = re.compile("|".join(f"(?P<{k}>{v})" for k, v in SECTIONS.items()), re.I)
CONTACT = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+|https?://\S+|(?:www\.|linkedin\.com|github\.com)\S*|\+?\d[\d ()-]{8,}\d", re.I)
WEAK = re.compile(r"\b(?:responsible for|worked on|helped with|duties included)\b|مسؤول عن|ساعدت في", re.I)


class BadInput(Exception):
    """Holds a code. The page has the wording for each code in Arabic and English."""


def file_to_text(data):
    if len(data) > MAX_FILE_BYTES:
        raise BadInput("file_big")
    if data.startswith(b"%PDF-"):
        text = _pdf(data)
    elif data.startswith(b"PK"):
        text = _docx(data)
    else:
        raise BadInput("file_type")
    if len(text.strip()) < 50:
        raise BadInput("file_scan")
    if len(text) > MAX_TEXT:
        raise BadInput("cv_long")
    return text


def _pdf(data):
    from pypdf import PdfReader
    try:
        reader = PdfReader(io.BytesIO(data))
        locked, pages = reader.is_encrypted, 0 if reader.is_encrypted else len(reader.pages)
        text = "" if locked or pages > MAX_PAGES else "\n".join(p.extract_text() or "" for p in reader.pages)
    except Exception as exc:  # pypdf raises many types on damaged files
        raise BadInput("file_broken") from exc
    if locked:
        raise BadInput("file_locked")
    if pages > MAX_PAGES:
        raise BadInput("file_pages")
    return text


def _docx(data):
    import zipfile
    from docx import Document
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if sum(i.file_size for i in z.infolist()) > 30_000_000:  # a small file can unpack to a huge one
                raise BadInput("file_big")
        doc = Document(io.BytesIO(data))
        cells = [c.text for t in doc.tables for r in t.rows for c in r.cells]
        return "\n".join([p.text for p in doc.paragraphs] + cells)
    except BadInput:
        raise
    except Exception as exc:
        raise BadInput("file_broken") from exc


def check_job(text):
    if not isinstance(text, str) or len(text.strip()) < MIN_JOB:
        raise BadInput("job_short")
    if len(text) > MAX_TEXT:
        raise BadInput("job_long")
    return text


def sections(text):
    """Split the text into (section, line) pairs. Lines before the first heading are 'header'."""
    current, out = "header", []
    for line in text.splitlines():
        line = line.strip(" \t•·▪●*-–|")
        if not line:
            continue
        head = HEADING.fullmatch(line.rstrip(" :").strip())
        if head:
            current = head.lastgroup
        else:
            out.append((current, line))
    return out


def _spans(lines):
    """Years covered by date ranges such as 2021 - 2023, counting overlaps once."""
    today, covered = date.today().year, set()
    for line in lines:
        for start, end in re.findall(r"\b((?:19|20)\d\d)\s*(?:-|–|—|to|إلى|حتى)\s*((?:19|20)\d\d|present|now|current|الآن|حتى الآن)", line, re.I):
            last = int(end) if end.isdigit() else today
            covered |= set(range(int(start), min(last, today)))
    return len(covered)


YEARS = re.compile(r"(\d{1,2})(?:[.,]\d)?\s*\+?\s*(?:-|–|to)?\s*\d{0,2}\s*\+?\s*(?:years?|yrs?|سنوات|سنين|سنة)", re.I)


def cv_years(pairs):
    stated = [int(n) for s, line in pairs if s != "education" for n in YEARS.findall(line) if re.search(r"experience|exp\b|خبرة", line, re.I)]
    return max([_spans([l for s, l in pairs if s == "experience"])] + [n for n in stated if n < 40])


def job_years(text):
    text = re.sub("سنتين|عامين", "2 سنة", text)
    found = [int(n) for line in text.splitlines() for n in YEARS.findall(line) if re.search(r"experience|exp\b|خبرة", line, re.I)]
    found = [n for n in found if n <= 15]
    return found[0] if found else None


DEGREES = [(3, r"\bph\.?d|doctorate|دكتوراه"), (2, r"\bmaster'?s?\b|\bm\.?sc\b|ماجستير"),
           (1, r"\bbachelor|\bb\.?sc\b|\bdegree\b|undergraduate|faculty of|university|بكالوريوس|كلية|جامعة|ليسانس")]


def degree(text):
    return next((level for level, pattern in DEGREES if re.search(pattern, text, re.I)), 0)


def job_degree(text):
    """The lowest degree the post accepts, or None when it does not ask for one."""
    levels = [level for level, pattern in DEGREES if re.search(pattern.replace("|university", ""), text, re.I)]
    return min(levels) if levels else None


def context_text(pairs):
    """The part used for meaning: no contact details, no education, no name line."""
    kept = [CONTACT.sub(" ", line) for i, (section, line) in enumerate(pairs)
            if section not in ("education", "other") and not (i == 0 and len(line.split()) <= 5)]
    return "\n".join(kept)


def quality(text, pairs):
    """Checks a reader or an ATS would care about. Each is (code, passed, evidence)."""
    names, words = {s for s, _ in pairs}, len(text.split())
    weak = WEAK.search(text)
    return [{"code": code, "ok": bool(ok), "evidence": evidence} for code, ok, evidence in (
        ("contact", re.search(r"[\w.+-]+@[\w-]+\.\w+", text), ""),
        ("links", re.search(r"github\.com|gitlab\.com|linkedin\.com|behance|kaggle\.com", text, re.I), ""),
        ("sections", len(names & {"experience", "projects", "education", "skills"}) >= 3, ""),
        ("projects", "projects" in names, ""),
        ("numbers", re.search(r"\d+(?:\.\d+)?\s*[%٪]|\b\d[\d,]*\+?\s*(?:users|customers|records|rows|hours|requests|students|مستخدم|عميل|ساعة)", text, re.I), ""),
        ("verbs", not weak, weak.group(0) if weak else ""),
        ("length", 120 <= words <= 900, str(words)),
    )]
