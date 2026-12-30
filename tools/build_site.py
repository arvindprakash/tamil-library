#!/usr/bin/env python3
"""Writes assets/catalog.js and the shelves of index.html.   python3 build_site.py SITE"""
import json,re,sys,html,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from make_library import CATS,COL
site=Path(sys.argv[1]); HOME=12
cat=(site/'assets/catalog.js').read_text(encoding='utf-8'); keep=Path(__file__).with_name('pilot_catalog.js')
if not keep.exists(): keep.write_text(cat,encoding='utf-8')
old=keep.read_text(encoding='utf-8'); tail=old[old.index('COLORS='):old.index('var BOOKS=')]
books=[json.loads(l.rstrip(',')) for l in old[old.index('var BOOKS=['):].split('\n') if l.startswith('["pmuni')]
res=[x for f in sorted(Path(__file__).with_name('state').glob('*.json')) for x in json.loads(f.read_text(encoding='utf-8'))]
books+=[r for r,i in res if len(r)>5 and i['chapters']]
books=[b for b in books if (site/'book'/f'{b[0]}.html').exists()]; books.sort(key=lambda b:b[0])
n=collections.Counter(b[1] for b in books); seen=collections.Counter()
for b in books:                       # parts that share a title get a number
    if n[b[1]]>1: seen[b[1]]+=1; k=seen[b[1]]; b[2]+=f' – {k}'; b[1]+=f' – {k}'
J=lambda x:json.dumps(x,ensure_ascii=False,separators=(',',':'))
used=collections.Counter(b[5] for b in books); order=[i for i in range(len(CATS)) if used[i]]; new={o:n for n,o in enumerate(order)}
for b in books: b[5]=new[b[5]]
cats=[CATS[i] for i in order]
(site/'assets/catalog.js').write_text('var CATS='+J(cats)+','+tail+'var BOOKS=[\n'+',\n'.join(map(J,books))+'\n];\n',encoding='utf-8',newline='\n')
MOT=json.loads(re.search(r'MOTIFS=(\[.*?\]);',tail,re.S)[1]); e=lambda s:html.escape(s,quote=True); H=''
for c,(ta,en) in enumerate(cats):
    l=[b for b in books if b[5]==c]
    H+=f'<section><div class="sh"><h2 data-en="{e(en)}">{ta}</h2>'
    if len(l)>HOME: H+=f'<a href="#cat-{c}"><span data-en="All">அனைத்தும்</span> {len(l)}</a>'
    H+='</div><div class="shelf">'
    for b in l[:HOME]:
        k=COL[b[6]]; H+=(f'<a class="cover" href="book/{b[0]}.html" style="background:{k[0]};color:{k[1]}"><b class="s{b[8]}" data-en="{e(b[2] or b[1])}">{e(b[1])}</b>'
          f'<svg aria-hidden="true" viewBox="0 0 100 100" width="76" height="76" fill="none" stroke="{k[2]}" stroke-width="3"><path d="{MOT[b[7]]}"/></svg><small data-en="{e(b[4] or b[3])}">{e(b[3])}</small></a>')
    H+='</div></section>'
s=(site/'index.html').read_text(encoding='utf-8')
s=re.sub(r'(<main id="shelves"><a id="cont" hidden></a>).*?(</main>)',lambda m:m[1]+H+m[2],s,1,re.S)
s=re.sub(r'தமிழ் நூலகம்: [\d,]+ தமிழ் நூல்கள்',f'தமிழ் நூலகம்: {len(books):,} தமிழ் நூல்கள்',s)
s=re.sub(r'<meta name="claude:search"[^>]*>\n?','',s)
(site/'index.html').write_text(s,encoding='utf-8',newline='\n')
print(len(books),'books;',', '.join(f'{b} {used[order[i]]}' for i,(a,b) in enumerate(cats)))
d=[t for t,n in collections.Counter(b[1] for b in books).items() if n>1]; print('repeated titles',len(d),d[:12])
