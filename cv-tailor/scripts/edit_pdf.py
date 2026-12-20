#!/usr/bin/env python3
"""Swap approved wording in a PDF CV, keeping its layout, fonts and colours.

Usage:
    python edit_pdf.py INPUT.pdf CHANGES.json OUTPUT_DIR

CHANGES.json is a list of objects of two kinds:
  {"find": "...", "replace": "..."}  swap words. Keep "find" short: the words
      that change plus enough context to be unique. It must sit on one line.
  {"after": "...", "add": "..."}     add a new line below the line holding
      "after" (use the last words of the bullet it should follow). If that
      line has a bullet, the new line gets one too. Text below moves down.

The output PDF keeps the input file name. A JSON report goes to stdout, and
before/after page images go to OUTPUT_DIR/check/ for a visual check.

Needs PyMuPDF (pip install pymupdf).
"""
import json
import os
import re
import subprocess
import sys

try:
    import pymupdf
except ImportError:
    try:
        import fitz as pymupdf
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "pymupdf"], check=False)
        import pymupdf

FONT_DIRS = ["/usr/share/fonts", "/usr/local/share/fonts", os.path.expanduser("~/.fonts"),
             "/Library/Fonts", "/System/Library/Fonts", "C:/Windows/Fonts"]
_font_cache = {}
_used_chars = {}
_system_fonts = None


def clean_name(name):
    """'ABCDEF+Carlito-Bold' -> 'Carlito-Bold'."""
    return name.split("+", 1)[1] if "+" in name else name


def system_fonts():
    global _system_fonts
    if _system_fonts is None:
        _system_fonts = {}
        for d in FONT_DIRS:
            for root, _, files in os.walk(d):
                for f in files:
                    if f.lower().endswith((".ttf", ".otf")):
                        key = re.sub(r"[^a-z0-9]", "", os.path.splitext(f)[0].lower())
                        _system_fonts.setdefault(key, os.path.join(root, f))
    return _system_fonts


def embedded_font(doc, page, span_font):
    """Return (pymupdf.Font, buffer) for the font embedded under this name, or None."""
    for fi in page.get_fonts():
        xref, basefont = fi[0], fi[3]
        if clean_name(basefont) == clean_name(span_font) or basefont == span_font:
            key = ("emb", xref)
            if key not in _font_cache:
                try:
                    _n, _e, _t, buf = doc.extract_font(xref)
                    _font_cache[key] = (pymupdf.Font(fontbuffer=buf), buf) if buf else None
                except Exception:
                    _font_cache[key] = None
            return _font_cache[key]
    return None


def font_for(doc, page, span, text):
    """Pick the best font that can draw `text`. Returns (Font, buffer, kind)."""
    name = span["font"]
    emb = embedded_font(doc, page, name)
    # A subset font may list a letter but hold no shape for it, so only trust
    # letters the original PDF already drew in this font.
    used = _used_chars.get(clean_name(name), set())
    if emb and all(c in used for c in text if c != " "):
        return emb[0], emb[1], "embedded"
    key = re.sub(r"[^a-z0-9]", "", clean_name(name).lower())
    path = system_fonts().get(key)
    if path:
        f = pymupdf.Font(fontfile=path)
        if all(f.has_glyph(ord(c)) for c in text if c != " "):
            return f, open(path, "rb").read(), "system"
    flags = span["flags"]
    serif, mono, bold, italic = flags & 4, flags & 8, flags & 16, flags & 2
    base = "cour" if mono else ("tiro" if serif else "helv")
    code = {"helv": ["helv", "heit", "hebo", "hebi"], "tiro": ["tiro", "tiit", "tibo", "tibi"],
            "cour": ["cour", "coit", "cobo", "cobi"]}[base][(2 if bold else 0) + (1 if italic else 0)]
    return pymupdf.Font(code), None, "fallback"


def line_chars(line):
    chars = []
    for span in line["spans"]:
        for ch in span["chars"]:
            chars.append((ch["c"], pymupdf.Rect(ch["bbox"]), span))
    return chars


def right_limit(page, line, block_lines):
    """How far right this line may grow: the widest line in its column, or the page margin."""
    x0 = line["bbox"][0]
    same_col = [l["bbox"][2] for l in block_lines if abs(l["bbox"][0] - x0) < 40]
    return max(same_col + [line["bbox"][2]]) + 1.0


def apply_change(doc, page, change, all_lines):
    find, repl = change["find"], change["replace"]
    for line, block_lines in all_lines:
        chars = line_chars(line)
        text = "".join(c for c, _, _ in chars)
        idx = text.find(find)
        if idx < 0:
            continue
        if text.find(find, idx + 1) >= 0:
            return {"status": "not_unique", "detail": "Appears twice on one line. Add context."}
        start_span = chars[idx][2]
        tail_chars = chars[idx + len(find):]
        # Pieces to redraw: the replacement (in the font of the first replaced char),
        # then the rest of the line, span by span.
        pieces = [(repl, start_span)]
        for c, _, sp in tail_chars:
            if pieces and pieces[-1][1] is sp:
                pieces[-1] = (pieces[-1][0] + c, sp)
            else:
                pieces.append((c, sp))
        x_start = chars[idx][1].x0
        old_end = line["bbox"][2]
        limit = right_limit(page, line, block_lines)
        plan, x, kinds = [], x_start, set()
        for txt, sp in pieces:
            f, buf, kind = font_for(doc, page, sp, txt)
            kinds.add(kind)
            plan.append((txt, sp, f, buf, x, kind))
            x += f.text_length(txt, fontsize=sp["size"])
        if x > limit:
            return {"status": "overflow",
                    "detail": f"New text runs {x - limit:.0f}pt past the line edge. Not applied."}
        # Remove old text from the match start to the line end (keep backgrounds and lines).
        y0, y1 = line["bbox"][1], line["bbox"][3]
        h = y1 - y0
        r = pymupdf.Rect(x_start - 0.2, y0 + h * 0.2, old_end + 0.5, y1 - h * 0.2)
        page.add_redact_annot(r, fill=False)
        page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE,
                              graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
                              text=pymupdf.PDF_REDACT_TEXT_REMOVE)
        for txt, sp, f, buf, px, kind in plan:
            alias = "cvt" + re.sub(r"[^A-Za-z0-9]", "", clean_name(sp["font"]))[:20] + kind[:3]
            kw = {"fontsize": sp["size"], "color": pymupdf.sRGB_to_pdf(sp["color"])}
            if buf:
                page.insert_font(fontname=alias, fontbuffer=buf)
                kw.update(fontname=alias)
            else:
                kw.update(fontname=f.name if f.name in ("helv", "tiro", "cour") else
                          {"Helvetica": "helv"}.get(f.name, _base14_code(sp)))
            page.insert_text((px, sp["origin"][1]), txt, **kw)
        status = "ok" if kinds <= {"embedded"} else ("ok_system_font" if "fallback" not in kinds else "font_changed")
        detail = {"ok": "Same font.",
                  "ok_system_font": "Same font family, loaded from the system.",
                  "font_changed": "The PDF lacks some letters in its font. A similar font was used. Check the look."}[status]
        return {"status": status, "detail": detail}
    return {"status": "not_found",
            "detail": "Not found on a single line. Use a shorter phrase, or it may wrap across lines."}


def _wrap(text, font, size, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if font.text_length(trial, fontsize=size) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _bg_color(page, rect):
    """Sample the background colour just inside the left edge of the area."""
    pix = page.get_pixmap(clip=pymupdf.Rect(rect.x0 + 1, rect.y0, rect.x0 + 4, rect.y0 + 3), dpi=72)
    if pix.width == 0 or pix.height == 0:
        return (1, 1, 1)
    r, g, b = pix.pixel(0, 0)[:3]
    return (r / 255, g / 255, b / 255)


def apply_add(doc, page, change):
    """Add a new line (or bullet) below the line that holds `after`.
    Text below it in the same column moves down to make room."""
    anchor, new = change["after"], change["add"]
    lines = [l for l, _ in page_lines(page)]
    target = None
    for l in lines:
        t = "".join(c["c"] for sp in l["spans"] for c in sp["chars"])
        if anchor in t:
            if target is not None:
                return {"status": "not_unique", "detail": "Anchor appears twice. Add context."}
            target = (l, t)
    if target is None:
        return {"status": "not_found", "detail": "Anchor not found on a single line. Use the last words of the bullet."}
    line, text = target
    lb = pymupdf.Rect(line["bbox"])
    span = line["spans"][0]
    size = span["size"]
    text_x = lb.x0
    # The anchor's paragraph (its block); its first line carries the bullet, if any.
    block_first = None
    for b in page.get_text("rawdict")["blocks"]:
        if b.get("type") == 0 and any(l2["bbox"] == line["bbox"] for l2 in b["lines"]):
            block_first = pymupdf.Rect(b["lines"][0]["bbox"])
    block_first = block_first or lb
    text_x = min(text_x, block_first.x0)
    gutter = 16 if change.get("bullet", True) else 0
    # Column: left edge just left of the bullet, unless another column's text sits there.
    left = text_x - gutter - 3
    others = [pymupdf.Rect(l["bbox"]) for l in lines if pymupdf.Rect(l["bbox"]).x1 < left]
    if others:
        left = max(left, max(r.x1 for r in others) + 2)
    # A column to the right: 3+ lines starting at the same x, past the anchor line.
    col_right = page.rect.width
    starts = {}
    for l in lines:
        r = pymupdf.Rect(l["bbox"])
        if r.x0 > lb.x1 + 8:
            starts.setdefault(round(r.x0), []).append(r)
    groups = [x for x, rs in starts.items() if len(rs) >= 3]
    if groups:
        col_right = min(groups) - 4
    col_lines = [pymupdf.Rect(l["bbox"]) for l in lines
                 if left - 1 <= pymupdf.Rect(l["bbox"]).x0 < col_right]
    right = min(max([r.x1 for r in col_lines] + [lb.x1]) + 1, col_right)
    below = sorted([r for r in col_lines if r.y0 > lb.y1 - 1], key=lambda r: r.y0)
    # Spacing: copy the gap between this item and the item above it (same indent).
    above = [r for r in col_lines if r.y1 <= block_first.y0 + 1 and abs(r.x0 - block_first.x0) < 2]
    if above:
        para_gap = block_first.y0 - max(above, key=lambda r: r.y0).y0
    elif below:
        para_gap = below[0].y0 - lb.y0
    else:
        para_gap = (lb.y1 - lb.y0) * 1.3
    if para_gap > size * 2.5 or para_gap < size:
        para_gap = (lb.y1 - lb.y0) * 1.3
    line_gap = (lb.y1 - lb.y0) * 1.05
    f, buf, kind = font_for(doc, page, span, new)
    wrapped = _wrap(new, f, size, right - text_x)
    shift = para_gap + line_gap * (len(wrapped) - 1)
    bottom = max([r.y1 for r in below] + [lb.y1])
    if bottom + shift > page.rect.height - 18:
        return {"status": "no_space", "detail": "No room left at the bottom of this column. Not applied."}
    region_right = right + 4
    # Include lines and shapes in this column (section rules, dots) so they move whole.
    for d in page.get_drawings():
        r = d["rect"]
        if r.y0 > lb.y1 and r.y1 < bottom + 4 and r.x0 >= left - 1 and r.x1 <= col_right + 1 \
                and r.width < (col_right - left) + 2:
            region_right = max(region_right, r.x1 + 1)
    region = pymupdf.Rect(left, lb.y1 + 0.5, min(col_right, region_right), bottom + 2)
    if below:
        snap = pymupdf.open()
        snap.insert_pdf(doc, from_page=page.number, to_page=page.number)
        bg = _bg_color(page, region)
        page.add_redact_annot(region, fill=bg)
        page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE,
                              graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
                              text=pymupdf.PDF_REDACT_TEXT_REMOVE)
        page.show_pdf_page(region + (0, shift, 0, shift), snap, 0, clip=region)
    alias = "cvt" + re.sub(r"[^A-Za-z0-9]", "", clean_name(span["font"]))[:20] + kind[:3]
    kw = {"fontsize": size, "color": pymupdf.sRGB_to_pdf(span["color"])}
    if buf:
        page.insert_font(fontname=alias, fontbuffer=buf)
        kw["fontname"] = alias
    else:
        kw["fontname"] = _base14_code(span)
    base_y = span["origin"][1] + para_gap
    if gutter:
        # Copy whatever marks the first line of the anchor's paragraph (a bullet
        # character or a drawn dot) to the new line.
        snap2 = pymupdf.open()
        snap2.insert_pdf(doc, from_page=page.number, to_page=page.number)
        g = pymupdf.Rect(left, block_first.y0, text_x - 0.5, block_first.y1)
        dy = (lb.y0 + para_gap) - block_first.y0
        if g.width > 1:
            page.show_pdf_page(g + (0, dy, 0, dy), snap2, 0, clip=g)
    for i, wl in enumerate(wrapped):
        page.insert_text((text_x, base_y + i * line_gap), wl, **kw)
    status = {"embedded": "ok", "system": "ok_system_font", "fallback": "font_changed"}[kind]
    return {"status": status, "detail": f"Added {len(wrapped)} line(s). Text below moved down {shift:.0f}pt."}


def _base14_code(span):
    flags = span["flags"]
    base = "cour" if flags & 8 else ("tiro" if flags & 4 else "helv")
    return {"helv": ["helv", "heit", "hebo", "hebi"], "tiro": ["tiro", "tiit", "tibo", "tibi"],
            "cour": ["cour", "coit", "cobo", "cobi"]}[base][(2 if flags & 16 else 0) + (1 if flags & 2 else 0)]


def page_lines(page):
    d = page.get_text("rawdict")
    out = []
    for b in d["blocks"]:
        if b.get("type") != 0:
            continue
        for l in b["lines"]:
            out.append((l, b["lines"]))
    return out


def render(doc, folder, tag):
    os.makedirs(folder, exist_ok=True)
    paths = []
    for i, p in enumerate(doc):
        path = os.path.join(folder, f"page{i + 1}_{tag}.png")
        p.get_pixmap(dpi=110).save(path)
        paths.append(path)
    return paths


def main():
    src, changes_path, out_dir = sys.argv[1], sys.argv[2], sys.argv[3]
    changes = json.load(open(changes_path, encoding="utf-8"))
    os.makedirs(out_dir, exist_ok=True)
    doc = pymupdf.open(src)
    for p in doc:
        for b in p.get_text("rawdict")["blocks"]:
            for l in b.get("lines", []):
                for sp in l["spans"]:
                    _used_chars.setdefault(clean_name(sp["font"]), set()).update(
                        ch["c"] for ch in sp["chars"])
    check = os.path.join(out_dir, "check")
    render(doc, check, "before")
    results = []
    # Swaps first, then added lines (which move text down).
    changes = [c for c in changes if "find" in c] + [c for c in changes if "after" in c]
    for ch in changes:
        res = {"status": "not_found", "detail": "Not found on a single line."}
        key = ch.get("find") or ch.get("after")
        for page in doc:
            if key not in page.get_text().replace("\n", " ") and key not in page.get_text():
                continue
            if "after" in ch:
                res = apply_add(doc, page, ch)
            else:
                res = apply_change(doc, page, ch, page_lines(page))
            if res["status"] != "not_found":
                res["page"] = page.number + 1
                break
        results.append({**ch, **res})
    out_path = os.path.join(out_dir, os.path.basename(src))
    try:
        doc.subset_fonts()
    except Exception:
        pass
    doc.save(out_path, garbage=3, deflate=True)
    after = pymupdf.open(out_path)
    render(after, check, "after")
    text_after = "".join(p.get_text() for p in after)
    for r in results:
        if r["status"].startswith("ok") or r["status"] == "font_changed":
            want = r.get("replace") or r.get("add")
            if " ".join(want.split()) not in " ".join(text_after.split()):
                r["status"], r["detail"] = "verify_failed", "Replacement not found in the saved PDF text."
    print(json.dumps({"output": out_path, "check_images": check,
                      "pages_before": doc.page_count, "pages_after": after.page_count,
                      "results": results}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
