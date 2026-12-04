"""Read a resume PDF the way a parser does.

Everything comes from poppler's command-line tools (pdftotext, pdfinfo, pdffonts, pdfimages), so the only
dependencies are poppler-utils and the Python standard library.

The model has three layers:
  words    every word with its box, in poppler's reading order (what pdftotext prints)
  rows     words regrouped into visual lines by their vertical position, split into segments at wide gaps
           (a title on the left and its dates on the right are two segments of one row)
  doc      header rows, then sections, each holding entries (a dated heading) with bullets
"""

from __future__ import annotations

import html
import re
import statistics
import subprocess
from dataclasses import dataclass, field


def run(*cmd: str) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout


def pdfinfo(pdf: str) -> dict[str, str]:
    info = {}
    for line in run("pdfinfo", pdf).splitlines():
        key, sep, value = line.partition(":")
        if sep:
            info[key.strip()] = value.strip()
    return info


# ---------- words, rows, pages ----------

@dataclass
class Word:
    text: str
    x0: float
    y0: float
    x1: float
    y1: float
    page: int
    order: int  # position in poppler's reading order

    @property
    def h(self) -> float:
        return self.y1 - self.y0

    @property
    def cy(self) -> float:
        return (self.y0 + self.y1) / 2


@dataclass
class Segment:
    words: list[Word]

    @property
    def text(self) -> str:
        return " ".join(w.text for w in self.words)

    @property
    def x0(self) -> float:
        return self.words[0].x0

    @property
    def x1(self) -> float:
        return self.words[-1].x1


@dataclass
class Row:
    page: int
    words: list[Word]
    segments: list[Segment] = field(default_factory=list)

    @property
    def text(self) -> str:
        return " ".join(s.text for s in self.segments)

    @property
    def x0(self) -> float:
        return self.words[0].x0

    @property
    def y0(self) -> float:
        return min(w.y0 for w in self.words)

    @property
    def y1(self) -> float:
        return max(w.y1 for w in self.words)

    @property
    def height(self) -> float:
        return statistics.median(w.h for w in self.words)


@dataclass
class Page:
    number: int
    width: float
    height: float
    words: list[Word] = field(default_factory=list)
    rows: list[Row] = field(default_factory=list)


_PAGE_RE = re.compile(r'<page width="([-\d.]+)" height="([-\d.]+)">')
_WORD_RE = re.compile(r'<word xMin="([-\d.]+)" yMin="([-\d.]+)" xMax="([-\d.]+)" yMax="([-\d.]+)">(.*?)</word>')

# A gap wider than this (points) between two words on one line splits them into separate segments.
SEGMENT_GAP = 14.0


def read_pages(pdf: str) -> list[Page]:
    pages: list[Page] = []
    order = 0
    for line in run("pdftotext", "-bbox-layout", pdf, "-").splitlines():
        if m := _PAGE_RE.search(line):
            pages.append(Page(len(pages) + 1, float(m[1]), float(m[2])))
        elif (m := _WORD_RE.search(line)) and pages:
            x0, y0, x1, y1 = map(float, m.group(1, 2, 3, 4))
            pages[-1].words.append(Word(html.unescape(m[5]), x0, y0, x1, y1, pages[-1].number, order))
            order += 1
    for page in pages:
        page.rows = _build_rows(page)
    return pages


def _build_rows(page: Page) -> list[Row]:
    # A word joins the current row when their vertical extents overlap by at least half the smaller height,
    # so superscripts and subscripts (R², x₀) stay on their line instead of becoming rows of their own.
    rows: list[Row] = []
    for w in sorted(page.words, key=lambda w: (w.cy, w.x0)):
        if rows:
            r = rows[-1]
            overlap = min(w.y1, r.y1) - max(w.y0, r.y0)
            if overlap >= 0.5 * min(w.h, r.y1 - r.y0):
                r.words.append(w)
                continue
        rows.append(Row(page.number, [w]))
    for r in rows:
        r.words.sort(key=lambda w: w.x0)
        groups = [[r.words[0]]]
        for a, b in zip(r.words, r.words[1:]):
            if b.x0 - a.x1 > SEGMENT_GAP:
                groups.append([b])
            else:
                groups[-1].append(b)
        r.segments = [Segment(g) for g in groups]
    return rows


# ---------- dates ----------

MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3, "apr": 4, "april": 4,
    "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7, "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9, "oct": 10, "october": 10, "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}
_MON = (r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?"
        r"|Sept?(?:ember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?")
_DATE = rf"(?:{_MON}\s+\d{{4}}|\d{{1,2}}/\d{{4}}|(?:19|20)\d{{2}})"
_NOW = r"(?:Present|Current|Now|Ongoing|Today)"
RANGE_RE = re.compile(
    rf"(?<![\w/])(?P<start>{_DATE})\s*(?P<sep>–|—|-|to|until)\s*(?P<end>{_DATE}|{_NOW})(?![\w/])", re.I)
SINGLE_RE = re.compile(
    rf"^\s*(?P<prefix>(?:Expected|Anticipated|Exp\.|Graduating|Class of)\s+)?(?P<date>{_DATE})\s*$", re.I)


@dataclass
class DateInfo:
    text: str
    start: str
    end: str | None = None      # None for a single date
    sep: str | None = None
    expected: bool = False

    @staticmethod
    def parse(token: str) -> tuple[int, int | None] | str:
        """(year, month) with month None for a bare year, or "present"."""
        t = token.strip().rstrip(".")
        if re.fullmatch(_NOW, t, re.I):
            return "present"
        if m := re.fullmatch(r"(\d{1,2})/(\d{4})", t):
            return int(m[2]), int(m[1])
        if m := re.fullmatch(r"([A-Za-z]+)\.?\s+(\d{4})", t):
            return int(m[2]), MONTHS.get(m[1].lower())
        if re.fullmatch(r"\d{4}", t):
            return int(t), None
        return 0, None

    @staticmethod
    def style(token: str) -> str:
        t = token.strip()
        if re.fullmatch(_NOW, t, re.I):
            return "present"
        if re.fullmatch(r"\d{1,2}/\d{4}", t):
            return "MM/YYYY"
        if re.fullmatch(r"\d{4}", t):
            return "YYYY"
        word = re.match(r"[A-Za-z]+", t)[0]
        if word.lower() == "sept":
            return "Sept YYYY"
        if word.lower() == "may":
            return "Mon YYYY"  # May reads the same in both styles
        if t.split()[0].endswith("."):
            return "Mon. YYYY"
        return "Mon YYYY" if len(word) == 3 else "Month YYYY"


def find_date(row: Row) -> DateInfo | None:
    """A date range anywhere in the row, or a lone date in a short segment after the first (a right-aligned date)."""
    for seg in reversed(row.segments):
        if m := RANGE_RE.search(seg.text):
            return DateInfo(m[0], m["start"], m["end"], m["sep"])
    for i, seg in enumerate(row.segments):
        if (i > 0 or len(row.segments) == 1 and len(seg.words) <= 4) and (m := SINGLE_RE.match(seg.text)):
            return DateInfo(seg.text.strip(), m["date"], expected=bool(m["prefix"]))
    return None


# ---------- sections ----------

HEADINGS = {
    "summary": ["summary", "professional summary", "profile", "objective", "career objective", "about"],
    "education": ["education", "academic background", "education and training", "academics"],
    "experience": ["experience", "work experience", "professional experience", "employment", "employment history",
                   "work history", "relevant experience", "industry experience", "engineering experience",
                   "technical experience", "internships", "internship experience"],
    "projects": ["projects", "personal projects", "technical projects", "selected projects", "academic projects",
                 "engineering projects", "relevant projects", "project experience"],
    "skills": ["skills", "technical skills", "core competencies", "technologies", "skills and tools",
               "skills and interests", "tools and technologies", "technical proficiencies"],
    "research": ["research", "research experience", "publications", "research and publications", "patents"],
    "leadership": ["leadership", "leadership experience", "activities", "extracurriculars", "extracurricular activities",
                   "leadership and activities", "involvement", "campus involvement", "teams"],
    "volunteer": ["volunteer", "volunteering", "volunteer experience", "community service"],
    "awards": ["awards", "honors", "honors and awards", "awards and honors", "achievements", "certifications",
               "certificates", "licenses and certifications"],
    "coursework": ["coursework", "relevant coursework"],
    "other": ["interests", "languages", "hobbies", "additional information", "teaching experience"],
}


def _norm_heading(text: str) -> str:
    t = text.lower().replace("&", " and ")
    return " ".join(re.sub(r"[^a-z ]", " ", t).split())


_HEADING_LOOKUP = {_norm_heading(v): canon for canon, vs in HEADINGS.items() for v in vs}
_HEADING_LOOKUP_NOSPACE = {k.replace(" ", ""): c for k, c in _HEADING_LOOKUP.items()}

# Sections whose bullets are claims of work done (content checks apply; keywords there count as backed).
WORK_SECTIONS = {"experience", "projects", "research", "leadership", "volunteer", None}

BULLET_GLYPHS = {"•", "◦", "▪", "▫", "■", "□", "●", "○", "‣", "⁃", "–", "—", "-", "*", "·", "∙",
                 "➢", "➤", "►", "▸", "✓", "✔", "→"}
_GLUED_BULLETS = set("•◦▪■●‣➢➤►▸∙")


@dataclass
class Bullet:
    rows: list[Row]
    text_x0: float
    first_text: str
    section: "Section"
    entry: "Entry | None"

    @property
    def text(self) -> str:
        parts = [self.first_text] + [r.text for r in self.rows[1:]]
        return re.sub(r"\s+", " ", " ".join(parts)).strip()

    @property
    def lines(self) -> int:
        return len(self.rows)


@dataclass
class Entry:
    section: "Section"
    header_rows: list[Row]
    date: DateInfo | None
    bullets: list[Bullet] = field(default_factory=list)
    extra_rows: list[Row] = field(default_factory=list)

    @property
    def title(self) -> str:
        """The header row without its date."""
        r = self.header_rows[0]
        if not self.date:
            return r.text
        keep = [s.text for s in r.segments if self.date.text not in s.text]
        if not keep or len(keep) == len(r.segments):
            return r.text.replace(self.date.text, "").strip(" ,|–—-")
        return " ".join(keep)


@dataclass
class Section:
    title: str
    canonical: str | None  # None for a heading that isn't in HEADINGS
    row: Row
    rows: list[Row] = field(default_factory=list)
    entries: list[Entry] = field(default_factory=list)
    loose_rows: list[Row] = field(default_factory=list)  # rows outside any entry (e.g. skills lines)
    bullets: list[Bullet] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n".join(r.text for r in self.rows)


@dataclass
class Doc:
    pdf: str
    pages: list[Page]
    body_height: float
    header_rows: list[Row]
    sections: list[Section]
    text: str        # pdftotext default output (reading order)
    raw_text: str    # pdftotext -raw output (content-stream order)

    @property
    def rows(self) -> list[Row]:
        return [r for p in self.pages for r in p.rows]

    @property
    def entries(self) -> list[Entry]:
        return [e for s in self.sections for e in s.entries]

    @property
    def bullets(self) -> list[Bullet]:
        return [b for s in self.sections for b in s.bullets]


def _bullet_text(row: Row) -> tuple[str, float] | None:
    """The bullet's text and where it starts, if this row begins with a bullet glyph."""
    first = row.words[0].text
    if first in BULLET_GLYPHS and len(row.words) > 1:
        rest = row.words[1:]
        return " ".join(w.text for w in rest), rest[0].x0
    if len(first) > 1 and first[0] in _GLUED_BULLETS:
        return " ".join([first[1:]] + [w.text for w in row.words[1:]]), row.words[0].x0
    return None


def _heading_canon(row: Row) -> str | None:
    if len(row.segments) != 1:
        return None
    n = _norm_heading(row.text)
    return _HEADING_LOOKUP.get(n) or _HEADING_LOOKUP_NOSPACE.get(n.replace(" ", ""))


def _looks_like_heading(row: Row, body_h: float) -> bool:
    t = row.text.strip()
    if len(row.segments) != 1 or not 1 <= len(row.words) <= 5 or not t[:1].isupper():
        return False
    if re.search(r"[\d@,|/]|[:;.]$|https?|\.com", t):
        return False
    letters = [c for c in t if c.isalpha()]
    all_caps = len(letters) >= 4 and all(c.isupper() for c in letters)
    return all_caps or 1.04 * body_h <= row.height <= 1.6 * body_h


def load(pdf: str) -> Doc:
    pages = read_pages(pdf)
    heights = [w.h for p in pages for w in p.words]
    body_h = statistics.median(heights) if heights else 10.0
    text = run("pdftotext", pdf, "-")
    raw = run("pdftotext", "-raw", pdf, "-")

    all_rows = [r for p in pages for r in p.rows]
    header_rows: list[Row] = []
    sections: list[Section] = []
    # Unknown headings must look like the known ones: same height (within 3%), and all caps if those are all caps.
    # Otherwise a bold project title, a touch taller than \small bullet text, reads as a section.
    known = [r for r in all_rows[1:] if _heading_canon(r)]
    ref_h = statistics.median(r.height for r in known) if known else None
    ref_caps = bool(known) and all(r.text.upper() == r.text for r in known)

    def unknown_heading(row: Row) -> bool:
        if not _looks_like_heading(row, body_h):
            return False
        if ref_h is None:
            return True
        return abs(row.height - ref_h) <= 0.03 * ref_h and (not ref_caps or row.text.upper() == row.text)

    for i, row in enumerate(all_rows):
        if i == 0:  # the name
            header_rows.append(row)
            continue
        canon = _heading_canon(row)
        if canon or unknown_heading(row):
            sections.append(Section(row.text.strip(), canon, row))
        elif not sections:
            header_rows.append(row)
        else:
            sections[-1].rows.append(row)

    for sec in sections:
        _build_entries(sec)
    return Doc(pdf, pages, body_h, header_rows, sections, text, raw)


def _build_entries(sec: Section) -> None:
    entry: Entry | None = None
    bullet: Bullet | None = None
    rows = sec.rows
    for i, row in enumerate(rows):
        bt = _bullet_text(row)
        if bt:
            bullet = Bullet([row], bt[1], bt[0], sec, entry)
            sec.bullets.append(bullet)
            if entry:
                entry.bullets.append(bullet)
            continue
        if bullet and row.page == bullet.rows[-1].page and abs(row.x0 - bullet.text_x0) <= 4 \
                and row.y0 - bullet.rows[-1].y1 < 1.2 * bullet.rows[-1].height and not find_date(row):
            bullet.rows.append(row)
            continue
        bullet = None
        date = find_date(row)
        next_is_bullet = i + 1 < len(rows) and _bullet_text(rows[i + 1]) is not None
        if date:
            entry = Entry(sec, [row], date)
            sec.entries.append(entry)
        elif entry and not entry.bullets:
            entry.header_rows.append(row)  # second header line: organization, location, tech used
        elif entry and next_is_bullet and len(row.segments) == 1 and sec.canonical in ("experience", None):
            entry.extra_rows.append(row)   # a group label inside one role
        elif sec.canonical not in ("skills", "summary", "coursework", "other") and (
                next_is_bullet or len(row.segments) > 1 or (i + 1 < len(rows) and not _bullet_text(rows[i + 1])
                                                            and not find_date(rows[i + 1]) and entry is None)):
            entry = Entry(sec, [row], None)  # an undated heading, e.g. a project without dates
            sec.entries.append(entry)
        else:
            sec.loose_rows.append(row)


# ---------- contact ----------

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE_RE = re.compile(r"(?<![\w/])(?:\+\d{1,3}[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}(?!\w)")
URL_RE = re.compile(r"(?<![@\w.])(?:https?://)?(?:www\.)?(?:[a-z0-9-]+\.)+[a-z]{2,}(?:/[\w./%-]*)?", re.I)
LOCATION_RE = re.compile(
    r"\b(?:Remote|[A-Z][A-Za-z.'-]+(?: [A-Z][A-Za-z.'-]+)*, ?(?:[A-Z]{2}|[A-Z][a-z]+(?: [A-Z][a-z]+)*))\b")


def contact(doc: Doc) -> dict:
    rows = doc.header_rows or doc.rows[:4]
    name = rows[0].text.strip() if rows else ""
    text = "\n".join(r.text for r in rows[1:])
    emails = EMAIL_RE.findall(text)
    no_email = EMAIL_RE.sub(" ", text)
    urls = [u for u in URL_RE.findall(no_email) if "." in u]
    pieces = re.split(r"\s*[|•·◦⋄♦—]\s*|\n", no_email)
    location = next((p.strip() for p in pieces
                     if LOCATION_RE.fullmatch(p.strip()) and not URL_RE.search(p)), None)
    phone = PHONE_RE.search(no_email)
    return {
        "name": name,
        "email": emails[0] if emails else None,
        "phone": phone[0] if phone else None,
        "location": location,
        "links": urls,
        "header_text": text,
    }
