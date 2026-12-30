"""Make a build work from any folder: python3 portable.py site/out  (built with BOOKWORM_BASE_PATH=/3d)

Next.js writes the site's folder into every file. This replaces it with self.__BW, which a small
script at the top of each page works out from the page's own address.
"""
import json, re, shutil, sys
from pathlib import Path
B = "/3d"
out = Path(sys.argv[1])
for f in ["404.html", "bookworm-demo.mp4", "demo.pdf", "demo-en.pdf", "library.png"]: (out / f).unlink(missing_ok=True)
for d in ["404", "_not-found"]: shutil.rmtree(out / d, ignore_errors=True)
for f in out.rglob("*.txt"):                       # page data for in-app navigation, which this build does not use
    if f.name == "index.txt" or f.name.startswith("__next"): f.unlink()
for f in (out / "_next").rglob("*.js"):
    s = f.read_text(encoding="utf-8")
    n = re.sub(r'"' + B + r'((?:/[^"\\]*)?)"', lambda m: '(self.__BW+"' + m[1] + '")' if m[1] else "(self.__BW)", s)
    # This edition has no device sync, so the original author's Firebase settings are left out.
    n = re.sub(r'\b(projectId|appId|storageBucket|apiKey|authDomain|messagingSenderId|projectNumber):"[^"]*(?:AIza|bookworm-sync|\d{12})[^"]*"', r'\1:""', n)
    if n != s: f.write_text(n, encoding="utf-8")
HEAD = r'''<script>(function(){var b=location.pathname.replace(/\/index\.html$/,"").replace(/\/+$/,"").replace(/\/(open|read)$/,"");self.__BW=b;
%s.forEach(function(p){var s=document.createElement("script");s.async=true;s.setAttribute("src",b+p);document.head.appendChild(s)})})()</script>'''
for f in out.rglob("*.html"):
    s = f.read_text(encoding="utf-8")
    up = "../" * (len(f.relative_to(out).parts) - 1) or "./"
    tag = re.compile(r'<script src="' + B + r'(/[^"]+)"([^>]*)></script>')
    srcs = [m[1] for m in tag.finditer(s) if "noModule" not in m[2]]
    s = tag.sub("", s)
    s = re.sub(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)',
               lambda m: f"self.__next_f.push([1,{m[1]}" + (f""".split('"{B}/').join('"'+self.__BW+'/')""" if B + "/" in m[1] else "") + "])", s)
    s = re.sub(r'(href|src)="' + B + '/', lambda m: f'{m[1]}="{up}', s)
    s = s.replace('href="/index.html"', f'href="{up}../index.html"').replace("url(&quot;" + B + "/", "url(&quot;../../../")
    s = s.replace("<head>", "<head>" + HEAD % json.dumps(list(dict.fromkeys(srcs))), 1)
    f.write_text(s, encoding="utf-8")
def fixed(f):
    s = f.read_text(encoding="utf-8")
    if f.suffix == ".html": s = re.sub(r"self\.__next_f\.push\(.*?</script>", "", s, flags=re.S)  # corrected on load, above
    return re.search(r'["(;]' + B + r'[/"]', s)
left = [str(f) for f in out.rglob("*") if f.suffix in (".js", ".html", ".css") and fixed(f)]
print("Portable build ready." if not left else "Fixed address left in: " + ", ".join(left))
