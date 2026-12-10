"""Kentucky Bend hook: a red pickup leaves Kentucky Bend southbound on the real road (TIGER route over USGS aerial),
crosses into Tennessee.  blender -b --python comp/scene.py -- [render OUTDIR PCT SAMPLES F0 F1]"""
import bpy, json, math, os, random, sys
from mathutils import Vector, Matrix, Euler
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PH = os.path.join(R, '..', '..', '.toolchain', 'ph')
FONT = os.path.join(R, '..', '..', '.toolchain', 'fonts', 'Oswald.ttf')
random.seed(7)
FPS = 24; NF = 120
LINE_Y = 0.0                                     # KY/TN line: Census TIGER state boundary crosses the road at (0, 0)
SHOT = [(1, 26, 'c1'), (27, 54, 'c2'), (55, 84, 'c3'), (85, 120, 'c4')]
V = 17.0 / FPS                                   # 17 m/s (38 mph) in m per frame

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NF
sc.render.engine = 'CYCLES'; sc.cycles.samples = 32; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.cycles.max_bounces = 5; sc.cycles.transparent_max_bounces = 12
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
sc.render.image_settings.file_format = 'PNG'

# ------------------------------------------------------------------ helpers
def img(path, non_color=False):
    i = bpy.data.images.load(path, check_existing=True)
    if non_color: i.colorspace_settings.name = 'Non-Color'
    return i

def pbr_tex(name, d, scale):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / scale,) * 3
    nt.links.new(tc.outputs['Object'], mp.inputs[0])
    def t(f, nc=False):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = img(f'{d}/{f}', nc); nt.links.new(mp.outputs[0], n.inputs[0]); return n
    nt.links.new(t('Diffuse.jpg').outputs[0], b.inputs['Base Color'])
    nt.links.new(t('Rough.jpg', True).outputs[0], b.inputs['Roughness'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t('nor_gl.jpg', True).outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
    return m, nt, b, mp

def gltf(name):
    bpy.ops.import_scene.gltf(filepath=f'{PH}/models/{name}/{name}.gltf'); objs = list(bpy.context.selected_objects)
    col = bpy.data.collections.new(name); sc.collection.children.link(col)
    for o in objs:
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o)
    bpy.context.view_layer.layer_collection.children[name].exclude = True
    for o in objs:                                   # foliage alpha maps
        for s in getattr(o, 'material_slots', []):
            m = s.material
            if not m or not m.use_nodes: continue
            a = f'{PH}/models/{name}/textures/alpha_1k.png'
            if os.path.exists(a) and 'grass' in name:
                nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
                if not m.get('alphafix'):
                    m['alphafix'] = 1
                    an = nt.nodes.new('ShaderNodeTexImage'); an.image = img(a, True)
                    src = next(n for n in nt.nodes if n.type == 'TEX_IMAGE' and n is not an)
                    if src.inputs[0].links: nt.links.new(src.inputs[0].links[0].from_socket, an.inputs[0])
                    nt.links.new(an.outputs[0], b.inputs['Alpha'])
    return col

def leafy(col):
    for o in col.objects:
        for sl in getattr(o, 'material_slots', []):
            m = sl.material
            if not m or not m.use_nodes or m.get('leafy'): continue
            nt = m.node_tree; b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if not b or not b.outputs[0].links: continue
            out_ = b.outputs[0].links[0].to_socket
            tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.35
            if b.inputs['Base Color'].links: nt.links.new(b.inputs['Base Color'].links[0].from_socket, tr.inputs['Color'])
            nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
            if b.inputs['Alpha'].links:            # keep the cut-out
                tp = nt.nodes.new('ShaderNodeBsdfTransparent'); m2 = nt.nodes.new('ShaderNodeMixShader')
                nt.links.new(b.inputs['Alpha'].links[0].from_socket, m2.inputs[0]); nt.links.new(tp.outputs[0], m2.inputs[1]); nt.links.new(mx.outputs[0], m2.inputs[2]); nt.links.new(m2.outputs[0], out_)
            else: nt.links.new(mx.outputs[0], out_)
            m['leafy'] = 1

def inst(col, loc, rot, s):
    o = bpy.data.objects.new('i_' + col.name, None); o.instance_type = 'COLLECTION'; o.instance_collection = col
    sc.collection.objects.link(o); o.location = loc; o.rotation_euler[2] = rot; o.scale = (s, s, s); return o

# ------------------------------------------------------------------ world + sun (late-afternoon, sun in the south-west)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; wn = w.node_tree
env = wn.nodes.new('ShaderNodeTexEnvironment'); env.image = img(f'{PH}/hdri/kloofendal_48d_partly_cloudy_puresky_2k.hdr')
wm = wn.nodes.new('ShaderNodeMapping'); wt = wn.nodes.new('ShaderNodeTexCoord'); wn.links.new(wt.outputs['Generated'], wm.inputs[0]); wn.links.new(wm.outputs[0], env.inputs[0])
wm.inputs['Rotation'].default_value[2] = math.radians(120)
wn.links.new(env.outputs[0], wn.nodes['Background'].inputs[0]); wn.nodes['Background'].inputs[1].default_value = 0.9
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 4.2; sun.data.color = (1.0, 0.9, 0.78); sun.data.angle = math.radians(1.2)
sun.rotation_euler = Euler((math.radians(62), 0, math.radians(-128)))      # ~28 deg elevation from the SW

# ------------------------------------------------------------------ route
G = json.load(open(f'{R}/work/route.json')); P = [Vector((x, y, 0)) for x, y in G['pts']]
CUM = [0.0]
for a, b in zip(P, P[1:]): CUM.append(CUM[-1] + (b - a).length)
def at(s):
    s = max(0.0, min(CUM[-1] - 1e-3, s))
    lo, hi = 0, len(CUM) - 1
    while hi - lo > 1:
        m = (lo + hi) // 2
        if CUM[m] <= s: lo = m
        else: hi = m
    u = (s - CUM[lo]) / (CUM[hi] - CUM[lo]); p = P[lo].lerp(P[hi], u); t = (P[hi] - P[lo]).normalized(); return p, t
def right(t): return Vector((t.y, -t.x, 0))
S_LINE = min(range(len(P)), key=lambda i: abs(P[i].y - LINE_Y) + (0 if abs(P[i].x) < 80 else 1e3)); S_LINE = CUM[S_LINE]
print('S_LINE', S_LINE, 'route length', CUM[-1])

# ------------------------------------------------------------------ ground: real aerial (1 m/px) + close-range detail
H = 1500.0
bpy.ops.mesh.primitive_plane_add(size=2 * H, location=(0, 0, 0)); ground = bpy.context.object; ground.name = 'ground'
gm = bpy.data.materials.new('ground'); gm.use_nodes = True; nt = gm.node_tree; b = nt.nodes['Principled BSDF']
tc = nt.nodes.new('ShaderNodeTexCoord')
ai = nt.nodes.new('ShaderNodeTexImage'); ai.image = img(f'{R}/work/aerial.jpg'); ai.extension = 'EXTEND'
nt.links.new(tc.outputs['UV'], ai.inputs[0])
# close range: real soil photo texture (PBR); far: the aerial. Blend by distance from the camera so the drone climb reveals the real map
SOILD = f'{PH}/tex/farm_soil'
def tiled(f, sc_m, nc=False):
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / sc_m,) * 3; nt.links.new(tc.outputs['Object'], mp.inputs[0])
    n = nt.nodes.new('ShaderNodeTexImage'); n.image = img(f, nc); nt.links.new(mp.outputs[0], n.inputs[0]); return n
soil = tiled(f'{SOILD}/Diffuse.jpg', 2.6); soilr = tiled(f'{SOILD}/Rough.jpg', 2.6, True); soiln = tiled(f'{SOILD}/nor_gl.jpg', 2.6, True)
big = nt.nodes.new('ShaderNodeTexNoise'); big.inputs['Scale'].default_value = 0.05; big.inputs['Detail'].default_value = 4; nt.links.new(tc.outputs['Object'], big.inputs[0])
var = nt.nodes.new('ShaderNodeMix'); var.data_type = 'RGBA'; var.blend_type = 'MULTIPLY'; var.inputs['Factor'].default_value = 0.5
nt.links.new(soil.outputs[0], var.inputs[6]); nt.links.new(big.outputs['Fac'], var.inputs[7])
cd = nt.nodes.new('ShaderNodeCameraData')
fade = nt.nodes.new('ShaderNodeMapRange'); fade.inputs[1].default_value = 70.0; fade.inputs[2].default_value = 260.0; nt.links.new(cd.outputs['View Distance'], fade.inputs[0])
mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; nt.links.new(fade.outputs[0], mix.inputs['Factor']); nt.links.new(var.outputs[2], mix.inputs[6]); nt.links.new(ai.outputs[0], mix.inputs[7])
geo = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], geo.inputs[0])
rot = nt.nodes.new('ShaderNodeVectorRotate'); rot.rotation_type = 'Z_AXIS'; rot.inputs['Angle'].default_value = math.radians(-38); nt.links.new(tc.outputs['Object'], rot.inputs[0])
inky = nt.nodes.new('ShaderNodeMath'); inky.operation = 'GREATER_THAN'; inky.inputs[1].default_value = LINE_Y; nt.links.new(geo.outputs['Y'], inky.inputs[0])
vsel = nt.nodes.new('ShaderNodeMix'); vsel.data_type = 'VECTOR'; nt.links.new(inky.outputs[0], vsel.inputs['Factor']); nt.links.new(rot.outputs[0], vsel.inputs[4]); nt.links.new(tc.outputs['Object'], vsel.inputs[5])
wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'X'; wv.inputs['Scale'].default_value = 2 * math.pi / (20 * 0.76)
wv.inputs['Distortion'].default_value = 0.6; wv.inputs['Detail'].default_value = 3; nt.links.new(vsel.outputs[1], wv.inputs['Vector'])
wvs = nt.nodes.new('ShaderNodeMath'); wvs.operation = 'DIVIDE'; wvs.inputs[1].default_value = 1.0
# Wave texture uses scale on coords: bands every 1/scale units along X -> 0.76 m rows
rowc = nt.nodes.new('ShaderNodeMapRange'); rowc.inputs[1].default_value = 0.12; rowc.inputs[2].default_value = 0.62; nt.links.new(wv.outputs['Fac'], rowc.inputs[0])
brk = nt.nodes.new('ShaderNodeTexNoise'); brk.inputs['Scale'].default_value = 1.6; brk.inputs['Detail'].default_value = 6; nt.links.new(tc.outputs['Object'], brk.inputs[0])
cov = nt.nodes.new('ShaderNodeMath'); cov.operation = 'MULTIPLY'; nt.links.new(rowc.outputs[0], cov.inputs[0]); nt.links.new(brk.outputs['Fac'], cov.inputs[1])
cov2 = nt.nodes.new('ShaderNodeMapRange'); cov2.inputs[1].default_value = 0.14; cov2.inputs[2].default_value = 0.5; nt.links.new(cov.outputs[0], cov2.inputs[0])
lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
topv = nt.nodes.new('ShaderNodeMapRange'); topv.inputs[1].default_value = 0.55; topv.inputs[2].default_value = 0.25; nt.links.new(lw.outputs['Facing'], topv.inputs[0])
cov3 = nt.nodes.new('ShaderNodeMath'); cov3.operation = 'MULTIPLY'; nt.links.new(cov2.outputs[0], cov3.inputs[0]); nt.links.new(topv.outputs[0], cov3.inputs[1])
leaf = nt.nodes.new('ShaderNodeMix'); leaf.data_type = 'RGBA'; leaf.inputs[6].default_value = (0.05, 0.085, 0.022, 1); leaf.inputs[7].default_value = (0.12, 0.16, 0.05, 1); nt.links.new(brk.outputs['Fac'], leaf.inputs['Factor'])
crop = nt.nodes.new('ShaderNodeMix'); crop.data_type = 'RGBA'; nt.links.new(cov3.outputs[0], crop.inputs['Factor']); nt.links.new(var.outputs[2], crop.inputs[6]); nt.links.new(leaf.outputs[2], crop.inputs[7])
nt.links.new(crop.outputs[2], mix.inputs[6])
nt.links.new(mix.outputs[2], b.inputs['Base Color'])
nt.links.new(soilr.outputs[0], b.inputs['Roughness'])
nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(soiln.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
ground.data.materials.append(gm)

# ------------------------------------------------------------------ road strip (+ shoulders) following the route
ASP, an_, ab, amp = pbr_tex('asphalt', f'{PH}/tex/asphalt_02', 5.5)
# paint: TN-22 (south of the line) has a yellow centre line and white edge lines; Kentucky Bend Rd is plain
attr = an_.nodes.new('ShaderNodeAttribute'); attr.attribute_name = 'paint'
paint_mix = an_.nodes.new('ShaderNodeMix'); paint_mix.data_type = 'RGBA'
src = ab.inputs['Base Color'].links[0].from_socket; an_.links.new(src, paint_mix.inputs[6])
pc = an_.nodes.new('ShaderNodeAttribute'); pc.attribute_name = 'pcol'; an_.links.new(pc.outputs['Color'], paint_mix.inputs[7])
an_.links.new(attr.outputs['Fac'], paint_mix.inputs['Factor']); an_.links.new(paint_mix.outputs[2], ab.inputs['Base Color'])
verts, faces, paint, pcol = [], [], [], []
SPAN = [CUM.index(c) for c in CUM if abs(at(c)[0].x) < 700 and abs(at(c)[0].y) < 700]
i0, i1 = SPAN[0], SPAN[-1]
X_ACROSS = [-1.0, -0.86, -0.84, -0.06, -0.04, 0.04, 0.06, 0.84, 0.86, 1.0]   # fractions of half-width
for i in range(i0, i1 + 1):
    p, t = at(CUM[i]); r = right(t); tn = CUM[i] > S_LINE + 2
    hw = 3.2 if tn else 2.7
    for f in X_ACROSS:
        verts.append(p + r * (f * hw) + Vector((0, 0, 0.035)))
n = len(X_ACROSS)
for j in range(i1 - i0):
    for c in range(n - 1): faces.append((j * n + c, j * n + c + 1, (j + 1) * n + c + 1, (j + 1) * n + c))
me = bpy.data.meshes.new('road'); me.from_pydata(verts, [], faces); road = bpy.data.objects.new('road', me); sc.collection.objects.link(road)
fa = me.attributes.new('paint', 'FLOAT', 'FACE'); ca = me.attributes.new('pcol', 'FLOAT_COLOR', 'FACE')
for j in range(i1 - i0):
    s_ = CUM[i0 + j]; tn = s_ > S_LINE + 2
    for c in range(n - 1):
        fi = j * (n - 1) + c; v = 0.0; col = (0.85, 0.85, 0.8, 1)
        if tn and c in (1, 7): v = 0.92                                         # white edge lines
        if tn and c in (3, 5): v = 0.9; col = (0.85, 0.62, 0.08, 1)              # double yellow centre
        fa.data[fi].value = v; ca.data[fi].color = col
me.materials.append(ASP)
uv = me.uv_layers.new()
# soft shoulder: gravel/grass skirt
sv, sf = [], []
for i in range(i0, i1 + 1):
    p, t = at(CUM[i]); r = right(t); hw = 3.2 if CUM[i] > S_LINE + 2 else 2.7
    for f in (-hw - 0.9, -hw - 0.05, hw + 0.05, hw + 0.9):
        sv.append(p + r * f + Vector((0, 0, 0.008 if abs(f) > hw + 0.5 else 0.03)))
for j in range(i1 - i0):
    for c in (0, 2): sf.append((j * 4 + c, j * 4 + c + 1, (j + 1) * 4 + c + 1, (j + 1) * 4 + c))
sm = bpy.data.meshes.new('shoulder'); sm.from_pydata(sv, [], sf); sh = bpy.data.objects.new('shoulder', sm); sc.collection.objects.link(sh)
GRV, *_ = pbr_tex('gravel', f'{PH}/tex/gravel', 1.5); sm.materials.append(GRV)

# ------------------------------------------------------------------ vegetation: trees where the aerial shows trees, grass on the verges
TREES = [gltf(n) for n in ('island_tree_01', 'island_tree_02', 'island_tree_03')]
GRASS = gltf('grass_medium_01'); GRASS2 = gltf('grass_medium_02')
for _c in TREES + [GRASS, GRASS2]: leafy(_c)
TJ = json.load(open(f'{R}/work/trees.json'))
_pS, _tS = at(S_LINE + 6); _cam2 = _pS - _tS * 10.0 + right(_tS) * 4.5
for x, y, rot, s_, k in TJ:
    if (Vector((x, y, 0)) - _cam2).length < 16: continue
    inst(TREES[k], (x, y, 0), rot, s_)
print('trees', len(TJ))
def scatter(name, pts, col, smin, smax, zs=1.0):
    me_ = bpy.data.meshes.new(name); me_.from_pydata(pts, [], []); ob = bpy.data.objects.new(name, me_); sc.collection.objects.link(ob)
    ng_ = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng_.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); ng_.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N_ = ng_.nodes; L_ = ng_.links; gi = N_.new('NodeGroupInput'); go = N_.new('NodeGroupOutput')
    ci = N_.new('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = col; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    io = N_.new('GeometryNodeInstanceOnPoints'); io.inputs['Pick Instance'].default_value = True
    ri = N_.new('FunctionNodeRandomValue'); ri.data_type = 'INT'; ri.inputs['Min'].default_value = 0; ri.inputs['Max'].default_value = 40
    rr = N_.new('FunctionNodeRandomValue'); rr.data_type = 'FLOAT_VECTOR'; rr.inputs[0].default_value = (-0.08, -0.08, 0); rr.inputs[1].default_value = (0.08, 0.08, 6.283)
    rs = N_.new('FunctionNodeRandomValue'); rs.data_type = 'FLOAT'; rs.inputs[2].default_value = smin; rs.inputs[3].default_value = smax
    sxyz = N_.new('ShaderNodeCombineXYZ'); L_.new(rs.outputs[1], sxyz.inputs[0]); L_.new(rs.outputs[1], sxyz.inputs[1])
    mz = N_.new('ShaderNodeMath'); mz.operation = 'MULTIPLY'; mz.inputs[1].default_value = zs; L_.new(rs.outputs[1], mz.inputs[0]); L_.new(mz.outputs[0], sxyz.inputs[2])
    L_.new(gi.outputs[0], io.inputs['Points']); L_.new(ci.outputs[0], io.inputs['Instance']); L_.new(ri.outputs[2], io.inputs['Instance Index'])
    L_.new(rr.outputs[0], io.inputs['Rotation']); L_.new(sxyz.outputs[0], io.inputs['Scale']); L_.new(io.outputs[0], go.inputs[0])
    md = ob.modifiers.new(name, 'NODES'); md.node_group = ng_; return ob
verge, crop = [], []
for i in range(i0, i1 + 1):
    s_ = CUM[i]
    if not (S_LINE - 320 < s_ < S_LINE + 140): continue
    p, t = at(s_); r = right(t); hw = 3.2 if s_ > S_LINE + 2 else 2.7
    for side in (-1, 1):
        for k in range(70):           # dense ditch grass from the gravel edge out to ~6 m
            off = hw + 0.55 + random.random() ** 1.3 * 5.4
            crop_ok = True
            verge.append(tuple(p + t * random.uniform(-1, 1) + r * side * off))
        # corn rows parallel to the road, 0.76 m apart, plants every 0.3 m, out to 40 m
        for row in range(48):
            off = hw + 6.6 + row * 0.76
            for k in range(7):
                q = p + t * (-1 + (k + random.uniform(-0.3, 0.3)) * 0.3) + r * side * (off + random.uniform(-0.05, 0.05))
                if (q - Vector((-22.0, 40.0, 0))).length < 26: continue          # farmhouse yard just north of the line
                crop.append(tuple(q))
print('verge', len(verge), 'crop', len(crop))
def subcol(name, objs):
    c = bpy.data.collections.new(name)
    for o in objs: c.objects.link(o)
    return c
VSRC = subcol('verge_src', [o for o in GRASS.objects if o.type == 'MESH' and 'tiny' not in o.name])
CSRC = subcol('crop_src', [o for o in GRASS2.objects if o.name[-1] in 'cde'])
scatter('verge', verge, VSRC, 1.7, 2.8, 1.1)
scatter('crop', crop, CSRC, 2.4, 3.1, 1.25)

# ------------------------------------------------------------------ state-line signs (generic green guide signs)
def sign(text1, text2, s_, side, face_back=False):
    p, t = at(s_); r = right(t); base = p + r * side * 5.0
    root = bpy.data.objects.new('sign', None); sc.collection.objects.link(root); root.location = base
    ang = math.atan2(t.y, t.x); root.rotation_euler[2] = ang + (-math.pi / 2 if not face_back else math.pi / 2)
    green = bpy.data.materials.new('signgreen'); green.use_nodes = True; gb = green.node_tree.nodes['Principled BSDF']
    gb.inputs['Base Color'].default_value = (0.0, 0.16, 0.07, 1); gb.inputs['Roughness'].default_value = 0.35; gb.inputs['Coat Weight'].default_value = 0.3
    white = bpy.data.materials.new('signwhite'); white.use_nodes = True; wb = white.node_tree.nodes['Principled BSDF']
    wb.inputs['Base Color'].default_value = (0.92, 0.92, 0.9, 1); wb.inputs['Roughness'].default_value = 0.3
    galv = bpy.data.materials.new('galv'); galv.use_nodes = True; vb = galv.node_tree.nodes['Principled BSDF']
    vb.inputs['Base Color'].default_value = (0.55, 0.56, 0.57, 1); vb.inputs['Metallic'].default_value = 1; vb.inputs['Roughness'].default_value = 0.45
    W, Hs, Z0 = 2.1, 1.2, 1.55
    bpy.ops.mesh.primitive_cube_add(size=1); pn = bpy.context.object; pn.scale = (W, 0.03, Hs); pn.location = (0, 0, Z0 + Hs / 2); pn.data.materials.append(green); pn.parent = root
    bpy.ops.object.transform_apply(scale=True)
    bv = pn.modifiers.new('b', 'BEVEL'); bv.width = 0.03; bv.segments = 3
    for x in (-0.55, 0.55):
        bpy.ops.mesh.primitive_cube_add(size=1); po = bpy.context.object; po.scale = (0.065, 0.065, Z0 + Hs - 0.05); po.location = (x, 0.05, (Z0 + Hs - 0.05) / 2 - 0.3)
        po.data.materials.append(galv); po.parent = root
    # white border
    for (sx, sz, x, z) in ((W - 0.12, 0.035, 0, Z0 + Hs - 0.06), (W - 0.12, 0.035, 0, Z0 + 0.06), (0.035, Hs - 0.12, -W / 2 + 0.06, Z0 + Hs / 2), (0.035, Hs - 0.12, W / 2 - 0.06, Z0 + Hs / 2)):
        bpy.ops.mesh.primitive_cube_add(size=1); bo = bpy.context.object; bo.scale = (sx, 0.01, sz); bo.location = (x, -0.02, z); bo.data.materials.append(white); bo.parent = root
    for txt, size, z in ((text1, 0.42, Z0 + 0.62), (text2, 0.24, Z0 + 0.22)):
        cu = bpy.data.curves.new('t', 'FONT'); cu.body = txt; cu.font = bpy.data.fonts.load(FONT, check_existing=True); cu.size = size; cu.align_x = 'CENTER'; cu.extrude = 0.004
        to = bpy.data.objects.new('txt', cu); sc.collection.objects.link(to); to.data.materials.append(white)
        to.location = (0, -0.022, z); to.rotation_euler[0] = math.pi / 2; to.parent = root
    return root, base
SIGN_S = S_LINE + 6
sign_obj, SIGN_P = sign('TENNESSEE', 'STATE LINE', SIGN_S, +1)
sign('KENTUCKY', 'STATE LINE', S_LINE - 6, -1, face_back=True)

# ------------------------------------------------------------------ truck
with bpy.data.libraries.load(f'{R}/work/truck.blend') as (src_, dst):
    dst.objects = [n for n in src_.objects]
for o in dst.objects:
    if o: sc.collection.objects.link(o)
TR = bpy.data.objects['truck']; BODY = bpy.data.objects['truck_body']
WH = {g: bpy.data.objects['truck_' + g] for g in ('FL', 'FR', 'RL', 'RR')}
WHL0 = {g: o.location.copy() for g, o in WH.items()}
for o in WH.values(): o.rotation_mode = 'XYZ'; o.cycles.motion_steps = 3 if hasattr(o.cycles, 'motion_steps') else 1
WB = WHL0['FL'].y - WHL0['RL'].y; RW = 0.429; LANE = 1.45

def truck_s(f):
    """arc-length of the rear axle per frame; shots are separate takes of the same drive"""
    if f <= 26: return S_LINE - 250 + V * (f - 1)
    if f <= 54: return SIGN_S - 12.0 + V * (f - 41)          # passes the camera ~f41, the sign ~f55
    return S_LINE - WB / 2 + V * (f - 70)                     # body crosses the line at f70

def pose(f):
    s = truck_s(f); pr, tr = at(s); pf, tf = at(s + WB)
    pr = pr + right(tr) * LANE; pf = pf + right(tf) * LANE
    fwd = (pf - pr).normalized(); mid = (pr + pf) / 2
    yaw = math.atan2(fwd.y, fwd.x) - math.pi / 2
    steer = math.atan2(fwd.x * tf.y - fwd.y * tf.x, fwd.dot(tf))
    _, ta = at(s + WB / 2 - 3); _, tb = at(s + WB / 2 + 3); kap = (math.atan2(tb.y, tb.x) - math.atan2(ta.y, ta.x)) / 6.0
    return mid, yaw, steer, s, kap
for f in range(1, NF + 1):
    mid, yaw, steer, s, kap = pose(f); t = f / FPS
    TR.location = mid; TR.rotation_euler = (0, 0, yaw); TR.keyframe_insert('location', frame=f); TR.keyframe_insert('rotation_euler', frame=f)
    # body on its springs: road texture bumps + roll into the curve (v^2 * kappa)
    bob = 0.006 * math.sin(t * 2 * math.pi * 1.7 + 0.4) + 0.003 * math.sin(t * 2 * math.pi * 4.3) + 0.002 * math.sin(t * 2 * math.pi * 7.1 + 1)
    roll = -0.025 * (17.0 ** 2) * kap * 0.02 + 0.0025 * math.sin(t * 2 * math.pi * 1.1)
    pitch = 0.003 * math.sin(t * 2 * math.pi * 1.3 + 2)
    BODY.location = (0, 0, bob); BODY.rotation_euler = (pitch, roll, 0)
    BODY.keyframe_insert('location', frame=f); BODY.keyframe_insert('rotation_euler', frame=f)
    for g, o in WH.items():
        o.location = WHL0[g] + Vector((0, 0, 0.002 * math.sin(t * 2 * math.pi * 6 + hash(g) % 7)))
        o.rotation_euler = (-s / RW, 0, steer if g[0] == 'F' else 0.0)
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
for ob in [TR, BODY] + list(WH.values()):
    for fc in ob.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
# wheel spin: avoid euler wrap jumps (keys are continuous already since -s/RW is monotonic per shot)

# ------------------------------------------------------------------ cameras
def cam(name, lens):
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name)); sc.collection.objects.link(c); c.data.lens = lens; c.data.sensor_fit = 'VERTICAL'; c.data.sensor_height = 24
    c.data.clip_start = 0.05; c.data.clip_end = 5000; return c
def look(c, p, tgt, roll=0.0):
    c.location = p; q = (tgt - p).to_track_quat('-Z', 'Y'); c.rotation_euler = (q @ Matrix.Rotation(roll, 4, 'Z').to_quaternion()).to_euler() if roll else q.to_euler()
def key(c, f): c.keyframe_insert('location', frame=f); c.keyframe_insert('rotation_euler', frame=f)
def tw(ob, f):                                       # truck-world transform at frame f (from baked pose)
    mid, yaw, steer, s, kap = pose(f); return Matrix.Translation(mid) @ Matrix.Rotation(yaw, 4, 'Z')
def shake(f, a):
    return Vector((a * math.sin(f * 0.83) * math.sin(f * 0.31 + 1), a * math.sin(f * 0.57 + 2), a * 0.6 * math.sin(f * 1.13)))

# c1: camera rig beside the front-right wheel, low, the verge whipping past
c1 = cam('c1', 18); c1.data.dof.use_dof = True; c1.data.dof.aperture_fstop = 2.8
for f in range(1, 27):
    M = tw(TR, f); u = (f - 1) / 25
    p = M @ Vector((3.1, 4.7 - 0.8 * u, 0.42)); tgt = M @ Vector((0.5, 0.9 - 0.3 * u, 0.72))
    look(c1, p + shake(f, 0.012), tgt); key(c1, f)
    c1.data.dof.focus_distance = (tgt - p).length; c1.data.dof.keyframe_insert('focus_distance', frame=f)

# c2: low static camera beside the TENNESSEE sign, looking up the road at the oncoming truck
c2 = cam('c2', 18); c2.data.dof.use_dof = True; c2.data.dof.aperture_fstop = 4.0
pS, tS = at(SIGN_S); rS = right(tS)
P2 = pS - tS * 10.0 + rS * 4.5 + Vector((0, 0, 0.75))
for f in range(27, 55):
    u = (f - 27) / 27
    tgt = pS + tS * 30 + rS * (-1.2 - 0.6 * u) + Vector((0, 0, 1.9))
    look(c2, P2 + shake(f, 0.004), tgt); key(c2, f)
    mid = pose(f)[0]; c2.data.dof.focus_distance = max(4.0, min(40, (mid - P2).length)); c2.data.dof.keyframe_insert('focus_distance', frame=f)

# c3/c4: top-down drone following the truck south across the line, then climbing away
c3 = cam('c3', 24)
for f in range(55, 121):
    mid = pose(f)[0]; _, td = at(truck_s(f) + 2)
    if f <= 84:
        alt = 38.0; lead = 3.0
    else:
        u = (f - 84) / 36; alt = 38.0 * math.exp(1.15 * u ** 1.5); lead = 3.0
    p = mid + td * lead + Vector((0, 0, alt))
    c3.location = p
    yawc = math.atan2(td.y, td.x) + math.pi / 2                 # truck moves "down" the frame
    if f > 84:
        w_ = min(1.0, (f - 84) / 18.0); w_ = w_ * w_ * (3 - 2 * w_); yawc = yawc * (1 - w_)
    c3.rotation_euler = (0, 0, yawc); key(c3, f)
for c in (c1, c2, c3):
    for fc in c.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
for a, b, name in SHOT:
    m = sc.timeline_markers.new(name, frame=a); m.camera = bpy.data.objects[{'c4': 'c3'}.get(name, name)]
sc.camera = c1

bpy.ops.wm.save_as_mainfile(filepath=f'{R}/work/hook.blend')
print('saved')
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if argv and argv[0] == 'render':
    out, pct, spp = argv[1], int(argv[2]), int(argv[3]); frames = [int(x) for x in argv[4].split(',')]
    sc.render.resolution_percentage = pct; sc.cycles.samples = spp
    for f in frames:
        sc.frame_set(f); sc.render.filepath = os.path.join(out, f'k_{f:04d}.png'); bpy.ops.render.render(write_still=True)
