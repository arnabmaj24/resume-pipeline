"""Stage 4, keywords: literal match against the posting, the way a recruiter's ATS search works.

keywords.txt format:
    # comment
    [required]                         lines below count toward the pass/fail score (the default)
    C++
    Model Predictive Control | MPC     alternatives: the line is covered if any one appears
    [preferred]                        lines below are scored separately and never FAIL

Matching is whole-word and tolerant of case (except acronyms and short names like CAN, ROS, Go, Rust, which must
match case so "CAN" doesn't match "can"), plurals, and hyphen/space ("real-time" = "real time" = "realtime").

Also reported: keywords that appear only in Skills (nothing on the page shows you using them), acronyms never
spelled out, keywords repeated so often they read as stuffing, and capitalized terms in posting.txt that
keywords.txt leaves out (a guard against writing the keyword list to fit the resume).
"""

import re
import unicodedata
from collections import Counter
from pathlib import Path

from pdfdoc import WORK_SECTIONS

TITLE = "literal match against the posting"

_DASHES = "‐‑‒–—−-"

STOP = set("""
a an and are as at be by for from in is it of on or our the this to we with you your who what why how will can
us usa eeo eoe ada hr pto ceo cto cfo coo vp svp llc inc ltd corp co
bs ba bsc basc ms ma msc mba phd gpa faq ft pt usd cad eur gbp est pst cst mst et ct mt na ok id
ii iii iv am pm i
join about benefits responsibilities requirements qualifications preferred required minimum basic bonus nice
plus experience engineering engineer engineers team teams intern interns internship internships location
salary equal opportunity employer role roles job position company work working candidate candidates
january february march april may june july august september october november december
jan feb mar apr jun jul aug sep sept oct nov dec monday tuesday wednesday thursday friday saturday sunday
summer fall winter spring remote hybrid onsite
manager managers lead director recruiter bachelor bachelors bachelor's master masters master's degree degrees
doctorate graduate graduates undergraduate apprentice apprentices student students university college
al ak az ar ca co ct de fl ga hi id il in ia ks ky la me md ma mi mn ms mo mt ne nv nh nj nm ny nc nd oh ok or
pa ri sc sd tn tx ut vt va wa wv wi wy dc ab bc mb nb nl ns nt nu on pe qc sk yt uk eu
""".split())


# Stopwords that are real terms when written in capitals.
KEEP_CAPS = {"CAN"}


def _fold(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).replace("’", "'")
    return re.sub(f"[{_DASHES}]", " ", s)


def _case_sensitive(alt: str) -> bool:
    letters = [c for c in alt if c.isalpha()]
    if not letters or not any(c.isupper() for c in letters):
        return False
    return all(c.isupper() for c in letters) or len(alt) <= 4


def _pattern(alt: str) -> re.Pattern:
    cs = _case_sensitive(alt)
    words = _fold(alt).split()
    parts = []
    for i, w in enumerate(words):
        p = re.escape(w)
        last = i == len(words) - 1
        if last and w.isalpha() and len(w) > 2 and not cs:
            lw = w.lower()
            if lw.endswith("ies"):
                p = re.escape(w[:-3]) + "(?:y|ies)"
            elif lw.endswith("y") and lw[-2] not in "aeiou":
                p = re.escape(w[:-1]) + "(?:y|ies)"
            elif lw.endswith("s") and not lw.endswith("ss"):
                p = re.escape(w[:-1]) + "(?:s|es)?"
            else:
                p = p + "(?:s|es)?"
        if i:
            parts.append(r"\s*" if w[0].isdigit() else r"\s+")
        parts.append(p)
    body = "".join(parts)
    if len(words) > 1 and any(c in alt for c in _DASHES):
        body = f"(?:{body}|{re.escape(''.join(words))})"  # real-time also matches realtime
    return re.compile(rf"(?<![A-Za-z0-9]){body}(?![A-Za-z0-9+#])", 0 if cs else re.I)


def _expands(phrase: str, acronym: str) -> bool:
    """True if phrase is the spelled-out form: "Extended Kalman Filter" for EKF, "hardware-in-the-loop" for HIL."""
    initials = [w[0].lower() for w in _fold(phrase).split()]
    letters = [c.lower() for c in acronym if c.isalnum()]
    if len(initials) < 2 or not letters or initials[0] != letters[0]:
        return False
    it = iter(initials)
    return all(c in it for c in letters)


def parse_keywords(path: str) -> list[tuple[str, str, list[str]]]:
    """[(tier, line, alternatives)]"""
    tier, out = "required", []
    for raw in Path(path).read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if m := re.fullmatch(r"\[(required|preferred)\]", line, re.I):
            tier = m[1].lower()
            continue
        alts = [a.strip() for a in line.split("|") if a.strip()]
        if alts:
            out.append((tier, line, alts))
    return out


def _variants(text: str) -> list[str]:
    # Words split across a line break with a hyphen: try both joined (con-troller) and kept (real-time).
    return [_fold(re.sub(r"(\w)-\n\s*(\w)", r"\1\2", text)), _fold(text)]


def _found(pattern: re.Pattern, texts: list[str]) -> int:
    return max(len(pattern.findall(t)) for t in texts)


def _shouting(word: str) -> bool:
    """An all-caps word of 4+ letters: with a neighbour like it, the pair is a heading or address (PALO ALTO)."""
    word = word.strip(",.;:()")
    return len(word) >= 4 and word.isalpha() and word.isupper()


def posting_terms(posting: str, exclude=()) -> Counter:
    """Capitalized technical-looking terms: acronyms (CAN, ROS), mixed case (PyTorch), C++/C#, standards (ISO 26262),
    and capitalized words in mid-sentence (Python, Linux). `exclude`: lowercase words to skip, such as the company."""
    terms = Counter()
    text = unicodedata.normalize("NFKC", posting)
    # Web and email addresses are never keywords: blank them out before tokenizing.
    text = re.sub(r"\S*(?:://|www\.|@)\S*|\S+\.(?:com|org|io|net|ai|co)\b\S*", " ", text)
    for m in re.finditer(r"[A-Za-z][A-Za-z0-9+#./-]*[A-Za-z0-9+#]|[A-Z]", text):
        tok = m[0].rstrip("./-")
        if tok.lower() in exclude or (tok.lower() in STOP and tok not in KEEP_CAPS):
            continue
        # Slash pairs of ordinary words (Winter/Spring, Intern/Apprentice) are wording, not tools.
        if "/" in tok and all(re.fullmatch(r"[A-Z][a-z]+|[a-z]+", part) for part in tok.split("/")):
            continue
        upperish = sum(c.isupper() or c.isdigit() for c in tok)
        mixed = upperish >= 2 and tok[0].isalpha()
        lang = tok.endswith(("++", "#"))
        before = text[:m.start()].rstrip(" \t\"'(")
        prev_word = re.search(r"(\S+)\s*$", text[:m.start()])
        next_word = re.match(r"\s*(\S+)", text[m.end():])
        in_title_phrase = any(w and w[1][0].isupper() for w in (prev_word, next_word))
        if _shouting(tok) and any(w and _shouting(w[1]) for w in (prev_word, next_word)):
            continue
        mid_sentence = (tok[0].isupper() and tok[1:].islower() and before and before[-1] not in ".!?:\n•*-–—"
                        and not in_title_phrase)
        if not (mixed or lang or mid_sentence):
            continue
        if num := re.match(r"\s(\d{3,6}(?:-\d+)?)\b", text[m.end():]):
            if tok.isupper():
                tok = f"{tok} {num[1]}"
        terms[tok] += 1
    return terms


def run_stage(rep, ctx):
    if not ctx.keywords:
        rep.add("INFO", "keywords.skipped", "no keywords file given; stage skipped")
        return
    if not Path(ctx.keywords).exists():
        rep.add("FAIL", "keywords.file", f"{ctx.keywords} not found")
        return
    entries = parse_keywords(ctx.keywords)
    if not entries:
        rep.add("WARN", "keywords.empty", f"{ctx.keywords} has no keywords yet")
        return

    doc = ctx.doc
    full = _variants(doc.text)
    backed_text = _variants("\n".join(s.text for s in doc.sections if s.canonical in WORK_SECTIONS))

    missing = {"required": [], "preferred": []}
    total = Counter()
    skills_only, unspelled, stuffed = [], [], []
    for tier, line, alts in entries:
        total[tier] += 1
        pats = [_pattern(a) for a in alts]
        counts = [_found(p, full) for p in pats]
        if not any(counts):
            missing[tier].append(line)
            continue
        if not any(_found(p, backed_text) for p in pats):
            skills_only.append(line)
        if max(counts) > 8:  # per alternative: STM32 and ESP32 on one line are different chips
            word, n = max(zip(alts, counts), key=lambda x: x[1])
            stuffed.append(f"{word}: {n} times")
        acronyms = [a for a, n in zip(alts, counts) if n and re.fullmatch(r"[A-Z0-9&/-]{2,8}", a)]
        expansions = [a for a in alts if acronyms and _expands(a, acronyms[0])]
        if acronyms and expansions and not any(_found(_pattern(x), full) for x in expansions):
            unspelled.append(f"{acronyms[0]}: spell it out once, e.g. \"{expansions[0]} ({acronyms[0]})\"")

    for tier in ("required", "preferred"):
        n = total[tier]
        if not n:
            continue
        got = n - len(missing[tier])
        pct = 100 * got // n
        if tier == "required":
            level = "PASS" if got == n else ("WARN" if pct >= ctx.keyword_min else "FAIL")
            msg = f"required keywords {got}/{n} ({pct}%, minimum {ctx.keyword_min}%)"
        else:
            level = "INFO"
            msg = f"preferred keywords {got}/{n} ({pct}%)"
        rep.add(level, f"keywords.{tier}", msg, [f"missing: {m}" for m in missing[tier]])

    if skills_only:
        rep.add("INFO", "keywords.skills_only", "only in Skills or the summary: no bullet shows you using them, so "
                "expect an interviewer to ask", skills_only)
    if unspelled:
        rep.add("WARN", "keywords.acronyms", "acronyms never spelled out: ATS searches may use either form", unspelled)
    if stuffed:
        rep.add("WARN", "keywords.stuffing", "keywords repeated so often they read as stuffing", stuffed)

    if ctx.posting and Path(ctx.posting).exists():
        all_pats = [_pattern(a) for _, _, alts in entries for a in alts]
        # The posting's folder is named after the company (applications/<status>/<company>/posting.txt).
        company = set(re.split(r"[-_ ]+", Path(ctx.posting).resolve().parent.name.lower())) - {""}
        terms = posting_terms(Path(ctx.posting).read_text(), exclude=company)
        left_out = [(t, n) for t, n in terms.most_common()
                    if not any(p.search(_fold(t)) for p in all_pats)]
        if left_out:
            lines = [f"{t} (x{n}) " + ("on resume" if _found(_pattern(t), full) else "NOT on resume")
                     for t, n in left_out[:20]]
            rep.add("INFO", "keywords.posting_terms", "capitalized terms in the posting that keywords.txt leaves out "
                    "(heuristic: names, acronyms, tools; review, don't paste)", lines)
