"""python3 build.py <GTFS folder or .zip>  ->  index.html"""
import csv,io,json,sys,zipfile,os,re
from collections import Counter,defaultdict
src=sys.argv[1]; out=sys.argv[2] if len(sys.argv)>2 else 'index.html'
here=os.path.dirname(os.path.abspath(__file__))
Z=zipfile.ZipFile(src) if src.endswith('.zip') else None
def names(): return [os.path.basename(n) for n in Z.namelist()] if Z else os.listdir(src)
def rows(n):
    if n not in names(): return
    f=Z.open(next(x for x in Z.namelist() if os.path.basename(x)==n)) if Z else open(os.path.join(src,n),'rb')
    yield from csv.DictReader(io.TextIOWrapper(f,'utf-8-sig',newline=''))
def isbus(t): return t=='3' or (t.isdigit() and 700<=int(t)<800)
R={r['route_id']:r for r in rows('routes.txt') if isbus(r['route_type'])}
T={t['trip_id']:(t['route_id'],t.get('shape_id') or '') for t in rows('trips.txt') if t['route_id'] in R}
seq=defaultdict(list)
for s in rows('stop_times.txt'):
    if s['trip_id'] in T: seq[s['trip_id']].append((int(s['stop_sequence']),s['stop_id']))
pat=defaultdict(Counter)
for t,l in seq.items():
    l.sort(); rid,sh=T[t]; pat[rid][(tuple(x[1] for x in l),sh)]+=1
S={s['stop_id']:s for s in rows('stops.txt')}
need={k[1] for c in pat.values() for k in c if k[1]}
shp=defaultdict(list)
for p in rows('shapes.txt'):
    if p['shape_id'] in need: shp[p['shape_id']].append((int(p['shape_pt_sequence']),round(float(p['shape_pt_lat']),5),round(float(p['shape_pt_lon']),5)))
used={};stops=[];shapes={};lines=[]
def sid(i):
    if i not in used:
        s=S[i]; used[i]=len(stops)
        stops.append([s['stop_name'],round(float(s['stop_lat']),5),round(float(s['stop_lon']),5),s.get('stop_code') or i])
    return used[i]
for rid,c in pat.items():
    r=R[rid]; v=[]
    for (st,sh),n in c.most_common():
        if len(st)<2: continue
        if sh in shp and sh not in shapes: shapes[sh]=[x for p in sorted(shp[sh]) for x in p[1:]]
        v.append([n,[sid(x) for x in st],sh if sh in shapes else ''])
    if v: lines.append([r['route_short_name'],v])
lines.sort(key=lambda l:(not l[0][0].isdigit(),int(re.sub(r'\D','',l[0]) or 0),l[0]))
D=dict(date=os.environ.get('DATA_DATE',''),stops=stops,shapes=shapes,lines=lines)
h=open(here+'/template.html',encoding='utf-8').read()
L=here+'/node_modules/maplibre-gl/dist/'
js=json.dumps(D,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
h=h.replace('/*LCSS*/',open(L+'maplibre-gl.css').read()).replace('/*LJS*/',open(L+'maplibre-gl.js').read().replace('//# sourceMappingURL=maplibre-gl.js.map','')).replace('/*DATA*/null',js).replace('/*CHECK*/null',open(here+'/check.json').read())
F=here+'/node_modules/leaflet/dist/'
h=h.replace('/*FCSS*/',open(F+'leaflet.css').read()).replace('/*FJS*/',open(F+'leaflet.js').read().replace('//# sourceMappingURL=leaflet.js.map',''))
open(out,'w',encoding='utf-8').write(h)
print(len(lines),'lines',sum(len(l[1]) for l in lines),'variants',len(stops),'stops',len(shapes),'shapes',len(h)//1024,'KB; max variants',max((len(l[1]),l[0]) for l in lines))
