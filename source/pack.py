"""python3 pack.py -> index.html from template.html + data.json"""
import json,os
h=os.path.dirname(os.path.abspath(__file__));t=open(h+'/template.html',encoding='utf-8').read();N=h+'/node_modules/'
r=lambda p:open(N+p,encoding='utf-8').read()
js=json.dumps(json.load(open(h+'/data.json')),ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
for a,b in [('/*LCSS*/',r('maplibre-gl/dist/maplibre-gl.css')),('/*FCSS*/',r('leaflet/dist/leaflet.css')),('/*LJS*/',r('maplibre-gl/dist/maplibre-gl.js').replace('//# sourceMappingURL=maplibre-gl.js.map','')),('/*FJS*/',r('leaflet/dist/leaflet.js').replace('//# sourceMappingURL=leaflet.js.map','')),('/*DATA*/null',js)]: t=t.replace(a,b)
open(h+'/index.html','w',encoding='utf-8').write(t);print(len(t)//1024,'KB')
