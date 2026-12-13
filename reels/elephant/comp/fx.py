"""Reusable fire / explosion FX (Blender 4.2 Mantaflow gas + debris + fire light).
boom(): the punch shot - a gasoline jet hits a lit grill, a fireball rolls into a parked pickup, the pickup blows up
(swapped to its burnt/ruined twin), debris and sparks fly, the grill is knocked over.
Everything is keyed in shot time (frame 0 = shot start); escene shifts keys if a pre-roll is needed."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Euler

IGN = 20          # gasoline reaches the grill -> whoosh
BLAST = 40        # pickup explodes


def _mat_fire():
    m = bpy.data.materials.new('fire_smoke'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    for n in list(N):
        if n.type != 'OUTPUT_MATERIAL': N.remove(n)
    out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
    pv = N.new('ShaderNodeVolumePrincipled'); L.new(pv.outputs[0], out.inputs['Volume'])
    pv.inputs['Color'].default_value = (0.025, 0.023, 0.022, 1); pv.inputs['Absorption Color'].default_value = (0.02, 0.02, 0.02, 1)
    ad = N.new('ShaderNodeAttribute'); ad.attribute_name = 'density'
    md = N.new('ShaderNodeMath'); md.operation = 'MULTIPLY'; md.inputs[1].default_value = float(os.environ.get('SMOKE_K', 20.0))
    L.new(ad.outputs['Fac'], md.inputs[0]); L.new(md.outputs[0], pv.inputs['Density'])
    af = N.new('ShaderNodeAttribute'); af.attribute_name = 'flame'
    cr = N.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
    e[0].position = 0.0; e[0].color = (0, 0, 0, 1); e[1].position = 1.0; e[1].color = (1.0, 0.42, 0.05, 1)
    el = e.new(0.25); el.color = (0.55, 0.04, 0.0, 1); el2 = e.new(0.6); el2.color = (1.0, 0.18, 0.0, 1)
    L.new(af.outputs['Fac'], cr.inputs[0]); L.new(cr.outputs[0], pv.inputs['Emission Color'])
    ms = N.new('ShaderNodeMath'); ms.operation = 'MULTIPLY'; ms.inputs[1].default_value = float(os.environ.get('FLAME_K', 60.0))
    pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = float(os.environ.get('FLAME_P', 4.0))
    L.new(af.outputs['Fac'], pw.inputs[0]); L.new(pw.outputs[0], ms.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2; nz.inputs['Detail'].default_value = 8; nz.inputs['Roughness'].default_value = 0.65
    nr = N.new('ShaderNodeMapRange'); nr.inputs['From Min'].default_value = 0.3; nr.inputs['From Max'].default_value = 0.7
    nr.inputs['To Min'].default_value = 0.15; nr.inputs['To Max'].default_value = 1.6; L.new(nz.outputs['Fac'], nr.inputs['Value'])
    m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; L.new(ms.outputs[0], m2.inputs[0]); L.new(nr.outputs[0], m2.inputs[1])
    L.new(m2.outputs[0], pv.inputs['Emission Strength'])
    return m


def _cube(name, loc, size):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True); return o


def _ico(name, loc, r):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=r, subdivisions=2, location=loc); o = bpy.context.object; o.name = name; return o


def _flow(o, kind='FIRE', fuel=1.0, temp=1.0, vel=None, surf=0.4, smoke=1.0):
    md = o.modifiers.new('flow', 'FLUID'); md.fluid_type = 'FLOW'; fs = md.flow_settings
    fs.flow_type = kind; fs.flow_behavior = 'INFLOW'; fs.flow_source = 'MESH'; fs.surface_distance = surf
    fs.fuel_amount = fuel; fs.temperature = temp; fs.density = smoke
    if vel is not None:
        fs.use_initial_velocity = True; fs.velocity_coord = vel; fs.velocity_factor = 0.0
    o.hide_render = True; o.display_type = 'WIRE'
    return fs


def _scale_keys(o, keys):
    for f, s in keys:
        o.scale = (s, s, s); o.keyframe_insert('scale', frame=f)
    if o.animation_data:
        for fc in o.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'CONSTANT'


def domain(sc, lo, hi, res, cache):
    c = (Vector(lo) + Vector(hi)) / 2; sz = Vector(hi) - Vector(lo)
    d = _cube('fire_domain', c, sz)
    d.data.materials.append(_mat_fire())
    return d


def domain_mod(d, res, cache):
    md = d.modifiers.new('fluid', 'FLUID'); md.fluid_type = 'DOMAIN'; ds = md.domain_settings
    ds.domain_type = 'GAS'; ds.resolution_max = res; ds.cache_directory = cache; ds.cache_type = 'ALL'
    ds.use_adaptive_domain = False; ds.alpha = 1.0; ds.beta = 1.6; ds.vorticity = 0.35
    ds.burning_rate = 0.85; ds.flame_smoke = 1.4; ds.flame_vorticity = 0.6; ds.flame_ignition = 1.25; ds.flame_max_temp = 3.0
    ds.use_dissolve_smoke = True; ds.dissolve_speed = 70; ds.use_dissolve_smoke_log = True
    ds.time_scale = 1.0; ds.cfl_condition = 4.0
    return d


def fire_light(sc, loc, keys):
    L = bpy.data.lights.new('firelight', 'POINT'); L.color = (1.0, 0.45, 0.12); L.shadow_soft_size = 1.2
    o = bpy.data.objects.new('firelight', L); sc.collection.objects.link(o); o.location = loc
    r = random.Random(5)
    for f, e in keys:
        L.energy = e * (0.85 + 0.3 * r.random()); L.keyframe_insert('energy', frame=f)
    return o


def debris(sc, center, f0, n=160, seed=3, speed=7.0):
    """burst of dark chunks + glass bits from center at f0 (keyed ballistic, bounce once)"""
    r = random.Random(seed)
    char = bpy.data.materials.new('char'); char.use_nodes = True; p = char.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (0.03, 0.025, 0.02, 1); p.inputs['Roughness'].default_value = 0.8
    p.inputs['Emission Color'].default_value = (1.0, 0.35, 0.05, 1); p.inputs['Emission Strength'].default_value = 0.0
    ember = char.copy(); ember.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 25.0
    glass = bpy.data.materials.new('shard'); glass.use_nodes = True; g = glass.node_tree.nodes['Principled BSDF']
    g.inputs['Transmission Weight'].default_value = 1.0; g.inputs['Roughness'].default_value = 0.05
    for i in range(n):
        kind = r.random(); s = r.uniform(0.03, 0.14) if kind < 0.55 else r.uniform(0.015, 0.04)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -50)); o = bpy.context.object; o.name = f'deb{i}'
        o.scale = (s * r.uniform(0.6, 1.8), s * r.uniform(0.4, 1.2), s * r.uniform(0.15, 0.6))
        o.data.materials.append(char if kind < 0.55 else (ember if kind < 0.8 else glass))
        v = Vector((r.gauss(0, 1), r.gauss(0, 1), abs(r.gauss(1.1, 0.6)))).normalized() * speed * r.uniform(0.4, 1.2)
        p0 = Vector(center) + Vector((r.uniform(-1.2, 1.2), r.uniform(-0.6, 0.6), r.uniform(0.2, 1.0)))
        av = Vector((r.uniform(-12, 12), r.uniform(-12, 12), r.uniform(-12, 12)))
        o.location = (p0.x, p0.y, -50); o.keyframe_insert('location', frame=f0 - 1)
        t = 0.0; pos = p0.copy(); vel = v.copy(); f = f0; bounced = False
        while f <= f0 + 70:
            o.location = pos; o.rotation_euler = Euler(av * t); o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
            dt = 1 / 30; vel.z -= 9.81 * dt; pos = pos + vel * dt; t += dt; f += 1
            if pos.z < s * 0.3:
                pos.z = s * 0.3
                if not bounced: vel = Vector((vel.x * 0.35, vel.y * 0.35, -vel.z * 0.25)); bounced = True; av *= 0.3
                else: vel = Vector((0, 0, 0)); av = Vector((0, 0, 0))


def burnt(piv_ruined):
    """turn the ruined twin's paint into scorched, smouldering metal"""
    for o in piv_ruined.children_recursive:
        if o.type != 'MESH': continue
        for sl in o.material_slots:
            m = sl.material
            if not m or not m.use_nodes or m.get('burnt'): continue
            p = next((x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None)
            if not p: continue
            nt = m.node_tree; src = p.inputs['Base Color'].links[0].from_socket if p.inputs['Base Color'].links else None
            mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1.0
            if src: nt.links.new(src, mix.inputs[6])
            else: mix.inputs[6].default_value = p.inputs['Base Color'].default_value
            mix.inputs[7].default_value = (0.12, 0.1, 0.09, 1); nt.links.new(mix.outputs[2], p.inputs['Base Color'])
            p.inputs['Roughness'].default_value = 0.85; p.inputs['Coat Weight'].default_value = 0.0
            nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6; nz.inputs['Detail'].default_value = 8
            cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.62; cr.color_ramp.elements[1].position = 0.7
            nt.links.new(nz.outputs['Fac'], cr.inputs[0])
            p.inputs['Emission Color'].default_value = (1.0, 0.3, 0.04, 1); nt.links.new(cr.outputs[0], p.inputs['Emission Strength'])
            m['burnt'] = 1


def vis(piv, keys):
    """keys: [(frame, visible)] for a pivot's whole hierarchy (constant)"""
    for o in [piv] + list(piv.children_recursive):
        for f, v in keys:
            o.hide_render = not v; o.hide_viewport = not v
            o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)


def boom(sc, E, grill, truck, N, FPS, cache=None, res=110, append=None):
    gx, gy = grill.location.x, grill.location.y
    tx, ty = truck.location.x, truck.location.y
    cache = cache or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'work', 'fluid_boom')
    dom = domain(sc, (gx - 2.2, ty - 4.5, 0.02), (tx + 4.5, ty + 4.0, 9.0), res, cache)
    # create every mesh BEFORE any fluid modifier exists (bpy.ops after that trips Mantaflow's depsgraph update)
    burner = _cube('burner_flow', (gx, gy, 1.0), (0.5, 1.1, 0.12))
    whoosh = _ico('whoosh_flow', (gx + 0.5, gy, 1.3), 0.55)
    blast = _ico('blast_flow', (tx, ty, 0.9), 1.2)
    tankfire = _cube('wreck_flow', (tx, ty, 0.9), (2.0, 4.2, 0.6))
    ruined = append('chevy_ruined', (tx, ty, 0), truck.rotation_euler.z)
    debris(sc, (tx, ty, 0.6), BLAST + 1)
    # the truck: lifts, tilts, slams down; burnt twin swapped in at the blast
    burnt(ruined); vis(truck, [(0, True), (BLAST, False)]); vis(ruined, [(0, False), (BLAST, True)])
    for piv in (truck, ruined):
        z0 = piv.location.z; r0 = piv.rotation_euler.copy()
        for f, dz, rx, ry in ((BLAST, 0, 0, 0), (BLAST + 7, 1.5, 0.18, -0.12), (BLAST + 13, 1.7, 0.24, -0.16),
                              (BLAST + 20, 0.0, 0.05, -0.03), (BLAST + 24, 0.18, 0.02, -0.01), (BLAST + 28, 0.0, 0.0, 0.0)):
            piv.location.z = z0 + dz; piv.rotation_euler = (r0.x + rx, r0.y + ry, r0.z)
            piv.keyframe_insert('location', frame=f); piv.keyframe_insert('rotation_euler', frame=f)
    # grill knocked over by the blast
    r0 = grill.rotation_euler.copy(); l0 = grill.location.copy()
    for f, rx, dx in ((BLAST, 0, 0), (BLAST + 6, 0.9, -0.25), (BLAST + 11, 1.5, -0.45), (BLAST + 14, 1.45, -0.5)):
        grill.rotation_euler = (r0.x, r0.y - rx, r0.z); grill.location = (l0.x + dx, l0.y, l0.z)
        grill.keyframe_insert('rotation_euler', frame=f); grill.keyframe_insert('location', frame=f)
    fire_light(sc, (gx + 1.0, gy - 1.5, 1.6), [(0, 150), (IGN - 1, 150), (IGN + 3, 1500), (BLAST - 2, 900)])
    fire_light(sc, (tx - 1.5, ty - 2.0, 2.0), [(0, 0), (BLAST - 1, 0), (BLAST + 2, 3500), (BLAST + 12, 2200), (N + 40, 1500)])
    # fluid: 1) burner flames always on 2) gasoline whoosh at the grill 3) truck blast 4) burning wreck
    domain_mod(dom, res, cache)
    _flow(burner, 'FIRE', fuel=0.6, temp=1.5, surf=0.05)
    _flow(whoosh, 'BOTH', fuel=2.2, temp=2.5, vel=(5.5, 0.0, 2.0), surf=0.3, smoke=0.6)
    _scale_keys(whoosh, [(0, 0.0), (IGN, 1.0), (IGN + 6, 1.6), (BLAST - 6, 1.0), (BLAST - 2, 0.0)])
    _flow(blast, 'BOTH', fuel=3.0, temp=3.0, vel=(0.0, 0.0, 6.0), surf=0.6, smoke=1.5)
    _scale_keys(blast, [(0, 0.0), (BLAST, 1.0), (BLAST + 3, 1.8), (BLAST + 7, 1.2), (BLAST + 10, 0.0)])
    _flow(tankfire, 'BOTH', fuel=1.0, temp=1.8, surf=0.2, smoke=1.2)
    _scale_keys(tankfire, [(0, 0.0), (BLAST + 8, 1.0)])
    return dom


def bake(sc, dom):
    ds = dom.modifiers['fluid'].domain_settings
    ds.cache_frame_start = sc.frame_start; ds.cache_frame_end = sc.frame_end
    os.makedirs(ds.cache_directory, exist_ok=True)
    if os.environ.get('FIRE_REUSE'):
        import shutil; shutil.copytree(ds.cache_directory.rstrip('/') + '_keep', ds.cache_directory, dirs_exist_ok=True)
        print('FLUID REUSE', ds.cache_directory); return
    with bpy.context.temp_override(scene=sc, object=dom, active_object=dom, selected_objects=[dom]):
        bpy.ops.fluid.bake_all()
    print('FLUID BAKED', ds.cache_directory)
