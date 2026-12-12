"""Stylized 'toy-real' dromedary camel, built from code (skin-modifier body + armature), plus meerkat and props.
Import inside Blender:  import camel; C = camel.build()   -> dict with rig, body, hump, eyelids, jaw ..."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Euler


def mat(name, col, rough=0.55, sheen=0.0, metal=0.0, coat=0.0, emit=None, noise=0.0, ncol=None, nscale=6.0, bump=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Coat Weight'].default_value = coat
    if emit: b.inputs['Emission Color'].default_value = (*emit[0], 1); b.inputs['Emission Strength'].default_value = emit[1]
    if noise or bump:
        tc = t.nodes.new('ShaderNodeTexCoord'); nz = t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = nscale; nz.inputs['Detail'].default_value = 4
        t.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        if noise:
            mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['Factor'].default_value = noise
            mr = t.nodes.new('ShaderNodeMapRange'); t.links.new(nz.outputs[0], mr.inputs[0]); mr.inputs[1].default_value = 0.35; mr.inputs[2].default_value = 0.65
            mx.inputs[6].default_value = (*col, 1); mx.inputs[7].default_value = (*(ncol or col), 1)
            m2 = t.nodes.new('ShaderNodeMix'); m2.data_type = 'RGBA'; t.links.new(mr.outputs[0], m2.inputs['Factor'])
            m2.inputs[6].default_value = (*col, 1); m2.inputs[7].default_value = (*(ncol or col), 1); t.links.new(m2.outputs[2], b.inputs['Base Color'])
        if bump:
            bp = t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.02
            nz2 = t.nodes.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = nscale * 14; t.links.new(tc.outputs['Object'], nz2.inputs['Vector'])
            t.links.new(nz2.outputs[0], bp.inputs['Height']); t.links.new(bp.outputs[0], b.inputs['Normal'])
    return m


FUR = None


def materials():
    global FUR, FUR_D, EYE, EYEW, NOSE, MOUTH, HOOF, LID
    FUR = mat('fur', (0.62, 0.38, 0.17), 0.62, sheen=0.5, noise=1.0, ncol=(0.72, 0.47, 0.24), nscale=3.0, bump=0.08)
    FUR_D = mat('fur_d', (0.55, 0.36, 0.2), 0.7, sheen=0.5)
    LID = mat('lid', (0.6, 0.37, 0.17), 0.6, sheen=0.4)
    EYE = mat('eye', (0.02, 0.015, 0.01), 0.05, coat=1.0)
    EYEW = mat('eyew', (0.95, 0.93, 0.9), 0.3)
    NOSE = mat('nose', (0.25, 0.15, 0.1), 0.5)
    MOUTH = mat('mouth', (0.45, 0.12, 0.12), 0.4)
    HOOF = mat('hoof', (0.3, 0.24, 0.2), 0.6)


def link(o):
    bpy.context.scene.collection.objects.link(o); return o


def skin_object(name, verts, edges, radii, subdiv=2):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, edges, []); o = link(bpy.data.objects.new(name, me))
    sk = o.modifiers.new('skin', 'SKIN'); sk.use_smooth_shade = True
    for i, r in enumerate(radii): o.data.skin_vertices[0].data[i].radius = r
    o.data.skin_vertices[0].data[0].use_root = True
    sd = o.modifiers.new('sub', 'SUBSURF'); sd.levels = subdiv; sd.render_levels = subdiv
    return o


def sphere(name, loc, r, m, scale=(1, 1, 1), seg=32, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=r, location=loc); o = bpy.context.object; o.name = name
    o.scale = scale; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    if parent: o.parent = parent; o.matrix_parent_inverse = parent.matrix_world.inverted()
    return o


# camel skeleton: x forward, z up, y left. Height to shoulder ~1.9 m
P = {
    'hip': (-0.78, 0, 1.52), 'mid': (-0.1, 0, 1.6), 'sho': (0.55, 0, 1.58), 'chest': (0.82, 0, 1.36),
    'n1': (1.02, 0, 1.4), 'n2': (1.28, 0, 1.46), 'n3': (1.44, 0, 1.7), 'n4': (1.5, 0, 1.96), 'skull': (1.56, 0, 2.14),
    'snout': (1.9, 0, 2.08),
    'tail0': (-0.98, 0, 1.5), 'tail1': (-1.06, 0, 1.12), 'tail2': (-1.04, 0, 0.92),
}
LEGS = {'FL': (0.62, 0.24), 'FR': (0.62, -0.24), 'BL': (-0.66, 0.24), 'BR': (-0.66, -0.24)}


def build(loc=(0, 0, 0), rot=0.0, name='camel'):
    materials()
    v = []; e = []; rad = []; idx = {}
    def add(k, p, r):
        idx[k] = len(v); v.append(p); rad.append(r)
    add('hip', P['hip'], (0.5, 0.44)); add('mid', P['mid'], (0.56, 0.5)); add('sho', P['sho'], (0.52, 0.44)); add('chest', P['chest'], (0.42, 0.36))
    add('n1', P['n1'], (0.3, 0.27)); add('n2', P['n2'], (0.22, 0.21)); add('n3', P['n3'], (0.17, 0.17)); add('n4', P['n4'], (0.16, 0.16))
    add('skull', P['skull'], (0.12, 0.12)); add('snout', P['snout'], (0.05, 0.05))
    add('tail0', P['tail0'], (0.06, 0.06)); add('tail1', P['tail1'], (0.035, 0.035)); add('tail2', P['tail2'], (0.05, 0.03))
    for a, b in (('hip', 'mid'), ('mid', 'sho'), ('sho', 'chest'), ('chest', 'n1'), ('n1', 'n2'), ('n2', 'n3'), ('n3', 'n4'), ('n4', 'skull'),
                 ('skull', 'snout'), ('hip', 'tail0'), ('tail0', 'tail1'), ('tail1', 'tail2')):
        e.append((idx[a], idx[b]))
    for k, (x, y) in LEGS.items():
        top = 'sho' if k[0] == 'F' else 'hip'; front = k[0] == 'F'
        add(k + '0', (x, y, 1.22), (0.24, 0.2)); add(k + '1', (x + (0.03 if front else 0.06), y, 0.84), (0.12, 0.11))
        add(k + '2', (x + (0.0 if front else -0.02), y, 0.5), (0.1, 0.1)); add(k + '3', (x + 0.02, y, 0.12), (0.075, 0.075)); add(k + '4', (x + 0.08, y, 0.04), (0.12, 0.1))
        e += [(idx[top], idx[k + '0']), (idx[k + '0'], idx[k + '1']), (idx[k + '1'], idx[k + '2']), (idx[k + '2'], idx[k + '3']), (idx[k + '3'], idx[k + '4'])]
    body = skin_object(name + '_body', v, e, rad); body.data.materials.append(FUR)
    # armature from the skin (one bone per edge, weights included)
    for o in bpy.context.selected_objects: o.select_set(False)
    body.select_set(True); bpy.context.view_layer.objects.active = body
    bpy.ops.object.skin_armature_create(modifier='skin')
    arms = [o for o in bpy.data.objects if o.type == 'ARMATURE']
    print('ARMS', [o.name for o in arms], [m.type for m in body.modifiers])
    rig = arms[-1]
    rig.name = name + '_rig'; body.select_set(False)
    # name bones by the skeleton key nearest their tail
    keypos = {k: Vector(v[i]) for k, i in idx.items()}
    B = {}
    for bn in rig.data.bones:
        k = min(keypos, key=lambda kk: (keypos[kk] - bn.tail_local).length); B[k] = bn.name
    head_bone = B['skull']; snout_bone = head_bone
    hv = [tuple(Vector(P['n4']) * 0.55 + Vector(P['skull']) * 0.45), P['skull'], P['snout']]
    head = skin_object(name + '_head', hv, [(0, 1), (1, 2)], [(0.15, 0.15), (0.21, 0.19), (0.155, 0.14)]); head.data.materials.append(FUR)
    # --- head details parented to the skull/snout bones
    def bone_parent(o, bone):
        o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = bone
        pb = rig.pose.bones[bone]; M = rig.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.length, 0))
        o.matrix_parent_inverse = M.inverted()
    parts = {}
    bone_parent(head, head_bone); parts['head'] = head
    sx, sz = P['skull'][0], P['skull'][2]
    for sgn, s in ((1, 'L'), (-1, 'R')):
        eye = sphere(f'eye{s}', (sx + 0.08, sgn * 0.165, sz + 0.06), 0.058, EYE, seg=24); bone_parent(eye, head_bone)
        hl = sphere(f'eyehl{s}', (sx + 0.122, sgn * 0.2, sz + 0.09), 0.014, EYEW, seg=12); bone_parent(hl, head_bone)
        lid = sphere(f'lid{s}', (sx + 0.08, sgn * 0.167, sz + 0.06), 0.066, LID, scale=(1, 1, 1), seg=24); bone_parent(lid, head_bone)
        lid['open_z'] = 0.0; parts['lid' + s] = lid
        # lid = upper half shell: delete the lower half so scaling z down 'opens' it
        bm = bmesh.new(); bm.from_mesh(lid.data); bmesh.ops.delete(bm, geom=[vv for vv in bm.verts if vv.co.z < 0.012], context='VERTS'); bm.to_mesh(lid.data); bm.free()
        ear = sphere(f'ear{s}', (sx - 0.1, sgn * 0.11, sz + 0.09), 0.045, FUR, scale=(0.6, 0.45, 1.15), seg=16); ear.rotation_euler = (sgn * -0.5, -0.4, 0); bone_parent(ear, head_bone)
        parts['ear' + s] = ear
        nos = sphere(f'nos{s}', (P['snout'][0] + 0.115, sgn * 0.055, P['snout'][2] + 0.06), 0.024, NOSE, scale=(0.6, 1.4, 0.5), seg=12); bone_parent(nos, snout_bone)
    # lower jaw (opens for drinking / burp / can launch)
    jaw = sphere('jaw', (P['snout'][0] - 0.11, 0, P['snout'][2] - 0.085), 0.08, FUR, scale=(1.4, 0.85, 0.45), seg=24); bone_parent(jaw, snout_bone)
    mouth = sphere('mouthin', (P['snout'][0] - 0.1, 0, P['snout'][2] - 0.07), 0.055, MOUTH, scale=(1.4, 0.75, 0.3), seg=16); bone_parent(mouth, snout_bone)
    parts['jaw'] = jaw; parts['mouth'] = mouth
    # hooves darker: small pads under feet
    for k, (x, y) in LEGS.items():
        pad = sphere('pad' + k, (x + 0.08, y, 0.035), 0.11, HOOF, scale=(1.2, 0.9, 0.35), seg=16); bone_parent(pad, B[k + '4'])
    # hump: separate smooth object on the back (so it can go x-ray / open as a vending machine)
    hump = sphere('hump', (-0.1, 0, 1.9), 0.5, FUR, scale=(1.35, 0.86, 0.86), seg=64)
    hump.parent = rig; hump.parent_type = 'BONE'; hump.parent_bone = B['mid']
    pb = rig.pose.bones[B['mid']]; hump.matrix_parent_inverse = (rig.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.length, 0))).inverted()
    parts['hump'] = hump
    root = bpy.data.objects.new(name, None); link(root); rig.parent = root; body.parent = rig
    root.location = loc; root.rotation_euler = (0, 0, rot)
    return dict(root=root, rig=rig, body=body, B=B, parts=parts)


def pose_rot(rig, bone, axis, ang, f=None):
    pb = rig.pose.bones[bone]; pb.rotation_mode = 'XYZ'
    r = list(pb.rotation_euler); r['XYZ'.index(axis)] = ang; pb.rotation_euler = r
    if f is not None: pb.keyframe_insert('rotation_euler', frame=f)


def key_bone(rig, bone, f, x=0.0, y=0.0, z=0.0):
    pb = rig.pose.bones[bone]; pb.rotation_mode = 'XYZ'; pb.rotation_euler = (x, y, z); pb.keyframe_insert('rotation_euler', frame=f)


def blink(lid_objs, frames, close=3, hold=2):
    """eyelid: scale z 0.25 (open, lid folded up) -> 1.0 (closed)"""
    for lid in lid_objs:
        lid.scale.z = 0.25; lid.keyframe_insert('scale', frame=0)
        for f in frames:
            for df, s in ((-1, 0.25), (close, 1.0), (close + hold, 1.0), (close * 2 + hold, 0.25)):
                lid.scale.z = s; lid.keyframe_insert('scale', frame=max(0, f + df))


# ------------------------------------------------------------ meerkat (stylized)
def meerkat(loc, rot=0.0):
    tan = mat('mk', (0.72, 0.58, 0.4), 0.65, sheen=0.5, noise=0.6, ncol=(0.8, 0.68, 0.5), nscale=8)
    dark = mat('mkd', (0.15, 0.1, 0.07), 0.6)
    root = link(bpy.data.objects.new('meerkat', None)); root.location = loc; root.rotation_euler = (0, 0, rot)
    v = [(0, 0, 0.05), (0, 0, 0.22), (0.01, 0, 0.4), (0.02, 0, 0.52), (0.07, 0, 0.56),
         (0.0, 0.05, 0.05), (0.0, -0.05, 0.05), (0.05, 0.06, 0.38), (0.08, 0.06, 0.3), (0.05, -0.06, 0.38), (0.08, -0.06, 0.3),
         (-0.04, 0, 0.08), (-0.14, 0, 0.02), (-0.24, 0, 0.0)]
    e = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 5), (0, 6), (2, 7), (7, 8), (2, 9), (9, 10), (0, 11), (11, 12), (12, 13)]
    r = [(0.07, 0.07), (0.075, 0.075), (0.055, 0.055), (0.05, 0.05), (0.03, 0.03), (0.03, 0.03), (0.03, 0.03), (0.018, 0.018), (0.016, 0.016),
         (0.018, 0.018), (0.016, 0.016), (0.03, 0.03), (0.02, 0.02), (0.008, 0.008)]
    b = skin_object('mk_body', v, e, r); b.data.materials.append(tan); b.parent = root
    for sg in (1, -1):
        sphere('mkpatch', (0.045, sg * 0.032, 0.535), 0.018, dark, scale=(0.6, 1, 1.4), seg=12, parent=root)
        sphere('mkeye', (0.058, sg * 0.034, 0.538), 0.009, mat('mke', (0.01, 0.01, 0.01), 0.05, coat=1), seg=12, parent=root)
        sphere('mkear', (0.0, sg * 0.045, 0.56), 0.016, dark, scale=(0.6, 0.5, 1), seg=10, parent=root)
    sphere('mknose', (0.1, 0, 0.552), 0.01, dark, seg=10, parent=root)
    return root


# ------------------------------------------------------------ props
def soda_can(name, col=(0.85, 0.08, 0.06)):
    body = mat(name + 'm', col, 0.25, metal=0.6, coat=0.6)
    al = mat(name + 'a', (0.8, 0.8, 0.82), 0.25, metal=1.0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.033, depth=0.12); c = bpy.context.object; c.name = name; c.data.materials.append(body)
    for p in c.data.polygons: p.use_smooth = abs(p.normal.z) < 0.5
    bv = c.modifiers.new('b', 'BEVEL'); bv.width = 0.006; bv.segments = 3
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.03, depth=0.012, location=(0, 0, 0.062)); t = bpy.context.object; t.data.materials.append(al); t.parent = c
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.0336, depth=0.032, location=(0, 0, 0.005)); band = bpy.context.object
    band.data.materials.append(mat(name + 'w', (0.98, 0.97, 0.95), 0.3, coat=0.5)); band.parent = c
    for p in band.data.polygons: p.use_smooth = abs(p.normal.z) < 0.5
    return c
