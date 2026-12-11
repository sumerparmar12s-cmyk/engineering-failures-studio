"""Procedural molasses wave (no fluid bake): a swept profile with an overhanging, rolling nose.
The street runs along +Y; the front travels toward -Y. front_path(frame) -> y of the front line (set per shot).
Rolling: surface detail moves ALONG the profile (over the crest and down the face), so the front tumbles forward
instead of sliding like a rigid shape. Debris (barrels, crates, planks) ride on the surface."""
import bpy, math, random
import numpy as np
from mathutils import Vector, noise

FPS = 30.0
front_path = lambda f: 30.0
HALF = 7.35            # half width covered (to the building faces)
HS = 1.35              # height scale (crest ~ 3.3 m)

# profile (d = metres behind the front line, z = height); toe film ahead, overhanging lip, crest, long body
CTRL = [(-2.8, 0.0), (-1.9, 0.05), (-1.3, 0.2), (-0.85, 0.5), (-0.7, 0.9), (-0.85, 1.35), (-1.25, 1.85),
        (-1.2, 2.2), (-0.6, 2.55), (0.1, 2.75), (1.2, 2.9), (2.8, 3.05), (5.0, 2.9), (8.0, 2.7), (14.0, 2.5), (25.0, 2.35), (45.0, 2.25), (80.0, 2.2)]


def _catmull(P, n=40):
    out = []
    P = [P[0]] + P + [P[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = (np.array(P[j]) for j in (i - 1, i, i + 1, i + 2))
        for k in range(n):
            t = k / n; t2 = t * t; t3 = t2 * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(np.array(P[-2])); return np.array(out)


def _profile(nr=110):
    fine = _catmull(CTRL, 60)
    seg = np.linalg.norm(np.diff(fine, axis=0), axis=1); L = np.concatenate([[0], np.cumsum(seg)])
    u = (np.linspace(0, 1, nr) ** 1.9) * L[-1]                       # dense at the toe / nose, sparse far back
    d = np.interp(u, L, fine[:, 0]); z = np.interp(u, L, fine[:, 1])
    T = np.gradient(np.stack([d, z], 1), axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    N = np.stack([-T[:, 1], T[:, 0]], 1)                              # outward (front / up)
    return d, z, N, u


def material():
    m = bpy.data.materials.new('molasses'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    b.inputs['IOR'].default_value = 1.49
    uv = t.nodes.new('ShaderNodeUVMap')
    # streaks stretched along the flow + fine bubbles
    mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (3.0, 0.5, 1.0); t.links.new(uv.outputs[0], mp.inputs[0])
    nz = t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 6; t.links.new(mp.outputs[0], nz.inputs[0])
    vo = t.nodes.new('ShaderNodeTexVoronoi'); vo.feature = 'SMOOTH_F1'; vo.inputs['Scale'].default_value = 22.0; t.links.new(uv.outputs[0], vo.inputs[0])
    mx = t.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY_ADD'; mx.inputs[1].default_value = 0.25
    t.links.new(vo.outputs['Distance'], mx.inputs[0]); t.links.new(nz.outputs['Fac'], mx.inputs[2])
    bp = t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.2; bp.inputs['Distance'].default_value = 0.02
    t.links.new(mx.outputs[0], bp.inputs['Height']); t.links.new(bp.outputs[0], b.inputs['Normal'])
    # colour: near-black mahogany face-on, warmer brown at grazing angles (thin edges)
    lw = t.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
    cr = t.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.009, 0.0035, 0.0012, 1); cr.color_ramp.elements[1].color = (0.06, 0.022, 0.006, 1)
    t.links.new(lw.outputs['Facing'], cr.inputs[0]); t.links.new(cr.outputs[0], b.inputs['Base Color'])
    rr = t.nodes.new('ShaderNodeMapRange'); rr.inputs[3].default_value = 0.07; rr.inputs[4].default_value = 0.22
    t.links.new(nz.outputs['Fac'], rr.inputs[0]); t.links.new(rr.outputs[0], b.inputs['Roughness'])
    b.inputs['Specular Tint'].default_value = (1.0, 0.85, 0.7, 1)
    return m


_BARREL = None


def parcel():
    """brown-paper parcel tied with string (0.32 x 0.22 x 0.12 m); held in the palm, then dropped (ballistic, bounce, settle)"""
    import lib
    from mathutils import Matrix
    paper = lib.flat('paper', (0.42, 0.3, 0.18), rough=0.8); twine = lib.flat('twine', (0.6, 0.55, 0.45), rough=0.9)
    o = lib.box('parcel', -0.11, 0.11, -0.16, 0.16, -0.06, 0.06, paper, bevel=0.008)
    for a, b, c, d in ((-0.112, 0.112, -0.006, 0.006), (-0.006, 0.006, -0.162, 0.162)):
        s = lib.box('twine', a, b, c, d, -0.062, 0.062, twine); s.parent = o
    o.rotation_mode = 'XYZ'
    st = dict(o=o, hist=[], off=Matrix.Translation((0.0, 0.10, 0.03)) @ Matrix.Rotation(math.radians(90), 4, 'X'))
    def fall(k):
        h = st['hist']; p1 = h[-1].translation; p0 = h[-2].translation; v = (p1 - p0) * FPS
        t = k / FPS; g = 9.81; z0 = p1.z - 0.06; tl = (v.z + math.sqrt(v.z ** 2 + 2 * g * z0)) / g     # time to land
        e = h[-1].to_euler()
        if t < tl:
            o.location = (p1.x + v.x * t, p1.y + v.y * t, p1.z + v.z * t - 0.5 * g * t * t)
            o.rotation_euler = (e.x + 6.0 * t, e.y + 2.0 * t, e.z)
        else:
            tt = t - tl; slide = min(tt, 0.25)
            x = p1.x + v.x * tl + v.x * 0.3 * (slide - slide * slide / 0.5); y = p1.y + v.y * tl + v.y * 0.3 * (slide - slide * slide / 0.5)
            hop = max(0.0, 0.05 * math.sin(math.pi * min(tt / 0.18, 1.0)))
            o.location = (x, y, 0.06 + hop)
            o.rotation_euler = (0.0, 0.0, e.z + 0.4)
    st['fall'] = fall
    return st


def wooden_barrel():
    """1919 wooden barrel: bulged staves (planks texture) + 4 dark iron hoops, ~0.9 m tall, radius 0.3; returns an instance"""
    global _BARREL
    if _BARREL is None:
        import bmesh
        me = bpy.data.meshes.new('barrel'); bm = bmesh.new(); n, rings = 28, 13; H = 0.9
        rows = []
        for j in range(rings):
            v = j / (rings - 1); z = v * H - H / 2; r = 0.26 + 0.05 * math.sin(math.pi * v)
            rows.append([bm.verts.new((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z)) for i in range(n)])
        for j in range(rings - 1):
            for i in range(n): bm.faces.new((rows[j][i], rows[j][(i + 1) % n], rows[j + 1][(i + 1) % n], rows[j + 1][i]))
        bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
        bm.to_mesh(me); bm.free()
        for p in me.polygons: p.use_smooth = True
        me.materials.append(bpy.data.materials.get('planks') or bpy.data.materials.new('pl'))
        _BARREL = bpy.data.objects.new('barrel_src', me); bpy.context.scene.collection.objects.link(_BARREL)
        iron = bpy.data.materials.get('iron')
        for zz in (-0.36, -0.2, 0.2, 0.36):
            r = 0.26 + 0.05 * math.sin(math.pi * (zz / H + 0.5)) + 0.006
            bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=r, depth=0.04, location=(0, 0, zz)); h = bpy.context.object
            if iron: h.data.materials.append(iron)
            h.parent = _BARREL
        _BARREL.hide_render = True; _BARREL.hide_viewport = True
        for c in _BARREL.children: c.hide_render = True; c.hide_viewport = True
        col = bpy.data.collections.new('barrel_col'); bpy.context.scene.collection.children.link(col)
        for o in [_BARREL] + list(_BARREL.children):
            for c in list(o.users_collection): c.objects.unlink(o)
            col.objects.link(o); o.hide_render = False; o.hide_viewport = False
        bpy.context.view_layer.layer_collection.children['barrel_col'].exclude = True
    e = bpy.data.objects.new('barrel', None); e.instance_type = 'COLLECTION'; e.instance_collection = bpy.data.collections['barrel_col']
    bpy.context.scene.collection.objects.link(e); return e


class Wave:
    def __init__(self, mat, nx=150, nr=110, debris=True):
        self.nx, self.nr = nx, nr
        self.d, self.z, self.N, self.s = _profile(nr)
        self.xs = np.linspace(-HALF, HALF, nx)
        me = bpy.data.meshes.new('wave'); verts = [(0, 0, 0)] * (nx * nr)
        faces = [(j * nr + i, j * nr + i + 1, (j + 1) * nr + i + 1, (j + 1) * nr + i) for j in range(nx - 1) for i in range(nr - 1)]
        me.from_pydata(verts, [], faces); me.materials.append(mat); me.uv_layers.new(name='UVMap')
        for p in me.polygons: p.use_smooth = True
        self.o = bpy.data.objects.new('wave', me); bpy.context.scene.collection.objects.link(self.o)
        sd = self.o.modifiers.new('sub', 'SUBSURF'); sd.levels = 1; sd.render_levels = 2
        # loop index of each face corner -> vertex index (for UV writes)
        self.lv = np.zeros(len(me.loops), dtype=np.int32); me.loops.foreach_get('vertex_index', self.lv)
        self.items = []
        self._debris(items=debris)
        self.update(0)

    def _debris(self, items=True):
        import lib
        random.seed(11)
        PL = bpy.data.materials.get('planks')
        def plank():
            bpy.ops.mesh.primitive_cube_add(size=1); p = bpy.context.object; p.name = 'plank'; p.scale = (0.24, random.uniform(1.8, 3.2), 0.05)
            bpy.ops.object.transform_apply(scale=True)
            if PL: p.data.materials.append(PL)
            return p
        def barrel():
            return wooden_barrel()
        if items:
            # riding on top (seen from high angles)
            for k in range(6):
                e = barrel() if k % 2 == 0 else lib.gltf_inst('wooden_crate_01', (0, 0, 0), 0, 1.0)
                self.items.append(dict(o=e, kind='top', x=random.uniform(-5.5, 5.5), d=random.uniform(1.0, 9.0), sink=0.35, ph=random.uniform(0, 6.28), w=random.uniform(-1, 1)))
            for k in range(5):
                self.items.append(dict(o=plank(), kind='top', x=random.uniform(-6, 6), d=random.uniform(0.6, 12.0), sink=0.02, ph=random.uniform(0, 6.28), w=random.uniform(-1, 1)))
            # tumbling down the face of the wave
            for k, x in enumerate((-4.2, -1.0, 2.6, 5.4)):
                o = lib.gltf_inst('wooden_crate_01', (0, 0, 0), 0, 0.9) if k % 2 == 0 else plank()
                self.items.append(dict(o=o, kind='face', x=x, h=random.uniform(1.2, 2.3), ph=random.uniform(0, 6.28), spin=random.uniform(2.0, 3.5)))
            # barrels shoved ahead of the toe, rolling on their sides
            for k, x in enumerate((-3.0, 0.8, 4.1)):
                self.items.append(dict(o=barrel(), kind='toe', x=x, d=-2.2 - 0.3 * k, ph=random.uniform(0, 6.28)))
        for it in self.items: it['o'].rotation_mode = 'XYZ'
        # heavy blobs thrown off the crest (ballistic, front-relative), recycled
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0); blob = bpy.context.object; blob.data.materials.append(bpy.data.materials['molasses'])
        for pp in blob.data.polygons: pp.use_smooth = True
        blob.hide_render = True; blob.hide_viewport = True
        self.strands = []
        me = bpy.data.meshes.new('strand'); import bmesh
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=10, radius1=0.035, radius2=0.012, depth=1.0)
        bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, -0.5)); bm.to_mesh(me); bm.free()
        for pp in me.polygons: pp.use_smooth = True
        me.materials.append(bpy.data.materials['molasses'])
        for k in range(16):
            o = bpy.data.objects.new('strand', me); bpy.context.scene.collection.objects.link(o)
            self.strands.append(dict(o=o, x=random.uniform(-6.8, 6.8), L=random.uniform(0.5, 1.2), ph=random.uniform(0, 6.28), T=random.uniform(0.6, 1.0)))
        self.blobs = []
        for k in range(18):
            o = bpy.data.objects.new('blob', blob.data); bpy.context.scene.collection.objects.link(o); o.rotation_mode = 'QUATERNION'
            self.blobs.append(dict(o=o, x=random.uniform(-6.5, 6.5), r=random.uniform(0.05, 0.13), T=random.uniform(0.45, 0.7), ph=random.uniform(0, 1),
                                   vd=random.uniform(-2.2, -1.0), vz=random.uniform(0.4, 1.2), vx=random.uniform(-0.3, 0.3)))

    def pickup(self, o, rest_z=0.0, spin=1.0):
        """an object lying in the street (its current location) is shoved and swallowed when the toe reaches it"""
        o.rotation_mode = 'XYZ'
        self.items.append(dict(o=o, kind='pick', x=o.location.x, y0=o.location.y, z0=o.location.z, r0=tuple(o.rotation_euler), spin=spin, tc=None))

    def surf_z(self, d):
        top = self.d > -0.2
        return float(np.interp(d, self.d[top], self.z[top])) * HS

    def update(self, frame):
        t = frame / FPS; F = front_path(frame); nx, nr = self.nx, self.nr
        X = np.repeat(self.xs, nr); D = np.tile(self.d, nx); Z = np.tile(self.z, nx) * HS
        Nd = np.tile(self.N[:, 0], nx); Nz = np.tile(self.N[:, 1], nx); S = np.tile(self.s, nx)
        ax = np.abs(X) / HALF
        wall = np.clip((ax - 0.75) / 0.25, 0, 1); wall = wall * wall * (3 - 2 * wall)
        lobe = np.array([noise.noise(Vector((x * 0.16, t * 0.12, 3.0))) for x in self.xs])
        fing = np.array([noise.noise(Vector((x * 0.75, t * 0.4, 9.0))) for x in self.xs])
        hx = np.array([noise.noise(Vector((x * 0.2, t * 0.25, 5.0))) for x in self.xs])
        toe = np.clip((-D - 0.6) / 1.5, 0, 1)                               # 0 on the face, 1 at the tip of the toe film
        lag = 2.2 * ax ** 4 + 1.3 * np.repeat(lobe, nr) + 1.8 * toe * np.repeat(fing, nr)
        Z = Z * (1 + 0.3 * wall) * (1 + 0.22 * np.repeat(hx, nr))
        roll = S - 2.4 * t                                                  # detail rolls over the crest and down the face
        amp = 0.05 + 0.42 * np.exp(-np.clip(D, 0, None) / 4.0) * np.clip((Z - 0.08) / 0.6, 0, 1)
        n1 = np.array([noise.noise(Vector((x * 0.38, r * 0.4, t * 0.25))) for x, r in zip(X, roll)])
        n2 = np.array([noise.noise(Vector((x * 1.9 + 7, r * 1.9, t * 0.5))) for x, r in zip(X, roll)])
        off = amp * (n1 + 0.5 * n2)
        Y = F + lag + D - Nd * off
        Zf = np.maximum(Z + Nz * off, 0.012)
        co = np.stack([X, Y, Zf], 1).astype(np.float32).ravel()
        me = self.o.data; me.vertices.foreach_set('co', co)
        U = np.stack([X * 0.5, roll * 0.5], 1).astype(np.float32)
        me.uv_layers['UVMap'].data.foreach_set('uv', U[self.lv].ravel())
        me.update()
        lobe_at = lambda x: 2.2 * (abs(x) / HALF) ** 4 + 1.3 * float(np.interp(x, self.xs, lobe))
        for it in self.items:
            x = it['x']; base = F + lobe_at(x)
            if it['kind'] == 'top':
                dd = it['d'] + 0.25 * math.sin(t * 1.3 + it['ph'])
                it['o'].location = (x, base + dd, self.surf_z(dd) - it['sink'])
                it['o'].rotation_euler = (0.25 * math.sin(t * 1.7 + it['ph']), 0.3 * math.sin(t * 1.1 + it['ph'] * 2), it['ph'] + it['w'] * t * 0.8)
            elif it['kind'] == 'face':
                h = it['h'] + 0.25 * math.sin(t * 2.0 + it['ph'])
                it['o'].location = (x, base - 0.75, h)
                it['o'].rotation_euler = (it['ph'] - it['spin'] * t, 0.3 * math.sin(t + it['ph']), it['ph'])
            elif it['kind'] == 'pick':
                rel = it['y0'] - base                      # >0: still ahead of the front line
                if rel > -CTRL[0][0] - 0.2:                # not reached yet
                    it['o'].location = (x, it['y0'], it['z0']); it['o'].rotation_euler = it['r0']
                else:                                      # shoved: slides with the toe, then climbs into the face and tumbles
                    if it['tc'] is None: it['tc'] = t
                    a = t - it['tc']; up = min(1.0, a / 0.6)
                    dd = CTRL[0][0] + 0.2 + 1.9 * up        # from the toe tip back into the face
                    zf = float(np.interp(dd, [c[0] for c in CTRL[:5]], [c[1] for c in CTRL[:5]])) * HS
                    it['o'].location = (x, base + dd, max(it['z0'], zf + 0.02 - 0.12 * up))
                    r0 = it['r0']; it['o'].rotation_euler = (r0[0] - it['spin'] * 5 * a, r0[1] + 1.5 * a, r0[2])
            else:                                      # barrel rolling ahead of the toe (radius ~0.3 m)
                it['o'].location = (x, base + it['d'], 0.31)
                it['o'].rotation_mode = 'ZYX'
                it['o'].rotation_euler = (-(F / 0.31) + it['ph'], math.pi / 2, 0)
        for st in getattr(self, 'strands', []):
            x = st['x']; base = F + lobe_at(x); u = ((t / st['T']) + st['ph']) % 1.0
            L = st['L'] * (0.3 + 0.9 * u)                       # stretches, then snaps and starts again
            st['o'].location = (x, base + CTRL[6][0] * 0.95, CTRL[6][1] * HS * (1 + 0.22 * float(np.interp(x, self.xs, hx))) - 0.02)
            w = 1.0 - 0.45 * u
            st['o'].scale = (w, w, L)
        for b in self.blobs:
            u = ((t / b['T']) + b['ph']) % 1.0; tt = u * b['T']
            x = b['x'] + b['vx'] * tt; base = F + lobe_at(x)
            d = -0.4 + b['vd'] * tt; z = 2.75 * HS + b['vz'] * tt - 4.9 * tt * tt
            vis = z > 0.05
            b['o'].location = (x, base + d, max(z, -5) if vis else -5)
            v = Vector((b['vx'], b['vd'], b['vz'] - 9.8 * tt)); sp = v.length
            b['o'].rotation_quaternion = Vector((0, 0, 1)).rotation_difference(v.normalized())
            k = 1.4 + 0.25 * sp; r = b['r'] * (1 - 0.4 * u)
            b['o'].scale = (r / math.sqrt(k), r / math.sqrt(k), r * k)
