#!/usr/bin/env python3
"""Rebuild index.html from src/ + data/data.json + img/. Usage: python3 build.py"""
import json, base64, os
H = os.path.dirname(os.path.abspath(__file__))
P = lambda *a: os.path.join(H, *a)
D = json.load(open(P('data', 'data.json')))

def rows(r): return '[' + ','.join(json.dumps(x, separators=(',', ':')) for x in r) + ']'

css = open(P('src', 'base.css')).read() + open(P('src', 'extra.css')).read()
body = open(P('src', 'body.html')).read()
fav = 'data:image/png;base64,' + base64.b64encode(open(P('img', 'favicon.png'), 'rb').read()).decode()
body = body.replace('{{IMG:favicon}}', fav)
for n in ['bags', 'variety', 'bundle', 'briefimg', 'pr', 'av']:
    # av may be a freshly downloaded .webp (written by scripts/update_data.py) or the original .jpg
    ext, mime = ('webp', 'image/webp') if n == 'av' and os.path.exists(P('img', 'av.webp')) else ('jpg', 'image/jpeg')
    b64 = base64.b64encode(open(P('img', n + '.' + ext), 'rb').read()).decode()
    body = body.replace('{{IMG:%s}}' % n, 'data:%s;base64,%s' % (mime, b64))

js = open(P('src', 'app.js')).read()
js = (js.replace('/*ASOF*/', D['asof'])
        .replace('/*S_POSTED*/', f"{D['stats']['posted']:,}")
        .replace('/*S_ORDERS*/', f"{D['stats']['orders']:,}")
        .replace('/*S_SALES*/', f"{D['stats']['with_sales']:,}")
        .replace('/*M*/', rows(D['top30_gmv']))
        .replace('/*A*/', rows(D['top_all_gmv']))
        .replace('/*VM*/', rows(D['top_videos_30d']))
        .replace('/*VA*/', rows(D['top_videos_all']))
        .replace('/*T30*/', str(round(sum(r[1] for r in D['top30_gmv']), 2))))

html = ('<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
 '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
 '<title>PrettyLitter Creator Leaderboard</title>\n'
 '<link rel="icon" type="image/png" href="' + fav + '">\n<link rel="apple-touch-icon" href="' + fav + '">\n'
 '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
 '<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@500;600;700;800&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">\n'
 '<style>\n' + css + '\n</style>\n</head>\n' + body + '\n<script>\n' + js + '\n</script>\n</body>\n</html>\n')
html = html.replace('Fraunces', 'Outfit').replace('Pretty Litter', 'PrettyLitter')
open(P('index.html'), 'w').write(html)
print('index.html written,', len(html), 'bytes, data as of', D['asof'])
