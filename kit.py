"""Collects the map styles, icons and letters Convoy needs without internet. The same content always makes the same file."""
import json, re, time, urllib.request, urllib.parse, urllib.error, zipfile
H='https://tiles.openfreemap.org/'
def get(p):
    r=urllib.request.Request(H+urllib.parse.quote(p),headers={'User-Agent':'convoy-maps-kit/1.0'})
    with urllib.request.urlopen(r,timeout=30) as f: d=f.read()
    if d[:2]==b'\x1f\x8b':
        import gzip; d=gzip.decompress(d)
    time.sleep(0.05); return d
def make(path):
    out={}; sprites=set(); fonts=set()
    def walk(v):
        if isinstance(v,list):
            if v and all(isinstance(x,str) for x in v) and v[0].startswith('Noto'): fonts.add(','.join(v))
            for x in v: walk(x)
    for s in ('liberty','positron','dark'):
        d=get('styles/'+s); out['styles/'+s]=d; j=json.loads(d); sprites.add(j['sprite'][len(H):])
        for l in j['layers']: walk(l.get('layout',{}).get('text-font'))
    # Without the map version in its addresses, which Convoy fills in itself
    out['planet']=re.sub(r'/planet/[^/"{}]+/\{z\}','/planet/current/{z}',get('planet').decode()).encode()
    for s in sprites:
        for e in ('.json','.png','@2x.json','@2x.png'): out[s+e]=get(s+e)
    # Every script but Chinese, Japanese and Korean, which Android draws itself
    for f in sorted(fonts):
        for a in list(range(0,0x3000,256))+[0xA600,0xA700,0xA800,0xA900,0xAA00,0xFB00,0xFC00,0xFD00,0xFE00]:
            n=f'fonts/{f}/{a}-{a+255}.pbf'
            try: out[n]=get(n)
            except urllib.error.HTTPError as e: print('missing',n,e.code)
    with zipfile.ZipFile(path,'w') as z:
        for n in sorted(out): z.writestr(zipfile.ZipInfo(n,(2020,1,1,0,0,0)),out[n],zipfile.ZIP_DEFLATED,9)
    print(len(out),'files',sorted(fonts),sorted(sprites),sum(map(len,out.values())))
