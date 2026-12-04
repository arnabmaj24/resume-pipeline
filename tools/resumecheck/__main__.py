"""resumecheck: check a resume PDF the way applicant tracking systems and recruiters read it.

    python3 tools/resumecheck RESUME.pdf [--keywords keywords.txt] [--posting posting.txt]
                                         [--tex resume.tex] [--master master.pdf] [--out-dir DIR]

Seven stages, each a stand-in for one thing that happens to a resume after you upload it:

  1 format       the file an upload portal accepts (pages, fonts, images, file name, metadata, page fill)
  2 extract      the text a parser pulls out (broken glyphs, columns, reading order, dates next to roles)
  3 parse        the profile an ATS fills in (contact fields, section headings, roles and dates)
  4 keywords     literal match against the posting (required/preferred, backed by a bullet, missed terms)
  5 content      bullet mechanics a recruiter notices (numbers, verbs, length, orphans, repetition)
  6 source       LaTeX mistakes that don't show as errors (needs --tex)
  7 consistency  titles and dates identical to the master resume (needs --master)

Judgement (is this impressive, is this true, would a hiring manager call) is the reviewer agents' job:
see .claude/agents/. With --out-dir, this writes what they read: resume.txt, profile.json and report.json.

Exit status is 1 if any check FAILs.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

import pdfdoc
import stage_consistency
import stage_content
import stage_extract
import stage_format
import stage_keywords
import stage_parse
import stage_source
from report import Report

STAGES = {
    "format": stage_format,
    "extract": stage_extract,
    "parse": stage_parse,
    "keywords": stage_keywords,
    "content": stage_content,
    "source": stage_source,
    "consistency": stage_consistency,
}


@dataclass
class Context:
    pdf: str
    doc: pdfdoc.Doc
    info: dict
    max_pages: int
    max_gap: float
    keyword_min: int
    keywords: str | None
    posting: str | None
    tex: str | None
    master: str | None
    contact: dict = field(default_factory=dict)
    profile: dict = field(default_factory=dict)


def main() -> int:
    ap = argparse.ArgumentParser(prog="resumecheck", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdf")
    ap.add_argument("--keywords", help="keywords.txt for stage 4")
    ap.add_argument("--posting", help="posting.txt: finds terms keywords.txt left out")
    ap.add_argument("--tex", help="the resume's LaTeX source, for stage 6")
    ap.add_argument("--master", help="the master resume PDF, for stage 7")
    ap.add_argument("--max-pages", type=int, default=int(os.environ.get("MAX_PAGES", 1)))
    ap.add_argument("--max-gap", type=float, default=1.5, help="inches of empty space allowed at the bottom")
    ap.add_argument("--keyword-min", type=int, default=80, help="required-keyword coverage below this is a FAIL")
    ap.add_argument("--ignore", action="append", default=[], help="check code (or stage) to silence; repeatable")
    ap.add_argument("--stages", help=f"comma-separated subset of: {', '.join(STAGES)}")
    ap.add_argument("--out-dir", help="write resume.txt, resume.raw.txt, profile.json and report.json here")
    ap.add_argument("-q", "--quiet", action="store_true", help="show only FAIL and WARN")
    args = ap.parse_args()

    if not Path(args.pdf).exists():
        sys.exit(f"resumecheck: {args.pdf} not found")
    doc = pdfdoc.load(args.pdf)
    ctx = Context(args.pdf, doc, pdfdoc.pdfinfo(args.pdf), args.max_pages, args.max_gap, args.keyword_min,
                  args.keywords, args.posting, args.tex, args.master)
    ignore = {c for item in args.ignore for c in item.replace(",", " ").split()}
    rep = Report(ignore)

    selected = args.stages.split(",") if args.stages else list(STAGES)
    if "keywords" in selected and "parse" not in selected:
        selected.insert(0, "parse")  # keywords needs the section map
    for name in STAGES:
        if name in selected:
            rep.stage = name
            STAGES[name].run_stage(rep, ctx)

    print(f"resumecheck: {args.pdf}")
    rep.print({n: m.TITLE for n, m in STAGES.items() if n in selected}, args.quiet)

    if args.out_dir:
        out = Path(args.out_dir)
        out.mkdir(parents=True, exist_ok=True)
        (out / "resume.txt").write_text(doc.text)
        (out / "resume.raw.txt").write_text(doc.raw_text)
        (out / "profile.json").write_text(json.dumps(ctx.profile, indent=2, ensure_ascii=False))
        (out / "report.json").write_text(json.dumps(rep.as_json(), indent=2, ensure_ascii=False))
        print(f"wrote {out}/resume.txt, profile.json, report.json")
    return 1 if rep.count("FAIL") else 0


if __name__ == "__main__":
    sys.exit(main())
