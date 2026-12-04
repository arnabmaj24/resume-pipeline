"""Stage 2, extract: does clean text come out, in the right order, from a single column?

pdftotext's default mode follows poppler's reading-order analysis; -raw follows the order text was written into
the PDF, which is closer to what simpler parsers see. Both have to read correctly.
"""

import re

TITLE = "the text a parser pulls out"

BAD_CHARS = {
    "ligature glyph (ﬁ, ﬂ...)": re.compile(r"[ﬀ-ﬆ]"),
    "replacement character �": re.compile(r"�"),
    "private-use glyph (icon font)": re.compile(r"[-]"),
    "control character": re.compile(r"[\x00-\x08\x0b\x0e-\x1f]"),
}


def _context(text, m, width=18):
    s = text[max(0, m.start() - width):m.end() + width]
    return " ".join(s.split())


def _line_index(lines, needle, start=0):
    for i in range(start, len(lines)):
        if needle in lines[i]:
            return i
    return None


def run_stage(rep, ctx):
    doc = ctx.doc
    text = doc.text

    bad = []
    for label, rx in BAD_CHARS.items():
        hits = list(rx.finditer(text))
        if hits:
            bad.append(f"{len(hits)} {label}, e.g. \"{_context(text, hits[0])}\"")
    if bad:
        rep.add("FAIL", "extract.characters", "extracted text has broken characters: keywords next to them won't match", bad)
    else:
        rep.add("PASS", "extract.characters", "text extracts cleanly (no ligature, icon or replacement glyphs)")

    spaced = re.findall(r"(?<!\w)(?:[A-Za-z] ){4,}[A-Za-z](?!\w)", text)
    if spaced:
        rep.add("WARN", "extract.letter_spacing", "letter-spaced text extracts as separate letters", spaced[:5])

    # Line-end hyphens, read from the word boxes: pdftotext's default mode quietly rejoins them, many parsers don't.
    hyphens = []
    for p in doc.pages:
        for a, b in zip(p.rows, p.rows[1:]):
            for sa in a.segments:
                last = sa.words[-1].text
                if not re.fullmatch(r"[A-Za-z]{2,}-", last):
                    continue
                # the continuation starts near the same left edge (a column, or a bullet's hanging indent)
                nxt = [sb for sb in b.segments if abs(sb.x0 - sa.x0) <= 40]
                if nxt and re.match(r"[a-z]", nxt[0].words[0].text):
                    hyphens.append(f"{last}{nxt[0].words[0].text}")
    if hyphens:
        rep.add("WARN", "extract.hyphenation", "words split across lines by LaTeX hyphenation: a parser may read two "
                "half-words and miss the keyword (\\hyphenpenalty=10000 in the preamble stops it)", hyphens[:8])

    # Two columns: several rows where both sides of a wide gap carry real text (not a date or a city).
    wide = [r for r in doc.rows if sum(len(s.words) >= 5 for s in r.segments) >= 2]
    if len(wide) >= 3:
        rep.add("FAIL", "extract.columns", f"{len(wide)} rows look like two columns side by side: "
                "many parsers read straight across and interleave them", [r.text[:90] for r in wide[:3]])
    else:
        rep.add("PASS", "extract.columns", "single-column layout")

    # Reading order: section headings must come out in the order they appear on the page.
    titles = [s.title for s in doc.sections]
    for mode, body in (("default", text), ("raw", doc.raw_text)):
        lines = [l.strip() for l in body.splitlines() if l.strip()]
        found = [(t, _line_index(lines, t)) for t in titles]
        positions = [i for _, i in found if i is not None]
        if positions != sorted(positions):
            order = [t for t, _ in sorted((f for f in found if f[1] is not None), key=lambda f: f[1])]
            rep.add("FAIL", f"extract.order_{mode}", f"sections come out of order in {mode} extraction",
                    [" > ".join(order)])
        elif titles:
            rep.add("PASS", f"extract.order_{mode}", f"sections extract in page order ({mode} mode)")

    # Dates must land next to the role they belong to, or a parser attaches them to the wrong job.
    far = []
    for mode, body in (("default", text), ("raw", doc.raw_text)):
        lines = [l.strip() for l in body.splitlines() if l.strip()]
        cursor = 0
        for e in doc.entries:
            if not e.date:
                continue
            key = e.title[:30]
            i = _line_index(lines, key, cursor) if key else None
            if i is None:
                continue
            cursor = i
            j = _line_index(lines, e.date.text, max(0, i - 4))
            if j is None or abs(j - i) > 3:
                far.append(f"{mode}: \"{e.title[:40]}\" and \"{e.date.text}\" are "
                           f"{'far apart' if j is not None else 'not near each other'}")
    if far:
        rep.add("WARN", "extract.date_adjacency", "dates separated from their headings in extracted text", far[:6])
    elif doc.entries:
        rep.add("PASS", "extract.date_adjacency", "every date extracts next to its heading")
