"""Writes catalog.json from maps.json ([{id,name,group}]) and the newest <id>-<yyyymmdd>.pmtiles / kit-*.zip here."""
import glob, hashlib, json, os
def item(i,n,g,f): 
    h=hashlib.sha256()
    with open(f,'rb') as s:
        while b:=s.read(1<<20): h.update(b)
    return dict(id=i,name=n,group=g,file=f,size=os.path.getsize(f),sha256=h.hexdigest(),date=f.rsplit('-',1)[1].split('.')[0])
maps=[]
for m in json.load(open('maps.json')):
    f=sorted(glob.glob(m['id']+'-[0-9]*.pmtiles'))
    if f:
        maps.append(item(m['id'],m['name'],m['group'],f[-1]))
        if maps[-1]['size']>=2**31: raise SystemExit(f[-1]+' is over 2 GiB')
json.dump({'kit':item('kit','Styles','',sorted(glob.glob('kit-*.zip'))[-1]),'maps':maps},open('catalog.json','w'),indent=1)
print(open('catalog.json').read())
