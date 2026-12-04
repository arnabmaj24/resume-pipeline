---
name: tailor
description: Tailor the master resume to one job posting, end to end - scaffold the application, save the posting, write the keyword list, select and reword bullets from facts.md, pass every deterministic check, then run the reviewer panel. Use when the user shares a job posting or link and wants to apply. Argument: a short company name (lowercase, no spaces).
---

# Tailor a resume to a posting

The argument is a short folder name such as `acme-robotics`, optionally followed by a posting file (for example
`examples/postings/acme-robotics.txt`). If the user gave a posting without a name, pick one from the company and
the role.

## 0. Screen the posting first
Before any work, check the posting against the candidate's limits in CLAUDE.md (location, pay floor, work
authorization, degree level, start date). If it fails one, say which and ask whether to go on.

## 1. Scaffold
`make new NAME=<name>` creates `applications/not-applied/<name>/` with `resume.tex` copied from `main.tex` and an
empty `keywords.txt`.

## 2. Save the posting
Write the full posting, word for word, to `posting.txt`. Postings get taken down, and you'll need the exact text
again for interview prep.

## 3. Keywords
Fill `keywords.txt` with the hard skills, tools, languages, protocols, standards and domain terms, **worded exactly
as the posting words them**. Put alternatives on one line with `|` (`Model Predictive Control | MPC`). Things the
posting requires go under `[required]`; preferred or bonus items go under `[preferred]`. Leave out soft skills.

## 4. Tailor resume.tex
- Every claim comes from `facts.md`. Use its "OK to write" wording where there is one, and never its "Never write"
  wording. If the posting asks for something the ledger doesn't cover, ask the candidate. Never invent experience,
  numbers, tools or results; if they confirm something new, add it to facts.md with the date, then use it.
- The first 3 bullets of the most recent role must answer the posting's top 3 requirements.
- Use the posting's exact words only where they're true. Spell an acronym out once: "Model Predictive Control (MPC)".
- Never change a job title, organization or date. Tailor the bullets only. The checker fails a changed heading.
- Follow the writing rules in CLAUDE.md (bullet hook, numbers, bold, length, repetition).
- Cut to exactly the page limit, and fill the page.

## 5. Check
Run `make check-<name>` and fix until it shows **no FAIL** and required-keyword coverage at or above the minimum.
For each required keyword still missing, either add it truthfully or tell the user it was skipped because it isn't
true for them. Read every WARN and fix it or say why it stays.

## 6. Look at it
Open `build/<name>/page-1.png` and look at the page: crowding, gaps, short last lines, anything odd.

## 7. Review
Run the `resume-review` skill on `<name>`. Fix what it finds (with the user's go-ahead), re-check, and repeat
until the blocked and screened-out tiers are empty.

## 8. After the user submits
`make move NAME=<name> TO=applied`, then mark the row in `jobs/tracker.md`.
