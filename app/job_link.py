"""Reads a job post from a public link: first the schema.org JobPosting data that
many sites publish for search engines, then the visible text of the page.

The link comes from a visitor, so the server must not be tricked into opening
internal addresses: https only, public IPv4 only, the checked address is the one
connected to, and every redirect is checked again. LinkedIn is never fetched
because its terms do not allow automated reading.
"""
import html
import http.client
import ipaddress
import json
import re
import socket
import ssl
import time
import zlib
from html.parser import HTMLParser
from urllib.parse import quote, urljoin, urlsplit

from .parsing import MAX_TEXT, MIN_JOB, BadInput

MAX_PAGE = 3 * 1024 * 1024
DEADLINE = 12  # seconds for everything, redirects included
MAX_REDIRECTS = 3
JOB_WORDS = re.compile(
    r"requirements|qualifications|responsibilities|experience|what you.ll do|المتطلبات|المسؤوليات|المؤهلات|خبرة", re.I)
TLS = ssl.create_default_context()


class PinnedConnection(http.client.HTTPSConnection):
    """Connects to the address we checked, so DNS cannot change in between."""

    def __init__(self, host, address, timeout):
        super().__init__(host, 443, timeout=timeout, context=TLS)
        self._address = address

    def connect(self):
        raw = socket.create_connection((self._address, 443), self.timeout)
        self.sock = TLS.wrap_socket(raw, server_hostname=self.host)


def _is_linkedin(host):
    return any(host == d or host.endswith("." + d) for d in ("linkedin.com", "lnkd.in"))


def _check(url):
    """Return (host, public address, path) or raise BadInput."""
    try:
        parts = urlsplit(url)
        host, port = (parts.hostname or "").rstrip(".").encode("idna").decode().lower(), parts.port
    except (ValueError, UnicodeError) as exc:
        raise BadInput("link_bad") from exc
    if parts.scheme != "https" or not host or port not in (None, 443) or parts.username or parts.password:
        raise BadInput("link_https")
    if _is_linkedin(host):
        raise BadInput("link_linkedin")
    try:
        found = {i[4][0] for i in socket.getaddrinfo(host, 443, socket.AF_INET, socket.SOCK_STREAM)}
    except OSError as exc:
        raise BadInput("link_host") from exc
    addresses = [ipaddress.ip_address(a) for a in found]
    if not addresses or any(not a.is_global or a.is_multicast for a in addresses):
        raise BadInput("link_blocked")
    path = quote(parts.path or "/", safe="/%:@!$&'()*+,;=~-._")
    if parts.query:
        path += "?" + quote(parts.query, safe="/%:@!$&'()*+,;=~-._?[]")
    return host, str(addresses[0]), path


def _get(host, address, path, deadline):
    """One request. Returns (status, redirect location, body)."""
    connection = PinnedConnection(host, address, timeout=5)
    try:
        connection.request("GET", path, headers={
            "User-Agent": "Mozilla/5.0 (compatible; SkillMizan/1.0)",
            "Accept": "text/html", "Accept-Encoding": "gzip",
        })
        response = connection.getresponse()
        if response.status != 200:
            return response.status, response.getheader("Location"), b""
        gzipped = (response.getheader("Content-Encoding") or "").lower() == "gzip"
        unzip = zlib.decompressobj(31) if gzipped else None
        body = b""
        while chunk := response.read1(65536):
            body += unzip.decompress(chunk, MAX_PAGE + 1) if unzip else chunk
            if len(body) > MAX_PAGE or time.monotonic() > deadline:
                raise BadInput("page_slow")
        return 200, None, body
    finally:
        connection.close()


class _Scripts(HTMLParser):
    """Collects the JSON-LD blocks of a page."""

    def __init__(self):
        super().__init__()
        self.blocks, self._inside = [], False

    def handle_starttag(self, tag, attrs):
        if tag == "script" and (dict(attrs).get("type") or "").strip().lower() == "application/ld+json":
            self._inside = True
            self.blocks.append("")

    def handle_endtag(self, tag):
        if tag == "script":
            self._inside = False

    def handle_data(self, data):
        if self._inside:
            self.blocks[-1] += data


class _Text(HTMLParser):
    BREAKS = {"p", "br", "li", "div", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "tr"}

    def __init__(self):
        super().__init__()
        self.out = []

    def handle_starttag(self, tag, attrs):
        if tag in self.BREAKS:
            self._add("\n- " if tag == "li" else "\n")

    def handle_endtag(self, tag):
        if tag in self.BREAKS:
            self._add("\n")

    def handle_data(self, data):
        self._add(data)

    def _add(self, text):
        self.out.append(text)


class _Page(_Text):
    """Visible text of a page, and separately the part inside <main> or <article>."""
    SKIP = {"script", "style", "noscript", "template", "svg", "nav", "header", "footer", "form", "button", "select"}

    def __init__(self):
        super().__init__()
        self.main, self._skip, self._in_main = [], 0, 0

    def handle_starttag(self, tag, attrs):
        self._skip += tag in self.SKIP
        self._in_main += tag in ("main", "article")
        super().handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self._skip = max(0, self._skip - 1)
        if tag in ("main", "article"):
            self._in_main = max(0, self._in_main - 1)
        super().handle_endtag(tag)

    def handle_data(self, data):
        if not self._skip:
            self._add(data)

    def _add(self, text):
        self.out.append(text)
        if self._in_main:
            self.main.append(text)


def _tidy(text):
    lines = (re.sub(r"[^\S\n]+", " ", line).strip() for line in text.split("\n"))
    return "\n".join(line for line in lines if line not in ("", "-"))


def _visible_text(page):
    parser = _Page()
    parser.feed(page)
    parser.close()
    for text in (_tidy("".join(parser.main)), _tidy("".join(parser.out))):
        if len(text) >= 300 and JOB_WORDS.search(text):
            return text
    return ""


def _plain(value):
    if isinstance(value, list):
        return "\n".join(filter(None, map(_plain, value)))
    if isinstance(value, dict):
        return _plain(value.get("description") or value.get("name"))
    if not isinstance(value, str):
        return ""
    parser = _Text()
    parser.feed(html.unescape(value))  # descriptions are often escaped HTML
    parser.close()
    return _tidy("".join(parser.out))


def _find_posting(data, depth=0):
    if depth > 6:
        return None
    if isinstance(data, dict):
        kinds = data.get("@type")
        if "JobPosting" in (kinds if isinstance(kinds, list) else [kinds]):
            return data
        data = list(data.values())
    if isinstance(data, list):
        for value in data:
            found = _find_posting(value, depth + 1)
            if found:
                return found
    return None


def extract(page):
    parser = _Scripts()
    parser.feed(page)
    for block in parser.blocks:
        try:
            posting = _find_posting(json.loads(block, strict=False))
        except (ValueError, RecursionError):
            continue
        if posting:
            fields = ("title", "hiringOrganization", "description", "responsibilities",
                      "qualifications", "experienceRequirements", "skills")
            job = "\n\n".join(filter(None, (_plain(posting.get(f)) for f in fields)))
            if len(job) >= MIN_JOB:
                return job
    return _visible_text(page)


def read_job(url):
    if not isinstance(url, str) or not url.strip() or len(url) > 2000:
        raise BadInput("link_empty")
    url, deadline = url.strip(), time.monotonic() + DEADLINE
    try:
        for _ in range(MAX_REDIRECTS + 1):
            status, location, body = _get(*_check(url), deadline)
            if status not in (301, 302, 303, 307, 308) or not location:
                break
            if time.monotonic() > deadline:
                raise BadInput("page_slow")
            url = urljoin(url, location)
        else:
            raise BadInput("page_failed")
    except (OSError, http.client.HTTPException, zlib.error) as exc:
        raise BadInput("page_failed") from exc
    if status in (404, 410):
        raise BadInput("job_gone")
    if status != 200:
        raise BadInput("page_denied")
    job = extract(body.decode("utf-8", "replace"))
    if len(job) < MIN_JOB:
        raise BadInput("no_job")
    if len(job) > MAX_TEXT:
        raise BadInput("job_long")
    return job
