import re,unicodedata
from html.parser import HTMLParser
HR='\x01'; H='\x02'; HE='\x03'; B='\x04'; BE='\x05'; C='\x06'; CE='\x07'
BLOCK={'p','div','center','ul','ol','table','blockquote','pre','title','dl','body','html','head'}
HEAD={'h1','h2','h3','h4','h5','h6'}
class P(HTMLParser):
    def __init__(s):
        super().__init__(convert_charrefs=True); s.o=[]; s.pre=0; s.skip=0; s.t=''; s.it=False; s.rowbr=False; s.cen=0; s.h=0
    def e(s,x): s.o.append(x)
    def handle_starttag(s,t,a):
        if t in('style','script'): s.skip+=1
        elif t=='title': s.it=True
        elif t in('br','nr','dd','dt','li','hor'): s.rowbr=True; s.e('\n')
        elif t=='hr': s.e('\n'+HR+'\n')
        elif t=='tr': s.e('\n\n' if s.rowbr else '\n'); s.rowbr=False
        elif t in('td','th'): s.e('\t')
        elif t in HEAD: s.e('\n\n'+H); s.h=1
        elif t in('b','strong'): s.e(B)
        elif t in BLOCK:
            if s.h: s.e(HE); s.h=0
            s.e('\n\n'); s.pre+=t=='pre'
            if t=='center': s.e(C)
            if t=='table': s.rowbr=False
    def handle_startendtag(s,t,a): s.handle_starttag(t,a)
    def handle_endtag(s,t):
        if t in('style','script'): s.skip=max(0,s.skip-1)
        elif t=='title': s.it=False
        elif t in HEAD: s.e(HE+'\n\n'); s.h=0
        elif t in('b','strong'): s.e(BE)
        elif t=='center': s.e(CE+'\n\n')
        elif t=='tr': s.e('\n\n' if s.rowbr else '\n'); s.rowbr=False
        elif t in BLOCK:
            if t=='pre': s.pre=max(0,s.pre-1)
            s.e('\n\n')
    def handle_data(s,d):
        if s.skip: return
        if s.it: s.t+=d; return
        d=re.sub('[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]','',d)   # stray control characters
        s.o.append(d if s.pre else re.sub(r'[ \t\r\n\f]+',' ',d))
def text(b):
    try: h=b.decode('utf-8-sig')
    except UnicodeDecodeError: h=b.decode('utf-8','replace')
    h=re.sub(r'<title>(.*?)(</title>|</head>|<body)',lambda m:'<title>'+m[1]+'</title>',h,1,re.S|re.I)
    p=P(); p.feed(h); p.close()
    t=''.join(p.o).replace('\r','').replace('\xa0',' ')
    t=re.sub('[\u200b\u200e\u200f\ufeff\u00ad\u2060]','',t); t=unicodedata.normalize('NFC',t)
    t=re.sub('\u0bbe(?=[\u0bbf\u0bc0\u0bcd])','\u0bb0',t)
    return re.sub(r'\n[ \t]+\n','\n\n','\n'.join(re.sub(r' {2,}',' ',l.strip(' ')) for l in t.split('\n'))),re.sub(r'\s+',' ',p.t).strip()
