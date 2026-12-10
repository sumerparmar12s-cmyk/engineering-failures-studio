"""Build the reusable .blend files of the studio (re-run any time; old files are backed up first).

    blender -b --python 3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/make_library.py -- materials|outdoor|underground|historical|map|all

materials   -> MATERIALS/materials_library.blend  (every material on a labelled sample sphere, fake user set:
               File > Append > materials_library.blend > Material > name)
outdoor     -> BLENDER_TEMPLATES/outdoor.blend     sunny sky HDRI + sun, lawn ground, 9:16 camera 35 mm with DOF
underground -> BLENDER_TEMPLATES/underground.blend dark world (camera sees near-black), rock block, coal seam, firelight
historical  -> BLENDER_TEMPLATES/historical.blend  outdoor + compositor grade: desaturated, warm, soft contrast, grain (1960s look)
map         -> BLENDER_TEMPLATES/map.blend         top-down camera, emissive map plane (put a satellite image on it), no lights
Texture paths are stored RELATIVE to the .blend, so the files work in any checkout once the cache is restored
(python3 3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/fetch_assets.py)."""
import bpy, os, sys, math, shutil, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, 'docstudio'))
import lib, materials as M, render_presets as RP
STUDIO = os.path.abspath(os.path.join(HERE, '..'))
what = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'all'


def save(path):
    if os.path.exists(path):
        b = os.path.join(STUDIO, 'BACKUPS', time.strftime('%Y%m%d-%H%M%S') + '_' + os.path.basename(path)); shutil.copy2(path, b); print('backup', b)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(filepath=path); print('saved', path)


def base(pct=50, spp=16):
    sc = lib.setup(pct, spp); RP.apply('final', sc); return sc


def materials():
    sc = base(); lib.world('kloofendal_48d_partly_cloudy_puresky_2k.hdr', 0.8, 0)
    names = list(M.LIBRARY); n = len(names); cols = 4
    for i, nm in enumerate(names):
        m = M.LIBRARY[nm](); m.name = nm; m.use_fake_user = True
        x = (i % cols) * 2.4; z = -(i // cols) * 2.4
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.9, location=(x, 0, z), segments=48, ring_count=24); o = bpy.context.object; o.name = 'sample_' + nm
        bpy.ops.object.shade_smooth(); o.data.materials.append(m)
        bpy.ops.object.text_add(location=(x - 1.0, -0.2, z - 1.25)); t = bpy.context.object; t.data.body = nm; t.data.size = 0.22; t.rotation_euler[0] = math.pi / 2
        t.data.materials.append(lib.flat('label', (0.9, 0.9, 0.9), 0.5))
    cam, tgt = lib.camera(50); rows = math.ceil(n / cols)
    tgt.location = ((cols - 1) * 1.2, 0, -(rows - 1) * 1.2); cam.location = (tgt.location.x, -40, tgt.location.z); cam.data.lens = 50
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    save(os.path.join(STUDIO, 'MATERIALS', 'materials_library.blend'))


def outdoor(name='outdoor', grade=False):
    sc = base(); lib.world('kloofendal_48d_partly_cloudy_puresky_2k.hdr', 1.0, 120)
    sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.2; sun.angle = math.radians(2); sun.color = (1.0, 0.94, 0.86)
    so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so); so.rotation_euler = (math.radians(55), 0, math.radians(-140))
    lib.box('ground', -40, 40, -40, 60, -0.3, 0.0, M.lawn())
    lib.house('house', -1.5, 13.5, 7.0, 7.0, 5.8, M.siding_white(), M.roof_dark(), M.trim_paint(), M.window_glass(), 180)
    cam, tgt = lib.camera(35); cam.location = (3.0, -6.0, 1.6); tgt.location = (0, 6, 1.5)
    cam.data.dof.use_dof = True; cam.data.dof.focus_object = tgt; cam.data.dof.aperture_fstop = 4.0
    if grade: historical_grade(sc)
    save(os.path.join(STUDIO, 'BLENDER_TEMPLATES', name + '.blend'))


def historical_grade(sc):
    """1960s documentary look in the compositor: desaturate ~35 %, lift blacks, warm highlights, light film grain."""
    sc.use_nodes = True; nt = sc.node_tree; nt.nodes.clear()
    rl = nt.nodes.new('CompositorNodeRLayers'); hs = nt.nodes.new('CompositorNodeHueSat'); hs.inputs['Saturation'].default_value = 0.65
    cb = nt.nodes.new('CompositorNodeColorBalance'); cb.correction_method = 'LIFT_GAMMA_GAIN'
    cb.lift = (1.03, 1.02, 0.98); cb.gain = (1.04, 1.0, 0.9)
    # grain: animated noise texture mixed in softly
    tx = bpy.data.textures.new('grain', 'NOISE'); tn = nt.nodes.new('CompositorNodeTexture'); tn.texture = tx
    mx = nt.nodes.new('CompositorNodeMixRGB'); mx.blend_type = 'OVERLAY'; mx.inputs[0].default_value = 0.06
    out = nt.nodes.new('CompositorNodeComposite')
    nt.links.new(rl.outputs['Image'], hs.inputs['Image']); nt.links.new(hs.outputs[0], cb.inputs['Image'])
    nt.links.new(cb.outputs[0], mx.inputs[1]); nt.links.new(tn.outputs['Color'], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs['Image'])


def underground():
    sc = base(); sc.cycles.max_bounces = 4
    lib.world('kloofendal_48d_partly_cloudy_puresky_2k.hdr', 0.55, 140, cam_col=(0.012, 0.012, 0.014))
    lib.box('rock', -14, 14, 0, 26, -18, 0, M.rock_strata())
    lib.box('coal', -14, 14, 0, 26, -22, -18, M.coal(True))
    lib.box('rock_below', -14, 14, 0, 26, -40, -22, M.shale())
    for i in range(5): lib.flicker_light(f'fire{i}', (-10 + i * 5, -0.5, -21), 450, 1450, 0.8, seed=i)
    fill = bpy.data.lights.new('fill', 'AREA'); fill.energy = 2500; fill.size = 30; fill.color = (0.75, 0.8, 1.0)
    fo = bpy.data.objects.new('fill', fill); sc.collection.objects.link(fo); fo.location = (0, -40, -10); fo.rotation_euler = (math.radians(90), 0, 0)
    cam, tgt = lib.camera(34); cam.location = (0, -44, -2.5); tgt.location = (0, 6, -9.5)
    save(os.path.join(STUDIO, 'BLENDER_TEMPLATES', 'underground.blend'))


def mapt():
    sc = base(); w = bpy.data.worlds.new('w'); sc.world = w; w.color = (0, 0, 0)
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0)); p = bpy.context.object; p.name = 'map_plane'; p.scale = (9, 16, 1)
    m = bpy.data.materials.new('map_image'); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    im = t.nodes.new('ShaderNodeTexImage'); im.name = 'MAP_IMAGE'; em = t.nodes.new('ShaderNodeEmission'); o = t.nodes.new('ShaderNodeOutputMaterial')
    t.links.new(im.outputs[0], em.inputs[0]); t.links.new(em.outputs[0], o.inputs['Surface']); p.data.materials.append(m)
    cd = bpy.data.cameras.new('cam'); cd.type = 'ORTHO'; cd.ortho_scale = 16; c = bpy.data.objects.new('cam', cd); sc.collection.objects.link(c); sc.camera = c; c.location = (0, 0, 10)
    sc.cycles.samples = 1; sc.cycles.use_denoising = False
    save(os.path.join(STUDIO, 'BLENDER_TEMPLATES', 'map.blend'))


for k, fn in (('materials', materials), ('outdoor', outdoor), ('historical', lambda: outdoor('historical', True)), ('underground', underground), ('map', mapt)):
    if what in (k, 'all'):
        bpy.ops.wm.read_factory_settings(use_empty=True); fn()
