# -*- coding: utf-8 -*-
"""Wild Horizons — Pine Creek Junction: general store / outfitter (shell, porch, furnished interior)."""
import math, random
import numpy as np
import station_lib as L
from station_lib import rrect, circle, col, colc, Geo, wall, window
from station_site import FZ, SLAB, decal, grime_band

X0, X1, Y0, Y1 = -6.0, 6.0, 9.0, 18.0
T = 0.2
EAVE = 3.5; RIDGE = 5.0; FRONT = 5.4; CEIL = 3.2
WZ, WH = 0.92, 2.62          # shop window sill / head (absolute)

SIDE = {'box_1': '#yellow', 'box_2': '#olive', 'box_3': '#red', 'box_4': '#ltblue', 'box_5': '#paper', 'box_6': '#blue',
        'box_7': '#brown', 'box_8': '#tan', 'bag_1': '#red', 'bag_2': '#black', 'bag_3': '#blue', 'bag_4': '#plastic_g',
        'drink_1': '#dkred', 'drink_2': '#ltblue', 'drink_3': '#brown', 'drink_4': '#yellow', 'drink_5': '#orange', 'drink_6': '#white',
        'oil_1': '#black', 'oil_2': '#red', 'oil_3': '#plastic_g', 'oil_4': '#blue'}
GROCERY = [('box', 'box_%d' % i) for i in range(1, 9)] + [('can', 'can_%d' % i) for i in range(1, 7)] + [('bag', 'bag_%d' % i) for i in range(1, 5)]
SNACKS = [('bag', 'bag_%d' % i) for i in range(1, 5)] + [('box', 'box_2'), ('box', 'box_3'), ('box', 'box_8')]
DRINKS = [('bottle', 'drink_%d' % i) for i in range(1, 7)]
MOTOR = [('bottle', 'oil_%d' % i) for i in range(1, 5)] + [('box', 'box_5'), ('can', 'can_6')]


def can(g, cx, cy, z, r, h, rect, n=8, top='#galv'):
    """Cylinder wrapped with a label; the label centre faces local -Y."""
    u0, v0, u1, v1 = L.ATLAS['labels'][rect]
    pts = []
    for zz in (z, z + h):
        for i in range(n):
            a = -math.pi + 2 * math.pi * i / n
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a), zz))
    faces = []; uvs = []
    tri = lambda t: 2 * t if t <= 0.5 else 2 - 2 * t      # label on the front half, mirrored on the back
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
        ua = u0 + tri(i / n) * (u1 - u0); ub = u0 + tri((i + 1) / n) * (u1 - u0)
        uvs.append([(ua, v0), (ub, v0), (ub, v1), (ua, v1)])
    g.add(pts, faces, 'labels', uvs=uvs, smooth=True)
    g.cap(pts[n:], top)


def bottle(g, cx, cy, z, r, h, rect, n=6):
    can(g, cx, cy, z, r, h * 0.68, rect, n=n, top=SIDE.get(rect, '#white'))
    g.cyl(cx, cy, z + h * 0.68, z + h * 0.92, r * 0.42, SIDE.get(rect, '#white'), n=n, caps=(False, False))
    g.cyl(cx, cy, z + h * 0.92, z + h, r * 0.48, '#white' if rect != 'drink_6' else '#blue', n=n, caps=(False, True))


def stock(g, rnd, length, kinds, depth=0.3, zmax=0.3):
    """Fill a shelf run: local +X along the shelf, items face local -Y, depth towards +Y."""
    x = 0.015
    while x < length - 0.08:
        kind, name = rnd.choice(kinds)
        n = rnd.randint(3, 6)
        if kind in ('box', 'bag'):
            w = rnd.uniform(0.12, 0.165) if kind == 'box' else 0.17
            h = min(zmax - 0.02, w * (1.4 if kind == 'box' else 1.25))
            d = min(depth, 0.24 if kind == 'box' else 0.12)
            for _ in range(n):
                if x + w > length:
                    break
                if rnd.random() > 0.07:
                    y0 = 0.008 + rnd.uniform(0, 0.02)
                    g.box(x + 0.004, x + w - 0.004, y0, y0 + d, 0, h, SIDE.get(name, '#card'), skip='-z', labels={'-y': ('labels', name)})
                x += w
        elif kind == 'parts':
            w = rnd.uniform(0.27, 0.34); h = min(zmax - 0.03, w / 1.54); d = min(depth, 0.3)
            for _ in range(rnd.randint(1, 3)):
                if x + w > length:
                    break
                if rnd.random() > 0.1:
                    y0 = 0.01 + rnd.uniform(0, 0.03)
                    g.box(x + 0.004, x + w - 0.004, y0, y0 + d, 0, h, '#card', skip='-z', labels={'-y': ('labels', name)})
                    if 2 * h + 0.03 < zmax and rnd.random() > 0.55:
                        g.box(x + 0.012, x + w - 0.012, y0 + 0.01, y0 + d, h, 2 * h, '#card', skip='-z', labels={'-y': ('labels', name)})
                x += w
        elif kind == 'can':
            r, hh = 0.04, 0.105
            for _ in range(n + 1):
                if x + 2 * r > length:
                    break
                lv = 2 if (zmax > 0.24 and rnd.random() > 0.25) else 1
                for k in range(lv):
                    can(g, x + r, 0.012 + r, k * hh, r, hh, name)
                x += 2 * r + 0.004
        else:
            r = 0.036; hh = min(zmax - 0.03, 0.25)
            for _ in range(n):
                if x + 2 * r > length:
                    break
                if rnd.random() > 0.06:
                    bottle(g, x + r, 0.012 + r, 0, r, hh, name)
                x += 2 * r + 0.006
        x += 0.02


def tags(g, a, b, n, z, face_len=0.5):
    """Shelf-edge price strips from point a to b (local), facing n."""
    a = np.array(a, float); b = np.array(b, float)
    Ln = float(np.linalg.norm(b - a)); k = max(1, int(round(Ln / face_len)))
    for i in range(k):
        c = a + (b - a) * (i + 0.5) / k
        g.label('labels', 'price_tags', (c[0], c[1], z), n, Ln / k, 0.027, off=0.002)


# ----------------------------------------------------------------------------- shell
def shell(C):
    g = C.shop; gg = C.glass
    wall(g, 'x', X0, X1, Y0, Y0 + T, 0, EAVE, 'siding', 'plaster',
         [(-5.3, -1.0, WZ, WH, 'win'), (-0.5, 0.5, FZ, WH, 'door'), (1.0, 5.3, WZ, WH, 'win')])
    wall(g, 'x', X0, X1, Y0, Y0 + T, EAVE, FRONT, 'siding', 'siding', [], top=True)            # false front
    wall(g, 'x', X0, X1, Y1, Y1 - T, 0, EAVE, 'siding', 'plaster', [(3.9, 4.8, FZ, 2.27, 'door')])
    wall(g, 'y', Y0 + T, Y1 - T, X0, X0 + T, 0, EAVE, 'siding', 'plaster', [])
    wall(g, 'y', Y0 + T, Y1 - T, X1, X1 - T, 0, EAVE, 'siding', 'plaster', [(14.2, 15.6, 1.45, 2.4, 'win')])
    g.extrude([(X0, EAVE), (X1, EAVE), (0, RIDGE)], Y1 - T, Y1, 'siding', axis='y')            # north gable
    # concrete plinth
    for a, b, c, d in ((X0 - 0.03, -0.5, Y0 - 0.03, Y0), (0.5, X1 + 0.03, Y0 - 0.03, Y0), (X0 - 0.03, 3.9, Y1, Y1 + 0.03),
                       (4.8, X1 + 0.03, Y1, Y1 + 0.03), (X0 - 0.03, X0, Y0, Y1), (X1, X1 + 0.03, Y0, Y1)):
        g.box(a, b, c, d, 0, 0.34, 'concrete')
    # corner boards, cornice
    for cx, sx in ((X0, -1), (X1, 1)):
        xa, xb = (cx - 0.025, cx + 0.11) if sx < 0 else (cx - 0.11, cx + 0.025)
        g.box(xa, xb, Y0 - 0.025, Y0, 0.34, FRONT, '#trim')
        g.box(min(cx, cx + sx * 0.025), max(cx, cx + sx * 0.025), Y0, Y0 + T + 0.02, 0.34, FRONT, '#trim')
        g.box(min(cx, cx + sx * 0.025), max(cx, cx + sx * 0.025), Y1 - 0.11, Y1 + 0.025, 0.34, EAVE - 0.1, '#trim')
        g.box(xa, xb, Y1, Y1 + 0.025, 0.34, EAVE - 0.1, '#trim')
    g.box(X0 - 0.06, X1 + 0.06, Y0 - 0.05, Y0, FRONT - 0.16, FRONT, '#trim')
    g.box(X0 - 0.14, X1 + 0.14, Y0 - 0.12, Y0 + T + 0.06, FRONT, FRONT + 0.08, '#trim')
    # roof (ridge north-south), fascias, gutters, ridge cap, vents
    g.extrude([(-6.45, 3.36), (0, 4.97), (6.45, 3.36), (6.45, 3.43), (0, 5.05), (-6.45, 3.43)], Y0 + T, Y1 + 0.35, 'roof_metal', axis='y')
    g.box(-0.16, 0.16, Y0 + T, Y1 + 0.37, 5.02, 5.075, '#dkred')
    for sx in (-1, 1):
        g.box(sx * 6.45 - 0.02, sx * 6.45 + 0.02, Y0 + T, Y1 + 0.35, 3.24, 3.42, '#trim')
        xa, xb = sorted((sx * 6.47, sx * 6.6))
        g.box(xa, xb, Y0 + T, Y1 + 0.35, 3.27, 3.37, '#ltgrey')
        g.tube([(sx * 6.53, Y1 + 0.3, 3.28), (sx * 6.53, Y1 + 0.3, 3.1), (sx * 6.1, Y1 + 0.09, 2.85), (sx * 6.1, Y1 + 0.09, 0.2), (sx * 6.1, Y1 + 0.25, 0.08)],
               0.04, '#ltgrey', n=6)
        g.beam((sx * 6.45, Y1 + 0.34, 3.36), (0, Y1 + 0.34, 4.98), 0.03, 0.2, '#trim')
    for vx, vy in ((2.6, 15.2), (-3.0, 12.0)):
        zb = 4.97 - abs(vx) * (1.61 / 6.45)
        g.cyl(vx, vy, zb, zb + 0.5, 0.06, '#galv', n=8)
        g.cyl(vx, vy, zb + 0.5, zb + 0.56, 0.11, '#galv', n=8, r1=0.03)
    # floor, ceiling, thresholds
    gi = C.shop_in
    gi.box(X0 + T, X1 - T, Y0 + T, Y1 - T, 0.0, FZ, 'floor_tile', faces='+z', sub=0.4)
    gi.box(X0 + T, X1 - T, Y0 + T, Y1 - T, CEIL, CEIL + 0.05, 'ceiling', faces='-z', sub=0.8)
    g.box(-0.5, 0.5, Y0, Y0 + T, 0, FZ, '#alu', faces='+z')
    g.box(3.9, 4.8, Y1 - T, Y1, 0, FZ, 'concrete', faces='+z')
    L.floor(X0 + T, X1 - T, Y0 + T, Y1 - T, FZ, 'tile', note='shop floor')
    L.floor(-0.5, 0.5, Y0, Y0 + T, FZ, 'metal', note='front door threshold')
    L.floor(3.9, 4.8, Y1 - T, Y1, FZ, 'concrete', note='back door threshold')
    L.room('shop', X0 + T, X1 - T, Y0 + T, Y1 - T, FZ, CEIL)
    for a, b, c, d in ((X0 + T, -0.5, Y0 + T, Y0 + T + 0.012), (0.5, X1 - T, Y0 + T, Y0 + T + 0.012), (X0 + T, 3.9, Y1 - T - 0.012, Y1 - T),
                       (4.8, X1 - T, Y1 - T - 0.012, Y1 - T), (X0 + T, X0 + T + 0.012, Y0 + T, Y1 - T), (X1 - T - 0.012, X1 - T, Y0 + T, Y1 - T)):
        gi.box(a, b, c, d, FZ, FZ + 0.1, '#dkgrey')
    for lx in (-3.6, 0.0, 3.6):
        for ly in (11.4, 15.4):
            gi.box(lx - 0.66, lx + 0.66, ly - 0.19, ly + 0.19, CEIL - 0.06, CEIL, '#white', skip='+z')
            gi.label('emit_shop', 'sw_white', (lx, ly, CEIL - 0.06), (0, 0, -1), 1.22, 0.28, off=0.002)
    L.light('shop_1', (-2.4, 13.4, CEIL - 0.45), 'shop', color=(1.0, 0.96, 0.88), intensity=0.8, rng=10.0)
    L.light('shop_2', (2.6, 12.6, CEIL - 0.45), 'shop', color=(1.0, 0.96, 0.88), intensity=0.8, rng=10.0)
    # windows
    window(g, gg, 'x', -5.3, -1.0, WZ, WH, Y0, Y0 + T, mullions=(-3.87, -2.43))
    window(g, gg, 'x', 1.0, 5.3, WZ, WH, Y0, Y0 + T, mullions=(2.43, 3.87))
    window(g, gg, 'y', 14.2, 15.6, 1.45, 2.4, X1, X1 - T, mullions=(14.9,))
    # front door frame, transom, leaf
    ym = Y0 + T / 2
    for a, b in ((-0.5, -0.45), (0.45, 0.5)):
        g.box(a, b, Y0 - 0.02, Y0 + T + 0.02, FZ, WH, '#dksteel')
    g.box(-0.45, 0.45, Y0 - 0.02, Y0 + T + 0.02, 2.27, 2.32, '#dksteel')
    g.box(-0.45, 0.45, Y0 - 0.02, Y0 + T + 0.02, WH - 0.05, WH, '#dksteel')
    gg.box(-0.45, 0.45, ym - 0.004, ym + 0.004, 2.32, WH - 0.05, 'glass', faces='-y+y')
    gd = Geo(); hx = -0.44; w = 0.88; t = 0.045; zt = 2.26
    gd.box(hx, hx + 0.07, ym - t / 2, ym + t / 2, FZ + 0.012, zt, '#dksteel')
    gd.box(hx + w - 0.07, hx + w, ym - t / 2, ym + t / 2, FZ + 0.012, zt, '#dksteel')
    gd.box(hx + 0.07, hx + w - 0.07, ym - t / 2, ym + t / 2, FZ + 0.012, FZ + 0.24, '#dksteel')
    gd.box(hx + 0.07, hx + w - 0.07, ym - t / 2, ym + t / 2, zt - 0.08, zt, '#dksteel')
    gd.box(hx + 0.07, hx + w - 0.07, ym - 0.004, ym + 0.004, FZ + 0.24, zt - 0.08, 'glass', faces='-y+y')
    gd.box(hx + 0.07, hx + w - 0.07, ym + t / 2 + 0.035, ym + t / 2 + 0.06, FZ + 1.0, FZ + 1.05, '#alu')
    for px in (hx + 0.1, hx + w - 0.1):
        gd.box(px - 0.015, px + 0.015, ym + t / 2, ym + t / 2 + 0.04, FZ + 1.01, FZ + 1.04, '#alu')
    gd.tube([(hx + w - 0.11, ym - t / 2, FZ + 0.9), (hx + w - 0.11, ym - t / 2 - 0.06, FZ + 0.95), (hx + w - 0.11, ym - t / 2 - 0.06, FZ + 1.28),
             (hx + w - 0.11, ym - t / 2, FZ + 1.33)], 0.012, '#alu', n=5)
    gd.label('signs', 'hours', (hx + w / 2, ym - 0.006, FZ + 1.5), (0, -1, 0), 0.26, 0.325)
    gd.label('signs', 'push', (hx + w / 2, ym + t / 2 + 0.06, FZ + 1.025), (0, 1, 0), 0.115, 0.049, off=0.002)
    L.door(gd, 'shop_front', (hx, ym, FZ), open_angle=-100.0, note='glazed aluminium door; opens outwards over the porch')
    # back door (steel)
    yb = Y1 - T / 2
    for a, b in ((3.9, 3.94), (4.76, 4.8)):
        g.box(a, b, Y1 - T - 0.02, Y1 + 0.02, FZ, 2.27, '#dkgrey')
    g.box(3.94, 4.76, Y1 - T - 0.02, Y1 + 0.02, 2.23, 2.27, '#dkgrey')
    gd = Geo(); hx = 4.755
    gd.box(hx - 0.81, hx, yb - 0.022, yb + 0.022, FZ + 0.012, 2.225, '#wood_paint')
    for zz in (FZ + 0.15, FZ + 1.02, 2.1):
        gd.box(hx - 0.76, hx - 0.05, yb - 0.027, yb + 0.027, zz - 0.006, zz + 0.006, '#dkgrey')
    gd.box(hx - 0.78, hx - 0.7, yb - 0.07, yb - 0.022, FZ + 0.98, FZ + 1.04, '#alu')
    gd.box(hx - 0.78, hx - 0.7, yb + 0.022, yb + 0.07, FZ + 0.98, FZ + 1.04, '#alu')
    gd.box(hx - 0.81, hx, yb - 0.026, yb - 0.022, FZ + 0.012, FZ + 0.24, '#alu', faces='-y')
    gd.label('signs', 'employees', (hx - 0.4, yb - 0.022, FZ + 1.55), (0, -1, 0), 0.5, 0.138)
    L.door(gd, 'shop_back', (hx, yb, FZ), open_angle=-95.0, note='steel back door; opens outwards (north)')
    # exit signs, floor mat
    gi.box(-0.2, 0.2, Y0 + T, Y0 + T + 0.05, 2.76, 2.95, '#white', labels={'+y': ('emit_shop', 'exit_sign')})
    gi.box(4.15, 4.55, Y1 - T - 0.05, Y1 - T, 2.4, 2.59, '#white', labels={'-y': ('emit_shop', 'exit_sign')})
    gi.box(-0.75, 0.75, Y0 + T + 0.06, Y0 + T + 1.0, FZ, FZ + 0.012, '#rubber', skip='-z')
    g.label('emit_shop', 'open_sign', (1.75, Y0 + T / 2 + 0.03, 2.2), (0, -1, 0), 0.62, 0.31)


def porch(C):
    g = C.shop
    g.extrude([(6.5, 2.98), (Y0, 3.46), (Y0, 3.53), (6.5, 3.05)], -6.8, 6.8, 'roof_metal', axis='x')
    g.box(-6.8, 6.8, 6.55, 6.69, 2.8, 2.98, 'wood_dark', ax=(1, 0, 0))
    g.box(-6.8, 6.8, Y0 - 0.06, Y0, 3.22, 3.4, 'wood_dark', ax=(1, 0, 0))
    g.box(-6.82, 6.82, 6.47, 6.5, 2.9, 3.07, '#trim')
    for px in (-6.6, -1.9, 1.9, 6.6):
        g.box(px - 0.07, px + 0.07, 6.55, 6.69, FZ, 2.8, 'wood_dark', ax=(0, 0, 1))
        g.box(px - 0.09, px + 0.09, 6.53, 6.71, FZ, FZ + 0.12, '#dksteel')
        for s in (-1, 1):
            if abs(px + s * 0.5) < 6.75:
                g.beam((px, 6.62, 2.33), (px + s * 0.47, 6.62, 2.8), 0.08, 0.08, 'wood_dark')
        colc(px, 6.62, FZ, 0.18, 0.18, 2.7)
    for rx in np.arange(-6.5, 6.51, 1.3):
        g.beam((rx, 6.56, 2.925), (rx, Y0 - 0.03, 3.4), 0.05, 0.11, 'wood_dark')
    for lx in (-3.5, 3.5):       # pendant lamps
        g.rod((lx, 7.75, 3.22), (lx, 7.75, 2.88), 0.008, '#black', n=4)
        g.cyl(lx, 7.75, 2.74, 2.88, 0.17, '#dkgreen', n=10, r1=0.04, caps=(False, True))
        g.label('emit_shop', 'sw_warm', (lx, 7.75, 2.745), (0, 0, -1), 0.2, 0.2, off=0.0)
    L.light('shop_porch', (0.0, 7.7, 2.7), 'shop', color=(1.0, 0.88, 0.68), intensity=0.6, rng=9.0)
    g.box(-3.7, 3.7, Y0 - 0.14, Y0, 3.98, 5.09, '#dkgreen', skip='+y', labels={'-y': ('emit_shop', 'shop_sign')})
    g.label('signs', 'parking_sign', (1.9, 6.55, 1.95), (0, -1, 0), 0.3, 0.4)
    # ---- ice freezer
    z0 = FZ
    with g.at(-5.55, 8.52, z0):
        g.rbox(-0.95, 0.95, -0.4, 0.42, 0.1, 1.92, 0.03, '#white', seg=2, bevel=0.02)
        g.box(-0.9, 0.9, -0.38, 0.4, 0, 0.1, '#dkgrey')
        g.label('signs', 'ice_sign', (0, -0.4, 1.3), (0, -1, 0), 1.7, 1.0)
        for dx in (-0.47, 0.47):
            g.box(dx - 0.42, dx + 0.42, -0.415, -0.4, 0.2, 0.76, '#offwhite', faces='-y-x+x+z-z')
            g.box(dx + 0.3, dx + 0.34, -0.45, -0.415, 0.42, 0.6, '#chrome')
        g.box(-0.9, 0.9, -0.3, 0.38, 1.92, 2.08, '#ltgrey')
    colc(-5.55, 8.52, z0, 1.95, 0.85, 2.0)
    # ---- bench
    with g.at(-3.35, 8.6, z0):
        for sx in (-0.72, 0.72):
            g.box(sx - 0.025, sx + 0.025, -0.25, 0.25, 0, 0.42, '#black')
            g.box(sx - 0.025, sx + 0.025, 0.2, 0.25, 0.42, 0.86, '#black')
        for k in range(4):
            g.box(-0.8, 0.8, -0.25 + k * 0.115, -0.25 + k * 0.115 + 0.095, 0.42, 0.455, 'wood', ax=(1, 0, 0))
        for k in range(3):
            g.box(-0.8, 0.8, 0.2, 0.235, 0.52 + k * 0.12, 0.52 + k * 0.12 + 0.095, 'wood', ax=(1, 0, 0))
    colc(-3.35, 8.6, z0, 1.65, 0.55, 0.9)
    # ---- newspaper box + trash can
    with g.at(1.75, 8.62, z0):
        g.rbox(-0.12, 0.12, -0.12, 0.12, 0, 0.35, 0.02, '#dksteel', seg=1)
        g.rbox(-0.22, 0.22, -0.2, 0.2, 0.35, 1.2, 0.03, '#blue', seg=2, bevel=0.02)
        g.label('signs', 'news_box', (0, -0.2, 0.78), (0, -1, 0), 0.4, 0.6)
    colc(1.75, 8.62, z0, 0.46, 0.42, 1.2)
    g.cyl(2.55, 8.6, z0, z0 + 0.78, 0.24, '#dkgreen', n=12, r1=0.26)
    g.cyl(2.55, 8.6, z0 + 0.78, z0 + 0.9, 0.27, '#dkgrey', n=12, r1=0.12)
    colc(2.55, 8.6, z0, 0.52, 0.52, 0.9)
    propane_cage(C, 4.35, 6.45, 8.28, 8.95, z0)
    payphone(C)
    L.anchor('propane_main', (5.4, 8.2, z0 + 1.1), note='propane exchange cage')


def propane_cage(C, x0, x1, y0, y1, z0, H=1.78):
    g = C.shop
    fr = '#galv'
    for x in (x0, x1):
        for y in (y0, y1):
            g.box(x - 0.022, x + 0.022, y - 0.022, y + 0.022, z0, z0 + H, fr)
    for z in (z0 + 0.06, z0 + 0.9, z0 + H - 0.02):
        g.box(x0, x1, y0 - 0.02, y0 + 0.02, z, z + 0.04, fr); g.box(x0, x1, y1 - 0.02, y1 + 0.02, z, z + 0.04, fr)
        g.box(x0 - 0.02, x0 + 0.02, y0, y1, z, z + 0.04, fr); g.box(x1 - 0.02, x1 + 0.02, y0, y1, z, z + 0.04, fr)
    for z in (z0 + 0.1, z0 + 0.94):
        g.box(x0, x1, y0, y1, z - 0.012, z, fr, faces='+z-z')
    g.box(x0 - 0.03, x1 + 0.03, y0 - 0.04, y1 + 0.02, z0 + H + 0.02, z0 + H + 0.045, '#ltgrey')
    xm = (x0 + x1) / 2
    g.box(xm - 0.02, xm + 0.02, y0 - 0.02, y0 + 0.02, z0, z0 + H, fr)
    s = 0.004
    for x in np.arange(x0 + 0.1, x1 - 0.03, 0.1):       # mesh bars (front), coarser on the sides
        g.box(x - s, x + s, y0 - s, y0 + s, z0 + 0.1, z0 + H, fr, skip='-z+z')
    for z in np.arange(z0 + 0.22, z0 + H - 0.05, 0.12):
        g.box(x0, x1, y0 - s, y0 + s, z - s, z + s, fr, skip='-x+x')
        for x in (x0, x1):
            g.box(x - s, x + s, y0, y1, z - s, z + s, fr, skip='-y+y')
    for x in (x0, x1):
        for y in np.arange(y0 + 0.12, y1 - 0.03, 0.12):
            g.box(x - s, x + s, y - s, y + s, z0 + 0.1, z0 + H, fr, skip='-z+z')
    for tz in (z0 + 0.1, z0 + 0.94):                     # cylinders
        for k in range(6):
            cx = x0 + 0.2 + k * 0.34; cy = (y0 + y1) / 2 + (0.03 if k % 2 else -0.03)
            rings = [(0.0, 0.14), (0.02, 0.152), (0.3, 0.152), (0.37, 0.12), (0.4, 0.07)]
            g.loft([[(px, py, tz + zz) for px, py in circle(cx, cy, r, 10)] for zz, r in rings], '#white_gloss' if (k + (tz > 1)) % 3 else '#ltgrey', caps=(False, True))
            g.cyl(cx, cy, tz + 0.4, tz + 0.52, 0.1, '#white_gloss', n=10, caps=(False, False))
            g.cyl(cx, cy, tz + 0.4, tz + 0.47, 0.02, '#brass', n=6)
    g.box(xm - 0.45, xm + 0.45, y0 - 0.03, y0 - 0.015, z0 + H - 0.5, z0 + H - 0.05, '#white', labels={'-y': ('signs', 'propane_sign')})
    col(x0 - 0.03, x1 + 0.03, y0 - 0.03, y1 + 0.03, z0, z0 + H)


def payphone(C):
    g = C.shop
    with g.at(X0 - 0.03, 10.4, 0.0, rz=90):          # local -Y faces west (outwards)
        g.box(-0.3, 0.3, -0.02, 0.0, 0.95, 1.95, '#ltgrey')
        g.box(-0.3, -0.27, -0.3, 0.0, 1.0, 1.9, '#blue'); g.box(0.27, 0.3, -0.3, 0.0, 1.0, 1.9, '#blue')
        g.box(-0.3, 0.3, -0.32, 0.0, 1.9, 1.95, '#blue')
        g.rbox(-0.15, 0.15, -0.17, -0.02, 1.12, 1.6, 0.015, '#dksteel', seg=1)
        g.label('labels', 'card_reader', (0.04, -0.17, 1.3), (0, -1, 0), 0.12, 0.2)
        g.rbox(-0.13, -0.07, -0.215, -0.17, 1.18, 1.52, 0.012, '#black', seg=1)
        g.tube([(-0.1, -0.19, 1.18), (-0.14, -0.2, 0.98), (-0.05, -0.18, 0.92), (0.02, -0.15, 1.12)], 0.007, '#steel', n=4)
        g.box(-0.24, 0.24, -0.345, -0.32, 1.70, 1.94, '#blue', labels={'-y': ('signs', 'phone_sign')})
        g.box(-0.2, 0.2, -0.2, -0.02, 0.98, 1.0, '#ltgrey')
        ix = g._w([(0, -0.2, 1.35)])[0]
    colc(X0 - 0.19, 10.4, 0.9, 0.36, 0.66, 1.1)
    L.anchor('payphone_main', tuple(ix), note='wall pay phone on the west wall of the shop')


def exterior_details(C):
    g = C.shop
    # AC condenser on a pad (north wall), conduit, meter (east wall)
    g.box(-3.7, -2.5, Y1 + 0.05, Y1 + 0.65, -0.1, 0.1, 'concrete', skip='-z')
    with g.at(-3.1, Y1 + 0.33, 0.1):
        g.rbox(-0.48, 0.48, -0.2, 0.2, 0, 0.72, 0.03, '#ltgrey', seg=2, bevel=0.02)
        g.rod((0, 0.2, 0.38), (0, 0.215, 0.38), 0.27, '#dkgrey', n=14)
        for k in range(7):
            g.box(-0.45, 0.45, -0.205, -0.2, 0.08 + k * 0.09, 0.11 + k * 0.09, '#grey', faces='-y')
    g.tube([(-2.75, Y1 + 0.2, 0.6), (-2.6, Y1 + 0.05, 0.75), (-2.6, Y1 + 0.03, 2.6)], 0.025, '#dkgrey', n=5)
    colc(-3.1, Y1 + 0.35, 0, 1.0, 0.5, 0.85)
    g.box(X1 + 0.03, X1 + 0.15, 16.5, 16.85, 1.2, 1.75, '#grey')
    g.rod((X1 + 0.15, 16.67, 1.52), (X1 + 0.19, 16.67, 1.52), 0.09, '#ltgrey', n=10)
    g.tube([(X1 + 0.08, 16.67, 1.75), (X1 + 0.08, 16.67, 3.2)], 0.02, '#galv', n=5)
    g.box(X1 + 0.03, X1 + 0.1, 16.95, 17.2, 0.9, 1.3, '#dkgrey')
    # grime at wall bases, streaks
    grime_band(C, (X0, Y1 + 0.035), (3.3, Y1 + 0.035), (0, 1), h=0.9)
    grime_band(C, (X1 + 0.035, Y0), (X1 + 0.035, Y1), (1, 0), h=0.9)
    grime_band(C, (X0 - 0.035, Y0), (X0 - 0.035, Y1), (-1, 0), h=0.9)
    grime_band(C, (-4.5, Y0 - 0.035), (-0.6, Y0 - 0.035), (0, -1), h=0.55, z0=FZ)
    rnd = random.Random(11)
    for k in range(7):
        y = Y0 + 0.9 + k * 1.2 + rnd.uniform(-0.2, 0.2)
        decal(C, f'leak_{k % 2 + 1}', (X0, y, 2.7), (-1, 0, 0), 0.4, 1.3)
        decal(C, f'rust_{k % 4 + 1}', (X1, y + 0.3, 2.75), (1, 0, 0), 0.3, 1.2)
    for x in (-4.6, -1.7, 1.2, 3.1):
        decal(C, f'leak_{int(abs(x)) % 2 + 1}', (x, Y1, 2.6), (0, 1, 0), 0.45, 1.5)
    decal(C, 'leak_1', (-3.1, Y1, 1.6), (0, 1, 0), 0.5, 1.4)
    for x in (-4.4, -2.0, 2.2, 4.4):
        decal(C, f'rust_{int(abs(x * 2)) % 4 + 1}', (x, Y0, 3.72), (0, -1, 0), 0.3, 0.5)
    decal(C, 'leak_2', (-5.6, Y0, 4.6), (0, -1, 0), 0.5, 1.4); decal(C, 'leak_1', (5.5, Y0, 4.55), (0, -1, 0), 0.5, 1.5)
    decal(C, 'stain_big', (4.3, 18.7, FZ), (0, 0, 1), 1.6, 1.1)
    decal(C, 'stain_big', (-2.0, 7.6, FZ), (0, 0, 1), 2.4, 1.5, rot=12)
    decal(C, 'oil_4', (2.5, 8.1, FZ), (0, 0, 1), 0.9, 0.8)


# ----------------------------------------------------------------------------- interior
def gondola(C, rnd, xc, y0, y1, kinds_w, kinds_e, h=1.45):
    g = C.shop_in; z0 = FZ
    g.box(xc - 0.45, xc + 0.45, y0, y1, z0, z0 + 0.12, '#dkgrey')
    g.box(xc - 0.015, xc + 0.015, y0, y1, z0 + 0.12, z0 + h, '#offwhite')
    for ye in (y0, y1):
        g.box(xc - 0.035, xc + 0.035, ye - 0.02, ye + 0.02, z0, z0 + h + 0.04, '#ltgrey')
    levels = [0.12, 0.48, 0.81, 1.12]
    for side, kinds in ((-1, kinds_w), (1, kinds_e)):
        for li, zl in enumerate(levels):
            d = 0.42 if li == 0 else 0.35
            xa, xb = (xc + 0.015, xc + 0.015 + d) if side > 0 else (xc - 0.015 - d, xc - 0.015)
            xf = xb if side > 0 else xa
            if li:
                g.box(xa, xb, y0 + 0.01, y1 - 0.01, z0 + zl, z0 + zl + 0.025, '#ltgrey')
            tags(g, (xf, y0 + 0.02, 0), (xf, y1 - 0.02, 0), (side, 0, 0), z0 + zl + 0.011)
            zmax = (levels[li + 1] - zl - 0.03) if li + 1 < len(levels) else 0.3
            with g.at(xf, y0 + 0.02 if side > 0 else y1 - 0.02, z0 + zl + 0.025, rz=90 * side):
                stock(g, rnd, y1 - y0 - 0.04, kinds, depth=d - 0.05, zmax=zmax)
    colc(xc, (y0 + y1) / 2, z0, 0.92, y1 - y0 + 0.04, h)


def counter(C, rnd):
    g = C.shop_in; z0 = FZ; H = 0.95
    for a, b, c, d in ((3.5, 4.2, 10.7, 13.6), (4.2, 5.8, 10.7, 11.3)):
        g.box(a, b, c, d, z0 + 0.1, z0 + H - 0.04, 'wood_dark', ax=(0, 0, 1), sub=0.5, skip='-z+z')
        g.box(a + 0.04, b - (0.04 if b < 5.7 else 0), c + 0.04, d - 0.04, z0, z0 + 0.1, '#black', skip='-z+z')
    g.box(3.44, 4.26, 10.64, 13.66, z0 + H - 0.04, z0 + H, '#dkgrey')
    g.box(4.26, 5.8, 10.64, 11.36, z0 + H - 0.04, z0 + H, '#dkgrey')
    for y in np.arange(10.72, 13.6, 0.48):
        g.box(3.485, 3.5, y, y + 0.05, z0 + 0.1, z0 + H - 0.04, 'wood', ax=(0, 0, 1), faces='-x-y+y')
    g.label('labels', 'license_sign', (3.485, 12.95, z0 + 0.55), (-1, 0, 0), 0.6, 0.225)
    g.label('labels', 'bait_sign', (3.485, 11.5, z0 + 0.55), (-1, 0, 0), 0.52, 0.245)
    col(3.44, 4.26, 10.64, 13.66, z0, z0 + 1.0); col(4.26, 5.8, 10.64, 11.36, z0, z0 + 1.0)
    zt = z0 + H
    with g.at(3.86, 12.25, zt, rz=90):        # till: operator side = local -Y = east
        g.rbox(-0.2, 0.2, -0.2, 0.2, 0, 0.11, 0.02, '#plastic_b', seg=1)
        g.box(-0.18, 0.18, -0.205, -0.2, 0.02, 0.09, '#dkgrey', faces='-y')
        with g.at(0, 0.05, 0.11, rx=-18):
            g.box(-0.17, 0.17, -0.015, 0.015, 0, 0.227, '#plastic_b', labels={'-y': ('labels', 'till_screen')})
        g.box(-0.17, 0.17, -0.19, -0.07, 0.11, 0.125, '#plastic_b', labels={'+z': ('labels', 'keyboard')})
        g.rod((0.12, 0.17, 0.11), (0.12, 0.17, 0.36), 0.012, '#plastic_b', n=5)
        g.box(0.03, 0.21, 0.16, 0.19, 0.34, 0.46, '#plastic_b', labels={'+y': ('labels', 'till_screen')})
    with g.at(3.62, 11.75, zt, rz=-90):       # card reader faces the customer (west)
        g.rod((0, 0.02, 0), (0, 0.02, 0.1), 0.014, '#plastic_b', n=5)
        with g.at(0, 0, 0.1, rx=35):
            g.box(-0.05, 0.05, -0.08, 0.08, 0, 0.028, '#plastic_b', labels={'+z': ('labels', 'card_reader')})
    # counter clutter
    g.cyl(3.7, 13.2, zt, zt + 0.2, 0.075, '#leather', n=10); g.cyl(3.7, 13.2, zt + 0.2, zt + 0.23, 0.08, '#red', n=10)
    with g.at(3.62, 12.75, zt, rz=-90):
        for k in range(3):
            g.box(-0.2, 0.2, -0.02 + k * 0.07, 0.05 + k * 0.07, k * 0.05, k * 0.05 + 0.06, '#card', labels={'-y': ('labels', 'bag_2')}, skip='-z')
    g.cyl(4.0, 11.6, zt, zt + 0.09, 0.04, '#white_gloss', n=8)
    g.sphere((3.75, 12.02, zt + 0.03), 0.035, '#brass', n=8, m=4)
    with g.at(4.9, 11.0, zt, rz=180):
        for k, nm in enumerate(('magazine_1', 'magazine_2', 'magazine_3')):
            g.box(-0.42 + k * 0.3, -0.42 + k * 0.3 + 0.2, -0.14, 0.14, 0, 0.02 + k * 0.004, '#paper', labels={'+z': ('labels', nm)}, skip='-z')
    L.anchor('shop_counter', (3.85, 12.2, zt + 0.25), note='till / card reader')
    L.spawn('npc_clerk', (4.95, 12.3, z0), -90.0, note='behind the counter, facing the customer side (west)')
    # shelving behind the counter (east wall): ammunition-style boxes, optics, knives
    xa, xb, ya, yb = 5.44, 5.8, 11.5, 13.72
    g.box(xa, xb, ya, yb, z0, z0 + 0.88, 'wood_dark', ax=(0, 0, 1), skip='-z')
    g.box(xa - 0.02, xb, ya - 0.02, yb + 0.02, z0 + 0.88, z0 + 0.91, '#dkgrey')
    for y in (ya + 0.74, ya + 1.48):
        g.box(xa - 0.004, xa, y - 0.004, y + 0.004, z0 + 0.05, z0 + 0.86, '#black', faces='-x')
    g.box(xb - 0.02, xb, ya, yb, z0 + 0.91, z0 + 2.25, 'wood', faces='-x')
    for ye in (ya, yb):
        g.box(xa + 0.08, xb, ye - 0.015, ye + 0.015, z0 + 0.91, z0 + 2.25, 'wood_dark', ax=(0, 0, 1))
    g.box(xa + 0.06, xb, ya, yb, z0 + 2.25, z0 + 2.29, 'wood_dark', ax=(0, 1, 0))
    for li, zl in enumerate((1.02, 1.3, 1.58, 1.86)):
        z = z0 + zl
        g.box(xa + 0.08, xb, ya, yb, z, z + 0.022, 'wood', ax=(0, 1, 0))
        with g.at(xa + 0.1, yb - 0.03, z + 0.022, rz=-90):
            x = 0.02
            while x < yb - ya - 0.25:
                if li < 3:
                    nm = 'ammo_%d' % rnd.randint(1, 5)
                    for k in range(rnd.randint(2, 4)):
                        for s in range(rnd.randint(1, 2)):
                            g.box(x, x + 0.16, 0.01, 0.13, s * 0.094, s * 0.094 + 0.092, '#card', labels={'-y': ('labels', nm)}, skip='-z')
                        x += 0.167
                else:
                    g.box(x, x + 0.17, 0.01, 0.17, 0, 0.17, '#black', labels={'-y': ('labels', 'bino_box')}, skip='-z')
                    x += 0.21
                x += 0.03
    for k in range(8):
        g.label('labels', 'knife_card' if k % 3 else 'lure_card', (xb - 0.02, ya + 0.2 + k * 0.26, z0 + 2.13), (-1, 0, 0), 0.085, 0.17, off=0.01)
    col(xa - 0.02, xb, ya - 0.02, yb + 0.02, z0, z0 + 2.3)
    g.label('labels', 'clock', (X1 - T, 16.45, 2.55), (-1, 0, 0), 0.32, 0.32)
    g.label('labels', 'calendar', (X1 - T, 16.45, 1.75), (-1, 0, 0), 0.32, 0.425)


def fridges(C, rnd):
    g = C.shop_in; gg = C.glass; z0 = FZ
    xa, xb, ya, yb = -5.65, -2.35, 17.0, Y1 - T
    g.box(xa, xb, ya, yb, z0 + 2.1, z0 + 2.38, '#dkgrey', skip='+y', labels={'-y': ('emit_shop', 'fridge_header')})
    g.box(xa, xb, ya + 0.02, yb, z0, z0 + 0.4, '#dkgrey', skip='+y-z')
    for k in range(6):
        g.box(xa + 0.1, xb - 0.1, ya + 0.014, ya + 0.02, z0 + 0.08 + k * 0.045, z0 + 0.1 + k * 0.045, '#black', faces='-y')
    g.box(xa, xa + 0.05, ya, yb, z0 + 0.4, z0 + 2.1, '#white'); g.box(xb - 0.05, xb, ya, yb, z0 + 0.4, z0 + 2.1, '#white')
    g.box(xa + 0.05, xb - 0.05, yb - 0.03, yb, z0 + 0.4, z0 + 2.1, '#white', faces='-y', sub=0.5)
    g.box(xa + 0.05, xb - 0.05, ya + 0.05, yb, z0 + 0.4, z0 + 0.42, '#white', faces='+z')
    g.label('emit_shop', 'sw_cool', ((xa + xb) / 2, ya + 0.2, z0 + 2.1), (0, 0, -1), xb - xa - 0.2, 0.06, off=0.004)
    for k in range(5):
        xm = xa + 0.05 + 0.8 * k
        if 0 < k < 4:
            g.box(xm - 0.02, xm + 0.02, ya + 0.045, ya + 0.09, z0 + 0.42, z0 + 2.1, '#white')
            g.label('emit_shop', 'sw_cool', (xm, ya + 0.09, z0 + 1.26), (0, 1, 0), 0.03, 1.6, off=0.002)
    for li, zl in enumerate((0.42, 0.75, 1.08, 1.41, 1.74)):
        z = z0 + zl
        if li:
            g.box(xa + 0.05, xb - 0.05, ya + 0.1, yb - 0.03, z, z + 0.015, '#ltgrey')
        for k in range(4):
            x0 = xa + 0.05 + 0.8 * k
            with g.at(x0 + 0.05, ya + 0.11, z + 0.015):
                stock(g, rnd, 0.7, [DRINKS[(k + li) % 6], DRINKS[(k * 2 + li + 3) % 6]], depth=0.2, zmax=0.3)
            g.label('labels', f'fridge_row_{(k + li) % 4 + 1}', (x0 + 0.4, ya + 0.34, z + 0.125), (0, -1, 0), 0.72, 0.2, off=0.0)
    for k in range(4):
        x0 = xa + 0.05 + 0.8 * k; yc = ya + 0.02; t = 0.04; za, zb = z0 + 0.42, z0 + 2.08
        gd = Geo()
        gd.box(x0 + 0.004, x0 + 0.05, yc - t / 2, yc + t / 2, za, zb, '#black')
        gd.box(x0 + 0.75, x0 + 0.796, yc - t / 2, yc + t / 2, za, zb, '#black')
        gd.box(x0 + 0.05, x0 + 0.75, yc - t / 2, yc + t / 2, za, za + 0.05, '#black')
        gd.box(x0 + 0.05, x0 + 0.75, yc - t / 2, yc + t / 2, zb - 0.05, zb, '#black')
        gd.box(x0 + 0.05, x0 + 0.75, yc - 0.004, yc + 0.004, za + 0.05, zb - 0.05, 'glass', faces='-y+y')
        gd.box(x0 + 0.7, x0 + 0.725, yc - t / 2 - 0.05, yc - t / 2 - 0.03, z0 + 1.0, z0 + 1.5, '#alu')
        for hz in (z0 + 1.03, z0 + 1.47):
            gd.box(x0 + 0.705, x0 + 0.72, yc - t / 2 - 0.03, yc - t / 2, hz - 0.01, hz + 0.01, '#alu')
        L.door(gd, f'fridge_{k + 1}', (x0, yc, z0), open_angle=-100.0, note='glass fridge door; opens towards the customer')
    col(xa, xb, ya - 0.03, yb, z0, z0 + 2.38)
    L.anchor('shop_fridge', ((xa + xb) / 2, ya - 0.06, z0 + 1.25), note='wall of glass-door fridges (doors door_fridge_1..4)')


def coffee_corner(C):
    g = C.shop_in; z0 = FZ; xa, xb, ya, yb = -1.9, 0.7, 17.15, Y1 - T; H = 0.9
    g.box(xa, xb, ya + 0.02, yb, z0 + 0.1, z0 + H - 0.04, 'wood_dark', ax=(0, 0, 1), skip='-z+z+y')
    g.box(xa + 0.03, xb - 0.03, ya + 0.06, yb, z0, z0 + 0.1, '#black', skip='-z+z+y')
    g.box(xa - 0.02, xb + 0.02, ya - 0.02, yb, z0 + H - 0.04, z0 + H, '#dkgrey')
    for k in range(4):
        xd = xa + 0.05 + k * 0.63
        g.box(xd, xd + 0.59, ya, ya + 0.02, z0 + 0.14, z0 + H - 0.08, 'wood', ax=(0, 0, 1), skip='+y')
        g.box(xd + 0.5, xd + 0.53, ya - 0.025, ya, z0 + 0.5, z0 + 0.62, '#alu')
    zt = z0 + H
    with g.at(-1.3, 17.5, zt):          # brewer with two pots
        g.rbox(-0.32, 0.32, -0.12, 0.2, 0.3, 0.58, 0.02, '#dksteel', seg=1)
        g.box(-0.3, 0.3, 0.06, 0.2, 0, 0.3, '#dksteel')
        g.box(-0.32, 0.32, -0.2, 0.2, 0, 0.035, '#dksteel')
        g.label('labels', 'coffee_panel', (0, -0.12, 0.44), (0, -1, 0), 0.5, 0.15)
        for px in (-0.16, 0.16):
            g.cyl(px, -0.07, 0.035, 0.045, 0.085, '#black', n=10)
            g.cyl(px, -0.07, 0.045, 0.15, 0.075, '#coffee', n=10, r1=0.08)
            g.cyl(px, -0.07, 0.15, 0.2, 0.08, '#coffee', n=10, r1=0.055, caps=(False, True))
            g.box(px - 0.01, px + 0.01, -0.2, -0.15, 0.07, 0.19, '#black' if px < 0 else '#orange')
    with g.at(-0.55, 17.45, zt):        # hot water / cocoa urn
        g.cyl(0, 0, 0, 0.42, 0.13, '#chrome', n=12); g.cyl(0, 0, 0.42, 0.46, 0.135, '#black', n=12, r1=0.03)
        g.box(-0.02, 0.02, -0.17, -0.12, 0.08, 0.12, '#black')
    for k in range(3):                  # cup stacks, lids, sugar caddy, napkins
        g.cyl(-0.1 + k * 0.11, 17.55, zt, zt + 0.22 + 0.05 * ((k * 2) % 3), 0.045, '#white', n=8, r1=0.038)
    g.box(0.28, 0.5, 17.42, 17.62, zt, zt + 0.1, '#wood_paint')
    for k in range(3):
        g.box(0.3 + k * 0.065, 0.35 + k * 0.065, 17.44, 17.6, zt + 0.1, zt + 0.16, ('#white', '#pink', '#tan')[k])
    g.rbox(0.28, 0.46, 17.24, 17.36, zt, zt + 0.13, 0.015, '#chrome', seg=1)
    g.cyl(-1.75, 17.3, zt, zt + 0.06, 0.07, '#black', n=8)
    g.label('signs', 'coffee_sign', (-0.6, yb, z0 + 1.95), (0, -1, 0), 0.9, 0.45)
    g.box(-1.9, 0.7, yb - 0.25, yb, z0 + 1.5, z0 + 1.53, 'wood_dark', ax=(1, 0, 0))
    for k, nm in enumerate(('box_7', 'box_7', 'box_4', 'can_5', 'box_1')):
        if nm.startswith('can'):
            can(g, -1.6 + k * 0.45, yb - 0.12, z0 + 1.53, 0.05, 0.13, nm)
        else:
            g.box(-1.7 + k * 0.45, -1.56 + k * 0.45, yb - 0.2, yb - 0.08, z0 + 1.53, z0 + 1.73, SIDE[nm], labels={'-y': ('labels', nm)}, skip='-z')
    col(xa - 0.02, xb + 0.02, ya - 0.02, yb, z0, z0 + 1.45)
    L.anchor('shop_coffee', (-1.3, 17.3, zt + 0.3), note='coffee corner')
    # bait fridge + firewood rack (north wall, east of the coffee counter)
    g.rbox(1.15, 1.75, 17.22, yb - 0.02, z0, z0 + 0.86, 0.02, '#white', seg=1, bevel=0.015)
    g.box(1.18, 1.72, 17.2, 17.22, z0 + 0.06, z0 + 0.82, '#offwhite', skip='+y')
    g.box(1.64, 1.67, 17.17, 17.2, z0 + 0.4, z0 + 0.6, '#chrome')
    g.label('labels', 'bait_sign', (1.45, yb, z0 + 1.22), (0, -1, 0), 0.52, 0.245)
    for sx in (2.0, 3.55):
        g.box(sx - 0.02, sx + 0.02, 17.24, 17.76, z0, z0 + 0.95, '#dksteel')
    g.box(2.0, 3.55, 17.24, 17.76, z0 + 0.08, z0 + 0.1, '#dksteel')
    r = 0.062
    for row in range(5):
        n = 11 - (row % 2)
        for k in range(n):
            cx = 2.1 + (0.065 if row % 2 else 0) + k * 0.13; cz = z0 + 0.1 + r + row * 0.112
            g.rod((cx, 17.28, cz), (cx, 17.74, cz), r, '#bark', n=6, caps=(False, False))
            g.rod((cx, 17.275, cz), (cx, 17.28, cz), r * 0.94, '#tan', n=6, caps=(True, False))
    g.label('labels', 'firewood_sign', (2.78, yb, z0 + 1.25), (0, -1, 0), 0.6, 0.28)
    g.label('labels', 'poster_elk', (2.78, yb, z0 + 2.05), (0, -1, 0), 0.62, 0.8)
    col(1.12, 3.58, 17.2, yb, z0, z0 + 0.98)


def boot(g, colr):
    g.box(-0.05, 0.05, -0.14, 0.14, 0, 0.025, '#black', skip='-z')
    g.rbox(-0.048, 0.048, -0.135, 0.135, 0.025, 0.1, 0.03, colr, seg=1, bevel=0.02)
    g.rbox(-0.046, 0.046, 0.0, 0.132, 0.1, 0.27, 0.03, colr, seg=1)
    g.box(-0.047, 0.047, 0.0, 0.134, 0.25, 0.275, '#brown', skip='-z')


def gear_wall(C, rnd):
    g = C.shop_in; z0 = FZ; xw = X0 + T
    g.box(xw, xw + 0.02, 9.5, 16.7, z0 + 0.1, z0 + 2.42, 'wood', faces='+x-y+y+z', sub=0.6, ax=(0, 1, 0))
    g.label('signs', 'gear_sign', (xw + 0.02, 13.1, z0 + 2.62), (1, 0, 0), 2.7, 0.405)
    xs = xw + 0.02
    # --- boots
    for li, zl in enumerate((0.55, 1.0, 1.45)):
        g.box(xs, xs + 0.34, 9.6, 11.6, z0 + zl, z0 + zl + 0.03, 'wood', ax=(0, 1, 0))
        for k in range(4):
            c = ('#leather', '#brown', '#olive', '#black', '#tan')[(k + li * 2) % 5]
            for s in (0, 1):
                with g.at(xs + 0.17, 9.84 + k * 0.48 + s * 0.13, z0 + zl + 0.03, rz=-90 + (12 if s else -6)):
                    boot(g, c)
    for k in range(5):
        for s in range(2 + (k % 2)):
            g.box(xs, xs + 0.34, 9.62 + k * 0.39, 9.62 + k * 0.39 + 0.36, z0 + s * 0.182, z0 + s * 0.182 + 0.18, '#card',
                  labels={'+x': ('labels', 'boot_box')}, skip='-z')
    # --- jackets on a rail, folded goods below
    g.rod((xs + 0.3, 11.85, z0 + 1.9), (xs + 0.3, 13.95, z0 + 1.9), 0.014, '#chrome', n=6)
    for y in (11.9, 13.9):
        g.rod((xs, y, z0 + 1.9), (xs + 0.3, y, z0 + 1.9), 0.012, '#chrome', n=5)
    cols = ['#camo', '#orange', '#olive', '#red', '#khaki', '#navy', '#camo', '#hiviz']
    for k in range(7):
        c = cols[k]
        with g.at(xs + 0.22 + (k % 2) * 0.05, 12.08 + k * 0.28, z0 + 1.86, rz=90 + (14 if k % 2 else 8)):
            g.extrude([(-0.24, -0.72), (0.24, -0.72), (0.27, -0.12), (0.1, 0.0), (-0.1, 0.0), (-0.27, -0.12)], -0.045, 0.045, c, axis='y')
            for s in (-1, 1):
                with g.at(s * 0.27, 0, -0.12, ry=-s * 9):
                    g.box(-0.065, 0.065, -0.04, 0.04, -0.58, 0.02, c)
            g.box(-0.03, 0.03, -0.047, -0.044, -0.7, -0.05, '#black' if c != '#black' else '#grey', faces='-y')
            g.tube([(0, 0, 0.0), (0, 0, 0.05), (0.02, 0, 0.07)], 0.004, '#steel', n=4)
    g.box(xs, xs + 0.42, 11.85, 13.95, z0 + 0.42, z0 + 0.45, 'wood', ax=(0, 1, 0))
    for sy in (11.86, 13.92):
        g.box(xs, xs + 0.42, sy, sy + 0.03, z0, z0 + 0.42, 'wood', ax=(0, 0, 1))
    for k in range(5):
        for s in range(2 + (k * 3) % 4):
            c = ('#red', '#navy', '#olive', '#khaki', '#maroon', '#grey', '#orange')[(k * 2 + s) % 7]
            g.rbox(xs + 0.06, xs + 0.38, 11.94 + k * 0.4, 11.94 + k * 0.4 + 0.33, z0 + 0.45 + s * 0.055, z0 + 0.45 + s * 0.055 + 0.05, 0.02, c, seg=1)
    for k in range(4):
        c = ('#tan', '#camo', '#brown', '#olive')[k]
        g.cyl(xs + 0.22, 12.15 + k * 0.5, z0 + 0.02, z0 + 0.14, 0.15, c, n=10, r1=0.14)
        g.cyl(xs + 0.22, 12.15 + k * 0.5, z0 + 0.02, z0 + 0.03, 0.2, c, n=10)
    # --- fishing / camping
    for k in range(18):
        g.label('labels', 'lure_card' if (k * 7) % 5 else 'knife_card', (xs, 14.32 + (k % 6) * 0.17, z0 + 1.45 + (k // 6) * 0.3), (1, 0, 0), 0.11, 0.22, off=0.012)
    g.box(xs, xs + 0.36, 14.2, 15.45, z0 + 0.95, z0 + 0.98, 'wood', ax=(0, 1, 0))
    for sy in (14.2, 15.42):
        g.box(xs, xs + 0.36, sy, sy + 0.03, z0, z0 + 0.95, 'wood', ax=(0, 0, 1))
    g.box(xs, xs + 0.36, 14.23, 15.42, z0 + 0.45, z0 + 0.48, 'wood', ax=(0, 1, 0))
    for k in range(3):
        g.box(xs + 0.12, xs + 0.3, 14.28 + k * 0.22, 14.46 + k * 0.22, z0 + 0.98, z0 + 1.16, '#black', labels={'+x': ('labels', 'bino_box')}, skip='-z')
    g.cyl(xs + 0.2, 15.05, z0 + 0.98, z0 + 1.05, 0.07, '#red', n=10); g.cyl(xs + 0.2, 15.05, z0 + 1.05, z0 + 1.2, 0.06, 'glass', n=10, caps=(False, False))
    g.cyl(xs + 0.2, 15.05, z0 + 1.2, z0 + 1.26, 0.075, '#red', n=10, r1=0.03)
    g.cyl(xs + 0.2, 15.28, z0 + 0.98, z0 + 1.26, 0.045, '#dkgreen', n=8); g.cyl(xs + 0.2, 15.28, z0 + 1.26, z0 + 1.31, 0.047, '#chrome', n=8)
    g.rbox(xs + 0.04, xs + 0.32, 14.28, 14.7, z0 + 0.48, z0 + 0.68, 0.03, '#olive', seg=1, bevel=0.02)
    g.rbox(xs + 0.04, xs + 0.32, 14.78, 15.14, z0 + 0.48, z0 + 0.64, 0.03, '#plastic_bl', seg=1, bevel=0.02)
    g.rbox(xs + 0.03, xs + 0.4, 14.26, 14.86, z0, z0 + 0.36, 0.04, '#red', seg=2, bevel=0.02)
    g.rbox(xs + 0.03, xs + 0.4, 14.26, 14.86, z0 + 0.36, z0 + 0.42, 0.04, '#white', seg=2, bevel=0.02)
    for k, c in enumerate(('#navy', '#olive', '#maroon')):
        g.rod((xs + 0.04, 15.05 + (k % 2) * 0.28, z0 + 0.14 + (k // 2) * 0.25 + (0.0 if k < 2 else 0.0)), (xs + 0.44, 15.05 + (k % 2) * 0.28 if k < 2 else 15.19, z0 + 0.14 + (k // 2) * 0.25), 0.135, c, n=10)
    for k in range(6):                  # fishing rods in a rack
        y = 15.62 + k * 0.17
        g.rod((xs + 0.2, y, z0 + 0.05), (xs + 0.06, y, z0 + 2.25), 0.008, ('#black', '#dkgreen', '#maroon')[k % 3], n=4, r1=0.003)
        g.rod((xs + 0.2, y, z0 + 0.05), (xs + 0.185, y, z0 + 0.3), 0.013, '#tan', n=5)
        g.rod((xs + 0.2, y - 0.02, z0 + 0.4), (xs + 0.2, y + 0.02, z0 + 0.4), 0.03, '#gunmetal', n=8)
    g.box(xs, xs + 0.26, 15.52, 16.62, z0 + 0.02, z0 + 0.06, 'wood', ax=(0, 1, 0))
    g.box(xs, xs + 0.14, 15.52, 16.62, z0 + 1.35, z0 + 1.39, 'wood', ax=(0, 1, 0))
    col(xw, xw + 0.48, 9.5, 16.7, z0, z0 + 2.3)
    L.anchor('shop_gear', (xw + 0.45, 12.9, z0 + 1.3), note='outdoor gear rack (boots, jackets, optics, tackle)')


def spinner_and_board(C):
    g = C.shop_in; z0 = FZ
    sx, sy = 2.9, 9.95
    g.cyl(sx, sy, z0, z0 + 0.04, 0.26, '#dksteel', n=12)
    g.cyl(sx, sy, z0 + 0.04, z0 + 1.78, 0.02, '#chrome', n=6)
    g.sphere((sx, sy, z0 + 1.8), 0.035, '#chrome', n=6, m=4)
    items = ['map_cover_1', 'map_cover_2', 'map_cover_3', 'map_cover_4']
    for s in range(4):
        with g.at(sx, sy, z0, rz=90 * s + 22):
            g.box(-0.17, 0.17, -0.2, -0.19, 0.36, 1.72, '#dksteel')
            for r in range(4):
                for c in (-1, 1):
                    zz = 0.42 + r * 0.33
                    if (r + s) % 4 == 3:
                        nm = 'postcard_%d' % ((s + (c > 0)) % 4 + 1)
                        g.box(c * 0.082 - 0.07, c * 0.082 + 0.07, -0.222, -0.204, zz, zz + 0.094, '#paper', labels={'-y': ('labels', nm)})
                        g.box(c * 0.082 - 0.07, c * 0.082 + 0.07, -0.222, -0.204, zz + 0.13, zz + 0.224, '#paper', labels={'-y': ('labels', 'postcard_%d' % ((s + r + (c < 0)) % 4 + 1))})
                    else:
                        nm = items[(r + s + (c > 0)) % 4]
                        g.box(c * 0.082 - 0.065, c * 0.082 + 0.065, -0.225, -0.204, zz, zz + 0.228, '#paper', labels={'-y': ('labels', nm)})
    colc(sx, sy, z0, 0.6, 0.6, 1.8)
    L.anchor('shop_map', (sx, sy, z0 + 1.25), note='maps / postcards spinner')
    # notice board with the valley map (east wall, by the entrance)
    xe = X1 - T
    g.box(xe - 0.035, xe, 9.34, 10.56, z0 + 1.0, z0 + 2.02, 'wood_dark', ax=(0, 1, 0), skip='+x')
    g.box(xe - 0.04, xe - 0.035, 9.38, 10.52, z0 + 1.04, z0 + 1.98, '#card', faces='-x')
    g.label('labels', 'valley_map', (xe - 0.04, 9.76, z0 + 1.52), (-1, 0, 0), 0.68, 0.68)
    for k, nm in enumerate(('flyer_1', 'flyer_2', 'flyer_3', 'flyer_4')):
        g.label('labels', nm, (xe - 0.04, 10.24 + (k % 2) * 0.2, z0 + 1.76 - (k // 2) * 0.42), (-1, 0, 0), 0.17, 0.22, rot=(-4, 3, 2, -3)[k], off=0.006)
    L.anchor('shop_board', (xe - 0.1, 9.95, z0 + 1.5), note='notice board with the valley map')
    g.label('labels', 'poster_season', (-0.75, Y0 + T, z0 + 1.6), (0, 1, 0), 0.38, 0.494)


def build(C):
    rnd = random.Random(42)
    shell(C)
    porch(C)
    exterior_details(C)
    gondola(C, rnd, -3.3, 11.0, 15.2, GROCERY, GROCERY)
    gondola(C, rnd, -1.3, 11.0, 15.2, SNACKS + GROCERY[:8], SNACKS)
    gondola(C, rnd, 1.2, 12.6, 15.4, MOTOR, GROCERY[8:] + SNACKS)
    counter(C, rnd)
    fridges(C, rnd)
    coffee_corner(C)
    gear_wall(C, rnd)
    spinner_and_board(C)
    C.extra['shop'] = {'floor_y': FZ, 'ceiling_y': CEIL, 'front_door': 'door_shop_front (south wall, x -0.44..0.44)',
                       'back_door': 'door_shop_back (north wall, x 3.94..4.76)', 'fridge_doors': ['door_fridge_%d' % i for i in range(1, 5)]}
