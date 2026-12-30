"""Pack the site for upload with web-server permissions: folders 755, files 644.
   python3 make_zip.py SITE OUTPUT.zip"""
import sys,zipfile
from pathlib import Path
site=Path(sys.argv[1])
with zipfile.ZipFile(sys.argv[2],'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for p in sorted(site.rglob('*')):
        i=zipfile.ZipInfo.from_file(p,p.relative_to(site).as_posix()); i.create_system=3
        if p.is_dir(): i.external_attr=(0o40755<<16)|0x10; z.writestr(i,b'')
        else:
            i.external_attr=0o100644<<16
            i.compress_type=zipfile.ZIP_STORED if p.suffix in('.epub','.woff2','.webp','.png') else zipfile.ZIP_DEFLATED
            z.writestr(i,p.read_bytes())
