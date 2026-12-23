"""
Publishes new map files when OpenFreeMap has a newer planet file. Runs every day on GitHub (.github/workflows/update.yml);
on a computer: python3 update.py  (needs `gh` signed in and the `pmtiles` tool; --force redoes everything, --only in-goa,in-kerala some)

maps.json lists the maps: id, name, group, "every" (make it again only after so many days), and for a new one "search", what to ask Nominatim for its border (e.g. "country=Thailand").
"""
import argparse, datetime, hashlib, json, os, re, subprocess, sys, tempfile, time, urllib.parse, urllib.request
import kit
REPO = os.environ.get('GITHUB_REPOSITORY', 'pksv/convoy-maps'); TAG = 'maps'
BASE = 'https://btrfs.openfreemap.com/'
UA = {'User-Agent': 'convoy-maps/1.0'}
LIMIT = 2**31 - 1

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r: return r.read()
def gh(*a, **k): return subprocess.run(['gh', *a, '-R', REPO], check=True, text=True, capture_output=True, **k).stdout
def upload(f):
    for n in range(4):
        try: return gh('release', 'upload', TAG, f, '--clobber')
        except subprocess.CalledProcessError as e:
            print('upload again:', os.path.basename(f), e.stderr.strip()[-200:], flush=True); time.sleep(20 * (n + 1))
    raise SystemExit('Could not upload ' + f)
def sha(f):
    h = hashlib.sha256()
    with open(f, 'rb') as s:
        while b := s.read(1 << 20): h.update(b)
    return h.hexdigest()

def newest():
    v = re.findall(r'^areas/planet/(\d{8}_\d{6}_pt)/tiles\.pmtiles$', get(BASE + 'files.txt').decode(), re.M)
    if not v: raise SystemExit('No planet files listed')
    return max(v)

def age(a, b):
    """Days between two dates like 20261220."""
    d = lambda s: datetime.date(int(s[:4]), int(s[4:6]), int(s[6:])); return (d(b) - d(a)).days

def border(m):
    f = f'borders/{m["id"]}.geojson'
    if not os.path.exists(f):
        q = m.get('search') or urllib.parse.urlencode({'state': m['name'], 'country': m['group']})
        r = json.loads(get(f'https://nominatim.openstreetmap.org/search?{q}&format=json&limit=5&polygon_geojson=1&polygon_threshold=0.002')); time.sleep(2)
        r = [x for x in r if x['geojson']['type'].endswith('Polygon') and x.get('osm_type') == 'relation']
        if not r: raise RuntimeError('no border found')
        print('border:', m['name'], '=', r[0]['display_name'], flush=True)
        json.dump({'type': 'Feature', 'properties': {}, 'geometry': r[0]['geojson']}, open(f, 'w'))
    return f

def main():
    a = argparse.ArgumentParser(); a.add_argument('--force', action='store_true'); a.add_argument('--only'); a = a.parse_args()
    planet = newest(); day = planet[:8]
    old = json.load(open('catalog.json')) if os.path.exists('catalog.json') else {'maps': []}
    was = {m['id']: m for m in old['maps']}
    maps = json.load(open('maps.json')); only = a.only.split(',') if a.only else None
    todo = [m for m in maps if (not only or m['id'] in only) and (a.force or m['id'] not in was or age(was[m['id']]['date'], day) >= m.get('every', 1))]
    print(f'Newest planet file {planet}; {len(todo)} of {len(maps)} maps to make', flush=True)
    if not todo: return
    now = dict(was); failed = []
    with tempfile.TemporaryDirectory(dir=os.environ.get('RUNNER_TEMP')) as tmp:
        for m in todo:
            f = os.path.join(tmp, f'{m["id"]}-{day}.pmtiles')
            try:
                for n in range(3):
                    p = subprocess.run([os.environ.get('PMTILES', 'pmtiles'), 'extract', f'{BASE}areas/planet/{planet}/tiles.pmtiles', f, '--region=' + border(m)], capture_output=True, text=True)
                    if p.returncode == 0: break
                    time.sleep(30)
                else: raise RuntimeError(p.stderr[-300:])
                size = os.path.getsize(f)
                if size > LIMIT: raise RuntimeError(f'{size} bytes is over GitHub\'s 2 GiB a file: split it')
                if m['id'] in was and size < 0.7 * was[m['id']]['size']: raise RuntimeError(f'suspiciously small: {size}, was {was[m["id"]]["size"]}')
                upload(f)
                now[m['id']] = dict(id=m['id'], name=m['name'], group=m['group'], file=os.path.basename(f), size=size, sha256=sha(f), date=day)
                print(f'{m["name"]}: {size // 10**6} MB', flush=True)
            except Exception as e: failed.append(m['name']); print('FAILED', m['name'], e, flush=True)   # the old file stays in the list
            if os.path.exists(f): os.remove(f)
        k = os.path.join(tmp, f'kit-{day}.zip')
        try:
            kit.make(k); h = sha(k)
            if old.get('kit', {}).get('sha256') != h:
                upload(k); old_kit = old.get('kit'); new_kit = dict(id='kit', name='Styles', group='', file=os.path.basename(k), size=os.path.getsize(k), sha256=h, date=day)
            else: new_kit = old['kit']
        except Exception as e:
            if 'kit' not in old: raise
            failed.append('styles'); print('FAILED styles', e); new_kit = old['kit']
    # The list goes last: phones only ever see files that are complete
    order = {m['id']: i for i, m in enumerate(maps)}
    new = {'kit': new_kit, 'maps': sorted((v for i, v in now.items() if i in order), key=lambda v: order[v['id']])}
    json.dump(new, open('catalog.json', 'w'), indent=1, ensure_ascii=False); upload('catalog.json')
    # Files of the list before this one stay for one more round, for phones in the middle of a download
    keep = {'catalog.json'} | {x['file'] for c in (old, new) for x in c['maps'] + ([c['kit']] if 'kit' in c else [])}
    for x in json.loads(gh('release', 'view', TAG, '--json', 'assets'))['assets']:
        if x['name'] not in keep: gh('release', 'delete-asset', TAG, x['name'], '-y'); print('removed', x['name'])
    if failed:
        open('failed.txt', 'w').write(', '.join(failed))
main()
