"""Lake Peigneur (Louisiana, Nov 20 1980): every 3D shot of the reel.
usage: blender -b --python comp/scene.py -- SHOT FRAMES OUTDIR [pct] [spp]
  hook    30 fps f0-89   low over the whirlpool: a FactSphere barge tilts and slides into the funnel, spray at the lens
  calm    15 fps f0-52   the calm lake before: drilling rig on its platform, tug, moored barges, cypress trees; slow push
  mine    30 fps f0-117  inside the salt mine: the drill bit punches through the roof (f22), water bursts in (f45) and floods the room
  form    15 fps f0-26   aerial: the whirlpool forms in the lake around the rig
  lift    15 fps f0-48   mine shaft, looking up: the cage full of miners rises toward daylight
  down    30 fps f0-83   aerial: the rig tilts and slides into the whirlpool, barges circle down
  pop     30 fps f0-125  the refilled lake: a FactSphere barge bursts up out of the water (f22) and slaps down (f60)
Lake centre (drain) at the origin. Water level z=0. Lake shore at r ~ 420 m."""
import bpy, math, os, sys, random
import numpy as np
from mathutils import Vector, Matrix, Euler, noise
sys.path.insert(0, '/home/user/engineering-failures-studio/3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = lib.args(); SHOT = A[0] if A else 'hook'
FR = A[1] if len(A) > 1 else '0'; OUT = A[2] if len(A) > 2 else '/tmp/peig'
PCT = int(A[3]) if len(A) > 3 else 40; SPP = int(A[4]) if len(A) > 4 else 10
FPS = 30 if SHOT in ('hook', 'mine', 'down', 'pop') else 15
NF = dict(hook=90, calm=60, mine=118, form=27, lift=49, down=84, pop=126)[SHOT]
sc = lib.setup(PCT, SPP); sc.render.fps = FPS
sc.cycles.max_bounces = 8; sc.cycles.glossy_bounces = 3; sc.cycles.transmission_bounces = 6
UPD = []            # per-frame update functions f -> None


def sm(x): x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def lerp(a, b, t): return a + (b - a) * t


# ------------------------------------------------------------------ camera
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
tgt = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tgt)
tc_ = cam.constraints.new('TRACK_TO'); tc_.target = tgt; tc_.track_axis = 'TRACK_NEGATIVE_Z'; tc_.up_axis = 'UP_Y'
cam.data.clip_start = 0.05; cam.data.clip_end = 6000; cam.data.sensor_width = 36
CAMK = {}


def cam_path(pos, look, lens=30):
    """pos/look: lists of (frame, Vector); smooth (smoothstep) interpolation, evaluated per frame."""
    CAMK['p'] = pos; CAMK['t'] = look; cam.data.lens = lens


def _interp(keys, f):
    if f <= keys[0][0]: return keys[0][1]
    for (f0, a), (f1, b) in zip(keys, keys[1:]):
        if f <= f1: return a.lerp(b, sm((f - f0) / (f1 - f0)))
    return keys[-1][1]


SHAKE = []       # (frame, amp) impulses


def cam_update(f):
    p = _interp(CAMK['p'], f); t = _interp(CAMK['t'], f)
    sh = Vector((0, 0, 0))
    for f0, amp in SHAKE:
        if f >= f0:
            k = amp * math.exp(-(f - f0) / (0.35 * FPS))
            sh += Vector((noise.noise(Vector((f * 0.7, 0, 3))), noise.noise(Vector((0, f * 0.7, 5))), noise.noise(Vector((2, 1, f * 0.7))))) * k
    cam.location = p + sh; tgt.location = t + sh * 0.5


UPD.append(cam_update)

# ------------------------------------------------------------------ world + sun
SUN = None


def daylight(rot=150, strength=1.0, sun_e=4.0, sun_rot=(52, 0, 35)):
    global SUN
    lib.world('kloofendal_48d_partly_cloudy_puresky_2k.hdr', strength, rot=rot)
    SUN = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(SUN)
    SUN.data.energy = sun_e; SUN.data.angle = math.radians(1.5); SUN.data.color = (1.0, 0.96, 0.9)
    SUN.rotation_euler = tuple(math.radians(a) for a in sun_rot)


# ------------------------------------------------------------------ the lake surface (numpy polar mesh)
RL = 330.0           # water mesh radius (shore terrain covers r > ~290)


def polar_grid(nr=230, nt=360, r0=0.35, r1=RL):
    rs = r0 * (r1 / r0) ** (np.linspace(0, 1, nr) ** 1.0)
    ts = np.linspace(0, 2 * np.pi, nt, endpoint=False)
    rr, tt = np.meshgrid(rs, ts, indexing='ij')
    return rs, ts, rr.ravel(), tt.ravel()


class Lake:
    """Vortex surface. s = strength 0..1 (0 = calm lake). centre c (x, y)."""
    def __init__(self, name='lake', nr=230, nt=360, r1=RL, c=(0.0, 0.0)):
        self.rs, self.ts, self.r, self.t = polar_grid(nr, nt, 0.35, r1)
        self.nr, self.nt = nr, nt; self.c = np.array(c)
        x = self.c[0] + self.r * np.cos(self.t); y = self.c[1] + self.r * np.sin(self.t)
        self.x, self.y = x, y
        faces = []
        for i in range(nr - 1):
            for j in range(nt):
                a = i * nt + j; b = i * nt + (j + 1) % nt; cc = (i + 1) * nt + (j + 1) % nt; d = (i + 1) * nt + j
                faces.append((a, b, cc, d))
        me = bpy.data.meshes.new(name); verts = np.stack([x, y, np.zeros_like(x)], 1)
        me.from_pydata(verts.tolist(), [], faces); me.update()
        for p in me.polygons: p.use_smooth = True
        self.me = me; self.ob = bpy.data.objects.new(name, me); sc.collection.objects.link(self.ob)
        self.foam = me.attributes.new('foam', 'FLOAT', 'POINT')
        self.s = 0.0; self.tsec = 0.0; self.rings = []      # rings: (x, y, t0, amp)
        self.Rc = 55.0; self.Hc = 48.0; self.calm = 1.0; self.W = 1.0
        self.ob.data.materials.append(water_mat())

    # depth profile + swirl (vectorised; works for scalars too)
    def height(self, x, y, with_detail=True):
        dx = x - self.c[0]; dy = y - self.c[1]
        r = np.sqrt(dx * dx + dy * dy) + 1e-6; th = np.arctan2(dy, dx)
        s = self.s; Rc = self.Rc
        z = -s * self.Hc * (Rc * Rc / (r * r + Rc * Rc)) ** 1.15
        z = z - s * 80.0 * np.exp(-(r / 6.0) ** 2)                     # the throat
        if with_detail:
            ta = th - self.omega(r) * self.tsec
            z = z + s * 0.55 * np.sin(5 * ta + 10 * np.log(r)) * np.exp(-r / 70.0) * np.minimum(1, r / 6)
            z = z + s * 0.25 * np.sin(11 * ta + 17 * np.log(r) + 1.3) * np.exp(-r / 45.0)
            z = z + self.calm * (0.06 * np.sin(0.21 * x + 0.13 * y + 1.6 * self.tsec) + 0.05 * np.sin(-0.17 * x + 0.26 * y + 2.1 * self.tsec))
            z = z + self.calm * 0.03 * np.sin(0.9 * x - 0.6 * y + 3.3 * self.tsec)
            for (rx, ry, t0, amp) in self.rings:
                dt = self.tsec - t0
                if dt <= 0: continue
                d = np.sqrt((x - rx) ** 2 + (y - ry) ** 2)
                front = 7.0 * dt
                env = np.exp(-((d - front) / (2.5 + 2.0 * dt)) ** 2) * amp / (1 + 0.35 * dt)
                z = z + env * np.sin(1.6 * (d - front)) + 0.3 * amp * np.exp(-(d / (3 + 4 * dt)) ** 2) * np.exp(-2.5 * dt) * np.cos(9 * dt)
        return z

    def omega(self, r):
        return self.W * self.s * 1.25 / (1 + (r / self.Rc) ** 2) * (1 + 3.0 * np.exp(-(r / 8) ** 2))

    def foam_val(self, x, y):
        dx = x - self.c[0]; dy = y - self.c[1]
        r = np.sqrt(dx * dx + dy * dy) + 1e-6; th = np.arctan2(dy, dx)
        ta = th - self.omega(r) * self.tsec
        lr = np.log(r)
        wa = ta + 0.45 * np.sin(2 * ta + 3.1 * lr + 0.7) + 0.25 * np.sin(5 * ta - 7.3 * lr + 2.2)     # domain warp
        f1 = 0.5 + 0.5 * np.sin(4 * wa + 4.5 * lr)
        f2 = 0.5 + 0.5 * np.sin(9 * wa + 8.0 * lr + 2.0 + 1.5 * np.sin(3 * wa))
        f3 = 0.5 + 0.5 * np.sin(17 * wa + 14.0 * lr + 0.7)
        f = np.clip((0.5 * f1 + 0.3 * f2 + 0.2 * f3 - 0.56) / 0.22, 0, 1)
        f = f * (0.55 + 0.45 * np.sin(1.7 * wa + 2.3 * lr) ** 2)
        f = f * self.s * np.clip(1.25 - r / 230.0, 0, 1)
        f = f * np.clip((r - 5.0) / 12.0, 0.0, 1.0)
        for (rx, ry, t0, amp) in self.rings:
            dt = self.tsec - t0
            if dt <= 0: continue
            d = np.sqrt((x - rx) ** 2 + (y - ry) ** 2)
            f = np.maximum(f, np.clip(amp, 0, 1) * np.exp(-(d / (4 + 5 * dt)) ** 2) * np.exp(-0.25 * dt) * (0.6 + 0.4 * np.sin(5 * d)))
            front = 7.0 * dt
            f = np.maximum(f, 0.5 * np.clip(amp, 0, 1) * np.exp(-((d - front) / 1.5) ** 2) * np.exp(-0.4 * dt))
        return np.clip(f, 0, 1)

    def update(self, tsec):
        self.tsec = tsec
        z = self.height(self.x, self.y)
        co = np.stack([self.x, self.y, z], 1).astype(np.float32).ravel()
        self.me.vertices.foreach_set('co', co)
        self.foam.data.foreach_set('value', self.foam_val(self.x, self.y).astype(np.float32))
        self.me.update()

    def normal(self, x, y, e=0.6):
        zx = (self.height(x + e, y) - self.height(x - e, y)) / (2 * e)
        zy = (self.height(x, y + e) - self.height(x, y - e)) / (2 * e)
        return Vector((-zx, -zy, 1)).normalized()


_WM = {}


def water_mat():
    if 'w' in _WM: return _WM['w']
    m = bpy.data.materials.new('water'); m.use_nodes = True; t = m.node_tree; N = t.nodes; L = t.links
    b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.045, 0.05, 0.03, 1); b.inputs['Roughness'].default_value = 0.035
    b.inputs['IOR'].default_value = 1.333; b.inputs['Specular IOR Level'].default_value = 0.5
    # muddy-green water: a little subsurface-looking brightness via coat-less diffuse
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'foam'
    # break the foam with noise so it looks like real streaky whitewater
    tc = N.new('ShaderNodeTexCoord'); nz = N.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'
    nz.inputs['Scale'].default_value = 0.35; nz.inputs['Detail'].default_value = 8; nz.inputs['Roughness'].default_value = 0.62
    fc = nz.inputs['W'].driver_add('default_value'); fc.driver.expression = 'frame/%d*0.25' % FPS
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    nz2 = N.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 2.5; nz2.inputs['Detail'].default_value = 6
    L.new(tc.outputs['Object'], nz2.inputs['Vector'])
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L.new(at.outputs['Fac'], mul.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value = 0.35; mr.inputs[2].default_value = 0.7
    L.new(nz.outputs['Fac'], mr.inputs[0]); L.new(mr.outputs[0], mul.inputs[1])
    mul2 = N.new('ShaderNodeMath'); mul2.operation = 'MULTIPLY'; mul2.inputs[1].default_value = 1.6
    L.new(mul.outputs[0], mul2.inputs[0])
    mr2 = N.new('ShaderNodeMapRange'); mr2.inputs[1].default_value = 0.3; mr2.inputs[2].default_value = 0.75
    L.new(nz2.outputs['Fac'], mr2.inputs[0])
    mul3 = N.new('ShaderNodeMath'); mul3.operation = 'MULTIPLY'; mul3.use_clamp = True
    L.new(mul2.outputs[0], mul3.inputs[0]); L.new(mr2.outputs[0], mul3.inputs[1])
    foam = N.new('ShaderNodeBsdfPrincipled'); foam.inputs['Base Color'].default_value = (0.78, 0.74, 0.64, 1)
    foam.inputs['Roughness'].default_value = 0.55
    mix = N.new('ShaderNodeMixShader'); L.new(mul3.outputs[0], mix.inputs[0])
    L.new(b.outputs[0], mix.inputs[1]); L.new(foam.outputs[0], mix.inputs[2])
    # wind ripples (bump)
    nb = N.new('ShaderNodeTexNoise'); nb.noise_dimensions = '4D'; nb.inputs['Scale'].default_value = 1.4; nb.inputs['Detail'].default_value = 10
    fc = nb.inputs['W'].driver_add('default_value'); fc.driver.expression = 'frame/%d*0.6' % FPS
    L.new(tc.outputs['Object'], nb.inputs['Vector'])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.22; bump.inputs['Distance'].default_value = 0.05
    L.new(nb.outputs['Fac'], bump.inputs['Height']); L.new(bump.outputs[0], b.inputs['Normal'])
    out = N['Material Output']; L.new(mix.outputs[0], out.inputs['Surface'])
    # depth darkening: deep water looks almost black-green
    _WM['w'] = m; return m


# ------------------------------------------------------------------ shore, trees, grass
def shore(r_in=290.0, r_out=1800.0, seed=3):
    """Low muddy-grassy shore ring around the lake, gently rising."""
    nr, nt = 40, 240
    rs = np.linspace(r_in - 30, r_out, nr); ts = np.linspace(0, 2 * np.pi, nt, endpoint=False)
    verts = []
    for r in rs:
        for t in ts:
            x, y = r * math.cos(t), r * math.sin(t)
            h = -1.5 + 3.5 * sm((r - r_in + 25) / 70) + 6 * sm((r - 600) / 900)
            h += 1.2 * noise.noise(Vector((x / 90, y / 90, 0.3)))
            verts.append((x, y, h))
    faces = [(i * nt + j, i * nt + (j + 1) % nt, (i + 1) * nt + (j + 1) % nt, (i + 1) * nt + j) for i in range(nr - 1) for j in range(nt)]
    me = bpy.data.meshes.new('shore'); me.from_pydata(verts, [], faces); me.update()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new('shore', me); sc.collection.objects.link(ob)
    ob.data.materials.append(lib.pbr('shore_g', 'leafy_grass', scale=0.05, tint=(0.8, 0.95, 0.7)))
    return ob


_CYP = {}


def cypress(loc, s=1.0, rot=0.0):
    """CC-BY 'Bald Cypress' (BaptisteBerard) instanced."""
    if 'col' not in _CYP:
        for o in bpy.context.selected_objects: o.select_set(False)
        bpy.ops.import_scene.gltf(filepath=f'{R}/dl/feb56a05db35.glb'); objs = list(bpy.context.selected_objects)
        col = bpy.data.collections.new('cypress'); sc.collection.children.link(col)
        pts = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
        zmin = min(p.z for p in pts); cx = sum(p.x for p in pts) / len(pts); cy = sum(p.y for p in pts) / len(pts)
        h = max(p.z for p in pts) - zmin
        root = bpy.data.objects.new('cyp_root', None); col.objects.link(root)
        for o in objs:
            for c in list(o.users_collection): c.objects.unlink(o)
            col.objects.link(o)
            if o.parent is None: o.parent = root
        root.location = (-cx, -cy, -zmin); root.scale = (24.0 / h,) * 3; root.location = Vector((-cx, -cy, -zmin)) * (24.0 / h)
        bpy.context.view_layer.layer_collection.children[col.name].exclude = True; _CYP['col'] = col
    e = bpy.data.objects.new('cyp', None); e.instance_type = 'COLLECTION'; e.instance_collection = _CYP['col']
    sc.collection.objects.link(e); e.location = loc; e.rotation_euler[2] = rot; e.scale = (s, s, s); return e


def tree_ring(n=140, r0=300, r1=560, seed=5, near=None):
    rnd = random.Random(seed)
    for i in range(n):
        t = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(r0, r1)
        x, y = r * math.cos(t), r * math.sin(t)
        h = -1.5 + 3.5 * sm((r - r0 + 40) / 70) + 6 * sm((r - 600) / 900)
        cypress((x, y, h - 0.3), rnd.uniform(0.9, 1.4), rnd.uniform(0, 6.28))


def ph_tree_ring(n=60, r0=305, r1=500, seed=7):
    rnd = random.Random(seed); names = ['island_tree_01', 'island_tree_02', 'island_tree_03']
    for i in range(n):
        t = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(r0, r1)
        x, y = r * math.cos(t), r * math.sin(t)
        h = -1.5 + 3.5 * sm((r - r0 + 40) / 70)
        lib.gltf_inst(rnd.choice(names), (x, y, h - 0.2), rnd.uniform(0, 360), rnd.uniform(2.2, 3.4))


# ------------------------------------------------------------------ barge (steel hopper barge, 59 x 10.7 x 3.7 m)
def stencil_img():
    p = f'{R}/assets/factsphere_stencil.png'
    return bpy.data.images.load(p)


def barge(name, L=59.0, Wd=10.7, D=3.7, paint=(0.5, 0.16, 0.07), seed=0, stencil=True):
    rust = lib.pbr(name + '_hull', 'rusty_painted_metal', scale=0.12, tint=tuple(0.5 + c for c in paint))
    deckm = lib.pbr(name + '_deck', 'green_metal_rust', scale=0.3, tint=(0.55, 0.5, 0.45))
    rake = 6.0
    # hull: box with raked ends (bottom shorter than deck)
    v = [(-L / 2, -Wd / 2, D), (L / 2, -Wd / 2, D), (L / 2, Wd / 2, D), (-L / 2, Wd / 2, D),
         (-L / 2 + rake, -Wd / 2, 0), (L / 2 - rake, -Wd / 2, 0), (L / 2 - rake, Wd / 2, 0), (-L / 2 + rake, Wd / 2, 0),
         (-L / 2 + 0.6, -Wd / 2, 1.4), (L / 2 - 0.6, -Wd / 2, 1.4), (L / 2 - 0.6, Wd / 2, 1.4), (-L / 2 + 0.6, Wd / 2, 1.4)]
    f = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 8, 9, 1), (8, 4, 5, 9), (2, 10, 11, 3), (10, 6, 7, 11),
         (1, 9, 10, 2), (9, 5, 6, 10), (3, 11, 8, 0), (11, 7, 4, 8)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update()
    hull = bpy.data.objects.new(name, me); sc.collection.objects.link(hull); hull.data.materials.append(rust)
    bv = hull.modifiers.new('bv', 'BEVEL'); bv.width = 0.12; bv.segments = 2
    parts = []
    # hopper coaming (raised rim around an open hold)
    hx = L / 2 - 4.5; hy = Wd / 2 - 0.9
    for (x0, x1, y0, y1) in ((-hx, hx, -hy - 0.25, -hy), (-hx, hx, hy, hy + 0.25), (-hx - 0.25, -hx, -hy, hy), (hx, hx + 0.25, -hy, hy)):
        parts.append(lib.box(name + '_co', x0, x1, y0, y1, D, D + 0.9, rust, bevel=0.03))
    parts.append(lib.box(name + '_hold', -hx, hx, -hy, hy, D - 0.05, D + 0.02, deckm))
    # deck rim, bitts, rub rails
    for sgn in (-1, 1):
        parts.append(lib.box(name + '_rub', -L / 2 + 0.8, L / 2 - 0.8, sgn * (Wd / 2) - 0.12, sgn * (Wd / 2) + 0.12, D - 0.55, D - 0.3, rust, bevel=0.04))
        for xx in (-L / 2 + 2.2, L / 2 - 2.2):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.22, depth=0.7, location=(xx, sgn * (Wd / 2 - 1.2), D + 0.35))
            o = bpy.context.object; o.data.materials.append(deckm); parts.append(o)
    if stencil:
        for sgn in (-1, 1):
            bpy.ops.mesh.primitive_plane_add(size=1, location=(0, sgn * (Wd / 2 + 0.015), D - 1.25))
            pl = bpy.context.object; pl.rotation_euler = (math.pi / 2, 0, 0 if sgn < 0 else math.pi); pl.scale = (20, 2.75, 1)
            sm_ = bpy.data.materials.new(name + '_st'); sm_.use_nodes = True; t = sm_.node_tree
            im = t.nodes.new('ShaderNodeTexImage'); im.image = stencil_img(); bs = t.nodes['Principled BSDF']
            bs.inputs['Base Color'].default_value = (0.92, 0.9, 0.84, 1); bs.inputs['Roughness'].default_value = 0.7
            t.links.new(im.outputs['Alpha'], bs.inputs['Alpha']); sm_.blend_method = 'HASHED'
            pl.data.materials.append(sm_); parts.append(pl)
    for o in parts:
        mw = o.matrix_world.copy(); o.parent = hull; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_world = mw
    hull['draft'] = 1.6
    return hull


def place_on(lake, ob, x, y, yaw, draft=1.6, extra_tilt=0.0, sink=0.0, L=50.0, Wd=10.0):
    """Float a hull on the surface: sample the (smooth) surface under its four corners, fit pitch/roll."""
    fw = Vector((math.cos(yaw), math.sin(yaw), 0)); sd = Vector((-fw.y, fw.x, 0))
    def h(p): return float(lake.height(np.array(p.x), np.array(p.y), with_detail=False))
    c = Vector((x, y, 0))
    hf = (h(c + fw * L / 2 + sd * Wd / 2) + h(c + fw * L / 2 - sd * Wd / 2)) / 2
    hb = (h(c - fw * L / 2 + sd * Wd / 2) + h(c - fw * L / 2 - sd * Wd / 2)) / 2
    hl = (h(c + sd * Wd / 2 + fw * L / 3) + h(c + sd * Wd / 2 - fw * L / 3)) / 2
    hr = (h(c - sd * Wd / 2 + fw * L / 3) + h(c - sd * Wd / 2 - fw * L / 3)) / 2
    pitch = math.atan2(hf - hb, L); roll = math.atan2(hl - hr, Wd)
    z = (hf + hb + hl + hr) / 4 + 0.15 * abs(hf - hb) - draft - sink
    m = Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(-pitch, 4, 'Y') @ Matrix.Rotation(roll + extra_tilt, 4, 'X')
    m.translation = Vector((x, y, z)); ob.matrix_world = m


# ------------------------------------------------------------------ drilling rig on its platform
_RIG = {}


def derrick_col():
    if 'col' in _RIG: return _RIG['col']
    for o in bpy.context.selected_objects: o.select_set(False)
    bpy.ops.import_scene.gltf(filepath=f'{R}/dl/d27add425163.glb'); objs = list(bpy.context.selected_objects)
    col = bpy.data.collections.new('derrick'); sc.collection.children.link(col)
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    zmin = min(p.z for p in pts); h = max(p.z for p in pts) - zmin
    cx = (min(p.x for p in pts) + max(p.x for p in pts)) / 2; cy = (min(p.y for p in pts) + max(p.y for p in pts)) / 2
    root = bpy.data.objects.new('der_root', None); col.objects.link(root)
    for o in objs:
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o)
        if o.parent is None: o.parent = root
    s = 38.0 / h; root.scale = (s,) * 3; root.location = Vector((-cx, -cy, -zmin)) * s
    bpy.context.view_layer.layer_collection.children[col.name].exclude = True; _RIG['col'] = col; return col


def drill_rig(name='rig'):
    """Platform (steel deck on pontoons) + derrick + doghouse + pipe rack + drill string (spins)."""
    steel = lib.pbr('rig_steel', 'metal_plate', scale=0.3, paint=(0.62, 0.6, 0.55))
    red = lib.pbr('rig_red', 'rusty_painted_metal', scale=0.3, paint=(0.55, 0.12, 0.06))
    white = lib.pbr('rig_white', 'metal_plate', scale=0.3, paint=(0.85, 0.85, 0.82))
    base = lib.box(name, -16, 16, -12, 12, -1.6, 2.4, red, bevel=0.1)
    parts = [lib.box(name + '_deck', -15.5, 15.5, -11.5, 11.5, 2.4, 2.7, steel)]
    e = bpy.data.objects.new(name + '_der', None); e.instance_type = 'COLLECTION'; e.instance_collection = derrick_col()
    sc.collection.objects.link(e); e.location = (0, 0, 2.7); parts.append(e)
    parts.append(lib.box(name + '_dog', 6, 14, -10.5, -4, 2.7, 6.0, white, bevel=0.05))            # doghouse
    parts.append(lib.box(name + '_eng', -14, -5, 5, 10.5, 2.7, 5.2, lib.pbr('rig_yel', 'rusty_painted_metal', 0.3, paint=(0.8, 0.6, 0.08)), bevel=0.05))
    for i in range(14):                                                                              # pipe rack
        bpy.ops.mesh.primitive_cylinder_add(radius=0.17, depth=18, location=(-3 + 0.38 * (i % 7), -8 + 0.36 * (i // 7), 3.0 + 0.3 * (i // 7)), rotation=(0, math.pi / 2, 0))
        o = bpy.context.object; o.data.materials.append(steel); parts.append(o)
    for (x, y) in ((-15, -11), (15, -11), (15, 11), (-15, 11)):                                     # rails
        pass
    rail_m = lib.flat('rail', (0.85, 0.7, 0.05), 0.5)
    for (x0, x1, y0, y1) in ((-15.5, 15.5, -11.6, -11.5), (-15.5, 15.5, 11.5, 11.6)):
        parts.append(lib.box(name + '_rail', x0, x1, y0, y1, 3.6, 3.7, rail_m))
    bpy.ops.mesh.primitive_cylinder_add(radius=0.14, depth=24, location=(0, 0, 14.0))
    kelly = bpy.context.object; kelly.name = name + '_kelly'; kelly.data.materials.append(steel)
    bpy.ops.mesh.primitive_cylinder_add(radius=1.1, depth=0.5, location=(0, 0, 2.95), vertices=8)
    rt = bpy.context.object; rt.name = name + '_rotary'; rt.data.materials.append(red); parts.append(rt)
    for o in parts + [kelly]:
        mw = o.matrix_world.copy(); o.parent = base; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_world = mw
    base['kelly'] = kelly.name; base['rotary'] = rt.name
    return base


def tug():
    for o in bpy.context.selected_objects: o.select_set(False)
    bpy.ops.import_scene.gltf(filepath=f'{R}/dl/1bbadbe4ab0a.glb'); objs = list(bpy.context.selected_objects)
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    zmin = min(p.z for p in pts); L = max(max(p.y for p in pts) - min(p.y for p in pts), max(p.x for p in pts) - min(p.x for p in pts))
    root = bpy.data.objects.new('tug', None); sc.collection.objects.link(root)
    cx = (min(p.x for p in pts) + max(p.x for p in pts)) / 2; cy = (min(p.y for p in pts) + max(p.y for p in pts)) / 2
    inner = bpy.data.objects.new('tug_in', None); sc.collection.objects.link(inner); inner.parent = root
    for o in objs:
        if o.parent is None: o.parent = inner
    s = 24.0 / L; inner.scale = (s,) * 3; inner.location = Vector((-cx, -cy, -zmin)) * s
    root['draft'] = 2.2
    return root


# ------------------------------------------------------------------ spray / droplets
def spray_system(name, n=500, size=0.09, seed=1):
    """A point cloud mesh with an instanced droplet; positions written per frame."""
    me = bpy.data.meshes.new(name); me.from_pydata([(0, 0, -500)] * n, [], []); me.update()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.instance_type = 'VERTS'
    bpy.ops.mesh.primitive_ico_sphere_add(radius=size, subdivisions=2); d = bpy.context.object; d.name = name + '_drop'
    dm = bpy.data.materials.new(name + '_m'); dm.use_nodes = True; b = dm.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.9, 0.9, 0.86, 1); b.inputs['Roughness'].default_value = 0.25
    b.inputs['Transmission Weight'].default_value = 0.6; b.inputs['IOR'].default_value = 1.33
    d.data.materials.append(dm); d.parent = ob
    rnd = random.Random(seed)
    P = dict(ob=ob, me=me, n=n, parts=[])
    return P


def spray_emit(P, f0, origin, spread, vmin, vmax, up=(0.3, 1.0), count=200, seed=2, life=1.6):
    rnd = random.Random(seed)
    for i in range(count):
        o = Vector(origin) + Vector((rnd.uniform(-spread[0], spread[0]), rnd.uniform(-spread[1], spread[1]), rnd.uniform(0, spread[2])))
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.uniform(*up))).normalized()
        P['parts'].append((f0 + rnd.uniform(0, 4), o, d * rnd.uniform(vmin, vmax), life * rnd.uniform(0.6, 1.2)))


def spray_update(P, f):
    co = []
    for (f0, o, v, life) in P['parts'][:P['n']]:
        t = (f - f0) / FPS
        if t < 0 or t > life: co.append((0, 0, -500)); continue
        p = o + v * t + Vector((0, 0, -4.9 * t * t)); co.append(tuple(p))
    while len(co) < P['n']: co.append((0, 0, -500))
    P['me'].vertices.foreach_set('co', np.array(co, np.float32).ravel()); P['me'].update()


def mist(name, loc, size, dens=0.35, col=(0.9, 0.9, 0.88)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=loc); o = bpy.context.object; o.name = name; o.scale = size
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.remove(t.nodes['Principled BSDF'])
    v = t.nodes.new('ShaderNodeVolumePrincipled'); v.inputs['Color'].default_value = (*col, 1)
    nz = t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2; nz.inputs['Detail'].default_value = 4
    tc = t.nodes.new('ShaderNodeTexCoord'); t.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    gr = t.nodes.new('ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'; t.links.new(tc.outputs['Object'], gr.inputs['Vector'])
    mu = t.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; t.links.new(nz.outputs['Fac'], mu.inputs[0]); t.links.new(gr.outputs[0], mu.inputs[1])
    mu2 = t.nodes.new('ShaderNodeMath'); mu2.operation = 'MULTIPLY'; mu2.inputs[1].default_value = dens; t.links.new(mu.outputs[0], mu2.inputs[0])
    t.links.new(mu2.outputs[0], v.inputs['Density']); t.links.new(v.outputs[0], t.nodes['Material Output'].inputs['Volume'])
    o.data.materials.append(m); o['dens'] = mu2.name
    return o


def set_mist(o, d):
    o.active_material.node_tree.nodes[o['dens']].inputs[1].default_value = d


# ================================================================== SHOTS
QA = {}
if SHOT in ('hook', 'calm', 'form', 'down', 'pop'):
    daylight(rot=150, strength=1.05, sun_e=4.2, sun_rot=(50, 0, 140))
    shore(); tree_ring(260); ph_tree_ring(90)

if SHOT == 'hook':
    lake = Lake(); lake.s = 1.0
    b = barge('barge_h', paint=(0.3, 0.1, 0.05))
    b2 = barge('barge_h2', paint=(0.12, 0.22, 0.32), stencil=False)
    sp = spray_system('spray', n=1000, size=0.06)
    ms = mist('mist', (0, 0, -30), (16, 16, 18), 0.03)

    # barge on the far funnel slope, sliding down and tipping in; second barge further round
    def path(f, r0, r1, th0, spd):
        u = f / (NF - 1); r = lerp(r0, r1, u ** 1.4)
        return r, th0 + spd * u

    def upd(f):
        tsec = 3.0 + f / FPS; lake.update(tsec)
        r, th = path(f, 62, 12, 0.35, 1.1)
        x, y = r * math.cos(th), r * math.sin(th)
        u = f / (NF - 1)
        place_on(lake, b, x, y, th + math.pi / 2 + 0.35 + 0.5 * sm((u - 0.5) / 0.5), draft=1.4, extra_tilt=0.12 + 0.35 * sm(u),
                 sink=14 * sm((u - 0.55) / 0.45) ** 1.5)
        r2, th2 = path(f, 120, 100, -1.6, 0.45)
        place_on(lake, b2, r2 * math.cos(th2), r2 * math.sin(th2), th2 + math.pi / 2 + 0.2, draft=1.6)
        spray_update(sp, f)
        set_mist(ms, 0.03 + 0.01 * math.sin(f * 0.1))
    UPD.append(upd)
    for k in range(6):
        f0 = k * 15
        r, th = path(f0 + 5, 62, 12, 0.35, 1.1)
        spray_emit(sp, f0, (r * math.cos(th) * 0.9, r * math.sin(th) * 0.9, -14), (7, 7, 1), 3, 8, count=130, seed=10 + k)
    spray_emit(sp, 0, (0, 0, -24), (5, 5, 4), 6, 13, count=200, seed=40, life=2.2)
    cam_path([(0, Vector((-62, -14, 24))), (89, Vector((-50, -8, 20)))],
             [(0, Vector((22, 18, -20))), (89, Vector((14, 22, -26)))], lens=22)
    SHAKE += [(0, 0.10), (40, 0.08)]
    cam.data.dof.use_dof = False

elif SHOT == 'calm':
    lake = Lake(); lake.s = 0.0
    rig = drill_rig(); rig.location = (0, 0, -1.2)
    kelly = bpy.data.objects[rig['kelly']]; rot_ = bpy.data.objects[rig['rotary']]
    tg = tug(); bs = [barge('bc1', paint=(0.55, 0.17, 0.06)), barge('bc2', paint=(0.12, 0.22, 0.32), stencil=False), barge('bc3', paint=(0.4, 0.38, 0.33), stencil=False)]
    lay = [(-38, -44, 0.9), (-30, -62, 0.95), (55, -70, 1.6)]

    def upd(f):
        lake.update(f / FPS)
        kelly.rotation_euler[2] = f * 0.9; rot_.rotation_euler[2] = f * 0.9
        for bb, (x, y, yw) in zip(bs, lay): place_on(lake, bb, x, y, yw, 1.6)
        place_on(lake, tg, 34 - f * 0.12, -38, 2.8, 2.2, L=22, Wd=8)
    UPD.append(upd)
    for i, (x, y) in enumerate([(-120, -230), (-95, -245), (40, -250)]): pass
    cam_path([(0, Vector((-62, -112, 7.5))), (59, Vector((-55, -98, 7.0)))],
             [(0, Vector((-6, 0, 15))), (59, Vector((-4, 0, 15)))], lens=26)

elif SHOT in ('form', 'down'):
    lake = Lake(); rig = drill_rig(); tg = tug()
    bs = [barge('bd%d' % i, paint=[(0.55, 0.17, 0.06), (0.12, 0.22, 0.32), (0.4, 0.38, 0.33)][i % 3], stencil=(i == 0)) for i in range(6)]
    rnd = random.Random(3); B0 = [(rnd.uniform(40, 120), rnd.uniform(0, 6.28)) for _ in bs]

    def upd(f):
        if SHOT == 'form':
            u = f / (NF - 1); lake.s = 0.15 + 0.55 * sm(u); tsec = f / FPS
        else:
            u = f / (NF - 1); lake.s = 1.0; tsec = 6 + f / FPS
        lake.update(tsec)
        # rig: in 'form' it sits near the centre; in 'down' it slides in and tips over
        if SHOT == 'form':
            place_on(lake, rig, 18, 6, 0.3, draft=1.2)
        else:
            r = lerp(30, 2, sm(u * 1.1)); th = 0.4 + 2.4 * u
            place_on(lake, rig, r * math.cos(th), r * math.sin(th), th, draft=1.2, extra_tilt=-1.2 * sm((u - 0.15) / 0.8), sink=30 * sm((u - 0.45) / 0.55) ** 1.5)
        for i, (bb, (r0, th0)) in enumerate(zip(bs, B0)):
            k = u if SHOT == 'down' else 0.0
            r = max(4.0, r0 * (1 - 0.75 * k) - (25 * u if SHOT == 'down' else 3 * u))
            th = th0 + (1.5 if SHOT == 'down' else 0.3) * u * (60 / r0)
            sink = 25 * sm((40 - r) / 30) if SHOT == 'down' else 0.0
            place_on(lake, bb, r * math.cos(th), r * math.sin(th), th + math.pi / 2, 1.6, extra_tilt=-0.15 * sm((60 - r) / 40), sink=sink)
        place_on(lake, tg, 150 - 10 * u, -120, 2.0, 2.2)
    UPD.append(upd)
    if SHOT == 'form':
        cam_path([(0, Vector((-40, -230, 150))), (26, Vector((-34, -215, 140)))], [(0, Vector((5, -5, -8))), (26, Vector((5, -5, -10)))], lens=28)
    else:
        cam_path([(0, Vector((-150, -110, 120))), (83, Vector((-120, -95, 95)))], [(0, Vector((0, 0, -10))), (83, Vector((0, 0, -14)))], lens=30)

elif SHOT == 'pop':
    lake = Lake(); lake.s = 0.0
    b = barge('barge_p', paint=(0.3, 0.1, 0.05))
    b3 = barge('barge_p2', paint=(0.4, 0.38, 0.33), stencil=False)
    sp = spray_system('spray', n=1400, size=0.12)
    ms = mist('mist', (0, 0, 2), (30, 14, 8), 0.0)
    BX, BY = 0.0, 0.0
    F_UP, F_DOWN = 40, 72
    lake.rings = [(BX, BY, F_UP / FPS, 1.4), (BX, BY, F_DOWN / FPS, 1.8)]

    def upd(f):
        lake.update(f / FPS)
        # barge: rises bow-first from deep (f0-22 below), breaches up to 60 deg, falls flat at F_DOWN, bobs
        if f < F_UP:
            z = -14 + 13 * (f / F_UP) ** 1.6; pitch = 1.15
        elif f < F_DOWN:
            u = (f - F_UP) / (F_DOWN - F_UP)
            z = -1 + 9.0 * math.sin(math.pi * u * 0.92) - 1.5 * u; pitch = 1.15 * (1 - sm(u * 1.05)) ** 1.2
        else:
            u = (f - F_DOWN) / FPS; z = -1.6 + 0.8 * math.exp(-1.6 * u) * math.cos(6.0 * u); pitch = 0.06 * math.exp(-1.5 * u) * math.sin(5 * u)
        m = Matrix.Translation((BX, BY, z)) @ Matrix.Rotation(-0.35, 4, 'Z') @ Matrix.Rotation(pitch, 4, 'Y')
        b.matrix_world = m
        place_on(lake, b3, 70, 160, 0.9, 1.6)
        spray_update(sp, f)
        set_mist(ms, 0.12 * math.exp(-((f - F_UP) / 18) ** 2) * (f >= F_UP) + 0.16 * math.exp(-((f - F_DOWN - 6) / 22) ** 2) * (f >= F_DOWN - 2))
    UPD.append(upd)
    spray_emit(sp, F_UP - 1, (BX, BY, 0), (14, 4, 0.5), 5, 13, count=500, seed=3, life=2.2)
    spray_emit(sp, F_DOWN - 1, (BX, BY, 0), (28, 7, 0.5), 6, 16, up=(0.2, 0.9), count=900, seed=4, life=2.4)
    cam_path([(0, Vector((-20, -62, 3.6))), (125, Vector((-17, -52, 3.3)))], [(0, Vector((0, 0, 4))), (125, Vector((0, 0, 2.5)))], lens=28)
    SHAKE += [(F_DOWN, 0.12)]

elif SHOT == 'mine':
    # room-and-pillar salt mine: rooms ~20 m high, 26 m wide, grey-white rock salt with cutter marks, floodlights
    lib.world('kloofendal_48d_partly_cloudy_puresky_2k.hdr', 0.0)

    def salt_mat(name, base=(0.72, 0.7, 0.67), dark=(0.42, 0.41, 0.4), sc_=0.35):
        m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N = t.nodes; L = t.links; b = N['Principled BSDF']
        tc = N.new('ShaderNodeTexCoord')
        wv = N.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'; wv.inputs['Scale'].default_value = sc_
        wv.inputs['Distortion'].default_value = 14; wv.inputs['Detail'].default_value = 8; wv.inputs['Detail Scale'].default_value = 1.5
        L.new(tc.outputs['Object'], wv.inputs['Vector'])
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.6; nz.inputs['Detail'].default_value = 10; nz.inputs['Roughness'].default_value = 0.65
        L.new(tc.outputs['Object'], nz.inputs['Vector'])
        mx = N.new('ShaderNodeMix'); mx.data_type = 'FLOAT'; mx.inputs['Factor'].default_value = 0.78
        L.new(wv.outputs['Fac'], mx.inputs[2]); L.new(nz.outputs['Fac'], mx.inputs[3])
        ramp = N.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position = 0.3; ramp.color_ramp.elements[0].color = (*dark, 1)
        ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = (*base, 1)
        L.new(mx.outputs[0], ramp.inputs[0]); L.new(ramp.outputs[0], b.inputs['Base Color'])
        b.inputs['Roughness'].default_value = 0.55; b.inputs['Subsurface Weight'].default_value = 0.08
        # cutter marks: long arcs across the face
        wv2 = N.new('ShaderNodeTexWave'); wv2.wave_type = 'RINGS'; wv2.inputs['Scale'].default_value = 0.9; wv2.inputs['Distortion'].default_value = 1.5
        L.new(tc.outputs['Object'], wv2.inputs['Vector'])
        add = N.new('ShaderNodeMath'); add.operation = 'ADD'; L.new(nz.outputs['Fac'], add.inputs[0])
        mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 0.35; L.new(wv2.outputs['Fac'], mu.inputs[0]); L.new(mu.outputs[0], add.inputs[1])
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.35; bp.inputs['Distance'].default_value = 0.1
        L.new(add.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
        return m
    salt = salt_mat('salt'); saltf = salt_mat('saltf', (0.55, 0.53, 0.5), (0.33, 0.32, 0.31), 0.2)
    W_, H_ = 26.0, 20.0
    lib.box('floor', -140, 140, -140, 140, -1, 0, saltf)
    lib.box('roof', -140, 140, -140, 140, H_, H_ + 3, salt)
    for ix in range(-3, 4):
        for iy in range(-3, 4):
            cx, cy = ix * (W_ + 30) + 28, iy * (W_ + 30) + 8 + 28
            o = lib.box('pil', cx - 15, cx + 15, cy - 15, cy + 15, 0, H_, salt)
            s_ = o.modifiers.new('s', 'SUBSURF'); s_.subdivision_type = 'SIMPLE'; s_.levels = 4; s_.render_levels = 4
            d = o.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('pt', 'CLOUDS'); tx.noise_scale = 2.5; d.texture = tx; d.strength = 0.35
            bv = o.modifiers.new('b', 'BEVEL'); bv.width = 0.4; bv.segments = 2; o.modifiers.move(2, 0)
    for (x, y, z, e) in ((-12, -10, 17, 14000), (14, -6, 17, 12000), (0, 24, 17, 9000), (-22, 14, 15, 8000), (20, 22, 15, 8000)):
        l = bpy.data.objects.new('fl', bpy.data.lights.new('fl', 'POINT')); sc.collection.objects.link(l)
        l.location = (x, y, z); l.data.energy = e; l.data.shadow_soft_size = 1.5; l.data.color = (1.0, 0.93, 0.82)
    amb = bpy.data.objects.new('amb', bpy.data.lights.new('amb', 'AREA')); sc.collection.objects.link(amb)
    amb.location = (-10, -40, 12); amb.data.energy = 90000; amb.data.size = 40; amb.rotation_euler = (math.radians(-75), 0, math.radians(-15))
    # mining loader parked at the side (simple, dirty yellow)
    yl = lib.pbr('loader', 'rusty_painted_metal', 0.3, tint=(1.4, 1.1, 0.4))
    lib.box('ld1', 16, 25, -14, -10, 0.9, 3.0, yl, bevel=0.15); lib.box('ld2', 13, 16.2, -13.8, -10.2, 0.5, 1.8, yl, bevel=0.1)
    for (x, y) in ((17.5, -14.2), (23.5, -14.2), (17.5, -9.8), (23.5, -9.8)):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.95, depth=0.7, location=(x, y, 0.95), rotation=(math.pi / 2, 0, 0))
        bpy.context.object.data.materials.append(lib.flat('tyre', (0.03, 0.03, 0.03), 0.8))
    # drill string + tricone bit, comes through the roof at (0, 8)
    steel = lib.flat('bit', (0.35, 0.33, 0.3), 0.35, 1.0)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.19, depth=30, location=(0, 8, H_ + 15)); pipe = bpy.context.object; pipe.data.materials.append(steel)
    bpy.ops.mesh.primitive_cone_add(radius1=0.18, radius2=0.2, depth=0.5, location=(0, 8, H_ - 0.25), rotation=(math.pi, 0, 0)); bit = bpy.context.object
    bit.data.materials.append(steel); bit.parent = pipe; bit.matrix_parent_inverse = pipe.matrix_world.inverted()
    chunks = []
    rnd = random.Random(5)
    for i in range(50):
        bpy.ops.mesh.primitive_ico_sphere_add(radius=rnd.uniform(0.08, 0.5), subdivisions=1, location=(rnd.uniform(-1.8, 1.8), 8 + rnd.uniform(-1.8, 1.8), H_ - 0.2))
        c = bpy.context.object; c.data.materials.append(salt); c.scale = (1, rnd.uniform(0.6, 1.2), rnd.uniform(0.5, 1))
        chunks.append((c, c.location.copy(), Vector((rnd.gauss(0, 1.2), rnd.gauss(0, 1.2), rnd.uniform(-2, 0))), (rnd.uniform(-5, 5), rnd.uniform(-5, 5)), rnd.uniform(0, 12)))
    # torrent: 3 nested open cylinders, real size, origin at the roof, grow downward; muddy water + foam streaks moving down
    def jet_mat(name, foam_amt):
        """aerated torrent: streaky foam surface that turns transparent at grazing angles + white scattering volume inside"""
        m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N = t.nodes; L = t.links; b = N['Principled BSDF']
        b.inputs['Base Color'].default_value = (0.82, 0.8, 0.74, 1); b.inputs['Roughness'].default_value = 0.35
        b.inputs['Subsurface Weight'].default_value = 0.5; b.inputs['Subsurface Radius'].default_value = (0.4, 0.4, 0.35)
        tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 1.0, 0.18)
        fc = mp.inputs['Location'].driver_add('default_value', 2); fc.driver.expression = 'frame/%d*2.4' % FPS
        L.new(tc.outputs['Object'], mp.inputs[0])
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.4; nz.inputs['Detail'].default_value = 10; nz.inputs['Roughness'].default_value = 0.7
        L.new(mp.outputs[0], nz.inputs['Vector'])
        lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.55
        mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value = 0.35; mr.inputs[2].default_value = 0.6; L.new(nz.outputs['Fac'], mr.inputs[0])
        inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; L.new(lw.outputs['Facing'], inv.inputs[1])
        mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.use_clamp = True; L.new(mr.outputs[0], mu.inputs[0]); L.new(inv.outputs[0], mu.inputs[1])
        mu2 = N.new('ShaderNodeMath'); mu2.operation = 'MULTIPLY'; mu2.use_clamp = True; mu2.inputs[1].default_value = 1.6 + 0.6 * foam_amt; L.new(mu.outputs[0], mu2.inputs[0])
        tr = N.new('ShaderNodeBsdfTransparent')
        mx = N.new('ShaderNodeMixShader'); L.new(mu2.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(b.outputs[0], mx.inputs[2])
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.8; L.new(nz.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
        L.new(mx.outputs[0], N['Material Output'].inputs['Surface'])
        vol = N.new('ShaderNodeVolumePrincipled'); vol.inputs['Color'].default_value = (0.9, 0.9, 0.86, 1)
        nv = N.new('ShaderNodeTexNoise'); nv.inputs['Scale'].default_value = 1.8; nv.inputs['Detail'].default_value = 4; L.new(mp.outputs[0], nv.inputs['Vector'])
        dv = N.new('ShaderNodeMath'); dv.operation = 'MULTIPLY'; dv.inputs[1].default_value = 0.6 * foam_amt; L.new(nv.outputs['Fac'], dv.inputs[0])
        L.new(dv.outputs[0], vol.inputs['Density']); L.new(vol.outputs[0], N['Material Output'].inputs['Volume'])
        return m
    jets = []
    for k, (rad, fa) in enumerate(((1.0, 0.4), (1.3, 0.8), (1.6, 1.0))):
        bpy.ops.mesh.primitive_cylinder_add(radius=rad, depth=H_, vertices=64, end_fill_type='NOTHING', location=(0, 8, H_ / 2))
        j = bpy.context.object; j.name = 'jet%d' % k
        for v in j.data.vertices: v.co.z -= H_ / 2           # origin at the roof
        j.location = (0, 8, H_)
        sw = j.modifiers.new('sub', 'SUBSURF'); sw.subdivision_type = 'SIMPLE'; sw.levels = 3; sw.render_levels = 3
        dj = j.modifiers.new('d', 'DISPLACE'); txj = bpy.data.textures.new('jt%d' % k, 'CLOUDS'); txj.noise_scale = 0.9 + 0.3 * k; dj.texture = txj
        dj.strength = 0.45 + 0.25 * k; dj.texture_coords = 'OBJECT'
        jco = bpy.data.objects.new('jco%d' % k, None); sc.collection.objects.link(jco); dj.texture_coords_object = jco
        j.data.materials.append(jet_mat('jetm%d' % k, fa)); jets.append((j, jco, rad))
        for p in j.data.polygons: p.use_smooth = True
    flood = Lake('flood', nr=90, nt=160, r1=130, c=(0, 0)); flood.s = 0.0; flood.calm = 0.15
    sp = spray_system('spray', n=1700, size=0.07)
    ms = mist('mist', (0, 8, 2), (16, 16, 7), 0.0)
    ms2 = mist('mist2', (0, 8, H_ - 2), (8, 8, 4), 0.0)
    F_BIT, F_JET = 22, 45

    def upd(f):
        t = f / FPS
        pipe.location.z = H_ + 15 + 1.5 - 3.5 * sm(f / F_BIT) - 1.0 * sm((f - F_BIT) / 12)
        pipe.rotation_euler[2] = f * 0.8
        for (c, p0, v, (wa, wb), dl) in chunks:
            tt = max(0.0, (f - F_BIT - dl) / FPS)
            c.location = p0 + v * tt + Vector((0, 0, -4.9 * tt * tt))
            if c.location.z < 0.25: c.location.z = 0.25
            c.rotation_euler = (wa * tt, wb * tt, 0)
        for k, (j, jco, rad) in enumerate(jets):
            if f < F_JET + k * 2:
                j.hide_render = True; continue
            j.hide_render = False
            u = sm((f - F_JET - 2 * k) / 30); s_ = 0.12 + 0.88 * u
            reach = min(1.0, (f - F_JET - 2 * k) / 7.0)
            j.scale = (s_, s_, max(0.01, reach)); jco.location = (0.3 * k, 0, t * 14.0)
        lvl = 0.04 + 1.0 * sm((f - F_JET - 8) / 70)
        flood.ob.location = (0, 8, lvl if f > F_JET + 5 else -5)
        rf = min(1.0, (2.0 + 6.5 * max(0.0, t - (F_JET + 6) / FPS)) / 130.0); flood.ob.scale = (rf, rf, 1)
        flood.rings = [(0, 0, (F_JET + 6) / FPS, 0.9 / max(rf, 0.05) * 0.05 + 0.4), (0, 0, (F_JET + 26) / FPS, 0.5)]
        flood.update(t)
        set_mist(ms, 0.0 if f < F_JET else 0.22 * sm((f - F_JET) / 15)); set_mist(ms2, 0.0 if f < F_JET else 0.3 * sm((f - F_JET) / 10))
        spray_update(sp, f)
    UPD.append(upd)
    for k in range(8):
        spray_emit(sp, F_JET + 6 + k * 9, (0, 8, 0.6), (3, 3, 0.4), 4, 11, count=160, seed=70 + k, life=1.4)
    for k in range(6):
        spray_emit(sp, F_JET + 2 + k * 12, (0, 8, H_ - 1.5), (2.5, 2.5, 1), 2, 6, up=(-1.0, -0.2), count=60, seed=90 + k, life=2.0)
    cam_path([(0, Vector((-5, -30, 2.0))), (117, Vector((-4, -24, 2.6)))], [(0, Vector((0, 8, 15))), (40, Vector((0, 8, 13))), (117, Vector((0, 8, 7)))], lens=22)
    SHAKE += [(F_BIT, 0.05), (F_JET, 0.08)]

elif SHOT == 'lift':
    import people
    lib.world('kloofendal_48d_partly_cloudy_puresky_2k.hdr', 0.0)
    rockm = lib.pbr('shaft', 'rock_wall_08', scale=0.25, tint=(1.1, 1.05, 1.0))
    wood = lib.pbr('sets', 'dark_planks', scale=0.4, tint=(1.1, 1.0, 0.9))
    S = 2.6
    for sgn in (-1, 1):
        lib.box('wx', sgn * S - 0.3 * (sgn < 0), sgn * S + 0.3 * (sgn > 0), -S - 0.3, S + 0.3, -40, 200, rockm)
        lib.box('wy', -S - 0.3, S + 0.3, sgn * S - 0.3 * (sgn < 0), sgn * S + 0.3 * (sgn > 0), -40, 200, rockm)
    for z in range(-20, 200, 3):
        for sgn in (-1, 1):
            lib.box('set', -S, S, sgn * S - 0.25 * (sgn > 0), sgn * S + 0.25 * (sgn < 0), z, z + 0.3, wood)
            lib.box('guide', sgn * (S - 0.25) - 0.12, sgn * (S - 0.25) + 0.12, -0.15, 0.15, -40, 200, wood)
    # daylight at the top of the shaft
    sky = lib.box('sky', -S, S, -S, S, 120, 121, None)
    em = bpy.data.materials.new('day'); em.use_nodes = True; em.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1, 0.98, 0.95, 1)
    em.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 25; sky.data.materials.append(em)
    top = bpy.data.objects.new('top', bpy.data.lights.new('top', 'AREA')); sc.collection.objects.link(top); top.location = (0, 0, 118); top.data.energy = 4.0e5; top.data.size = 5; top.rotation_euler = (math.pi, 0, 0)
    # the cage: steel frame + mesh floor, miners standing inside, cap lamps on
    cage = bpy.data.objects.new('cage', None); sc.collection.objects.link(cage)
    steel = lib.pbr('cagest', 'metal_plate', scale=0.4, paint=(0.45, 0.45, 0.42))
    cp = []
    for k in range(-2, 3): cp.append(lib.box('beam', -2.0, 2.0, k * 0.95 - 0.05, k * 0.95 + 0.05, -0.2, 0, steel))
    for k in range(32):
        x = -1.95 + k * 0.126; cp.append(lib.box('grb', x - 0.015, x + 0.015, -2.0, 2.0, -0.05, 0, steel))
    grate = lib.box('grate', -1.95, 1.95, -1.95, 1.95, -0.13, 0.01, None)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cp.append(lib.box('post', sx * 2.0 - 0.06, sx * 2.0 + 0.06, sy * 2.0 - 0.06, sy * 2.0 + 0.06, 0, 2.6, steel))
    for z in (1.0, 2.6):
        for sgn in (-1, 1):
            cp.append(lib.box('bar', -2, 2, sgn * 2 - 0.04, sgn * 2 + 0.04, z - 0.05, z + 0.05, steel))
            cp.append(lib.box('bar', sgn * 2 - 0.04, sgn * 2 + 0.04, -2, 2, z - 0.05, z + 0.05, steel))
    cp.append(lib.box('roofc', -2, 2, -2, 2, 2.6, 2.7, steel))
    lamp = bpy.data.objects.new('cl', bpy.data.lights.new('cl', 'POINT')); sc.collection.objects.link(lamp); lamp.location = (0, 0, 2.4); lamp.data.energy = 300; cp.append(lamp)
    for o in cp: o.parent = cage
    grate.hide_render = True
    miners = []
    for i, (k, x, y, yw) in enumerate((('hw1', -1.0, -0.9, 0.4), ('hw2', 0.9, -1.0, 2.6), ('hw1', -0.8, 1.0, -0.8), ('hw2', 1.0, 0.8, 3.6), ('hw1', 0.1, 0.0, 1.5))):
        rig_, ms_ = people.make(k, name='m%d' % i)
        rig_.parent = cage; rig_.location = (x, y, 0); rig_.rotation_euler[2] = yw; miners.append(rig_)
        lp = bpy.data.objects.new('cap', bpy.data.lights.new('cap', 'SPOT')); sc.collection.objects.link(lp); lp.data.energy = 60; lp.data.spot_size = 0.6
        lp.parent = cage; lp.location = (x, y, 1.85); lp.rotation_euler = (math.radians(80), 0, yw - math.pi / 2)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'POINT')); sc.collection.objects.link(fill); fill.data.energy = 6000

    def upd(f):
        z = -2 + 0.42 * f + 0.004 * f * f
        cage.location = (0, 0, z); fill.location = (0, 0, z - 4)
        if os.environ.get('DBG'): print('CAGE', f, tuple(cage.matrix_world.translation), len(cage.children), [tuple(round(v, 2) for v in c.matrix_world.translation) for c in cage.children[:3]], flush=True)
    UPD.append(upd)
    cam_path([(0, Vector((-1.7, -1.9, -6.5))), (48, Vector((-1.7, -1.9, 9)))], [(0, Vector((0.4, 0.5, 20))), (48, Vector((0.4, 0.5, 45)))], lens=16)

# ================================================================== render
STILL = os.environ.get('STILL')


def frames(s):
    if ',' in s: return [int(x) for x in s.split(',')]
    a, _, b = s.partition('-'); return list(range(int(a), int(b or a) + 1))


os.makedirs(OUT, exist_ok=True)
for f in frames(FR):
    p = f'{OUT}/f_{f:04d}.jpg'
    if os.path.exists(p): continue
    sc.frame_set(f)
    for fn in UPD: fn(f)
    bpy.context.view_layer.update()
    sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    print('FRAME', f, flush=True)
