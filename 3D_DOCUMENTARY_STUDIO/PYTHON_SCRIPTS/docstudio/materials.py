"""Reusable photoreal PBR materials (Cycles). Every function returns a bpy material; textures come from the
Poly Haven cache (.toolchain/ph, restore with fetch_assets.py). Box projection on object coordinates, so no UVs needed.

    import sys; sys.path.insert(0, '<repo>/3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio')
    import lib, materials as M
    rock = M.rock_strata(); coal = M.coal(burning=True); ...

Scale values are tuned for real-world metres. 'tint' multiplies the albedo (keep it <= 1 for energy-correct colour)."""
import bpy
import lib

LIBRARY = {}      # name -> (function, kwargs) : what make_library.py puts into MATERIALS/materials_library.blend


def reg(fn):
    LIBRARY[fn.__name__] = fn; return fn


# ---------- ground ----------
@reg
def soil(scale=0.8, tint=(0.8, 0.68, 0.56)): return lib.pbr('soil', 'excavated_soil_wall', scale, tint=tint)
@reg
def soil_dark(scale=0.5): return lib.pbr('soil_dark', 'excavated_soil_wall', scale, tint=(0.42, 0.36, 0.3))
@reg
def lawn(scale=0.6, tint=(0.62, 0.8, 0.5)): return lib.pbr('lawn', 'leafy_grass', scale, tint=tint)
@reg
def lawn_dry(scale=0.6): return lib.pbr('lawn_dry', 'leafy_grass', scale, tint=(0.62, 0.6, 0.5))
@reg
def burned_ground(scale=0.7): return lib.pbr('burned_ground', 'burned_ground_01', scale, tint=(0.7, 0.66, 0.6))
@reg
def mud_wet(scale=0.3): return lib.pbr('mud_wet', 'brown_mud_02', scale, tint=(0.62, 0.42, 0.26), rough=0.35)
@reg
def gravel(scale=0.5): return lib.pbr('gravel', 'gravel', scale)
@reg
def asphalt(scale=0.2): return lib.pbr('asphalt', 'asphalt_02', scale, tint=(0.7, 0.7, 0.7))


# ---------- rock ----------
@reg
def rock_strata(scale=0.1, tint=(0.75, 0.68, 0.6)):
    """layered sedimentary rock (cross-sections, cliffs)"""
    return lib.pbr('rock_strata', 'cliff_side', scale, tint=tint)
@reg
def rock_grey(scale=0.12, tint=(0.55, 0.53, 0.5)): return lib.pbr('rock_grey', 'rock_face_03', scale, tint=tint)
@reg
def shale(scale=0.18, tint=(0.5, 0.48, 0.46)): return lib.pbr('shale', 'dark_rock', scale, tint=tint)


@reg
def coal(burning=True, glow=3.2, scale=0.3):
    """black glossy coal. burning=True: glowing cracks + hot patches (no lava look: thin cracks, sparse heat).
    The node named 'spread' (Value) limits the fire to |x| < spread (metres, object space): key it to make fire spread."""
    m = lib.pbr('coal_burning' if burning else 'coal', 'dark_rock', scale, tint=(0.09, 0.085, 0.08), rough=0.35, bump=1.4)
    if not burning: return m
    t = m.node_tree; b = t.nodes['Principled BSDF']; tc = t.nodes.new('ShaderNodeTexCoord')
    nz = t.nodes.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'; nz.inputs['Scale'].default_value = 0.9; nz.inputs['Detail'].default_value = 8; nz.inputs['Roughness'].default_value = 0.65
    lib._frame_driver(nz.inputs['W'], 'frame*0.25/30'); t.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    vr = t.nodes.new('ShaderNodeTexVoronoi'); vr.feature = 'DISTANCE_TO_EDGE'; vr.inputs['Scale'].default_value = 1.6; t.links.new(tc.outputs['Object'], vr.inputs['Vector'])
    cr = t.nodes.new('ShaderNodeMapRange'); cr.inputs[1].default_value = 0.0; cr.inputs[2].default_value = 0.06; cr.inputs[3].default_value = 1; cr.inputs[4].default_value = 0
    t.links.new(vr.outputs['Distance'], cr.inputs[0])
    hot = t.nodes.new('ShaderNodeMapRange'); hot.inputs[1].default_value = 0.56; hot.inputs[2].default_value = 0.78; t.links.new(nz.outputs[0], hot.inputs[0])
    mx = t.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'; t.links.new(cr.outputs[0], mx.inputs[0]); t.links.new(hot.outputs[0], mx.inputs[1])
    gl = t.nodes.new('ShaderNodeMath'); gl.operation = 'ADD'; t.links.new(mx.outputs[0], gl.inputs[0]); t.links.new(hot.outputs[0], gl.inputs[1])
    sep = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(tc.outputs['Object'], sep.inputs[0])
    ab = t.nodes.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; t.links.new(sep.outputs[0], ab.inputs[0])
    sp = t.nodes.new('ShaderNodeValue'); sp.name = 'spread'; sp.outputs[0].default_value = 1000
    d = t.nodes.new('ShaderNodeMath'); d.operation = 'SUBTRACT'; t.links.new(sp.outputs[0], d.inputs[0]); t.links.new(ab.outputs[0], d.inputs[1])
    msk = t.nodes.new('ShaderNodeMapRange'); msk.inputs[1].default_value = 0; msk.inputs[2].default_value = 2.5; t.links.new(d.outputs[0], msk.inputs[0])
    g2 = t.nodes.new('ShaderNodeMath'); g2.operation = 'MULTIPLY'; t.links.new(gl.outputs[0], g2.inputs[0]); t.links.new(msk.outputs[0], g2.inputs[1])
    ramp = t.nodes.new('ShaderNodeValToRGB'); e = ramp.color_ramp.elements
    e[0].position = 0.0; e[0].color = (0, 0, 0, 1); e[1].position = 1.0; e[1].color = (1.0, 0.55, 0.12, 1)
    e.new(0.45).color = (0.55, 0.06, 0.0, 1)
    t.links.new(g2.outputs[0], ramp.inputs[0]); t.links.new(ramp.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = glow
    return m


# ---------- wood / buildings ----------
@reg
def timber(scale=0.6): return lib.pbr('timber', 'wood_planks_dirt', scale, tint=(0.35, 0.27, 0.2))
@reg
def timber_charred(scale=0.6): return lib.pbr('timber_charred', 'wood_planks_dirt', scale, tint=(0.06, 0.05, 0.045), rough=0.9)
@reg
def bark(scale=2.0): return lib.pbr('bark', 'bark_brown_02', scale, tint=(0.55, 0.42, 0.32))
@reg
def siding_white(scale=0.5): return lib.pbr('siding_white', 'weathered_plank_siding', scale, paint=(0.82, 0.8, 0.74))
@reg
def siding_blue(scale=0.5): return lib.pbr('siding_blue', 'weathered_plank_siding', scale, paint=(0.45, 0.55, 0.65))
@reg
def roof_dark(scale=0.5): return lib.pbr('roof_dark', 'dark_planks', scale, tint=(0.25, 0.22, 0.21))
@reg
def trim_paint(): return lib.flat('trim_paint', (0.86, 0.86, 0.83), 0.5)
@reg
def window_glass(): return lib.flat('window_glass', (0.04, 0.05, 0.06), 0.08)


# ---------- metal ----------
@reg
def metal_rusty(scale=0.5): return lib.pbr('metal_rusty', 'rusty_painted_metal', scale)
@reg
def metal_plate(scale=0.5): return lib.pbr('metal_plate', 'metal_plate', scale)
@reg
def steel_pipe(): return lib.flat('steel_pipe', (0.3, 0.3, 0.32), 0.35, 1.0)
@reg
def rail_iron(): return lib.flat('rail_iron', (0.16, 0.1, 0.07), 0.5, 0.8)


# ---------- water ----------
@reg
def water(depth_col=(0.02, 0.06, 0.05)):
    m = bpy.data.materials.new('water'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*depth_col, 1); b.inputs['Roughness'].default_value = 0.04; b.inputs['IOR'].default_value = 1.333
    b.inputs['Transmission Weight'].default_value = 0.9
    t = m.node_tree; nz = t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6; bm = t.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.15
    lib._frame_driver(nz.inputs['W'], 'frame/60') if nz.noise_dimensions == '4D' else None
    t.links.new(nz.outputs[0], bm.inputs['Height']); t.links.new(bm.outputs[0], b.inputs['Normal']); return m


# ---------- emissive / effects ----------
@reg
def fissure_glow(z_hot=-18.5, z_cold=-12.0, strength=1.6):
    """dark crack that glows orange only near z_hot (world Z) and fades to nothing by z_cold"""
    m = bpy.data.materials.new('fissure_glow'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.01, 0.008, 0.006, 1); b.inputs['Emission Color'].default_value = (1.0, 0.3, 0.05, 1); b.inputs['Roughness'].default_value = 0.9
    g = t.nodes.new('ShaderNodeNewGeometry'); s = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(g.outputs['Position'], s.inputs[0])
    mr = t.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = z_hot; mr.inputs[2].default_value = z_cold; mr.inputs[3].default_value = strength; mr.inputs[4].default_value = 0
    t.links.new(s.outputs[2], mr.inputs[0]); t.links.new(mr.outputs[0], b.inputs['Emission Strength']); return m

# skin: use MakeHuman ENHANCED_SSS skins (docstudio/human.py) - they are better than a hand-made skin shader.
# fire / smoke / dust: volumes, see lib.volume(kind='fire'|'smoke') and ANIMATION_PRESETS.
