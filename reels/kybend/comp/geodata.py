"""World geometry for the full edit (world metres = Web-Mercator * cos(LAT0), origin at the line point):
states (all), Mississippi water polygons, the real drive route Bend -> TN-22 -> Tiptonville -> TN-78 -> KY-94 -> Hickman."""
import json, math, heapq, os
from shapely.geometry import shape, LineString, MultiLineString, Point
from shapely.ops import linemerge
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LON0, LAT0 = -89.49298, 36.49755
KX = 111320 * math.cos(math.radians(LAT0)); KY = 110574; K = math.cos(math.radians(LAT0))
def merc(lon, lat): return math.radians(lon) * 6378137.0, math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)) * 6378137.0
MX0, MY0 = merc(LON0, LAT0)
def W(lon, lat): mx, my = merc(lon, lat); return round((mx - MX0) * K, 1), round((my - MY0) * K, 1)
def rings(g):
    g = shape(g); gs = g.geoms if hasattr(g, 'geoms') else [g]
    return [[W(x, y) for x, y in p.exterior.coords] for p in gs if p.area > 0.002 or True]
out = {}
st = json.load(open(f'{R}/dl/states_all.geojson'))
out['states'] = {f['properties']['STUSAB']: rings(f['geometry']) for f in st['features']}
# detailed local borders from the 17-state file override the generalized ones
for f in json.load(open(f'{R}/dl/states_tiger.geojson'))['features']: out['states'][f['properties']['STUSAB']] = rings(f['geometry'])
hy = json.load(open(f'{R}/dl/hydro_area.geojson'))
out['river'] = [r for f in hy['features'] if f['properties']['NAME'] == 'Mississippi Riv' for r in rings(f['geometry'])]
# route graph
g = json.load(open(f'{R}/work/geo.json'))
bend = [(LON0 + x / KX, LAT0 + y / KY) for x, y in g['route']]          # Kentucky Bend Rd + first part of TN-22 (local metres)
want = ('State Rte 22', 'State Rte 78', 'State Hwy 78 N', 'State Hwy 94', 'State Hwy 94 W', 'State Rte 78 S', 'Kentucky Bend Rd')
lines = [bend]
for fn in ('roads6b', 'roads6', 'roads8'):
    for f in json.load(open(f'{R}/dl/{fn}.geojson'))['features']:
        if f['properties'].get('NAME') in want:
            gm = f['geometry']; ls = [gm['coordinates']] if gm['type'] == 'LineString' else gm['coordinates']
            lines += ls
adj = {}; key = lambda p: (round(p[0], 4), round(p[1], 4))
for ln in lines:
    for a, b in zip(ln, ln[1:]):
        ka, kb = key(a), key(b); d = math.dist(W(*a), W(*b))
        adj.setdefault(ka, []).append((kb, d)); adj.setdefault(kb, []).append((ka, d))
kb = [c for ln in lines[1:] for c in ln]; src = key(max([c for ln in lines for c in ln if abs(c[0] + 89.495) < 0.01], key=lambda c: c[1])); dst = min(adj, key=lambda k: math.dist(k, (-89.186, 36.571)))
dist = {src: 0}; prev = {}; pq = [(0, src)]
while pq:
    d, u = heapq.heappop(pq)
    if u == dst: break
    if d > dist[u]: continue
    for v, w in adj[u]:
        if d + w < dist.get(v, 1e18): dist[v] = d + w; prev[v] = u; heapq.heappush(pq, (d + w, v))
path = [dst]
while path[-1] != src: path.append(prev[path[-1]])
path = path[::-1]
out['route'] = [W(*p) for p in path]
print('route km', dist[dst] / 1000, 'from', path[0], 'to', path[-1], len(path))
# where the route crosses the KY/TN line (lat 36.4975... use Census KY polygon)
ky = shape(json.load(open(f'{R}/dl/states_tiger.geojson'))['features'][[f['properties']['STUSAB'] for f in json.load(open(f'{R}/dl/states_tiger.geojson'))['features']].index('KY')]['geometry'])
inky = [ky.contains(Point(*p)) for p in path]
out['route_ky'] = inky
print('ky flags changes', [i for i in range(1, len(inky)) if inky[i] != inky[i - 1]])
out['pts'] = {k: W(*v) for k, v in dict(newmadrid=(-89.5279, 36.5867), tiptonville=(-89.4776, 36.3784), hickman=(-89.1862, 36.5712),
                                         bendc=(-89.522, 36.539), frankfort=(-84.8733, 38.2009)).items()}
json.dump(out, open(f'{R}/work/geo2.json', 'w')); print('states', len(out['states']), 'river polys', len(out['river']))
# river centreline (approx.) = the Missouri state boundary, which follows the river's channel here
mo = max(out['states']['MO'], key=len)
lo, hi = W(-89.72, 36.30), W(-89.10, 36.66)
ins = [lo[0] < x < hi[0] and lo[1] < y < hi[1] for x, y in mo]
runs, cur = [], []
for p, f in zip(mo + mo, ins + ins):
    if f: cur.append(p)
    elif cur: runs.append(cur); cur = []
run = max(runs, key=len)
hk = out['pts']['hickman']
if math.dist(run[0], hk) > math.dist(run[-1], hk): run = run[::-1]          # upstream (Hickman side) first
out['riverline'] = run
cr = [i for i in range(1, len(run)) if (run[i - 1][1] - 0) * (run[i][1] - 0) < 0]
out['crossings'] = [(run[i - 1][0] + (run[i][0] - run[i - 1][0]) * (0 - run[i - 1][1]) / (run[i][1] - run[i - 1][1]), 0.0) for i in cr]
print('riverline pts', len(run), 'crossings of the line latitude', out['crossings'])
json.dump(out, open(f'{R}/work/geo2.json', 'w'))
