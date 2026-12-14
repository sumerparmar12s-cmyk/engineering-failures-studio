"""Natural-colour satellite map (NASA Blue Marble, public domain) on a flat plane seen by a tilted 3D camera.
Two textures: a wide one (60 px/deg) for the whole USA and a sharp one (240 px/deg) for the East Coast, blended.
Thin white state borders and a slightly thicker country border are baked in. Camera = flat3d.Camera."""
import os, json, math
import numpy as np, cairo
from PIL import Image
from scipy.ndimage import map_coordinates
from shapely.geometry import shape, box
from shapely.ops import unary_union
from flat3d import Camera, merc
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Image.MAX_IMAGE_PIXELS = None
TEXS = {'lo': (-165.0, -25.0, -20.0, 78.0, 60), 'hi': (-122.75, -121.95, 37.4, 38.1, 2400)}
def grade(a):
    f = a.astype(np.float32) / 255.0
    water = np.clip((f[..., 2] - np.maximum(f[..., 0], f[..., 1]) - 0.06) / 0.12, 0, 1)[..., None]
    land = np.clip(f, 0, 1) ** 0.72; lum = land.mean(-1, keepdims=True); land = lum + (land - lum) * 1.35
    land = land * np.array([1.06, 1.02, 0.9]) + np.array([0.03, 0.02, 0.0])
    depth = np.clip(f[..., 2:3] / 0.55, 0, 1)   # brighter blue = shallower
    sea = np.array([0.05, 0.22, 0.38]) * (1 - depth) + np.array([0.16, 0.52, 0.66]) * depth
    out = land * (1 - water) + sea * water
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)
def _geo():
    st = [shape(f['geometry']) for f in json.load(open(f'{R}/work/states.geojson'))['features'] if f['properties'].get('admin') == 'United States of America']
    lakes = unary_union([shape(f['geometry']) for f in json.load(open(f'{R}/work/lakes50.geojson'))['features'] if shape(f['geometry']).area > 0.2])
    return st, lakes
def build(name):
    lon0, lon1, lat0, lat1, ppd = TEXS[name]; path = f'{R}/work/nat_{name}.npy'
    if os.path.exists(path): return path
    y0, y1 = float(merc(lat0)), float(merc(lat1)); tw, th = int((lon1 - lon0) * ppd), int((y1 - y0) * ppd)
    lat = np.degrees(2 * np.arctan(np.exp(np.radians(y1 - (np.arange(th) + 0.5) / ppd))) - np.pi / 2)
    if name == 'lo':
        src = np.asarray(Image.open(f'{R}/dl/bm21.jpg').convert('RGB')); sppd = 60; sl0, sla1 = -180, 90
    else:
        src = np.asarray(Image.open(f'{R}/dlhi/sf.png').convert('RGB')); sppd = 2900 / 0.8; sl0, sla1 = -122.75, 38.1
    rows = (sla1 - lat) * sppd - 0.5; c0 = int(round((lon0 - sl0) * sppd)); cols = np.arange(tw) * sppd / ppd + c0
    out = np.empty((th, tw, 3), np.uint8)
    for k in range(0, th, 256):
        rr = rows[k:k + 256]; r0 = np.clip(np.floor(rr).astype(int), 0, src.shape[0] - 2); fr = np.clip(rr - r0, 0, 1)[:, None, None]
        ci = np.clip(cols.astype(int), 0, src.shape[1] - 1)
        blk = src[r0][:, ci].astype(np.float32) * (1 - fr) + src[r0 + 1][:, ci].astype(np.float32) * fr
        out[k:k + 256] = grade(blk.astype(np.uint8))
    del src
    st, lakes = _geo()
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, tw, th); c = cairo.Context(s); c.set_line_join(cairo.LINE_JOIN_ROUND)
    def path(g, tol):
        for p in (g.geoms if hasattr(g, 'geoms') else [g]):
            if p.geom_type != 'Polygon': continue
            q = p.simplify(tol)
            if q.is_empty: continue
            for ring in [q.exterior] + list(q.interiors):
                lo, la = np.array(ring.xy); x = (lo - lon0) * ppd; y = (y1 - merc(la)) * ppd
                c.move_to(x[0], y[0]); [c.line_to(a, b) for a, b in zip(x[1:], y[1:])]; c.close_path()
    sc = ppd / 60
    c.new_path(); path(lakes.intersection(box(lon0, lat0, lon1, lat1)), 0.004); c.set_source_rgb(0.12, 0.42, 0.56); c.fill()
    us = unary_union(st).buffer(0)
    inner = unary_union([g.boundary for g in st]).difference(us.boundary.buffer(0.02)).intersection(box(lon0, lat0, lon1, lat1))
    c.new_path()
    for ln in (inner.geoms if hasattr(inner, 'geoms') else [inner]):
        if ln.geom_type != 'LineString' or ln.length < 0.02: continue
        lo, la = np.array(ln.xy); x = (lo - lon0) * ppd; y = (y1 - merc(la)) * ppd
        c.move_to(x[0], y[0]); [c.line_to(a, b) for a, b in zip(x[1:], y[1:])]
    c.set_source_rgba(1, 1, 1, 0.8); c.set_line_width(1.2 * sc); c.stroke()
    ov = np.ndarray((th, tw, 4), np.uint8, s.get_data())[..., [2, 1, 0, 3]].astype(np.float32); al = ov[..., 3:4] / 255.0
    rgb = np.where(al > 0, ov[..., :3] / np.maximum(al, 1e-3), 0)
    out = (out * (1 - al) + rgb * al).clip(0, 255).astype(np.uint8); np.save(path_ := path_name(name), out); return path_
def path_name(name): return f'{R}/work/nat_{name}.npy'
_T = {}
def tex(name):
    if name not in _T: build(name); _T[name] = np.load(path_name(name))
    return _T[name]
def render(cam, W=1080, H=1920):
    C, f, r, u = cam.basis(); th = math.tan(math.radians(cam.fov / 2))
    sx = ((np.arange(W, dtype=np.float32) + 0.5) / W * 2 - 1) * th * W / H; sy = (1 - (np.arange(H, dtype=np.float32) + 0.5) / H * 2) * th
    d = f[None, None, :] + sx[None, :, None] * r[None, None, :] + sy[:, None, None] * u[None, None, :]
    t = -C[2] / np.minimum(d[..., 2], -1e-6); X = C[0] + t * d[..., 0]; Y = C[1] + t * d[..., 1]
    out = None
    for name in ('lo', 'hi'):
        lon0, lon1, lat0, lat1, ppd = TEXS[name]; T = tex(name); y1 = float(merc(lat1))
        col = (X - lon0) * ppd - 0.5; row = (y1 - Y) * ppd - 0.5
        if name == 'hi':
            m = (col > 2) & (col < T.shape[1] - 3) & (row > 2) & (row < T.shape[0] - 3)
            if not m.any() or cam.dist > 60: continue
            edge = np.minimum.reduce([col, T.shape[1] - col, row, T.shape[0] - row]) / (0.03 * ppd); wgt = np.clip(edge, 0, 1)[..., None] * m[..., None]
        smp = np.empty((H, W, 3), np.float32)
        for k in range(3): smp[..., k] = map_coordinates(T[..., k], [row, col], order=1, mode='nearest')
        out = smp if out is None else out * (1 - wgt) + smp * wgt
    dist = t * np.linalg.norm(d, axis=-1); fog = np.clip((dist / cam.dist - 1.2) / 1.8, 0, 0.45)[..., None]
    out = out * (1 - fog) + np.array([170, 205, 225], np.float32) * fog
    return Image.fromarray(out.clip(0, 255).astype(np.uint8))
