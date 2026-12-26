#!/usr/bin/env python3
"""Wild Horizons — the player's lakeside chalet (exterior + fitted interior).

    python3 -I tools/blender/build_chalet.py [--no-bake] [--no-export] [--previews[=a,b,..]] [--samples N]

Rebuilds everything from scratch: geometry (chalet_plan / chalet_fit), baked AO lightmaps (2nd UV set),
raw GLB in tools/.cache/chalet/, optimised GLB + data sheet in assets/models/buildings/.
Loose furniture is NOT part of the GLB: see tools/models.chalet.json and the "furniture" list of chalet.json.
"""
import json
import math
import os
import struct
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import bpy  # noqa: E402
import numpy as np  # noqa: E402

import chalet_lib as L  # noqa: E402
import chalet_plan as P  # noqa: E402
import chalet_fit as F  # noqa: E402
import chalet_props as PR  # noqa: E402
import chalet_render as R  # noqa: E402

ROOT = os.path.dirname(L.TOOLS)
OUT_DIR = os.path.join(ROOT, 'assets', 'models', 'buildings')
RAW = os.path.join(L.WORK, 'chalet_raw.glb')
OUT = os.path.join(OUT_DIR, 'chalet.glb')
SHEET = os.path.join(OUT_DIR, 'chalet.json')
S = P.S
T0 = time.time()


def log(*a):
    print('[chalet %6.1fs]' % (time.time() - T0), *a, flush=True)


def arg(name, default=None):
    for a in sys.argv[1:]:
        if a == name:
            return True
        if a.startswith(name + '='):
            return a.split('=', 1)[1]
    return default


# ---------------------------------------------------------------------------------------------
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    P.define_materials()
    L.Builder.occluders.append((-200.0, -200.0, -50.0, 200.0, 200.0, 0.0))      # the ground hides faces lying on it
    P.build_shell()
    P.build_roofs()
    P.build_porch()
    P.build_deck()
    P.build_chimney()
    P.build_yard()
    F.build_all()
    tris = 0
    for B in L.Builder.all:
        if not B.faces:
            continue
        obj = B.finish(origin=getattr(B, 'origin', None))
        for k, v in getattr(B, 'props', {}).items():
            obj[k] = v
        t = B.tri_count()
        tris += t
        if B.lm:
            log('%-22s %6d tris  %5d charts  lightmap %.0f px/m  culled %d' % (B.name, t, B.nchart, B.rho, B.culled))
    log('static + dynamic triangles: %d   colliders: %d   floors: %d   ramps: %d' % (tris, len(S.cols), len(S.floors), len(S.ramps)))
    return tris


# ---------------------------------------------------------------------------------------------
def set_hidden(names, hidden):
    for n in names:
        c = bpy.data.collections.get(n)
        if c:
            c.hide_render = hidden


def bake(samples):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 3
    w = bpy.data.worlds.new('bake_world')
    sc.world = w
    w.light_settings.distance = 1.6
    set_hidden(('dynamic', 'collision', 'rooms', 'markers', 'props_lib', 'preview', 'preview_lights'), True)
    hidden = []
    for B in L.Builder.all:
        if B.obj and not B.lm:
            B.obj.hide_render = True
            hidden.append(B.obj)
    # temporary ground
    me = bpy.data.meshes.new('bake_ground')
    me.from_pydata([(-80, -80, -0.003), (80, -80, -0.003), (80, 80, -0.003), (-80, 80, -0.003)], [], [(0, 1, 2, 3)])
    gnd = bpy.data.objects.new('bake_ground', me)
    sc.collection.objects.link(gnd)
    dummy = bpy.data.images.new('lm_dummy', 16, 16)
    temp_nodes = []
    for B in L.Builder.all:
        if not (B.obj and B.lm):
            continue
        for m in B.obj.data.materials:
            nt = m.node_tree
            ln = nt.nodes.get('lightmap')
            if ln is None:
                ln = nt.nodes.new('ShaderNodeTexImage')
                ln.image = dummy
                temp_nodes.append((nt, ln))
            nt.nodes.active = ln
            ln.select = True
    for B in L.Builder.all:
        if not (B.obj and B.lm):
            continue
        t = time.time()
        bpy.ops.object.select_all(action='DESELECT')
        B.obj.select_set(True)
        bpy.context.view_layer.objects.active = B.obj
        bpy.ops.object.bake(type='AO', uv_layer='lm', margin=6, use_clear=True, target='IMAGE_TEXTURES', save_mode='INTERNAL')
        log('baked AO %-20s %.1fs' % (B.name, time.time() - t))
    for nt, ln in temp_nodes:
        nt.nodes.remove(ln)
    bpy.data.objects.remove(gnd)
    for o in hidden:
        o.hide_render = False
    set_hidden(('dynamic', 'collision', 'rooms', 'markers'), False)
    # post-process: gentle blur, lift the floor so corners never go black (aoMap only scales indirect light)
    for g, img in L.LM_IMAGES.items():
        n = img.size[0]
        px = np.empty(n * n * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        a = px.reshape(n, n, 4)
        v = np.clip(a[:, :, 0], 0, 1)
        k = (v + np.roll(v, 1, 0) + np.roll(v, -1, 0) + np.roll(v, 1, 1) + np.roll(v, -1, 1)) / 5.0
        v = 0.5 * v + 0.5 * k
        v = 0.20 + 0.80 * np.power(v, 0.85)
        a[:, :, 0] = a[:, :, 1] = a[:, :, 2] = v
        a[:, :, 3] = 1.0
        img.pixels.foreach_set(a.ravel())
        img.filepath_raw = os.path.join(L.WORK, 'lm_%s.png' % g)
        img.file_format = 'PNG'
        img.save()
        log('lightmap %s: mean %.2f  min %.2f' % (g, float(v.mean()), float(v.min())))


# ---------------------------------------------------------------------------------------------
def export():
    names = ('chalet', 'dynamic', 'collision', 'rooms', 'markers')
    bpy.ops.object.select_all(action='DESELECT')
    n = 0
    for cn in names:
        c = bpy.data.collections.get(cn)
        if not c:
            continue
        for o in c.objects:
            o.select_set(True)
            n += 1
    kw = dict(filepath=RAW, export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_extras=True,
              export_cameras=False, export_lights=False, export_animations=False, export_tangents=False, export_texcoords=True,
              export_normals=True, export_materials='EXPORT', export_draco_mesh_compression_enable=False, export_skins=False,
              export_morph=False)
    props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
    kw = {k: v for k, v in kw.items() if k in props}
    bpy.ops.export_scene.gltf(**kw)
    log('raw GLB: %d objects, %.1f MB' % (n, os.path.getsize(RAW) / 1e6))
    os.makedirs(OUT_DIR, exist_ok=True)
    r = subprocess.run(['node', 'optimize-glb.mjs', RAW, OUT, '--tex', '1024'], cwd=L.TOOLS, capture_output=True, text=True)
    print(r.stdout[-3000:])
    if r.returncode != 0:
        print(r.stderr[-3000:])
        raise SystemExit('optimize-glb failed')
    rep = None
    for line in r.stdout.strip().splitlines()[::-1]:
        try:
            rep = json.loads(line)
            break
        except Exception:
            continue
    return rep


def read_glb(path):
    with open(path, 'rb') as f:
        f.read(12)
        clen, _ = struct.unpack('<II', f.read(8))
        return json.loads(f.read(clen))


def inspect_glb(path):
    g = read_glb(path)
    nodes = g.get('nodes', [])
    names = [n.get('name', '') for n in nodes]
    acc = g.get('accessors', [])
    mesh_tris = []
    for m in g.get('meshes', []):
        t = 0
        for p in m['primitives']:
            if p.get('mode', 4) == 4:
                t += (acc[p['indices']]['count'] if 'indices' in p else acc[p['attributes']['POSITION']]['count']) // 3
        mesh_tris.append(t)
    scene_tris = sum(mesh_tris[n['mesh']] for n in nodes if 'mesh' in n)
    helper = sum(mesh_tris[n['mesh']] for n in nodes if 'mesh' in n and n.get('name', '').split('_')[0] in ('col', 'floor', 'ramp', 'room'))
    cats = {}
    for nm in names:
        k = nm.split('_')[0]
        cats.setdefault(k, []).append(nm)
    occ = sum(1 for m in g.get('materials', []) if 'occlusionTexture' in m)
    occ1 = sum(1 for m in g.get('materials', []) if m.get('occlusionTexture', {}).get('texCoord') == 1)
    uv1 = sum(1 for m in g.get('meshes', []) for p in m['primitives'] if 'TEXCOORD_1' in p['attributes'])
    info = dict(nodes=len(nodes), meshes=len(g.get('meshes', [])), materials=[m.get('name') for m in g.get('materials', [])],
                textures=len(g.get('textures', [])), images=[(i.get('name'), i.get('mimeType')) for i in g.get('images', [])],
                triangles_scene=scene_tris, triangles_helpers=helper, triangles_visible=scene_tris - helper,
                occlusion_materials=occ, occlusion_on_uv1=occ1, primitives_with_uv1=uv1,
                extensions=g.get('extensionsUsed', []), size=os.path.getsize(path), categories={k: len(v) for k, v in cats.items()})
    extras = {n['name']: n['extras'] for n in nodes if 'extras' in n and 'name' in n}
    return info, names, extras


# ---------------------------------------------------------------------------------------------
def gp(p):
    return L.to_game(p)


def gbox(mn, mx):
    return dict(min=[round(mn[0], 3), round(mn[2], 3), round(-mx[1], 3)], max=[round(mx[0], 3), round(mx[2], 3), round(-mn[1], 3)])


def gdir(d):
    return [round(d[0], 4), 0.0, round(-d[1], 4)]


def write_sheet(info, names, tris_src):
    rooms_meta = {'living': ('wood', 'cathedral, exposed king-post trusses'), 'kitchen': ('wood', 'flat, exposed joists'),
                  'bedroom': ('wood', 'flat, exposed joists'), 'bathroom': ('tile', 'flat, exposed joists'),
                  'entrance': ('tile', 'flat, exposed joists'), 'garage': ('concrete', 'open to the roof, tie beams')}
    rooms = []
    for r in S.rooms:
        b = gbox(r['min'], r['max'])
        rooms.append(dict(name=r['name'], node='room_' + r['name'], floor_y=round(r['min'][2], 3), surface=rooms_meta[r['name']][0],
                          ceiling=rooms_meta[r['name']][1], **b))
    doors = []
    for d in S.doors:
        e = dict(node=d['name'], kind=d['kind'], pos=gp(d['hinge']), width=round(d['width'], 3), height=round(d['height'], 3))
        if d['kind'] == 'swing':
            a = math.radians(d['leaf_dir_deg'])
            e.update(open_angle=d['open_angle'], closed_leaf_dir=gdir((math.cos(a), math.sin(a))))
        else:
            e.update(travel=d['travel'], axis=[0, 1, 0])
        doors.append(e)
    windows = []
    for d in S.windows:
        a = math.radians(d['leaf_dir_deg'])
        windows.append(dict(node=d['name'], kind='swing', pos=gp(d['hinge']), open_angle=d['open_angle'], width=round(d['width'], 3),
                            height=round(d['height'], 3), closed_leaf_dir=gdir((math.cos(a), math.sin(a)))))
    frames = []
    for wname, (wall, s0, s1, sill, head) in P.WIN.items():
        zf = P.GS if wall.startswith('G') else P.FL
        yw = {'S': P.HY0, 'N': P.HY1, 'GN': P.GY1, 'GS': P.GY0}[wall]
        frames.append(dict(id=wname, wall={'S': 'house south', 'N': 'house north', 'GN': 'garage north', 'GS': 'garage south'}[wall],
                           x=[s0, s1], y=[round(zf + sill, 3), round(zf + head, 3)], z=round(-yw, 3)))
    frames.append(dict(id='east_gable', wall='house east (timber-framed glazing, fixed)', x=P.HX1, z=[-P.E_POSTS[-1], -P.E_POSTS[0]],
                       y=[round(P.FL + 0.21, 3), round(P.RIDGE_Z, 3)]))
    furn = [dict(model=f['model'], pos=gp(f['pos']), rotY_deg=f['rot'], scale=f['scale'], room=f['room']) for f in PR.placements()]
    man = PR.manifest()
    used = sorted({f['model'] for f in furn})
    unused = sorted(set(man) - set(used))
    props = []
    for m in used:
        meta = {}
        pth = os.path.join(ROOT, 'assets', 'models', m + '.json')
        if os.path.exists(pth):
            with open(pth) as fh:
                meta = json.load(fh)
        props.append(dict(model=m, source='polyhaven:' + man[m]['id'], license='CC0', triangles=meta.get('triangles')))
    tex = sorted({d['tex'] for d in L.MATDEFS.values() if d.get('tex')})
    sheet = dict(
        name='chalet', file='assets/models/buildings/chalet.glb', generator='tools/blender/build_chalet.py',
        units='metres',
        coords='game space relative to the parcel origin (centre of the 40 x 32 m parcel, finished ground): x east, y up, z south. '
               'Angles are rotations about +y in degrees (three.js rotation.y = radians(angle)).',
        parcel=dict(size=[40, 32], lake='east', driveway_end=[-18, 0, -12], pier_path_start=[16, 0, 4]),
        footprint=dict(
            building=dict(min=[P.GX0, -8.82], max=[P.DECK_X1 + 0.6, 1.85]),
            house=dict(min=[P.HX0, -P.HY1], max=[P.HX1, -P.HY0]), garage=dict(min=[P.GX0, -P.GY1], max=[P.GX1, -P.GY0]),
            deck=dict(min=[P.HX1, -8.4], max=[P.DECK_X1, -0.2]), porch=dict(min=[P.PORCH['x0'], -P.HY0], max=[P.PORCH['x1'], -P.PORCH['y0']]),
            roof_overhang=dict(min=[P.GX0 - 0.6, -(P.HY1 + 0.62)], max=[P.ROOF_E + 0.1, -(P.HY0 - 0.62)])),
        heights=dict(floor=P.FL, garage_floor=P.GS, deck=P.DECK_Z, porch=P.DECK_Z, wall_plate=P.PLATE, flat_ceiling=P.CEIL,
                     ridge_underside=round(P.RIDGE_Z, 3), ridge_top=round(P.RIDGE_Z + 0.33, 3), garage_ridge_underside=round(P.GRIDGE_Z, 3),
                     chimney_top=round(P.CH['top'] + 0.46, 3)),
        rooms=rooms, doors=doors, windows=windows, window_openings=frames,
        lights=[dict(node=l['name'], pos=gp(l['pos']), type=l['type'], color=[round(c, 3) for c in l['color']], intensity=l['intensity'],
                     range=l['range'], group=l['group']) for l in S.lights],
        switches=[dict(node=s['name'], pos=gp(s['pos']), group=s['group'], facing=gdir(s['dir'])) for s in S.switches],
        interactions=[dict(node=i['name'], pos=gp(i['pos']), toward_user=gdir(i['dir'])) for i in S.ix],
        spawns=[dict({k: v for k, v in s.items() if k not in ('name', 'pos', 'dir')}, node=s['name'], pos=gp(s['pos']), facing=gdir(s['dir']))
                for s in S.spawns],
        markers=[dict(node=n, pos=gp(p)) for n, p in S.misc],
        surfaces=[dict(node=s['name'], pos=gp(s['pos']), size=[round(v, 3) for v in s['size']], normal=gdir(s['normal'])) for s in S.special],
        floors=[dict(node=f['name'], surface=f['surface'], y=round(f['z'], 3), min=[round(f['min'][0], 3), round(-f['max'][1], 3)],
                     max=[round(f['max'][0], 3), round(-f['min'][1], 3)]) for f in S.floors],
        ramps=[dict(node=r['name'], surface=r['surface'], low=gp(r['lo']), high=gp(r['hi']), width=round(r['width'], 3)) for r in S.ramps],
        colliders=[dict(node=c['name'], **gbox(c['min'], c['max'])) for c in S.cols],
        furniture=furn, props=props, props_built_but_unplaced=unused,
        suggested=dict(gravel_apron=[[-20, -13.5], [-12, -13.5], [-12, -2.5], [-20, -2.5]],
                       path_to_pier=[[13.9, -1.9], [16, 4]], fire_pit=[7.5, 6.5], note='x, z polygons / points in game space'),
        materials=dict(special=['glass', 'glass_frosted', 'mirror', 'screen_tv', 'screen_computer', 'collision'] +
                       ['emit_' + g for g in ('living', 'kitchen', 'bedroom', 'bathroom', 'entrance', 'garage', 'porch', 'deck')],
                       lightmap='baked ambient occlusion in the glTF occlusionTexture on TEXCOORD_1 (5 atlases: west, east, garage, ext, fit); '
                                'moving parts and glass carry no lightmap'),
        textures=dict(polyhaven_cc0=tex, procedural=['tile_white', 'rug', 'endgrain', 'pictures', 'clockface', 'keyboard', 'spines', 'pegboard', 'gingham']),
        glb=dict(bytes=info['size'], triangles=info['triangles_scene'], triangles_visible=info['triangles_visible'],
                 triangles_helpers=info['triangles_helpers'], nodes=info['nodes'], node_categories=info['categories'],
                 materials=len(info['materials']), images=len(info['images'])),
        node_conventions=dict(
            door='door_<id>: origin on the hinge axis at floor level, closed at rest; extras open_angle (deg about +y), kind "swing"',
            garage_door='extras kind "lift", travel (m, straight up)',
            window='window_<id>: opening casements, extras open_angle, kind "swing"',
            col='col_<n>: unit cube (-0.5..0.5) scaled, axis aligned; material "collision"',
            floor='floor_<n>: unit cube, top face = walking surface; extras surface', ramp='ramp_<n>: inclined unit cube, top face = slope',
            room='room_<name>: unit cube = interior volume',
            light='light_<id>: extras type, color, intensity (0-1), range (m), group',
            ix='ix_<kind>_<id>: where the player looks; node -z (three.js) / "toward_user" points to the user',
            spawn='spawn_<id>: node -z (three.js) / "facing" = facing direction; spawn_pickup has heading_deg (compass, 270 = west)'),
    )
    with open(SHEET, 'w') as f:
        json.dump(sheet, f, indent=1)
    log('sheet written:', SHEET, '%.1f kB' % (os.path.getsize(SHEET) / 1e3))


# ---------------------------------------------------------------------------------------------
VIEWS = {
    # name: (camera, target, lens, kind)
    'ext_east': ((31.0, -7.0, 4.2), (4.0, 4.0, 2.2), 30, 'ext'),
    'ext_nw': ((-25.0, 19.0, 4.0), (-5.0, 5.0, 2.0), 28, 'ext_w'),
    'ext_south': ((-3.0, -19.0, 3.0), (0.0, 4.0, 2.2), 26, 'ext'),
    'ext_aerial': ((26.0, -24.0, 24.0), (-0.5, 3.5, 0.5), 32, 'ext'),
    'ext_porch': ((-0.6, -5.2, 1.7), (-2.6, 0.4, 1.6), 24, 'ext'),
    'int_living_a': ((4.75, 1.0, 1.75), (8.6, 7.6, 1.5), 16, 'int'),
    'int_living_b': ((9.45, 7.55, 1.75), (5.4, 2.2, 1.2), 16, 'int'),
    'int_living_c': ((5.0, 7.0, 1.7), (9.6, 2.4, 1.6), 18, 'int'),
    'int_kitchen': ((4.25, 3.75, 1.75), (0.2, 1.0, 1.15), 17, 'int'),
    'int_kitchen_b': ((-0.9, 3.7, 1.75), (3.2, 1.0, 1.1), 17, 'int'),
    'int_bedroom': ((-0.85, 4.45, 1.8), (3.4, 7.2, 1.0), 15, 'int'),
    'int_bedroom_b': ((4.05, 4.45, 1.8), (-0.6, 7.4, 1.1), 15, 'int'),
    'int_bathroom': ((-1.45, 4.4, 1.85), (-3.3, 7.6, 1.0), 14, 'int'),
    'int_bathroom_b': ((-3.5, 6.4, 1.8), (-1.6, 5.0, 1.1), 14, 'int'),
    'int_entrance': ((-1.5, 0.95, 1.8), (-3.5, 3.6, 1.15), 14, 'int'),
    'int_entrance_b': ((-3.5, 3.75, 1.8), (-1.8, 0.8, 1.2), 14, 'int'),
    'int_garage': ((-4.35, 3.1, 2.0), (-10.5, 7.2, 1.0), 15, 'int'),
    'int_garage_b': ((-11.5, 3.1, 2.1), (-5.0, 7.3, 1.0), 15, 'int'),
    'plan': None, 'plan_col': None,
}


def previews(which, samples):
    R.setup(samples=samples)
    R.ground()
    PR_objs = bpy.data.collections.get('props')
    if PR_objs is None:
        PR.import_props()
    R.set_coll_visible('collision', False)
    R.set_coll_visible('rooms', False)
    R.add_preview_lights(S.lights, power=170.0)
    for m in bpy.data.materials:
        if m.name.startswith('emit_'):
            b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            b.inputs['Emission Strength'].default_value = 14.0
    for name in which:
        v = VIEWS[name]
        t = time.time()
        if v is None:
            R.world(strength=0.9, sun_energy=1.5, elev=75, az_from_north_cw=150)
            R.camera((0.6, 2.6, 60.0), (0.6, 2.6, 0.0), ortho=31.0, clip_start=60.0 - (P.FL + 2.25))
            bpy.context.scene.camera.rotation_euler = (0, 0, 0)
            bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = 1280, 720
            R.set_coll_visible('preview_lights', True)
            if name == 'plan_col':
                cm = L.get_mat('collision')
                nt = cm.node_tree
                bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
                bs.inputs['Alpha'].default_value = 0.45
                bs.inputs['Emission Color'].default_value = (1.0, 0.05, 0.6, 1)
                bs.inputs['Emission Strength'].default_value = 1.2
                R.set_coll_visible('collision', True)
            R.render('chalet_' + name, exposure=0.0)
            R.set_coll_visible('collision', False)
            bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = 960, 540
        else:
            loc, tgt, lens, kind = v
            if kind == 'int':
                R.world(strength=0.55, sun_energy=4.0, elev=24, az_from_north_cw=125)
                R.set_coll_visible('preview_lights', True)
                R.camera(loc, tgt, lens=lens)
                R.render('chalet_' + name, exposure=1.1)
            else:
                az = 285 if kind == 'ext_w' else 135
                R.world(strength=0.45, sun_energy=4.5, elev=30, az_from_north_cw=az)
                R.set_coll_visible('preview_lights', False)
                R.camera(loc, tgt, lens=lens)
                R.render('chalet_' + name, exposure=-0.6)
        log('rendered %s %.0fs' % (name, time.time() - t))


def main():
    tris = build()
    do_bake = not arg('--no-bake')
    do_export = not arg('--no-export')
    pv = arg('--previews')
    samples = int(arg('--samples', 32))
    if do_bake:
        PR.import_props(only_bake=True)
        bake(int(arg('--bake-samples', 48)))
        c = bpy.data.collections.get('props')
        for o in list(c.objects):
            bpy.data.objects.remove(o)
        bpy.data.collections.remove(c)
    if do_export:
        rep = export()
        info, names, extras = inspect_glb(OUT)
        log('optimised GLB: %.2f MB, %d triangles (%d visible + %d helper cubes), %d nodes, %d materials, %d images'
            % (info['size'] / 1e6, info['triangles_scene'], info['triangles_visible'], info['triangles_helpers'], info['nodes'],
               len(info['materials']), len(info['images'])))
        log('node categories:', json.dumps(info['categories']))
        log('occlusion: %d materials (%d on TEXCOORD_1), %d primitives with TEXCOORD_1; extensions %s'
            % (info['occlusion_materials'], info['occlusion_on_uv1'], info['primitives_with_uv1'], info['extensions']))
        log('optimizer report:', rep)
        write_sheet(info, names, tris)
        with open(os.path.join(L.WORK, 'chalet_glb_nodes.json'), 'w') as f:
            json.dump(dict(info=info, names=names, extras=extras), f, indent=1)
    if pv:
        which = list(VIEWS) if pv is True else [v for v in pv.split(',') if v in VIEWS]
        previews(which, samples)
    log('done')


if __name__ == '__main__':
    main()
