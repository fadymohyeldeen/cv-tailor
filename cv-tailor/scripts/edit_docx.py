#!/usr/bin/env python3
"""Swap approved wording in a Word CV, keeping its fonts and styles.

Usage:
    python edit_docx.py INPUT.docx CHANGES.json OUTPUT_DIR

CHANGES.json is a list of {"find": "...", "replace": "..."} swaps and
{"after": "...", "add": "..."} new lines (added as a new paragraph after the
one holding "after", with the same style and bullet).
The output keeps the input file name. If LibreOffice is installed, a PDF with
the same base name is made too. A JSON report goes to stdout.

Needs python-docx (pip install python-docx).
"""
import copy
import json
import os
import shutil
import subprocess
import sys

try:
    import docx
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "python-docx"], check=False)
    import docx


def all_paragraphs(document):
    def walk(container):
        for p in container.paragraphs:
            yield p
        for t in getattr(container, "tables", []):
            for row in t.rows:
                for cell in row.cells:
                    yield from walk(cell)
    yield from walk(document)
    for s in document.sections:
        for part in (s.header, s.footer):
            yield from walk(part)


def replace_in_paragraph(p, find, repl):
    runs = p.runs
    text = "".join(r.text for r in runs)
    idx = text.find(find)
    if idx < 0:
        return 0
    # Map the match onto runs. The new words take the style of the run where the match starts.
    pos, start_run = 0, None
    end = idx + len(find)
    for i, r in enumerate(runs):
        r_start, r_end = pos, pos + len(r.text)
        if start_run is None and r_start <= idx < r_end:
            start_run = i
            r.text = r.text[:idx - r_start] + repl + (r.text[end - r_start:] if end <= r_end else "")
        elif start_run is not None and r_start < end:
            r.text = r.text[end - r_start:] if end < r_end else ""
        pos = r_end
        if pos >= end and start_run is not None:
            break
    return 1


def add_after(p, text):
    """Insert a new paragraph after p with the same paragraph style and bullet,
    and the font of p's first run."""
    new = copy.deepcopy(p._p)
    for child in list(new):
        if child.tag != docx.oxml.ns.qn("w:pPr"):
            new.remove(child)
    first_r = next((r._r for r in p.runs if r.text.strip()), None)
    r = copy.deepcopy(first_r) if first_r is not None else docx.oxml.OxmlElement("w:r")
    for child in list(r):
        if child.tag != docx.oxml.ns.qn("w:rPr"):
            r.remove(child)
    t = docx.oxml.OxmlElement("w:t")
    t.text = text
    t.set(docx.oxml.ns.qn("xml:space"), "preserve")
    r.append(t)
    new.append(r)
    p._p.addnext(new)


def main():
    src, changes_path, out_dir = sys.argv[1], sys.argv[2], sys.argv[3]
    changes = json.load(open(changes_path, encoding="utf-8"))
    os.makedirs(out_dir, exist_ok=True)
    document = docx.Document(src)
    paragraphs = list(all_paragraphs(document))
    results = []
    changes = [c for c in changes if "find" in c] + [c for c in changes if "after" in c]
    for ch in changes:
        if "after" in ch:
            hits = [p for p in paragraphs if ch["after"] in p.text]
            if len(hits) != 1:
                results.append({**ch, "status": "not_found" if not hits else "not_unique"})
                continue
            add_after(hits[0], ch["add"])
            results.append({**ch, "status": "ok"})
            continue
        hits = sum(1 for p in paragraphs if ch["find"] in p.text)
        if hits == 0:
            results.append({**ch, "status": "not_found"})
            continue
        if hits > 1:
            results.append({**ch, "status": "not_unique", "detail": f"Found in {hits} places. Add context."})
            continue
        for p in paragraphs:
            if ch["find"] in p.text:
                replace_in_paragraph(p, ch["find"], ch["replace"])
                ok = ch["replace"] in p.text
                results.append({**ch, "status": "ok" if ok else "verify_failed"})
                break
    out_path = os.path.join(out_dir, os.path.basename(src))
    document.save(out_path)
    pdf_path = None
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if soffice:
        subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", out_dir, out_path],
                       capture_output=True, timeout=180)
        candidate = os.path.splitext(out_path)[0] + ".pdf"
        pdf_path = candidate if os.path.exists(candidate) else None
    print(json.dumps({"output_docx": out_path, "output_pdf": pdf_path, "results": results},
                     indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
