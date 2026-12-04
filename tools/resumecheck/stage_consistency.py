"""Stage 7, consistency: titles, organizations and dates must match the master resume exactly.

A background check compares your resumes with each other and with what references say. Tailor the bullets,
never the job title or the dates. Needs --master (the master resume's PDF).
"""

import os

import pdfdoc

TITLE = "facts that must match the master resume"


def _norm(s: str) -> str:
    return " ".join(s.split())


def run_stage(rep, ctx):
    if not ctx.master:
        rep.add("INFO", "consistency.skipped", "no --master given; stage skipped")
        return
    if os.path.abspath(ctx.master) == os.path.abspath(ctx.pdf):
        return
    master = pdfdoc.load(ctx.master)
    by_dates: dict[str, list] = {}
    for e in master.entries:
        if e.date:
            by_dates.setdefault(_norm(e.date.text), []).append(e)
    headers = {_norm(r.text) for e in master.entries for r in e.header_rows[:2]}
    by_title = {_norm(e.title): e for e in master.entries}

    changed, unknown = [], []
    for e in ctx.doc.entries:
        rows = [_norm(r.text) for r in e.header_rows[:2]]
        if all(r in headers for r in rows):
            continue
        twins = by_dates.get(_norm(e.date.text), []) if e.date else []
        if twins:
            m = twins[0]
            for r, mr in zip(rows, [_norm(x.text) for x in m.header_rows[:2]]):
                if r != mr:
                    changed.append(f"here:   {r}")
                    changed.append(f"master: {mr}")
        elif _norm(e.title) in by_title and e.date and by_title[_norm(e.title)].date:
            m = by_title[_norm(e.title)]
            changed.append(f"here:   {e.title}  {e.date.text}")
            changed.append(f"master: {m.title}  {m.date.text}")
        else:
            unknown.append(rows[0])
    if changed:
        rep.add("FAIL", "consistency.changed", "a heading differs from the master resume (same dates and a different "
                "title or organization, or the same title and different dates): tailor bullets, never headings", changed)
    if unknown:
        rep.add("WARN", "consistency.not_in_master", "headings not found in the master resume: add them there "
                "first so every version tells the same story", unknown)
    if not changed and not unknown:
        rep.add("PASS", "consistency.headings", f"all {len(ctx.doc.entries)} headings match the master resume")
