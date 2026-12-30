#!/usr/bin/env python3
"""Make 3D (EPUB) editions of the library's book pages and add the "Read in 3D" button.

  pip install lxml
  python3 make_3d.py /path/to/library          # folder holding index.html, book/ and 3d/

Safe to run again: unchanged books give identical files, and a page never gets two buttons.
Pages without a 3D edition get no button. Problems are listed in 3d-report.csv next to this script.
"""
import csv, re, sys, zipfile
import xml.etree.ElementTree as ET   # the 3D reader refuses pages that are not valid XML
from multiprocessing import Pool
from html import escape
from pathlib import Path
import lxml.html as LH

BUTTON = ('<div class="acts"><a class="btn b3d" href="../3d/open/?book={id}" data-en="Read in 3D" '
          'style="background:transparent;color:var(--ink);border:1.5px solid var(--edge)">3D-யில் படிக்க</a></div>')
STAMP = (2026, 1, 1, 0, 0, 0)   # fixed, so an unchanged book keeps the same fingerprint and readers keep their notes
flat = lambda s: re.sub(r"\s+", " ", s or "").strip()
squash = lambda s: re.sub(r"\s+", "", s)

def lines(e):
    """Text of an element, split at <br>."""
    out = [""]
    def walk(x):
        out[-1] += x.text or ""
        for c in x:
            if c.tag == "br": out.append("")
            elif isinstance(c.tag, str): walk(c)
            out[-1] += c.tail or ""
    walk(e)
    return [flat(t) for t in out if flat(t)]

def verse(p):
    out = []
    for s in p.xpath("./span"):
        nums = [flat(i.text_content()) for i in s.xpath(".//i")]
        for i in s.xpath(".//i"): i.drop_tree() if i.getparent() is not None else None
        out.append(flat(s.text_content()) + "".join(f"  [{n}]" for n in nums if n))
    num = flat("".join(i.text_content() for i in p.xpath("./i")))
    if num and out:
        if p.get("class") == "li": out[0] = f"{num}. {out[0]}"
        else: out[-1] += f"  ({num})"
    return out

def chapter(section):
    html = []
    for e in section:
        if not isinstance(e.tag, str): continue
        if e.tag in ("h1", "h2", "h3", "h4"):
            small = [flat(x.text_content()) for x in e.xpath(".//small")]
            for x in e.xpath(".//small"): x.drop_tree()
            html.append(f"<h2>{escape(flat(e.text_content()))}</h2>")
            html += [f"<p>{escape(t)}</p>" for t in small if t]
        else:
            ls = verse(e) if e.tag == "p" and e.xpath("./span") else lines(e)
            if ls: html.append("<p>" + "<br/>".join(map(escape, ls)) + "</p>")
    return "".join(html)

def convert(page, out):
    d = LH.fromstring(re.sub("[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", page.read_text(encoding="utf-8")))
    title = flat(d.xpath("string(//header//h1)"))
    author = flat(d.xpath("string(//header//p[@data-en])"))
    sections = d.xpath("//section[contains(concat(' ',@class,' '),' ch ')]")
    if not title or not sections: raise ValueError("no title or no chapters")
    source = squash("".join(s.text_content() for s in sections))
    chapters = [chapter(s) for s in sections]
    kept = squash(LH.fromstring("<div>" + "".join(chapters) + "</div>").text_content())
    letters = lambda s: sorted(c for c in s if c not in "[]().")
    warn = []
    if [c for c in letters(source)] != letters(kept): warn.append("text differs from the page")
    if "\ufffd" in source: warn.append("broken characters")
    tamil = sum("\u0b80" <= c <= "\u0bff" for c in source)
    if tamil < len(source) * .5: warn.append("less than half Tamil: check the encoding")
    credit = d.xpath("//details[contains(@class,'credit')]")
    if credit:  # Project Madurai asks for its header page to stay with every copy
        body = "".join("<p>" + "<br/>".join(map(escape, lines(p))) + "</p>" for p in credit[0].xpath(".//h3|.//p"))
        chapters.append(f"<h2>{escape(flat(credit[0].xpath('string(./summary)')))}</h2>{body}")
    else: warn.append("no source credit")
    ids = range(len(chapters))
    opf = ('<?xml version="1.0" encoding="utf-8"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="id">'
           '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
           f'<dc:identifier id="id">tamil-library:{escape(page.stem)}</dc:identifier><dc:title>{escape(title)}</dc:title>'
           f'<dc:creator>{escape(author)}</dc:creator><dc:language>ta</dc:language>'
           '<meta property="dcterms:modified">2026-01-01T00:00:00Z</meta></metadata><manifest>'
           '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
           + "".join(f'<item id="c{i}" href="c{i}.xhtml" media-type="application/xhtml+xml"/>' for i in ids)
           + "</manifest><spine>" + "".join(f'<itemref idref="c{i}"/>' for i in ids) + "</spine></package>")
    wrap = lambda b, ns="": ('<?xml version="1.0" encoding="utf-8"?><html xmlns="http://www.w3.org/1999/xhtml"' + ns + ' lang="ta">'
                      f"<head><title>{escape(title)}</title></head><body>{b}</body></html>")
    names = [flat(LH.fromstring("<div>" + c + "</div>").xpath("string(.//h2)")) or str(i + 1) for i, c in enumerate(chapters)]
    nav = wrap('<nav epub:type="toc"><ol>' + "".join(f'<li><a href="c{i}.xhtml">{escape(n)}</a></li>' for i, n in enumerate(names))
               + "</ol></nav>", ' xmlns:epub="http://www.idpf.org/2007/ops"')
    with zipfile.ZipFile(out, "w") as z:
        def put(name, text, how=zipfile.ZIP_DEFLATED):
            z.writestr(zipfile.ZipInfo(name, STAMP), text, how)
        put("mimetype", "application/epub+zip", zipfile.ZIP_STORED)
        put("META-INF/container.xml", '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0"><rootfiles>'
            '<rootfile full-path="c.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        put("c.opf", opf); put("nav.xhtml", nav)
        for i, c in enumerate(chapters): ET.fromstring(wrap(c)); put(f"c{i}.xhtml", wrap(c))
    return title, len(chapters), warn

def add_button(page):
    s = page.read_text(encoding="utf-8")
    if "b3d" in s: return True
    at = s.find('<div class="rd">')
    end = s.rfind("</div>", 0, at)          # closes .info, right after the existing buttons
    if at < 0 or end < 0: return False
    page.write_text(s[:end] + BUTTON.format(id=page.stem) + s[end:], encoding="utf-8", newline="\n")
    return True

def one(job):
    p, out = job
    try:
        title, n, warn = convert(p, out / (p.stem + ".epub"))
        if not add_button(p): warn.append("button not added")
    except Exception as e:
        title, n, warn = "", 0, [f"FAILED: {e}"]
        (out / (p.stem + ".epub")).unlink(missing_ok=True)
    return [p.name, title, n, "; ".join(warn)]

def main():
    if len(sys.argv) not in (2, 4): sys.exit(__doc__)
    root = Path(sys.argv[1]); out = root / "3d" / "books"; out.mkdir(parents=True, exist_ok=True)
    pages = sorted((root / "book").glob("*.html"))
    if len(sys.argv) > 3: pages = pages[int(sys.argv[2]):int(sys.argv[3])]   # a part of the list, for long runs
    with Pool() as pool: rows = pool.map(one, [(p, out) for p in pages], 4)
    bad = sum(bool(r[3]) for r in rows)
    report = Path(__file__).with_name("3d-report.csv")
    with open(report, "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows([["file", "title", "chapters", "problems"], *rows])
    print(f"{len(pages)} books, {bad} to check. See {report}")
if __name__ == "__main__": main()
