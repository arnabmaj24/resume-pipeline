"""Stage 1, format: will an upload portal take the file, and does it look finished?"""

import os
import re
import unicodedata
from pathlib import Path

from pdfdoc import run

TITLE = "the file an upload portal accepts"


def _fonts(pdf):
    lines = run("pdffonts", pdf).splitlines()
    if len(lines) < 3:
        return []
    head = lines[0]
    cols = {k: head.index(k) for k in ("type", "encoding", "emb")}
    fonts = []
    for line in lines[2:]:
        flags = line[cols["emb"]:].split()
        fonts.append({
            "name": line[:cols["type"]].strip(),
            "type": line[cols["type"]:cols["encoding"]].strip(),
            "emb": flags[0] if flags else "?",
            "uni": flags[2] if len(flags) > 2 else "?",
        })
    return fonts


def _fold(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def run_stage(rep, ctx):
    pdf, info, doc = ctx.pdf, ctx.info, ctx.doc
    n = int(info.get("Pages", "0"))

    if n <= ctx.max_pages:
        rep.add("PASS", "format.pages", f"{n} page{'s' if n != 1 else ''} (limit {ctx.max_pages})")
    else:
        rep.add("FAIL", "format.pages", f"{n} pages, over the limit of {ctx.max_pages}")

    if info.get("Encrypted", "no").startswith("yes"):
        rep.add("FAIL", "format.encrypted", "PDF is encrypted; some parsers can't open it")

    chars = sum(len(w.text) for p in doc.pages for w in p.words)
    if chars < 300 * max(n, 1):
        rep.add("FAIL", "format.no_text", f"only {chars} characters of text: a scanned or image-only PDF reads as blank")
    else:
        rep.add("PASS", "format.text", f"{chars} characters of selectable text")

    fonts = _fonts(pdf)
    if bad := [f["name"] for f in fonts if f["emb"] == "no"]:
        rep.add("WARN", "format.fonts_embedded", "fonts not embedded; text may render or extract differently", bad)
    if bad := [f["name"] for f in fonts if f["uni"] == "no"]:
        rep.add("WARN", "format.fonts_unicode", "fonts without a ToUnicode map; their text may extract as garbage", bad)
    if bad := [f["name"] for f in fonts if "Type 3" in f["type"]]:
        rep.add("WARN", "format.type3", "Type 3 (bitmap) fonts extract poorly", bad)
    if fonts and not any(f["emb"] == "no" or f["uni"] == "no" for f in fonts):
        rep.add("PASS", "format.fonts", f"{len(fonts)} fonts, all embedded with Unicode maps")

    images = run("pdfimages", "-list", pdf).splitlines()[2:]
    if images:
        rep.add("WARN", "format.images", f"{len(images)} image(s): parsers skip images, so any text in them is lost; "
                "photos are also discouraged in the US and Canada")

    size = os.path.getsize(pdf)
    if size > 2_000_000:
        rep.add("WARN", "format.size", f"{size / 1e6:.1f} MB: some portals reject files over 2 MB")

    name = doc.header_rows[0].text.strip() if doc.header_rows else ""
    fname = Path(pdf).name
    parts = [_fold(p) for p in name.split()]
    if parts and all(p in _fold(fname) for p in parts):
        rep.add("PASS", "format.filename", f"file name carries your name ({fname})")
    else:
        rep.add("WARN", "format.filename", f'file name "{fname}" doesn\'t contain "{name}": recruiters see it in their inbox')

    title = info.get("Title", "")
    if not title:
        rep.add("WARN", "format.title", "PDF title metadata is empty; some systems show it instead of the file name")
    elif parts and not all(p in _fold(title) for p in parts):
        rep.add("WARN", "format.title", f'PDF title "{title}" doesn\'t contain your name')
    else:
        rep.add("PASS", "format.title", f'PDF title "{title}"')

    # Text in the header and footer bands: some parsers drop those regions entirely.
    band = []
    for p in doc.pages:
        zone = 0.04 * p.height
        band += [f"p{p.number}: {r.text}" for r in p.rows if r.y1 < zone or r.y0 > p.height - zone]
    if band:
        rep.add("WARN", "format.header_footer", "text in the page header/footer band, which some parsers skip", band[:5])

    # Page fill: a big gap at the bottom of the last page reads as unfinished; a nearly empty last page as spill-over.
    last = doc.pages[-1]
    if last.words:
        bottom = max(w.y1 for w in last.words)
        gap_in = (last.height - bottom) / 72
        used = (bottom - min(w.y0 for w in last.words)) / last.height
        if n > 1 and used < 0.4:
            rep.add("WARN", "format.spill", f"page {n} is only {used:.0%} used: cut to {n - 1} page(s) or fill it")
        elif gap_in > ctx.max_gap:
            rep.add("WARN", "format.fill", f"{gap_in:.1f} in of empty space at the bottom of page {n}: fill the page")
        else:
            rep.add("PASS", "format.fill", f"page {n} filled ({gap_in:.1f} in left at the bottom)")

    size_m = re.search(r"\((\w+)\)", info.get("Page size", ""))
    rep.add("INFO", "format.paper", f"paper size {size_m[1] if size_m else info.get('Page size', '?')}: "
            "use letter for US/Canada, A4 elsewhere")
