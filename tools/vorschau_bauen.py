"""Einzeldatei-Vorschau der Zoopedia: alles (CSS, Schriften, Daten, Grafiken) eingebettet.

Aufruf (im Projektordner):  python tools/vorschau_bauen.py . Zoopedia_Vorschau.html
"""
import base64, io, json, os, re, sys
from PIL import Image
ROOT = sys.argv[1]; OUT = sys.argv[2]
def b64(path, mime): return f"data:{mime};base64," + base64.b64encode(open(path, 'rb').read()).decode()
MIME = {'.svg': 'image/svg+xml', '.png': 'image/png', '.webp': 'image/webp', '.woff2': 'font/woff2', '.jpg': 'image/jpeg'}
html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
css = open(os.path.join(ROOT, 'css/style.css'), encoding='utf-8').read()
def cssurl(m):
    p = os.path.normpath(os.path.join(ROOT, 'css', m.group(1)))
    return f'url("{b64(p, MIME[os.path.splitext(p)[1]])}")' if os.path.exists(p) else m.group(0)
css = re.sub(r'url\("(\.\./[^"]+)"\)', cssurl, css)
html = html.replace('<link rel="stylesheet" href="css/style.css">', '<style>\n' + css + '\n</style>')
html = re.sub(r'\s*<link rel="(?:icon|shortcut icon|apple-touch-icon|manifest)"[^>]*>', '', html)
inline = {u: json.load(open(os.path.join(ROOT, u), encoding='utf-8')) for u in ['data/meta.json', 'data/tiere.json', 'data/compat.json', 'data/patchnotes.json', 'i18n/translations.json']}
assets = {}
for d in ['assets', 'assets/anforderungen', 'assets/biome', 'assets/icons', 'assets/status', 'assets/farbmorphen', 'assets/tiere']:
    full = os.path.join(ROOT, d)
    if not os.path.isdir(full): continue
    for f in sorted(os.listdir(full)):
        p = os.path.join(full, f); ext = os.path.splitext(f)[1].lower()
        if not os.path.isfile(p) or ext not in MIME: continue
        key = d + '/' + f
        if d == 'assets/tiere':
            im = Image.open(p).convert('RGB'); im.thumbnail((480, 480)); buf = io.BytesIO(); im.save(buf, 'WEBP', quality=70)
            assets[key] = 'data:image/webp;base64,' + base64.b64encode(buf.getvalue()).decode()
        else:
            assets[key] = b64(p, MIME[ext])
html = re.sub(r'(src|href)="(assets/[^"]+)"', lambda m: m.group(1)+'="'+(assets.get(m.group(2)) or m.group(2))+'"', html)
js = {n: open(os.path.join(ROOT, 'js', n), encoding='utf-8').read() for n in ['logic.js', 'app.js']}
pre = '<script>window.ZP_INLINE=' + json.dumps(inline, ensure_ascii=False) + ';window.ZP_ASSETS=' + json.dumps(assets) + ';</script>'
html = html.replace('<script src="js/logic.js"></script>', pre + '\n<script>' + js['logic.js'].replace('</script', '<\\/script') + '</script>')
html = html.replace('<script src="js/app.js"></script>', '<script>' + js['app.js'].replace('</script', '<\\/script') + '</script>')
open(OUT, 'w', encoding='utf-8').write(html)
print(OUT, round(os.path.getsize(OUT) / 1e6, 2), 'MB')
