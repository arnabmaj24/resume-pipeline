"""Stage 3, parse: the profile an ATS builds from the text (contact, sections, roles, dates).

This imitates the field extraction that Workday, Greenhouse, Lever and similar systems run before a human sees
anything. Their parsers differ; this one is deliberately simple, so anything it can't read, theirs may not either.
"""

import datetime as dt
import re
from collections import Counter

from pdfdoc import WORK_SECTIONS, DateInfo, contact

TITLE = "the profile an ATS fills in"


def _ym(v):
    return v if isinstance(v, tuple) else None


def run_stage(rep, ctx):
    doc = ctx.doc
    c = contact(doc)
    ctx.contact = c

    shown = [f"name: {c['name'] or '?'}", f"email: {c['email'] or '-'}", f"phone: {c['phone'] or '-'}",
             f"location: {c['location'] or '-'}"] + [f"link: {u}" for u in c["links"]]
    rep.add("INFO", "contact.fields", "contact fields found", shown)
    if not c["email"]:
        rep.add("FAIL", "contact.email", "no email address in the header text")
    if not c["phone"]:
        rep.add("WARN", "contact.phone", "no phone number in the header (ignore this code if that's on purpose)")
    if not c["location"]:
        rep.add("WARN", "contact.location", "no \"City, ST\" or \"City, Country\" location: recruiters filter by it")
    if not any("linkedin.com/in/" in u.lower() for u in c["links"]):
        if re.search(r"\blinkedin\b", c["header_text"], re.I):
            rep.add("WARN", "contact.link_text", "\"LinkedIn\" is a link label, not the URL: an ATS keeps the "
                    "label and drops the link, so write linkedin.com/in/...")
        else:
            rep.add("WARN", "contact.linkedin", "no linkedin.com/in/ URL in the header")
    for label in ("GitHub", "Portfolio", "Website"):
        if re.search(rf"\b{label}\b", c["header_text"], re.I) and not c["links"]:
            rep.add("WARN", "contact.link_text", f"\"{label}\" is a link label, not a visible URL")

    # Sections
    secs = doc.sections
    rep.add("INFO", "sections.found", "sections, in order",
            [f"{s.title}" + ("" if s.canonical else "   <- not a standard heading") for s in secs])
    canon = {s.canonical for s in secs}
    if not canon & {"experience", "projects"}:
        rep.add("FAIL", "sections.experience", "no Experience or Projects heading an ATS recognizes")
    elif "experience" not in canon:
        rep.add("WARN", "sections.experience", "no \"Experience\" heading; parsers file roles under it")
    if "education" not in canon:
        rep.add("WARN", "sections.education", "no \"Education\" heading")
    if "skills" not in canon:
        rep.add("WARN", "sections.skills", "no \"Skills\"/\"Technical Skills\" heading")
    if odd := [s.title for s in secs if not s.canonical]:
        rep.add("WARN", "sections.nonstandard", "headings an ATS may not map to a field: use plain names", odd)
    if not secs:
        rep.add("FAIL", "sections.none", "no section headings found at all")

    # Entries and dates
    lines, styles, seps, problems = [], Counter(), Counter(), []
    today = (dt.date.today().year, dt.date.today().month)
    for e in doc.entries:
        d = e.date
        lines.append(f"{e.section.title}: \"{e.title[:55]}\"  {d.text if d else '(no date)'}  "
                     f"{len(e.bullets)} bullet{'s' if len(e.bullets) != 1 else ''}")
        if not d:
            if e.section.canonical in ("experience", "education"):
                problems.append(f"no date found for \"{e.title[:50]}\"")
            continue
        for token in filter(None, (d.start, d.end)):
            st = DateInfo.style(token)
            if st != "present":
                styles[st] += 1
            if st == "YYYY" and f"\"{d.text}\" has a bare year" not in " ".join(problems):
                problems.append(f"\"{d.text}\" has a bare year: give the month (\"May 2024\")")
            if st == "Sept YYYY":
                problems.append(f"\"{d.text}\": write \"Sep\", the standard abbreviation")
        if d.sep:
            seps[d.sep] += 1
        start, end = _ym(DateInfo.parse(d.start)), DateInfo.parse(d.end) if d.end else None
        if start and _ym(end) and (end[0], end[1] or 12) < (start[0], start[1] or 1):
            problems.append(f"\"{d.text}\" ends before it starts")
        ref = _ym(end) or (start if not d.end else None)
        if ref and ref[1] and ref > today and not d.expected and e.section.canonical != "education":
            rep.add("INFO", "dates.future", f"\"{d.text}\" is in the future without \"Expected\"")
    rep.add("INFO", "entries.found", f"{len(doc.entries)} entries", lines)

    if problems:
        rep.add("WARN", "dates.format", "date problems", problems)
    if len(styles) > 1:
        rep.add("WARN", "dates.mixed", "mixed date styles; pick one (\"Mon YYYY\" parses most reliably)",
                [f"{k}: {v}" for k, v in styles.items()])
    if len(seps) > 1:
        rep.add("WARN", "dates.separators", "mixed range separators", [f"\"{k}\" x{v}" for k, v in seps.items()])
    if not problems and len(styles) <= 1 and doc.entries:
        rep.add("PASS", "dates.format", f"dates consistent ({next(iter(styles), 'none')})")

    work = [e for e in doc.entries if e.section.canonical in WORK_SECTIONS]
    if long := [f"\"{e.title[:45]}\": {len(e.bullets)} bullets" for e in work if len(e.bullets) > 8]:
        rep.add("WARN", "entries.too_many_bullets", "more than 8 bullets under one heading: recruiters stop reading", long)
    if thin := [f"\"{e.title[:45]}\"" for e in work if len(e.bullets) == 1]:
        rep.add("INFO", "entries.thin", "headings with a single bullet look thin", thin)

    ctx.profile = {
        "contact": {k: v for k, v in c.items() if k != "header_text"},
        "sections": [{
            "title": s.title,
            "standard_field": s.canonical,
            "entries": [{
                "heading": e.title,
                "subheading": [r.text for r in e.header_rows[1:]],
                "dates": e.date.text if e.date else None,
                "bullets": [b.text for b in e.bullets],
            } for e in s.entries],
            "other_lines": [r.text for r in s.loose_rows],
        } for s in secs],
    }
