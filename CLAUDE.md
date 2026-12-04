# Resume workspace

Job applications for the candidate described in `facts.md`. Replace the candidate section below with your own.

## Candidate
- Targets: <fields, e.g. embedded, controls, robotics>; <internship or full-time>; <start date and length>.
- Locations: <where they will and won't work>. Work authorization: <citizenship, visa needs>.
- Pay floor: <skip postings whose range tops out below this>.
- Contact details, phone and GPA choices: see facts.md.

## The one rule: nothing untrue
`facts.md` is the only source of claims. Every bullet, number, skill, title and date on every resume, cover letter
and form answer must trace to an entry there.
- Never invent experience, metrics, tools or results, even when asked for "an estimate". Ask the candidate for the
  real number, then record it in facts.md with the date and how it was measured.
- Use an entry's "OK to write" wording where there is one. Never use its "Never write" wording.
- Keep the conditions a result holds under: "in simulation", "on the bench", "in a pilot with 12 customers".
- Plans are not results. A beta is not production. A tooling plan is not shipped volume.
- When the candidate confirms or corrects a fact, update facts.md in the same turn.

## Review every change, harshly
Any time a resume is created, changed or shown, review it without being asked: run the `resume-review` skill
(or at least `make check-<name>`). Nitpick. No praise padding, no "overall looks great". Rank every problem by how
much it costs an interview and quote the exact text.

## Writing rules
- **Hook on line 1:** a strong verb, the impressive thing built, then the headline number: "Wrote the CAN bus
  driver for a brushless motor controller …, cutting command latency from 12 ms to 3 ms." Don't invert sentences to
  force a result verb first ("Cut latency to 3 ms by writing …" reads worse).
- **Numbers:** every bullet carries one (%, time, scale, count, cost) or has a reason not to. Real results before
  plans.
- **No duty lists:** never "responsible for", "worked on", "helped", "owned X, Y and Z".
- **Length:** 1 to 2 lines per bullet. No orphan last lines (1 to 3 words wrapping alone): trim.
- **Bullet count:** about 4 to 7 for the most recent role; every project gets 2 (one looks thin).
- **Two audiences:** a recruiter must get the gist, and a specialist must find nothing wrong. Reword any claim an
  interviewer would probe that the candidate can't defend.
- **Bold:** per bullet, bold the posting skill it proves plus its headline result, at most 2 short spans, under
  ~25% of the text overall. Never bold modifiers or whole clauses. ATS parsers ignore bold; it's for the 6-second
  human skim.
- **Repetition:** don't open several bullets with the same verb. Say each fact once per resume.
- **Write for a person:** no "it"/"its" pointing back to another bullet; name the thing. Keywords go in only where
  they read naturally.
- **Consistency:** titles, organizations and dates are identical on every resume. Tailor bullets, never headings.
  Dates as "Mon YYYY – Mon YYYY"; "Sep", not "Sept".
- **Page:** tailored applications are exactly the page limit in config.mk, filled to the bottom. Always look at
  the rendered page.
- **Order:** Education, Experience, Projects, Skills (Education first for students). The first 3 bullets of the
  most recent role answer the posting's top 3 requirements.
- **Skills:** each one backed by a bullet or defensible in an interview, ordered by relevance to the posting. No
  soft skills.
- **Mechanics:** every bullet ends with a period; LaTeX specials escaped (`\%`, `\&`); consistent number
  formatting; no typos.

## ATS rules
- Single column, standard headings, no icons, images or text in headers and footers.
- Every URL written out as visible text: an ATS keeps link text and drops the link target.
- Location in the header. A month on every date, including graduation ("Expected May 2027").
- Mirror the posting's exact wording where it's true; spell each acronym out once.
- Upload the file as `<First>_<Last>_Resume.pdf` (CANDIDATE in config.mk).

## Layout
- `preamble.tex`: packages, layout and macros for every resume. Style changes go here only.
- `main.tex`: the master resume and source of truth. A bullet bank sits after `\end{document}`.
- `facts.md`: the fact ledger.
- `config.mk`: name, page limits, keyword minimum, silenced checks.
- `applications/<status>/<company>/`: `resume.tex`, `posting.txt` (verbatim), `keywords.txt`, the built PDF, and
  `review.md`. Status folders: not-applied, applied, interviewing, rejected.
- `jobs/tracker.md`: one row per posting.
- `tools/resumecheck/`: the 7-stage deterministic checker (`python3 tools/resumecheck --help`).
- `.claude/agents/`: the reviewer panel. `.claude/skills/`: `tailor` and `resume-review`.
- `build/`: LaTeX output, page images and checker output (gitignored).

## Commands
```
make                      # main.tex -> <CANDIDATE>_Resume.pdf
make new NAME=acme        # applications/not-applied/acme/ from main.tex
make acme                 # build that application
make check                # check the master resume
make check-acme           # all 7 stages + page images + build/acme/{resume.txt,profile.json,report.json}
make move NAME=acme TO=applied
make all / make clean
```

## New application
Run the `tailor` skill with the company name. It covers: scaffold, save the posting, keywords, tailor from
facts.md, `make check-<name>` until no FAIL, look at the page, run `resume-review`, and move the folder once the
candidate submits.
