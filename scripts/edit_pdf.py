#!/usr/bin/env python3
"""Swap approved wording in a PDF CV, keeping its layout, fonts and colours.

Usage:
    python edit_pdf.py INPUT.pdf CHANGES.json OUTPUT_DIR

CHANGES.json is a list of {"find": "...", "replace": "..."} objects.
Keep each "find" short: only the words that change, plus enough context to be
unique in the CV. Each "find" must sit on one line of the PDF.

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
    for ch in changes:
        res = {"status": "not_found", "detail": "Not found on a single line."}
        for page in doc:
            if ch["find"] not in page.get_text():
                continue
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
            if r["replace"] not in text_after.replace("\n", " "):
                r["status"], r["detail"] = "verify_failed", "Replacement not found in the saved PDF text."
    print(json.dumps({"output": out_path, "check_images": check,
                      "pages_before": doc.page_count, "pages_after": after.page_count,
                      "results": results}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
