# Wild Horizons — chalet: dimensions, materials and the building shell (walls, floors, roofs,
# porch, deck, chimney). Blender axes: +X east, +Y north, +Z up, origin = parcel centre at ground.
import math

import numpy as np

from chalet_lib import (Builder, MATDEFS, WORK, cube_node, defmat, empty, ramp_node, load_image)

TAN = math.tan(math.radians(32.0))
COS = math.cos(math.radians(32.0))
SIN = math.sin(math.radians(32.0))

FL = 0.30                       # finished floor of the house
HX0, HX1, HY0, HY1 = -4.0, 10.0, 0.4, 8.2      # house, outer faces
WT, PT = 0.25, 0.15             # outer wall / partition thickness
IX0, IX1, IY0, IY1 = HX0 + WT, HX1 - WT, HY0 + WT, HY1 - WT
PLATE = 3.20                    # roof underside at the outer wall face
CEIL = 3.05                     # underside of the flat ceilings (west block)
RIDGE_Y = (HY0 + HY1) / 2
PXE0, PXE1 = 4.35, 4.50         # partition bedroom | living
PXW0, PXW1 = -1.25, -1.10       # partition entrance+bathroom | kitchen+bedroom
PY0, PY1 = 4.00, 4.15           # partition south band | north band
GX0, GX1, GY0, GY1 = -12.0, -4.0, 2.6, 8.2     # garage, outer faces
GW = 0.20
GIX0, GIX1, GIY0, GIY1 = GX0 + GW, GX1, GY0 + GW, GY1 - GW
GS = 0.06                       # garage slab
GPLATE = 3.10
GRIDGE_Y = (GY0 + GY1) / 2
PL, PLP = 0.50, 0.04            # stone plinth height / projection
DECK_X1 = 13.4
DECK_Z = 0.28
ROOF_T = 0.20                   # structural roof thickness (perpendicular)
WALL_TOP = PLATE + 0.20          # eaves walls run up into the roof slab (no light leak)
GWALL_TOP = GPLATE + 0.15
EAVE = 0.55


def house_under(y):
    return PLATE + min(y - HY0, HY1 - y) * TAN


def garage_under(y):
    return GPLATE + min(y - GY0, GY1 - y) * TAN


RIDGE_Z = house_under(RIDGE_Y)
GRIDGE_Z = garage_under(GRIDGE_Y)


class State:
    pass


S = State()
S.ncol = 0
S.cols, S.floors, S.ramps, S.rooms = [], [], [], []
S.doors, S.windows, S.lights, S.switches, S.ix, S.spawns, S.misc = [], [], [], [], [], [], []
S.B = {}


# ---------------------------------------------------------------------------------------------
# materials
# ---------------------------------------------------------------------------------------------

def _np_image(name, arr, colorspace='sRGB'):
    """numpy (h, w, 3|4) float 0..1, row 0 = top -> packed Blender image saved in the work cache."""
    import bpy
    import os
    h, w = arr.shape[:2]
    if arr.shape[2] == 3:
        arr = np.concatenate([arr, np.ones((h, w, 1), dtype=arr.dtype)], axis=2)
    path = os.path.join(WORK, 'tex', name + '.png')
    from PIL import Image
    Image.fromarray((np.clip(arr[:, :, :3], 0, 1) * 255).astype(np.uint8)).save(path)
    return load_image(path, colorspace)


def gen_images():
    """Small procedural textures (tiles, rug, end grain, pictures, clock face, keyboard...)."""
    rng = np.random.default_rng(7)
    out = {}
    # white wall tiles 15 cm, 4x4 tiles
    n = 256
    yy, xx = np.mgrid[0:n, 0:n]
    g = ((xx % 64) < 3) | ((yy % 64) < 3)
    col = np.full((n, n, 3), 0.93)
    col += rng.normal(0, 0.006, (n, n, 1))
    tile_id = (xx // 64 + 7 * (yy // 64)) % 5
    col -= (tile_id[..., None] * 0.006)
    col[g] = (0.62, 0.61, 0.58)
    out['tile_white'] = _np_image('chalet_tile_white', col)
    # height -> normal
    hgt = np.ones((n, n))
    d = np.minimum(np.minimum(xx % 64, 63 - xx % 64), np.minimum(yy % 64, 63 - yy % 64))
    hgt = np.clip(d / 5.0, 0, 1)
    dx = np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)
    dy = np.roll(hgt, 1, 0) - np.roll(hgt, -1, 0)
    nrm = np.stack([-dx * 1.5, -dy * 1.5, np.ones_like(dx)], -1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    out['tile_white_nor'] = _np_image('chalet_tile_white_nor', nrm * 0.5 + 0.5, 'Non-Color')
    # rug: striped / diamond band pattern
    h, w = 256, 384
    yy, xx = np.mgrid[0:h, 0:w]
    base = np.array([0.42, 0.11, 0.09])
    rug = np.tile(base, (h, w, 1)).astype(np.float64)
    cream, navy, ochre = np.array([0.80, 0.72, 0.56]), np.array([0.10, 0.14, 0.22]), np.array([0.66, 0.42, 0.14])
    border = (xx < 22) | (xx > w - 23) | (yy < 22) | (yy > h - 23)
    rug[border] = navy
    inner = ((xx >= 22) & (xx < 30)) | ((xx <= w - 23) & (xx > w - 31)) | ((yy >= 22) & (yy < 30)) | ((yy <= h - 23) & (yy > h - 31))
    rug[inner] = cream
    for cx in (96, 192, 288):
        dd = np.abs(xx - cx) + np.abs(yy - h // 2) * 1.1
        rug[(dd < 44) & ~border & ~inner] = cream
        rug[(dd < 34) & ~border & ~inner] = navy
        rug[(dd < 22) & ~border & ~inner] = ochre
        rug[(dd < 9) & ~border & ~inner] = base
    zz = ((xx + yy) % 16 < 3) & (np.abs(yy - h // 2) > 62) & ~border & ~inner
    rug[zz] = ochre
    rug += rng.normal(0, 0.025, (h, w, 1))
    rug *= (0.92 + 0.08 * ((yy % 2)[..., None]))
    out['rug'] = _np_image('chalet_rug', rug)
    # log end grain
    n = 128
    yy, xx = np.mgrid[0:n, 0:n]
    r = np.hypot(xx - 63.5 + rng.normal(0, 0.4, (n, n)), yy - 63.5) / 63.5
    rings = 0.5 + 0.5 * np.sin(r * 46 + np.sin(np.arctan2(yy - 63.5, xx - 63.5) * 3) * 1.2)
    c = np.array([0.70, 0.52, 0.32])[None, None] * (0.80 + 0.2 * rings[..., None])
    crack = (np.abs(np.arctan2(yy - 63.5, xx - 63.5) - 0.6) < 0.03) & (r > 0.15)
    c[crack] *= 0.45
    c[r > 0.93] = (0.20, 0.13, 0.08)
    out['endgrain'] = _np_image('chalet_endgrain', c)
    # three small pictures in one atlas (lake landscape, forest ridge, topographic map)
    h, w = 256, 768
    pic = np.zeros((h, w, 3))
    X = np.linspace(0, 1, 256)[None, :]
    Y = np.linspace(0, 1, h)[:, None]
    # 1: lake at dawn
    sky = np.array([0.95, 0.72, 0.48])[None, None] * (1 - Y[..., None]) + np.array([0.45, 0.58, 0.78])[None, None] * Y[..., None]
    sky = sky[::-1]
    p1 = np.broadcast_to(sky, (h, 256, 3)).copy()
    for k, (amp, base_y, colr) in enumerate(((0.10, 0.42, (0.36, 0.42, 0.52)), (0.07, 0.50, (0.20, 0.28, 0.32)), (0.04, 0.56, (0.09, 0.16, 0.14)))):
        ridge = base_y + amp * (np.sin(X * (7 + 3 * k) + k) * 0.5 + np.sin(X * (17 + 5 * k) + 2 * k) * 0.3 + rng.normal(0, 0.02, X.shape))
        m = Y > ridge
        p1[np.broadcast_to(m, (h, 256))] = colr
    water = Y > 0.62
    refl = p1[::-1][int(h * 0.24):int(h * 0.24) + h]
    wy = np.broadcast_to(water, (h, 256))
    mirror = p1[np.clip((2 * int(0.62 * h) - np.arange(h)), 0, h - 1)]
    p1[wy] = (mirror * 0.75 + np.array([0.10, 0.16, 0.22]) * 0.25)[wy]
    pic[:, 0:256] = p1
    # 2: autumn forest
    p2 = np.broadcast_to(np.array([0.78, 0.80, 0.78])[None, None] * (1.05 - 0.4 * Y[..., None]), (h, 256, 3)).copy()
    for k in range(60):
        cx, top = rng.uniform(0, 256), rng.uniform(0.25, 0.7)
        wdt = rng.uniform(6, 16)
        colr = np.array([[0.62, 0.30, 0.08], [0.30, 0.36, 0.14], [0.70, 0.50, 0.12], [0.16, 0.24, 0.14]][k % 4]) * rng.uniform(0.7, 1.1)
        xs = np.arange(256)[None, :]
        tri = (np.abs(xs - cx) < wdt * (Y - top) / (1 - top) * 1.6) & (Y > top)
        p2[tri] = colr
    p2[np.broadcast_to(Y > 0.9, (h, 256))] = (0.22, 0.20, 0.12)
    pic[:, 256:512] = p2
    # 3: topographic map
    gx, gy = np.meshgrid(np.linspace(0, 1, 256), np.linspace(0, 1, h))
    hm = np.zeros_like(gx)
    for k in range(9):
        cx, cy, sg, am = rng.uniform(0, 1), rng.uniform(0, 1), rng.uniform(0.08, 0.3), rng.uniform(0.4, 1)
        hm += am * np.exp(-((gx - cx) ** 2 + (gy - cy) ** 2) / (2 * sg * sg))
    p3 = np.broadcast_to(np.array([0.86, 0.82, 0.68])[None, None], (h, 256, 3)).copy()
    p3[hm < 0.55] = (0.62, 0.74, 0.80)
    lines = np.abs((hm * 14) % 1 - 0.5) > 0.44
    p3[lines & (hm >= 0.55)] = (0.45, 0.30, 0.18)
    p3[(np.abs(gx - 0.3 - 0.2 * np.sin(gy * 5)) < 0.006) & (hm >= 0.55)] = (0.7, 0.1, 0.1)
    pic[:, 512:768] = p3
    out['pictures'] = _np_image('chalet_pictures', pic)
    # clock face
    n = 128
    yy, xx = np.mgrid[0:n, 0:n]
    dx, dy = xx - 63.5, yy - 63.5
    r = np.hypot(dx, dy)
    ang = np.arctan2(dx, -dy)
    c = np.full((n, n, 3), 0.92)
    c[r > 60] = (0.12, 0.10, 0.09)
    for k in range(12):
        a = k * math.pi / 6
        m = (np.abs(((ang - a + math.pi) % (2 * math.pi)) - math.pi) < (0.05 if k % 3 == 0 else 0.03)) & (r > 46) & (r < 56)
        c[m] = (0.1, 0.1, 0.1)
    for a, ln, wd in ((math.radians(187), 30, 0.09), (math.radians(90), 44, 0.05)):   # 06:15
        m = (np.abs(((ang - a + math.pi) % (2 * math.pi)) - math.pi) < wd * 20 / np.maximum(r, 1)) & (r < ln)
        c[m] = (0.08, 0.08, 0.08)
    c[r < 3] = (0.6, 0.1, 0.1)
    out['clock'] = _np_image('chalet_clock', c)
    # laptop keyboard
    h, w = 96, 192
    yy, xx = np.mgrid[0:h, 0:w]
    kb = np.full((h, w, 3), 0.16)
    keys = (xx % 12 > 1) & (yy % 12 > 1) & (yy < 60) & (xx > 6) & (xx < w - 6) & (yy > 4)
    kb[keys] = (0.05, 0.05, 0.055)
    pad = (np.abs(xx - w // 2) < 30) & (yy > 66) & (yy < 92)
    kb[pad] = (0.22, 0.22, 0.23)
    out['keyboard'] = _np_image('chalet_keyboard', kb)
    # book spines strip
    h, w = 64, 512
    sp = np.zeros((h, w, 3))
    x = 0
    pal = [(0.45, 0.10, 0.08), (0.10, 0.22, 0.34), (0.16, 0.30, 0.16), (0.62, 0.52, 0.30), (0.30, 0.18, 0.10), (0.70, 0.66, 0.58), (0.12, 0.12, 0.14), (0.55, 0.30, 0.10)]
    while x < w:
        bw = int(rng.integers(9, 22))
        colr = np.array(pal[int(rng.integers(0, len(pal)))]) * rng.uniform(0.7, 1.15)
        sp[:, x:x + bw] = colr
        sp[:, x:x + 1] *= 0.35
        if rng.random() < 0.7:
            y0 = int(rng.integers(8, 20))
            sp[y0:y0 + 3, x + 2:x + bw - 2] = (0.80, 0.68, 0.36)
            sp[h - y0 - 3:h - y0, x + 2:x + bw - 2] = (0.80, 0.68, 0.36)
        x += bw
    out['spines'] = _np_image('chalet_spines', sp)
    # pegboard
    n = 64
    yy, xx = np.mgrid[0:n, 0:n]
    pg = np.full((n, n, 3), 1.0) * np.array([0.52, 0.40, 0.26])
    holes = ((xx % 16 - 8) ** 2 + (yy % 16 - 8) ** 2) < 5
    pg[holes] = (0.10, 0.08, 0.06)
    out['pegboard'] = _np_image('chalet_pegboard', pg)
    # gingham curtain
    n = 64
    yy, xx = np.mgrid[0:n, 0:n]
    a, b = (xx // 8) % 2, (yy // 8) % 2
    gg = np.full((n, n, 3), 0.90)
    gcol = np.array([0.55, 0.14, 0.12])
    gg[(a + b) == 1] = 0.9 * 0.55 + gcol * 0.45
    gg[(a + b) == 2] = gcol
    out['gingham'] = _np_image('chalet_gingham', gg)
    return out


def define_materials():
    img = gen_images()
    S.img = img
    # --- textured (Poly Haven CC0, 1k) -------------------------------------------------------
    defmat('siding', tex='wood_plank_wall', size=2.0, g='u', tint=(1.0, 0.92, 0.84))
    defmat('boards', tex='weathered_planks', size=2.0, g='v', tint=(0.95, 0.80, 0.68))
    defmat('timber', tex='wood_cabinet_worn_long', size=(1.0, 2.0), g='v', tint=(0.80, 0.72, 0.66), npx=512)
    defmat('timber_light', tex='wood_cabinet_worn_long', size=(1.0, 2.0), g='v', tint=(1.25, 1.10, 0.92), npx=512)
    defmat('pine', tex='hinoki_planks', size=1.6, g='u', tint=(1.0, 0.93, 0.82))
    defmat('plaster', tex='painted_plaster_wall', size=2.0, tint=(1.0, 0.965, 0.90), npx=512, nstr=0.6)
    defmat('floor_wood', tex='wood_floor', size=1.8, g='v', tint=(0.92, 0.84, 0.74))
    defmat('deck_wood', tex='weathered_brown_planks', size=2.0, g='u', tint=(0.95, 0.90, 0.85))
    defmat('shingles', tex='roof_slates_02', size=2.0, tint=(0.78, 0.74, 0.70))
    defmat('stone', tex='stone_wall', size=2.0, tint=(0.80, 0.78, 0.76))
    defmat('concrete', tex='concrete_floor_worn_001', size=2.0, npx=512, tint=(1.25, 1.22, 1.18))
    defmat('tile_floor', tex='granite_tile_03', size=1.5, npx=512)
    defmat('osb', tex='oriented_strand_board', size=1.5, px=1024, npx=512, tint=(1.0, 0.95, 0.85))
    defmat('bark', tex='bark_brown_02', size=(0.6, 1.2), g='v', px=512, arm=False)
    # --- procedural images --------------------------------------------------------------------
    defmat('tile_white', image=img['tile_white'], image_nor=img['tile_white_nor'], size=0.6, rough=0.18)
    defmat('rug', image=img['rug'], size=(2.8, 1.8), rough=0.95)
    defmat('rug_b', image=img['rug'], size=(2.1, 1.4), rough=0.95)
    defmat('endgrain', image=img['endgrain'], size=1.0, rough=0.8, capfit=True)
    defmat('pictures', image=img['pictures'], size=1.0, rough=0.5)
    defmat('clockface', image=img['clock'], size=1.0, rough=0.35, capfit=True)
    defmat('keyboard', image=img['keyboard'], size=1.0, rough=0.5)
    defmat('spines', image=img['spines'], size=(1.6, 0.26), rough=0.7)
    defmat('pegboard', image=img['pegboard'], size=0.10, rough=0.8)
    defmat('gingham', image=img['gingham'], size=0.16, rough=0.9, double=True)
    # --- plain colours ------------------------------------------------------------------------
    defmat('metal_black', color=(0.025, 0.025, 0.028), rough=0.55, metal=0.6)
    defmat('cast_iron', color=(0.035, 0.035, 0.038), rough=0.7, metal=0.3)
    defmat('steel', color=(0.62, 0.63, 0.64), rough=0.32, metal=1.0)
    defmat('chrome', color=(0.86, 0.87, 0.88), rough=0.12, metal=1.0)
    defmat('brass', color=(0.72, 0.52, 0.22), rough=0.35, metal=1.0)
    defmat('enamel_white', color=(0.90, 0.90, 0.88), rough=0.22)
    defmat('enamel_cream', color=(0.84, 0.80, 0.68), rough=0.30)
    defmat('ceramic', color=(0.93, 0.93, 0.91), rough=0.10, coat=0.6)
    defmat('cabinet_paint', color=(0.27, 0.36, 0.30), rough=0.45)
    defmat('cabinet_dark', color=(0.11, 0.15, 0.13), rough=0.5)
    defmat('locker_green', color=(0.12, 0.17, 0.12), rough=0.5, metal=0.4)
    defmat('counter_stone', color=(0.10, 0.10, 0.105), rough=0.25)
    defmat('plastic_black', color=(0.03, 0.03, 0.032), rough=0.45)
    defmat('plastic_white', color=(0.86, 0.86, 0.84), rough=0.4)
    defmat('rubber', color=(0.02, 0.02, 0.02), rough=0.9)
    defmat('fabric_curtain', color=(0.66, 0.58, 0.44), rough=0.95, double=True)
    defmat('fabric_green', color=(0.16, 0.24, 0.17), rough=0.95)
    defmat('fabric_plaid', color=(0.42, 0.10, 0.09), rough=0.95)
    defmat('fabric_towel', color=(0.70, 0.72, 0.74), rough=0.98)
    defmat('fabric_mat', color=(0.20, 0.15, 0.10), rough=1.0)
    defmat('coffee', color=(0.05, 0.025, 0.012), rough=0.15)
    defmat('ash', color=(0.09, 0.085, 0.08), rough=1.0)
    defmat('soot', color=(0.015, 0.014, 0.013), rough=0.95)
    defmat('red_paint', color=(0.45, 0.07, 0.05), rough=0.5)
    defmat('shutter', tex='weathered_planks', size=2.0, g='v', tint=(0.34, 0.50, 0.40), px=512, npx=512)
    defmat('garage_paint', color=(0.20, 0.27, 0.23), rough=0.45, metal=0.2)
    defmat('paper', color=(0.88, 0.86, 0.80), rough=0.8)
    # --- special names read by the game -------------------------------------------------------
    defmat('glass', color=(0.72, 0.84, 0.88), rough=0.04, alpha=0.22, opaque=False, nolm=True, ior_spec=0.6)
    defmat('glass_frosted', color=(0.86, 0.90, 0.92), rough=0.55, alpha=0.72, opaque=False, nolm=True)
    defmat('mirror', color=(0.92, 0.93, 0.94), rough=0.02, metal=1.0, nolm=True)
    defmat('screen_tv', color=(0.012, 0.014, 0.018), rough=0.12, emit=(0.02, 0.025, 0.03), nolm=True)
    defmat('screen_computer', color=(0.012, 0.014, 0.018), rough=0.15, emit=(0.02, 0.025, 0.03), nolm=True)
    defmat('collision', color=(1.0, 0.1, 0.8), rough=1.0, nolm=True, opaque=False)
    warm, cool = (1.0, 0.78, 0.50), (0.90, 0.95, 1.0)
    for g in ('living', 'kitchen', 'bedroom', 'bathroom', 'entrance', 'porch', 'deck'):
        defmat('emit_' + g, color=(0.95, 0.90, 0.80), rough=0.5, emit=warm, nolm=True)
    defmat('emit_garage', color=(0.95, 0.95, 0.95), rough=0.5, emit=cool, nolm=True)


# ---------------------------------------------------------------------------------------------
# colliders / walkable surfaces / rooms
# ---------------------------------------------------------------------------------------------

def col(x0, y0, z0, x1, y1, z1, rotz=0.0):
    S.ncol += 1
    name = f'col_{S.ncol}'
    cube_node(name, x0, y0, z0, x1, y1, z1, rotz)
    S.cols.append(dict(name=name, min=[min(x0, x1), min(y0, y1), min(z0, z1)], max=[max(x0, x1), max(y0, y1), max(z0, z1)], rotz=rotz))


def floor(x0, y0, x1, y1, z, surface, thick=0.10):
    name = f'floor_{len(S.floors) + 1}'
    cube_node(name, x0, y0, z - thick, x1, y1, z, props={'surface': surface})
    S.floors.append(dict(name=name, min=[x0, y0], max=[x1, y1], z=z, surface=surface))


def ramp(lo, hi, width, surface):
    name = f'ramp_{len(S.ramps) + 1}'
    ramp_node(name, lo, hi, width, props={'surface': surface})
    S.ramps.append(dict(name=name, lo=list(lo), hi=list(hi), width=width, surface=surface))


def room(name, x0, y0, z0, x1, y1, z1):
    cube_node('room_' + name, x0, y0, z0, x1, y1, z1, coll='rooms')
    S.rooms.append(dict(name=name, min=[x0, y0, z0], max=[x1, y1, z1]))


# ---------------------------------------------------------------------------------------------
# walls
# ---------------------------------------------------------------------------------------------

def op(s0, s1, z0, z1, door=False):
    return dict(s0=s0, s1=s1, z0=z0, z1=z1, door=door)


def wall(B, axis, a0, a1, b0, b1, z0, z1, mneg, mpos, ops=(), mcut=None):
    """axis 'x': runs along x, thickness along y (b0 < b1). mneg faces -b, mpos faces +b."""
    mcut = mcut or mpos
    ops = sorted([o for o in ops if o['z1'] > z0 + 1e-6 and o['z0'] < z1 - 1e-6 and o['s1'] > a0 and o['s0'] < a1],
                 key=lambda o: o['s0'])

    def seg(s0, s1, c0, c1):
        if s1 - s0 < 1e-4 or c1 - c0 < 1e-4:
            return
        if axis == 'x':
            B.box(s0, b0, c0, s1, b1, c1, mcut, mats={'-y': mneg, '+y': mpos})
        else:
            B.box(b0, s0, c0, b1, s1, c1, mcut, mats={'-x': mneg, '+x': mpos})
    cur = a0
    for o in ops:
        seg(cur, o['s0'], z0, z1)
        seg(o['s0'], o['s1'], z0, max(z0, o['z0']))
        seg(o['s0'], o['s1'], min(z1, o['z1']), z1)
        cur = o['s1']
    seg(cur, a1, z0, z1)


def wall_col(axis, a0, a1, b0, b1, z0, z1, ops=()):
    doors = sorted([o for o in ops if o.get('door')], key=lambda o: o['s0'])
    cur = a0
    runs = []
    for o in doors:
        runs.append((cur, o['s0']))
        cur = o['s1']
    runs.append((cur, a1))
    for s0, s1 in runs:
        if s1 - s0 < 0.02:
            continue
        if axis == 'x':
            col(s0, b0, z0, s1, b1, z1)
        else:
            col(b0, s0, z0, b1, s1, z1)


def ext_wall(B, axis, a0, a1, b_out, b_in, top, m_in, ops=(), clad='siding', base=0.0, collide=True):
    out_neg = b_out < b_in
    if out_neg:
        wall(B, axis, a0, a1, b_out - PLP, b_in, base, PL, 'stone', m_in, ops, mcut='stone')
        wall(B, axis, a0, a1, b_out, b_in, PL, top, clad, m_in, ops, mcut='timber')
    else:
        wall(B, axis, a0, a1, b_in, b_out + PLP, base, PL, m_in, 'stone', ops, mcut='stone')
        wall(B, axis, a0, a1, b_in, b_out, PL, top, m_in, clad, ops, mcut='timber')
    if collide:
        wall_col(axis, a0, a1, min(b_out, b_in), max(b_out, b_in), base, top, ops)


def partition(B, axis, a0, a1, b0, b1, mneg, mpos, ops=(), z0=FL - 0.02, z1=CEIL):
    wall(B, axis, a0, a1, b0, b1, z0, z1, mneg, mpos, ops, mcut='timber')
    wall_col(axis, a0, a1, b0, b1, z0, z1, ops)


# clear openings (run s0..s1, height above the local floor); frames are added by chalet_fit
D_ROUGH = 0.04          # lining thickness around door openings (clear 0.90 x 2.05 inside)
DH = 2.05


def dop(s0, s1, zf=FL):
    return op(s0 - D_ROUGH, s1 + D_ROUGH, zf, zf + DH + D_ROUGH, door=True)


OPEN = dict(
    front=(-2.95, -2.05), bedroom=(-0.80, 0.10), bathroom=(-3.30, -2.40), garage_inner=(2.95, 3.85),
    deck=(1.35, 2.25), entrance_kitchen=(1.90, 3.10), garage=(4.15, 6.65),
)
GARAGE_DOOR_H = 2.0
WIN = dict(          # name: (wall, s0, s1, sill, head) heights above the room floor
    entrance=('S', -1.95, -1.45, 1.00, 2.00),
    kitchen=('S', 0.50, 1.70, 1.10, 2.10),
    kitchen2=('S', 3.05, 3.85, 1.10, 2.10),
    living=('S', 5.20, 6.00, 0.80, 2.15),
    living_fix=('S', 6.60, 8.60, 0.80, 2.15),
    bathroom=('N', -2.60, -2.10, 1.45, 2.05),
    bedroom=('N', 0.30, 1.70, 0.95, 2.10),
    living_n=('N', 8.45, 9.35, 0.90, 2.10),
    garage_n=('GN', -6.70, -5.50, 1.15, 1.95),
    garage_s=('GS', -6.90, -5.90, 1.15, 1.95),
)


def wops(wallname, zf=FL):
    return [op(s0, s1, zf + sill, zf + head) for (wn, s0, s1, sill, head) in WIN.values() if wn == wallname]


# east glazed gable: post centres
E_POSTS = (1.25, 2.35, 4.30, 6.25, 7.35)
E_PW = 0.14
E_TRANSOM = (FL + 2.14, FL + 2.32)


def build_shell():
    Bw = S.B['west'] = Builder('chalet_shell_west', lm='west')
    Be = S.B['east'] = Builder('chalet_shell_east', lm='east')
    Bg = S.B['garage'] = Builder('chalet_garage', lm='garage')
    Bx = S.B['ext'] = Builder('chalet_exterior', lm='ext')
    S.B['fit'] = Builder('chalet_fittings', lm='fit')
    S.B['glass'] = Builder('chalet_glass', lm=None)
    Bgl = S.B['glass']

    # ------------------------------------------------------------------ floors ---------------
    Bw.box(IX0 - 0.05, IY0 - 0.05, 0.02, IX1 + 0.05, IY1 + 0.05, FL - 0.02, 'timber', skip='-x+x-y+y-z', occ=True)

    def finish(B, x0, y0, x1, y1, mat, grain=None):
        B.box(x0, y0, FL - 0.02, x1, y1, FL, mat, skip='-x+x-y+y-z', grain=grain, occ=True)
    finish(Be, PXE1, IY0, IX1, IY1, 'floor_wood', 'x')                 # living
    finish(Bw, PXW1, IY0, PXE1, PY0, 'floor_wood', 'x')                # kitchen
    finish(Bw, PXW1, PY1, PXE0, IY1, 'floor_wood', 'x')                # bedroom
    finish(Bw, IX0, PY1, PXW0, IY1, 'tile_floor')                      # bathroom
    finish(Bw, IX0, IY0, PXW0, PY0, 'tile_floor')                      # entrance
    floor(PXE1 - 0.075, IY0 - 0.1, IX1 + 0.1, IY1 + 0.1, FL, 'wood')   # living
    floor(PXW1 - 0.075, IY0 - 0.1, PXE1 - 0.075, PY0 + 0.075, FL, 'wood')   # kitchen
    floor(PXW1 - 0.075, PY0 + 0.075, PXE1 - 0.075, IY1 + 0.1, FL, 'wood')   # bedroom
    floor(IX0 - 0.25, PY0 + 0.075, PXW1 - 0.075, IY1 + 0.1, FL, 'tile')     # bathroom
    floor(IX0 - 0.25, IY0 - 0.25, PXW1 - 0.075, PY0 + 0.075, FL, 'tile')    # entrance (incl. door sills)
    # garage slab
    Bg.box(GX0 + 0.02, GY0 + 0.02, 0.0, GX1 - 0.02, GY1 - 0.02, GS, 'concrete', skip='-x+x-y+y-z', occ=True)
    floor(GX0 - 0.3, GY0, GX1, GY1, GS, 'concrete')

    # ------------------------------------------------------------------ exterior walls -------
    xs_e, xs_k = (PXW0 + PXW1) / 2, (PXE0 + PXE1) / 2
    d = OPEN
    # south wall
    ext_wall(Bw, 'x', HX0, xs_e, HY0, IY0, WALL_TOP, 'pine', [dop(*d['front'])] + wops('S'))
    ext_wall(Bw, 'x', xs_e, PXE1, HY0, IY0, WALL_TOP, 'plaster', wops('S'))
    ext_wall(Be, 'x', PXE1, HX1, HY0, IY0, WALL_TOP, 'pine', wops('S'))
    # north wall
    ext_wall(Bw, 'x', HX0, xs_e, HY1, IY1, WALL_TOP, 'plaster', wops('N'))
    ext_wall(Bw, 'x', xs_e, xs_k, HY1, IY1, WALL_TOP, 'pine', wops('N'))
    ext_wall(Be, 'x', xs_k, HX1, HY1, IY1, WALL_TOP, 'pine', wops('N'))
    # west wall of the house: exterior stretch, then shared with the garage
    ext_wall(Bw, 'y', IY0, GY0, HX0, IX0, PLATE, 'pine', [])
    gdoor = dop(*d['garage_inner'])
    wall(Bw, 'y', GY0, (PY0 + PY1) / 2, HX0, IX0, 0.0, PLATE, 'osb', 'pine', [gdoor], mcut='timber')
    wall(Bw, 'y', (PY0 + PY1) / 2, IY1, HX0, IX0, 0.0, PLATE, 'osb', 'plaster', [], mcut='timber')
    wall_col('y', GY0, IY1, HX0, IX0, 0.0, PLATE, [gdoor])
    # west gable above the plate (seen above the garage roof)
    Bx.prism([(IY0, PLATE), (IY1, PLATE), (IY1, house_under(IY1) + 0.05), (RIDGE_Y, RIDGE_Z + 0.05), (IY0, house_under(IY0) + 0.05)],
             'x', HX0, IX0, 'boards', skip=('cap1',))

    # ------------------------------------------------------------------ partitions -----------
    partition(Bw, 'y', IY0, PY0, PXW0, PXW1, 'pine', 'plaster', [op(d['entrance_kitchen'][0], d['entrance_kitchen'][1], FL, FL + 2.15, door=True)])
    partition(Bw, 'y', PY1, IY1, PXW0, PXW1, 'plaster', 'pine')
    partition(Bw, 'x', IX0, PXW0, PY0, PY1, 'pine', 'plaster', [dop(*d['bathroom'])])
    partition(Bw, 'x', PXW0, PXE0, PY0, PY1, 'plaster', 'pine', [dop(*d['bedroom'])])
    # bedroom | living, full height up to the roof on the living side
    wall(Be, 'y', PY0, IY1, PXE0, PXE1, FL - 0.02, CEIL, 'pine', 'pine', [], mcut='timber')
    wall_col('y', PY0, IY1, PXE0, PXE1, FL - 0.02, CEIL)
    # gable infill above the flat ceilings (closes the attic toward the living room)
    Be.prism([(IY0, CEIL), (IY1, CEIL), (IY1, house_under(IY1) + 0.03), (RIDGE_Y, RIDGE_Z + 0.03), (IY0, house_under(IY0) + 0.03)],
             'x', PXE0, PXE1, 'pine', skip=('cap0',), mats={0: 'timber'})
    # header beam over the kitchen / living opening + its posts
    Be.box(PXE0 - 0.02, IY0, CEIL - 0.24, PXE1 + 0.02, PY0, CEIL, 'timber', grain='y', bevel=0.012)
    Be.box(PXE0 - 0.02, IY0, FL, PXE1 + 0.02, IY0 + 0.17, CEIL - 0.24, 'timber', grain='z', bevel=0.012)
    Be.box(PXE0 - 0.02, PY0 - 0.02, FL, PXE1 + 0.02, PY1 + 0.02, CEIL - 0.24, 'timber', grain='z', bevel=0.012)
    col(PXE0 - 0.02, IY0, FL, PXE1 + 0.02, IY0 + 0.17, CEIL)
    # flat ceiling of the west block + exposed joists
    Bw.box(IX0, IY0, CEIL, PXE1, IY1, CEIL + 0.12, 'pine', skip='-x+x-y+y+z', grain='y', occ=True)
    for x in np.arange(IX0 + 0.55, PXE0 - 0.3, 0.95):
        if abs(x - (PXW0 + PXW1) / 2) < 0.3:
            continue
        for (ya, yb) in ((IY0, PY0), (PY1, IY1)):
            Bw.box(x - 0.045, ya, CEIL - 0.11, x + 0.045, yb, CEIL, 'timber', grain='y', skip='+z')

    # ------------------------------------------------------------------ garage walls ---------
    gz = GS
    ext_wall(Bg, 'x', GX0, GX1, GY1, GIY1, GWALL_TOP, 'osb', wops('GN', gz), clad='boards')
    ext_wall(Bg, 'x', GX0, GX1, GY0, GIY0, GWALL_TOP, 'osb', wops('GS', gz), clad='boards')
    gd = op(d['garage'][0], d['garage'][1], gz, gz + GARAGE_DOOR_H + 0.04, door=True)
    ext_wall(Bg, 'y', GIY0, GIY1, GX0, GIX0, GPLATE, 'osb', [gd], clad='boards')
    Bg.prism([(GIY0, GPLATE), (GIY1, GPLATE), (GIY1, garage_under(GIY1) + 0.05), (GRIDGE_Y, GRIDGE_Z + 0.05), (GIY0, garage_under(GIY0) + 0.05)],
             'x', GX0, GIX0, 'osb', mats={'cap0': 'boards'})
    # garage door lining
    y0, y1 = d['garage']
    for (ya, yb) in ((y0 - 0.02, y0 + 0.05), (y1 - 0.05, y1 + 0.02)):
        Bg.box(GX0 - 0.03, ya, gz, GIX0 - 0.06, yb, gz + GARAGE_DOOR_H + 0.05, 'timber', grain='z')
    Bg.box(GX0 - 0.03, y0 - 0.02, gz + GARAGE_DOOR_H, GIX0 - 0.06, y1 + 0.02, gz + GARAGE_DOOR_H + 0.07, 'timber', grain='y')
    # concrete apron in front of the garage door
    Bx.box(GX0 - 1.2, y0 - 0.3, 0.0, GX0 - PLP, y1 + 0.3, GS - 0.01, 'concrete', skip='-z', bevel=0.01)
    floor(GX0 - 1.2, y0 - 0.3, GX0, y1 + 0.3, GS - 0.01, 'concrete')

    # ------------------------------------------------------------------ east glazed gable ----
    pw = E_PW
    yl, yr = E_POSTS[0] - pw / 2, E_POSTS[-1] + pw / 2
    for (ya, yb) in ((IY0, yl), (yr, IY1)):
        ext_wall(Be, 'y', ya, yb, HX1, IX1, PLATE, 'pine', [])
        top = [(ya, PLATE), (yb, PLATE), (yb, house_under(yb) + 0.03), (ya, house_under(ya) + 0.03)]
        Be.prism(top, 'x', IX1, HX1, 'siding', mats={'cap0': 'pine'})
    dy0, dy1 = d['deck']
    for i, py in enumerate(E_POSTS):
        Be.box(IX1 - 0.03, py - pw / 2, 0.0, HX1 + 0.03, py + pw / 2, house_under(py) - 0.10, 'timber', grain='z', bevel=0.012)
        col(IX1, py - pw / 2, 0.0, HX1, py + pw / 2, FL + 2.4)
    # sill wall below the glazing (not in the door bay)
    sill_z = FL + 0.16
    for a, b in zip(E_POSTS[1:-1], E_POSTS[2:]):
        ext_wall(Be, 'y', a + pw / 2, b - pw / 2, HX1, IX1, sill_z, 'pine', [], collide=False)
        Be.box(IX1 - 0.04, a + pw / 2, sill_z, HX1 + 0.05, b - pw / 2, sill_z + 0.05, 'timber', grain='y', bevel=0.008)
    col(IX1, E_POSTS[1], 0.0, HX1, E_POSTS[-1], FL + 2.4)
    # door bay: sill below the floor line, lining comes with the door
    Be.box(IX1, E_POSTS[0] + pw / 2, 0.0, HX1 + PLP, E_POSTS[1] - pw / 2, FL, 'stone', mats={'+z': 'timber'})
    # transom beam and gable rafters
    Be.box(IX1 - 0.03, yl, E_TRANSOM[0], HX1 + 0.03, yr, E_TRANSOM[1], 'timber', grain='y', bevel=0.012)
    xm = (IX1 + HX1) / 2
    for sgn in (-1, 1):
        ya = HY0 if sgn < 0 else HY1
        Be.obox((xm, ya, PLATE - 0.10 / COS), (xm, RIDGE_Y, RIDGE_Z - 0.10 / COS), WT + 0.06, 0.20, 'timber')
    # glass panes: lower row and gable row
    gx = xm
    bays = list(zip(E_POSTS[:-1], E_POSTS[1:]))
    for bi, (a, b) in enumerate(bays):
        ya, yb = a + pw / 2, b - pw / 2
        if bi > 0:
            z0, z1 = sill_z + 0.05, E_TRANSOM[0]
            Bgl.quad((gx, ya, z0), (gx, yb, z0), (gx, yb, z1), (gx, ya, z1), 'glass')
            for (p, q, r, s) in ((ya, ya + 0.035, z0, z1), (yb - 0.035, yb, z0, z1)):
                Be.box(gx - 0.03, p, r, gx + 0.03, q, s, 'timber', grain='z')
            Be.box(gx - 0.03, ya, z0, gx + 0.03, yb, z0 + 0.035, 'timber', grain='y')
            Be.box(gx - 0.03, ya, z1 - 0.035, gx + 0.03, yb, z1, 'timber', grain='y')
        zb = E_TRANSOM[1]
        za, zc = house_under(ya) - 0.22, house_under(yb) - 0.22
        Bgl.quad((gx, ya, zb), (gx, yb, zb), (gx, yb, zc), (gx, ya, za), 'glass')
    S.east_glass_x = gx

    # ------------------------------------------------------------------ corner posts ---------
    def corner(B, x, y, top, s=0.17):
        B.box(x - s / 2, y - s / 2, PL - 0.02, x + s / 2, y + s / 2, top, 'timber', grain='z', bevel=0.012)
        B.box(x - 0.16, y - 0.16, 0.0, x + 0.16, y + 0.16, PL + 0.02, 'stone', bevel=0.015)
    corner(Bw, HX0 + 0.03, HY0 + 0.03, PLATE)
    corner(Be, HX1 - 0.03, HY0 + 0.03, PLATE)
    corner(Be, HX1 - 0.03, HY1 - 0.03, PLATE)
    corner(Bg, GX0 + 0.03, GY0 + 0.03, GPLATE)
    corner(Bg, GX0 + 0.03, GY1 - 0.03, GPLATE)
    corner(Bw, HX0 + 0.0, GY0 - 0.0, GPLATE)
    corner(Bw, HX0 + 0.0, HY1 - 0.03, GPLATE)

    # ------------------------------------------------------------------ rooms ----------------
    room('living', PXE1, IY0, FL, IX1, IY1, RIDGE_Z)
    room('kitchen', PXW1, IY0, FL, PXE1, PY0, CEIL)
    room('bedroom', PXW1, PY1, FL, PXE0, IY1, CEIL)
    room('bathroom', IX0, PY1, FL, PXW0, IY1, CEIL)
    room('entrance', IX0, IY0, FL, PXW0, PY0, CEIL)
    room('garage', GIX0, GIY0, GS, GIX1, GIY1, GRIDGE_Z)


# ---------------------------------------------------------------------------------------------
# roofs
# ---------------------------------------------------------------------------------------------

def slope_pair(B, x0, x1, y_s, y_n, plate, eave, under='pine', t=ROOF_T, over=(0.04, 0.04), caps=(True, True)):
    """Gable roof (ridge along x) over walls whose outer faces are y_s / y_n."""
    yr = (y_s + y_n) / 2
    zr = plate + (yr - y_s) * TAN
    tv = t / COS
    ts = 0.05 / COS
    so = 0.04
    for sgn, yw in ((-1, y_s), (1, y_n)):
        ye = yw + sgn * eave
        ze = plate - eave * TAN
        yo = ye + sgn * so
        zo = ze - so * TAN
        if sgn < 0:
            poly = [(ye, ze), (yr, zr), (yr, zr + tv), (ye, ze + tv)]
            mats = {0: under, 1: None, 2: None, 3: 'timber'}
            sh = [(yo, zo + tv), (yr, zr + tv), (yr, zr + tv + ts), (yo, zo + tv + ts)]
            smats = {0: None, 1: None, 2: 'shingles', 3: 'shingles'}
        else:
            poly = [(yr, zr), (ye, ze), (ye, ze + tv), (yr, zr + tv)]
            mats = {0: under, 1: 'timber', 2: None, 3: None}
            sh = [(yr, zr + tv), (yo, zo + tv), (yo, zo + tv + ts), (yr, zr + tv + ts)]
            smats = {0: None, 1: 'shingles', 2: 'shingles', 3: None}
        mats['cap0'] = 'timber' if caps[0] else None
        mats['cap1'] = 'timber' if caps[1] else None
        B.prism(poly, 'x', x0, x1, 'timber', mats=mats, side_grain=(1, 0, 0))
        smats['cap0'] = 'shingles' if caps[0] else None
        smats['cap1'] = 'shingles' if caps[1] else None
        B.prism(sh, 'x', x0 - over[0], x1 + over[1], 'shingles', mats=smats)
    # ridge cap
    zt = zr + tv + ts
    B.prism([(yr - 0.16, zt - 0.16 * TAN + 0.012), (yr + 0.16, zt - 0.16 * TAN + 0.012), (yr, zt + 0.035)], 'x',
            x0 - over[0] - (0.01 if caps[0] else 0), x1 + over[1] + (0.01 if caps[1] else 0), 'metal_black', skip=(0,),
            mats={'cap0': 'metal_black' if caps[0] else None, 'cap1': 'metal_black' if caps[1] else None})
    return zr


ROOF_E = HX1 + 1.25          # east verge of the house roof
ROOF_W = HX0 - 0.35


def build_roofs():
    Bx, Be, Bg, Bw = S.B['ext'], S.B['east'], S.B['garage'], S.B['west']
    # main house roof: one piece over the living room (seen from inside -> east lightmap),
    # one over the west block (its attic side is never seen)
    slope_pair(Be, PXE0, ROOF_E, HY0, HY1, PLATE, EAVE, under='pine', over=(0.0, 0.04), caps=(False, True))
    slope_pair(Bx, ROOF_W, PXE0, HY0, HY1, PLATE, EAVE, under='pine', over=(0.04, 0.0), caps=(True, False))
    # barge boards
    for x in (ROOF_W - 0.065, ROOF_E + 0.065):
        for sgn in (-1, 1):
            ya = HY0 - EAVE - 0.04 if sgn < 0 else HY1 + EAVE + 0.04
            za = PLATE - (EAVE + 0.04) * TAN + 0.11 / COS
            Bx.obox((x, ya, za), (x, RIDGE_Y, RIDGE_Z + 0.11 / COS), 0.04, 0.26, 'timber')
    # purlin ends / knee braces under the east overhang
    for py in (HY0 + 0.3, RIDGE_Y, HY1 - 0.3):
        z = house_under(py) - 0.11
        Bx.box(HX1 + 0.03, py - 0.07, z - 0.10, ROOF_E - 0.03, py + 0.07, z + 0.10, 'timber', grain='x', bevel=0.01)
        if abs(py - RIDGE_Y) > 0.1:
            Bx.obox((HX1 + 0.02, py, z - 0.95), (HX1 + 0.95, py, z - 0.08), 0.10, 0.10, 'timber')
    # rafter tails under the long eaves
    for x in np.arange(HX0 + 0.25, HX1 + 1.0, 0.75):
        for sgn, yw in ((-1, HY0), (1, HY1)):
            if sgn < 0 and PORCH['x0'] - 0.3 < x < PORCH['x1'] + 0.3:
                continue
            if sgn > 0 and CH['x0'] - 0.1 < x < CH['x1'] + 0.1:
                continue
            a = (x, yw + sgn * 0.01, PLATE - 0.01 * TAN - 0.075 / COS)
            b = (x, yw + sgn * (EAVE - 0.04), PLATE - (EAVE - 0.04) * TAN - 0.075 / COS)
            Bx.obox(a, b, 0.07, 0.13, 'timber')
    # garage roof
    slope_pair(Bg, GX0 - 0.5, GX1 + 0.02, GY0, GY1, GPLATE, 0.45, under='osb', t=0.16, over=(0.04, 0.0), caps=(True, False))
    for sgn in (-1, 1):
        ya = GY0 - 0.49 if sgn < 0 else GY1 + 0.49
        za = GPLATE - 0.49 * TAN + 0.09 / COS
        Bx.obox((GX0 - 0.565, ya, za), (GX0 - 0.565, GRIDGE_Y, GRIDGE_Z + 0.09 / COS), 0.04, 0.22, 'timber')
    for x in np.arange(GX0 + 0.3, GX1 - 0.2, 0.75):
        for sgn, yw in ((-1, GY0), (1, GY1)):
            if sgn < 0 and -11.6 < x < -8.1:
                continue
            a = (x, yw + sgn * 0.01, GPLATE - 0.01 * TAN - 0.065 / COS)
            b = (x, yw + sgn * 0.41, GPLATE - 0.41 * TAN - 0.065 / COS)
            Bx.obox(a, b, 0.06, 0.11, 'timber')
    # gutters + downpipes (house)
    def gutter(xa, xb, yw, sgn, plate=PLATE, eave=EAVE):
        ye = yw + sgn * (eave + 0.04)
        zt = plate - (eave + 0.04) * TAN + 0.03
        y0, y1 = sorted((ye + sgn * 0.005, ye + sgn * 0.115))
        Bx.box(xa, y0, zt - 0.075, xb, y1, zt, 'metal_black', skip='+z')
        Bx.inner_box(xa + 0.004, y0 + 0.006, zt - 0.069, xb - 0.004, y1 - 0.006, zt, 'metal_black')

    def downpipe(x, yw, sgn, plate=PLATE, eave=EAVE):
        ye = yw + sgn * (eave + 0.10)
        zt = plate - (eave + 0.04) * TAN - 0.045
        yv = yw + sgn * 0.085
        Bx.cyl((x, ye, zt), (x, yv, zt - 0.38), 0.038, 'metal_black', n=8, caps=(False, False))
        Bx.cyl((x, yv, zt - 0.38), (x, yv, 0.12), 0.038, 'metal_black', n=8, caps=(False, True))
    gutter(PORCH['x1'] + 0.32, ROOF_E + 0.03, HY0, -1)
    gutter(ROOF_W - 0.03, CH['x0'] - 0.02, HY1, 1)
    gutter(CH['x1'] + 0.02, ROOF_E + 0.03, HY1, 1)
    downpipe(HX1 - 0.32, HY0, -1)
    downpipe(HX1 - 0.32, HY1, 1)
    downpipe(HX0 + 0.45, HY1, 1)
    gutter(GX0 - 0.53, GX1 - 0.4, GY1, 1, GPLATE, 0.45)
    gutter(GX0 - 0.53, GX1 - 0.02, GY0, -1, GPLATE, 0.45)
    downpipe(GX0 + 0.35, GY0, -1, GPLATE, 0.45)
    downpipe(GX0 + 0.35, GY1, 1, GPLATE, 0.45)

    # --- living room trusses (king post) -------------------------------------------------
    zt0 = PLATE
    for x in (PXE1 + 0.09, 6.25, 8.0):
        Be.box(x - 0.08, IY0, zt0, x + 0.08, IY1, zt0 + 0.22, 'timber', grain='y', bevel=0.012)     # tie beam
        Be.box(x - 0.08, RIDGE_Y - 0.08, zt0 + 0.22, x + 0.08, RIDGE_Y + 0.08, RIDGE_Z - 0.05, 'timber', grain='z', bevel=0.012)
        for sgn in (-1, 1):
            yw = IY0 if sgn < 0 else IY1
            Be.obox((x, yw, house_under(yw) - 0.11 / COS), (x, RIDGE_Y, RIDGE_Z - 0.11 / COS), 0.14, 0.20, 'timber')
            ym = RIDGE_Y + sgn * 1.9
            Be.obox((x, RIDGE_Y + sgn * 0.06, zt0 + 0.30), (x, ym, house_under(ym) - 0.20), 0.11, 0.11, 'timber')
    # ridge beam and purlins
    Be.box(PXE1, RIDGE_Y - 0.07, RIDGE_Z - 0.26, IX1, RIDGE_Y + 0.07, RIDGE_Z + 0.0, 'timber', grain='x')
    for sgn in (-1, 1):
        for off in (1.25, 2.55):
            y = RIDGE_Y + sgn * off
            z = house_under(y)
            Be.obox((PXE1, y, z - 0.054 / COS), (IX1, y, z - 0.054 / COS), 0.14, 0.10, 'timber', roll=-sgn * 32.0)
    # garage: simple tie beams + rafters
    for x in (-10.0, -8.0, -6.0):
        Bg.box(x - 0.05, GIY0, GPLATE - 0.02, x + 0.05, GIY1, GPLATE + 0.14, 'timber_light', grain='y')
        for sgn in (-1, 1):
            yw = GIY0 if sgn < 0 else GIY1
            Bg.obox((x, yw, garage_under(yw) - 0.08 / COS), (x, GRIDGE_Y, GRIDGE_Z - 0.08 / COS), 0.05, 0.14, 'timber_light')


# ---------------------------------------------------------------------------------------------
# porch, deck, chimney, yard
# ---------------------------------------------------------------------------------------------
PORCH = dict(x0=-4.0, x1=-1.0, y0=-1.25, y1=HY0)
CH = dict(x0=6.65, x1=7.95, y1=8.82, top=6.75)


def build_porch():
    Bx = S.B['ext']
    p = PORCH
    x0, x1, y0, y1 = p['x0'], p['x1'], p['y0'], p['y1']
    z = DECK_Z
    # floor: joist frame + boards
    Bx.box(x0, y0, z - 0.035, x1, y1 - PLP, z, 'deck_wood', grain='x', skip='-z')
    Bx.box(x0 + 0.02, y0 + 0.02, 0.0, x1 - 0.02, y1 - PLP, z - 0.035, 'timber', skip='+z-z+y')
    floor(x0, y0, x1, y1 + 0.02, z, 'wood')
    # steps (south)
    sx0, sx1 = -3.25, -1.75
    for i, (ya, yb, zt) in enumerate(((y0 - 0.30, y0, z - 0.095), (y0 - 0.60, y0 - 0.30, z - 0.19))):
        Bx.box(sx0, ya, zt - 0.04, sx1, yb, zt, 'deck_wood', grain='x')
        Bx.box(sx0 + 0.03, ya + 0.02, 0.0, sx1 - 0.03, yb, zt - 0.04, 'timber', skip='+z-z')
    ramp((-2.5, y0 - 0.66, 0.0), (-2.5, y0 + 0.02, z), 1.5, 'wood')
    # posts + beam
    pz = 2.72
    px = (x0 + 0.15, x1 - 0.15)
    for x in px:
        Bx.box(x - 0.08, y0 + 0.07, z, x + 0.08, y0 + 0.23, pz, 'timber', grain='z', bevel=0.012)
        Bx.box(x - 0.11, y0 + 0.04, z, x + 0.11, y0 + 0.26, z + 0.10, 'stone', bevel=0.01)
        col(x - 0.09, y0 + 0.06, z, x + 0.09, y0 + 0.24, pz)
        # knee braces
        s = 1 if x < -2.5 else -1
        Bx.obox((x + s * 0.06, y0 + 0.15, pz - 0.55), (x + s * 0.60, y0 + 0.15, pz - 0.02), 0.08, 0.08, 'timber')
    Bx.box(x0 + 0.02, y0 + 0.06, pz, x1 - 0.02, y0 + 0.24, pz + 0.18, 'timber', grain='x', bevel=0.012)
    for x in px:
        Bx.box(x - 0.07, y0 + 0.24, pz, x + 0.07, y1, pz + 0.16, 'timber', grain='y')
    # low side rails (west + east of the porch)
    for x in (x0 + 0.15, x1 - 0.15):
        Bx.box(x - 0.045, y0 + 0.23, z + 0.86, x + 0.045, y1 - PLP, z + 0.92, 'timber', grain='y')
        Bx.box(x - 0.025, y0 + 0.23, z + 0.10, x + 0.025, y1 - PLP, z + 0.14, 'timber', grain='y')
        n = 9
        for i in range(1, n):
            yy = y0 + 0.23 + (y1 - PLP - y0 - 0.23) * i / n
            Bx.box(x - 0.014, yy - 0.014, z + 0.14, x + 0.014, yy + 0.014, z + 0.86, 'timber', grain='z', skip='+z-z')
        col(x - 0.05, y0 + 0.23, z, x + 0.05, y1, z + 0.95)
    # flat board ceiling
    Bx.box(x0 + 0.02, y0 + 0.24, pz + 0.16, x1 - 0.02, y1, pz + 0.19, 'pine', grain='y', skip='+z')
    # small gable roof running into the main roof
    xc = (x0 + x1) / 2
    hw = (x1 - x0) / 2 + 0.25
    ez = pz + 0.19 - 0.25 * TAN          # underside at the eave edge
    rz = ez + hw * TAN
    ys = y0 - 0.35
    tv = 0.12 / COS
    ts = 0.05 / COS
    main_top0 = PLATE + (ROOF_T + 0.05) / COS            # main roof top surface at y = HY0

    def y_valley(d):                                    # d: horizontal distance from the porch eave edge
        return HY0 + (ez + tv + ts + d * TAN - main_top0) / TAN + 0.06
    yv_r = y_valley(hw)
    yv_e = max(y_valley(0.0), HY0 - 0.02)
    for sgn in (-1, 1):
        xe = xc + sgn * hw
        pts_under = [(xe, ys, ez), (xc, ys, rz), (xc, yv_r, rz), (xe, yv_e, ez)]
        if sgn > 0:
            pts_under = [pts_under[1], pts_under[0], pts_under[3], pts_under[2]]
        sh = [(q[0], q[1], q[2] + tv + ts) for q in pts_under]
        Bx.face(list(reversed(pts_under)), 'pine', grain=(0, 1, 0))
        Bx.face(sh, 'shingles')
        a, b = pts_under[0], pts_under[1]
        Bx.face([a, b, (b[0], b[1], b[2] + tv + ts), (a[0], a[1], a[2] + tv + ts)], 'timber')
        e0, e1 = (pts_under[0], pts_under[3]) if sgn < 0 else (pts_under[1], pts_under[2])
        q = [e0, e1, (e1[0], e1[1], e1[2] + tv + ts), (e0[0], e0[1], e0[2] + tv + ts)]
        if sgn < 0:
            q.reverse()
        Bx.face(q, 'timber')
    zt = rz + tv + ts
    Bx.prism([(xc - 0.14, zt - 0.14 * TAN + 0.012), (xc + 0.14, zt - 0.14 * TAN + 0.012), (xc, zt + 0.035)], 'y',
             ys - 0.01, yv_r, 'metal_black', skip=(0,))
    # gable truss + boards on the south face
    yt = y0 + 0.15
    for sgn in (-1, 1):
        xa = xc + sgn * (hw - 0.27)
        Bx.obox((xa, yt, ez + 0.27 * TAN - 0.075 / COS), (xc, yt, rz - 0.075 / COS), 0.10, 0.13, 'timber')
    Bx.box(xc - 0.06, y0 + 0.09, pz + 0.18, xc + 0.06, y0 + 0.21, rz - 0.10, 'timber', grain='z')
    Bx.prism([(x0 + 0.01, pz + 0.18), (x1 - 0.01, pz + 0.18), (xc, rz - 0.01)], 'y', y0 + 0.215, y0 + 0.235, 'boards')


def build_deck():
    Bx = S.B['ext']
    x0, x1, y0, y1, z = HX1 + PLP, DECK_X1, 0.2, 8.4, DECK_Z
    Bx.box(x0, y0, z - 0.035, x1, y1, z, 'deck_wood', grain='y', skip='-z')
    # rim joists + posts
    for (a, b, c, e) in ((x0, y0, x1, y0 + 0.06), (x0, y1 - 0.06, x1, y1), (x1 - 0.06, y0, x1, y1)):
        Bx.box(a, b, z - 0.26, c, e, z - 0.035, 'timber', grain='long', skip='+z')
    for x in (x0 + 0.15, (x0 + x1) / 2, x1 - 0.12):
        for y in (y0 + 0.12, 2.9, 5.6, y1 - 0.12):
            Bx.box(x - 0.07, y - 0.07, 0.0, x + 0.07, y + 0.07, z - 0.035, 'timber', grain='z', skip='+z')
    floor(HX1 - 0.02, y0, x1, y1, z, 'wood')
    # steps on the east side, in front of the deck door
    sy0, sy1 = 0.9, 2.9
    for (xa, xb, zt) in ((x1, x1 + 0.30, z - 0.095), (x1 + 0.30, x1 + 0.60, z - 0.19)):
        Bx.box(xa, sy0, zt - 0.04, xb, sy1, zt, 'deck_wood', grain='y')
        Bx.box(xa, sy0 + 0.03, 0.0, xb - 0.02, sy1 - 0.03, zt - 0.04, 'timber', skip='+z-z')
    ramp((x1 + 0.66, (sy0 + sy1) / 2, 0.0), (x1 - 0.02, (sy0 + sy1) / 2, z), sy1 - sy0, 'wood')
    S.deck = dict(x0=x0, x1=x1, y0=y0, y1=y1, z=z, steps=(sy0, sy1))
    # railing
    rh = 1.0

    def rail(ax, a0, a1, c):
        """ax 'x': runs along x at y=c ; ax 'y': runs along y at x=c"""
        n = max(1, round((a1 - a0) / 1.6))
        for i in range(n + 1):
            s = a0 + (a1 - a0) * i / n
            if ax == 'x':
                Bx.box(s - 0.045, c - 0.045, z, s + 0.045, c + 0.045, z + rh + 0.04, 'timber', grain='z', bevel=0.008)
            else:
                Bx.box(c - 0.045, s - 0.045, z, c + 0.045, s + 0.045, z + rh + 0.04, 'timber', grain='z', bevel=0.008)
        for (zb, zt_, w) in ((z + rh - 0.04, z + rh, 0.11), (z + 0.09, z + 0.13, 0.05)):
            if ax == 'x':
                Bx.box(a0, c - w / 2, zb, a1, c + w / 2, zt_, 'timber', grain='x')
            else:
                Bx.box(c - w / 2, a0, zb, c + w / 2, a1, zt_, 'timber', grain='y')
        m = max(1, int((a1 - a0) / 0.13))
        for i in range(1, m):
            s = a0 + (a1 - a0) * i / m
            if ax == 'x':
                Bx.box(s - 0.014, c - 0.014, z + 0.13, s + 0.014, c + 0.014, z + rh - 0.04, 'timber', grain='z', skip='+z-z')
            else:
                Bx.box(c - 0.014, s - 0.014, z + 0.13, c + 0.014, s + 0.014, z + rh - 0.04, 'timber', grain='z', skip='+z-z')
        if ax == 'x':
            col(a0, c - 0.05, z, a1, c + 0.05, z + rh)
        else:
            col(c - 0.05, a0, z, c + 0.05, a1, z + rh)
    rail('x', x0 + 0.06, x1 - 0.05, y0 + 0.05)
    rail('x', x0 + 0.06, x1 - 0.05, y1 - 0.05)
    rail('y', y0 + 0.05, sy0, x1 - 0.05)
    rail('y', sy1, y1 - 0.05, x1 - 0.05)


def build_chimney():
    Bx, Be = S.B['ext'], S.B['east']
    c = CH
    # exterior stack: wide base, shoulder, shaft
    Bx.box(c['x0'], HY1 - 0.02, 0.0, c['x1'], c['y1'], 3.3, 'stone', bevel=0.02, skip='-y-z')
    Bx.prism([(c['x0'], 3.3), (c['x1'], 3.3), (c['x1'] - 0.25, 3.9), (c['x0'] + 0.25, 3.9)], 'y', HY1 - 0.02, c['y1'], 'stone', skip=('cap1',))
    Bx.box(c['x0'] + 0.25, HY1 - 0.30, 3.9, c['x1'] - 0.25, c['y1'], c['top'], 'stone', bevel=0.02, skip='-z')
    Bx.box(c['x0'] + 0.19, HY1 - 0.36, c['top'], c['x1'] - 0.19, c['y1'] + 0.06, c['top'] + 0.09, 'concrete', bevel=0.015)
    xm = (c['x0'] + c['x1']) / 2
    ym = (HY1 - 0.30 + c['y1']) / 2
    Bx.cyl((xm, ym, c['top'] + 0.09), (xm, ym, c['top'] + 0.42), 0.13, 'metal_black', n=12, caps=(False, True))
    Bx.cyl((xm, ym, c['top'] + 0.42), (xm, ym, c['top'] + 0.46), 0.20, 'metal_black', n=12)
    col(c['x0'], HY1, 0.0, c['x1'], c['y1'], 3.5)
    S.misc.append(('smoke_chimney', (xm, ym, c['top'] + 0.50)))
    # interior stone breast behind the stove, up to the roof
    bx0, bx1, by0 = 6.55, 8.05, IY1 - 0.42
    Be.box(bx0, by0, FL, bx1, IY1, house_under(by0) + 0.02, 'stone', skip='+y-z', bevel=0.02)
    col(bx0, by0, FL, bx1, IY1, 3.4)
    # hearth pad
    Be.box(bx0 - 0.25, by0 - 1.25, FL, bx1 + 0.25, by0, FL + 0.07, 'stone', skip='-z', bevel=0.015)
    floor(bx0 - 0.25, by0 - 1.25, bx1 + 0.25, by0, FL + 0.07, 'stone', thick=0.07)
    # timber mantel
    Be.box(bx0 - 0.06, by0 - 0.20, FL + 1.52, bx1 + 0.06, by0 + 0.02, FL + 1.62, 'timber', grain='x', bevel=0.015)
    S.breast = dict(x0=bx0, x1=bx1, y0=by0)


def build_yard():
    from mathutils import Matrix, Vector
    Bx = S.B['ext']
    # --- log store: lean-to against the south wall of the garage ---------------------------
    x0, x1, yw = -11.4, -8.3, GY0 - PLP
    y0 = yw - 0.95
    for x in (x0 + 0.05, (x0 + x1) / 2, x1 - 0.05):
        Bx.box(x - 0.05, y0, 0.0, x + 0.05, y0 + 0.10, 1.75, 'timber', grain='z')
        Bx.box(x - 0.05, yw - 0.10, 0.0, x + 0.05, yw, 2.05, 'timber', grain='z')
        Bx.obox((x, yw + 0.0, 2.12), (x, y0 - 0.22, 1.72), 0.06, 0.10, 'timber')
    Bx.box(x0, y0 + 0.02, 0.10, x1, yw - 0.02, 0.16, 'timber', grain='x')
    # roof sheet
    dz = (2.12 - 1.72) / (yw - (y0 - 0.22))
    r = [(x0 - 0.15, y0 - 0.28, 1.72 + 0.055 - 0.06 * dz), (x1 + 0.15, y0 - 0.28, 1.72 + 0.055 - 0.06 * dz), (x1 + 0.15, yw, 2.12 + 0.055), (x0 - 0.15, yw, 2.12 + 0.055)]
    Bx.face(r, 'shingles')
    Bx.face([(q[0], q[1], q[2] - 0.03) for q in reversed(r)], 'boards')
    Bx.face([r[0], (r[0][0], r[0][1], r[0][2] - 0.03), (r[1][0], r[1][1], r[1][2] - 0.03), r[1]][::-1], 'timber')
    for i in (0, 1):
        a, b = (r[3], r[0]) if i == 0 else (r[1], r[2])
        Bx.face([a, b, (b[0], b[1], b[2] - 0.03), (a[0], a[1], a[2] - 0.03)][::-1], 'timber')
    # stacked logs (ends facing south)
    rng = np.random.default_rng(3)
    rows, z = 0, 0.16
    while z < 1.45:
        r_ = 0.075 + rng.uniform(-0.012, 0.012)
        x = x0 + 0.13 + (0.07 if rows % 2 else 0.0)
        while x < x1 - 0.14:
            rr = r_ + rng.uniform(-0.015, 0.015)
            L = 0.62 + rng.uniform(-0.08, 0.05)
            ys = y0 + 0.12 + rng.uniform(0.0, 0.07)
            Bx.cyl((x, ys, z + rr), (x, ys + L, z + rr), rr, 'bark', n=7, cap_mat='endgrain', caps=(True, False))
            x += rr * 2 + 0.008
        z += r_ * 2 * 0.88
        rows += 1
    col(x0, y0, 0.0, x1, yw, 1.75)
    S.woodpile = ((x0 + x1) / 2, y0, 1.0)
    # --- chopping block with axe -------------------------------------------------------------
    bx, by = -9.6, -1.2
    Bx.cyl((bx, by, 0.0), (bx, by, 0.46), 0.26, 'bark', n=14, cap_mat='endgrain', caps=(False, True))
    col(bx - 0.24, by - 0.24, 0.0, bx + 0.24, by + 0.24, 0.46)
    M = Matrix.Translation((bx + 0.03, by, 0.475)) @ Matrix.Rotation(math.radians(-68), 4, 'Y')

    def mb(a0, b0, c0, a1, b1, c1, mat, **kw):
        Bx.box(a0, b0, c0, a1, b1, c1, mat, M=M @ Matrix.Translation(((a0 + a1) / 2, (b0 + b1) / 2, (c0 + c1) / 2)), **kw)
    mb(-0.017, -0.012, -0.04, 0.017, 0.012, 0.72, 'timber_light', grain='z', bevel=0.004)      # handle (local z)
    mb(-0.045, -0.017, -0.035, 0.040, 0.017, 0.045, 'steel')                                  # poll
    hv = [M @ Vector(q) for q in ((-0.045, -0.017, -0.035), (-0.045, 0.017, -0.035), (-0.045, 0.017, 0.045), (-0.045, -0.017, 0.045),
                                  (-0.135, 0.0, -0.055), (-0.135, 0.0, 0.065))]
    ctr = M @ Vector((-0.09, 0, 0))
    for f in ((0, 4, 5, 3), (1, 2, 5, 4), (0, 1, 4), (3, 5, 2)):
        pts = [hv[i] for i in f]
        n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
        c = sum(pts, Vector((0, 0, 0))) / len(pts)
        if n.dot(c - ctr) < 0:
            pts.reverse()
        Bx.face([tuple(q) for q in pts], 'steel')
    # a few split logs on the ground
    for (lx, ly, la) in ((-9.0, -1.5, 20), (-9.25, -0.75, 110), (-10.1, -1.75, 65)):
        dx, dy = math.cos(math.radians(la)) * 0.2, math.sin(math.radians(la)) * 0.2
        Bx.cyl((lx - dx, ly - dy, 0.07), (lx + dx, ly + dy, 0.07), 0.07, 'bark', n=7, cap_mat='endgrain')
    # --- mailbox near the driveway (door facing west) ------------------------------------------
    mx, my = -17.2, 10.2
    Bx.box(mx - 0.05, my - 0.05, 0.0, mx + 0.05, my + 0.05, 1.05, 'timber', grain='z', bevel=0.008)
    Bx.box(mx - 0.26, my - 0.10, 1.05, mx + 0.22, my + 0.10, 1.09, 'timber', grain='x')
    Bx.box(mx - 0.25, my - 0.085, 1.09, mx + 0.21, my + 0.085, 1.21, 'red_paint', skip='+z')
    n = 8
    arc = [(my + 0.085 - 0.17 * i / n, 1.21 + 0.085 * math.sin(math.pi * i / n) * 0.9) for i in range(n + 1)]
    Bx.prism(arc, 'x', mx - 0.25, mx + 0.21, 'red_paint', skip=(n,))
    Bx.box(mx - 0.262, my - 0.07, 1.10, mx - 0.25, my + 0.07, 1.27, 'red_paint', skip='+x')         # door plate
    Bx.box(mx - 0.275, my - 0.012, 1.20, mx - 0.262, my + 0.012, 1.225, 'steel')
    Bx.box(mx + 0.02, my + 0.085, 1.16, mx + 0.03, my + 0.095, 1.34, 'steel')                       # flag
    Bx.box(mx + 0.02, my + 0.085, 1.28, mx + 0.12, my + 0.095, 1.34, 'red_paint')
    col(mx - 0.26, my - 0.10, 0.0, mx + 0.22, my + 0.10, 1.3)
    S.mailbox = (mx - 0.27, my, 1.18)
    # --- doormat -------------------------------------------------------------------------------
    Bx.box(-2.95, HY0 - 0.62, DECK_Z, -2.05, HY0 - 0.12, DECK_Z + 0.015, 'fabric_mat', skip='-z')
