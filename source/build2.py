"""python3 build2.py <official GTFS folder> -> data.json (bus lines, stops, exact street paths)"""
import csv,json,sys,math,re,datetime as dt
from collections import Counter,defaultdict
src=sys.argv[1]
def rows(n): return csv.DictReader(open(f'{src}/{n}',encoding='utf-8-sig',newline=''))
info=next(rows('feed_info.txt'));d0=dt.datetime.strptime(info['feed_start_date'],'%Y%m%d').date();d1=d0+dt.timedelta(days=45)
lo,hi=d0.strftime('%Y%m%d'),d1.strftime('%Y%m%d')
R={r['route_id']:r for r in rows('routes.txt') if r['route_type']=='3'}
EB={'60','73','74','84','123','184','186','E186','288','801'} # electric buses filed as trolleybuses; the operator's site lists them as buses
def kind(r): return 't' if r['route_type']=='11' and r['route_short_name'] not in EB else ''
def nm(r): return {'E186':'186'}.get(r['route_short_name'],r['route_short_name'])
days=defaultdict(set)
for c in rows('calendar_dates.txt'):
    if c['exception_type']=='1' and lo<=c['date']<=hi: days[c['service_id']].add(c['date'])
T={t['trip_id']:t for t in rows('trips.txt') if t['route_id'] in R and days.get(t['service_id'])}
seq=defaultdict(list)
for s in rows('stop_times.txt'):
    if s['trip_id'] in T: seq[s['trip_id']].append((int(s['stop_sequence']),s['stop_id']))
pat=defaultdict(lambda:defaultdict(lambda:[0,set()]))
for t,l in seq.items():
    l.sort();tr=T[t];p=pat[tr['route_id']][(tuple(x[1] for x in l),tr['shape_id'])];p[0]+=len(days[tr['service_id']]);p[1]|=days[tr['service_id']]
need={k[1] for c in pat.values() for k in c};shp=defaultdict(list)
for p in rows('shapes.txt'):
    if p['shape_id'] in need: shp[p['shape_id']].append((int(p['shape_pt_sequence']),float(p['shape_pt_lat']),float(p['shape_pt_lon'])))
S={s['stop_id']:s for s in rows('stops.txt')}
K,M=81810,110574
def simp(P,tol=1.5):
    keep={0,len(P)-1};st=[(0,len(P)-1)]
    while st:
        a,b=st.pop();ax,ay=P[a][1]*K,P[a][0]*M;dx,dy=P[b][1]*K-ax,P[b][0]*M-ay;L=dx*dx+dy*dy;m,mi=0,None
        for i in range(a+1,b):
            x,y=P[i][1]*K-ax,P[i][0]*M-ay;t=max(0,min(1,(x*dx+y*dy)/L)) if L else 0;d=math.hypot(x-t*dx,y-t*dy)
            if d>m:m,mi=d,i
        if m>tol: keep.add(mi);st+=[(a,mi),(mi,b)]
    return [P[i] for i in sorted(keep)]
def enc(P):
    o=[];pa=pb=0
    for p in P:
        a,b=round(p[0]*1e5),round(p[1]*1e5)
        for d in(a-pa,b-pb):
            d=~(d<<1) if d<0 else d<<1
            while d>=32:o.append(chr((32|d&31)+63));d>>=5
            o.append(chr(d+63))
        pa,pb=a,b
    return ''.join(o)
def dist(s,P):
    x,y=float(s['stop_lon'])*K,float(s['stop_lat'])*M;best=1e9
    for a,b in zip(P,P[1:]):
        ax,ay=a[1]*K,a[0]*M;dx,dy=b[1]*K-ax,b[0]*M-ay;L=dx*dx+dy*dy;t=max(0,min(1,((x-ax)*dx+(y-ay)*dy)/L)) if L else 0
        best=min(best,math.hypot(x-ax-t*dx,y-ay-t*dy))
    return best
stops=[];ix={};shapes=[];si={};lines=[];bad=[];ds=[]
def sid(i):
    if i not in ix: s=S[i];ix[i]=len(stops);stops.append([s['stop_name'],round(float(s['stop_lat']),5),round(float(s['stop_lon']),5),s['stop_code']])
    return ix[i]
byname=defaultdict(list)
for rid,c in pat.items():
    for (st,sh),(n,dd) in c.items():
        if len(st)<2: continue
        P=[p[1:] for p in sorted(shp.get(sh,[]))]
        if len(P)<2: bad.append((R[rid]['route_short_name'],'no path',sh));continue
        Q=simp(P);dd=sorted(dd)
        for x in st:
            q=dist(S[x],Q);ds.append(q)
            if q>40: bad.append((R[rid]['route_short_name'],S[x]['stop_name'],round(q)))
        if sh not in si: si[sh]=len(shapes);shapes.append(enc(Q))
        byname[(nm(R[rid]),kind(R[rid]))].append([n,[sid(x) for x in st],si[sh],dd[0] if dd[0]>lo else '',dd[-1] if dd[-1]<hi else ''])
for k,v in byname.items(): lines.append([k[0],sorted(v,key=lambda x:-x[0]),k[1]])
def key(l): m=re.match(r'\d+',l[0]);return (0,int(m[0]),l[0]) if m else (1,0,l[0])
lines.sort(key=key)
D=dict(date=d0.isoformat(),stops=stops,shapes=shapes,lines=lines);json.dump(D,open('data.json','w'),ensure_ascii=False,separators=(',',':'))
ds.sort();print(len(lines),'lines',sum(len(l[1]) for l in lines),'variants',len(stops),'stops',len(shapes),'paths')
print('stop to path m: median',round(ds[len(ds)//2],1),'99%',round(ds[int(len(ds)*.99)],1),'max',round(ds[-1]));print('problems',len(set(bad)),sorted(set(bad),key=str)[:25])
import os;print('KB',os.path.getsize('data.json')//1024);print(' '.join(l[0]+l[2] for l in lines))
