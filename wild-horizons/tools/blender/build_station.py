#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Wild Horizons — "Pine Creek Junction" service complex (fuel canopy + pumps, general store, mechanic's garage).

    python3 -I tools/blender/build_station.py [--no-render] [--views a,b] [--only site,shop,garage] [--no-export]

Rebuilds everything from scratch: assets/models/buildings/station.glb + station.json,
previews in tools/.cache/buildings/previews/.
"""
import os, sys, types, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import station_lib as L
import station_atlas
import station_site as S
import station_shop as SH
import station_garage as GA


def materials():
    L.base_materials()
    L.mat_pbr('concrete', 'dirty_concrete', tile=2.0)
    L.mat_pbr('siding', 'blue_painted_planks', tile=1.2)
    L.mat_pbr('corrugated', 'corrugated_iron_02', tile=2.0)
    L.mat_pbr('roof_metal', 'box_profile_metal_sheet', tile=2.0, tint='#b04a3a')
    L.mat_pbr('shutter', 'painted_metal_shutter', tile=1.5)
    L.mat_pbr('floor_tile', 'floor_tiles_06', tile=1.2)
    L.mat_pbr('plaster', 'painted_plaster_wall', tile=2.0, tint='#efe6cf', normal=False)
    L.mat_pbr('ceiling', 'painted_plaster_wall', tile=2.0, normal=False)
    L.mat_pbr('wood', 'plywood', tile=1.2, normal=False)
    L.mat_pbr('wood_dark', 'plywood', tile=1.2, tint='#8a6a4a', normal=False)
    L.mat_pbr('rusty', 'rusty_metal_sheet', tile=1.5)
    L.mat_pbr('rusty_green', 'rusty_metal_sheet', tile=1.5, tint='#7fae74')
    L.mat_pbr('rusty_blue', 'rusty_metal_sheet', tile=1.5, tint='#6f8fb5')
    L.mat_pbr('wall_grey', 'painted_plaster_wall', tile=2.0, tint='#c6cac4', normal=False)
    at = station_atlas.build_station_atlases(os.path.join(L.WORK, 'tex'))
    sp, sr = at['signs']
    L.mat_atlas('signs', sp, sr, rough=0.55)
    for grp, e in (('canopy', 3.0), ('shop', 3.0), ('sign', 3.5), ('garage', 3.0), ('yard', 6.0)):
        L.mat_atlas('emit_' + grp, sp, emit=e, atlas='signs', rough=0.4)
    lp, lr = at['labels']
    L.mat_atlas('labels', lp, lr, rough=0.6)
    dp, dr = at['decals']
    L.mat_atlas('decal_grime', dp, dr, alpha=True, rough=0.85)
    L.mat_atlas('screen_prices', at['screen_prices'], {'full': (0, 0, 1, 1)}, emit=2.5, rough=0.3)
    L.mat_atlas('screen_pump', at['screen_pump'], {'full': (0, 0, 1, 1)}, emit=0.8, rough=0.3)
    L.TEXLIST.extend(['station_signs 1024 (generated, original signage; also emissive map of emit_*)',
                      'station_labels 1024 (generated product labels, posters, valley map)',
                      'station_decals 1024 RGBA (generated oil / rust / grime / paint decals)',
                      'screen_prices 512, screen_pump 256x128 (default screens, replaced by the game)'])


def build(only):
    C = types.SimpleNamespace()
    for i, n in enumerate(('fore', 'yard_shop', 'yard_garage', 'pylon', 'canopy', 'shop', 'shop_in', 'garage', 'garage_in', 'glass')):
        setattr(C, n, L.Geo(seed=i + 1))
    C.lamps = {}; C.decals = {}          # one mesh per lamp post / per decal region (keeps quantisation error small)
    C.slabs = []; C.pumps = []; C.extra = {}
    if 'site' in only:
        S.slabs(C)
        S.canopy(C)
        for i, (x, f) in enumerate(S.PUMPS):
            S.pump(C, i + 1, x, f)
        S.pylon(C)
        S.lamp_post(C, 'yard_1', -18.0, -20.5, 0.0)
        S.lamp_post(C, 'yard_2', 14.5, -1.0, 90.0)
        S.air_point(C)
        S.yard_props(C)
        S.site_decals(C)
    if 'shop' in only:
        SH.build(C)
    if 'garage' in only:
        GA.build(C)
    names = {'fore': 'station_forecourt', 'yard_shop': 'station_yard_shop', 'yard_garage': 'station_yard_garage', 'pylon': 'station_pylon',
             'canopy': 'station_canopy', 'shop': 'station_shop', 'shop_in': 'station_shop_interior',
             'garage': 'station_garage', 'garage_in': 'station_garage_interior', 'glass': 'station_glass'}
    geos = [(nm, getattr(C, k)) for k, nm in names.items()]
    geos += [('station_lamp_' + k, g) for k, g in C.lamps.items()] + [('station_decals_' + k, g) for k, g in C.decals.items()]
    for nm, g in geos:
        if g.F:
            L.log(f'{nm}: {g.tris()} tris')
            g.build(nm)
    return C


VIEWS = {
    #  name: (camera, target, lens, kwargs)
    'station_road': ((8, -54, 3.0), (-1, 2, 3.2), 22, {}),
    'station_aerial': ((40, -50, 36), (-3, 1, 0), 30, {}),
    'station_front_shop': ((3.5, -1.5, 1.7), (-0.5, 9, 2.4), 20, {}),
    'station_canopy': ((-9.6, -12.4, 1.7), (2.5, -8.2, 2.0), 18, {}),
    'station_pump_close': ((-6.9, -11.6, 1.6), (-4.4, -9.0, 1.2), 28, {}),
    'station_shop_interior': ((0.6, 9.9, 1.8), (-3.2, 16.5, 1.25), 15, {'lamps': 0.3, 'exposure': 1.2}),
    'station_shop_counter': ((-4.6, 16.2, 1.8), (3.2, 10.6, 1.15), 15, {'lamps': 0.3, 'exposure': 1.2}),
    'station_fridge': ((-2.2, 15.4, 1.6), (-4.3, 17.3, 1.25), 20, {'lamps': 0.3, 'exposure': 1.2}),
    'station_garage_front': ((-15.5, -4.5, 1.7), (-19.5, 8, 3.0), 20, {}),
    'station_garage_interior': ((-16.6, 9.0, 1.8), (-23.3, 15.6, 1.6), 14, {'lamps': 0.35, 'exposure': 1.6}),
    'station_garage_office': ((-12.7, 8.8, 1.7), (-14.9, 11.6, 1.1), 14, {'lamps': 0.35, 'exposure': 1.6}),
    'station_back': ((16, 34, 9), (-6, 14, 1.5), 26, {}),
    'station_night': ((12, -42, 3.4), (-3, 1, 3.4), 22, {'night': True, 'exposure': 0.6}),
    'station_collision': ((30, -40, 30), (-4, 2, 0), 30, {'cols': True}),
    'station_collision_shop': ((0.5, 9.7, 2.6), (-2.5, 16.5, 0.6), 14, {'cols': True, 'lamps': 0.3, 'exposure': 1.2, 'hide': ('station_shop_interior',)}),
    'station_ao': ((30, -40, 30), (-4, 2, 0), 30, {'ao': True}),
}


def main():
    argv = sys.argv[1:]
    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    only = (opt('--only') or 'site,shop,garage').split(',')
    views = (opt('--views') or ','.join(VIEWS)).split(',')
    t0 = time.time()
    L.reset_scene()
    materials()
    C = build(only)
    bpy.context.view_layer.update()
    vis = [o for o in bpy.data.collections['visual'].objects if o.type == 'MESH']
    L.bake_ao(vis, ground_z=-0.005, R=2.4, nrays=20, lo=0.34)
    L.log(f'built in {time.time() - t0:.1f}s; triangles (pre-export) = {sum(len(p.vertices) - 2 for o in vis for p in o.data.polygons)}')
    if '--no-export' not in argv:
        extra = {
            'name': 'Pine Creek Junction — fuel station, general store, auto repair',
            'parcel': {'size_x': 86.0, 'size_z': 48.0, 'note': 'road runs east-west ~6 m beyond the south (+z) edge; buildings face south'},
            'footprints_xz': {
                'shop': {'min': [-6.0, -18.0], 'max': [6.0, -9.0], 'floor_y': S.FZ, 'ceiling_y': 3.2},
                'garage': {'min': [-26.0, -18.0], 'max': [-12.0, -8.0], 'floor_y': S.SLAB},
                'canopy': {'min': [S.CAN[0], -S.CAN[3]], 'max': [S.CAN[1], -S.CAN[2]], 'clear_height': S.CAN_CLEAR, 'top_y': 5.53},
                'price_pylon': {'position': [34.0, 0.0, 20.0], 'height': 7.6},
            },
            'slabs': C.slabs, 'pumps': C.pumps,
            'notes': [
                'Yard slabs stand 5 cm proud of y=0 (sidewalk 17 cm): keep the terrain at y<=0 under them.',
                'COLOR_0 holds baked ambient occlusion (multiply with base colour); tiling textures keep world-scale UVs.',
                'emit_<group> materials share the signage atlas as emissive map: dim them per group (canopy/shop/garage/sign/yard).',
                'screen_prices / screen_pump quads have UV 0-1: replace their map with a canvas texture.',
                'decal_grime (alpha blend) quads sit 7-12 mm off their surface: give the material polygonOffset if z-fighting shows.',
                'nozzle_<n>: origin at the grip, +Y up along the grip, spout bends towards local -X (the pump side).',
            ],
        }
        extra.update(C.extra)
        rep, info = L.export_glb('station', extra)
        L.log('GLB', rep, {k: v for k, v in info.items() if k != 'inventory'})
    L.save_blend('station')
    if '--no-render' not in argv:
        L.preview_setup(ground='gravel_floor', road=(-37.0, -30.0))
        L.person(-7.6, -11.4, 0.05, rz=-60); L.person(1.6, 7.6, S.FZ, rz=180); L.person(-19.2, 4.6, 0.05, rz=20)
        L.pickup(-4.6, -11.25, 0.05, rz=-90); L.pickup(2.3, 4.0, 0.05, rz=180, name='preview_pickup2', colr='#dkred')
        for v in views:
            if v in VIEWS:
                cam, tgt, lens, kw = VIEWS[v]
                L.render(v, cam, tgt, lens=lens, **kw)
    L.log(f'done in {time.time() - t0:.1f}s')


if __name__ == '__main__':
    main()
