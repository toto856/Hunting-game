# -*- coding: utf-8 -*-
"""Wild Horizons — Pine Creek Junction: "Junction Auto Repair" two-bay garage (shell, lift doors, office, equipment)."""
import math, random
import numpy as np
import station_lib as L
from station_lib import rrect, circle, col, colc, Geo, wall, window
from station_site import FZ, SLAB, decal, grime_band, tyre, drum
from station_shop import stock, bottle, can

X0, X1, Y0, Y1 = -26.0, -12.0, 8.0, 18.0
T = 0.2
ZB = 4.2          # wall top at the back (north)
ZF = 5.65         # roof underside at the front wall
PAR = 6.2         # front parapet
BAYS = (-23.4, -18.6)
BAY_W = 3.6; BAY_H = 3.0; TRAVEL = 2.55
OX0, OY1 = -15.2, 12.5          # office: x OX0..X1-T, y Y0+T..OY1
OCEIL = 2.8


def zr(y):
    """Roof underside height at y."""
    return ZF - (y - (Y0 + T)) * (ZF - ZB) / (Y1 - T - (Y0 + T))


# ----------------------------------------------------------------------------- shell
def shell(C):
    g = C.garage; gg = C.glass; gi = C.garage_in
    bays = [(xc - BAY_W / 2, xc + BAY_W / 2, SLAB, BAY_H, 'door') for xc in BAYS]
    wall(g, 'x', X0, X1, Y0, Y0 + T, 0, PAR, 'corrugated', 'wall_grey',
         bays + [(-14.9, -13.6, 1.0, 2.2, 'win'), (-13.3, -12.4, SLAB, 2.15, 'door')], top=True)
    wall(g, 'x', X0, X1, Y1, Y1 - T, 0, ZB - 0.02, 'corrugated', 'wall_grey', [(-24.4, -22.6, 2.55, 3.45, 'win'), (-19.1, -17.3, 2.55, 3.45, 'win')])
    wall(g, 'y', Y0 + T, Y1 - T, X0, X0 + T, 0, ZB, 'corrugated', 'wall_grey', [])
    wall(g, 'y', Y0 + T, Y1 - T, X1, X1 - T, 0, ZB, 'corrugated', 'wall_grey', [])
    for xa, xb in ((X0, X0 + T), (X1 - T, X1)):
        g.extrude([(Y0 + T, ZB), (Y1 - T, ZB), (Y0 + T, ZF)], xa, xb, 'corrugated', axis='x')
    # roof (mono-pitch, falls to the north), parapet cap, fascia, gutter
    yo = Y1 + 0.35
    g.extrude([(Y0 + T, ZF), (yo, zr(yo)), (yo, zr(yo) + 0.07), (Y0 + T, ZF + 0.07)], X0 - 0.2, X1 + 0.2, 'corrugated', axis='x')
    g.box(X0 - 0.05, X1 + 0.05, Y0 - 0.05, Y0 + T + 0.05, PAR, PAR + 0.05, '#ltgrey')
    for xa, xb in ((X0 - 0.03, X0), (X1, X1 + 0.03)):
        g.box(xa, xb, Y0 - 0.03, Y0 + T, 0.3, PAR, '#trim')
    g.box(X0 - 0.2, X1 + 0.2, yo, yo + 0.12, zr(yo) - 0.1, zr(yo) + 0.02, '#ltgrey')
    g.tube([(X0 + 0.4, yo + 0.06, zr(yo) - 0.1), (X0 + 0.4, Y1 + 0.08, 3.6), (X0 + 0.4, Y1 + 0.08, 0.25), (X0 + 0.4, Y1 + 0.22, 0.1)], 0.045, '#ltgrey', n=6)
    for a, b, c, d in ((X0 - 0.03, X1 + 0.03, Y1, Y1 + 0.03), (X0 - 0.03, X0, Y0, Y1), (X1, X1 + 0.03, Y0, Y1)):
        g.box(a, b, c, d, 0, 0.3, 'concrete')
    for a, b in ((X0, BAYS[0] - BAY_W / 2), (BAYS[0] + BAY_W / 2, BAYS[1] - BAY_W / 2), (BAYS[1] + BAY_W / 2, -13.3), (-12.4, X1)):
        g.box(a, b, Y0 - 0.03, Y0, 0, 0.3, 'concrete')
    # sign, bay numbers, office sign, wall lamps
    g.box(-24.5, -17.5, Y0 - 0.1, Y0, 3.95, 5.037, '#dkgreen', skip='+y', labels={'-y': ('emit_garage', 'garage_sign')})
    for i, xc in enumerate(BAYS):
        g.label('signs', f'bay_{i + 1}', (xc, Y0, 3.45), (0, -1, 0), 0.5)
        for s in (-1, 1):       # door jamb guards + bollards
            xe = xc + s * BAY_W / 2
            g.box(min(xe, xe + s * 0.1), max(xe, xe + s * 0.1), Y0 - 0.025, Y0 + T, SLAB, BAY_H, '#dksteel')
            bx = xe + s * 0.28
            g.cyl(bx, Y0 - 0.3, SLAB, SLAB + 0.95, 0.075, '#safety', n=10)
            g.sphere((bx, Y0 - 0.3, SLAB + 0.95), 0.075, '#safety', n=10, m=4, sz=0.6)
            colc(bx, Y0 - 0.3, SLAB, 0.17, 0.17, 1.0)
        g.box(xc - BAY_W / 2, xc + BAY_W / 2, Y0 - 0.025, Y0 + T, BAY_H, BAY_H + 0.1, '#dksteel')
        g.box(xc - BAY_W / 2, xc + BAY_W / 2, Y0, Y0 + T, 0, SLAB, 'concrete', faces='+z')
    g.label('signs', 'office_sign', (-12.85, Y0, 2.42), (0, -1, 0), 0.9)
    for lx in (-21.0, -12.85):
        zl = 3.3 if lx < -15 else 2.75
        g.box(lx - 0.09, lx + 0.09, Y0 - 0.16, Y0, zl, zl + 0.1, '#dksteel')
        g.cyl(lx, Y0 - 0.2, zl - 0.12, zl, 0.14, '#dkgreen', n=10, r1=0.05, caps=(False, True))
        g.label('emit_garage', 'sw_warm', (lx, Y0 - 0.2, zl - 0.115), (0, 0, -1), 0.17, 0.17, off=0.0)
    # windows
    window(g, gg, 'x', -14.9, -13.6, 1.0, 2.2, Y0, Y0 + T, mullions=(-14.25,))
    window(g, gg, 'x', -24.4, -22.6, 2.55, 3.45, Y1, Y1 - T, mullions=(-23.5,))
    window(g, gg, 'x', -19.1, -17.3, 2.55, 3.45, Y1, Y1 - T, mullions=(-18.2,))
    # floors
    gi.box(X0 + T, OX0, Y0 + T, Y1 - T, 0, SLAB, 'concrete', faces='+z', sub=0.8)
    gi.box(OX0, X1 - T, OY1, Y1 - T, 0, SLAB, 'concrete', faces='+z', sub=0.8)
    gi.box(OX0, X1 - T, Y0 + T, OY1, 0, SLAB, 'floor_tile', faces='+z', sub=0.6)
    g.box(-13.3, -12.4, Y0, Y0 + T, 0, SLAB, '#alu', faces='+z')
    L.floor(X0, X1, Y0, Y1, SLAB, 'concrete', note='garage slab (bays + office)')
    L.room('garage', X0 + T, X1 - T, Y0 + T, Y1 - T, SLAB, ZB)
    # structure: portal frames, purlins
    for fx in (-21.0, -16.0):
        gi.box(fx - 0.08, fx + 0.08, Y0 + T, Y0 + T + 0.16, SLAB, zr(Y0 + T + 0.08) - 0.26, '#dksteel')
        gi.box(fx - 0.08, fx + 0.08, Y1 - T - 0.16, Y1 - T, SLAB, zr(Y1 - T - 0.08) - 0.26, '#dksteel')
        gi.beam((fx, Y0 + T, zr(Y0 + T) - 0.2), (fx, Y1 - T, zr(Y1 - T) - 0.2), 0.12, 0.24, '#dksteel')
        colc(fx, Y1 - T - 0.08, SLAB, 0.18, 0.18, 3.9)
    for py in (9.4, 11.3, 13.2, 15.1, 17.0):
        gi.beam((X0 + T, py, zr(py) - 0.045), (X1 - T, py, zr(py) - 0.045), 0.06, 0.09, '#galv')
    # high-bay lamps
    for i, xc in enumerate(BAYS):
        yl = 13.0
        gi.rod((xc, yl, zr(yl)), (xc, yl, 4.42), 0.012, '#dksteel', n=4)
        gi.cyl(xc, yl, 4.2, 4.42, 0.26, '#ltgrey', n=12, r1=0.07, caps=(False, True))
        gi.label('emit_garage', 'sw_white', (xc, yl, 4.205), (0, 0, -1), 0.36, 0.36, off=0.0)
        L.light(f'garage_{i + 1}', (xc, yl, 3.9), 'garage', color=(1.0, 0.97, 0.9), intensity=0.9, rng=13.0)
    C.extra['garage'] = {'floor_y': SLAB, 'bay_doors': [{'node': f'door_garage_bay_{i + 1}', 'centre_x': xc, 'width': BAY_W, 'height': BAY_H - SLAB,
                                                          'travel': TRAVEL} for i, xc in enumerate(BAYS)],
                         'office': {'min_xz': [OX0, -OY1], 'max_xz': [X1 - T, -(Y0 + T)], 'ceiling_y': OCEIL}}


def bay_doors(C):
    g = C.garage
    for i, xc in enumerate(BAYS):
        x0, x1 = xc - BAY_W / 2 - 0.06, xc + BAY_W / 2 + 0.06
        ya, yb = Y0 + T + 0.005, Y0 + T + 0.05
        for xt in (x0 - 0.05, x1 + 0.01):          # guide tracks
            g.box(xt, xt + 0.04, Y0 + T, Y0 + T + 0.09, SLAB, 5.62, '#galv')
        gd = Geo()
        zt = BAY_H + 0.06
        gd.box(x0, x1, ya, yb, SLAB + 0.02, 1.52, 'shutter', sub=0.7)
        gd.box(x0, x1, ya, yb, 2.0, zt, 'shutter', sub=0.7)
        gd.box(x0, x1, ya - 0.004, yb + 0.004, SLAB + 0.004, SLAB + 0.03, '#rubber')
        nwin = 4; wseg = (x1 - x0) / nwin
        for k in range(nwin + 1):
            xs = x0 + k * wseg
            a, b = (xs - 0.06, xs + 0.06) if 0 < k < nwin else ((xs, xs + 0.1) if k == 0 else (xs - 0.1, xs))
            gd.box(a, b, ya, yb, 1.52, 2.0, '#offwhite', skip='-z+z')
        for k in range(nwin):
            a = x0 + k * wseg + (0.1 if k == 0 else 0.06); b = x0 + (k + 1) * wseg - (0.1 if k == nwin - 1 else 0.06)
            gd.box(a, b, (ya + yb) / 2 - 0.003, (ya + yb) / 2 + 0.003, 1.52, 2.0, 'glass', faces='-y+y')
        for zz in (0.8, 1.52, 2.0, 2.55):          # stiffeners + hinges line (inside)
            gd.box(x0 + 0.02, x1 - 0.02, yb, yb + 0.025, zz - 0.02, zz + 0.02, '#galv')
        gd.box(xc - 0.12, xc + 0.12, ya - 0.03, ya, 0.42, 0.46, '#dksteel')
        L.door(gd, f'garage_bay_{i + 1}', (xc, (ya + yb) / 2, SLAB), kind='lift', travel=TRAVEL,
               note='sectional door: translate up by travel (it parks behind the parapet wall)')


def office(C):
    g = C.garage; gi = C.garage_in; gg = C.glass; z0 = SLAB
    wall(gi, 'y', Y0 + T, OY1, OX0, OX0 + 0.1, 0, OCEIL, 'wall_grey', 'plaster', [(8.9, 10.7, 1.05, 2.1, 'win'), (11.35, 12.25, z0, 2.1, 'door')])
    wall(gi, 'x', OX0, X1 - T, OY1, OY1 - 0.1, 0, OCEIL, 'wall_grey', 'plaster', [])
    window(gi, gg, 'y', 8.9, 10.7, 1.05, 2.1, OX0, OX0 + 0.1, mullions=(9.8,), sill=False, frame='#dksteel')
    for a, b in ((11.35, 11.39), (12.21, 12.25)):
        gi.box(OX0 - 0.015, OX0 + 0.115, a, b, z0, 2.1, '#dksteel')
    gi.box(OX0 - 0.015, OX0 + 0.115, 11.35, 12.25, 2.06, 2.1, '#dksteel')
    # the east and south office walls get the warm plaster finish (thin liner over the grey wall paint)
    gi.box(X1 - T - 0.012, X1 - T, Y0 + T, OY1 - 0.1, z0, OCEIL, 'plaster', faces='-x', sub=0.6)
    for a, b, za, zb in ((OX0 + 0.1, -14.9, z0, OCEIL), (-14.9, -13.6, z0, 1.0), (-14.9, -13.6, 2.2, OCEIL), (-13.6, -13.3, z0, OCEIL),
                         (-13.3, -12.4, 2.15, OCEIL), (-12.4, X1 - T - 0.012, z0, OCEIL)):
        gi.box(a, b, Y0 + T, Y0 + T + 0.012, za, zb, 'plaster', faces='+y', sub=0.6)
    # ceiling / storage deck
    gi.box(OX0, X1 - T, Y0 + T, OY1, OCEIL, OCEIL + 0.1, 'wood', labels={'-z': 'ceiling'}, sub=0.7, skip='+x-y')
    gi.box(-14.2, -13.2, 9.9, 10.5, OCEIL - 0.05, OCEIL, '#white', skip='+z')
    gi.label('emit_garage', 'sw_white', (-13.7, 10.2, OCEIL - 0.05), (0, 0, -1), 0.9, 0.5, off=0.002)
    zd = OCEIL + 0.1
    rnd = random.Random(8)
    for k in range(6):
        bx, by = -14.8 + (k % 3) * 0.75 + rnd.uniform(-0.05, 0.05), 9.0 + (k // 3) * 0.75 + rnd.uniform(-0.05, 0.05)
        s = rnd.uniform(0.45, 0.62); h = rnd.uniform(0.32, 0.5)
        with gi.at(bx, by, zd, rz=rnd.uniform(-12, 12)):
            gi.box(-s / 2, s / 2, -s / 2, s / 2, 0, h, '#card', skip='-z', labels={'-x': ('labels', 'parts_%d' % (k % 4 + 1))})
            gi.box(-0.03, 0.03, -s / 2 - 0.001, s / 2 + 0.001, 0, h + 0.001, '#tan', skip='-z')
    for k in range(3):
        tyre(gi, (-13.0, 11.5 + 0.02 * k, zd + 0.11 + k * 0.225), (0, 0, 1), n=10)
    gi.box(OX0, OX0 + 0.04, Y0 + T, OY1, zd, zd + 0.12, '#dksteel')
    gi.box(OX0, X1 - T, OY1 - 0.04, OY1, zd, zd + 0.12, '#dksteel')
    # exterior door (half glazed)
    ym = Y0 + T / 2
    for a, b in ((-13.3, -13.26), (-12.44, -12.4)):
        g.box(a, b, Y0 - 0.02, Y0 + T + 0.02, z0, 2.15, '#dkgrey')
    g.box(-13.26, -12.44, Y0 - 0.02, Y0 + T + 0.02, 2.11, 2.15, '#dkgrey')
    gd = Geo(); hx = -12.445; t = 0.045; w = 0.81; zt = 2.105
    gd.box(hx - w, hx, ym - t / 2, ym + t / 2, z0 + 0.012, z0 + 1.05, '#wood_paint')
    gd.box(hx - w, hx, ym - t / 2, ym + t / 2, zt - 0.12, zt, '#wood_paint')
    gd.box(hx - w, hx - w + 0.12, ym - t / 2, ym + t / 2, z0 + 1.05, zt - 0.12, '#wood_paint', skip='-z+z')
    gd.box(hx - 0.12, hx, ym - t / 2, ym + t / 2, z0 + 1.05, zt - 0.12, '#wood_paint', skip='-z+z')
    gd.box(hx - w + 0.12, hx - 0.12, ym - 0.004, ym + 0.004, z0 + 1.05, zt - 0.12, 'glass', faces='-y+y')
    gd.box(hx - w + 0.06, hx - 0.06, ym - t / 2 - 0.004, ym - t / 2, z0 + 0.012, z0 + 0.22, '#alu', faces='-y-x+x+z')
    for sy in (-1, 1):
        yk = ym + sy * (t / 2 + 0.035)
        gd.rod((hx - w + 0.07, ym + sy * t / 2, z0 + 1.0), (hx - w + 0.07, yk, z0 + 1.0), 0.012, '#chrome', n=6)
        gd.sphere((hx - w + 0.07, yk + sy * 0.02, z0 + 1.0), 0.03, '#chrome', n=8, m=4)
    gd.label('signs', 'hours', (hx - w / 2, ym - 0.006, z0 + 1.48), (0, -1, 0), 0.3)
    L.door(gd, 'garage_office', (hx, ym, z0), open_angle=95.0, note='office door; opens outwards (south)')
    # service counter
    cx0, cx1, cy0, cy1 = OX0 + 0.1, -13.35, 10.55, 11.1
    gi.box(cx0, cx1, cy0, cy1, z0 + 0.08, z0 + 1.02, 'wood_dark', ax=(0, 0, 1), skip='-z+z-x', sub=0.5)
    gi.box(cx0, cx1 - 0.03, cy0 + 0.04, cy1 - 0.03, z0, z0 + 0.08, '#black', skip='-z+z-x')
    gi.box(cx0, cx1 + 0.04, cy0 - 0.05, cy1 + 0.02, z0 + 1.02, z0 + 1.06, '#dkgrey', skip='-x')
    gi.label('labels', 'rates', (-14.2, cy0, z0 + 0.6), (0, -1, 0), 0.62)
    zc = z0 + 1.06
    with gi.at(-14.55, 10.86, zc, rz=180):          # monitor faces the staff side (north)
        gi.box(-0.1, 0.1, -0.08, 0.08, 0, 0.015, '#plastic_b')
        gi.box(-0.02, 0.02, -0.01, 0.02, 0.015, 0.14, '#plastic_b')
        gi.box(-0.24, 0.24, -0.03, 0.0, 0.1, 0.46, '#plastic_b', labels={'-y': ('labels', 'monitor')})
        gi.box(-0.2, 0.2, -0.36, -0.22, 0, 0.018, '#plastic_b', labels={'+z': ('labels', 'keyboard')})
    gi.sphere((-13.75, 10.72, zc + 0.03), 0.04, '#brass', n=8, m=4)
    gi.box(-14.2, -13.98, 10.62, 10.92, zc, zc + 0.012, '#paper', skip='-z')
    gi.box(-14.17, -13.96, 10.64, 10.93, zc + 0.012, zc + 0.02, '#paper', skip='-z')
    gi.cyl(-13.6, 10.95, zc, zc + 0.1, 0.04, '#dkgrey', n=8)
    for k in range(3):
        gi.rod((-13.6 + 0.012 * k, 10.95, zc + 0.05), (-13.62 + 0.03 * k, 10.93, zc + 0.19), 0.004, ('#blue', '#red', '#black')[k], n=4)
    col(cx0, cx1 + 0.04, cy0 - 0.05, cy1 + 0.02, z0, z0 + 1.1)
    L.anchor('garage_service', (-14.2, cy0 - 0.05, zc + 0.15), note='service counter in the garage office')
    # office chair (staff), two waiting chairs, filing cabinet, wall stuff
    with gi.at(-14.3, 11.75, z0, rz=160):
        gi.cyl(0, 0, 0.03, 0.06, 0.28, '#black', n=5)
        gi.cyl(0, 0, 0.06, 0.44, 0.025, '#chrome', n=6)
        gi.rbox(-0.23, 0.23, -0.23, 0.23, 0.44, 0.52, 0.06, '#navy', seg=2, bevel=0.02)
        gi.rbox(-0.21, 0.21, 0.2, 0.26, 0.6, 1.02, 0.03, '#navy', seg=1, bevel=0.02)
        gi.box(-0.02, 0.02, 0.2, 0.24, 0.48, 0.62, '#black')
    for cy in (9.25, 9.95):
        with gi.at(-14.72, cy, z0, rz=-90):          # seat faces east
            for sx in (-0.2, 0.2):
                gi.tube([(sx, -0.2, 0), (sx, -0.2, 0.44), (sx, 0.2, 0.44), (sx, 0.22, 0.86)], 0.012, '#chrome', n=5)
                gi.rod((sx, 0.2, 0.44), (sx, 0.2, 0), 0.012, '#chrome', n=5)
            gi.rbox(-0.22, 0.22, -0.22, 0.2, 0.44, 0.49, 0.04, '#dkred', seg=2, bevel=0.015)
            gi.rbox(-0.22, 0.22, 0.19, 0.225, 0.6, 0.88, 0.015, '#dkred', seg=1)
    colc(-14.72, 9.6, z0, 0.5, 1.2, 0.9)
    gi.rbox(-12.68, -12.22, 11.7, 12.36, z0, z0 + 1.32, 0.01, '#grey', seg=1)
    for k in range(4):
        zz = z0 + 0.06 + k * 0.315
        gi.box(-12.69, -12.68, 11.73, 12.33, zz, zz + 0.29, '#ltgrey', faces='-x-y+y+z-z')
        gi.box(-12.71, -12.69, 11.95, 12.11, zz + 0.2, zz + 0.22, '#chrome')
    col(-12.7, -12.2, 11.68, 12.38, z0, z0 + 1.35)
    xe = X1 - T - 0.012
    gi.label('labels', 'poster_lube', (xe, 10.9, z0 + 1.65), (-1, 0, 0), 0.5)
    gi.label('labels', 'calendar', (xe, 10.2, z0 + 1.6), (-1, 0, 0), 0.32)
    gi.label('labels', 'clock', (xe, 9.5, z0 + 2.1), (-1, 0, 0), 0.3)
    gi.box(xe - 0.02, xe, 9.15, 9.85, z0 + 1.25, z0 + 1.65, 'wood', skip='+x')       # key board
    for k in range(10):
        ky, kz = 9.22 + (k % 5) * 0.14, z0 + 1.55 - (k // 5) * 0.17
        gi.box(xe - 0.03, xe - 0.02, ky - 0.004, ky + 0.004, kz - 0.004, kz + 0.004, '#chrome')
        gi.box(xe - 0.028, xe - 0.022, ky - 0.015, ky + 0.015, kz - 0.08, kz - 0.01, ('#brass', '#chrome', '#red', '#brass', '#blue')[k % 5])
    gi.label('labels', 'whiteboard', (-13.75, OY1 - 0.1, z0 + 1.6), (0, -1, 0), 1.3)
    gi.box(-12.6, -12.3, 9.1, 9.4, z0, z0 + 0.45, '#dkgreen', skip='-z')                # plant pot / bin
    gi.box(-13.25, -12.45, Y0 + T + 0.06, Y0 + T + 0.7, z0, z0 + 0.012, '#rubber', skip='-z')
    L.spawn('npc_mechanic', (-20.6, 15.6, z0), 0.0, note='between the bays, facing the doors')


# ----------------------------------------------------------------------------- equipment
def lift(C, cx, cy):
    g = C.garage_in; z0 = SLAB; H = 3.72
    for s in (-1, 1):
        px = cx + s * 1.55
        g.box(px - 0.26, px + 0.26, cy - 0.3, cy + 0.3, z0, z0 + 0.02, '#dksteel', skip='-z')
        for bx in (-0.2, 0.2):
            for by in (-0.24, 0.24):
                g.cyl(px + bx, cy + by, z0 + 0.02, z0 + 0.045, 0.02, '#galv', n=6)
        g.box(px - 0.12, px + 0.12, cy - 0.17, cy + 0.17, z0 + 0.02, z0 + H, '#blue_gloss', skip='-z', sub=0.9)
        xi = px - s * 0.12
        g.box(min(xi, xi - s * 0.09), max(xi, xi - s * 0.09), cy - 0.2, cy + 0.2, z0 + 0.16, z0 + 0.72, '#dksteel')      # carriage
        g.box(min(xi, xi - s * 0.02), max(xi, xi - s * 0.02), cy - 0.05, cy + 0.05, z0 + 0.72, z0 + H - 0.3, '#chrome')   # ram / chain cover
        for sy in (-1, 1):                                                                                             # swing arms
            p0 = (xi - s * 0.07, cy + sy * 0.13, z0 + 0.2)
            p1 = (cx + s * 0.72, cy + sy * 0.78, z0 + 0.2)
            g.beam(p0, p1, 0.1, 0.08, '#yellow')
            g.cyl(p1[0], p1[1], z0 + 0.24, z0 + 0.3, 0.07, '#rubber', n=10)
            g.cyl(p0[0], p0[1], z0 + 0.15, z0 + 0.27, 0.05, '#dksteel', n=8)
        colc(px, cy, z0, 0.32, 0.42, H)
    g.box(cx - 1.67, cx + 1.67, cy - 0.09, cy + 0.09, z0 + H, z0 + H + 0.14, '#blue_gloss')
    g.box(cx - 1.0, cx + 1.0, cy - 0.02, cy + 0.02, z0 + H - 0.22, z0 + H - 0.2, '#yellow')           # overhead shut-off bar
    for sx in (-1.0, 1.0):
        g.rod((cx + sx, cy, z0 + H), (cx + sx, cy, z0 + H - 0.2), 0.008, '#dksteel', n=4)
    # power unit on the east post (aisle side)
    px = cx + 1.55 + 0.12
    g.box(px, px + 0.06, cy - 0.1, cy + 0.1, z0 + 1.1, z0 + 1.75, '#dksteel')
    g.rod((px + 0.16, cy, z0 + 1.42), (px + 0.16, cy, z0 + 1.76), 0.085, '#dkgrey', n=10)
    g.rbox(px + 0.06, px + 0.26, cy - 0.09, cy + 0.09, z0 + 1.1, z0 + 1.42, 0.02, '#white', seg=1)
    g.box(px + 0.26, px + 0.3, cy - 0.03, cy + 0.03, z0 + 1.48, z0 + 1.56, '#green_gloss')
    g.rod((px + 0.2, cy + 0.09, z0 + 1.5), (px + 0.27, cy + 0.2, z0 + 1.62), 0.009, '#red', n=5)
    g.tube([(px + 0.1, cy - 0.09, z0 + 1.15), (px + 0.1, cy - 0.2, z0 + 0.6), (px - 0.02, cy - 0.19, z0 + 0.1), (px - 0.2, cy - 0.19, z0 + 0.06)], 0.012, '#black', n=5)
    L.anchor('garage_lift', (px + 0.3, cy, z0 + 1.5), note='two-post lift controls (bay 1)')
    L.spawn('vehicle_bay_1', (cx, cy, z0), 180.0, note='vehicle on the lift, nose to the back wall')


def workbench(C, rnd):
    g = C.garage_in; z0 = SLAB
    x0, x1, y0, y1 = -24.7, -21.25, 17.08, Y1 - T
    g.box(x0, x1, y0, y1, z0 + 0.86, z0 + 0.92, 'wood', ax=(1, 0, 0), sub=0.6)
    g.box(x0 + 0.05, x1 - 0.05, y0 + 0.08, y1, z0 + 0.22, z0 + 0.25, 'wood', ax=(1, 0, 0))
    for lx in (x0 + 0.05, (x0 + x1) / 2, x1 - 0.05):
        for ly in (y0 + 0.05, y1 - 0.05):
            g.box(lx - 0.03, lx + 0.03, ly - 0.03, ly + 0.03, z0, z0 + 0.86, '#dksteel', skip='-z+z')
    g.box(x0 + 0.05, x1 - 0.05, y0 + 0.03, y0 + 0.06, z0 + 0.76, z0 + 0.86, '#dksteel')
    g.box(x0 + 0.1, x0 + 1.1, y0 + 0.02, y1, z0 + 0.3, z0 + 0.84, '#red_gloss', skip='+y')        # drawer unit
    for k in range(4):
        zz = z0 + 0.33 + k * 0.127
        g.box(x0 + 0.13, x0 + 1.07, y0 + 0.012, y0 + 0.02, zz, zz + 0.11, '#red', faces='-y-x+x+z-z')
        g.box(x0 + 0.45, x0 + 0.75, y0, y0 + 0.012, zz + 0.07, zz + 0.085, '#chrome')
    zt = z0 + 0.92
    g.box(x0 - 0.05, x1 + 0.05, y1 - 0.02, y1, zt + 0.2, zt + 1.52, 'wood', skip='+y')
    g.label('labels', 'pegboard', ((x0 + x1) / 2, y1 - 0.02, zt + 0.86), (0, -1, 0), 2.7)
    with g.at(x1 - 0.45, y0 + 0.2, zt):               # vise
        g.box(-0.1, 0.1, -0.08, 0.14, 0, 0.03, '#blue')
        g.box(-0.06, 0.06, -0.05, 0.12, 0.03, 0.13, '#blue')
        g.box(-0.08, 0.08, -0.13, -0.09, 0.1, 0.2, '#blue'); g.box(-0.08, 0.08, -0.03, 0.01, 0.1, 0.2, '#blue')
        g.rod((0, -0.2, 0.12), (0, -0.09, 0.12), 0.012, '#steel', n=5)
        g.rod((-0.1, -0.2, 0.12), (0.1, -0.2, 0.12), 0.007, '#steel', n=4)
    with g.at(x0 + 1.65, y0 + 0.36, zt):              # tool box
        g.box(-0.27, 0.27, -0.12, 0.12, 0, 0.17, '#red_gloss', skip='-z')
        g.extrude([(-0.12, 0.17), (0.12, 0.17), (0.07, 0.25), (-0.07, 0.25)], -0.27, 0.27, '#red_gloss', axis='x')
        g.tube([(-0.12, 0, 0.25), (-0.12, 0, 0.29), (0.12, 0, 0.29), (0.12, 0, 0.25)], 0.008, '#chrome', n=4)
    with g.at(x0 + 2.1, y0 + 0.22, zt):
        stock(g, rnd, 0.9, [('bottle', 'oil_1'), ('bottle', 'oil_2'), ('bottle', 'oil_3'), ('can', 'can_6')], depth=0.2, zmax=0.3)
    with g.at(x0 + 0.2, y0 + 0.42, zt):               # bench grinder
        g.box(-0.1, 0.1, -0.08, 0.08, 0, 0.04, '#dksteel')
        g.rod((-0.1, 0, 0.13), (0.1, 0, 0.13), 0.07, '#dkgreen', n=10)
        for s in (-1, 1):
            g.rod((s * 0.11, 0, 0.13), (s * 0.15, 0, 0.13), 0.085, '#grey', n=12)
    for k in range(2):
        g.box(x0 + 0.75 + k * 0.36, x0 + 1.05 + k * 0.36, y0 + 0.4, y0 + 0.66, zt, zt + 0.195, '#card', skip='-z', labels={'-y': ('labels', 'parts_%d' % (k + 1))})
    # lower shelf: boxes, a battery, oil jugs
    zs = z0 + 0.25
    for k in range(3):
        g.box(x0 + 1.3 + k * 0.5, x0 + 1.72 + k * 0.5, y0 + 0.15, y0 + 0.55, zs, zs + 0.27, '#card', skip='-z', labels={'-y': ('labels', 'parts_%d' % (k % 4 + 1))})
    g.rbox(x1 - 0.55, x1 - 0.22, y0 + 0.2, y0 + 0.38, zs, zs + 0.2, 0.01, '#black', seg=1)
    g.box(x1 - 0.5, x1 - 0.27, y0 + 0.22, y0 + 0.36, zs + 0.2, zs + 0.22, '#yellow')
    # strip light above the bench
    g.box(-23.7, -22.3, y1 - 0.14, y1 - 0.02, z0 + 2.62, z0 + 2.69, '#white', skip='+y')
    g.label('emit_garage', 'sw_white', (-23.0, y1 - 0.08, z0 + 2.62), (0, 0, -1), 1.3, 0.09, off=0.002)
    col(x0, x1, y0 - 0.02, y1, z0, z0 + 0.95)
    # roller tool chest
    cx, cy = -20.55, 17.48
    with g.at(cx, cy, z0):
        for sx in (-0.28, 0.28):
            for sy in (-0.17, 0.17):
                g.rod((sx - 0.015, sy, 0.04), (sx + 0.015, sy, 0.04), 0.04, '#rubber', n=8)
        g.box(-0.35, 0.35, -0.23, 0.23, 0.08, 0.96, '#red_gloss', labels={'-y': ('labels', 'chest_front')})
        u0, v0, u1, v1 = L.ATLAS['labels']['chest_front']
        g.box(-0.33, 0.33, -0.2, 0.2, 0.96, 1.38, '#red_gloss', skip='-z', labels={'-y': ('labels', (u0, (v0 + v1) / 2, u1, v1))})
        g.box(-0.37, -0.35, -0.12, 0.12, 0.8, 0.84, '#chrome')
        g.box(-0.2, 0.1, -0.1, 0.1, 1.38, 1.4, '#rubber')
        g.rod((-0.15, -0.05, 1.41), (0.05, 0.03, 1.41), 0.012, '#chrome', n=5)
    colc(cx, cy, z0, 0.74, 0.5, 1.4)
    g.label('labels', 'poster_lube', (cx, Y1 - T, z0 + 2.1), (0, -1, 0), 0.52)


def tyre_rack(C, rnd):
    g = C.garage_in; z0 = SLAB
    x0, x1, yc = -19.8, -16.6, 17.42
    for px in (x0, (x0 + x1) / 2, x1):
        for py in (yc - 0.3, yc + 0.3):
            g.box(px - 0.025, px + 0.025, py - 0.025, py + 0.025, z0, z0 + 2.15, '#dksteel', skip='-z')
        for zz in (0.3, 1.18, 2.1):
            g.box(px - 0.02, px + 0.02, yc - 0.3, yc + 0.3, z0 + zz, z0 + zz + 0.04, '#dksteel')
    for zl in (0.3, 1.18):
        for py in (yc - 0.2, yc + 0.2):
            g.rod((x0, py, z0 + zl + 0.04), (x1, py, z0 + zl + 0.04), 0.022, '#galv', n=6)
        x = x0 + 0.17
        while x < x1 - 0.14:
            if abs(x - (x0 + x1) / 2) < 0.15:
                x = (x0 + x1) / 2 + 0.17
            R = rnd.choice((0.33, 0.34, 0.36)); W = rnd.choice((0.2, 0.22, 0.24))
            if rnd.random() > 0.12:
                tyre(g, (x, yc, z0 + zl + 0.06 + math.sqrt(max(R * R - 0.04, 0.01))), (1, 0, 0), R=R, W=W, n=10, rim=None)
            x += W + 0.025
    col(x0 - 0.03, x1 + 0.03, yc - 0.36, Y1 - T, z0, z0 + 2.15)
    # jack stands + a wheel in front of the rack
    for jx, jy in ((-16.35, 16.2), (-16.75, 16.45)):
        with g.at(jx, jy, z0):
            g.cyl(0, 0, 0, 0.26, 0.13, '#dkred', n=4, r1=0.05)
            g.cyl(0, 0, 0.26, 0.4, 0.022, '#steel', n=6)
            g.box(-0.04, 0.04, -0.015, 0.015, 0.4, 0.43, '#steel')
    tyre(g, (-20.05, 16.2, z0 + 0.34), (0.94, 0.34, 0.0), n=12, rim='#galv')


def corner_props(C, rnd):
    g = C.garage_in; z0 = SLAB
    # drums + drain pan (north-west corner)
    drum(g, -25.42, 17.38, z0, 'rusty_blue'); drum(g, -25.42, 16.72, z0, 'rusty')
    g.cyl(-25.42, 16.72, z0 + 0.88, z0 + 0.96, 0.2, '#black', n=12, r1=0.25, caps=(False, False))
    g.cyl(-25.42, 16.72, z0 + 0.885, z0 + 0.89, 0.2, '#oil', n=12, caps=(False, True))
    g.cyl(-25.42, 17.38, z0 + 0.88, z0 + 1.06, 0.015, '#galv', n=6)
    g.box(-25.45, -25.39, 17.38, 17.56, z0 + 1.0, z0 + 1.04, '#dksteel')
    col(-25.75, -25.08, 16.4, 17.72, z0, z0 + 1.0)
    decal(C, 'oil_1', (-25.0, 16.9, z0), (0, 0, 1), 1.5, 1.5, rot=30)
    # oil drain caddy near the lift
    with g.at(-25.1, 14.8, z0):
        g.cyl(0, 0, 0.06, 0.5, 0.2, '#dkred', n=10)
        g.cyl(0, 0, 0.5, 1.2, 0.02, '#chrome', n=6)
        g.cyl(0, 0, 1.2, 1.3, 0.05, '#black', n=10, r1=0.22, caps=(False, False))
    colc(-25.1, 14.8, z0, 0.44, 0.44, 1.3)
    # compressor (north-east corner)
    with g.at(-13.25, 17.2, z0):
        rings = [(-0.62, 0.1), (-0.58, 0.2), (-0.5, 0.26), (0.5, 0.26), (0.58, 0.2), (0.62, 0.1)]
        g.loft([[(xx, r * math.cos(a), 0.52 + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 13)[:-1]] for xx, r in rings], '#red_gloss')
        for sx in (-0.4, 0.4):
            g.box(sx - 0.03, sx + 0.03, -0.2, 0.2, 0, 0.3, '#dksteel')
        for sy in (-0.24, 0.24):
            g.rod((-0.42, sy, 0.1), (-0.38, sy, 0.1), 0.1, '#rubber', n=10)
        g.box(-0.45, 0.45, -0.16, 0.16, 0.78, 0.81, '#dksteel')
        g.rod((-0.3, 0, 0.92), (0.02, 0, 0.92), 0.11, '#dkgrey', n=10)
        g.box(0.12, 0.36, -0.1, 0.1, 0.81, 1.02, '#dksteel')
        for k in range(4):
            g.box(0.1, 0.38, -0.12, 0.12, 1.03 + k * 0.035, 1.05 + k * 0.035, '#dkgrey')
        g.box(-0.12, 0.3, -0.19, -0.16, 0.8, 1.12, '#black')
        g.cyl(-0.5, -0.12, 0.76, 0.86, 0.035, '#brass', n=8)
        g.rod((-0.5, -0.17, 0.92), (-0.5, -0.15, 0.92), 0.04, '#white', n=10)
    col(-13.95, -12.55, 16.9, 17.55, z0, z0 + 1.15)
    for k in range(5):          # air hose coil on the east wall
        g.tube([(X1 - T - 0.03 - k * 0.022, 16.2 + 0.2 * math.cos(a), z0 + 1.6 + 0.2 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 13)], 0.012, '#red', n=5, caps=(False, False))
    g.rod((X1 - T, 16.2, z0 + 1.68), (X1 - T - 0.16, 16.2, z0 + 1.7), 0.015, '#dksteel', n=5)
    # parts shelving (east wall)
    xa, xb, ya, yb = -12.68, X1 - T, 12.9, 16.0
    for py in (ya, (ya + yb) / 2, yb):
        for px in (xa + 0.02, xb - 0.02):
            g.box(px - 0.02, px + 0.02, py - 0.02, py + 0.02, z0, z0 + 2.2, '#galv', skip='-z')
    kinds = [[('parts', 'parts_1'), ('parts', 'parts_2'), ('parts', 'parts_3')], [('parts', 'parts_4'), ('bottle', 'oil_1'), ('bottle', 'oil_3'), ('parts', 'parts_2')],
             [('bottle', 'oil_2'), ('bottle', 'oil_4'), ('can', 'can_6'), ('box', 'box_5')], [('parts', 'parts_3'), ('parts', 'parts_1'), ('box', 'box_5')],
             [('parts', 'parts_4'), ('parts', 'parts_2')]]
    for li, zl in enumerate((0.12, 0.58, 1.02, 1.44, 1.86)):
        g.box(xa, xb, ya, yb, z0 + zl, z0 + zl + 0.03, 'wood', ax=(0, 1, 0))
        with g.at(xa + 0.03, yb - 0.04, z0 + zl + 0.03, rz=-90):
            stock(g, rnd, yb - ya - 0.08, kinds[li], depth=0.36, zmax=0.4 if li < 4 else 0.3)
    col(xa - 0.02, xb, ya - 0.03, yb + 0.03, z0, z0 + 2.2)
    # creeper, floor jack, fire extinguisher, broom, stacked tyres
    with g.at(-21.0, 15.1, z0, rz=18):
        g.rbox(-0.22, 0.22, -0.5, 0.5, 0.07, 0.1, 0.05, '#dksteel', seg=2)
        g.rbox(-0.2, 0.2, -0.48, 0.3, 0.1, 0.13, 0.05, '#red', seg=2)
        g.rbox(-0.15, 0.15, 0.3, 0.48, 0.1, 0.17, 0.04, '#red', seg=1)
        for sx in (-0.19, 0.19):
            for sy in (-0.42, 0.0, 0.42):
                g.cyl(sx, sy, 0, 0.07, 0.03, '#black', n=6)
    with g.at(-16.9, 10.2, z0, rz=-25):
        g.extrude([(-0.35, 0.03), (0.3, 0.03), (0.3, 0.12), (-0.1, 0.19), (-0.35, 0.16)], -0.13, 0.13, '#dkred', axis='x')
        for sy in (-0.35, 0.28):
            g.rod((-0.15, sy, 0.045), (0.15, sy, 0.045), 0.045, '#dksteel', n=8)
        g.cyl(0, 0.26, 0.12, 0.2, 0.06, '#dksteel', n=8)
        g.rod((0, -0.3, 0.16), (0, -0.82, 0.98), 0.016, '#dksteel', n=6)
        g.rod((-0.12, -0.82, 0.98), (0.12, -0.82, 0.98), 0.016, '#rubber', n=6)
    colc(-16.9, 10.0, z0, 0.5, 1.1, 0.4)
    fx = -21.0
    g.cyl(fx - 0.17, Y0 + T + 0.12, z0 + 1.0, z0 + 1.42, 0.065, '#red_gloss', n=8)
    g.cyl(fx - 0.17, Y0 + T + 0.12, z0 + 1.42, z0 + 1.5, 0.025, '#dksteel', n=6)
    g.rod((-15.4, 13.0, z0), (-15.3, 12.62, z0 + 1.4), 0.012, 'wood', n=5)
    g.box(-15.56, -15.24, 12.96, 13.04, z0, z0 + 0.09, '#tan')
    for k in range(3):
        tyre(g, (-15.75 + 0.02 * k, 16.9 + 0.03 * (k % 2), z0 + 0.11 + k * 0.225), (0, 0, 1), n=10, rim='#dksteel' if k == 2 else None)
    colc(-15.75, 16.9, z0, 0.7, 0.7, 0.7)
    # wall-mounted items on the west wall: hose reel, shelf with fluids, sign
    xw = X0 + T
    g.rod((xw, 12.0, z0 + 2.3), (xw + 0.14, 12.0, z0 + 2.3), 0.2, '#dkred', n=12)
    g.rod((xw + 0.14, 12.0, z0 + 2.3), (xw + 0.16, 12.0, z0 + 2.3), 0.23, '#dksteel', n=12)
    g.tube([(xw + 0.08, 12.2, z0 + 2.3), (xw + 0.1, 12.24, z0 + 1.6), (xw + 0.12, 12.2, z0 + 1.2)], 0.012, '#black', n=5)
    g.box(xw, xw + 0.25, 9.2, 10.8, z0 + 1.5, z0 + 1.53, 'wood', ax=(0, 1, 0))
    with g.at(xw + 0.02, 9.25, z0 + 1.53, rz=90):
        stock(g, rnd, 1.5, [('bottle', 'oil_1'), ('bottle', 'oil_2'), ('bottle', 'oil_4'), ('can', 'can_6'), ('box', 'box_5')], depth=0.2, zmax=0.3)
    g.label('labels', 'rates', (xw, 14.4, z0 + 1.9), (1, 0, 0), 0.9)
    g.label('signs', 'no_smoking', (xw, 15.4, z0 + 1.9), (1, 0, 0), 0.45)
    g.label('signs', 'employees', (OX0, 11.8, z0 + 2.3), (-1, 0, 0), 0.6)


def details(C):
    g = C.garage; z0 = SLAB
    rnd = random.Random(3)
    # exterior: exhaust fan on the west gable, electrical mast, AC through the office wall, conduit
    g.box(X0 - 0.06, X0, 12.4, 13.4, 3.0, 4.0, '#dkgrey', skip='+x')
    for k in range(6):
        g.box(X0 - 0.075, X0 - 0.06, 12.45, 13.35, 3.06 + k * 0.155, 3.16 + k * 0.155, '#ltgrey', faces='-x-z+z')
    g.box(X1, X1 + 0.3, 9.6, 10.3, 1.5, 1.95, '#offwhite', skip='-x')
    for k in range(5):
        g.box(X1 + 0.3, X1 + 0.305, 9.64, 10.26, 1.55 + k * 0.075, 1.59 + k * 0.075, '#grey', faces='+x')
    g.box(X1, X1 + 0.12, 14.0, 14.4, 1.2, 1.8, '#grey', skip='-x')
    g.tube([(X1 + 0.06, 14.2, 1.8), (X1 + 0.06, 14.2, 4.9), (X1 + 0.3, 14.2, 5.1)], 0.025, '#galv', n=5)
    # decals: outside
    grime_band(C, (X0, Y0 - 0.035), (BAYS[0] - BAY_W / 2, Y0 - 0.035), (0, -1), h=0.8)
    grime_band(C, (BAYS[1] + BAY_W / 2, Y0 - 0.035), (-13.3, Y0 - 0.035), (0, -1), h=0.8)
    grime_band(C, (X0 - 0.035, Y0), (X0 - 0.035, Y1), (-1, 0), h=1.0)
    grime_band(C, (X1 + 0.035, Y0), (X1 + 0.035, Y1), (1, 0), h=1.0)
    grime_band(C, (X0, Y1 + 0.035), (X1, Y1 + 0.035), (0, 1), h=1.0)
    for k in range(9):
        x = X0 + 0.9 + k * 1.55 + rnd.uniform(-0.3, 0.3)
        if -24.7 < x < -17.3:
            decal(C, f'rust_{k % 4 + 1}', (x, Y0, 5.6), (0, -1, 0), 0.24, 1.05)
        else:
            decal(C, f'rust_{k % 4 + 1}', (x, Y0, 5.3), (0, -1, 0), 0.3, 1.7)
        decal(C, f'leak_{k % 2 + 1}', (x + 0.4, Y1, 3.3), (0, 1, 0), 0.5, 1.6)
    for k in range(6):
        y = Y0 + 1.0 + k * 1.6
        decal(C, f'rust_{(k + 1) % 4 + 1}', (X0, y, 3.3 + 0.2 * (k % 2)), (-1, 0, 0), 0.32, 1.5)
        decal(C, f'leak_{k % 2 + 1}', (X1, y + 0.3, 3.2), (1, 0, 0), 0.45, 1.6)
    # apron + floor
    for i, xc in enumerate(BAYS):
        decal(C, 'tyre_marks', (xc, 6.6, z0), (0, 0, 1), 1.9, 6.5)
        decal(C, f'oil_{i + 1}', (xc + 0.2, 4.6, z0), (0, 0, 1), 1.6, 1.5, rot=40 * i)
        decal(C, 'stain_big', (xc - 0.1, 13.2, z0), (0, 0, 1), 3.0, 4.2, rot=10)
        decal(C, f'oil_{i + 3}', (xc + 0.3, 12.4, z0), (0, 0, 1), 1.5, 1.5, rot=70)
        decal(C, f'oil_{i + 2}', (xc - 0.4, 14.6, z0), (0, 0, 1), 1.0, 1.0, rot=200)
        for s in (-1, 1):
            decal(C, 'line_yellow', (xc + s * 1.95, 12.6, z0), (0, 0, 1), 0.1, 8.4)
    decal(C, 'crack_1', (-18.3, 5.0, z0), (0, 0, 1), 3.6, 1.7, rot=-12)
    decal(C, 'stain_big', (-13.2, 6.6, z0), (0, 0, 1), 2.2, 1.8)
    decal(C, 'stencil_nopark', (-21.0, 3.4, z0), (0, 0, 1), 3.2, 0.7)
    # interior grime
    grime_band(C, (X0 + T + 0.008, Y0 + T), (X0 + T + 0.008, Y1 - T), (1, 0), h=0.7, z0=z0)
    grime_band(C, (X0 + T, Y1 - T - 0.008), (OX0, Y1 - T - 0.008), (0, -1), h=0.7, z0=z0)


def build(C):
    rnd = random.Random(77)
    shell(C)
    bay_doors(C)
    office(C)
    lift(C, BAYS[0], 13.0)
    workbench(C, rnd)
    tyre_rack(C, rnd)
    corner_props(C, rnd)
    details(C)
