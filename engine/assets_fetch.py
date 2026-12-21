"""Download real 3D props (Sketchfab, CC0 / CC-BY only) and public-domain paintings (Art Institute of Chicago, CC0)
for the themed walls. Everything is saved under engine/assets/themes/<theme>/ with credits.json, so the daily
runs never need the token. Karthik (21 Dec): "use real models from websites" + "uniqueness makes all the difference".

  python3 assets_fetch.py models  --theme royal --q "crown" --n 1
  python3 assets_fetch.py paints  --theme royal --q "king portrait" --n 4
Token: ~/.sketchfab_token or /home/claude/.sketchfab_token (never commit it).
"""
import os, sys, json, argparse, zipfile, io, urllib.request, urllib.parse, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36', 'Accept': '*/*'}
OK_LIC = ('CC0', 'CC Attribution', 'Public Domain')   # never NonCommercial / NoDerivs

def get(url, headers=None, timeout=60):
    h = dict(UA); h.update(headers or {})
    return urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout).read()

def token():
    for p in (os.path.expanduser('~/.sketchfab_token'), '/home/claude/.sketchfab_token'):
        if os.path.exists(p): return open(p).read().strip()
    raise SystemExit('no sketchfab token')

def tdir(theme):
    d = os.path.join(HERE, 'assets', 'themes', theme); os.makedirs(d, exist_ok=True); return d

def credits(theme):
    p = os.path.join(tdir(theme), 'credits.json')
    return (json.load(open(p)) if os.path.exists(p) else {'models': [], 'paintings': []}), p

def search_models(q, n=24):
    u = ('https://api.sketchfab.com/v3/search?' + urllib.parse.urlencode(dict(type='models', q=q, downloadable='true',
         count=n, sort_by='-likeCount', max_face_count=120000)))
    res = json.loads(get(u))['results']
    out = []
    for r in res:
        lic = (r.get('license') or {}).get('label', '')
        if not lic.startswith(OK_LIC) or 'NonCommercial' in lic or 'NoDerivs' in lic: continue
        out.append(dict(uid=r['uid'], name=r['name'], user=r['user']['displayName'], username=r['user']['username'],
                        license=lic, url=r['viewerUrl'], faces=r.get('faceCount', 0), likes=r.get('likeCount', 0)))
    return out

def download_model(theme, m, max_mb=12):
    tk = token()
    info = json.loads(get(f"https://api.sketchfab.com/v3/models/{m['uid']}/download", {'Authorization': f'Token {tk}'}))
    g = info.get('glb') or {}
    if not g or g.get('size', 1e12) > max_mb * 1e6: return None
    data = get(g['url'], timeout=180)
    fn = os.path.join(tdir(theme), f"{m['uid']}.glb"); open(fn, 'wb').write(data)
    return fn

def cmd_models(theme, q, n, must=None):
    import time
    cr, cp = credits(theme); have = {x['uid'] for x in cr['models']}; got = 0
    must = (must or q.split()[-1]).lower()
    for m in search_models(q):
        if must not in m['name'].lower(): continue
        if m['uid'] in have: got += 1; continue
        time.sleep(4)
        if got >= n: break
        try: fn = download_model(theme, m)
        except Exception as e: print('  skip', m['name'], e, file=sys.stderr); continue
        if not fn: continue
        m['file'] = os.path.basename(fn); m['query'] = q; cr['models'].append(m); got += 1
        print('  model', m['name'], '-', m['user'], m['license'], os.path.getsize(fn) // 1024, 'KB', file=sys.stderr)
    json.dump(cr, open(cp, 'w'), indent=1, ensure_ascii=False)

def cmd_paints(theme, q, n):
    cr, cp = credits(theme); have = {x['id'] for x in cr['paintings']}; got = 0
    u = ('https://api.artic.edu/api/v1/artworks/search?' + urllib.parse.urlencode(
        {'q': q, 'limit': 60, 'fields': 'id,title,artist_display,image_id,is_public_domain,thumbnail,artwork_type_title,color',
         'query[term][is_public_domain]': 'true'}))
    for a in json.loads(get(u))['data']:
        if got >= n: break
        if not a.get('is_public_domain') or not a.get('image_id'): continue
        if (a.get('artwork_type_title') or '') not in ('Painting', 'Print'): continue
        col = a.get('color') or {}
        if (col.get('s') or 0) < 25: continue          # colourful pictures only (the reference walls are full of colour)
        if a['id'] in have: got += 1; continue
        th = a.get('thumbnail') or {}
        w, h = th.get('width') or 4, th.get('height') or 3
        if not (0.55 < w / h < 1.9): continue
        try: img = get(f"https://www.artic.edu/iiif/2/{a['image_id']}/full/843,/0/default.jpg")
        except Exception as e: print('  skip', a['title'], e, file=sys.stderr); continue
        fn = os.path.join(tdir(theme), f"p{a['id']}.jpg"); open(fn, 'wb').write(img)
        cr['paintings'].append(dict(id=a['id'], title=a['title'], artist=a['artist_display'].split('\n')[0], file=os.path.basename(fn),
                                    aspect=w / h, source=f"https://www.artic.edu/artworks/{a['id']}", license='CC0 (public domain)'))
        got += 1; print('  painting', a['title'], file=sys.stderr)
    json.dump(cr, open(cp, 'w'), indent=1, ensure_ascii=False)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=['models', 'paints', 'search'])
    ap.add_argument('--theme'); ap.add_argument('--q', required=True); ap.add_argument('--n', type=int, default=1); ap.add_argument('--must')
    a = ap.parse_args()
    if a.cmd == 'search':
        for m in search_models(a.q): print(m['likes'], m['faces'], m['license'], '|', m['name'], '-', m['user'])
    elif a.cmd == 'models': cmd_models(a.theme, a.q, a.n, a.must)
    else: cmd_paints(a.theme, a.q, a.n)
