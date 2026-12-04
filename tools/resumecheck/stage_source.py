"""Stage 6, source: LaTeX mistakes that build without an error but change what the reader sees.

Needs --tex. Looks only at the document body (everything after \\end{document}, like the bullet bank, is ignored).
"""

import re
from pathlib import Path

TITLE = "LaTeX mistakes that don't show as errors"

LEFTOVER = re.compile(r"\b(?:TODO|FIXME|XXX|TBD)\b|\?\?\?|lorem ipsum|\[citation needed\]|<insert", re.I)


def _strip_comments(line: str) -> str:
    return re.sub(r"(?<!\\)%.*", "", line)


def _braced(s: str, start: int) -> tuple[str, int]:
    """Contents of the {...} group whose opening brace is at s[start]."""
    depth = 0
    for i in range(start, len(s)):
        if s[i] == "{" and (i == 0 or s[i - 1] != "\\"):
            depth += 1
        elif s[i] == "}" and s[i - 1] != "\\":
            depth -= 1
            if depth == 0:
                return s[start + 1:i], i + 1
    return s[start + 1:], len(s)


def _plain(s: str) -> str:
    s = s.replace("\\%", "%").replace("\\&", "&").replace("\\$", "$").replace("\\#", "#").replace("~", " ")
    s = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?", " ", s)
    s = re.sub(r"\\[,;:! ()]", " ", s)
    s = s.replace("{", "").replace("}", "")
    return " ".join(s.split())


def _bullets(body: str) -> list[str]:
    out, pos = [], 0
    while (i := body.find("\\resumeItem{", pos)) != -1:
        text, pos = _braced(body, i + len("\\resumeItem"))
        out.append(text)
    if out:
        return out
    for block in re.findall(r"\\begin\{itemize\}(.*?)\\end\{itemize\}", body, re.S):
        out += [p for p in re.split(r"\\item\b", block)[1:] if p.strip()]
    return out


def run_stage(rep, ctx):
    if not ctx.tex:
        rep.add("INFO", "source.skipped", "no --tex given; stage skipped")
        return
    lines = []
    for line in Path(ctx.tex).read_text().splitlines():
        if "\\end{document}" in _strip_comments(line):
            break
        lines.append(line)

    pct = [f"line {n}: {l.strip()[:80]}" for n, l in enumerate(lines, 1)
           if not l.lstrip().startswith("%") and re.search(r"\d%", l)]
    if pct:
        rep.add("FAIL", "source.percent", "unescaped % after a number: LaTeX treats the rest of the line as a comment "
                "and silently drops it (write \\%)", pct)

    body = "\n".join(_strip_comments(l) for l in lines)
    if left := [m.group(0) for m in LEFTOVER.finditer(body)]:
        rep.add("FAIL", "source.leftovers", "placeholder text left in the document", sorted(set(left)))

    hidden = []
    for m in re.finditer(r"\\href\{([^}]*)\}", body):
        url = m[1]
        label = _plain(_braced(body, m.end())[0]) if m.end() < len(body) and body[m.end()] == "{" else ""
        if url.startswith("mailto:"):
            if "@" not in label:
                hidden.append(f"{label or '(empty)'} -> {url}")
            continue
        core = re.sub(r"^https?://(?:www\.)?", "", url).rstrip("/").split("/")[0]
        if core.split(".")[0].lower() not in label.lower():
            hidden.append(f"\"{label}\" -> {url}")
    if hidden:
        rep.add("WARN", "source.link_text", "link labels that hide the URL: an ATS keeps the label and drops the "
                "link, so write the URL as the label", hidden)

    bullets = _bullets(body)
    if not bullets:
        return
    total = bold = 0
    crowded, clauses = [], []
    for raw in bullets:
        plain = _plain(raw)
        spans = []
        pos = 0
        while (i := raw.find("\\textbf{", pos)) != -1:
            inner, pos = _braced(raw, i + len("\\textbf"))
            spans.append(_plain(inner))
        b = sum(len(s) for s in spans)
        total += len(plain)
        bold += b
        if len(spans) > 2:
            crowded.append(f"{len(spans)} bold spans: \"{plain[:60]}…\"")
        if any(len(s) > 0.4 * max(len(plain), 1) and len(s) > 25 for s in spans):
            clauses.append(f"\"{max(spans, key=len)}\"")
    share = 100 * bold / max(total, 1)
    if share > 25:
        rep.add("WARN", "source.bold_share", f"{share:.0f}% of bullet text is bold: past ~25% nothing stands out")
    else:
        rep.add("PASS", "source.bold_share", f"{share:.0f}% of bullet text is bold")
    if crowded:
        rep.add("WARN", "source.bold_spans", "more than 2 bold spans in a bullet", crowded)
    if clauses:
        rep.add("WARN", "source.bold_clause", "bold covering a whole clause: bold the keyword and the result only",
                clauses)
