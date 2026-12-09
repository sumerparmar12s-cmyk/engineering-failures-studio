"""Pin-tumbler lock, X-ray style (self-made in Blender, Cycles). usage: blender -b --python lock3d.py -- still OUT.png [key_in 0..1] [turn_deg]
Units: cm. Plug axis = X, keyway opening at x = -1.7 (front face)."""
import bpy, math, sys, os
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY_IN = float(argv[2]) if len(argv) > 2 else 1.0
TURN = float(argv[3]) if len(argv) > 3 else 0.0
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 96; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.cycles.max_bounces = 8; sc.cycles.transparent_max_bounces = 16
# ---------- world: studio HDRI for reflections, clean sky-blue backdrop for the camera ----------
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(f'{R}/hdri/studio.hdr')
bgl = nt.nodes.new('ShaderNodeBackground'); bgl.inputs[1].default_value = 1.2; nt.links.new(env.outputs[0], bgl.inputs[0])
tc = nt.nodes.new('ShaderNodeTexCoord'); grad = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Window'], grad.inputs[0])
ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (0.28, 0.55, 0.92, 1); ramp.color_ramp.elements[1].color = (0.62, 0.82, 1.0, 1)
nt.links.new(grad.outputs[1], ramp.inputs[0])
bgc = nt.nodes.new('ShaderNodeBackground'); bgc.inputs[1].default_value = 1.0; nt.links.new(ramp.outputs[0], bgc.inputs[0])
lp = nt.nodes.new('ShaderNodeLightPath'); mix = nt.nodes.new('ShaderNodeMixShader'); out = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs[0]); nt.links.new(bgl.outputs[0], mix.inputs[1]); nt.links.new(bgc.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs[0])
bpy.ops.object.light_add(type='AREA', location=(-4, -6, 7)); L = bpy.context.object; L.data.energy = 900; L.data.size = 6; L.rotation_euler = (math.radians(50), 0, math.radians(-30))
bpy.ops.object.light_add(type='AREA', location=(6, 4, 3)); L2 = bpy.context.object; L2.data.energy = 400; L2.data.size = 4; L2.data.color = (0.75, 0.88, 1.0); L2.rotation_euler = (math.radians(70), 0, math.radians(125))
# ---------- materials ----------
def principled(name, col, metal=0.0, rough=0.4, emit=None, es=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if coat: b.inputs['Coat Weight'].default_value = coat
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = es
    return m
def xray(name, col, strength=2.2, alpha=0.08):
    """see-through shell: glowing fresnel rim + faint body, like an X-ray cutaway"""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    o = t.nodes.new('ShaderNodeOutputMaterial'); lw = t.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.35
    em = t.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (*col, 1); em.inputs[1].default_value = strength
    tr = t.nodes.new('ShaderNodeBsdfTransparent'); gl = t.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs[1].default_value = 0.08
    m1 = t.nodes.new('ShaderNodeMixShader'); m1.inputs[0].default_value = alpha; t.links.new(tr.outputs[0], m1.inputs[1]); t.links.new(gl.outputs[0], m1.inputs[2])
    m2 = t.nodes.new('ShaderNodeMixShader'); t.links.new(lw.outputs['Facing'], m2.inputs[0]); t.links.new(m1.outputs[0], m2.inputs[1]); t.links.new(em.outputs[0], m2.inputs[2])
    t.links.new(m2.outputs[0], o.inputs[0]); m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
    return m
BRASS = principled('brass', (0.85, 0.62, 0.28), 1.0, 0.22)
KEYPIN = principled('keypin', (0.95, 0.55, 0.18), 1.0, 0.25, emit=(1.0, 0.45, 0.1), es=0.6)
DRIVER = principled('driver', (0.82, 0.86, 0.92), 1.0, 0.18, emit=(0.3, 0.7, 1.0), es=0.35)
SPRING = principled('spring', (0.9, 0.9, 0.95), 1.0, 0.25)
KEYM = principled('keymetal', (0.86, 0.86, 0.84), 1.0, 0.16)
YEL = principled('yellow', (1.0, 0.85, 0.1), 0.0, 0.4, emit=(1.0, 0.8, 0.05), es=3.0)
SHELL = xray('shell', (1.0, 0.25, 0.75), 2.4, 0.12)
PLUGX = xray('plugx', (1.0, 0.7, 0.2), 1.6, 0.15)
def obj_fin(o, m, smooth=True, bevel=0.0):
    o.data.materials.append(m)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    if bevel: md = o.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = 3; md.limit_method = 'ANGLE'
    return o
def cyl(loc, r, d, m, rot=(0, 0, 0), v=48, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d, location=loc, rotation=rot); return obj_fin(bpy.context.object, m, True, bevel)
def box(loc, size, m, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object; o.scale = [s / 2 for s in size]; bpy.ops.object.transform_apply(scale=True); return obj_fin(o, m, bool(bevel), bevel)
# ---------- geometry ----------
PX = [-1.0, -0.5, 0.0, 0.5, 1.0]                 # pin positions along the plug
CUT = [0.20, -0.05, 0.28, 0.05, -0.10]           # key blade height under each pin (z of key-pin tip)
RP, SHEAR, TOP = 0.62, 0.62, 2.05                # plug radius, shear line z, chamber top
root = bpy.data.objects.new('root', None); sc.collection.objects.link(root)
plug_piv = bpy.data.objects.new('plug', None); sc.collection.objects.link(plug_piv); plug_piv.rotation_euler = (math.radians(TURN), 0, 0)
# housing shell (X-ray): body around plug + tower over the pins
h1 = cyl((0, 0, 0), 0.95, 3.4, SHELL, rot=(0, math.pi / 2, 0), v=64)
h2 = box((0, 0, 1.25), (2.9, 1.0, 1.7), SHELL, bevel=0.12)
# plug (brass, solid but see-through glow) with pin holes
plug = cyl((0, 0, 0), RP, 3.3, PLUGX, rot=(0, math.pi / 2, 0), v=64); plug.parent = plug_piv
face = cyl((-1.68, 0, 0), RP + 0.02, 0.06, BRASS, rot=(0, math.pi / 2, 0), v=64); face.parent = plug_piv
# shear line glow ring (where plug meets housing)
for x in (-1.6, 1.6):
    bpy.ops.mesh.primitive_torus_add(major_radius=RP + 0.01, minor_radius=0.012, location=(x, 0, 0), rotation=(0, math.pi / 2, 0)); obj_fin(bpy.context.object, YEL)
bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.014, depth=3.2, location=(0, -0.0, SHEAR), rotation=(0, math.pi / 2, 0)); obj_fin(bpy.context.object, YEL)
# key (blade profile extruded): heights follow CUT under each pin, ramps between
kin = (1 - KEY_IN) * 3.2
prof = [(-1.9, -0.35)]
xs = [-1.9, -1.45]
for px, h in zip(PX, CUT): prof += [(px - 0.18, h - 0.02), (px, h), (px + 0.18, h - 0.02)]
prof += [(1.45, -0.05), (1.6, -0.25), (1.6, -0.35)]
prof = [(-1.9, -0.35), (-1.9, 0.33)] + prof[1:]
me = bpy.data.meshes.new('blade'); vs = []; n = len(prof)
for y in (-0.07, 0.07): vs += [(x - kin, y, z) for x, z in prof]
faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
me.from_pydata(vs, [], faces); me.update(); blade = bpy.data.objects.new('blade', me); sc.collection.objects.link(blade); obj_fin(blade, KEYM, False, 0.02)
md = blade.modifiers.new('ws', 'WEIGHTED_NORMAL'); blade.parent = plug_piv
# key bow (head) outside the lock
bow = cyl((-2.75 - kin, 0, 0.0), 0.85, 0.16, KEYM, rot=(math.pi / 2, 0, 0), v=64, bevel=0.04); bow.parent = plug_piv
hole = cyl((-3.15 - kin, 0, 0.0), 0.2, 0.2, principled('hole', (0.2, 0.45, 0.85)), rot=(math.pi / 2, 0, 0), v=32); hole.parent = plug_piv
neck = box((-2.0 - kin, 0, 0.0), (0.4, 0.15, 0.7), KEYM, bevel=0.04); neck.parent = plug_piv
# pins + springs: key pin tip sits on the blade; a correct key puts every key-pin top exactly on the shear line
def blade_h(x):
    x = x + kin; best = -0.35
    for px, h in zip(PX, CUT):
        if abs(x - px) <= 0.18: best = max(best, h - 0.02 * abs(x - px) / 0.18)
    if -1.45 <= x <= 1.45: best = max(best, min(CUT) - 0.02)
    return best if -1.9 <= x <= 1.6 else None
for px, h in zip(PX, CUT):
    tip = blade_h(px); tip = h if KEY_IN >= 0.999 else (tip if tip is not None else -0.6)
    lk = SHEAR - h                                 # key pin length is cut to match the key
    z0 = max(tip, SHEAR - lk) if KEY_IN >= 0.999 else max(tip, SHEAR - lk - 0.25)
    kp = cyl((px, 0, z0 + lk / 2), 0.11, lk, KEYPIN, v=32, bevel=0.03)
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.001, radius2=0.11, depth=0.08, location=(px, 0, z0 + 0.0)); obj_fin(bpy.context.object, KEYPIN)
    dz = z0 + lk; dl = 0.55
    cyl((px, 0, dz + dl / 2 + 0.005), 0.11, dl, DRIVER, v=32, bevel=0.03)
    # spring: helix from driver top to chamber top
    s0, s1 = dz + dl + 0.01, TOP; turns = 9
    cu = bpy.data.curves.new('spr', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.016; cu.bevel_resolution = 3
    sp = cu.splines.new('POLY'); N = turns * 16; sp.points.add(N - 1)
    for i in range(N):
        a = i / 16 * 2 * math.pi; z = s0 + (s1 - s0) * i / (N - 1); sp.points[i].co = (px + 0.095 * math.cos(a), 0.095 * math.sin(a), z, 1)
    so = bpy.data.objects.new('spring', cu); sc.collection.objects.link(so); so.data.materials.append(SPRING)
# yellow arrows (pins pushed up by the key)
def arrow(x, z, length=0.45):
    cyl((x, -0.55, z), 0.035, length, YEL, v=16); bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.09, radius2=0, depth=0.2, location=(x, -0.55, z + length / 2 + 0.1)); obj_fin(bpy.context.object, YEL)
if KEY_IN >= 0.999 and TURN == 0:
    for px in (-0.5, 0.5): arrow(px - 0.22, SHEAR - 0.1)
# door backdrop far behind (soft, out of focus)
dm = principled('door', (0.42, 0.27, 0.16), 0.0, 0.55); box((0, 6, 0), (30, 0.2, 30), dm)
# ---------- camera ----------
cd = bpy.data.cameras.new('cam'); cd.lens = 58; cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.2
cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (-3.4, -7.6, 3.1); target = Vector((0.05, 0, 0.55))
cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler(); cd.dof.focus_distance = (target - cam.location).length
sc.render.filepath = argv[1] if len(argv) > 1 else f'{R}/stills/test.png'
bpy.ops.render.render(write_still=True)
print('STILL_DONE')
