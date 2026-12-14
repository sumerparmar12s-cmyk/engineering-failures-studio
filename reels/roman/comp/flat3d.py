"""Flat map viewed in 3D: a Mercator satellite texture (Blue Marble, teal-graded) with countries baked in as
raised flag-textured slabs, seen through a tilted perspective camera. Same API shape as earth.py:
Camera(lon, lat, dist, pitch, heading).project(lon, lat, W, H, alt) and render(cam, W, H)."""
import os, math, json
import numpy as np, cairo
from PIL import Image
from scipy.ndimage import map_coordinates
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LON0, LON1, LAT0, LAT1, PPD = -130.0, -44.0, 4.0, 72.0, 60
merc = lambda lat: np.degrees(np.log(np.tan(np.pi / 4 + np.radians(lat) / 2)))
imerc = lambda y: np.degrees(2 * np.arctan(np.exp(np.radians(y))) - np.pi / 2)
Y0, Y1 = float(merc(LAT0)), float(merc(LAT1))
TW, TH = int((LON1 - LON0) * PPD), int((Y1 - Y0) * PPD)
def tex_xy(lon, lat):
    return (np.asarray(lon, float) - LON0) * PPD, (Y1 - merc(np.asarray(lat, float))) * PPD
def _star(c, cx, cy, r):
    c.new_path()
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.382; a = -math.pi / 2 + i * math.pi / 5; c.line_to(cx + rr * math.cos(a), cy + rr * math.sin(a))
    c.close_path(); c.fill()
def flag_us15(c, w, h):
    """Star-Spangled Banner of 1795-1818: 15 stripes, 15 stars."""
    for i in range(15): c.rectangle(0, i * h / 15, w, h / 15 + 0.6); c.set_source_rgb(*((0.75, 0.12, 0.18) if i % 2 == 0 else (1, 1, 1))); c.fill()
    cw, ch = w * 0.42, h * 8 / 15; c.rectangle(0, 0, cw, ch); c.set_source_rgb(0.16, 0.2, 0.45); c.fill(); c.set_source_rgb(1, 1, 1)
    for r in range(5):
        for k in range(3): _star(c, cw * (k * 2 + 1 + (0.5 if r % 2 else 0) - 0.25) / 6.5, ch * (r + 0.6) / 5.2, ch * 0.065)
def flag_union(c, w, h):
    c.rectangle(0, 0, w, h); c.set_source_rgb(0.0, 0.14, 0.49); c.fill()
    for lw, col in ((h * 0.2, (1, 1, 1)), (h * 0.07, (0.78, 0.06, 0.18))):
        c.move_to(0, 0); c.line_to(w, h); c.move_to(w, 0); c.line_to(0, h); c.set_source_rgb(*col); c.set_line_width(lw); c.stroke()
    for lw, col in ((h * 0.34, (1, 1, 1)), (h * 0.2, (0.78, 0.06, 0.18))):
        c.move_to(w / 2, 0); c.line_to(w / 2, h); c.move_to(0, h / 2); c.line_to(w, h / 2); c.set_source_rgb(*col); c.set_line_width(lw); c.stroke()
def _path(c, geom, dx=0, dy=0, tol=0.01):
    gs = list(geom.geoms) if hasattr(geom, 'geoms') else [geom]; c.new_path()
    for p in gs:
        if p.geom_type != 'Polygon' or p.area < 0.02: continue
        q = p.simplify(tol)
        for ring in [q.exterior] + list(q.interiors):
            x, y = tex_xy(*np.array(ring.xy)); c.move_to(x[0] + dx, y[0] + dy)
            for a, b in zip(x[1:], y[1:]): c.line_to(a + dx, b + dy)
            c.close_path()
def build(countries, path, lakes=None):
    """countries: list of (geom, flag_fn, (flag_lon0, flag_lat0, flag_lon1, flag_lat1)). Flag stretched over that box."""
    if os.path.exists(path): return
    bm = np.load(f'{R}/work/bm_graded.npy', mmap_mode='r')
    lat = imerc(Y1 - (np.arange(TH) + 0.5) / PPD); sr = (90 - lat) * 60 - 0.5; c0 = int((LON0 + 180) * 60)
    base = np.empty((TH, TW, 3), np.uint8)
    for y in range(0, TH, 256):
        r = sr[y:y + 256]; r0 = np.floor(r).astype(int); f = (r - r0)[:, None, None]
        a = bm[r0, c0:c0 + TW].astype(np.float32); b = bm[r0 + 1, c0:c0 + TW].astype(np.float32); base[y:y + 256] = (a * (1 - f) + b * f).astype(np.uint8)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, TW, TH); c = cairo.Context(s); c.set_line_join(cairo.LINE_JOIN_ROUND)
    for geom, fn, (a0, b0, a1, b1) in countries:
        for k in range(14, 0, -2):   # slab side wall (raised look when tilted)
            _path(c, geom, 0, k); c.set_source_rgba(0.05, 0.06, 0.1, 0.18); c.fill()
        x0, y0 = tex_xy(a0, b1); x1, y1 = tex_xy(a1, b0); x0, y0, x1, y1 = map(float, (x0, y0, x1, y1))
        fs = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1500, 1000); fn(cairo.Context(fs), 1500, 1000)
        c.save(); _path(c, geom); c.clip(); c.translate(x0, y0); c.scale((x1 - x0) / 1500, (y1 - y0) / 1000); c.set_source_surface(fs, 0, 0)
        c.get_source().set_filter(cairo.FILTER_BEST); c.get_source().set_extend(cairo.EXTEND_PAD); c.paint_with_alpha(0.93); c.restore()
        c.save(); _path(c, geom); c.clip()   # soft top-left light / bottom-right shade
        g = cairo.LinearGradient(x0, y0, x1, y1); g.add_color_stop_rgba(0, 1, 1, 1, 0.12); g.add_color_stop_rgba(1, 0, 0, 0, 0.18); c.set_source(g); c.paint(); c.restore()
        _path(c, geom); c.set_source_rgba(0.06, 0.06, 0.1, 1); c.set_line_width(7); c.stroke_preserve(); c.set_source_rgba(1, 1, 1, 0.9); c.set_line_width(2.2); c.stroke()
    if lakes is not None:
        _path(c, lakes, tol=0.005); c.set_source_rgba(0.16, 0.5, 0.62, 1); c.fill_preserve(); c.set_source_rgba(0.06, 0.06, 0.1, 1); c.set_line_width(3); c.stroke()
    ov = np.ndarray((TH, TW, 4), np.uint8, s.get_data())[..., [2, 1, 0, 3]].astype(np.float32)
    al = ov[..., 3:4] / 255.0; ovr = np.where(al > 0, ov[..., :3] / np.maximum(al, 1e-3), 0)
    out = (base * (1 - al) + ovr * al).clip(0, 255).astype(np.uint8)
    np.save(path, out)
_T = None
def tex(path):
    global _T
    if _T is None: _T = np.load(path, mmap_mode='r'); _T = np.ascontiguousarray(_T)
    return _T
class Camera:
    """looks at (lon, lat) on the flat map from distance `dist` (map degrees), tilted `pitch` degrees from straight down."""
    def __init__(self, lon, lat, dist, pitch=35, heading=0, fov=38):
        self.lon, self.lat, self.dist, self.pitch, self.heading, self.fov = lon, lat, dist, pitch, heading, fov
    def lerp(self, o, k):
        L = lambda a, b: a + (b - a) * k; ld = math.exp(L(math.log(self.dist), math.log(o.dist)))
        return Camera(L(self.lon, o.lon), L(self.lat, o.lat), ld, L(self.pitch, o.pitch), L(self.heading, o.heading), L(self.fov, o.fov))
    def basis(self):
        p, h = math.radians(self.pitch), math.radians(self.heading)
        T = np.array([self.lon, float(merc(self.lat)), 0.0]); back = np.array([-math.sin(h) * -math.sin(p), -math.cos(h) * math.sin(p), math.cos(p)])
        C = T + back * self.dist; f = -back; r = np.array([math.cos(h), -math.sin(h), 0.0]); u = np.cross(r, f); return C, f, r, u
    def project(self, lon, lat, W, H, alt=0.0):
        C, f, r, u = self.basis(); P = np.stack([np.asarray(lon, float) + 0 * np.asarray(lat, float), merc(np.asarray(lat, float)) + 0 * np.asarray(lon, float), np.zeros(np.broadcast(np.asarray(lon), np.asarray(lat)).shape) + alt], -1)
        v = P - C; z = v @ f; th = math.tan(math.radians(self.fov / 2))
        x = (v @ r) / (z * th * W / H) * W / 2 + W / 2; y = H / 2 - (v @ u) / (z * th) * H / 2; return x, y, z > 0
def render(cam, path, W=1080, H=1920):
    T = tex(path); C, f, r, u = cam.basis(); th = math.tan(math.radians(cam.fov / 2))
    sx = ((np.arange(W, dtype=np.float32) + 0.5) / W * 2 - 1) * th * W / H; sy = (1 - (np.arange(H, dtype=np.float32) + 0.5) / H * 2) * th
    d = f[None, None, :] + sx[None, :, None] * r[None, None, :] + sy[:, None, None] * u[None, None, :]
    t = -C[2] / np.minimum(d[..., 2], -1e-6); X = C[0] + t * d[..., 0]; Y = C[1] + t * d[..., 1]
    col = (X - LON0) * PPD - 0.5; row = (Y1 - Y) * PPD - 0.5
    out = np.empty((H, W, 3), np.float32)
    for k in range(3): out[..., k] = map_coordinates(T[..., k], [row, col], order=1, mode='constant', cval=(18, 60, 80)[k])
    dist = t * np.linalg.norm(d, axis=-1); fog = np.clip((dist / cam.dist - 1.15) / 1.6, 0, 0.55)[..., None]   # depth haze toward the far edge
    out = out * (1 - fog) + np.array([150, 190, 215], np.float32) * fog
    return Image.fromarray(out.clip(0, 255).astype(np.uint8))
