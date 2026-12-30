"""Opening the library's folder without a final slash would send its links to the wrong place. This adds the slash.
   python3 fix_folder_address.py SITE     (safe to run again)"""
import sys
from pathlib import Path
G="<script>/*slash*/if(!/\\/$|\\.html?$/i.test(location.pathname))location.replace(location.pathname+'/'+location.search+location.hash)</script>"
for n in ('index.html','3d/index.html','3d/open/index.html','3d/read/index.html'):
    f=Path(sys.argv[1])/n; s=f.read_text(encoding='utf-8')
    if '/*slash*/' not in s:
        assert '<head>' in s; f.write_text(s.replace('<head>','<head>'+G,1),encoding='utf-8',newline='\n'); print('fixed',n)
