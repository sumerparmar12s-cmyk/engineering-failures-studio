"""Blender (Cycles) script: builds simple, clean 3D models from primitives and renders transparent sprite loops.
usage: blender -b --python assets3d.py -- NAME   (NAME in ASSETS below, or 'all')
Self-made models only (no third-party assets): Continental soldiers, congressmen, a Pennsylvania official,
a horse-drawn carriage, Independence Hall, Nassau Hall, the Capitol (1800 north wing) and a suitcase."""
import bpy, math, sys, os
from mathutils import Vector, Euler
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets')
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['all']
ELEV = 40   # camera elevation (deg above horizon) — matches the tilted map camera
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); MATS.clear()
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 28; sc.cycles.use_denoising = True
    sc.render.film_transparent = True; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.75, 0.82, 0.95, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.55
    bpy.ops.object.light_add(type='SUN', rotation=(math.radians(40), math.radians(-25), math.radians(-35))); s = bpy.context.object; s.data.energy = 3.6; s.data.angle = math.radians(8)
    bpy.ops.mesh.primitive_plane_add(size=60); p = bpy.context.object; p.is_shadow_catcher = True
    return sc
MATS = {}
def mat(name, col, rough=0.55, metal=0.0, emit=None):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; col = tuple(c ** 2.2 for c in col)
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*[c ** 2.2 for c in emit], 1); b.inputs['Emission Strength'].default_value = 1.0
    MATS[name] = m; return m
def _fin(o, m, parent=None, smooth=True, sub=0):
    o.data.materials.append(m)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    if sub: md = o.modifiers.new('s', 'SUBSURF'); md.levels = sub; md.render_levels = sub
    if parent: o.parent = parent
    return o
def cube(loc, size, m, parent=None, rot=(0, 0, 0), bevel=0.0, sub=0):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot); o = bpy.context.object; o.scale = (size[0] / 2, size[1] / 2, size[2] / 2)
    bpy.ops.object.transform_apply(scale=True)
    if bevel: md = o.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = 3
    return _fin(o, m, parent, smooth=bool(bevel or sub), sub=sub)
def cyl(loc, r, d, m, parent=None, rot=(0, 0, 0), verts=24, r2=None):
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d, location=loc, rotation=rot)
    else: bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=d, location=loc, rotation=rot)
    return _fin(bpy.context.object, m, parent, smooth=verts > 12)
def sph(loc, r, m, parent=None, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=24, ring_count=16); o = bpy.context.object; o.scale = scale
    return _fin(o, m, parent)
def prism(x0, x1, yh, z, h, m, parent=None, hip=0.0):
    me = bpy.data.meshes.new('roof'); v = [(x0, -yh, z), (x1, -yh, z), (x1, yh, z), (x0, yh, z), (x0 + hip, 0, z + h), (x1 - hip, 0, z + h)]
    f = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]; me.from_pydata(v, [], f); me.update()
    o = bpy.data.objects.new('roof', me); bpy.context.collection.objects.link(o); o.data.materials.append(m)
    if parent: o.parent = parent
    return o
def empty(loc, parent=None):
    bpy.ops.object.empty_add(location=loc); e = bpy.context.object
    if parent: e.parent = parent
    return e
def cam(ortho, tz=0.9, ty=0.0, tx=0.0, res=(400, 560), elev=None):
    sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = res; d = 30
    el = math.radians(elev or ELEV); bpy.ops.object.camera_add(location=(tx, ty - d * math.cos(el), tz + d * math.sin(el)), rotation=(math.pi / 2 - el, 0, 0))
    c = bpy.context.object; c.data.type = 'ORTHO'; c.data.ortho_scale = ortho; sc.camera = c
def key(obj, frame, rot=None, loc=None):
    if rot is not None: obj.rotation_euler = rot; obj.keyframe_insert('rotation_euler', frame=frame)
    if loc is not None: obj.location = loc; obj.keyframe_insert('location', frame=frame)
def linear_all():
    for a in bpy.data.actions:
        for fc in a.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
def render(name, frames):
    sc = bpy.context.scene; d = os.path.join(OUT, name); os.makedirs(d, exist_ok=True); sc.frame_start, sc.frame_end = 0, frames - 1
    sc.render.filepath = d + '/'; bpy.ops.render.render(animation=True)
# ---------------- people ----------------
SKIN = (0.93, 0.72, 0.58)
def person(kind):
    """returns dict of pivots. Built facing +X. kind: soldier | congress | official"""
    root = empty((0, 0, 0)); body = empty((0, 0, 0.95), root)
    if kind == 'soldier': coat, trim, legc, hat = (0.07, 0.13, 0.35), (0.85, 0.72, 0.5), (0.9, 0.86, 0.75), (0.05, 0.05, 0.06)
    elif kind == 'congress': coat, trim, legc, hat = (0.12, 0.09, 0.07), (0.9, 0.9, 0.88), (0.15, 0.12, 0.1), None
    elif kind == 'bowler': coat, trim, legc, hat = (0.33, 0.24, 0.16), (0.55, 0.45, 0.3), (0.28, 0.22, 0.16), 'bowler'
    elif kind == 'tophat': coat, trim, legc, hat = (0.08, 0.08, 0.1), (0.6, 0.12, 0.12), (0.25, 0.25, 0.27), 'tophat'
    elif kind == 'mil_mi': coat, trim, legc, hat = (0.1, 0.16, 0.42), (0.92, 0.92, 0.9), (0.85, 0.85, 0.82), 'shako'
    elif kind == 'mil_oh': coat, trim, legc, hat = (0.45, 0.42, 0.36), (0.92, 0.92, 0.9), (0.3, 0.28, 0.25), 'shako'
    elif kind == 'mason': coat, trim, legc, hat = (0.1, 0.1, 0.14), (0.95, 0.95, 0.93), (0.28, 0.26, 0.3), 'hairbrown'
    elif kind == 'lucas': coat, trim, legc, hat = (0.12, 0.1, 0.09), (0.95, 0.95, 0.93), (0.22, 0.2, 0.18), 'tophat'
    elif kind == 'jackson': coat, trim, legc, hat = (0.06, 0.06, 0.08), (0.95, 0.95, 0.93), (0.1, 0.1, 0.12), None
    elif kind == 'sheriff': coat, trim, legc, hat = (0.38, 0.26, 0.15), (0.55, 0.42, 0.25), (0.25, 0.22, 0.2), 'wide'
    elif kind == 'farmer': coat, trim, legc, hat = (0.5, 0.33, 0.18), (0.85, 0.82, 0.7), (0.3, 0.3, 0.36), 'wide'
    elif kind == 'army': coat, trim, legc, hat = (0.36, 0.36, 0.2), (0.3, 0.3, 0.17), (0.42, 0.38, 0.25), 'campaign'
    elif kind == 'emperor': coat, trim, legc, hat = (0.12, 0.2, 0.48), (0.92, 0.75, 0.25), (0.1, 0.14, 0.3), 'beaver'
    elif kind == 'cop': coat, trim, legc, hat = (0.07, 0.09, 0.2), (0.85, 0.72, 0.35), (0.07, 0.09, 0.2), 'kepi'
    elif kind == 'gent': coat, trim, legc, hat = (0.08, 0.08, 0.1), (0.95, 0.95, 0.93), (0.35, 0.33, 0.32), 'tophat'
    elif kind == 'worker': coat, trim, legc, hat = (0.82, 0.78, 0.68), (0.25, 0.2, 0.15), (0.3, 0.27, 0.22), 'cap'
    elif kind == 'shopkeeper': coat, trim, legc, hat = (0.3, 0.3, 0.36), (0.97, 0.97, 0.95), (0.25, 0.24, 0.26), 'hairbrown'
    elif kind == 'lady': coat, trim, legc, hat = (0.5, 0.16, 0.24), (0.95, 0.92, 0.85), (0.5, 0.16, 0.24), 'bonnet'
    elif kind == 'lady2': coat, trim, legc, hat = (0.18, 0.3, 0.5), (0.95, 0.92, 0.85), (0.18, 0.3, 0.5), 'bonnet'
    elif kind == 'settler': coat, trim, legc, hat = (0.62, 0.48, 0.3), (0.8, 0.68, 0.48), (0.42, 0.32, 0.2), 'coon'
    elif kind == 'settler2': coat, trim, legc, hat = (0.4, 0.42, 0.3), (0.85, 0.8, 0.65), (0.38, 0.3, 0.2), 'slouch'
    elif kind == 'sevier': coat, trim, legc, hat = (0.1, 0.17, 0.42), (0.88, 0.8, 0.6), (0.88, 0.8, 0.62), (0.06, 0.06, 0.07)
    elif kind == 'franklin': coat, trim, legc, hat = (0.38, 0.25, 0.14), (0.92, 0.88, 0.8), (0.38, 0.25, 0.14), 'bald'
    elif kind == 'tax_nc': coat, trim, legc, hat = (0.55, 0.12, 0.12), (0.9, 0.86, 0.75), (0.9, 0.86, 0.75), (0.06, 0.06, 0.07)
    elif kind == 'tax_fr': coat, trim, legc, hat = (0.12, 0.36, 0.2), (0.9, 0.86, 0.75), (0.9, 0.86, 0.75), (0.06, 0.06, 0.07)
    else: coat, trim, legc, hat = (0.25, 0.12, 0.1), (0.95, 0.95, 0.92), (0.2, 0.15, 0.12), None
    Mc, Mt, Ml, Ms, Msh = mat(kind + 'coat', coat), mat(kind + 'trim', trim), mat(kind + 'leg', legc), mat('skin', SKIN, 0.6), mat('shoe', (0.03, 0.03, 0.03), 0.3)
    cube((0, 0, 0.3), (0.26, 0.38, 0.62), Mc, body, bevel=0.08, sub=1)                       # torso
    cube((-0.05, 0, -0.05), (0.2, 0.4, 0.4), Mc, body, bevel=0.05)                            # coat skirt
    cube((0.12, 0, 0.32), (0.04, 0.16, 0.5), Mt, body, bevel=0.015)                           # waistcoat / facings
    for y in (-0.06, 0.06): sph((0.145, y, 0.42), 0.018, mat('btn', (0.85, 0.75, 0.3), 0.3, 0.8), body)
    if kind.startswith('mil'):
        for a_ in (0.6, -0.6): cube((0.135, 0, 0.32), (0.02, 0.05, 0.62), Mt, body, rot=(a_, 0, 0))
    if kind == 'emperor':
        for y in (-0.19, 0.19):
            ep = sph((0.0, y, 0.6), 0.09, mat('epa', (0.95, 0.78, 0.25), 0.3, 0.9), body, (1.0, 0.9, 0.35))
            for k in range(6): cyl((0.0 + 0.06 * math.cos(k), y + 0.06 * math.sin(k) * 0.6, 0.55), 0.012, 0.08, mat('epa', (0.95, 0.78, 0.25)), body, verts=6)
        for z in (0.2, 0.3, 0.4, 0.5): sph((0.135, 0, z), 0.02, mat('btn', (0.85, 0.75, 0.3), 0.3, 0.8), body)
        sb = empty((0.0, -0.17, -0.02), body); sb.rotation_euler = (0, math.radians(-120), 0)
        cyl((0, 0, 0.0), 0.022, 0.8, mat('scab', (0.2, 0.2, 0.22), 0.3, 0.8), sb, verts=12); cube((0, 0, -0.42), (0.03, 0.12, 0.03), mat('epa', (0.95, 0.78, 0.25)), sb)
        cube((0, 0, 0.0), (0.27, 0.39, 0.05), mat('sash', (0.92, 0.75, 0.25), 0.4, 0.6), body)
    if kind == 'cop':
        for z in (0.2, 0.3, 0.4, 0.5): sph((0.135, 0, z), 0.018, mat('btn', (0.85, 0.75, 0.3), 0.3, 0.8), body)
        sph((0.14, 0.08, 0.45), 0.035, mat('gold', (0.9, 0.7, 0.25), 0.25, 0.9), body, (0.4, 1, 1))
    if kind == 'sheriff': sph((0.14, 0.08, 0.45), 0.035, mat('gold', (0.9, 0.7, 0.25), 0.25, 0.9), body, (0.4, 1, 1))
    if kind.startswith('lady'): cyl((0, 0, -0.42), 0.42, 0.95, Mc, body, r2=0.16, verts=32)
    neck = empty((0, 0, 0.62), body); head = empty((0, 0, 0.1), neck)
    sph((0, 0, 0.08), 0.135, Ms, head, (1, 0.95, 1.08))
    sph((0.12, 0, 0.06), 0.03, Ms, head)                                                      # nose
    for y in (-0.05, 0.05): sph((0.115, y, 0.11), 0.018, mat('eye', (0.02, 0.02, 0.02), 0.2), head)
    if hat == 'shako':
        Mh = mat('shako', (0.05, 0.05, 0.06), 0.4); cyl((0, 0, 0.3), 0.13, 0.28, Mh, head, verts=24, r2=0.15)
        cube((0.13, 0, 0.18), (0.1, 0.24, 0.02), Mh, head); sph((0.1, 0, 0.47), 0.05, mat('plume', (0.95, 0.95, 0.95), 0.8), head, (1, 1, 1.6))
        sph((0.0, 0, 0.16), 0.12, mat('hair2', (0.3, 0.2, 0.12), 0.7), head, (1, 1, 0.5))
    elif hat == 'wide':
        Mh = mat('wideh', (0.32, 0.22, 0.12), 0.7); cyl((0, 0, 0.19), 0.27, 0.025, Mh, head, verts=32); cyl((0, 0, 0.27), 0.13, 0.15, Mh, head, verts=24, r2=0.12)
        sph((0.0, 0, 0.16), 0.12, mat('hair2', (0.3, 0.2, 0.12), 0.7), head, (1, 1, 0.5))
    elif hat == 'beaver':
        Mh = mat('beav', (0.12, 0.1, 0.09), 0.6); cyl((0, 0, 0.19), 0.2, 0.025, Mh, head, verts=32); cyl((0, 0, 0.36), 0.13, 0.32, Mh, head, verts=32, r2=0.14)
        cyl((0, 0, 0.24), 0.135, 0.05, mat('gband', (0.92, 0.75, 0.25), 0.3, 0.8), head, verts=32); sph((0.13, 0.03, 0.26), 0.04, mat('rose', (0.85, 0.15, 0.15), 0.5), head)
        pl = empty((0.05, 0.05, 0.42), head); pl.rotation_euler = (math.radians(-15), math.radians(-25), 0)
        for k in range(4): sph((0, 0, 0.05 + k * 0.07), 0.05 - k * 0.006, mat('plume' + str(k % 2), (0.15, 0.45, 0.4) if k % 2 else (0.1, 0.25, 0.55), 0.7), pl, (0.6, 1.0, 1.6))
        sph((0.0, 0, 0.16), 0.125, mat('hairg', (0.5, 0.45, 0.4), 0.7), head, (1, 1, 0.55))
        sph((0.07, 0, -0.07), 0.11, mat('beardg', (0.48, 0.42, 0.38), 0.85), head, (0.85, 1.1, 0.9)); cube((0.125, 0, 0.0), (0.03, 0.14, 0.035), mat('beardg', (0.48, 0.42, 0.38)), head, bevel=0.01)
    elif hat == 'kepi':
        Mh = mat('kepim', (0.07, 0.09, 0.2), 0.6); cyl((0, 0, 0.25), 0.13, 0.16, Mh, head, verts=24, r2=0.11); cube((0.13, 0, 0.18), (0.12, 0.2, 0.02), mat('visor', (0.05, 0.05, 0.05), 0.3), head, bevel=0.01)
        sph((0.13, 0, 0.26), 0.025, mat('badge', (0.9, 0.75, 0.3), 0.3, 0.9), head); sph((0.0, 0, 0.16), 0.12, mat('hair2', (0.3, 0.2, 0.12), 0.7), head, (1, 1, 0.5))
        cube((0.125, 0, 0.0), (0.03, 0.12, 0.03), mat('stache', (0.3, 0.2, 0.12), 0.7), head, bevel=0.01)
    elif hat == 'cap':
        Mh = mat('capm', (0.25, 0.24, 0.26), 0.8); sph((0, 0, 0.17), 0.14, Mh, head, (1.05, 1.05, 0.55)); cube((0.13, 0, 0.13), (0.12, 0.2, 0.02), Mh, head, bevel=0.01)
        cube((0.125, 0, 0.0), (0.03, 0.12, 0.03), mat('stache', (0.3, 0.2, 0.12), 0.7), head, bevel=0.01)
    elif hat == 'bonnet':
        Mh = mat('bonn' + kind, coat if False else (0.92, 0.88, 0.75), 0.8); sph((-0.03, 0, 0.13), 0.16, Mh, head, (1.05, 1.1, 0.95)); cyl((0.04, 0, 0.1), 0.17, 0.03, Mh, head, rot=(0, math.radians(75), 0), verts=32)
        sph((-0.14, 0, 0.0), 0.07, mat('hairb', (0.3, 0.18, 0.1), 0.7), head)
    elif hat == 'coon':
        Mh = mat('fur', (0.4, 0.3, 0.2), 0.95); sph((-0.02, 0, 0.2), 0.145, Mh, head, (1, 1, 0.62))
        tail = empty((-0.12, 0, 0.12), head); tail.rotation_euler = (0, math.radians(-150), 0)
        for k in range(5): sph((0, 0, 0.06 + k * 0.06), 0.045, mat('fur' if k % 2 else 'furd', (0.4, 0.3, 0.2) if k % 2 else (0.12, 0.09, 0.07), 0.95), tail)
        cube((0.125, 0, -0.02), (0.03, 0.12, 0.03), mat('stache', (0.3, 0.2, 0.12), 0.7), head, bevel=0.01)
    elif hat == 'slouch':
        Mh = mat('slouchh', (0.22, 0.17, 0.12), 0.85); cyl((0, 0, 0.19), 0.25, 0.025, Mh, head, verts=32); sph((0, 0, 0.22), 0.13, Mh, head, (1, 1, 0.8))
        sph((0.0, 0, 0.15), 0.12, mat('hair2', (0.3, 0.2, 0.12), 0.7), head, (1, 1, 0.5))
    elif hat == 'bald':
        Mg = mat('grayh', (0.86, 0.85, 0.82), 0.85)
        sph((-0.1, 0, 0.02), 0.12, Mg, head, (0.55, 1.05, 1.0))                 # long grey hair at the back
        for y in (-0.125, 0.125): sph((-0.05, y, -0.0), 0.06, Mg, head, (1.1, 0.55, 1.5))   # and over the ears
        Mgl = mat('specs', (0.2, 0.15, 0.08), 0.3, 0.8)
        for y in (-0.055, 0.055):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.036, minor_radius=0.006, location=(0.14, y, 0.11), rotation=(0, math.pi / 2, 0)); _fin(bpy.context.object, Mgl, head)
        cube((0.145, 0, 0.115), (0.008, 0.04, 0.008), Mgl, head)
    elif hat == 'hairbrown':
        sph((-0.02, 0, 0.13), 0.145, mat('hairb', (0.3, 0.18, 0.1), 0.7), head, (1.0, 1.02, 0.85))
    elif hat in ('bowler', 'tophat'):
        Mh = mat('h_' + hat, (0.05, 0.05, 0.06) if hat == 'tophat' else (0.2, 0.13, 0.08), 0.45)
        sph((0.0, 0, 0.16), 0.125, mat('hair2', (0.3, 0.2, 0.12), 0.7), head, (1, 1, 0.55))
        cyl((0, 0, 0.19), 0.2, 0.025, Mh, head, verts=32)
        if hat == 'tophat': cyl((0, 0, 0.33), 0.12, 0.28, Mh, head, verts=32); cyl((0, 0, 0.23), 0.123, 0.04, mat('band', (0.5, 0.1, 0.1), 0.5), head, verts=32)
        else: sph((0, 0, 0.23), 0.13, Mh, head, (1, 1, 0.75))
        cube((0.125, 0, 0.0), (0.03, 0.12, 0.03), mat('stache', (0.3, 0.2, 0.12), 0.7), head, bevel=0.01)       # moustache
        if hat == 'tophat': sph((0.07, 0, -0.06), 0.1, mat('beard', (0.4, 0.38, 0.36), 0.8), head, (0.8, 1.1, 0.8))
    elif hat == 'campaign':
        Mh = mat('chat', (0.55, 0.45, 0.28), 0.6); cyl((0, 0, 0.17), 0.27, 0.02, Mh, head, verts=32); cyl((0, 0, 0.26), 0.12, 0.17, Mh, head, verts=4, r2=0.02)
        sph((0.0, 0, 0.16), 0.12, mat('hair', (0.35, 0.25, 0.15), 0.7), head, (1, 1, 0.5))
    elif hat:
        cyl((0, 0, 0.2), 0.24, 0.05, mat('hat', hat, 0.5), head, verts=3, rot=(0, 0, math.radians(60)))
        cyl((0, 0, 0.26), 0.13, 0.1, mat('hat', hat, 0.5), head, r2=0.11)
        sph((0.0, 0, 0.18), 0.12, mat('hair', (0.25, 0.18, 0.12), 0.7), head, (1, 1, 0.5))
    else:
        sph((-0.03, 0, 0.12), 0.15, mat('wig', (0.93, 0.93, 0.92), 0.8), head, (1.0, 1.05, 0.9))
        for y in (-0.13, 0.13): cyl((-0.02, y, 0.04), 0.035, 0.12, mat('wig', (0.93, 0.93, 0.92)), head, rot=(math.pi / 2, 0, 0))
    P = {'root': root, 'body': body, 'neck': neck, 'head': head}
    for side, y in (('L', 0.1), ('R', -0.1)):
        hip = empty((0, y, 0.0), body); cyl((0, 0, -0.22), 0.075, 0.44, Ml, hip)
        knee = empty((0, 0, -0.44), hip); cyl((0, 0, -0.22), 0.06, 0.44, (mat('stock', (0.95, 0.95, 0.93)) if kind in ('soldier', 'congress', 'official', 'sevier', 'franklin', 'tax_nc', 'tax_fr') else Ml) if kind != 'army' else mat('puttee', (0.3, 0.22, 0.12), 0.6), knee)
        cube((0.05, 0, -0.47), (0.24, 0.1, 0.07), Msh, knee, bevel=0.03)
        sh = empty((0, y * 2.3, 0.55), body); cyl((0, 0, -0.15), 0.06, 0.3, Mc, sh)
        el = empty((0, 0, -0.3), sh); cyl((0, 0, -0.13), 0.05, 0.26, Mc, el); sph((0, 0, -0.29), 0.055, Ms, el); cyl((0, 0, -0.24), 0.058, 0.04, Mt, el)
        P['hip' + side], P['knee' + side], P['sh' + side], P['el' + side] = hip, knee, sh, el
    return P
SIGN_YAW = [0]
def sign(P, text='PAY US'):
    """protest sign held up with both hands"""
    g = empty((0.05, 0, 0.95), P['body'])
    cyl((0, 0, 0.05), 0.025, 1.3, mat('pole', (0.45, 0.3, 0.15)), g)
    g.rotation_euler = (0, 0, math.radians(SIGN_YAW[0]))
    cube((0, 0, 0.78), (0.7, 0.04, 0.42), mat('board', (0.97, 0.95, 0.88), 0.7), g, bevel=0.01)
    bpy.ops.object.text_add(location=(0, -0.025, 0.78), rotation=(math.pi / 2, 0, 0)); t = bpy.context.object
    t.data.body = text; t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'; t.data.size = 0.17; t.data.extrude = 0.006; t.parent = g
    t.data.materials.append(mat('ink', (0.6, 0.05, 0.05), 0.5)); return g
def walk(P, n, amp=1.0, arms=True, run=False):
    for f in range(n + 1):
        ph = 2 * math.pi * f / n; s = math.sin(ph); A = math.radians(28 if not run else 42) * amp
        key(P['hipL'], f, (0, A * s, 0)); key(P['hipR'], f, (0, -A * s, 0))
        key(P['kneeL'], f, (0, -max(0, math.cos(ph)) * A * 1.4 if True else 0, 0)); key(P['kneeR'], f, (0, -max(0, -math.cos(ph)) * A * 1.4, 0))
        key(P['body'], f, (0, math.radians(8 if run else 3), 0), (0, 0, 0.95 + abs(math.cos(ph)) * (0.05 if run else 0.03)))
        if arms:
            key(P['shL'], f, (0, -A * s * 0.9, 0)); key(P['shR'], f, (0, A * s * 0.9, 0))
            key(P['elL'], f, (0, -math.radians(25 if not run else 70), 0)); key(P['elR'], f, (0, -math.radians(25 if not run else 70), 0))
        key(P['head'], f, (0, 0, math.sin(ph) * 0.05))
def hold_sign(P, n, pump=False):
    for f in range(n + 1):
        ph = 2 * math.pi * f / n; up = (math.sin(ph * (2 if pump else 1)) * 0.5 + 0.5) if pump else 0.3
        key(P['shL'], f, (math.radians(-10), -math.radians(150 + 15 * up), 0)); key(P['shR'], f, (math.radians(10), -math.radians(150 + 15 * up), 0))
        key(P['elL'], f, (0, -math.radians(25), 0)); key(P['elR'], f, (0, -math.radians(25), 0))
def face_cam(P, yaw):   # yaw: 0 = moving right; positive turns toward camera
    P['root'].rotation_euler = (0, 0, -math.radians(yaw))
def build(name):
    sc = reset()
    if name in ('soldier_sign', 'soldier_walk', 'soldier_protest'):
        P = person('soldier'); face_cam(P, 30 if name != 'soldier_protest' else 70); n = 20
        if name != 'soldier_walk':
            SIGN_YAW[0] = 30 if name != 'soldier_protest' else 70; sign(P, 'PAY US!'); hold_sign(P, n, pump=name == 'soldier_protest')
            walk(P, n, arms=False, amp=1.0 if name == 'soldier_sign' else 0.0)
        else: walk(P, n)
        if name == 'soldier_protest':
            for f in range(n + 1): key(P['body'], f, (0, 0, 0), (0, 0, 0.95 + 0.04 * abs(math.sin(2 * math.pi * f / n))))
        linear_all(); cam(3.0, tz=1.15, res=(360, 480)); render(name, n)
    elif name == 'congress_run':
        P = person('congress'); face_cam(P, 30); n = 14
        cube((0.0, 0.32, -0.25), (0.3, 0.06, 0.22), mat('case', (0.42, 0.22, 0.1), 0.5), P['elL'], bevel=0.02)   # little case in hand
        walk(P, n, run=True); linear_all(); cam(3.0, tz=1.05, res=(360, 480)); render(name, n)
    elif name == 'official_no':
        P = person('official'); face_cam(P, 90); n = 24
        for f in range(n + 1):
            ph = 2 * math.pi * f / n; key(P['head'], f, (0, 0, math.sin(ph * 2) * math.radians(28)))
            key(P['shL'], f, (math.radians(-35), -math.radians(55), 0)); key(P['shR'], f, (math.radians(35), -math.radians(55), 0))
            key(P['elL'], f, (0, -math.radians(95), math.radians(40))); key(P['elR'], f, (0, -math.radians(95), -math.radians(40)))
        linear_all(); cam(2.6, tz=1.1, res=(360, 480)); render(name, n)
    elif name == 'carriage':
        root = empty((0, 0, 0)); root.rotation_euler = (0, 0, math.radians(-20)); n = 12
        Mb, Mw, Mg = mat('cbody', (0.06, 0.2, 0.12), 0.35), mat('wood', (0.35, 0.2, 0.08), 0.6), mat('gold', (0.85, 0.68, 0.25), 0.3, 0.8)
        car = empty((0, 0, 0), root)
        cube((0, 0, 1.25), (1.7, 1.15, 1.0), Mb, car, bevel=0.1)
        cube((0, 0, 1.82), (1.85, 1.25, 0.12), mat('roof', (0.05, 0.05, 0.05)), car, bevel=0.04)
        for x in (-0.4, 0.4): cube((x, -0.58, 1.38), (0.45, 0.02, 0.38), mat('glass', (0.12, 0.16, 0.2), 0.1), car)
        cube((0, -0.585, 1.0), (1.4, 0.02, 0.05), Mg, car)
        cube((1.1, 0, 1.15), (0.5, 0.9, 0.12), Mw, car)
        for x, r in ((-0.6, 0.55), (0.65, 0.42)):
            for y in (-0.65, 0.65):
                w = empty((x, y, r), car); cyl((0, 0, 0), r, 0.07, Mw, w, rot=(math.pi / 2, 0, 0), verts=32); cyl((0, 0, 0), r * 0.82, 0.08, mat('tire_in', (0.2, 0.12, 0.05)), w, rot=(math.pi / 2, 0, 0), verts=32)
                for k in range(6): cube((0, 0, 0), (r * 1.6, 0.06, 0.04), Mw, w, rot=(0, k * math.pi / 6, 0))
                cyl((0, 0, 0), 0.08, 0.14, Mg, w, rot=(math.pi / 2, 0, 0))
                for f in range(n + 1): key(w, f, (0, f / n * 2 * math.pi * (0.55 / r) * 1.0, 0))
        cube((1.9, 0, 0.75), (1.6, 0.06, 0.06), Mw, car)   # shaft
        for hi, hy in enumerate((-0.38, 0.38)):
            H = horse(root, (3.0, hy, 0), n, phase=hi * 0.15)
        linear_all(); cam(7.2, tz=1.1, tx=1.2, res=(900, 560)); render(name, n)
    elif name in ('man_noon', 'man_argue', 'traveler'): b_people(name)
    elif name == 'clock': b_clock()
    elif name == 'clockhead': b_clockhead()
    elif name == 'depot': b_depot()
    elif name == 'train': b_train()
    elif name in ('mi_march', 'oh_march', 'mi_fire', 'oh_fire', 'mason', 'lucas', 'jackson', 'sheriff_ow', 'brother'): b_toledo(name)
    elif name == 'mine': b_mine()
    elif name in FR_ASSETS: b_franklin(name)
    elif name in CH_ASSETS: b_chicago(name)
    elif name in NO_ASSETS: b_norton(name)
    elif name == 'football': b_football()
    elif name.startswith('shield_'): b_shield(name.split('_')[1], spin=name.endswith('_spin'))
    elif name == 'truck1919': b_truck1919()
    elif name == 'truck_stuck': b_truck1919(stuck=True)
    elif name == 'officer': b_officer()
    elif name == 'car': b_car()
    elif name in ('indep_hall', 'nassau_hall', 'capitol', 'suitcase'):
        globals()['b_' + name](); render(name, 1)
def horse(parent, loc, n, phase=0.0):
    Mh, Md = mat('horse', (0.45, 0.26, 0.13), 0.5), mat('mane', (0.08, 0.05, 0.03), 0.7)
    r = empty(loc, parent); body = empty((0, 0, 1.25), r)
    sph((0, 0, 0), 0.35, Mh, body, (2.1, 0.95, 1.0))
    nk = empty((0.62, 0, 0.18), body); cyl((0.12, 0, 0.22), 0.16, 0.6, Mh, nk, rot=(0, math.radians(40), 0)); cube((0.1, 0, 0.42), (0.35, 0.06, 0.12), Md, nk, rot=(0, math.radians(40), 0))
    hd = empty((0.36, 0, 0.5), nk); sph((0.14, 0, -0.04), 0.14, Mh, hd, (1.9, 0.85, 1.0))
    for y in (-0.06, 0.06): cyl((-0.02, y, 0.12), 0.035, 0.12, Mh, hd, r2=0.005); sph((0.12, y * 1.25, 0.03), 0.025, mat('eye', (0.02, 0.02, 0.02)), hd)
    cyl((-0.75, 0, 0.0), 0.07, 0.6, Md, body, rot=(0, math.radians(-30), 0))
    legs = []
    for lx, ly, off in ((0.5, 0.17, 0.0), (0.5, -0.17, 0.1), (-0.5, 0.17, 0.5), (-0.5, -0.17, 0.6)):
        up = empty((lx, ly, -0.15), body); cyl((0, 0, -0.27), 0.08, 0.55, Mh, up)
        lo = empty((0, 0, -0.55), up); cyl((0, 0, -0.22), 0.05, 0.45, Mh, lo); cyl((0, 0, -0.47), 0.065, 0.08, Md, lo)
        legs.append((up, lo, off))
    for f in range(n + 1):
        ph = 2 * math.pi * (f / n + phase)
        for up, lo, off in legs:
            a = ph + off * 2 * math.pi; key(up, f, (0, math.sin(a) * math.radians(38), 0)); key(lo, f, (0, -max(0, math.cos(a)) * math.radians(60), 0))
        key(body, f, (0, math.sin(ph * 2) * math.radians(4), 0), (0, 0, 1.25 + 0.08 * abs(math.sin(ph))))
        key(nk, f, (0, math.sin(ph * 2) * math.radians(6), 0))
    return r
def windows(m_glass, m_frame, x0, x1, zrows, y, nx, w=0.22, h=0.36, parent=None):
    for z in zrows:
        for i in range(nx):
            x = x0 + (x1 - x0) * (i + 0.5) / nx; cube((x, y - 0.01, z), (w + 0.07, 0.04, h + 0.07), m_frame, parent); cube((x, y - 0.03, z), (w, 0.03, h), m_glass, parent)
def b_indep_hall():
    reset(); Mb, Mw, Mg, Mr = mat('brick', (0.55, 0.2, 0.12), 0.8), mat('white', (0.95, 0.94, 0.9), 0.5), mat('glass', (0.12, 0.16, 0.2), 0.1), mat('roofg', (0.22, 0.22, 0.24), 0.7)
    cube((0, 0, 1.0), (6.0, 2.4, 2.0), Mb); cube((0, 0, 2.05), (6.1, 2.5, 0.1), Mw)
    prism(-3.05, 3.05, 1.25, 2.1, 0.9, Mr)
    windows(Mg, Mw, -2.9, 2.9, (0.6, 1.5), -1.2, 9)
    cube((0, -1.21, 0.45), (0.5, 0.04, 0.85), mat('door', (0.25, 0.12, 0.06)))
    cube((0, 1.5, 2.0), (1.4, 1.2, 4.0), Mb)                       # tower (behind, as on the real building)
    cube((0, 1.6, 4.4), (1.2, 1.0, 0.8), Mw); cyl((0, 1.6, 5.2), 0.5, 0.8, Mw, verts=8); cyl((0, 1.6, 5.9), 0.38, 0.6, Mw, verts=8)
    cyl((0, 1.6, 6.6), 0.32, 0.8, Mr, verts=8, r2=0.02); cyl((0, 0.88, 4.4), 0.26, 0.05, mat('clock', (0.98, 0.97, 0.9), 0.4), rot=(math.pi / 2, 0, 0), verts=32); cyl((0, 0.86, 4.4), 0.2, 0.04, mat('clockf', (0.1, 0.1, 0.1), 0.4), rot=(math.pi / 2, 0, 0), verts=32)
    for x in (-2.6, 2.6): cube((x, 0, 3.0), (0.35, 0.35, 0.9), Mb)
    cam(9.5, tz=2.6, res=(900, 820), elev=42)
def b_nassau_hall():
    reset(); Ms, Mw, Mg, Mr = mat('stone', (0.62, 0.52, 0.38), 0.85), mat('white', (0.95, 0.94, 0.9), 0.5), mat('glass', (0.12, 0.16, 0.2), 0.1), mat('roofg', (0.22, 0.22, 0.24), 0.7)
    cube((0, 0, 1.4), (7.0, 2.2, 2.8), Ms); cube((0, -1.25, 1.4), (1.6, 0.3, 2.8), Ms)
    prism(-3.55, 3.55, 1.15, 2.8, 0.8, Mr, hip=0.6)
    windows(Mg, Mw, -3.4, -0.9, (0.6, 1.4, 2.2), -1.1, 4); windows(Mg, Mw, 0.9, 3.4, (0.6, 1.4, 2.2), -1.1, 4)
    cube((0, -1.41, 0.45), (0.55, 0.04, 0.85), mat('door', (0.25, 0.12, 0.06)))
    cyl((0, 0, 3.7), 0.45, 0.6, Mw, verts=8); cyl((0, 0, 4.2), 0.47, 0.4, Mr, verts=8, r2=0.05)
    cam(9.5, tz=2.0, res=(900, 720), elev=42)
def b_capitol():
    reset(); Ms, Mg = mat('sand', (0.93, 0.9, 0.82), 0.6), mat('glass', (0.12, 0.16, 0.2), 0.1)
    cube((0, 0, 1.2), (6.0, 2.6, 2.4), Ms); cube((0, 0, 2.5), (6.2, 2.8, 0.2), Ms)
    for i in range(8): cyl((-1.4 + i * 0.4, -1.55, 1.1), 0.12, 2.2, Ms, verts=16)
    cube((0, -1.55, 2.35), (3.4, 0.5, 0.3), Ms)
    pd = prism(-1.75, 1.75, 0.3, 2.5, 0.5, Ms); pd.location = (0, -1.55, 0)
    windows(Mg, Ms, -2.9, -1.7, (0.7, 1.6), -1.3, 2); windows(Mg, Ms, 1.7, 2.9, (0.7, 1.6), -1.3, 2)
    sph((0, 0.2, 2.6), 1.0, mat('dome', (0.85, 0.84, 0.8), 0.5), scale=(1, 1, 0.55))
    cam(8.5, tz=1.8, res=(900, 700), elev=38)
def b_suitcase():
    reset(); Mc, Mb = mat('leather', (0.45, 0.24, 0.1), 0.45), mat('strap', (0.2, 0.1, 0.04), 0.5)
    root = empty((0, 0, 0)); root.rotation_euler = (0, 0, math.radians(-25))
    cube((0, 0, 0.45), (1.2, 0.4, 0.85), Mc, root, bevel=0.07)
    for x in (-0.3, 0.3): cube((x, 0, 0.45), (0.1, 0.43, 0.88), Mb, root, bevel=0.02)
    bpy.ops.mesh.primitive_torus_add(location=(0, 0, 0.95), major_radius=0.15, minor_radius=0.03, rotation=(math.pi / 2, 0, 0)); _fin(bpy.context.object, Mb, root)
    cube((0.0, -0.21, 0.55), (0.45, 0.02, 0.28), mat('label', (0.95, 0.9, 0.7), 0.7), root)
    cam(2.0, tz=0.5, res=(420, 400), elev=35)
def shield_obj(num, parent):
    """Interstate shield (white border, red top band, blue body) with the route number, facing -Y"""
    def outline(sc):
        pts = [(-0.5, 0.47), (-0.25, 0.47), (0, 0.42), (0.25, 0.47), (0.5, 0.47), (0.54, 0.2), (0.5, -0.05), (0.38, -0.3), (0.2, -0.47), (0, -0.56)]
        pts += [(-x, y) for x, y in reversed(pts[5:-1])]
        return [(x * sc, y * sc) for x, y in pts]
    def slab(pts, y, depth, m):
        me = bpy.data.meshes.new('sh'); v = [(x, y, z) for x, z in pts] + [(x, y + depth, z) for x, z in pts]; n = len(pts)
        f = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        me.from_pydata(v, [], f); me.update(); o = bpy.data.objects.new('sh', me); bpy.context.collection.objects.link(o); o.data.materials.append(m); o.parent = parent; return o
    full = outline(1.0); slab(full, 0.0, 0.06, mat('swhite', (0.97, 0.97, 0.97), 0.35))
    inner = outline(0.9); top = [p for p in inner if p[1] >= 0.2]; band = [(-0.45 * 1.0, 0.16)] + top[:5] + [(0.45, 0.16)]
    bot = [(0.45, 0.16)] + [p for p in inner if p[1] < 0.2] + [(-0.45, 0.16)]
    slab([(x, z) for x, z in [( -0.45, 0.2)] + [p for p in inner[:5]] + [(0.45, 0.2)]], -0.01, 0.02, mat('sred', (0.8, 0.1, 0.14), 0.4))
    slab([(0.47, 0.17)] + [p for p in inner if p[1] < 0.17] + [(-0.47, 0.17)], -0.01, 0.02, mat('sblue', (0.0, 0.2, 0.55), 0.4))
    for txt, sz, z in (('INTERSTATE', 0.1, 0.27), (str(num), 0.42 if len(str(num)) < 3 else 0.33, -0.12)):
        bpy.ops.object.text_add(location=(0, -0.025, z), rotation=(math.pi / 2, 0, 0)); t = bpy.context.object
        t.data.body = txt; t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'; t.data.size = sz; t.data.extrude = 0.008; t.parent = parent
        try: t.data.font = bpy.data.fonts.load('/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf')
        except Exception: pass
        t.data.materials.append(mat('swhite', (0.97, 0.97, 0.97), 0.35))
def b_shield(num, spin=False):
    reset(); root = empty((0, 0, 0)); sh = empty((0, 0, 2.1), root); shield_obj(num, sh)
    cyl((0, 0.08, 1.0), 0.05, 2.0, mat('pole', (0.6, 0.62, 0.64), 0.3, 0.8), root, verts=16)
    sh.scale = (1.15, 1.15, 1.15)
    if spin:
        for f in range(31): key(root, f, (0, 0, math.radians(-75 * (1 - f / 30) ** 2.2)))
    cam(3.4, tz=1.75, res=(480, 640), elev=12); render('shield_%s' % num + ('_spin' if spin else ''), 31 if spin else 1)
def b_truck1919(stuck=False):
    reset(); root = empty((0, 0, 0)); root.rotation_euler = (0, 0, math.radians(160)); n = 12
    Mo, Md, Mc, Mw = mat('olive', (0.33, 0.35, 0.2), 0.6), mat('dark', (0.08, 0.08, 0.07), 0.5), mat('canvas', (0.62, 0.58, 0.44), 0.85), mat('twood', (0.3, 0.2, 0.1), 0.7)
    body = empty((0, 0, 0), root)
    cube((0.0, 0, 0.95), (3.4, 1.3, 0.12), Md, body)                                    # chassis
    cube((1.35, 0, 1.25), (0.9, 1.0, 0.6), Mo, body, bevel=0.06)                        # hood
    cube((1.83, 0, 1.25), (0.08, 0.95, 0.6), mat('grille', (0.15, 0.15, 0.13), 0.4), body)
    cube((0.6, 0, 1.4), (0.6, 1.2, 0.9), Mo, body, bevel=0.04)                          # cab
    cube((0.6, 0, 2.0), (0.9, 1.35, 0.06), Mc, body)                                    # cab canvas roof
    cube((-0.85, 0, 1.55), (2.1, 1.35, 1.1), Mc, body, bevel=0.15, sub=1)               # canvas cargo cover
    cube((-0.85, 0, 1.05), (2.1, 1.35, 0.2), Mw, body)
    for x in (1.95,): cyl((x, 0.35, 1.3), 0.11, 0.06, mat('lamp', (0.9, 0.85, 0.6), 0.2, emit=(1, 0.95, 0.7)), body, rot=(0, math.pi / 2, 0))
    for x, r in ((1.25, 0.5), (-1.1, 0.55)):
        for y in (-0.68, 0.68):
            w = empty((x, y, r), root); cyl((0, 0, 0), r, 0.16, Md, w, rot=(math.pi / 2, 0, 0), verts=32); cyl((0, 0, 0), r * 0.7, 0.18, Mo, w, rot=(math.pi / 2, 0, 0), verts=24)
            for k in range(6): cube((0, 0, 0), (r * 1.3, 0.19, 0.06), Mw, w, rot=(0, k * math.pi / 6, 0))
            spin_ = 2.6 if stuck else 1.0
            for f in range(n + 1): key(w, f, (0, -f / n * 2 * math.pi * spin_, 0))
    for f in range(n + 1):
        ph = 2 * math.pi * f / n; a = 0.07 if stuck else 0.025
        key(body, f, (math.sin(ph * 2) * a * 0.6, math.sin(ph) * a, 0), (0, 0, abs(math.sin(ph)) * a * 1.5))
    if stuck:
        for k in range(10):   # mud spray behind the back wheel
            d = empty((-1.6, 0.68 * (1 if k % 2 else -1), 0.3), root); sph((0, 0, 0), 0.07, mat('mud', (0.28, 0.2, 0.12), 0.9), d)
            for f in range(n + 1):
                u = ((f / n) + k / 10) % 1.0; key(d, f, None, (-1.6 - 1.2 * u, 0.68 * (1 if k % 2 else -1) * (1 + u), 0.3 + 1.2 * u - 1.6 * u * u))
    linear_all(); cam(5.6, tz=1.1, res=(800, 560), elev=30); render('truck_stuck' if stuck else 'truck1919', n)
def b_officer():
    reset(); P = person('army'); face_cam(P, 70); n = 30
    for f in range(n + 1):
        u = f / n; sal = clamp01((u - 0.15) / 0.2) * clamp01((0.9 - u) / 0.15)
        key(P['shR'], f, (math.radians(-60 * sal), -math.radians(150 * sal), 0)); key(P['elR'], f, (0, -math.radians(120 * sal), 0))
        key(P['shL'], f, (0, 0, 0)); key(P['elL'], f, (0, -math.radians(8), 0)); key(P['body'], f, (0, 0, 0), (0, 0, 0.95 + 0.006 * math.sin(u * 6.28)))
    linear_all(); cam(2.6, tz=1.1, res=(360, 480)); render('officer', n)
def clamp01(x): return max(0.0, min(1.0, x))
def b_car():
    reset(); root = empty((0, 0, 0)); root.rotation_euler = (0, 0, math.radians(-20)); n = 10
    Mr, Mg, Md = mat('carred', (0.8, 0.12, 0.1), 0.25, 0.3), mat('cglass', (0.1, 0.14, 0.2), 0.05), mat('tire', (0.05, 0.05, 0.05), 0.6)
    body = empty((0, 0, 0), root)
    cube((0, 0, 0.55), (2.6, 1.15, 0.5), Mr, body, bevel=0.12); cube((-0.15, 0, 0.98), (1.4, 1.0, 0.45), Mr, body, bevel=0.12)
    cube((-0.15, 0, 0.98), (1.42, 1.02, 0.3), Mg, body, bevel=0.05)
    for x in (0.85, -0.85):
        for y in (-0.55, 0.55):
            w = empty((x, y, 0.32), root); cyl((0, 0, 0), 0.32, 0.2, Md, w, rot=(math.pi / 2, 0, 0), verts=32); cyl((0, 0, 0), 0.18, 0.22, mat('rim', (0.75, 0.75, 0.78), 0.2, 0.9), w, rot=(math.pi / 2, 0, 0), verts=16)
            for f in range(n + 1): key(w, f, (0, f / n * 2 * math.pi, 0))
    for f in range(n + 1): key(body, f, (0, 0, 0), (0, 0, 0.01 * math.sin(f / n * 6.28)))
    linear_all(); cam(3.6, tz=0.6, res=(560, 400), elev=32); render('car', n)
def b_people(name):
    reset(); n = 24
    if name == 'man_noon':
        P = person('bowler'); face_cam(P, 55)
        for f in range(n + 1):
            u = f / n; w = math.sin(u * 2 * math.pi)
            key(P['shR'], f, (0, -math.radians(150 + 8 * w), 0)); key(P['elR'], f, (0, -math.radians(10), 0))          # points up at the clock
            key(P['shL'], f, (0, -math.radians(40), 0)); key(P['elL'], f, (0, -math.radians(95), 0))                    # pocket watch hand
            key(P['head'], f, (0, -math.radians(12), 0)); key(P['body'], f, (0, 0, 0), (0, 0, 0.95 + 0.01 * w))
        cyl((0, 0, -0.33), 0.06, 0.02, mat('gold', (0.9, 0.7, 0.25), 0.25, 0.9), P['elL'], rot=(0, math.pi / 2, 0))
    elif name == 'man_argue':
        P = person('tophat'); face_cam(P, 110)
        for f in range(n + 1):
            ph = f / n * 2 * math.pi; w = math.sin(ph * 2)
            key(P['shR'], f, (math.radians(-20), -math.radians(95 + 35 * w), 0)); key(P['elR'], f, (0, -math.radians(40 + 20 * w), 0))
            key(P['shL'], f, (math.radians(20), -math.radians(60 - 25 * w), 0)); key(P['elL'], f, (0, -math.radians(50), 0))
            key(P['head'], f, (0, 0, math.radians(14) * math.sin(ph))); key(P['body'], f, (0, 0, 0), (0, 0, 0.95 + 0.02 * abs(w)))
    else:   # traveler: suitcase in one hand, shrugging, looking left and right
        P = person('bowler'); face_cam(P, 80)
        cube((0, 0.02, -0.42), (0.36, 0.14, 0.26), mat('bag', (0.4, 0.22, 0.1), 0.6), P['elL'], bevel=0.03)
        for f in range(n + 1):
            ph = f / n * 2 * math.pi; sh_ = 0.5 + 0.5 * math.sin(ph * 2)
            key(P['shL'], f, (0, 0, 0)); key(P['elL'], f, (0, 0, 0))
            key(P['shR'], f, (math.radians(-35 * sh_), -math.radians(25), 0)); key(P['elR'], f, (0, -math.radians(90), math.radians(30 * sh_)))
            key(P['head'], f, (0, math.radians(6 * sh_), math.radians(35) * math.sin(ph))); key(P['body'], f, (0, 0, 0), (0, 0, 0.95 + 0.02 * sh_))
    linear_all(); cam(2.8, tz=1.15, res=(360, 480)); render(name, n)
def clock_head(parent, z):
    """round double-faced clock, face toward -Y, centre at height z; NO hands (hands are drawn in 2D so they can show any time)"""
    Mb, Mw, Mk = mat('brass', (0.78, 0.6, 0.25), 0.3, 0.9), mat('face', (0.97, 0.95, 0.88), 0.4), mat('tick', (0.05, 0.05, 0.06), 0.4)
    cyl((0, 0, z), 0.6, 0.28, mat('cbody', (0.1, 0.22, 0.16), 0.4, 0.3), parent, rot=(math.pi / 2, 0, 0), verts=48)
    cyl((0, -0.12, z), 0.6, 0.08, Mb, parent, rot=(math.pi / 2, 0, 0), verts=48)
    cyl((0, -0.155, z), 0.52, 0.02, Mw, parent, rot=(math.pi / 2, 0, 0), verts=48)
    for i in range(60):
        a = i / 60 * 2 * math.pi; big = i % 5 == 0; r = 0.47 if big else 0.485
        cube((math.sin(a) * r, -0.17, z + math.cos(a) * r), (0.022 if big else 0.008, 0.01, 0.07 if big else 0.025), Mk, parent, rot=(0, a, 0))
    sph((0, 0, z + 0.66), 0.09, Mb, parent)
def b_clock():
    reset(); root = empty((0, 0, 0)); Mg = mat('cbody', (0.1, 0.22, 0.16), 0.4, 0.3)
    cyl((0, 0, 0.15), 0.32, 0.3, Mg, root, verts=8); cyl((0, 0, 1.4), 0.1, 2.3, Mg, root, verts=16, r2=0.08); cyl((0, 0, 2.55), 0.18, 0.12, mat('brass', (0.78, 0.6, 0.25), 0.3, 0.9), root)
    clock_head(root, 3.15)
    cam(4.4, tz=2.0, res=(400, 640), elev=8); render('clock', 1)
def b_clockhead():
    reset(); root = empty((0, 0, 0)); clock_head(root, 0.62); cam(1.6, tz=0.7, res=(300, 300), elev=8); render('clockhead', 1)
def b_depot():
    reset(); root = empty((0, 0, 0))
    Mw, Mt, Mr, Mg, Mf = mat('dwall', (0.86, 0.78, 0.6), 0.75), mat('dtrim', (0.45, 0.2, 0.12), 0.6), mat('droof', (0.35, 0.12, 0.1), 0.6), mat('glass', (0.12, 0.16, 0.22), 0.1), mat('plat', (0.45, 0.4, 0.34), 0.9)
    cube((0, 0.3, 0.15), (9.0, 4.4, 0.3), Mf, root)                         # platform
    cube((0, 0.8, 1.6), (7.0, 2.6, 2.6), Mw, root, bevel=0.03)
    for x in (-3.5, 3.5): cube((x, 0.8, 1.6), (0.12, 2.65, 2.6), Mt, root)
    prism(-4.3, 4.3, 2.4, 2.9, 1.5, Mr, root, hip=1.0)
    cube((0, 0.8, 2.95), (8.6, 4.3, 0.1), Mr, root)
    for x in (-2.6, -1.4, 1.4, 2.6): cube((x, -0.52, 1.55), (0.7, 0.05, 1.1), Mg, root); cube((x, -0.53, 1.55), (0.82, 0.04, 1.22), Mt, root)
    cube((0, -0.52, 1.25), (1.0, 0.05, 1.9), mat('door', (0.3, 0.15, 0.08), 0.6), root)
    for x in (-4.1, 4.1): cyl((x, -1.3, 1.5), 0.08, 2.8, Mt, root)
    cam(10.5, tz=1.6, res=(1000, 720), elev=22); render('depot', 1)
def b_train():
    reset(); root = empty((0, 0, 0)); root.rotation_euler = (0, 0, math.radians(165)); n = 12
    Mk, Mg, Mb, Mr, Mc = mat('tblack', (0.05, 0.05, 0.06), 0.4, 0.3), mat('tgreen', (0.1, 0.3, 0.18), 0.35, 0.2), mat('brass', (0.78, 0.6, 0.25), 0.3, 0.9), mat('tred', (0.62, 0.1, 0.08), 0.45), mat('tcar', (0.85, 0.62, 0.2), 0.5)
    body = empty((0, 0, 0), root)
    cube((-1.9, 0, 0.75), (8.6, 1.0, 0.22), Mk, body)                                                     # frame
    cyl((0.55, 0, 1.4), 0.45, 2.3, Mg, body, rot=(0, math.pi / 2, 0), verts=32)                             # boiler
    for x in (-0.3, 0.55, 1.4): cyl((x, 0, 1.4), 0.465, 0.06, Mb, body, rot=(0, math.pi / 2, 0), verts=32)
    cyl((1.85, 0, 1.4), 0.47, 0.4, Mk, body, rot=(0, math.pi / 2, 0), verts=32)
    cyl((1.75, 0, 2.3), 0.13, 1.0, Mk, body, verts=20, r2=0.32)                                             # balloon stack
    cube((2.05, 0, 2.0), (0.3, 0.32, 0.34), Mb, body, bevel=0.03); cyl((2.21, 0, 2.0), 0.11, 0.04, mat('lamp', (1, 0.95, 0.7), 0.2, emit=(1, 0.9, 0.6)), body, rot=(0, math.pi / 2, 0))
    sph((0.9, 0, 1.92), 0.2, Mb, body, (1, 1, 1.2)); sph((0.1, 0, 1.9), 0.16, Mb, body, (1, 1, 1.2))
    cube((-1.1, 0, 1.65), (1.0, 1.35, 1.3), Mr, body, bevel=0.04); cube((-1.1, 0, 2.38), (1.3, 1.55, 0.1), Mk, body)
    for y in (-0.68, 0.68): cube((-1.0, y, 1.85), (0.45, 0.02, 0.45), mat('glass', (0.12, 0.16, 0.22), 0.1), body)
    cube((2.55, 0, 0.55), (0.6, 1.0, 0.5), Mr, body, rot=(0, math.radians(-35), 0))                        # cowcatcher
    cube((-2.6, 0, 1.15), (1.6, 1.3, 0.85), Mg, body, bevel=0.05); cube((-2.6, 0, 1.6), (1.4, 1.1, 0.12), Mk, body)   # tender
    cube((-5.2, 0, 1.55), (3.4, 1.35, 1.25), Mc, body, bevel=0.04); cube((-5.2, 0, 2.25), (3.6, 1.5, 0.12), Mr, body)  # coach
    cube((-5.2, 0, 2.4), (3.0, 0.8, 0.2), Mr, body)
    for x in range(7):
        for y in (-0.69, 0.69): cube((-6.55 + x * 0.45, y, 1.75), (0.26, 0.02, 0.38), mat('glass', (0.12, 0.16, 0.22), 0.1), body)
    wheels = [(-0.1, 0.55, Mr), (0.95, 0.55, Mr), (1.65, 0.28, Mk), (2.15, 0.28, Mk), (-2.1, 0.3, Mk), (-3.1, 0.3, Mk), (-4.2, 0.3, Mk), (-6.2, 0.3, Mk)]
    for x, r, Mm in wheels:
        for y in (-0.55, 0.55):
            w = empty((x, y, r), root); cyl((0, 0, 0), r, 0.1, Mm, w, rot=(math.pi / 2, 0, 0), verts=32); cyl((0, 0, 0), r * 0.22, 0.13, Mb, w, rot=(math.pi / 2, 0, 0))
            for k in range(4): cube((0, 0, 0), (r * 1.85, 0.12, 0.05), Mk if Mm is Mr else mat('tgrey', (0.3, 0.3, 0.32), 0.5), w, rot=(0, k * math.pi / 4, 0))
            for f in range(n + 1): key(w, f, (0, f / n * 2 * math.pi * (0.55 / r) * 0.5, 0))
    for k in range(5):     # smoke puffs from the stack
        d = empty((1.75, 0, 2.8), root); sph((0, 0, 0), 0.3, mat('smoke', (0.85, 0.85, 0.85), 0.95), d)
        for f in range(n + 1):
            u = ((f / n) + k / 5) % 1.0; key(d, f, None, (1.75 - 1.8 * u, 0, 2.8 + 1.1 * u))
            d.scale = (0.5 + 1.3 * u,) * 3; d.keyframe_insert('scale', frame=f)
    for f in range(n + 1): key(body, f, (0, 0, 0), (0, 0, 0.015 * math.sin(f / n * 4 * math.pi)))
    linear_all(); cam(11.0, tz=1.5, tx=2.2, res=(1150, 620), elev=28); render('train', n)
def musket(parent, loc, rot):
    g = empty(loc, parent); g.rotation_euler = rot
    cyl((0, 0, 0.0), 0.03, 0.9, mat('stockw', (0.42, 0.25, 0.12), 0.6), g); cyl((0, 0, 0.75), 0.018, 0.75, mat('barrel', (0.35, 0.36, 0.38), 0.3, 0.9), g)
    return g
def b_toledo(name):
    reset(); n = 20
    if name in ('mi_march', 'oh_march'):
        P = person('mil_mi' if name == 'mi_march' else 'mil_oh'); face_cam(P, 35)
        musket(P['shL'], (0.06, 0.05, -0.1), (math.radians(0), math.radians(-25), 0))
        walk(P, n, arms=False); 
        for f in range(n + 1):
            key(P['shL'], f, (0, -math.radians(30), 0)); key(P['elL'], f, (0, -math.radians(100), 0))
            ph = 2 * math.pi * f / n; key(P['shR'], f, (0, math.radians(25) * math.sin(ph), 0)); key(P['elR'], f, (0, -math.radians(20), 0))
    elif name in ('mi_fire', 'oh_fire'):
        P = person('mil_mi' if name == 'mi_fire' else 'mil_oh'); face_cam(P, 35); n = 24
        g = musket(P['body'], (0.25, -0.1, 0.45), (0, math.radians(30), 0))
        puff = empty((0.25 + math.sin(math.radians(30)) * 1.5, -0.1, 0.45 + math.cos(math.radians(30)) * 1.5), P['body']); sph((0, 0, 0), 0.22, mat('smoke', (0.92, 0.92, 0.92), 0.95), puff)
        for f in range(n + 1):
            u = f / n; key(P['shR'], f, (0, -math.radians(115), 0)); key(P['elR'], f, (0, -math.radians(20), 0))
            key(P['shL'], f, (0, -math.radians(95), 0)); key(P['elL'], f, (0, -math.radians(30), 0))
            k = (u * 2) % 1.0; puff.scale = ((0.05 + 1.6 * k) if k < 0.7 else 0.01,) * 3; puff.keyframe_insert('scale', frame=f)
            key(puff, f, None, (0.25 + math.sin(math.radians(30)) * (1.5 + 0.5 * k), -0.1, 0.45 + math.cos(math.radians(30)) * (1.5 + 0.5 * k) + 0.3 * k))
            key(P['body'], f, (0, -math.radians(4) * max(0, 1 - k * 6), 0), (0, 0, 0.95))
    elif name in ('mason', 'lucas', 'jackson'):
        P = person(name); face_cam(P, 30 if name == 'mason' else (150 if name == 'lucas' else 70)); n = 24
        for f in range(n + 1):
            ph = 2 * math.pi * f / n; w = math.sin(ph * 2)
            if name == 'mason':      # points hard, leaning in
                key(P['shR'], f, (math.radians(-10), -math.radians(80 + 12 * w), 0)); key(P['elR'], f, (0, -math.radians(5), 0))
                key(P['shL'], f, (0, -math.radians(20), 0)); key(P['elL'], f, (0, -math.radians(60), 0)); key(P['body'], f, (0, math.radians(6), 0), (0, 0, 0.95 + 0.015 * abs(w)))
                key(P['head'], f, (0, 0, math.radians(6) * w))
            elif name == 'lucas':    # arms folded, shaking head
                for sd in 'LR': key(P['sh' + sd], f, (0, -math.radians(45), 0)); key(P['el' + sd], f, (math.radians(40 if sd == 'L' else -40), -math.radians(95), 0))
                key(P['head'], f, (0, 0, math.radians(18) * math.sin(ph * 2))); key(P['body'], f, (0, 0, 0), (0, 0, 0.95))
            else:                    # Jackson: raised hand, decisive nods
                key(P['shR'], f, (math.radians(-15), -math.radians(85 + 6 * math.sin(ph * 2)), 0)); key(P['elR'], f, (0, -math.radians(5), 0)); key(P['shL'], f, (0, -math.radians(15), 0)); key(P['elL'], f, (0, -math.radians(70), 0))
                key(P['head'], f, (0, math.radians(10) * max(0, math.sin(ph * 2)), 0)); key(P['body'], f, (0, 0, 0), (0, 0, 0.95))
    elif name == 'sheriff_ow':
        P = person('sheriff'); face_cam(P, 60); n = 16
        for f in range(n + 1):
            ph = 2 * math.pi * f / n; hop = abs(math.sin(ph))
            key(P['hipL'], f, (0, -math.radians(55), 0)); key(P['kneeL'], f, (0, math.radians(80), 0)); key(P['hipR'], f, (0, math.radians(5), 0)); key(P['kneeR'], f, (0, 0, 0))
            for sd in 'LR': key(P['sh' + sd], f, (0, -math.radians(30), 0)); key(P['el' + sd], f, (0, -math.radians(40), 0))
            key(P['body'], f, (math.radians(5) * math.sin(ph), math.radians(12), 0), (0, 0, 0.95 + 0.14 * hop)); key(P['head'], f, (0, math.radians(-15), math.radians(10) * math.sin(ph)))
    elif name == 'brother':
        P = person('farmer'); face_cam(P, 60); n = 20
        for f in range(n + 1):
            ph = 2 * math.pi * f / n
            key(P['shR'], f, (math.radians(-20), -math.radians(150), 0)); key(P['elR'], f, (math.radians(30) * math.sin(ph * 2), -math.radians(20), 0))
            key(P['shL'], f, (0, 0, 0)); key(P['elL'], f, (0, -math.radians(10), 0)); key(P['body'], f, (0, 0, 0), (0, 0, 0.95 + 0.01 * math.sin(ph)))
    linear_all(); cam(2.8, tz=1.15, res=(360, 480)); render(name, n)
def b_mine():
    reset(); root = empty((0, 0, 0)); Mw, Mk = mat('mwood', (0.45, 0.3, 0.16), 0.8), mat('mdark', (0.12, 0.1, 0.09), 0.6); n = 16
    for x in (-0.8, 0.8):
        for y in (-0.6, 0.6): cyl((x * 0.75, y * 0.75, 2.0), 0.08, 4.1, Mw, root, rot=(math.radians(-9 * y / 0.6), math.radians(9 * x / 0.8), 0))
    for z in (1.0, 2.2, 3.3):
        for y in (-0.5, 0.5): cube((0, y * (1 - z / 6), z), (1.5 - z * 0.15, 0.08, 0.08), Mw, root)
    cube((0, 0, 4.05), (0.9, 1.1, 0.12), Mw, root)
    w = empty((0, -0.2, 4.4), root); cyl((0, 0, 0), 0.55, 0.08, Mk, w, rot=(math.pi / 2, 0, 0), verts=32); cyl((0, 0, 0), 0.45, 0.1, Mw, w, rot=(math.pi / 2, 0, 0), verts=32)
    for k in range(4): cube((0, 0, 0), (1.0, 0.12, 0.05), Mk, w, rot=(0, k * math.pi / 4, 0))
    for f in range(n + 1): key(w, f, (0, f / n * 2 * math.pi, 0))
    cube((1.9, -0.3, 0.45), (1.6, 1.0, 0.5), mat('shed', (0.55, 0.2, 0.12), 0.7), root, bevel=0.03)
    cart = empty((-1.8, -0.4, 0), root); cube((0, 0, 0.55), (0.9, 0.6, 0.45), Mk, cart, bevel=0.04)
    for x in (-0.3, 0.3):
        for y in (-0.33, 0.33): cyl((x, y, 0.18), 0.17, 0.06, Mk, cart, rot=(math.pi / 2, 0, 0))
    Mcu, Mfe = mat('copper', (0.85, 0.42, 0.18), 0.25, 1.0), mat('iron', (0.45, 0.25, 0.2), 0.6, 0.4)
    import random; random.seed(3)
    for i in range(16): sph((-1.8 + random.uniform(-0.35, 0.35), -0.4 + random.uniform(-0.22, 0.22), 0.82 + random.uniform(0, 0.15)), random.uniform(0.09, 0.15), Mcu, root)
    for i in range(30):
        xx, yy = random.uniform(-0.9, 0.9), random.uniform(-1.6, -0.8); sph((xx, yy, 0.05 + random.uniform(0, 0.2)), random.uniform(0.1, 0.2), Mcu if i % 2 else Mfe, root)
    linear_all(); cam(7.0, tz=2.2, res=(700, 760), elev=28); render('mine', n)
def b_football():
    reset(); root = empty((0, 0, 1.2)); n = 20
    sph((0, 0, 0), 0.5, mat('leather', (0.45, 0.22, 0.1), 0.6), root, (1.0, 0.62, 0.62))
    for k in range(5): cube((0.0, 0, 0.3), (0.04 if k else 0.5, 0.2 if k else 0.03, 0.02), mat('lace', (0.97, 0.97, 0.95), 0.6), root) if k == 0 else cube((-0.2 + k * 0.08, 0, 0.3), (0.025, 0.14, 0.02), mat('lace', (0.97, 0.97, 0.95), 0.6), root)
    for f in range(n + 1): key(root, f, (0, f / n * 2 * math.pi, math.radians(25)), (0, 0, 1.2 + 0.25 * math.sin(f / n * math.pi * 2)))
    linear_all(); cam(2.6, tz=1.2, res=(360, 400), elev=20); render('football', n)
NO_ASSETS = ['emperor_walk', 'emperor_decree', 'emperor_pose', 'cop_arrest', 'cop_salute', 'crowd_angry', 'ferry']
def b_norton(name):
    reset(); n = 20
    if name == 'emperor_walk':
        P = person('emperor'); face_cam(P, 35); walk(P, n, amp=0.8)
    elif name == 'emperor_decree':
        P = person('emperor'); face_cam(P, 60); n = 24; paper(P['elL'], (0.1, -0.12, -0.33), (0, 0, math.radians(30)))
        for f in range(n + 1):
            ph = 2 * math.pi * f / n
            key(P['shR'], f, (math.radians(-20), -math.radians(150 + 12 * math.sin(ph * 2)), 0)); key(P['elR'], f, (0, -math.radians(10), 0))
            key(P['shL'], f, (math.radians(-10), -math.radians(70), 0)); key(P['elL'], f, (0, -math.radians(60), 0))
            key(P['head'], f, (0, -math.radians(10), math.radians(8) * math.sin(ph))); key(P['body'], f, (0, math.radians(-3), 0), (0, 0, 0.95 + 0.012 * math.sin(ph * 2)))
    elif name == 'emperor_pose':
        P = person('emperor'); face_cam(P, 75); n = 24
        for f in range(n + 1):
            ph = 2 * math.pi * f / n
            key(P['shR'], f, (math.radians(20), -math.radians(25), 0)); key(P['elR'], f, (math.radians(-40), -math.radians(80), 0))
            key(P['shL'], f, (math.radians(-12), -math.radians(15), 0)); key(P['elL'], f, (0, -math.radians(25), 0))
            key(P['head'], f, (0, -math.radians(6), math.radians(10) * math.sin(ph))); key(P['body'], f, (0, math.radians(-4), 0), (0, 0, 0.95 + 0.01 * math.sin(ph)))
    elif name == 'cop_arrest':
        P = person('cop'); face_cam(P, 35); walk(P, n, arms=False)
        for f in range(n + 1):
            key(P['shL'], f, (0, -math.radians(70), 0)); key(P['elL'], f, (0, -math.radians(10), 0))
            key(P['shR'], f, (0, math.radians(20) * math.sin(2 * math.pi * f / n), 0)); key(P['elR'], f, (0, -math.radians(20), 0))
    elif name == 'cop_salute':
        P = person('cop'); face_cam(P, 55); n = 24
        for f in range(n + 1):
            u = min(1.0, f / 8)
            key(P['shR'], f, (math.radians(-60) * u, -math.radians(95) * u, 0)); key(P['elR'], f, (math.radians(-30) * u, -math.radians(125) * u, 0))
            key(P['shL'], f, (0, 0, 0)); key(P['elL'], f, (0, -math.radians(5), 0)); key(P['body'], f, (0, 0, 0), (0, 0, 0.95)); key(P['head'], f, (0, 0, 0))
    elif name == 'crowd_angry':
        P = person('bowler'); face_cam(P, 70); n = 12
        for f in range(n + 1):
            ph = 2 * math.pi * f / n
            key(P['shR'], f, (math.radians(-20), -math.radians(140 + 20 * math.sin(ph)), 0)); key(P['elR'], f, (0, -math.radians(60 + 30 * math.sin(ph)), 0))
            key(P['shL'], f, (0, -math.radians(10), 0)); key(P['elL'], f, (0, -math.radians(30), 0)); key(P['body'], f, (0, math.radians(5), 0), (0, 0, 0.95 + 0.03 * abs(math.sin(ph))))
            key(P['head'], f, (0, math.radians(8) * math.sin(ph), 0))
    elif name == 'ferry':
        root = empty((0, 0, 0)); root.rotation_euler = (0, 0, math.radians(-15)); n = 16
        Mh, Mw, Mk = mat('hull', (0.95, 0.94, 0.9), 0.5), mat('deck', (0.55, 0.38, 0.22), 0.7), mat('dk', (0.12, 0.12, 0.13), 0.5)
        cube((0, 0, 0.5), (8.0, 2.4, 1.0), Mh, root, bevel=0.3); cube((0, 0, 1.4), (5.5, 2.0, 0.9), Mh, root, bevel=0.1); cube((0, 0, 1.92), (5.8, 2.3, 0.12), Mw, root)
        cube((0.5, 0, 2.4), (2.4, 1.4, 0.8), Mh, root, bevel=0.05); cyl((0.5, 0, 3.6), 0.22, 1.8, Mk, root)
        for x in (-2.2, -1.2, -0.2, 0.8, 1.8): cube((x, -1.01, 1.4), (0.5, 0.04, 0.4), mat('glass', (0.1, 0.13, 0.18), 0.1), root)
        for y in (-1.35, 1.35):
            cyl((0, y, 0.9), 1.1, 0.4, mat('box', (0.8, 0.25, 0.2), 0.6), root, rot=(math.pi / 2, 0, 0), verts=32)
        smoke = empty((0.5, 0, 4.6), root)
        for k in range(3): sph((-0.4 * k, 0, 0.3 * k), 0.35 + 0.15 * k, mat('smk', (0.85, 0.85, 0.85), 0.95), smoke)
        for f in range(n + 1): key(smoke, f, (0, 0, 0), (0.5 - 0.3 * (f / n), 0, 4.6 + 0.2 * (f / n)))
        linear_all(); cam(10, tz=1.6, res=(600, 440), elev=32); render(name, n); return
    linear_all(); cam(2.8, tz=1.15, res=(360, 480)); render(name, n)
CH_ASSETS = ['tremont', 'steps', 'guest_walk', 'guest_puzzled', 'jack_worker', 'block', 'crowd_a', 'crowd_b', 'crowd_c', 'wagon_stuck', 'house_roll', 'shopkeeper']
def brick_box(root, x0, x1, y0, y1, z0, h, M):
    cube(((x0 + x1) / 2, (y0 + y1) / 2, z0 + h / 2), (x1 - x0, y1 - y0, h), M, root, bevel=0.05)
def win_grid(root, x0, x1, nx, zs, y, w, h, Mg, Mf, Ms=None):
    for z in zs:
        for i in range(nx):
            x = x0 + (i + 0.5) * (x1 - x0) / nx
            cube((x, y - 0.05, z), (w + 0.4, 0.12, h + 0.4), Mf, root); cube((x, y - 0.1, z), (w, 0.1, h), Mg, root)
            if Ms: cube((x, y - 0.25, z + h / 2 + 0.35), (w + 0.8, 0.4, 0.3), Ms, root)
def label(root, text, loc, size, M, rot=(math.pi / 2, 0, 0)):
    bpy.ops.object.text_add(location=loc, rotation=rot); t = bpy.context.object
    t.data.body = text; t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'; t.data.size = size; t.data.extrude = 0.04; t.parent = root; t.data.materials.append(M); return t
def b_chicago(name):
    reset(); n = 20
    Mb, Mbd, Mst, Mg, Mw = mat('brick', (0.62, 0.3, 0.2), 0.85), mat('brickd', (0.5, 0.24, 0.16), 0.85), mat('stonec', (0.82, 0.78, 0.68), 0.7), mat('glass', (0.1, 0.13, 0.18), 0.1), mat('wframe', (0.95, 0.93, 0.88), 0.6)
    if name == 'tremont':
        root = empty((0, 0, 0)); root.rotation_euler = (0, 0, math.radians(-14))
        brick_box(root, -20, 20, -12, 12, 0, 21, Mb)
        cube((0, -12.05, 21.4), (41.5, 1.2, 0.9), Mst, root); cube((0, 0, 21.9), (41.5, 25.2, 0.3), mat('roofc', (0.3, 0.3, 0.32), 0.7), root)
        for z in (3.6, 7.2, 10.6, 14.0, 17.4): cube((0, -12.06, z - 1.3), (40.2, 0.2, 0.25), Mst, root)
        win_grid(root, -20, 20, 12, (5.2, 8.6, 12.0, 15.4, 18.8), -12, 1.4, 2.2, Mg, Mst, Mst)
        win_grid(root, -20, -4, 5, (1.8,), -12, 1.8, 2.4, Mg, Mst); win_grid(root, 4, 20, 5, (1.8,), -12, 1.8, 2.4, Mg, Mst)
        for side in (-1, 1): win_grid(root, -12, 12, 7, (5.2, 8.6, 12.0, 15.4, 18.8), -12, 1.4, 2.2, Mg, Mst, Mst) if False else None
        cube((0, -12.6, 1.8), (6.0, 1.2, 3.6), Mst, root); cube((0, -13.2, 1.6), (2.6, 0.2, 3.2), mat('doorh', (0.25, 0.12, 0.06), 0.6), root)
        for x in (-2.6, 2.6): cyl((x, -13.4, 2.0), 0.3, 4.0, Mst, root, verts=16)
        cube((0, -13.6, 4.2), (6.6, 1.6, 0.4), Mst, root)
        label(root, 'TREMONT HOUSE', (0, -12.75, 21.4), 1.1, mat('gild', (0.15, 0.12, 0.1), 0.5))
        cam(54, tz=10.5, res=(900, 880), elev=32); render(name, 1); return
    if name == 'steps':
        root = empty((0, 0, 0)); root.rotation_euler = (0, 0, math.radians(-14))
        for k in range(6): cube((0, -0.45 * k, 0.12 + 0.25 * k - 1.35 + 1.35), (5.0, 0.5 + 0.45 * (5 - k), 0.25), Mst, root) if False else cube((0, 0.45 * k, 0.125 + 0.25 * k), (5.0, 2.7 - 0.45 * k, 0.25), Mst, root)
        cam(7, tz=0.9, res=(400, 400), elev=32); render(name, 1); return
    if name == 'block':
        root = empty((0, 0, 0)); root.rotation_euler = (0, 0, math.radians(-10))
        cols = [(0.62, 0.3, 0.2), (0.7, 0.55, 0.38), (0.55, 0.27, 0.2), (0.78, 0.72, 0.6), (0.6, 0.34, 0.24)]
        signs = ['DRY GOODS', 'HATS', 'DRUGS', 'BOOKS', 'GROCER']
        for i in range(5):
            x0 = -30 + i * 12; M = mat('bk%d' % i, cols[i], 0.85); h = 15 + (i % 2) * 1.5
            brick_box(root, x0, x0 + 12, -7, 7, 0, h, M); cube((x0 + 6, -7.05, h + 0.4), (12.3, 0.8, 0.8), Mst, root)
            win_grid(root, x0, x0 + 12, 3, (5.5, 9.0, 12.5), -7, 1.3, 2.0, Mg, Mst, Mst)
            cube((x0 + 6, -7.1, 1.7), (10.4, 0.15, 3.0), Mg, root); cube((x0 + 6, -7.2, 3.5), (11.6, 0.3, 0.9), mat('signb', (0.12, 0.12, 0.14), 0.6), root)
            label(root, signs[i], (x0 + 6, -7.4, 3.5), 0.6, mat('signt', (0.97, 0.85, 0.4), 0.4))
            cube((x0 + 6, -9.5, 3.3), (11.4, 4.5, 0.12), mat('awn%d' % i, ((0.75, 0.2, 0.2), (0.2, 0.45, 0.3), (0.85, 0.75, 0.5))[i % 3], 0.8), root, rot=(math.radians(-14), 0, 0))
        cam(72, tz=7.0, res=(1100, 700), elev=32); render(name, 1); return
    if name in ('guest_walk', 'guest_puzzled', 'shopkeeper', 'crowd_a', 'crowd_b', 'crowd_c'):
        kind = {'guest_walk': 'gent', 'guest_puzzled': 'gent', 'shopkeeper': 'shopkeeper', 'crowd_a': 'bowler', 'crowd_b': 'lady', 'crowd_c': 'lady2'}[name]
        P = person(kind)
        if name == 'guest_walk':
            face_cam(P, 35); bag = cube((0.0, 0.0, -0.34), (0.32, 0.14, 0.24), mat('bag', (0.45, 0.2, 0.12), 0.6), P['elR'], bevel=0.04); walk(P, n)
        elif name == 'guest_puzzled':
            face_cam(P, 70); n = 24
            for f in range(n + 1):
                ph = 2 * math.pi * f / n
                key(P['shR'], f, (math.radians(-30), -math.radians(150), 0)); key(P['elR'], f, (math.radians(10) * math.sin(ph * 3), -math.radians(95), 0))
                key(P['shL'], f, (0, -math.radians(10), 0)); key(P['elL'], f, (0, -math.radians(40), 0))
                key(P['head'], f, (0, -math.radians(22), math.radians(10) * math.sin(ph))); key(P['body'], f, (0, 0, 0), (0, 0, 0.95))
        elif name == 'shopkeeper':
            face_cam(P, 75); cube((0.14, 0, 0.05), (0.03, 0.34, 0.75), mat('apron', (0.97, 0.97, 0.95), 0.8), P['body'])
            for f in range(n + 1):
                ph = 2 * math.pi * f / n
                key(P['shR'], f, (math.radians(-25), -math.radians(150), 0)); key(P['elR'], f, (math.radians(35) * math.sin(ph * 2), -math.radians(25), 0))
                key(P['shL'], f, (0, 0, 0)); key(P['elL'], f, (0, -math.radians(10), 0)); key(P['body'], f, (0, 0, 0), (0, 0, 0.95))
        else:
            face_cam(P, 75 + 10 * ('abc'.index(name[-1]) - 1)); n = 16
            for f in range(n + 1):
                ph = 2 * math.pi * f / n; up = abs(math.sin(ph))
                key(P['shR'], f, (math.radians(-20), -math.radians(150 + 15 * math.sin(ph)), 0)); key(P['elR'], f, (0, -math.radians(15), 0))
                key(P['shL'], f, (math.radians(20), -math.radians(40 if name == 'crowd_b' else 140), 0)); key(P['elL'], f, (0, -math.radians(40), 0))
                key(P['body'], f, (0, 0, 0), (0, 0, 0.95 + 0.07 * up))
        linear_all(); cam(2.8, tz=1.15, res=(360, 480)); render(name, n); return
    if name == 'jack_worker':
        root = empty((0, 0, 0)); n = 24
        jk = empty((0.75, 0, 0), root); Mi = mat('jiron', (0.25, 0.25, 0.27), 0.35, 0.9)
        cyl((0, 0, 0.12), 0.22, 0.24, Mi, jk, r2=0.15); cyl((0, 0, 0.5), 0.07, 0.6, mat('screw', (0.5, 0.5, 0.52), 0.3, 0.9), jk, verts=12)
        hd = empty((0, 0, 0.82), jk); cyl((0, 0, 0), 0.12, 0.12, Mi, hd); cyl((0.45, 0, 0), 0.03, 0.9, Mi, hd, rot=(0, math.pi / 2, 0), verts=12)
        cube((0, 0, 1.0), (1.2, 0.6, 0.25), mat('timber', (0.45, 0.32, 0.18), 0.85), jk, bevel=0.02)
        P = person('worker'); P['root'].parent = root; P['root'].location = (0, 0, -0.1); face_cam(P, 20)
        for f in range(n + 1):
            u = f / n; key(hd, f, (0, 0, math.radians(90) * u))
            push = math.sin(u * math.pi)
            key(P['body'], f, (0, math.radians(25 + 10 * push), 0), (0, 0, 0.8))
            key(P['hipL'], f, (0, -math.radians(60), 0)); key(P['kneeL'], f, (0, math.radians(80), 0)); key(P['hipR'], f, (0, -math.radians(10), 0)); key(P['kneeR'], f, (0, math.radians(30), 0))
            for sd in 'LR': key(P['sh' + sd], f, (0, -math.radians(70 + 25 * push), 0)); key(P['el' + sd], f, (0, -math.radians(20), 0))
        linear_all(); cam(3.2, tz=0.8, res=(400, 420)); render(name, n); return
    if name == 'wagon_stuck':
        root = empty((0, 0, 0)); root.rotation_euler = (0, 0, math.radians(-25)); n = 20
        mud = cube((0, 0, -0.02), (8, 4, 0.1), mat('mudp', (0.33, 0.24, 0.14), 0.25), root, bevel=0.5)
        for (x, y, r) in ((-1.2, 0.6, 0.6), (1.0, -0.9, 0.8), (0.3, 1.2, 0.5)): sph((x, y, 0.02), r, mat('puddle', (0.32, 0.3, 0.22), 0.05), root, (1.6, 1, 0.04))
        w = empty((-1.0, 0, -0.35), root); w.rotation_euler = (math.radians(4), math.radians(-6), 0)
        Mwd = mat('wagonw', (0.5, 0.33, 0.18), 0.7); cube((0, 0, 1.0), (2.4, 1.3, 0.5), Mwd, w, bevel=0.03)
        for x in (-0.8, 0.8):
            for y in (-0.7, 0.7): cyl((x, y, 0.55), 0.55, 0.08, mat('wheel', (0.3, 0.2, 0.1), 0.7), w, rot=(math.pi / 2, 0, 0), verts=24)
        for k in range(5): sph((-0.5 + k * 0.25, 0, 1.35), 0.2, mat('sack', (0.85, 0.8, 0.62), 0.9), w, (1, 1, 0.8))
        cube((1.6, 0, 0.9), (1.4, 0.06, 0.06), Mwd, w)
        h = horse(root, (2.6, 0, -0.25), n)
        for f in range(n + 1): key(h, f, (0, math.radians(-8), 0), (2.6 + 0.05 * math.sin(2 * math.pi * f / n), 0, -0.25))
        linear_all(); cam(7.5, tz=1.0, res=(600, 520), elev=32); render(name, n); return
    if name == 'house_roll':
        root = empty((0, 0, 0)); root.rotation_euler = (0, 0, math.radians(-20)); n = 20
        hs = empty((0, 0, 0.5), root); Mc = mat('clap', (0.88, 0.84, 0.72), 0.8)
        cube((0, 0, 1.6), (4.4, 3.4, 3.2), Mc, hs, bevel=0.03); prism(-2.4, 2.4, 1.9, 3.2, 1.6, mat('shg', (0.32, 0.26, 0.22), 0.9), hs)
        for z in range(12): cube((0, -1.72, 0.2 + z * 0.26), (4.42, 0.04, 0.04), mat('clapd', (0.75, 0.7, 0.58), 0.8), hs)
        cube((-1.0, -1.74, 1.05), (0.9, 0.06, 1.9), mat('doorw', (0.35, 0.18, 0.1), 0.6), hs)
        for x in (0.6, 1.6): cube((x, -1.74, 1.3), (0.7, 0.06, 0.9), Mg, hs)
        for x in (-1.2, 0.4, 1.4): cube((x, -1.74, 2.6), (0.6, 0.06, 0.8), Mg, hs)
        label(hs, 'OPEN', (-1.0, -1.85, 2.25), 0.32, mat('opn', (0.9, 0.2, 0.15), 0.5))
        cube((0, 0, 0.42), (4.8, 3.6, 0.18), mat('sill', (0.45, 0.3, 0.16), 0.8), root)
        for k in range(4):
            lg = empty((-1.8 + k * 1.2, 0, 0.17), root); cyl((0, 0, 0), 0.17, 4.0, mat('logr', (0.42, 0.3, 0.18), 0.85), lg, rot=(math.pi / 2, 0, 0), verts=16)
            for f in range(n + 1): key(lg, f, (0, f / n * 2 * math.pi, 0))
        for hy in (-0.6, 0.6): horse(root, (4.8, hy, 0), n, phase=0.15 if hy > 0 else 0)
        cube((3.4, 0, 0.9), (2.2, 0.06, 0.06), mat('rope', (0.75, 0.65, 0.45), 0.9), root)
        linear_all(); cam(10, tz=1.4, res=(700, 520), elev=32); render(name, n); return
FR_ASSETS = ['settler_walk', 'settler_cheer', 'settler_shrug', 'sevier_letter', 'sevier_wave', 'sevier_run', 'franklin_no', 'taxman_nc', 'taxman_fr',
             'cabin', 'jail', 'corn', 'tobacco', 'jug', 'hides', 'friend_cheer']
def rifle(parent, loc, rot):
    g = empty(loc, parent); g.rotation_euler = rot
    cyl((0, 0, 0.0), 0.028, 0.55, mat('stockw', (0.42, 0.25, 0.12), 0.6), g); cyl((0, 0, 0.62), 0.015, 1.0, mat('barrel', (0.35, 0.36, 0.38), 0.3, 0.9), g)
    return g
def paper(parent, loc, rot=(0, 0, 0), size=(0.02, 0.3, 0.38)):
    g = empty(loc, parent); g.rotation_euler = rot; cube((0, 0, 0), size, mat('paper', (0.96, 0.93, 0.82), 0.8), g)
    for k in range(4): cube((-0.012, 0, 0.12 - k * 0.07), (0.005, size[1] * 0.7, 0.012), mat('inkl', (0.2, 0.18, 0.15), 0.6), g)
    return g
def hold_front(P, f, bob=0.0):
    for sd in 'LR': key(P['sh' + sd], f, (math.radians(-12 if sd == 'L' else 12), -math.radians(55 + bob), 0)); key(P['el' + sd], f, (0, -math.radians(70), 0))
def log_wall(root, x0, x1, y, h, M, along='x'):
    k = 0; z = 0.12
    while z < h:
        if along == 'x': cyl(((x0 + x1) / 2, y, z), 0.12, x1 - x0 + 0.3, M, root, rot=(0, math.pi / 2, 0), verts=12)
        else: cyl((y, (x0 + x1) / 2, z), 0.12, x1 - x0 + 0.3, M, root, rot=(math.pi / 2, 0, 0), verts=12)
        z += 0.23; k += 1
def cabin_body(root, jail=False):
    Ml, Mr = mat('log', (0.45, 0.3, 0.17), 0.85), mat('shingle', (0.3, 0.24, 0.2), 0.9)
    log_wall(root, -1.4, 1.4, -1.0, 1.9, Ml); log_wall(root, -1.4, 1.4, 1.0, 1.9, Ml)
    log_wall(root, -1.0, 1.0, -1.4, 1.9, Ml, along='y'); log_wall(root, -1.0, 1.0, 1.4, 1.9, Ml, along='y')
    prism(-1.65, 1.65, 1.3, 2.0, 1.0, Mr, root)
    cube((1.0, 0.6, 2.4), (0.4, 0.4, 1.4), mat('stone', (0.55, 0.53, 0.5), 0.9), root, bevel=0.03)     # chimney
    if jail:
        cube((0.7, -1.13, 1.2), (0.6, 0.04, 0.45), mat('dark', (0.05, 0.05, 0.05), 0.9), root)
        for x in (0.5, 0.63, 0.77, 0.9): cyl((x, -1.17, 1.2), 0.02, 0.5, mat('bars', (0.25, 0.25, 0.27), 0.3, 0.9), root)
        bpy.ops.object.text_add(location=(0, -1.2, 2.25), rotation=(math.pi / 2, 0, 0)); t = bpy.context.object
        t.data.body = 'JAIL'; t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'; t.data.size = 0.42; t.data.extrude = 0.02; t.parent = root; t.data.materials.append(mat('jailink', (0.95, 0.92, 0.8), 0.5))
    else:
        cube((0.7, -1.13, 1.1), (0.5, 0.04, 0.45), mat('glass', (0.12, 0.16, 0.22), 0.1), root)
    cube((-0.55, -1.12, 0.0), (0.7, 0.04, 0.02), Ml, root)
def b_franklin(name):
    reset(); n = 20
    if name == 'settler_walk':
        P = person('settler'); face_cam(P, 35); rifle(P['shL'], (0.05, 0.05, -0.1), (0, math.radians(-25), 0)); walk(P, n, arms=False)
        for f in range(n + 1):
            key(P['shL'], f, (0, -math.radians(30), 0)); key(P['elL'], f, (0, -math.radians(100), 0))
            key(P['shR'], f, (0, math.radians(25) * math.sin(2 * math.pi * f / n), 0)); key(P['elR'], f, (0, -math.radians(20), 0))
    elif name in ('settler_cheer', 'friend_cheer'):
        P = person('settler' if name == 'settler_cheer' else 'settler2'); face_cam(P, 70); n = 16
        hat_w = empty((0, 0, 0), P['elR'])
        for f in range(n + 1):
            ph = 2 * math.pi * f / n; up = abs(math.sin(ph))
            key(P['shR'], f, (math.radians(-20), -math.radians(160 + 10 * math.sin(ph)), 0)); key(P['elR'], f, (0, -math.radians(10), 0))
            key(P['shL'], f, (math.radians(20), -math.radians(150 - 10 * math.sin(ph)), 0)); key(P['elL'], f, (0, -math.radians(10), 0))
            key(P['body'], f, (0, 0, 0), (0, 0, 0.95 + 0.16 * up)); key(P['hipL'], f, (0, -math.radians(20) * up, 0)); key(P['kneeL'], f, (0, math.radians(30) * up, 0))
            key(P['hipR'], f, (0, -math.radians(20) * up, 0)); key(P['kneeR'], f, (0, math.radians(30) * up, 0))
    elif name == 'settler_shrug':
        P = person('settler2'); face_cam(P, 80); n = 24
        for f in range(n + 1):
            ph = 2 * math.pi * f / n; s_ = math.sin(ph)
            for sd in 'LR': key(P['sh' + sd], f, (math.radians(-55 if sd == 'L' else 55), -math.radians(20), 0)); key(P['el' + sd], f, (math.radians(-60 if sd == 'L' else 60), -math.radians(70), 0))
            key(P['head'], f, (0, 0, math.radians(40) * s_)); key(P['body'], f, (0, 0, 0), (0, 0, 0.95 + 0.02 * abs(s_)))
            key(P['neck'], f, None, (0, 0, 0.62 - 0.03 * abs(math.cos(ph))))
    elif name == 'sevier_letter':
        P = person('sevier'); face_cam(P, 50); n = 24
        paper(P['elR'], (0.08, 0.1, -0.33), (0, 0, math.radians(-30)))
        for f in range(n + 1):
            ph = 2 * math.pi * f / n
            key(P['shR'], f, (math.radians(10), -math.radians(70 + 8 * math.sin(ph)), 0)); key(P['elR'], f, (0, -math.radians(60), 0))
            key(P['shL'], f, (0, -math.radians(10), 0)); key(P['elL'], f, (0, -math.radians(50), 0))
            key(P['head'], f, (0, math.radians(6) * math.sin(ph * 2), math.radians(5) * math.sin(ph))); key(P['body'], f, (0, 0, 0), (0, 0, 0.95))
    elif name == 'sevier_wave':
        P = person('sevier'); face_cam(P, 75); n = 20
        for f in range(n + 1):
            ph = 2 * math.pi * f / n
            key(P['shR'], f, (math.radians(-25), -math.radians(150), 0)); key(P['elR'], f, (math.radians(35) * math.sin(ph * 2), -math.radians(25), 0))
            key(P['shL'], f, (0, 0, 0)); key(P['elL'], f, (0, -math.radians(10), 0)); key(P['body'], f, (0, 0, 0), (0, 0, 0.95 + 0.012 * math.sin(ph)))
            key(P['head'], f, (0, -math.radians(4), math.radians(6) * math.sin(ph)))
    elif name == 'sevier_run':
        P = person('sevier'); face_cam(P, 30); n = 14; walk(P, n, run=True)
    elif name == 'franklin_no':
        P = person('franklin'); face_cam(P, 110); n = 24
        paper(P['elL'], (0.1, -0.12, -0.33), (0, 0, math.radians(30)))
        for f in range(n + 1):
            ph = 2 * math.pi * f / n
            key(P['shL'], f, (math.radians(-10), -math.radians(70), 0)); key(P['elL'], f, (0, -math.radians(60), 0))
            key(P['shR'], f, (math.radians(30), -math.radians(35 + 8 * math.sin(ph)), 0)); key(P['elR'], f, (math.radians(-30), -math.radians(80), 0))
            key(P['head'], f, (0, math.radians(8), math.radians(22) * math.sin(ph * 2))); key(P['body'], f, (0, math.radians(-4), 0), (0, 0, 0.95))
    elif name in ('taxman_nc', 'taxman_fr'):
        P = person('tax_nc' if name == 'taxman_nc' else 'tax_fr'); face_cam(P, 35); paper(P['elR'], (0.12, 0.0, -0.32), (0, math.radians(-60), 0), (0.02, 0.24, 0.3))
        walk(P, n, arms=False)
        for f in range(n + 1):
            key(P['shR'], f, (0, -math.radians(80), 0)); key(P['elR'], f, (0, -math.radians(10), 0))
            key(P['shL'], f, (0, math.radians(20) * math.sin(2 * math.pi * f / n), 0)); key(P['elL'], f, (0, -math.radians(20), 0))
    elif name in ('cabin', 'jail'):
        root = empty((0, 0, 0)); root.rotation_euler = (0, 0, math.radians(-18)); cabin_body(root, jail=name == 'jail')
        door = empty((-0.85, -1.12, 0.0), root); cube((0.3, -0.02, 0.8), (0.6, 0.07, 1.6), mat('door', (0.3, 0.17, 0.08), 0.7), door, bevel=0.02)
        cube((0.3, -0.07, 1.1), (0.5, 0.03, 0.08), mat('iron2', (0.15, 0.15, 0.16), 0.4, 0.8), door); cube((0.3, -0.07, 0.45), (0.5, 0.03, 0.08), mat('iron2', (0.15, 0.15, 0.16), 0.4, 0.8), door)
        if name == 'jail':
            n = 24
            for f in range(n + 1): u = max(0.0, min(1.0, (f - 4) / 8)); u = 1 - (1 - u) ** 3; key(door, f, (0, 0, -math.radians(110) * u) if f < 12 else (0, 0, -math.radians(110) - math.radians(6) * math.sin((f - 12) / 12 * math.pi)))
            linear_all(); cam(5.2, tz=1.4, res=(560, 600), elev=32); render(name, n)
        else:
            cam(5.2, tz=1.4, res=(560, 600), elev=32); render(name, 1)
        return
    elif name in ('corn', 'tobacco', 'jug', 'hides'):
        root = empty((0, 0, 0)); n = 24
        if name == 'corn':
            Mb = mat('basket', (0.6, 0.45, 0.25), 0.9); cyl((0, 0, 0.25), 0.42, 0.5, Mb, root, r2=0.5, verts=32)
            for k in range(6): cyl((0, 0, 0.05 + k * 0.08), 0.43 + k * 0.012, 0.03, mat('weave', (0.45, 0.32, 0.17), 0.9), root, verts=32)
            import random; random.seed(2)
            for i in range(11):
                a_ = i * 2.4; r_ = 0.12 + 0.22 * ((i * 7) % 5) / 5; g = empty((math.cos(a_) * r_, math.sin(a_) * r_, 0.55), root); g.rotation_euler = (math.radians(random.uniform(-40, 40)), math.radians(random.uniform(-40, 40)), 0)
                sph((0, 0, 0.12), 0.07, mat('cob', (0.98, 0.78, 0.15), 0.5), g, (1, 1, 2.4)); sph((0, 0.03, 0.0), 0.06, mat('husk', (0.75, 0.8, 0.45), 0.8), g, (0.7, 1, 2.0))
        elif name == 'tobacco':
            for k in range(7):
                g = empty((0, 0, 0.9), root); g.rotation_euler = (math.radians(-20 + k * 7), math.radians(-25 + k * 8), math.radians(k * 50))
                sph((0, 0, -0.38), 0.13, mat('leaf' + str(k % 2), (0.62, 0.42, 0.16) if k % 2 else (0.5, 0.32, 0.12), 0.8), g, (1.3, 0.25, 3.2))
            cyl((0, 0, 0.92), 0.07, 0.12, mat('twine', (0.8, 0.72, 0.5), 0.9), root, verts=16)
            cyl((0, 0, 1.2), 0.012, 0.5, mat('twine', (0.8, 0.72, 0.5), 0.9), root, verts=8)
        elif name == 'jug':
            Mj = mat('crock', (0.78, 0.7, 0.55), 0.35); sph((0, 0, 0.45), 0.4, Mj, root, (1, 1, 1.15)); cyl((0, 0, 0.95), 0.12, 0.3, Mj, root, r2=0.09)
            cyl((0, 0, 0.6), 0.405, 0.18, mat('glazeb', (0.42, 0.25, 0.12), 0.3), root, verts=32); cyl((0, 0, 1.13), 0.075, 0.08, mat('cork', (0.65, 0.48, 0.3), 0.9), root, verts=16)
            h_ = empty((0.25, 0, 0.9), root); cyl((0, 0, 0), 0.15, 0.04, Mj, h_, rot=(math.pi / 2, 0, 0), verts=24)
            for k in range(6): sph((0.5 + 0.16 * (k % 3), -0.2 + 0.22 * (k // 3), 0.1), 0.1, mat('apple', (0.8, 0.12, 0.1), 0.35), root)
        else:
            Mh, Md = mat('hide', (0.6, 0.42, 0.25), 0.9), mat('hided', (0.48, 0.32, 0.18), 0.9)
            for k in range(6):
                g = empty((0.03 * (k % 2), 0.02 * k, 0.06 + k * 0.08), root); g.rotation_euler = (0, 0, math.radians(k * 17))
                sph((0, 0, 0), 0.6, Mh if k % 2 else Md, g, (1.0, 0.7, 0.06))
                for x, y in ((0.5, 0.35), (0.5, -0.35), (-0.5, 0.35), (-0.5, -0.35)): sph((x, y, 0), 0.12, Mh if k % 2 else Md, g, (1.4, 0.8, 0.4))
            for x in (-0.22, 0.22): cube((x, 0, 0.33), (0.05, 0.9, 0.06), mat('twine', (0.8, 0.72, 0.5), 0.9), root, bevel=0.01)
        for f in range(n + 1): key(root, f, (0, 0, math.radians(14) * math.sin(2 * math.pi * f / n)))
        linear_all(); cam(1.9, tz=0.55, res=(300, 300), elev=32); render(name, n); return
    linear_all(); cam(2.8, tz=1.15, res=(360, 480)); render(name, n)

def b_roman(n=72, only=None):
    """NASA's Nancy Grace Roman Space Telescope (simplified, self-made): silver barrel with tilted aperture cover,
    a 3-panel solar-array sunshield on one side, gold-foil hexagonal spacecraft bus with a high-gain dish."""
    sc = reset()
    for o in list(bpy.data.objects):
        if o.type == 'MESH': bpy.data.objects.remove(o)   # no ground in space
    sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0.25
    root = empty((0, 0, 0)); body = empty((0, 0, 0), root); body.rotation_euler = (math.radians(-10), math.radians(62), 0)
    Ms, Mw, Mg, Mk = mat('silver', (0.86, 0.87, 0.9), 0.32, 0.6), mat('white', (0.95, 0.95, 0.94), 0.5), mat('gold', (0.95, 0.7, 0.25), 0.28, 0.9), mat('dark', (0.1, 0.1, 0.12), 0.6)
    Mc, Mf = mat('cell', (0.08, 0.13, 0.35), 0.2, 0.4), mat('frame', (0.75, 0.76, 0.8), 0.4, 0.5)
    cyl((0, 0, 2.95), 1.25, 4.3, Ms, body, verts=48)                       # telescope barrel
    for z in (1.0, 2.3, 3.6, 4.9): cyl((0, 0, z), 1.28, 0.08, Mw, body, verts=48)
    cyl((0, 0, 5.12), 1.3, 0.06, Mk, body, verts=48)                        # aperture rim
    lid = empty((0, 1.25, 5.15), body); lid.rotation_euler = (math.radians(-62), 0, 0)
    cyl((0, -1.3, 0), 1.32, 0.08, Mw, lid, verts=48)                        # deployable aperture cover, opened
    cube((0, 0, 0.2), (2.4, 2.4, 1.2), Mg, body, bevel=0.05)               # spacecraft bus (gold foil)
    for a in range(6): cube((math.cos(a * math.pi / 3) * 1.25, math.sin(a * math.pi / 3) * 1.25, 0.2), (0.12, 0.6, 1.0), Mg, body, rot=(0, 0, a * math.pi / 3))
    dish = empty((0, -1.5, -0.2), body); dish.rotation_euler = (math.radians(120), 0, 0)
    cyl((0, 0, 0), 0.55, 0.12, Mw, dish, verts=32, r2=0.2); cyl((0, 0, 0.3), 0.03, 0.5, Mk, dish, verts=8)
    for i, (x, rz) in enumerate(((-1.55, -0.35), (0, 0), (1.55, 0.35))):        # sunshield / solar array panels
        pnl = empty((0, 1.33, 2.9), body); pnl.rotation_euler = (0, 0, rz)
        cube((x * 0.95, 0.12 * abs(x), 0), (1.45, 0.06, 4.6), Mf, pnl); cube((x * 0.95, 0.12 * abs(x) - 0.04, 0), (1.35, 0.03, 4.5), Mc, pnl)
        for zz in (-1.6, -0.8, 0.0, 0.8, 1.6): cube((x * 0.95, 0.12 * abs(x) - 0.06, zz), (1.36, 0.01, 0.025), Mf, pnl)
    for f in range(n + 1): key(root, f, (0, 0, 2 * math.pi * f / n))
    linear_all(); cam(12.5, tz=1.8, res=(760, 720), elev=20); render('roman', n)
if argv[0] in ('roman', 'roman_test'): b_roman(72 if argv[0] == 'roman' else 4); print('ASSET_DONE roman'); sys.exit(0)
ASSETS = ['soldier_sign', 'soldier_walk', 'soldier_protest', 'congress_run', 'official_no', 'carriage', 'indep_hall', 'nassau_hall', 'capitol', 'suitcase']
for nm in (ASSETS if argv[0] == 'all' else argv): build(nm); print('ASSET_DONE', nm)
