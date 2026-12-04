---
name: resume-review
description: Review a tailored resume the way it will actually be read. Runs the deterministic ATS stages, then a panel of reviewer agents in parallel (ATS screener, recruiter, hiring manager, tech lead, staff engineer, peer engineer, fact-checker), each seeing only what that reader would see, and merges their findings into one ranked list. Use after creating or changing any resume, or when the user asks for a review. Argument: the company folder name, optionally followed by "quick".
---

# Resume review

The argument is the application's folder name under `applications/<status>/` (for example `acme-robotics`),
optionally followed by `quick`. With no argument, review the master resume (`main.tex`) against no posting:
skip the ats-screener and use the master's files below.

## 1. Deterministic stages
Run `make check-<name>` (or `make check` for the master). It builds the PDF, renders `build/<name>/page-*.png`, and
writes `build/<name>/resume.txt`, `profile.json` and `report.json`.
- If the LaTeX build fails, fix the build first.
- Every FAIL in the output is a blocker in the final list. Don't send the agents until you've noted them, but do
  send them: their findings are still useful.

## 2. The panel
Launch the reviewers **in one message, so they run in parallel**, with the Agent tool and `subagent_type` set to
the agent's name. Each one gets **only its own files**, as absolute paths. Keeping their context apart is the point:
a recruiter who has read facts.md, or a fact-checker who has read the posting, stops behaving like the real thing.

Let APP be the application folder and BUILD be `build/<name>`.

| Agent | Files to give it | Never give it |
|---|---|---|
| `ats-screener` | APP/posting.txt, BUILD/resume.txt, BUILD/profile.json, BUILD/report.json | tex, facts, images |
| `recruiter` | BUILD/page-*.png, APP/posting.txt, BUILD/resume.txt | tex, facts, report |
| `hiring-manager` | APP/posting.txt, BUILD/resume.txt, BUILD/page-1.png | tex, facts |
| `tech-lead` | APP/posting.txt, BUILD/resume.txt | tex, facts |
| `staff-engineer` | APP/posting.txt, BUILD/resume.txt | tex, facts |
| `peer-engineer` | APP/posting.txt, BUILD/resume.txt | tex, facts |
| `fact-checker` | APP/resume.tex, main.tex, facts.md | posting, keywords |

The `quick` panel is `ats-screener`, `recruiter` and `fact-checker` only.

Prompt each agent with this, filled in:
> Review the resume for the <role title from the posting> role at <company>. Read only these files: <paths>.
> Follow the output format in your instructions exactly.

## 3. Merge (you do this; don't hand it to another agent)
Build one list, ranked by how much each problem costs the candidate an interview:
1. **Blocked:** a FAIL from report.json; a fact-checker CONTRADICTED or UNSUPPORTED; an ats-screener knockout at
   Risk; a recruiter Reject.
2. **Screened out:** ats-screener Missing on a *must*; recruiter findings; hiring-manager top requirements rated
   Absent.
3. **No phone screen:** other hiring-manager findings; level or ownership problems.
4. **Falls apart in the interview:** tech-lead RISKY bullets; staff-engineer correctness and arithmetic; fact-checker
   STRETCHED.
5. **Polish:** WARNs from report.json, MINOR findings, peer-engineer notes.

Rules for the list:
- When several reviewers flag the same text, merge them into one item and name every reviewer. Items flagged by
  more reviewers rank higher within their tier.
- Every item: the exact quoted text, the problem, who flagged it, and one concrete fix.
- A fix that needs a fact not in facts.md goes under **Questions for you**, never into the resume. Never fill a gap
  with an invented number, tool or result, even if a reviewer suggested one.
- When reviewers disagree (the recruiter wants plainer words and the staff engineer wants the precise term), say so
  and recommend one.
- No praise and no "overall this is strong".

## 4. Write it down
Save `APP/review.md` with:
- a verdict table: reviewer | decision | score or count,
- the ranked list,
- **Questions for you** (fact-checker questions plus every GAP or VERIFY item),
- **Interview prep**: the tech-lead's interview plan and the staff engineer's VERIFY items.

## 5. Report and fix
Show the user the verdict table, the ranked list and the questions. Don't edit the resume unless they ask.
When they ask for fixes: edit `APP/resume.tex`, run `make check-<name>` until it shows no FAIL, look at the
rendered page, then re-run only the reviewers whose findings the edit touched.
