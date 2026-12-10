"""World geometry (world metres = Web-Mercator * cos(LAT0), origin at the Lake of the Woods NW point) -> work/geo.json"""
import json, math, os
from shapely.geometry import shape, Point, box, LineString
from shapely.ops import unary_union
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LON0, LAT0 = -95.1532, 49.3843; K = math.cos(math.radians(LAT0))
def merc(lon, lat): return math.radians(lon) * 6378137.0, math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)) * 6378137.0
MX0, MY0 = merc(LON0, LAT0)
def W(lon, lat): mx, my = merc(lon, lat); return round((mx - MX0) * K, 1), round((my - MY0) * K, 1)
def polys(g): return list(g.geoms) if hasattr(g, 'geoms') else [g]
def rings(g, mina=0.0): return [[W(x, y) for x, y in p.exterior.coords] for p in polys(g) if p.area >= mina]
out = {}
lakes = unary_union([shape(f['geometry']).buffer(0) for f in json.load(open(f'{R}/dl/lotw.geojson'))['features']])
SA = {f['properties']['STUSAB']: shape(f['geometry']) for f in json.load(open(f'{R}/dl/states_all.geojson'))['features']}
MN = shape(json.load(open(f'{R}/dl/mn.geojson'))['features'][0]['geometry']); SA['MN'] = MN
out['states'] = {k: rings(g, 0.002) for k, g in SA.items()}
out['mn'] = rings(MN, 0.0)
# the Angle: Minnesota north of the 49th parallel (land + its share of the lake)
ang = MN.intersection(box(-95.30, 49.0005, -94.5, 49.6)).difference(lakes)
ang = [p for p in polys(ang) if p.area > 2e-4 and p.area < 0.95 * p.envelope.area]; print('angle pieces', [round(p.area, 4) for p in ang])
out['angle'] = [[W(x, y) for x, y in p.exterior.coords] for p in sorted(ang, key=lambda p: -p.area)]
# Canada next door = a big box minus the USA
us = unary_union(list(SA.values())).buffer(0)
ca = box(-112, 49.0, -80, 56).difference(us); out['canada'] = rings(ca, 1e-4)
lk = lakes.buffer(0.01).buffer(-0.01)
lk = lk.union(lakes.buffer(0.08).buffer(-0.08).intersection(box(-95.22, 48.99, -95.0, 49.13)))   # TIGER leaves a square gap in Muskeg Bay
out['lake'] = [[W(x, y) for x, y in p.exterior.coords] for p in polys(lk) if p.area > 1e-4]
# Mississippi (Minnesota): linear bits + water polygons
ml = []
for f in json.load(open(f'{R}/dl/miss_lin.geojson'))['features']:
    g = f['geometry']; ls = [g['coordinates']] if g['type'] == 'LineString' else g['coordinates']
    ml += [[W(*p) for p in l] for l in ls]
out['miss_lines'] = ml
out['miss_polys'] = [r for f in json.load(open(f'{R}/dl/miss_area.geojson'))['features'] if f['properties']['NAME'] == 'Mississippi Riv' for r in rings(shape(f['geometry']), 0)]
mp = [p for r in out['miss_polys'] for p in r] + [p for l in ml for p in l]
out['miss_top'] = max(mp, key=lambda p: p[1])
# drive: Warroad -> Manitoba -> the Angle (OSRM / OpenStreetMap), flagged US / Canada
rt = json.load(open(f'{R}/dl/route.json'))['routes'][0]['geometry']['coordinates'][::-1]
out['route'] = [W(*p) for p in rt]; out['route_us'] = [bool(MN.contains(Point(*p))) for p in rt]
ch = [i for i in range(1, len(rt)) if out['route_us'][i] != out['route_us'][i - 1]]; print('route crossings at', ch, len(rt))
out['crossings'] = [out['route'][i] for i in ch]
P = dict(nwpt=(LON0, LAT0), inlet=(-95.0640, 49.3460), warroad=(-95.3170, 48.9050), itasca=(-95.2075, 47.2400),
         winnipeg=(-97.1384, 49.8951), minneapolis=(-93.2650, 44.9778), stpaul=(-93.09, 44.95), duluth=(-92.10, 46.78),
         bemidji=(-94.88, 47.47), lake_c=(-94.85, 49.10), mb=(-96.4, 49.6), on=(-93.9, 49.75), nd=(-100.4, 47.45))
out['pts'] = {k: W(*v) for k, v in P.items()}
out['pts']['booth'] = out['crossings'][1] if len(ch) > 1 else out['route'][-1]
out['y49'] = W(LON0, 49.0)[1]
json.dump(out, open(f'{R}/work/geo.json', 'w'))
print({k: (len(v) if isinstance(v, list) else v) for k, v in out.items() if k != 'pts'}); print(out['pts'])
