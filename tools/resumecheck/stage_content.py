"""Stage 5, content: bullet mechanics a recruiter notices in a 6-second skim.

Only bullets under work-like headings (Experience, Projects, Research, Leadership, Volunteer, or a heading the
parser doesn't know) are checked. Judgement calls (is this result impressive? is this jargon right?) are left to
the reviewer agents; this stage catches what a rule can.
"""

import re
from collections import Counter

from pdfdoc import WORK_SECTIONS

TITLE = "bullet mechanics a recruiter notices"

IRREGULAR_PAST = set("""
built led wrote ran made drove won cut set took brought began taught found held kept sold spent grew rebuilt
rewrote shot put broke chose flew gave got hit laid lent met paid read rode rose saw sent shut sped split spun
stood struck swept threw understood undertook upheld oversaw outgrew underwent became bought caught dealt dug fed
fought hung knew left lost meant sought spoke stuck told thought won wound bound fit lit overran overtook
""".split())
PRESENT_VERBS = set("""
build lead design develop write run own manage maintain create implement test drive mentor teach coordinate analyze
model simulate deploy ship automate optimize research engineer program prototype integrate debug tune architect
oversee plan review train validate verify operate partner organize host produce edit launch present publish
reduce cut improve increase document define evaluate monitor measure calibrate characterize fabricate assemble
solder wire route specify select source scale migrate port refactor profile benchmark instrument diagnose
""".split())
WEAK = [
    (r"\bresponsible for\b", "\"responsible for\" lists a duty, not a result"),
    (r"\bworked on\b", "\"worked on\" hides what you did"),
    (r"\bhelped\b|\bassisted\b", "\"helped\"/\"assisted\" undersells or hides your part"),
    (r"\bparticipated in\b|\binvolved in\b|\btasked with\b|\bduties included\b", "duty phrasing"),
    (r"\butiliz(?:e|ed|ing)\b", "\"utilized\": say \"used\""),
    (r"\bsuccessfully\b", "\"successfully\" is filler"),
    (r"\bvarious\b|\betc\.|\band more\b", "vague (\"various\", \"etc.\")"),
]
NUMBER = re.compile(r"\d|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|twice|double|doubled|triple|"
                    r"tripled|half|halved|dozens?|hundreds|thousands|millions)\b", re.I)
STOPWORDS = set("""
about after again against along among another because before being below between both during each either every
further their there these those through under until while which within without would could should other using
into over than that then they them this with from have were what when where your built wrote designed developed
""".split())


def _short(text, n=70):
    return text if len(text) <= n else text[:n - 1] + "…"


def run_stage(rep, ctx):
    bullets = [b for b in ctx.doc.bullets if b.section.canonical in WORK_SECTIONS]
    if not bullets:
        rep.add("WARN", "content.no_bullets", "no bullets found under Experience or Projects (if your bullets use "
                "a glyph that doesn't extract as text, an ATS sees one long paragraph)")
        return

    no_number, weak, openers, gerunds, long, orphans, first_person = [], [], Counter(), [], [], [], []
    for b in bullets:
        t = b.text
        if not NUMBER.search(t):
            no_number.append(_short(t))
        for rx, why in WEAK:
            if re.search(rx, t, re.I):
                weak.append(f"{why}: \"{_short(t, 60)}\"")
        first = re.sub(r"[^A-Za-z-]", "", t.split()[0]).lower() if t.split() else ""
        first = first.split("-")[-1]  # co-built, re-wrote
        openers[first] += 1
        if first.endswith("ing"):
            gerunds.append(_short(t, 60))
        elif not (first.endswith("ed") or first in IRREGULAR_PAST or first in PRESENT_VERBS):
            gerunds.append(f"opens with \"{first}\", not an action verb: \"{_short(t, 50)}\"")
        if b.lines > 2:
            long.append(f"{b.lines} lines: \"{_short(t, 60)}\"")
        if b.lines > 1:
            last = b.rows[-1].text.split()
            if len(last) <= 3:
                orphans.append(f"\"…{' '.join(last)}\" alone on the last line of \"{_short(t, 45)}\"")
        if re.search(r"\b(?:I|my|me|we|our)\b", t) and not re.search(r"\bI\d|\bI/O\b|\bI2C\b", t):
            first_person.append(_short(t, 60))

    n = len(bullets)
    with_num = n - len(no_number)
    rep.add("INFO", "content.summary", f"{n} bullets checked; {with_num} ({100 * with_num // n}%) carry a number")
    if no_number:
        rep.add("WARN", "content.no_number", f"{len(no_number)} bullets without a number (scale, %, time, count)",
                no_number)
    if weak:
        rep.add("WARN", "content.weak_phrasing", "duty-list or filler phrasing", weak)
    if gerunds:
        rep.add("WARN", "content.opener", "bullets that don't open with a strong verb", gerunds)
    if repeated := [f"\"{w}\" opens {c} bullets" for w, c in openers.most_common() if c >= 3 and w]:
        rep.add("WARN", "content.repeated_opener", "same opening verb used again and again", repeated)
    if long:
        rep.add("WARN", "content.length", "bullets over 2 lines: recruiters skim the first line", long)
    if orphans:
        rep.add("WARN", "content.orphan", "1-3 words wrapping onto a line of their own: trim a few words", orphans)
    else:
        rep.add("PASS", "content.orphan", "no orphan words on bullet last lines")
    if first_person:
        rep.add("WARN", "content.first_person", "first person (I, my, we) in bullets", first_person)

    ends = Counter(b.text.rstrip()[-1:] == "." for b in bullets)
    if len(ends) == 2:
        minority = min(ends, key=ends.get)
        odd = [_short(b.text, 60) for b in bullets if (b.text.rstrip()[-1:] == ".") == minority]
        rep.add("WARN", "content.periods", "some bullets end with a period and some don't: pick one", odd)

    words = Counter(w for b in bullets for w in re.findall(r"[a-z][a-z-]{4,}", b.text.lower()) if w not in STOPWORDS)
    if common := [f"{w} x{c}" for w, c in words.most_common(8) if c >= 4]:
        rep.add("INFO", "content.repeated_words", "words used 4+ times across bullets (fine for a core keyword, "
                "tiring otherwise)", common)
