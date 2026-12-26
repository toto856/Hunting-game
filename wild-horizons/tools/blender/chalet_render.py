# Wild Horizons — chalet: preview renders (Cycles CPU, small and quick).
import math
import os

import bpy
from mathutils import Vector

from chalet_lib import WORK, collection

OUT = os.path.join(WORK, 'previews')
os.makedirs(OUT, exist_ok=True)


def setup(samples=32, res=(960, 540), threads=3):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.05
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 4
    sc.cycles.transparent_max_bounces = 6
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = threads
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 88
    try:
        sc.view_settings.view_transform = 'AgX'
        sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    return sc


def world(strength=0.35, sun_energy=4.0, elev=28.0, az_from_north_cw=105.0):
    """Sky + sun lamp. Azimuth: compass bearing of the sun (90 = east)."""
    sc = bpy.context.scene
    w = bpy.data.worlds.get('preview_world') or bpy.data.worlds.new('preview_world')
    sc.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    for n in list(nt.nodes):
        if n.type == 'TEX_SKY':
            nt.nodes.remove(n)
    sky = nt.nodes.new('ShaderNodeTexSky')
    try:
        sky.sun_disc = False
        sky.sun_elevation = math.radians(elev)
        sky.sun_rotation = math.radians(az_from_north_cw)
    except Exception:
        pass
    nt.links.new(sky.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = strength
    a = math.radians(az_from_north_cw)
    e = math.radians(elev)
    d = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))   # toward the sun
    sun = bpy.data.objects.get('preview_sun')
    if sun is None:
        sd = bpy.data.lights.new('preview_sun', 'SUN')
        sun = bpy.data.objects.new('preview_sun', sd)
        collection('preview').objects.link(sun)
    sun.data.energy = sun_energy
    sun.data.angle = math.radians(1.5)
    sun.data.color = (1.0, 0.93, 0.82)
    sun.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    return sun


def ground():
    if bpy.data.objects.get('preview_ground'):
        return
    me = bpy.data.meshes.new('preview_ground')
    s = 120
    me.from_pydata([(-s, -s, -0.004), (s, -s, -0.004), (s, s, -0.004), (-s, s, -0.004)], [], [(0, 1, 2, 3)])
    m = bpy.data.materials.new('preview_grass')
    try:
        m.use_nodes = True
    except Exception:
        pass
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (0.13, 0.17, 0.07, 1)
    b.inputs['Roughness'].default_value = 1.0
    me.materials.append(m)
    o = bpy.data.objects.new('preview_ground', me)
    collection('preview').objects.link(o)
    # gravel driveway patch + lake hint
    for name, pts, colr in (('preview_gravel', [(-22, 2.5, 0.0), (-12.0, 2.5, 0.0), (-12.0, 13.5, 0.0), (-22, 13.5, 0.0)], (0.33, 0.31, 0.28)),
                            ('preview_lake', [(48, -80, 0.0), (120, -80, 0.0), (120, 80, 0.0), (48, 80, 0.0)], (0.10, 0.20, 0.28))):
        me = bpy.data.meshes.new(name)
        me.from_pydata(pts, [], [(0, 1, 2, 3)])
        m = bpy.data.materials.new(name)
        try:
            m.use_nodes = True
        except Exception:
            pass
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = (*colr, 1)
        b.inputs['Roughness'].default_value = 0.15 if 'lake' in name else 1.0
        me.materials.append(m)
        collection('preview').objects.link(bpy.data.objects.new(name, me))


def camera(loc, target, lens=24.0, ortho=None, clip_start=0.05, clip_end=400.0):
    sc = bpy.context.scene
    cam = bpy.data.objects.get('preview_cam')
    if cam is None:
        cd = bpy.data.cameras.new('preview_cam')
        cam = bpy.data.objects.new('preview_cam', cd)
        collection('preview').objects.link(cam)
    cam.data.type = 'ORTHO' if ortho else 'PERSP'
    if ortho:
        cam.data.ortho_scale = ortho
    cam.data.lens = lens
    cam.data.sensor_width = 36
    cam.data.clip_start = clip_start
    cam.data.clip_end = clip_end
    cam.location = loc
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    return cam


def render(name, exposure=0.0):
    sc = bpy.context.scene
    sc.view_settings.exposure = exposure
    sc.render.filepath = os.path.join(OUT, name + '.jpg')
    bpy.ops.render.render(write_still=True)
    return sc.render.filepath


def set_coll_visible(name, visible):
    c = bpy.data.collections.get(name)
    if c:
        c.hide_render = not visible
        c.hide_viewport = not visible


def add_preview_lights(lights, power=120.0):
    """Point lights at the light_* markers (preview only)."""
    for L in lights:
        nm = 'preview_' + L['name']
        if bpy.data.objects.get(nm):
            continue
        ld = bpy.data.lights.new(nm, 'POINT')
        ld.energy = power * L['intensity']
        ld.color = L['color']
        ld.shadow_soft_size = 0.06
        o = bpy.data.objects.new(nm, ld)
        o.location = L['pos']
        collection('preview_lights').objects.link(o)
