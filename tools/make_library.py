#!/usr/bin/env python3
"""Project Madurai pages -> Tamil Library website pages.

  python3 make_library.py SOURCE SITE [first last]
  SOURCE  folder with pmuni*.html and, if you have it, pmworks.html or index.json (titles, authors, genres)
  SITE    the website folder (index.html, assets/, book/, 3d/)
Books already listed in KEEP are left as they are. Afterwards run: python3 make_3d.py SITE
"""
import json,re,sys,html,collections
from pathlib import Path
from multiprocessing import Pool
sys.path.insert(0,str(Path(__file__).parent))
from pm_text import text,HR,H,HE,B,BE,C,CE
KEEP={'0001','0002','0003','0068','0069'}
MERGE=1_300_000      # parts of one work are joined when their pages total less than this
TA=re.compile('[\u0b80-\u0bff]'); MARK=re.compile('[\x01-\x07]')
flat=lambda s:re.sub(r'\s+',' ',MARK.sub('',s)).strip()
vis=lambda s:len(re.sub('[\u0bbe-\u0bcd\u0bd7]','',s))
esc=lambda s:html.escape(s,quote=True)
tam=lambda s:len(TA.findall(s))

# ---------- credits, body, footer ----------
INTACT=re.compile(r'head\w*\s*(?:page|part)\s*is\s*kept\s*intact[ \t]*\.*',re.I)
CREDIT=re.compile(r'voluntary,?\s*worldwide|distribute\s+this\s+(?:tamil\s+)?file|To view the Tamil text correctly',re.I)
FOOT=re.compile(r'(?:this|the)\s*(?:unicode\s+|etext\s+|tamil\s+|html\s+)?(?:web\s*)?(?:page|file|version|site)\b.{0,60}?(?:updated|revised|put\s*up|modified)|(?:feel free to|please)\s+(?:feel free to\s+)?send\b.{0,60}(?:correction|comment)|^\s*go\s*to the top of this',re.I)
def split(t):
    hdr,cred,body=[],[],[]; first=True
    for s in t.split(HR):
        m=None
        for m in INTACT.finditer(s): pass
        if m or (CREDIT.search(s) and len(s)<8000):
            if first: hdr,body,first=body,[],False
            cred.append(s[:m.end()] if m else s)
            if m: body.append(s[m.end():])
        else: body.append(s)
    b='\n\n'.join(body).rstrip(); ls=b.split('\n'); foot=''
    for i in range(max(0,len(ls)-25),len(ls)):
        m=FOOT.search(ls[i])
        if m:
            rest='\n'.join(ls[i:])
            if tam(rest)<15 and len(rest)<900: b='\n'.join(ls[:i]+[ls[i][:m.start()]]); foot=ls[i][m.start():]+'\n'+'\n'.join(ls[i+1:])
            break
    return '\n'.join(hdr),'\n'.join(cred)+'\n\n'+foot,b

# ---------- blocks ----------
KEYW=re.compile(r'(அத்தியாயம்|அதிகாரம்|படலம்|பாகம்|காண்டம்|சருக்கம்|பருவம்|காட்சி|அங்கம்|காதை|இலம்பகம்|தந்திரம்|திருமுறை|பதிகம்|முன்னுரை|முகவுரை|பதிப்புரை|அணிந்துரை|பாயிரம்|கடவுள் வாழ்த்து|காப்பு|உள்ளடக்கம்|உள்ளுறை|பொருளடக்கம்|நூலடக்கம்|முடிவுரை|மதிப்புரை|நன்றியுரை|வாழ்த்துரை|என்னுரை)')
RULE=re.compile(r'[\s\-=_*~.\u2013\u2014\u2022#]{3,}')
SRC=re.compile(r'\W*(source|acknowledge?ments?|etext|e-text|credits?|note|நூல் மூலம்|மூலம்)\b.{0,40}',re.I)
NAV=re.compile(r'\W*(go\s*to (the )?(top|index|contents).{0,30}|back to (top|contents|index).{0,20}|top)\W*',re.I)
def blocks(body):
    """[(level, lines)]  level 1-4 heading, 0 text, 9 centred line"""
    out=[]; inh=inb=inc=0
    for raw in re.split(r'\n[ \t]*\n',body):
        ls=[]; h=inh; b=inb; c=inc; part_b=[]; tab=False
        for l in raw.split('\n'):
            has_plain=False; cur=''
            for ch in re.split('([\x02-\x07])',l):
                if ch==H: inh=1; h=1
                elif ch==HE: inh=0
                elif ch==B: inb=1; b=1
                elif ch==BE: inb=0
                elif ch==C: inc=1; c=1
                elif ch==CE: inc=0
                else:
                    cur+=ch
                    if ch.strip() and not inb: has_plain=True
            cur=re.sub(r'\t\s*மின்பதிப்பு(?=\s|$)','\t',cur)
            if RULE.fullmatch(cur) or NAV.fullmatch(cur): 
                if ls: ls.append(None); part_b.append(True)
                continue
            cells=[flat(x) for x in cur.split('\t')]; cells=[x for x in cells if x]; cur='  '.join(cells); tab=tab or len(cells)>1
            if cur: ls.append(cur); part_b.append(not has_plain)
        # rules inside a block separate it
        run=[]; rb=[]
        for l,pb in [*zip(ls,part_b),(None,True)]:
            if l is not None: run.append(l); rb.append(pb); continue
            if not run: continue
            size=vis(''.join(run)); lev=0
            if SRC.fullmatch(run[0]) and len(run)<3 or (tab and not h): pass
            elif h and size<=160 and len(run)<=5: lev=1
            elif all(rb) and size<=110 and len(run)<=3: lev=2
            elif len(run)<=2 and size<=70 and not run[-1].endswith((',',';','?','!')) :
                if KEYW.search(run[0]) and not run[-1].endswith('.') : lev=2
                elif len(run)==1 and re.match(r'(\d{1,4}(\.\d+)*|[IVXLC]+)[.)]?\s+\D',run[0]) and size<=60: lev=3
                elif c: lev=9
            if lev in (2,3) and re.match(r'["“‘\']',run[0]) and not KEYW.search(run[0]): lev=0
            if lev in (2,3) and size>38 and re.search(r'[.?!।]["”’\']*$',run[-1]) and not KEYW.search(run[0]) and not re.match(r'\d',run[0]): lev=0
            # a bold first line over verse or prose
            if not lev and not tab and len(run)>1 and rb[0] and not rb[1] and vis(run[0])<=70 and not SRC.fullmatch(run[0]):
                out.append((3,run[:1])); run=run[1:]
            if inh and size>400: inh=0   # unclosed heading tag
            if inb and size>400: inb=0
            out.append((lev,run)); run=[]; rb=[]
    return out

def size(bl): return sum(len(l) for _,ls in bl for l in ls)
def cut(bl,depth=0):
    """Split a run of blocks into chapters at the strongest heading that gives sensible lengths."""
    n=size(bl)
    if n<4000: return [bl]
    for lev in (1,2,3):
        at=[i for i,(l,_) in enumerate(bl) if l==lev]
        if not at or at==[0]: continue
        parts=[bl[a:b] for a,b in zip([0]+[i for i in at if i],[i for i in at if i]+[len(bl)])]
        real=[p for p in parts if size(p)>300]
        if n>25000 or n/max(1,len(real))>=700:
            # headings with nothing under them travel with what follows
            res=[]; carry=[]
            for p in parts:
                carry+=p
                if size(carry)>=(300 if n/max(1,len(real))>=700 else 3000): res.append(carry); carry=[]
            if carry: (res[-1].extend(carry) if res else res.append(carry))
            if len(res)>1: return [q for p in res for q in (cut(p,depth+1) if size(p)>25000 and depth<6 else [p])]
    if n>45000:
        res=[]; cur=[]
        for b in bl:
            cur.append(b)
            if size(cur)>22000: res.append(cur); cur=[]
        if cur: (res[-1].extend(cur) if res and size(cur)<4000 else res.append(cur))
        return res
    return [bl]

NUM=re.compile(r'^(.*?\D)[\s.…]+(\d{1,5})$')
def para(ls):
    if len(ls)==1:
        l=ls[0]; return f'<p class="p">{esc(l)}</p>'
    w=sorted(vis(l) for l in ls[:-1]); med=w[len(w)//2]
    if max(w)>105: return ''.join(f'<p class="p">{esc(l)}</p>' for l in ls)
    if med>=58 and w[len(w)//4]>=48: return f'<p class="p">{esc(" ".join(ls))}</p>'
    o=''
    for l in ls:
        m=NUM.match(l)
        o+=f'<span>{esc(m[1].rstrip(" ."))}<i>{m[2]}</i></span>' if m and int(m[2])%5==0 and len(m[1])>8 else f'<span>{esc(l)}</span>'
    return f'<p class="v">{o}</p>'
def wide(s): return max([sum(1 if TA.match(c) else .6 for c in re.sub('[\u0bbf\u0bc0\u0bcd\u0bc1\u0bc2]','',w))+.0 for w in re.split(r'[\s\-]+',s)]+[4])
def short(s,n=90):
    if len(s)<=n: return s
    return s[:n].rsplit(' ',1)[0].rstrip(' ,-–(')+'…'
def chapter(bl,title,i,prev):
    """returns (name, html)"""
    k=next((j for j,(l,_) in enumerate(bl) if 0<l<9),None); body=''
    if k is not None and k<=2 and size(bl[:k])<400:
        # stacked headings: the last of the first run names the chapter, earlier ones are kept above it
        e=k
        while e+1<len(bl) and 0<bl[e+1][0]<9 and size(bl[e+2:])>200 and e-k<4: e+=1
        full=' – '.join(bl[e][1]); name=short(full)
        pre=bl[:k]+bl[k:e]
        body+=''.join(f'<p class="note">{"<br>".join(map(esc,ls))}</p>' for _,ls in pre)
        if name!=full: body+=f'<p class="c">{"<br>".join(map(esc,bl[e][1]))}</p>'
        rest=bl[e+1:]
    else:
        rest=bl; name=f'{re.sub(chr(32)+"– [0-9]+$","",prev)} – {i}' if prev else title
    for l,ls in rest:
        if l==9: body+=f'<p class="c">{"<br>".join(map(esc,ls))}</p>'
        elif l: body+=f'<h3 class="sub">{esc(" – ".join(ls))}</h3>'
        else: body+=para(ls)
        body+='\n'
    return name,body

# ---------- names ----------
CATS=[("சங்க இலக்கியம்","Sangam literature"),("நீதி நூல்கள்","Ethics"),("சைவ இலக்கியம்","Saiva literature"),("வைணவ இலக்கியம்","Vaishnava literature"),
("காப்பியம், புராணம்","Epics and puranas"),("சிற்றிலக்கியங்கள்","Minor literature (Prabandham)"),("நாவல்கள்","Novels"),("சிறுகதைகள்","Short stories"),("கவிதைகள், பாடல்கள்","Poems and songs"),
("நாடகங்கள்","Plays"),("கட்டுரைகள், ஆராய்ச்சி","Essays and research"),("வரலாறு","History and biography"),("இலக்கணம், நிகண்டு","Grammar and lexicons"),("கிறித்தவம், இஸ்லாம்","Christian and Islamic works"),("ஆங்கில நூல்கள்","Books in English"),("பிற நூல்கள்","Other books")]
G=[(0,'சங்ககால|எட்டுத்தொகை'),(13,'கிருத்து|கிறி|இஸ்லா'),(5,'பிரபந்த|சிற்றிலக்கிய|சிற்‌றிலக்கிய'),(3,'வைணவ'),(2,'சைவ|சித்தர்|சாத்திரம்|தேவாரம்'),(1,'நீதி|பதினெண்|பழமொழி'),(4,'காப்பிய|காவிய|புராண|இதிகாச'),(12,'இலக்கண|நிகண்டு|பாட்டியல்'),(6,'நாவல்|புதின'),(7,'சிறுகதை|கதை'),(9,'நாடக'),(11,'வரலாறு|சரித்திர|சரிதை|வாழ்க்கை'),(10,'கட்டுரை|ஆராய்ச்சி|ஆய்வு|திறனாய்வு|சொற்பொழிவு|இலக்கிய'),(8,'கவிதை|பாடல்|பாட்டு|இசை|செய்யுள்|பாடற்|வெண்பா')]
def category(genre):
    for c,p in G:
        if re.search(p,genre): return c
    return 15
GUESS=[('பிரபந்தம்','பிள்ளைத்|அந்தாதி|கலம்பக|தூது|உலா|கோவை|சதகம்|பரணி|மாலை|அம்மானை|குறவஞ்சி|பள்ளு|கும்மி|சிந்து'),('புராணம்','புராண|காப்பிய|இராமாயண|பாரத'),('நாவல்','நாவல்|புதின'),('சிறுகதைகள்','கதை'),('நாடகம்','நாடக'),('கட்டுரைகள்','கட்டுரை|ஆராய்ச்சி|ஆய்வு'),('வரலாறு','வரலாறு|சரித்திர'),('இலக்கணம்','இலக்கண|நிகண்டு'),('கவிதைகள்','பாடல்|கவிதை|பாட்டு')]
VOW=dict(zip('அஆஇஈஉஊஎஏஐஒஓஔ',['a','a','i','i','u','u','e','e','ai','o','o','au'])); SGN=dict(zip('ாிீுூெேைொோௌ',['a','i','i','u','u','e','e','ai','o','o','au']))
CON={'ங':'n','ஞ':'gn','ண':'n','ந':'n','ம':'m','ன':'n','ய':'y','ர':'r','ல':'l','வ':'v','ழ':'zh','ள':'l','ஜ':'j','ஷ':'sh','ஸ':'s','ஹ':'h'}
def roman(s):
    out=[]
    for w in re.split(r'([^\u0b80-\u0bff]+)',s):
        if not w or not TA.match(w): out.append(w); continue
        r=''; i=0; pv=''            # pv: consonant without a vowel just before
        while i<len(w):
            c=w[i]; nx=w[i+1] if i+1<len(w) else ''
            if c in VOW: r+=VOW[c]; pv=''; i+=1; continue
            if not re.match('[\u0b95-\u0bb9]',c): i+=1; continue
            dead=nx=='்'; two=w[i+2] if dead and i+2<len(w) else ''; nas=pv in 'ஙஞணநமன' and pv
            if c=='க': x='' if False else 'k' if dead or pv=='க' or not r or pv in('ட','ற') else 'g'
            elif c=='ச': x='c' if dead and two=='ச' else 'ch' if pv in('ச','ட','ற') else 'j' if nas else 's'
            elif c=='ட': x='t' if dead or pv=='ட' or not r else 'd'
            elif c=='த': x='t' if dead and two=='த' else 'th' if dead or pv=='த' or not r else 'dh'
            elif c=='ப': x='p' if dead or pv=='ப' or not r or pv in('ட','ற') else 'b'
            elif c=='ற': x='t' if dead else 'r' if pv=='ற' else 'dr' if pv=='ன' else 'r'
            else: x=CON.get(c,'')
            if c=='ஞ' and dead: x='n'
            r+=x
            if dead: pv=c; i+=2
            elif nx in SGN and nx: r+=SGN[nx]; pv=''; i+=2
            else: r+='a'; pv=''; i+=1
        out.append(r[:1].upper()+r[1:])
    return re.sub(r'\s+',' ',''.join(out)).strip()
def clean(s):
    s=re.sub(r'\s*/\s*',' / ',s.replace('\u200c','')); s=re.sub(r'\s+([,;)])',r'\1',s)
    if s.count(')')>s.count('('): s=re.sub(r'\)(?=[^)]*$)','',s)
    if s.count('(')>s.count(')'): s+=')'
    return re.sub(r'\s+',' ',re.sub(r'^[\s"“”\'‘’.,/-]+|[\s"“”\'‘’,/-]+$','',s)).strip()
def load_index(src):
    f=next((src/n for n in ('project-madurai-index.json','index.json') if (src/n).exists()),None)
    if f: rows=json.loads(f.read_text(encoding='utf-8'))
    elif (src/'pmworks.html').exists():
        import lxml.html as L
        rows=[]
        for r in L.fromstring(re.sub(r'<br\s*/?>',' ',(src/'pmworks.html').read_bytes().decode('utf-8','replace'),flags=re.I)).iter('tr'):
            c=[flat(x.text_content()) for x in r if x.tag in('td','th')]; a=[x.get('href') or '' for x in r.iter('a')]
            if len(c)>=4 and re.match(r'\d+',c[0]): rows.append([c[0],c[1],c[2],c[3],next((re.search(r'pmuni[\w]+',x)[0] for x in a if re.search(r'pmuni\w+\.html?',x)),'')])
    else: return {}
    d=collections.defaultdict(list)
    for no,t,a,g,f in rows:
        t=re.sub(r'\s*[(,]?\s*\b\d{3,4}_\d\d\b\s*\)?','',t); t=re.sub(r'\s*[(,]\s*verses till \d+\s*\)?','',t)
        x=(clean(t),clean(a),clean(g)); d['#%04d'%int(re.match(r'\d+',no)[0])].append(x)
        if f: d[f.replace('.html','')].append(x)
    return d
def shared(ts):
    p=ts[0]
    for t in ts[1:]:
        while not t.startswith(p): p=p[:-1]
    return vis(p)>=7
MANY=re.compile(r'\s*[(/,\-]?\s*[^()/,]*பாகங்களாக[^()]*\)?|[\s\-–/(:]*(?:பாகம்|பகுதி)?\s*\d+\w?\s*[;,&]\s*\d+\w?\s*\)?\s*$')
PONNI={'01':'புது வெள்ளம்','02':'சுழற்காற்று','03':'கொலை வாள்','04':'மணிமகுடம்','05':'தியாகச் சிகரம்'}
KIND=[(r'^பிரபந்தம்\s*-\s*',''),('பிள்ளைத் தமிழ்','பிள்ளைத்தமிழ்'),(r'^(நாவல் - புதினம்|நாவல் / புதினம்|புதினம் - நாவல்|புதினம்|சமூக நாவல்)$','நாவல்'),(r'^(சிறுகதைகள் தொகுப்பு|சிறுகதைகள் - தொகுப்பு|கதைகள்|கதை)$','சிறுகதைகள்'),(r'^(கவிதைத் தொகுப்பு|கவிதைகள் தொகுப்பு|கவிதை தொகுப்பு|கவிதை)$','கவிதைகள்'),(r'^(பாடல்கள் - தொகுப்பு|பாடல்கள் தொகுப்பு|பாடல்கள் / கவிதைகள்)$','பாடல்கள்'),(r'^(வரலாறு / சரித்திரம்|வரலாறு - சரித்திரம்|சரித்திரம் - வரலாறு)$','வரலாறு'),(r'^(நாடகங்கள்)$','நாடகம்'),(r'^காப்பியங்கள்$','காப்பியம்'),(r'^(நீதிநெறி நூல்|நீதி நூல்|நீதி நூல்கள்|நீதிநெறி)$','நீதிநெறி நூல்கள்'),(r'^(ஆய்வுக் கட்டுரைகள்)$','ஆராய்ச்சிக் கட்டுரைகள்'),('^சமயம் - ','')]
def common(ts):
    ts=list(dict.fromkeys(ts))
    if len(ts)==1: return ts[0]
    p=ts[0]
    for t in ts[1:]:
        while not t.startswith(p): p=p[:-1]
    p=re.sub(r'[\u0bbe-\u0bcd]$','',p) if p and p not in ts else p
    p=re.sub(r'[\s\-–/(,;:]*(?:பாகம்|பகுதி|தொகுதி|காண்டம்|part)?[\s\-–/(,;:]*\d*[\s\-–/(,;:]*$','',p if p in ts else (p.rsplit(' ',1)[0] if ' ' in p else ''))
    if vis(p)>=5: return p+(')' if p.count('(')>p.count(')') else '')
    return ', '.join(ts[:3])+(' …' if len(ts)>3 else '')
BY='எழுதியவர்|இயற்றியவர்|அருளியவர்|பாடியவர்|ஆசிரியர்|நூலாசிரியர்|ஆக்கியோன்'
DID='எழுதியது|இயற்றியது|அருளியது|பாடியது|அருளிச்செய்தது|அருளிச் செய்தது'
OF='எழுதிய|இயற்றிய|அருளிய|அருளிச்செய்த|அருளிச் செய்த|பாடிய'
def guess(hdr,title):
    """title and author from the lines at the top of a book"""
    a=''; t=[]
    for l in [flat(l) for l in hdr.split('\n')]:
        if t and re.match(r'(நூலடக்கம்|உள்ளடக்கம்|பொருளடக்கம்|உள்ளுறை)',l): break
        if tam(l)<3: continue
        l=re.sub(r'["“”]|\'\'','',l).strip()
        m=re.search(r'[(\[]?\s*(?:'+BY+r')\s*[:\-–.]+\s*([^)\]]+)[)\]]?',l)
        if m: a=a or clean(m[1]); l=l[:m.start()]+l[m.end():]
        m=re.match(r'[(\[]?\s*(.{4,70}?)(?:வர்கள்|\s+அவர்கள்|\s+அவர்களால்)?\s+(?:'+DID+r')\W*$',l)
        if m: a=a or clean(m[1]); continue
        m=re.match(r'(.{4,70}?)(?:\s+அவர்கள்)?\s+(?:'+OF+r')\s*(.*)$',l)
        if m: a=a or clean(m[1].lstrip('(')); l=m[2]
        m=re.match(r'(.{4,50}?)(?:\s+அவர்களின்|யவர்களின்)(?:\s+(.{4,}))?$',l)
        if m and not a: a=clean(m[1]); l=m[2] or ''
        l=clean(re.sub(r'\s*(நூலடக்கம்|உள்ளடக்கம்|பொருளடக்கம்).*','',l))
        if tam(l)>2 and l not in t: t.append(l)
    j=re.sub(r'\(\s+','(',' '.join(t[:3]))
    if j.count('(')>j.count(')'): j+=')'
    return short(j,110) or title,a
COL=json.loads('[["#0E4A4B","#fff","#F0C35A"],["#9B1B3A","#fff","#F6B9A6"],["#1F3272","#fff","#A9BDF5"],["#E3A92B","#16211F","#16211F"],["#3D5A2A","#fff","#D6E59A"],["#5B2A5E","#fff","#F3C6E4"],["#B5481F","#fff","#FFD9A8"],["#24566F","#fff","#A8DCEB"]]')

NOCAT={}      # work number -> category, from Project Madurai's own list
_f=Path(__file__).with_name('categories.txt')
if _f.exists():
    for _l in _f.read_text().splitlines():
        _a=_l.split(); NOCAT.update({int(_a[0])+i:ord(c)-97 for i,c in enumerate(''.join(_a[1:-1]))})

def group(src,idx):
    works=collections.defaultdict(list)
    for f in sorted(src.glob('pmuni*.html')): works[re.match(r'pmuni(\d+)',f.name)[1]].append(f)
    for no,fs in works.items():
        if no in KEEP: continue
        if no=='0169':                     # Ponniyin Selvan: one book for each of its volumes
            vol=collections.defaultdict(list)
            for f in fs: vol[f.stem.split('_')[1]].append(f)
            vol['05']+=vol.pop('06',[]); vol['01']=vol.pop('00',[])+vol['01']
            for v,x in sorted(vol.items()): yield f'pmuni0169_{v}',no,x
            continue
        own=[idx.get(f.stem) for f in fs]
        if len(fs)>1 and all(own):         # numbered together, but the list may show separate works
            ts=[o[0][0] for o in own]; au={o[0][1] for o in own}
            if len(set(ts))>1 and (len(au)>1 or not shared(ts)):
                for f in fs: yield f.stem,no,[f]
                continue
        eng=[f for f in fs if f.stem.endswith('_eng')]; rest=[f for f in fs if f not in eng]
        for f in eng: yield f.stem,no,[f]
        if len(rest)>1 and sum(f.stat().st_size for f in rest)>MERGE:
            for f in rest: yield f.stem,no,[f]
        elif rest: yield (f'pmuni{no}' if len(rest)>1 else rest[0].stem),no,rest

def work(a):
    bid,no,files,rows,tpl,site,part=a
    try:
        secs=[]; creds=[]; src_t=collections.Counter(); hdr0=ti0=''; allbody=''
        for f in files:
            t,ti=text(f.read_bytes()); hdr,cred,body=split(t); hdr0=hdr0 or hdr; ti0=ti0 or ti
            src_t.update(TA.findall(t.replace('மின்பதிப்பு','')))
            if not tam(body) and len(flat(body))<200: body=hdr+body
            allbody+=body; creds.append((f.name,hdr+'\n'+cred,hdr))
            bl=[b for b in blocks(body) if b[1]]
            if tam(body)>500: bl=[(0 if 0<l<9 and not tam(''.join(ls)) and not re.search(r'\d|[IVX]{1,5}\b',''.join(ls)) else l,ls) for l,ls in bl]
            if bl: secs.append((f,cut(bl)))
        eng=re.sub(r'\s*[\(\[]?\s*,?\s*in (tamil|unicode|tscii|utf).*$','',ti0,flags=re.I)
        lat=len(re.findall('[A-Za-z]',allbody)); isen=lat>2*tam(allbody)
        gt,ga=guess(hdr0,eng)
        if rows: title=common([r[0] for r in rows]); author=', '.join(dict.fromkeys(r[1] for r in rows if r[1])); genre=rows[0][2].replace(' –',' -'); alt='; '.join(r[0] for r in rows) if len(rows)>1 else ''
        else: title,author,alt=gt,ga,''; genre=next((g for g,p in GUESS if re.search(p,title)),'')
        if rows and part: m=re.search(r'பாகம்\s*[-–]?\s*(\d+\w?)\b',gt); title=clean(re.sub(r'[\s,/–-]*பாகம் \d+(?:\s*/?\s*பாடல்கள் [\d -]+)?','',MANY.sub('',title)))+(f' – பாகம் {m[1]}' if m else f' – பகுதி {part}')
        if rows and no=='0169': title='பொன்னியின் செல்வன் – '+PONNI[bid[-2:]]
        genre=re.sub(r'\s*[-–]\s*',' - ',genre).strip(); author=short(author,80); title=short(title,120)
        cat=14 if isen else category(genre)
        for x,y in KIND: genre=re.sub(x,y,genre)
        if not rows and not isen and NOCAT.get(int(no),16)<16: cat=NOCAT[int(no)]
        en_t=eng if isen and not tam(eng) and eng else roman(title); en_a=roman(author)
        chs=[]; prev=''
        for f,cs in secs:
            for c in cs:
                nm,b=chapter(c,title,len(chs)+1,prev); prev=nm; chs.append((nm,b))
        if not chs: raise ValueError('no text found')
        S=['']; 
        for i,(nm,b) in enumerate(chs,1): S.append(f'<section class="ch" id="c{i}"><h2 style="--w:{wide(nm):.1f}">{esc(nm)}</h2>\n{b}</section>\n')
        secs_h=''.join(S)
        toc=''.join(f'<li><a href="#c{i}"><i>{i}</i><span>{esc(nm)}</span></a></li>' for i,(nm,_) in enumerate(chs,1))
        crh=''
        for name,c,_ in creds:
            ps=[[flat(l) for l in p.split('\n') if flat(l)] for p in re.split(r'\n\s*\n',MARK.sub('',c))]; ps=[p for p in ps if p]
            crh+=f'<h3>{name}</h3>'+''.join('<p>'+'<br>'.join(map(esc,p))+'</p>' for p in ps)
        got=collections.Counter(TA.findall(re.sub('<[^>]+>','',secs_h+crh)))
        lost=sum((src_t-got).values()); 
        h=int(re.sub(r'\D','',bid) or 0); col=(h*5+cat)%8; mot=(h*7+cat*3)%10
        w=wide(title); sz=1 if w<6.5 else 2 if w<8.2 else 3 if w<10 else 4
        if len(title)>38: sz=min(4,sz+1)
        page=tpl
        for k,v in dict(ID=bid,TITLE=esc(title),EN=esc(en_t),AUTHOR=esc(author),AEN=esc(en_a),BG=COL[col][0],FG=COL[col][1],STROKE=COL[col][2],MOTIF=MOT[mot],W=f'{w:.1f}',N=str(len(chs)),TOC=toc,SECTIONS=secs_h,CREDIT=crh).items(): page=page.replace('{{'+k+'}}',v)
        (site/'book'/f'{bid}.html').write_text(page,encoding='utf-8',newline='\n')
        warn=[]
        tot=sum(src_t.values())
        if lost>max(3,tot*.0005): warn.append(f'{lost} of {tot} Tamil characters not carried over')
        if '\ufffd' in secs_h: warn.append(f"{secs_h.count(chr(0xfffd))} unreadable characters in the source")
        if not re.search('intact',crh): warn.append('no Project Madurai notice in the source')
        if max(len(b) for _,b in chs)>200000: warn.append('very long chapter')
        if not rows: warn.append('not in the index: title taken from the book')
        return [bid,title,en_t,author,en_a,cat,col,mot,sz,genre,alt],dict(files=len(files),chapters=len(chs),kb=len(page.encode())//1024,warn=warn)
    except Exception as e:
        import traceback
        return [bid],dict(files=len(files),chapters=0,kb=0,warn=['FAILED '+repr(e)+' '+traceback.format_exc()[-300:]])

def main():
    global MOT
    src,site=Path(sys.argv[1]),Path(sys.argv[2]); idx=load_index(src)
    cat=(site/'assets/catalog.js').read_text(encoding='utf-8'); MOT=json.loads(re.search(r'MOTIFS=(\[.*?\]);',cat,re.S)[1])
    s=(site/'book/pmuni0069.html').read_text(encoding='utf-8'); s=re.sub(r'<div class="acts"><a class="btn b3d".*?</a></div>','',s)
    for a,b in [('pmuni0069','{{ID}}'),('#24566F','{{BG}}'),('style="background:{{BG}};color:#fff"','style="background:{{BG}};color:{{FG}}"'),('#A8DCEB','{{STROKE}}'),('M14 26H86M14 42H86M14 58H86M14 74H86','{{MOTIF}}'),
        ('Kadiyalur Uruthirangannanar','{{AEN}}'),('கடியலூர் உருத்திரங்கண்ணனார்','{{AUTHOR}}')]:
        assert a in s,a; s=s.replace(a,b)
    s=re.sub(r'<ol>.*?</ol>','<ol>{{TOC}}</ol>',s,1,re.S); s=re.sub(r'<section.*</section>','{{SECTIONS}}',s,1,re.S); s=re.sub(r'(<div lang="en">).*?(</div></details>)',r'\1{{CREDIT}}\2',s,1,re.S)
    s=s.replace('Perumbanatruppadai','{{EN}}').replace('பெரும்பாணாற்றுப்படை','{{TITLE}}').replace('--w:13.0','--w:{{W}}').replace('<p class="cnt">1 ','<p class="cnt">{{N}} ')
    G=list(group(src,idx)); same=collections.defaultdict(list); jobs=[]
    for b,no,fs in G:
        rw=sum((idx.get(f.stem,[]) for f in fs),[]) or idx.get('#'+no,[])[:1]
        same[(no,rw[0][0] if rw else b)].append((b,no,fs,rw))
    for l in same.values():               # parts that share one line of the list are numbered
        for k,(b,no,fs,rw) in enumerate(l,1): jobs.append((b,no,fs,rw,s,site,k if len(l)>1 and rw and not b.endswith(('_eng','_tam')) else 0))
    if len(sys.argv)>4: jobs=jobs[int(sys.argv[3]):int(sys.argv[4])]
    with Pool() as p: res=p.map(work,jobs,4)
    out=Path(__file__).with_name('state'); out.mkdir(exist_ok=True)
    (out/f'{sys.argv[3] if len(sys.argv)>4 else 0}.json').write_text(json.dumps(res,ensure_ascii=False),encoding='utf-8')
    c=collections.Counter(re.sub(r'\d+','N',w)[:60] for _,i in res for w in i['warn']); print(len(jobs),'books',c)
if __name__=='__main__': main()
