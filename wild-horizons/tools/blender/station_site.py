# -*- coding: utf-8 -*-
"""Wild Horizons — Pine Creek Junction: yard slabs, fuel canopy, pumps, price pylon, lamp posts, yard props.

Blender coordinates: +X east, +Y north (the road is to the south, y ~ -30).
"""
import math, random
import numpy as np
import station_lib as L
from station_lib import rrect, circle, inset, col, colc, Geo

FZ = 0.17      # shop floor / sidewalk level
SLAB = 0.05    # yard slabs (top)
ISL = 0.20     # pump island top
ISLAND_Y = -9.0
PUMPS = [(-4.6, -1), (-2.6, 1), (2.6, -1), (4.6, 1)]   # x, facing: -1 serves the south lane, +1 the north lane
CAN = (-6.9, 6.9, -13.0, -5.0)                          # canopy footprint x0, x1, y0, y1
CAN_CLEAR = 4.6


def decal(C, name, c, n, w, h, rot=0.0, up=(0, 0, 1), off=None):
    ground = abs(n[2]) > 0.9
    x, y = c[0], c[1]
    region = 'pylon' if x > 20 else ('garage' if x < -9.8 else ('fore' if y < -1.0 else 'shop'))
    C.decals.setdefault(region, Geo()).label('decal_grime', name, c, n, w, h, up=(0, 1, 0) if ground else up,
                  off=(0.012 if ground else 0.007) if off is None else off, rot=rot)


def grime_band(C, p0, p1, n, h=0.8, z0=0.0, name='grime_band', seg=4.0):
    """Repeat a base-of-wall grime strip from p0 to p1 (xy points); n = wall normal (xy)."""
    p0 = np.array(p0, float); p1 = np.array(p1, float)
    Ln = float(np.linalg.norm(p1 - p0)); k = max(1, int(round(Ln / seg)))
    for i in range(k):
        a = p0 + (p1 - p0) * (i + 0.5) / k
        decal(C, name, (a[0], a[1], z0 + h / 2), (n[0], n[1], 0), Ln / k, h)


def tyre(g, c, axis=(0, 0, 1), R=0.34, W=0.22, n=12, mat='#tyre', rim='#dksteel'):
    ax = np.array(axis, float); ax /= np.linalg.norm(ax)
    a = np.array([1.0, 0, 0]) if abs(ax[0]) < 0.9 else np.array([0, 1.0, 0])
    e1 = np.cross(ax, a); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
    c = np.array(c, float); ri = R * 0.6; h = W / 2
    prof = [(ri * 1.03, h * 0.92), (R * 0.82, h), (R * 0.97, h * 0.82), (R, 0.0), (R * 0.97, -h * 0.82), (R * 0.82, -h), (ri * 1.03, -h * 0.92), (ri, 0.0)]
    rings = []
    for k in range(n + 1):
        an = 2 * math.pi * k / n
        rad = e1 * math.cos(an) + e2 * math.sin(an)
        rings.append([c + rad * r + ax * z for r, z in prof])
    g.loft(rings, mat, caps=(False, False))
    if rim:
        g.rod(c - ax * h * 0.35, c + ax * h * 0.35, ri * 1.02, rim, n=n)


def drum(g, x, y, z, mat='rusty', lid='#dksteel', n=14, R=0.29, H=0.88):
    prof = [(0.0, R - 0.006), (0.02, R), (H * 0.31, R), (H * 0.33, R + 0.012), (H * 0.35, R), (H * 0.65, R), (H * 0.67, R + 0.012),
            (H * 0.69, R), (H - 0.02, R), (H, R - 0.006)]
    g.loft([[(px, py, z + zz) for px, py in circle(x, y, r, n)] for zz, r in prof], mat, caps=(False, False))
    g.cyl(x, y, z + H - 0.03, z + H - 0.02, R - 0.01, lid, n=n, caps=(False, True))
    g.cyl(x + R * 0.55, y, z + H - 0.02, z + H + 0.01, 0.03, '#galv', n=6)


def pallet(g, x, y, z, rz=0.0, mat='wood'):
    with g.at(x, y, z, rz=rz):
        for yy in (-0.45, 0.0, 0.45):
            g.box(-0.6, 0.6, yy - 0.05, yy + 0.05, 0, 0.1, mat)
        for xx in (-0.54, -0.27, 0.0, 0.27, 0.54):
            g.box(xx - 0.05, xx + 0.05, -0.5, 0.5, 0.1, 0.122, mat)


# ----------------------------------------------------------------------------- slabs
def slabs(C):
    g = C.fore

    def slab(x0, x1, y0, y1, top=SLAB, sub=1.0, note=None, g=None):
        g = g or C.yard_shop
        g.box(x0, x1, y0, y1, -0.3, top, 'concrete', skip='-z', sub=sub)
        L.floor(x0, x1, y0, y1, top, 'concrete', note=note)
        C.slabs.append({'note': note, 'top_y': top, 'min_xz': [x0, -y1], 'max_xz': [x1, -y0]})

    slab(-9.5, 9.5, -15.5, -2.5, note='forecourt pad (under the canopy)', g=C.fore)
    for x in (-4.75, 0.0, 4.75):
        g.box(x - 0.012, x + 0.012, -15.45, -2.55, SLAB, SLAB + 0.004, '#dkgrey', faces='+z')
    for y in (-11.9, -6.1):
        g.box(-9.45, 9.45, y - 0.012, y + 0.012, SLAB, SLAB + 0.004, '#dkgrey', faces='+z')
    slab(-7.2, 7.2, 1.2, 6.7, note='parking pad in front of the shop')
    slab(-6.8, 6.8, 6.7, 9.0, top=FZ, note='shop sidewalk / porch')
    slab(-26.3, -11.7, 2.5, 8.0, note='garage apron', g=C.yard_garage)
    slab(3.3, 5.4, 18.0, 19.3, top=FZ, sub=None, note='shop back door landing')
    # kerb ramp in front of the shop door
    gs = C.yard_shop
    gs.extrude([(5.6, SLAB), (6.7, SLAB), (6.7, FZ)], -0.9, 0.9, 'concrete', axis='x')
    L.ramp((0, 5.6, SLAB), (0, 6.7, FZ), 1.8, 'concrete', note='kerb ramp to the shop door')
    # wheel stops
    for xc in (-5.1, -2.3, 2.3, 5.1):
        gs.extrude([(6.02, SLAB), (6.34, SLAB), (6.29, SLAB + 0.12), (6.07, SLAB + 0.12)], xc - 0.9, xc + 0.9, 'concrete', axis='x')
    # pump islands
    for x0, x1 in ((-6.5, -0.7), (0.7, 6.5)):
        out = rrect(x0, x1, ISLAND_Y - 0.6, ISLAND_Y + 0.6, 0.6, seg=5)
        g.prism(out, SLAB - 0.02, ISL, '#paint_worn_y', bevel=0.025, caps=(False, False))
        g.cap([(x, y, ISL) for x, y in inset(out, 0.025)], 'concrete')
        col(x0, x1, ISLAND_Y - 0.6, ISLAND_Y + 0.6, 0, ISL)
        L.floor(x0 + 0.2, x1 - 0.2, ISLAND_Y - 0.58, ISLAND_Y + 0.58, ISL, 'concrete', note='pump island')
        for xe in (x0 + 0.22, x1 - 0.22):       # protective hoops
            y0, y1, h = ISLAND_Y - 0.36, ISLAND_Y + 0.36, 0.85
            pts = [(xe, y0, ISL - 0.05), (xe, y0, ISL + h - 0.12), (xe, y0 + 0.04, ISL + h - 0.035), (xe, y0 + 0.12, ISL + h),
                   (xe, y1 - 0.12, ISL + h), (xe, y1 - 0.04, ISL + h - 0.035), (xe, y1, ISL + h - 0.12), (xe, y1, ISL - 0.05)]
            g.tube(pts, 0.045, '#safety', n=8)
            colc(xe, ISLAND_Y, ISL, 0.12, 0.8, h)


# ----------------------------------------------------------------------------- canopy + pumps
def canopy(C):
    g = C.canopy
    X0, X1, Y0, Y1 = CAN
    ZS = CAN_CLEAR; F0, F1 = 4.5, 5.5
    for cx in (-6.0, -1.2, 1.2, 6.0):
        g.rbox(cx - 0.15, cx + 0.15, ISLAND_Y - 0.15, ISLAND_Y + 0.15, ISL, ZS + 0.2, 0.035, '#white', seg=2)
        g.rbox(cx - 0.19, cx + 0.19, ISLAND_Y - 0.19, ISLAND_Y + 0.19, ISL + 0.02, ISL + 1.25, 0.04, '#brand_green', seg=2, bevel=0.02)
        g.box(cx - 0.25, cx + 0.25, ISLAND_Y - 0.25, ISLAND_Y + 0.25, ISL, ISL + 0.025, '#dksteel')
        for bx in (-0.21, 0.21):
            for by in (-0.21, 0.21):
                g.cyl(cx + bx, ISLAND_Y + by, ISL + 0.025, ISL + 0.05, 0.018, '#galv', n=6)
        g.box(cx - 0.2, cx + 0.2, ISLAND_Y - 0.2, ISLAND_Y + 0.2, ZS - 0.12, ZS, '#white')          # capital
        colc(cx, ISLAND_Y, 0, 0.4, 0.4, ZS)
    # soffit with panel seams and recessed lights
    g.box(X0 + 0.08, X1 - 0.08, Y0 + 0.08, Y1 - 0.08, ZS, ZS + 0.06, '#white', faces='-z', sub=1.15)
    for x in np.arange(X0 + 0.6, X1 - 0.3, 0.6):
        g.box(x - 0.008, x + 0.008, Y0 + 0.1, Y1 - 0.1, ZS - 0.004, ZS, '#ltgrey', faces='-z')
    for fx in (-4.4, 0.0, 4.4):
        for fy in (-11.2, -6.8):
            g.box(fx - 0.37, fx + 0.37, fy - 0.37, fy + 0.37, ZS - 0.035, ZS, '#ltgrey', skip='+z')
            g.label('emit_canopy', 'sw_white', (fx, fy, ZS - 0.035), (0, 0, -1), 0.62, 0.62, off=0.002)

    def band(z0, z1, mat, t=0.1, grow=0.0):
        g.box(X0 - grow, X1 + grow, Y0 - grow, Y0 + t, z0, z1, mat)
        g.box(X0 - grow, X1 + grow, Y1 - t, Y1 + grow, z0, z1, mat)
        g.box(X0 - grow, X0 + t, Y0 + t, Y1 - t, z0, z1, mat)
        g.box(X1 - t, X1 + grow, Y0 + t, Y1 - t, z0, z1, mat)
    band(F0, F0 + 0.16, '#brand_green', grow=0.012)
    band(F0 + 0.16, F0 + 0.2, '#brand_amber', grow=0.012)
    band(F0 + 0.2, F1, '#cream')
    band(F1, F1 + 0.03, '#ltgrey', t=0.16, grow=0.025)
    g.box(X0 + 0.1, X1 - 0.1, Y0 + 0.1, Y1 - 0.1, F1 - 0.36, F1 - 0.3, 'corrugated', faces='+z')
    # lit brand boxes
    g.box(-2.0, 2.0, Y0 - 0.05, Y0, F0 + 0.23, F0 + 0.97, '#white', skip='+y', labels={'-y': ('emit_canopy', 'canopy_brand')})
    g.box(-2.0, 2.0, Y1, Y1 + 0.05, F0 + 0.23, F0 + 0.97, '#white', skip='-y', labels={'+y': ('emit_canopy', 'canopy_brand')})
    yc = (Y0 + Y1) / 2
    g.box(X1, X1 + 0.05, yc - 0.37, yc + 0.37, F0 + 0.23, F0 + 0.97, '#white', skip='-x', labels={'+x': ('emit_canopy', 'canopy_logo')})
    g.box(X0 - 0.05, X0, yc - 0.37, yc + 0.37, F0 + 0.23, F0 + 0.97, '#white', skip='+x', labels={'-x': ('emit_canopy', 'canopy_logo')})
    g.label('signs', 'clearance', (X0, yc - 2.4, F0 + 0.6), (-1, 0, 0), 2.4, 0.3)
    g.label('signs', 'clearance', (X1, yc + 2.4, F0 + 0.6), (1, 0, 0), 2.4, 0.3)
    # rain pipe, hanging sign, column signs, extinguishers
    g.tube([(-5.79, ISLAND_Y + 0.1, ZS), (-5.79, ISLAND_Y + 0.1, 0.5), (-5.72, ISLAND_Y + 0.2, 0.34)], 0.04, '#ltgrey', n=6)
    for sx in (-0.7, 0.7):
        g.rod((sx, ISLAND_Y, ZS), (sx, ISLAND_Y, 4.15), 0.012, '#dksteel', n=4)
    g.box(-0.85, 0.85, ISLAND_Y - 0.02, ISLAND_Y + 0.02, 3.66, 4.15, '#brand_green',
          labels={'-y': ('signs', 'self_serve'), '+y': ('signs', 'self_serve')})
    for cx, s in ((-6.0, -1), (6.0, 1)):
        g.label('signs', 'no_smoking', (cx, ISLAND_Y - 0.19, 1.95), (0, -1, 0), 0.3, 0.4)
        g.label('signs', 'no_smoking', (cx, ISLAND_Y + 0.19, 1.95), (0, 1, 0), 0.3, 0.4)
    for cx, s in ((-1.2, 1), (1.2, -1)):
        with g.at(cx + s * 0.25, ISLAND_Y, 1.25):
            g.cyl(0, 0, 0, 0.38, 0.065, '#red_gloss', n=8)
            g.cyl(0, 0, 0.38, 0.45, 0.025, '#dksteel', n=6)
            g.box(-0.02, 0.02, -0.09, 0.0, 0.42, 0.46, '#black')
    # island furniture: bin + squeegee bucket + towel dispenser
    for bx in (-3.6, 3.6):
        with g.at(bx, ISLAND_Y, ISL):
            g.rbox(-0.22, 0.22, -0.22, 0.22, 0, 0.82, 0.05, '#dkgreen', seg=2, bevel=0.02)
            g.box(-0.16, 0.16, -0.225, -0.215, 0.56, 0.7, '#black', faces='-y')
            g.box(-0.16, 0.16, 0.215, 0.225, 0.56, 0.7, '#black', faces='+y')
            g.box(0.22, 0.42, -0.12, 0.12, 0.3, 0.56, '#black')
            g.rod((0.3, 0.0, 0.5), (0.36, 0.05, 1.05), 0.012, '#yellow', n=5)
            g.box(0.24, 0.4, 0.03, 0.07, 1.03, 1.07, '#black')
            g.rbox(-0.03, 0.03, -0.03, 0.03, 0.82, 1.3, 0.008, '#galv', seg=1)
            g.rbox(-0.16, 0.16, -0.07, 0.07, 1.3, 1.66, 0.02, '#ltgrey', seg=1)
            g.box(-0.1, 0.1, -0.075, -0.07, 1.33, 1.36, '#paper', faces='-y')
        colc(bx, ISLAND_Y, ISL, 0.6, 0.5, 1.0)
    L.light('canopy_1', (-3.4, ISLAND_Y, ZS - 0.35), 'canopy', color=(0.93, 0.97, 1.0), intensity=1.0, rng=16.0)
    L.light('canopy_2', (3.4, ISLAND_Y, ZS - 0.35), 'canopy', color=(0.93, 0.97, 1.0), intensity=1.0, rng=16.0)


def pump(C, n, x, facing):
    g = C.canopy
    rz = 0.0 if facing < 0 else 180.0
    diesel = n == 4
    with g.at(x, ISLAND_Y, ISL, rz=rz):
        g.box(-0.46, 0.46, -0.28, 0.28, 0, 0.07, '#dkgrey')
        g.rbox(-0.43, 0.43, -0.25, 0.25, 0.07, 0.98, 0.03, '#cream', seg=2)
        g.rbox(-0.436, 0.436, -0.256, 0.256, 0.5, 0.58, 0.032, '#brand_green', seg=2, caps=(False, False))
        for k in range(5):
            for sy, f in ((-0.2545, '-y'), (0.2545, '+y')):
                g.box(-0.3, 0.3, sy - 0.004, sy + 0.004, 0.14 + k * 0.055, 0.17 + k * 0.055, '#dkgrey', faces=f)
        g.rbox(-0.45, 0.45, -0.27, 0.27, 0.98, 1.80, 0.04, '#brand_green', seg=2, bevel=0.03)
        g.label('signs', 'pump_face', (0, -0.27, 1.38), (0, -1, 0), 0.6, 0.8)
        g.label('signs', 'pump_back', (0, 0.27, 1.38), (0, 1, 0), 0.6, 0.8)
        g.box(-0.05, 0.05, -0.04, 0.04, 1.80, 1.87, '#dksteel')
        g.rbox(-0.42, 0.42, -0.07, 0.07, 1.87, 2.17, 0.02, '#cream', seg=1)
        for sy in (-1, 1):
            g.label('signs', f'pump_num_{n}', (-0.26 * -sy, sy * 0.07, 2.02), (0, sy, 0), 0.24, 0.24)
            if diesel:
                g.label('signs', 'diesel_tag', (0.12 * -sy, sy * 0.07, 2.02), (0, sy, 0), 0.44, 0.18)
        g.box(0.45, 0.535, -0.17, -0.03, 1.24, 1.5, '#dkgrey')            # nozzle boot
        g.box(0.45, 0.5, -0.15, -0.05, 1.02, 1.24, '#dksteel')
        g.box(0.44, 0.5, 0.09, 0.19, 1.6, 1.72, '#dksteel')               # hose outlet
        hose = [(0.47, 0.14, 1.66), (0.57, 0.15, 1.66), (0.66, 0.15, 1.5), (0.7, 0.13, 1.05), (0.69, 0.06, 0.6),
                (0.65, -0.03, 0.42), (0.6, -0.09, 0.5), (0.575, -0.1, 0.75), (0.57, -0.1, 0.99)]
        g.tube(hose, 0.017, '#rubber', n=6)
        ix = g._w([(0.62, -0.1, 1.2)])[0]
    # nozzle (separate node so the game can hide / attach it)
    gn = Geo()
    with gn.at(x, ISLAND_Y, ISL, rz=rz):
        grip = '#plastic_g' if diesel else '#plastic_r'
        gn.rod((0.57, -0.1, 0.98), (0.57, -0.1, 1.03), 0.022, '#steel', n=6)
        gn.rbox(0.548, 0.592, -0.128, -0.072, 1.03, 1.17, 0.012, grip, seg=1)
        gn.tube([(0.57, -0.13, 1.04), (0.57, -0.175, 1.06), (0.57, -0.175, 1.16), (0.57, -0.13, 1.19)], 0.006, '#steel', n=4)
        gn.box(0.562, 0.578, -0.155, -0.13, 1.07, 1.15, '#dksteel')
        gn.box(0.542, 0.598, -0.134, -0.066, 1.17, 1.235, '#alu')
        gn.tube([(0.57, -0.1, 1.235), (0.566, -0.1, 1.3), (0.545, -0.1, 1.37), (0.5, -0.1, 1.41)], 0.013, '#alu', n=6)
        o = gn._w([(0.57, -0.1, 1.1)])[0]
    gn.build(f'nozzle_{n}', origin=tuple(o), rz=rz)
    gd = Geo()
    with gd.at(x, ISLAND_Y, ISL, rz=rz):
        gd.label('screen_pump', 'full', (0, -0.27, 1.528), (0, -1, 0), 0.44, 0.235, off=0.008)
        od = gd._w([(0, -0.278, 1.528)])[0]
    gd.build(f'pump_display_{n}', origin=tuple(od), rz=rz)
    colc(x, ISLAND_Y, ISL, 0.95, 0.6, 2.0)
    stop = (x, ISLAND_Y + facing * 2.25, SLAB)
    heading = 90.0 if facing < 0 else -90.0
    L.anchor(f'pump_{n}', tuple(ix), pump=n, fuel='diesel' if diesel else 'gasoline')
    L.spawn(f'fuel_{n}', stop, heading, note=f'vehicle stop for pump {n}')
    C.pumps.append({'pump': n, 'fuel': 'diesel' if diesel else 'gasoline', 'position': L.game((x, ISLAND_Y, ISL)),
                    'faces': 'south' if facing < 0 else 'north', 'nozzle_node': f'nozzle_{n}', 'nozzle_position': L.game(o),
                    'anchor_node': f'ix_pump_{n}', 'display_node': f'pump_display_{n}',
                    'vehicle_stop': L.game(stop), 'vehicle_heading_deg': heading, 'spawn_node': f'spawn_fuel_{n}'})


# ----------------------------------------------------------------------------- pylon, lamps, yard props
def pylon(C):
    g = C.pylon; px, py = 34.0, -20.0
    g.box(px - 0.8, px + 0.8, py - 1.8, py + 1.8, -0.2, 0.4, 'concrete', skip='-z')
    for sy in (-1.1, 1.1):
        g.rbox(px - 0.13, px + 0.13, py + sy - 0.13, py + sy + 0.13, 0.4, 7.46, 0.03, '#dkgreen', seg=2)
        g.box(px - 0.22, px + 0.22, py + sy - 0.22, py + sy + 0.22, 0.4, 0.43, '#dksteel')
    z = 1.75
    for nm in ('pylon_tab_2', 'pylon_tab_1'):
        g.box(px - 0.14, px + 0.14, py - 1.25, py + 1.25, z, z + 0.57, '#offwhite', labels={'+x': ('emit_sign', nm), '-x': ('emit_sign', nm)})
        z += 0.61
    g.box(px - 0.16, px + 0.16, py - 1.3, py + 1.3, z, z + 2.6, '#black')
    gp = Geo()
    gp.label('screen_prices', 'full', (px + 0.16, py, z + 1.3), (1, 0, 0), 2.5, 2.5, off=0.006)
    gp.label('screen_prices', 'full', (px - 0.16, py, z + 1.3), (-1, 0, 0), 2.5, 2.5, off=0.006)
    gp.build('price_sign', origin=(px, py, z + 1.3))
    C.extra['price_sign'] = {'node': 'price_sign', 'material': 'screen_prices', 'position': L.game((px, py, z + 1.3)),
                             'faces': 'east and west, 2.5 x 2.5 m each, UV 0-1 per face'}
    z += 2.64
    g.box(px - 0.18, px + 0.18, py - 1.25, py + 1.25, z, z + 1.82, '#brand_green', labels={'+x': ('emit_sign', 'pylon_head'), '-x': ('emit_sign', 'pylon_head')})
    g.box(px - 0.22, px + 0.22, py - 1.31, py + 1.31, z + 1.82, z + 1.9, '#dkgreen')
    colc(px, py, 0, 1.6, 3.6, 0.4)
    colc(px, py, 0.4, 0.4, 2.7, 7.5)
    L.light('sign', (px, py, 4.3), 'sign', color=(1.0, 0.93, 0.8), intensity=0.6, rng=14.0)
    for sy in (-1.1, 1.1):
        decal(C, 'rust_2', (px + 0.13, py + sy, 1.05), (1, 0, 0), 0.24, 1.3)
        decal(C, 'rust_3', (px - 0.13, py + sy, 1.05), (-1, 0, 0), 0.24, 1.3)


def lamp_post(C, lid, x, y, rz):
    """Street light; the arm points to local -Y."""
    g = C.lamps.setdefault(lid, Geo())
    with g.at(x, y, 0, rz=rz):
        g.cyl(0, 0, -0.1, 0.45, 0.28, 'concrete', n=12)
        g.cyl(0, 0, 0.45, 0.48, 0.2, '#dksteel', n=8)
        g.cyl(0, 0, 0.48, 7.2, 0.085, '#galv', n=10, r1=0.055)
        g.box(-0.07, 0.07, -0.1, -0.08, 0.75, 1.0, '#dksteel')
        g.tube([(0, 0, 7.1), (0, -0.25, 7.5), (0, -0.8, 7.72), (0, -1.5, 7.78)], 0.04, '#galv', n=6)
        g.rbox(-0.16, 0.16, -2.15, -1.45, 7.68, 7.84, 0.06, '#ltgrey', seg=2, bevel=0.03)
        g.label('emit_yard', 'sw_warm', (0, -1.82, 7.68), (0, 0, -1), 0.24, 0.5, off=0.003)
        p = g._w([(0, -1.82, 7.6)])[0]
    colc(x, y, 0, 0.5, 0.5, 7.2)
    L.light(lid, tuple(p), 'yard', color=(1.0, 0.86, 0.62), intensity=0.9, rng=24.0, type='spot', direction=(0, 0, -1), angle_deg=130.0)


def air_point(C):
    g = C.yard_shop; x, y = 10.6, 3.0
    g.box(x - 0.9, x + 0.9, y - 0.8, y + 0.8, -0.2, 0.08, 'concrete', skip='-z')
    with g.at(x, y, 0.08):
        g.rbox(-0.06, 0.06, -0.06, 0.06, 0, 1.0, 0.015, '#galv', seg=1)
        g.rbox(-0.28, 0.28, -0.16, 0.16, 0.95, 1.68, 0.03, '#blue', seg=2, bevel=0.02)
        g.label('signs', 'air_sign', (0, -0.16, 1.39), (0, -1, 0), 0.44, 0.44)
        g.rod((0.14, -0.16, 1.06), (0.14, -0.185, 1.06), 0.055, '#white', n=10)
        g.rod((-0.12, -0.16, 1.06), (-0.12, -0.2, 1.06), 0.03, '#chrome', n=8)
        g.rod((-0.28, 0, 1.45), (-0.4, 0, 1.47), 0.012, '#dksteel', n=5)
        for k in range(4):
            xk = -0.33 - k * 0.022
            g.tube([(xk, 0.2 * math.cos(a), 1.26 + 0.2 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 13)], 0.012, '#red', n=5, caps=(False, False))
        g.tube([(-0.36, 0.0, 1.06), (-0.34, -0.1, 0.6), (-0.3, -0.16, 0.25), (-0.2, -0.3, 0.03), (0.1, -0.42, 0.02)], 0.012, '#red', n=5)
        g.tube([(0.5, 0.1, 0), (0.5, 0.1, 0.72), (0.5, 0.02, 0.78), (0.5, -0.06, 0.74)], 0.02, '#copper', n=6)
        g.box(0.47, 0.53, 0.07, 0.13, 0.78, 0.84, '#red')
        g.cyl(0.5, -0.3, 0, 0.27, 0.13, '#plastic_bl', n=10, r1=0.16, caps=(True, False))
        ix = g._w([(0, -0.2, 1.4)])[0]
    colc(x, y + 0.08, 0, 0.7, 0.45, 1.75)
    L.anchor('air_main', tuple(ix), note='air / water point')
    decal(C, 'stain_big', (x + 0.3, y - 0.4, 0.08), (0, 0, 1), 1.3, 1.1, rot=20)


def dumpster(C, x, y, rz):
    g = C.yard_shop
    with g.at(x, y, 0, rz=rz):
        g.extrude([(-0.6, 0.12), (0.6, 0.12), (0.6, 1.35), (-0.6, 1.1)], -1.0, 1.0, 'rusty_green', axis='x')
        for xx in (-1.0, -0.34, 0.34, 1.0):
            g.box(xx - 0.03, xx + 0.03, -0.635, -0.6, 0.15, 1.08, 'rusty_green')
            g.box(xx - 0.03, xx + 0.03, 0.6, 0.635, 0.15, 1.33, 'rusty_green')
        g.box(-1.03, 1.03, -0.64, -0.6, 1.04, 1.1, 'rusty_green')
        for a, b in ((-1.02, -0.01), (0.01, 1.02)):
            g.extrude([(-0.66, 1.115), (0.62, 1.378), (0.62, 1.41), (-0.66, 1.147)], a, b, '#plastic_b', axis='x')
        for sx in (-1.12, 1.0):
            g.box(sx, sx + 0.12, -0.3, 0.3, 0.6, 0.76, 'rusty_green')
        for sx in (-0.85, 0.85):
            for sy in (-0.45, 0.45):
                g.rod((sx - 0.03, sy, 0.07), (sx + 0.03, sy, 0.07), 0.07, '#rubber', n=8)
    colc(x, y, 0, 2.25, 1.3, 1.4, rz)
    a = math.radians(rz)
    decal(C, 'rust_1', (x + math.sin(a) * 0.66 - 0.4 * math.cos(a), y - math.cos(a) * 0.66 - 0.4 * math.sin(a), 0.62), (math.sin(a), -math.cos(a), 0), 0.3, 0.9)
    decal(C, 'stain_big', (x, y - 0.9, 0.0), (0, 0, 1), 2.6, 1.6)


def yard_props(C):
    g = C.yard_shop
    dumpster(C, 2.2, 20.4, 180.0)
    for k in range(3):
        pallet(g, -3.2 + (k % 2) * 0.05, 20.1, k * 0.125, rz=(k * 7) % 11 - 4)
    pallet(g, -4.5, 20.6, 0.0, rz=64)
    with g.at(-4.5, 20.6, 0.125, rz=64):
        g.box(-0.5, 0.1, -0.4, 0.2, 0, 0.4, '#card'); g.box(-0.1, 0.5, -0.1, 0.45, 0, 0.28, '#card')
    colc(-3.8, 20.3, 0, 2.6, 1.5, 0.5)
    # tyre pile and drums behind / beside the garage
    g = C.yard_garage
    for k in range(5):
        tyre(g, (-10.8 + 0.03 * (k % 2), 16.6 + 0.04 * (k % 3), 0.11 + k * 0.225), (0, 0, 1))
    tyre(g, (-10.6, 15.6, 0.34), (0.3, 1, 0.12), rim=None)
    colc(-10.8, 16.4, 0, 0.9, 1.6, 1.2)
    drum(g, -11.2, 13.6, 0.0, 'rusty'); drum(g, -10.6, 13.9, 0.0, 'rusty_green'); drum(g, -10.9, 13.0, 0.0, 'rusty', R=0.29)
    colc(-10.9, 13.5, 0, 1.1, 1.3, 0.9)
    decal(C, 'oil_2', (-10.6, 13.1, 0.0), (0, 0, 1), 1.6, 1.6, rot=40)
    # bollards protecting the shop front corners and the propane cage
    g = C.yard_shop
    for bx, by in ((6.5, 6.9), (-6.5, 6.9)):
        g.cyl(bx, by, FZ, FZ + 0.95, 0.07, '#safety', n=10)
        g.sphere((bx, by, FZ + 0.95), 0.07, '#safety', n=10, m=4, sz=0.6)
        colc(bx, by, FZ, 0.16, 0.16, 1.0)


def site_decals(C):
    rnd = random.Random(5)
    # forecourt: stains at each vehicle stop, tyre marks along both lanes, cracks
    for i, (x, f) in enumerate(PUMPS):
        decal(C, f'oil_{i % 4 + 1}', (x + rnd.uniform(-0.4, 0.4), ISLAND_Y + f * 2.2, SLAB), (0, 0, 1), 1.9, 1.7, rot=rnd.uniform(0, 360))
        decal(C, 'oil_3', (x - 0.9 * f, ISLAND_Y + f * 1.05, SLAB), (0, 0, 1), 0.9, 0.8, rot=rnd.uniform(0, 360))
    for y in (ISLAND_Y - 2.25, ISLAND_Y + 2.25):
        decal(C, 'tyre_marks', (-3.0, y, SLAB), (0, 0, 1), 1.9, 9.0, rot=90)
        decal(C, 'tyre_marks', (5.0, y + 0.1, SLAB), (0, 0, 1), 1.9, 7.0, rot=88)
    decal(C, 'crack_1', (-7.0, -4.2, SLAB), (0, 0, 1), 3.4, 1.6, rot=15)
    decal(C, 'crack_2', (6.4, -13.6, SLAB), (0, 0, 1), 3.0, 1.4, rot=-28)
    decal(C, 'stain_big', (0.2, -9.0 + 3.2, SLAB), (0, 0, 1), 3.2, 2.6, rot=70)
    decal(C, 'stain_big', (-7.6, -10.5, SLAB), (0, 0, 1), 2.6, 2.6, rot=10)
    # parking: lines, hatched aisle, stains
    for x in (-6.5, -3.7, -0.9, 0.9, 3.7, 6.5):
        decal(C, 'line_white', (x, 3.95, SLAB), (0, 0, 1), 0.12, 5.3)
    decal(C, 'hatch', (0, 2.7, SLAB), (0, 0, 1), 1.6, 2.5)
    decal(C, 'hatch', (0, 5.2, SLAB), (0, 0, 1), 1.6, 2.5)
    for i, x in enumerate((-5.1, -2.3, 2.3, 5.1)):
        decal(C, f'oil_{(i + 1) % 4 + 1}', (x + rnd.uniform(-0.3, 0.3), 5.0 + rnd.uniform(-0.4, 0.3), SLAB), (0, 0, 1), 1.3, 1.2, rot=rnd.uniform(0, 360))
    decal(C, 'crack_2', (4.4, 2.2, SLAB), (0, 0, 1), 2.8, 1.2, rot=8)
    # canopy: rust streaks below the fascia cap, grime on islands / columns
    X0, X1, Y0, Y1 = CAN
    for k in range(9):
        x = X0 + 0.8 + k * 1.45 + rnd.uniform(-0.3, 0.3)
        if abs(x) < 2.2:
            continue
        decal(C, f'rust_{k % 4 + 1}', (x, Y0, 5.12), (0, -1, 0), 0.2, 0.72)
        decal(C, f'rust_{(k + 2) % 4 + 1}', (x + 0.5, Y1, 5.12), (0, 1, 0), 0.2, 0.72)
    for k in range(4):
        y = Y0 + 1.0 + k * 1.9
        if abs(y - (Y0 + Y1) / 2) < 0.6:
            continue
        decal(C, f'leak_{k % 2 + 1}', (X0, y, 5.1), (-1, 0, 0), 0.4, 0.75)
        decal(C, f'leak_{(k + 1) % 2 + 1}', (X1, y + 0.4, 5.1), (1, 0, 0), 0.4, 0.75)
    for cx in (-6.0, -1.2, 1.2, 6.0):
        decal(C, 'rust_4', (cx, ISLAND_Y - 0.15, 3.9), (0, -1, 0), 0.22, 1.2)
        decal(C, 'grime_band', (cx, ISLAND_Y - 0.19, ISL + 0.22), (0, -1, 0), 0.38, 0.42)
        decal(C, 'grime_band', (cx, ISLAND_Y + 0.19, ISL + 0.22), (0, 1, 0), 0.38, 0.42)
