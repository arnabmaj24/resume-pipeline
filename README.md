# resume-pipeline

A LaTeX resume workflow for tailoring one master resume to many job postings, with two kinds of review before
anything gets uploaded:

1. **A 7-stage deterministic checker** that reads the PDF the way an applicant tracking system (ATS) does.
2. **A panel of 7 reviewer agents** for Claude Code (ATS screener, recruiter, hiring manager, tech lead, staff
   engineer, peer engineer, fact-checker). Each one sees only what that reader would really see.

Everything rests on a **fact ledger** (`facts.md`): every claim on every resume must trace to it, and a dedicated
agent checks that.

The example is real: `main.tex` is my own 2-page master resume (I'm Arnab Majumder, a robotics engineering
student who has worked as a controls and embedded engineer). Private details are covered by black bars, and
`facts.md` is the fact ledger behind it. Only the general resume lives here: tailored versions get made from it,
one per posting, with `/tailor`. `examples/postings/acme-robotics.txt` is a fictional posting to try that on, and
`examples/bad-resume/` is a resume built to fail every stage. Replace all of it with your own.

```
posting ──► make new ──► keywords.txt ──► tailor resume.tex from facts.md
                                                    │
                                                    ▼
             make check-<company>  (7 deterministic stages; FAIL blocks)
                                                    │
                                                    ▼
   /resume-review  ──► 7 reviewers in parallel, each with only its own files
                                                    │
                                                    ▼
          one ranked list + questions for you ──► fix ──► re-check ──► upload
```

## Quick start

Requirements: a TeX distribution with `latexmk` (TeX Live), `poppler-utils` (pdftotext, pdfinfo, pdffonts,
pdfimages, pdftoppm), Python 3.10+ (standard library only), and [Claude Code](https://claude.com/claude-code) for
the agents.

```
make                          # build main.tex -> Arnab_Majumder_Resume.pdf
make check                    # all 7 stages on the master resume
```

In Claude Code, from this folder:

```
/tailor acme-robotics examples/postings/acme-robotics.txt   # scaffold, keywords, tailor, check, review
/tailor <company>             # or paste any real posting
/resume-review acme-robotics  # the full reviewer panel on one application
/resume-review acme-robotics quick   # ATS screener, recruiter and fact-checker only
make check-acme-robotics      # the 7 checker stages alone
```

To make it yours: edit `config.mk` (your name, page limits), replace `facts.md` with your own fact ledger,
replace `main.tex`, and fill in the Candidate section of `CLAUDE.md`.

## The checker: 7 stages

`python3 tools/resumecheck RESUME.pdf [--keywords] [--posting] [--tex] [--master] [--out-dir]`

| Stage | Stands in for | Checks |
|---|---|---|
| 1 format | the upload portal | page count, encryption, image-only PDFs, fonts embedded and Unicode-mapped, images, file size, your name in the file name and PDF title, text in header/footer bands, empty space at the bottom |
| 2 extract | the text parser | ligature, icon and replacement glyphs; letter-spaced text; words split by hyphenation; two-column layouts; section order in two extraction modes; dates landing next to their roles |
| 3 parse | the ATS profile | contact fields (email, phone, location, LinkedIn as a visible URL), standard section headings, each role's title and dates, bare years, "Sept", mixed date styles, end before start |
| 4 keywords | a recruiter's keyword search | required and preferred coverage; keywords found only in Skills; acronyms never spelled out; repetition that reads as stuffing; capitalized posting terms your keyword list left out |
| 5 content | the 6-second skim | bullets with no number, duty phrasing ("responsible for"), weak or repeated opening verbs, bullets over 2 lines, orphan last lines, first person, inconsistent periods |
| 6 source | LaTeX's silent failures | an unescaped `%` that deletes the rest of a line, placeholders left in, link labels hiding URLs, bold share and spans per bullet |
| 7 consistency | a background check | every heading (title, organization, dates) identical to the master resume |

FAIL blocks the upload (exit status 1), WARN costs you something, INFO is context. Every result has a code
in brackets; silence one you've decided on with `--ignore <code>` or `CHECK_IGNORE` in config.mk.

Keyword matching is whole-word, tolerant of plurals and of hyphen vs. space ("real-time" = "real time" =
"realtime"), and case-sensitive for acronyms and short names, so "CAN" never matches "can" and "C" never matches
"C++".

### What the checker can't tell you
- **It isn't a real ATS.** Workday, Greenhouse, Lever, iCIMS and the rest run their own parsers. This one is
  deliberately simple: if it can't read something, theirs may not either. Passing it is necessary, not sufficient.
- **Most ATSs don't auto-reject on a match score.** Recruiters search and filter by keywords, and the auto-rejects
  come from knockout questions on the application form. The coverage minimum is a house rule.
- **Keyword coverage is partly circular.** You write the keyword list, then the resume. Stage 4's posting-terms
  list and the ats-screener agent exist to catch what your list left out.
- **Rules can't judge.** Whether a result is impressive, a term is used correctly, or a claim is true is the
  agents' job.

## The reviewer panel

`/resume-review` runs the checker, then launches these agents in parallel. **Each one gets only the files that
reader would really have.** A recruiter who has read your fact ledger, or a fact-checker who has read the posting,
stops behaving like the real thing.

| Agent | Plays | Sees | Returns |
|---|---|---|---|
| ats-screener | the AI ranking layer and knockout questions | posting, extracted text, parsed profile, checker report | requirement-by-requirement match, knockouts, vocabulary gaps, a 0-100 score |
| recruiter | a non-technical recruiter, 6-10 seconds per resume | the rendered page image first, then the posting | what they remembered after 6 seconds, Advance/Hold/Reject |
| hiring-manager | the manager who owns the headcount | posting, extracted text | top requirements vs. evidence, ownership, level, red flags, phone screen yes/no |
| tech-lead | the person running the technical interviews | posting, extracted text | every bullet rated SOLID/PROBE/RISKY, a 45-minute interview plan |
| staff-engineer | a domain bar-raiser | posting, extracted text | wrong terms, arithmetic that doesn't add up, inflation, what to lead with and cut |
| peer-engineer | a future teammate | posting, extracted text | hands-on stack overlap, ramp-up, coffee questions |
| fact-checker | an auditor | resume source, master, fact ledger, **never the posting** | every claim SUPPORTED/STRETCHED/UNSUPPORTED/CONTRADICTED, questions for you |

The skill then merges everything into one list ranked by how much each problem costs an interview: blocked,
screened out, no phone screen, falls apart in the interview, polish. Fixes that would need a fact you haven't
recorded become questions for you, never new claims. The result is saved as `review.md` in the application folder.

Add a reviewer by dropping a file in `.claude/agents/` and a row in the skill's table (for example a
hardware-specific reviewer, or a reader from a non-engineering field).

## The fact ledger

`facts.md` records, per claim: what happened, the evidence, the wording already agreed ("OK to write"), the
tempting inflation and why it's wrong ("Never write"), and what an interviewer will probe. Agents may only build
bullets from it, and the fact-checker audits against it. When you confirm a new fact, it goes in the ledger first.

## Layout

```
main.tex              master resume (source of truth); an optional bullet bank can sit after \end{document}
preamble.tex          shared layout and macros
facts.md              the fact ledger
config.mk             name, page limits, keyword minimum, silenced checks
CLAUDE.md             the method, for Claude Code
applications/<status>/<company>/   resume.tex, posting.txt, keywords.txt, the PDF, review.md
jobs/tracker.md       one row per posting
tools/resumecheck/    the checker (one module per stage)
examples/postings/    a fictional posting to tailor against
examples/bad-resume/  a resume that fails on purpose, with what each stage catches
.claude/agents/       the reviewer panel
.claude/skills/       tailor, resume-review
```

The checker works on any PDF resume, not only ones built here. Stage 6 reads `\resumeItem{...}` bullets, or plain
`\item`s inside `itemize`.

## Blocking out details for screenshots
`\redact{fake text}` (in `preamble.tex`) draws a solid black bar. Put **fake** placeholder text inside, never the
real value: the bar hides it on the page, but the PDF's text layer still holds whatever sits under it, and anyone
can copy it out. That's also why the checker still sees an email address in the example: it's `you@example.com`.

## Keep your copy private

Your own `facts.md`, applications and tracker hold personal details. Use a private repository for them, and
don't reuse a repo's history if it has ever held real data.

## License and credits

MIT (see `LICENSE`). The layout derives from Jake Gutierrez's resume template (MIT License,
github.com/jakegut/resume); its notice is included in `LICENSE`. The resume content in `main.tex` and `facts.md` is my
own and is here as an example: please don't reuse it as yours.
