# Wild Horizons — chalet: doors, windows, fitted furniture, fixtures and gameplay markers.
import math

import numpy as np
from mathutils import Matrix, Vector

from chalet_lib import Builder, empty, facing_rot
from chalet_plan import (S, FL, HX0, HX1, HY0, HY1, IX0, IX1, IY0, IY1, PLATE, CEIL, RIDGE_Y, RIDGE_Z, PXE0, PXE1, PXW0, PXW1,
                         PY0, PY1, GX0, GX1, GY0, GY1, GIX0, GIX1, GIY0, GIY1, GS, GPLATE, GRIDGE_Y, GRIDGE_Z, PL, PLP, DECK_Z,
                         D_ROUGH, DH, OPEN, WIN, GARAGE_DOOR_H, E_POSTS, E_PW, E_TRANSOM, PORCH, house_under, garage_under,
                         col, floor, ramp)

WARM = (1.0, 0.80, 0.56)
COOL = (0.90, 0.95, 1.0)
KEYMAP = (
    {'+x': '+x', '-x': '-x', '+y': '+y', '-y': '-y', '+z': '+z', '-z': '-z'},
    {'+x': '+y', '-x': '-y', '+y': '-x', '-y': '+x', '+z': '+z', '-z': '-z'},
    {'+x': '-x', '-x': '+x', '+y': '-y', '-y': '+y', '+z': '+z', '-z': '-z'},
    {'+x': '-y', '-x': '+y', '+y': '+x', '-y': '-x', '+z': '+z', '-z': '-z'},
)


def T(x, y, z):
    return Matrix.Translation((x, y, z))


def RZ(deg):
    return Matrix.Rotation(math.radians(deg), 4, 'Z')


def frame(origin, ang=0.0):
    """Local frame: x along the front (to the right seen from the wall), y outward, z up."""
    return T(*origin) @ RZ(ang)


def lbox(B, M, x0, y0, z0, x1, y1, z1, mat, mats=None, skip='', grain=None, **kw):
    R = M.to_3x3()
    c, s = R[0][0], R[1][0]
    if abs(R[2][2] - 1) < 1e-6 and (abs(abs(c) - 1) < 1e-6 or abs(abs(s) - 1) < 1e-6):
        k = round(math.atan2(s, c) / (math.pi / 2)) % 4
        km = KEYMAP[k]
        p0, p1 = M @ Vector((x0, y0, z0)), M @ Vector((x1, y1, z1))
        skip2 = ''.join(km[skip[i:i + 2]] for i in range(0, len(skip), 2))
        mats2 = {km.get(a, a): b for a, b in (mats or {}).items()}
        g2 = grain
        if grain in ('x', 'y') and k % 2 == 1:
            g2 = 'y' if grain == 'x' else 'x'
        B.box(p0.x, p0.y, p0.z, p1.x, p1.y, p1.z, mat, mats=mats2, skip=skip2, grain=g2, **kw)
    else:
        ctr = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
        B.box(x0, y0, z0, x1, y1, z1, mat, mats=mats, skip=skip, grain=grain, M=M @ Matrix.Translation(ctr), **kw)


def lcyl(B, M, p0, p1, r, mat, **kw):
    B.cyl(M @ Vector(p0), M @ Vector(p1), r, mat, **kw)


def lpt(M, p):
    return tuple(M @ Vector(p))


def lcol(M, x0, y0, z0, x1, y1, z1):
    a, b = M @ Vector((x0, y0, z0)), M @ Vector((x1, y1, z1))
    col(min(a.x, b.x), min(a.y, b.y), min(a.z, b.z), max(a.x, b.x), max(a.y, b.y), max(a.z, b.z))


def ldir(M, d):
    v = M.to_3x3() @ Vector((d[0], d[1], 0))
    return (round(v.x, 6), round(v.y, 6))


def ffix(B, pts, mat, out, **kw):
    p = [Vector(q) for q in pts]
    n = Vector((0, 0, 0))
    for i in range(len(p)):
        a, b = p[i], p[(i + 1) % len(p)]
        n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
    if n.dot(Vector(out)) < 0:
        p.reverse()
    B.face([tuple(q) for q in p], mat, **kw)


def P(axis, s, b, z):
    return (s, b, z) if axis == 'x' else (b, s, z)


def wbox(B, axis, s0, b0, z0, s1, b1, z1, mat, **kw):
    if axis == 'x':
        B.box(s0, b0, z0, s1, b1, z1, mat, **kw)
    else:
        B.box(b0, s0, z0, b1, s1, z1, mat, **kw)


# ---------------------------------------------------------------------------------------------
# markers
# ---------------------------------------------------------------------------------------------

def ix(name, pos, user_dir):
    empty('ix_' + name, pos, rot=(0, 0, facing_rot(user_dir)))
    S.ix.append(dict(name='ix_' + name, pos=list(pos), dir=list(user_dir)))


def spawn(name, pos, face_dir, **props):
    empty('spawn_' + name, pos, rot=(0, 0, facing_rot(face_dir)), props=props, display='ARROWS')
    S.spawns.append(dict(name='spawn_' + name, pos=list(pos), dir=list(face_dir), **props))


def marker(name, pos):
    empty(name, pos)
    S.misc.append((name, tuple(pos)))


def light(lid, pos, group, intensity, rng, color=WARM, kind='point', rot=(0, 0, 0)):
    name = 'light_' + lid
    empty(name, pos, rot=rot, props={'type': kind, 'color': list(color), 'intensity': float(intensity), 'range': float(rng), 'group': group},
          display='SPHERE', size=0.08)
    S.lights.append(dict(name=name, pos=list(pos), type=kind, color=list(color), intensity=intensity, range=rng, group=group))


def switch(group, pos, normal):
    """Wall switch plate; pos on the wall face, normal = unit direction into the room."""
    B = S.B['fit']
    n = Vector((normal[0], normal[1], 0))
    t = Vector((n.y, -n.x, 0))
    M = Matrix((t, n, Vector((0, 0, 1)))).transposed().to_4x4()
    M = Matrix.Translation(pos) @ M
    lbox(B, M, -0.042, 0.0, -0.042, 0.042, 0.009, 0.042, 'plastic_white', skip='-y', bevel=0.003)
    lbox(B, M, -0.016, 0.009, -0.026, 0.016, 0.014, 0.026, 'plastic_white', skip='-y')
    p = Vector(pos) + n * 0.02
    empty('switch_' + group, tuple(p), rot=(0, 0, facing_rot(normal)), display='CUBE', size=0.04)
    S.switches.append(dict(name='switch_' + group, pos=list(p), dir=list(normal), group=group))


def socket(pos, normal):
    B = S.B['fit']
    n = Vector((normal[0], normal[1], 0))
    t = Vector((n.y, -n.x, 0))
    M = Matrix.Translation(pos) @ Matrix((t, n, Vector((0, 0, 1)))).transposed().to_4x4()
    lbox(B, M, -0.042, 0.0, -0.042, 0.042, 0.009, 0.042, 'plastic_white', skip='-y', bevel=0.003)
    lcyl(B, M, (0, 0.009, 0), (0, 0.011, 0), 0.022, 'plastic_black', n=10, caps=(False, True))


# ---------------------------------------------------------------------------------------------
# doors
# ---------------------------------------------------------------------------------------------

def new_dyn(name, origin, props):
    B = Builder(name, lm=None, static=False, coll='dynamic')
    B.origin = tuple(origin)
    B.props = dict(props)
    return B


def lever(B, M, x, yface, sgn, z, mat='steel'):
    lcyl(B, M, (x, yface, z), (x, yface + sgn * 0.010, z), 0.026, mat, n=10, caps=(sgn < 0, sgn > 0))
    lcyl(B, M, (x, yface, z), (x, yface + sgn * 0.052, z), 0.009, mat, n=6, caps=(False, False))
    lbox(B, M, x - 0.115, yface + sgn * 0.044 - 0.008, z - 0.009, x + 0.012, yface + sgn * 0.044 + 0.008, z + 0.009, mat, bevel=0.003)


def door_leaf(name, hinge, ang, w, h, open_angle, style='panel', t=0.042, mat='timber_light', z0=0.0, kind='swing'):
    """Leaf built in world space (rest = closed), node origin on the hinge axis.
    Local frame: x from the hinge to the latch, body on the side it does NOT open to."""
    B = new_dyn(name, hinge, {'open_angle': float(open_angle), 'kind': kind})
    M = frame(hinge, ang)
    y0, y1 = (-t, 0.0) if open_angle > 0 else (0.0, t)
    if style in ('panel', 'front'):
        m2 = 'timber'
        lbox(B, M, 0.0, y0, z0, w, y1, h, mat if style == 'panel' else 'boards', grain='z')
        rails = ((0.0, 0.105, z0, h, 'z'), (w - 0.105, w, z0, h, 'z'), (0.105, w - 0.105, z0, z0 + 0.20, 'x'),
                 (0.105, w - 0.105, h - 0.125, h, 'x'), (0.105, w - 0.105, 0.94, 1.06, 'x'))
        for (ya, yb, sk) in ((y0 - 0.009, y0, '+y'), (y1, y1 + 0.009, '-y')):
            for (xa, xb, za, zb, g) in rails:
                lbox(B, M, xa, ya, za, xb, yb, zb, m2 if style == 'panel' else 'timber', grain=g, skip=sk)
        lever(B, M, w - 0.062, y0 - 0.009, -1, 1.0, 'steel' if style == 'panel' else 'metal_black')
        lever(B, M, w - 0.062, y1 + 0.009, 1, 1.0, 'steel' if style == 'panel' else 'metal_black')
        if style == 'front':
            ext = -1 if open_angle > 0 else 1          # exterior side of the leaf
            ye = y0 - 0.009 if ext < 0 else y1 + 0.009
            for zc in (0.32, h - 0.32):                 # strap hinges
                lbox(B, M, 0.0, min(ye, ye + ext * 0.006), zc - 0.03, 0.42, max(ye, ye + ext * 0.006), zc + 0.03, 'metal_black')
            lbox(B, M, w - 0.10, min(ye, ye + ext * 0.004), 0.90, w - 0.03, max(ye, ye + ext * 0.004), 1.14, 'metal_black')
    elif style == 'glazed':
        for (xa, xb, za, zb, g) in ((0.0, 0.11, z0, h, 'z'), (w - 0.11, w, z0, h, 'z'), (0.11, w - 0.11, z0, z0 + 0.24, 'x'),
                                    (0.11, w - 0.11, h - 0.12, h, 'x'), (0.11, w - 0.11, 1.03, 1.075, 'x')):
            lbox(B, M, xa, y0, za, xb, y1, zb, mat, grain=g)
        ym = (y0 + y1) / 2
        B.quad(lpt(M, (0.11, ym, z0 + 0.24)), lpt(M, (w - 0.11, ym, z0 + 0.24)), lpt(M, (w - 0.11, ym, h - 0.12)), lpt(M, (0.11, ym, h - 0.12)), 'glass')
        lever(B, M, w - 0.055, y0, -1, 1.0, 'metal_black')
        lever(B, M, w - 0.055, y1, 1, 1.0, 'metal_black')
    elif style == 'flat':
        lbox(B, M, 0.002, y0, z0, w - 0.002, y1, h, mat, bevel=0.004)
    elif style == 'glass':
        ym = (y0 + y1) / 2
        B.quad(lpt(M, (0.02, ym, z0)), lpt(M, (w - 0.02, ym, z0)), lpt(M, (w - 0.02, ym, h)), lpt(M, (0.02, ym, h)), 'glass')
        for (xa, xb, za, zb) in ((0.0, 0.02, z0, h), (w - 0.02, w, z0, h), (0.02, w - 0.02, z0, z0 + 0.02), (0.02, w - 0.02, h - 0.02, h)):
            lbox(B, M, xa, ym - 0.012, za, xb, ym + 0.012, zb, 'chrome')
    S.doors.append(dict(name=name, hinge=list(hinge), leaf_dir_deg=ang, open_angle=open_angle, kind=kind, width=w, height=h))
    return B, M, (y0, y1)


def bar_handle(B, M, x, y, z0, z1, mat='steel', sgn=1):
    """Vertical bar handle standing off the face y (toward sgn)."""
    lcyl(B, M, (x, y + sgn * 0.03, z0), (x, y + sgn * 0.03, z1), 0.007, mat, n=6)
    for z in (z0 + 0.02, z1 - 0.02):
        lcyl(B, M, (x, y, z), (x, y + sgn * 0.03, z), 0.005, mat, n=5, caps=(False, False))


def hbar_handle(B, M, x0, x1, y, z, mat='steel', sgn=1):
    lcyl(B, M, (x0, y + sgn * 0.028, z), (x1, y + sgn * 0.028, z), 0.006, mat, n=6)
    for x in (x0 + 0.015, x1 - 0.015):
        lcyl(B, M, (x, y, z), (x, y + sgn * 0.028, z), 0.005, mat, n=5, caps=(False, False))


def door_frame(B, axis, s0, s1, b0, b1, zf, mat='timber', casing=(True, True), h=DH, threshold=True):
    j = D_ROUGH
    wbox(B, axis, s0 - j, b0 - 0.006, zf, s0, b1 + 0.006, zf + h, mat, grain='z')
    wbox(B, axis, s1, b0 - 0.006, zf, s1 + j, b1 + 0.006, zf + h, mat, grain='z')
    wbox(B, axis, s0 - j, b0 - 0.006, zf + h, s1 + j, b1 + 0.006, zf + h + j, mat, grain='long')
    for k, (bf, sg) in enumerate(((b0, -1), (b1, 1))):
        if not casing[k]:
            continue
        a, c = sorted((bf, bf + sg * 0.02))
        wbox(B, axis, s0 - j - 0.075, a, zf, s0 - j, c, zf + h + j + 0.075, mat, grain='z')
        wbox(B, axis, s1 + j, a, zf, s1 + j + 0.075, c, zf + h + j + 0.075, mat, grain='z')
        wbox(B, axis, s0 - j, a, zf + h + j, s1 + j, c, zf + h + j + 0.075, mat, grain='long')
    if threshold:
        wbox(B, axis, s0, b0 - 0.004, zf - 0.02, s1, b1 + 0.004, zf + 0.006, mat, grain='long')


def build_doors():
    Bw, Be, Bg = S.B['west'], S.B['east'], S.B['garage']
    o = OPEN
    lw, lh = 0.894, 2.04
    # front door (south wall), opens inward
    s0, s1 = o['front']
    door_frame(Bw, 'x', s0, s1, HY0, IY0, FL)
    door_leaf('door_front', (s0 + 0.003, IY0, FL + 0.008), 0, lw, lh, 95, 'front', t=0.05)
    # bathroom / bedroom doors (open into the rooms, north)
    s0, s1 = o['bathroom']
    door_frame(Bw, 'x', s0, s1, PY0, PY1, FL)
    door_leaf('door_bathroom', (s0 + 0.003, PY1, FL + 0.008), 0, lw, lh, 90, 'panel')
    s0, s1 = o['bedroom']
    door_frame(Bw, 'x', s0, s1, PY0, PY1, FL)
    door_leaf('door_bedroom', (s0 + 0.003, PY1, FL + 0.008), 0, lw, lh, 90, 'panel')
    # house -> garage (opens into the garage)
    s0, s1 = o['garage_inner']
    door_frame(Bw, 'y', s0, s1, HX0, IX0, FL)
    door_leaf('door_garage_inner', (HX0, s0 + 0.003, FL + 0.008), 90, lw, lh, 90, 'panel')
    # entrance -> kitchen: plain cased opening
    s0, s1 = o['entrance_kitchen']
    wbox(Bw, 'y', s0, PXW0 - 0.004, FL - 0.02, s1, PXW1 + 0.004, FL + 0.006, 'timber', grain='long')
    for (bf, sg) in ((PXW0, -1), (PXW1, 1)):
        a, c = sorted((bf, bf + sg * 0.02))
        wbox(Bw, 'y', s0 - 0.08, a, FL, s0, c, FL + 2.23, 'timber', grain='z')
        wbox(Bw, 'y', s1, a, FL, s1 + 0.08, c, FL + 2.23, 'timber', grain='z')
        wbox(Bw, 'y', s0, a, FL + 2.15, s1, c, FL + 2.23, 'timber', grain='long')
    # deck door (glazed, opens outward) in the first bay of the east wall
    s0, s1 = o['deck']
    ya, yb = E_POSTS[0] + E_PW / 2, E_POSTS[1] - E_PW / 2
    Be.box(IX1 - 0.02, ya, FL, HX1 + 0.02, s0, FL + DH, 'timber', grain='z')
    Be.box(IX1 - 0.02, s1, FL, HX1 + 0.02, yb, FL + DH, 'timber', grain='z')
    Be.box(IX1 - 0.02, ya, FL + DH, HX1 + 0.02, yb, E_TRANSOM[0], 'timber', grain='y')
    door_leaf('door_deck', (HX1, s0 + 0.003, FL + 0.008), 90, lw, lh, -95, 'glazed', t=0.05, mat='timber')
    # garage sectional door (lifts straight up behind the gable wall)
    y0, y1 = o['garage']
    xg0, xg1 = GIX0 + 0.012, GIX0 + 0.062
    B = new_dyn('garage_door', ((xg0 + xg1) / 2, (y0 + y1) / 2, GS), {'kind': 'lift', 'travel': 1.95})
    n = 4
    ph = (GARAGE_DOOR_H + 0.03) / n
    for i in range(n):
        B.box(xg0, y0 - 0.06, GS + 0.004 + i * ph, xg1, y1 + 0.06, GS + (i + 1) * ph - 0.004, 'garage_paint', bevel=0.008)
        for k in range(4):                           # pressed panels on the outside
            ya = y0 + 0.08 + k * (y1 - y0 - 0.10) / 4
            yb = ya + (y1 - y0 - 0.10) / 4 - 0.06
            B.box(xg0 - 0.006, ya, GS + i * ph + 0.07, xg0, yb, GS + (i + 1) * ph - 0.07, 'garage_paint', skip='+x', bevel=0.004)
    B.box(xg0 - 0.03, (y0 + y1) / 2 - 0.09, GS + 0.62, xg0 - 0.006, (y0 + y1) / 2 + 0.09, GS + 0.66, 'metal_black')
    B.box(xg1, (y0 + y1) / 2 - 0.09, GS + 0.62, xg1 + 0.03, (y0 + y1) / 2 + 0.09, GS + 0.66, 'metal_black')
    S.doors.append(dict(name='garage_door', hinge=[(xg0 + xg1) / 2, (y0 + y1) / 2, GS], kind='lift', travel=1.95,
                        width=y1 - y0, height=GARAGE_DOOR_H))
    for yy in (y0 - 0.09, y1 + 0.05):                 # guide rails
        Bg.box(GIX0, yy, GS, GIX0 + 0.07, yy + 0.04, GS + 3.95, 'steel')


# ---------------------------------------------------------------------------------------------
# windows
# ---------------------------------------------------------------------------------------------

def window(wid, B, axis, s0, s1, b_out, b_in, z0, z1, lights=1, dyn=None, glass='glass', trim_in='timber', shutters=0):
    """Framed window in a wall opening. dyn: {pane_index: (node_name, hinge 'lo'|'hi', angle)}."""
    Bgl = S.B['glass']
    sgn = 1 if b_in > b_out else -1          # +1: the room is toward +b
    lin = 0.045
    lo, hi = sorted((b_out - sgn * 0.02, b_in + sgn * 0.012))
    wbox(B, axis, s0, lo, z0, s0 + lin, hi, z1, 'timber', grain='z')
    wbox(B, axis, s1 - lin, lo, z0, s1, hi, z1, 'timber', grain='z')
    wbox(B, axis, s0 + lin, lo, z0, s1 - lin, hi, z0 + lin, 'timber', grain='long')
    wbox(B, axis, s0 + lin, lo, z1 - lin, s1 - lin, hi, z1, 'timber', grain='long')
    # exterior casing + sill
    a, c = sorted((b_out, b_out - sgn * 0.022))
    wbox(B, axis, s0 - 0.09, a, z0 - 0.02, s0, c, z1 + 0.09, 'timber', grain='z')
    wbox(B, axis, s1, a, z0 - 0.02, s1 + 0.09, c, z1 + 0.09, 'timber', grain='z')
    wbox(B, axis, s0, a, z1, s1, c, z1 + 0.09, 'timber', grain='long')
    a, c = sorted((b_out, b_out - sgn * 0.065))
    wbox(B, axis, s0 - 0.11, a, z0 - 0.055, s1 + 0.11, c, z0 - 0.02, 'timber', grain='long')
    wbox(B, axis, s0, a, z0 - 0.02, s1, c, z0, 'timber', grain='long')
    # interior stool + casing
    a, c = sorted((b_in, b_in + sgn * 0.075))
    wbox(B, axis, s0 - 0.075, a, z0 - 0.035, s1 + 0.075, c, z0, 'timber_light', grain='long', bevel=0.006)
    a, c = sorted((b_in, b_in + sgn * 0.016))
    wbox(B, axis, s0 - 0.075, a, z0, s0, c, z1 + 0.075, trim_in, grain='z')
    wbox(B, axis, s1, a, z0, s1 + 0.075, c, z1 + 0.075, trim_in, grain='z')
    wbox(B, axis, s0, a, z1, s1, c, z1 + 0.075, trim_in, grain='long')
    # sashes
    bm = (b_out + b_in) / 2
    sw = 0.042
    a0, a1 = s0 + lin, s1 - lin
    c0, c1 = z0 + lin, z1 - lin
    rec = dict(name='window_' + wid, sill=z0, head=z1, s0=s0, s1=s1, axis=axis, opening=[])
    for i in range(lights):
        pa, pb = a0 + (a1 - a0) * i / lights, a0 + (a1 - a0) * (i + 1) / lights
        d = (dyn or {}).get(i)
        if d is None:
            for (xa, xb, za, zb, g) in ((pa, pa + sw, c0, c1, 'z'), (pb - sw, pb, c0, c1, 'z'), (pa + sw, pb - sw, c0, c0 + sw, 'long'), (pa + sw, pb - sw, c1 - sw, c1, 'long')):
                wbox(B, axis, xa, bm - 0.022, za, xb, bm + 0.022, zb, 'timber_light', grain=g)
            Bgl.quad(P(axis, pa + sw, bm, c0 + sw), P(axis, pb - sw, bm, c0 + sw), P(axis, pb - sw, bm, c1 - sw), P(axis, pa + sw, bm, c1 - sw), glass)
        else:
            name, side, angle = d
            hs = pa if side == 'lo' else pb
            bh = bm + sgn * 0.022
            hinge = P(axis, hs, bh, c0)
            ang = (0 if side == 'lo' else 180) + (0 if axis == 'x' else 90)
            oa = sgn * angle * (1 if side == 'lo' else -1)
            if axis == 'y':
                oa = -oa
            Bd = new_dyn(name, hinge, {'open_angle': float(oa), 'kind': 'swing'})
            M = frame(hinge, ang)
            ya, yb = (-0.044, 0.0) if oa > 0 else (0.0, 0.044)
            w, h = pb - pa, c1 - c0
            for (xa, xb, za, zb, g) in ((0.002, sw, 0.002, h - 0.002, 'z'), (w - sw, w - 0.002, 0.002, h - 0.002, 'z'), (sw, w - sw, 0.002, sw, 'x'), (sw, w - sw, h - sw, h - 0.002, 'x')):
                lbox(Bd, M, xa, ya, za, xb, yb, zb, 'timber_light', grain=g)
            ym = (ya + yb) / 2
            Bd.quad(lpt(M, (sw, ym, sw)), lpt(M, (w - sw, ym, sw)), lpt(M, (w - sw, ym, h - sw)), lpt(M, (sw, ym, h - sw)), glass)
            yi = yb if oa > 0 else ya                     # room-side face
            si = 1 if oa > 0 else -1
            lbox(Bd, M, w - 0.034, min(yi, yi + si * 0.02), h / 2 - 0.05, w - 0.012, max(yi, yi + si * 0.02), h / 2 + 0.05, 'steel', bevel=0.003)
            S.windows.append(dict(name=name, hinge=list(hinge), leaf_dir_deg=ang, open_angle=oa, kind='swing', width=w, height=h))
            rec['opening'].append(name)
    S.window_frames.append(rec)
    # shutters folded open against the wall (exterior)
    if shutters:
        wsh = (s1 - s0) / (2 if shutters == 2 else 1)
        a, c = sorted((b_out - sgn * 0.024, b_out - sgn * 0.05))
        sides = (-1, 1) if shutters == 2 else ((1,) if shutters == 1 else (-1,))
        for sd in sides:
            xa = s0 - 0.10 - wsh if sd < 0 else s1 + 0.10
            wbox(B, axis, xa, a, z0, xa + wsh, c, z1, 'shutter', grain='z')
            a2, c2 = sorted((b_out - sgn * 0.05, b_out - sgn * 0.066))
            for zc in (z0 + 0.14, z1 - 0.14):
                wbox(B, axis, xa + 0.02, a2, zc - 0.045, xa + wsh - 0.02, c2, zc + 0.045, 'shutter', grain='long')
            a3, c3 = sorted((b_out, b_out - sgn * 0.024))
            hx = xa + wsh - 0.03 if sd < 0 else xa
            for zc in (z0 + 0.14, z1 - 0.14):
                wbox(B, axis, hx, a3, zc - 0.02, hx + 0.03, c3, zc + 0.02, 'metal_black')


def curtains(B, axis, s0, s1, b_in, sgn, ztop, zbot, mat='fabric_curtain', panel=0.30):
    br = b_in + sgn * 0.10
    B.cyl(P(axis, s0 - 0.28, br, ztop), P(axis, s1 + 0.28, br, ztop), 0.011, 'metal_black', n=6)
    for s in (s0 - 0.24, s1 + 0.24):
        B.cyl(P(axis, s, b_in, ztop), P(axis, s, br, ztop), 0.008, 'metal_black', n=5, caps=(False, False))
    out = P(axis, 0, sgn, 0)
    for (sa, sb) in ((s0 - 0.20, s0 - 0.20 + panel), (s1 + 0.20 - panel, s1 + 0.20)):
        n = 7
        pts = [(sa + (sb - sa) * i / n, br + (0.028 if i % 2 else -0.028)) for i in range(n + 1)]
        ch = B.new_chart()
        run = 0.0
        for i in range(n):
            (sA, bA), (sB, bB) = pts[i], pts[i + 1]
            L = math.hypot(sB - sA, bB - bA)
            quad = [P(axis, sA, bA, zbot), P(axis, sB, bB, zbot), P(axis, sB, bB, ztop - 0.012), P(axis, sA, bA, ztop - 0.012)]
            luv = [(run, 0.0), (run + L, 0.0), (run + L, ztop - zbot), (run, ztop - zbot)]
            p = [Vector(q) for q in quad]
            nrm = (p[1] - p[0]).cross(p[2] - p[0])
            if nrm.dot(Vector(out)) < 0:
                quad.reverse()
                luv.reverse()
            sz = 0.16 if mat == 'gingham' else 1.0
            B.face(quad, mat, chart=ch, luv=luv, uv=[(u / sz, v / sz) for u, v in luv], smooth=True)
            run += L


def build_windows():
    Bw, Be, Bg = S.B['west'], S.B['east'], S.B['garage']
    S.window_frames = []
    W = WIN

    def zz(k, zf=FL):
        return zf + W[k][3], zf + W[k][4]
    # south wall (exterior -y, rooms +y)
    window('entrance', Bw, 'x', W['entrance'][1], W['entrance'][2], HY0, IY0, *zz('entrance'), shutters=1)
    window('kitchen', Bw, 'x', W['kitchen'][1], W['kitchen'][2], HY0, IY0, *zz('kitchen'), lights=2, shutters=2, trim_in='timber_light')
    window('kitchen2', Bw, 'x', W['kitchen2'][1], W['kitchen2'][2], HY0, IY0, *zz('kitchen2'), shutters=2, trim_in='timber_light')
    window('living_casement', Be, 'x', W['living'][1], W['living'][2], HY0, IY0, *zz('living'), dyn={0: ('window_living', 'lo', 80)}, shutters=2)
    window('living_fixed', Be, 'x', W['living_fix'][1], W['living_fix'][2], HY0, IY0, *zz('living_fix'), lights=2)
    # north wall (exterior +y, rooms -y)
    window('bathroom', Bw, 'x', W['bathroom'][1], W['bathroom'][2], HY1, IY1, *zz('bathroom'), glass='glass_frosted', shutters=-1, trim_in='timber_light')
    window('bedroom_pair', Bw, 'x', W['bedroom'][1], W['bedroom'][2], HY1, IY1, *zz('bedroom'), lights=2, dyn={1: ('window_bedroom', 'hi', 80)}, shutters=2)
    window('living_north', Be, 'x', W['living_n'][1], W['living_n'][2], HY1, IY1, *zz('living_n'), shutters=1)
    # garage
    window('garage_north', Bg, 'x', W['garage_n'][1], W['garage_n'][2], GY1, GIY1, *zz('garage_n', GS), lights=2, trim_in='timber_light')
    window('garage_south', Bg, 'x', W['garage_s'][1], W['garage_s'][2], GY0, GIY0, *zz('garage_s', GS), lights=2, trim_in='timber_light')
    # curtains
    F = S.B['fit']
    curtains(F, 'x', W['living'][1], W['living_fix'][2], IY0, 1, FL + 2.30, FL + 0.55)
    curtains(F, 'x', W['bedroom'][1], W['bedroom'][2], IY1, -1, FL + 2.25, FL + 0.70, mat='fabric_green')
    curtains(F, 'x', W['living_n'][1], W['living_n'][2], IY1, -1, FL + 2.25, FL + 0.70, panel=0.24)
    curtains(F, 'x', W['kitchen'][1], W['kitchen'][2], IY0, 1, FL + 2.22, FL + 1.52, mat='gingham', panel=0.34)
    curtains(F, 'x', W['kitchen2'][1], W['kitchen2'][2], IY0, 1, FL + 2.22, FL + 1.52, mat='gingham', panel=0.26)


# ---------------------------------------------------------------------------------------------
# small shared fixtures
# ---------------------------------------------------------------------------------------------

def radiator(M, w, h=0.55, z0=0.14):
    """Panel radiator; local frame: wall at y=0, y into the room, x centred."""
    B = S.B['fit']
    lbox(B, M, -w / 2, 0.035, z0, w / 2, 0.095, z0 + h, 'enamel_white', bevel=0.008)
    n = int(w / 0.07)
    for i in range(n):
        x = -w / 2 + 0.035 + (w - 0.07) * i / max(1, n - 1)
        lbox(B, M, x - 0.012, 0.095, z0 + 0.04, x + 0.012, 0.101, z0 + h - 0.04, 'enamel_white', skip='-y')
    lbox(B, M, -w / 2 + 0.05, 0.0, z0 + h - 0.12, -w / 2 + 0.09, 0.035, z0 + h - 0.08, 'enamel_white', skip='-y+y')
    lbox(B, M, w / 2 - 0.09, 0.0, z0 + h - 0.12, w / 2 - 0.05, 0.035, z0 + h - 0.08, 'enamel_white', skip='-y+y')
    lcyl(B, M, (w / 2 + 0.03, 0.065, 0.0), (w / 2 + 0.03, 0.065, z0 + 0.06), 0.009, 'chrome', n=6, caps=(False, False))
    lcyl(B, M, (w / 2 - 0.02, 0.065, z0 + 0.06), (w / 2 + 0.07, 0.065, z0 + 0.06), 0.014, 'plastic_white', n=8)
    lcol(M, -w / 2, 0.0, 0.0, w / 2, 0.10, z0 + h)


def pendant(x, y, ztop, zshade, group, r=0.20, h=0.20, cone=True):
    B = S.B['fit']
    B.cyl((x, y, ztop), (x, y, ztop - 0.03), 0.05, 'metal_black', n=10, caps=(False, True))
    B.cyl((x, y, ztop - 0.03), (x, y, zshade + h), 0.006, 'metal_black', n=5, caps=(False, False))
    if cone:
        B.cyl((x, y, zshade + h), (x, y, zshade), 0.055, 'metal_black', n=20, r1=r, caps=(True, False))
        B.cyl((x, y, zshade + 0.004), (x, y, zshade), r - 0.012, 'emit_' + group, n=20, caps=(False, True))
    else:
        B.cyl((x, y, zshade + h), (x, y, zshade), r, 'emit_' + group, n=24, caps=(True, True))
        B.cyl((x, y, zshade + h + 0.012), (x, y, zshade + h), r + 0.006, 'metal_black', n=24, caps=(True, False))
        B.cyl((x, y, zshade), (x, y, zshade - 0.012), r + 0.006, 'metal_black', n=24, caps=(False, False))


def ceiling_lamp(x, y, zc, group, r=0.17):
    B = S.B['fit']
    B.cyl((x, y, zc), (x, y, zc - 0.025), r, 'enamel_white', n=20, caps=(False, False))
    B.cyl((x, y, zc - 0.025), (x, y, zc - 0.085), r - 0.01, 'emit_' + group, n=20, r1=r * 0.62, caps=(False, True))


def wall_lantern(pos, normal, group):
    """Outdoor lantern on a bracket; returns the bulb position."""
    B = S.B['fit']
    n = Vector((normal[0], normal[1], 0))
    t = Vector((n.y, -n.x, 0))
    M = Matrix.Translation(pos) @ Matrix((t, n, Vector((0, 0, 1)))).transposed().to_4x4()
    lbox(B, M, -0.05, 0.0, -0.10, 0.05, 0.012, 0.10, 'metal_black', skip='-y')
    lbox(B, M, -0.012, 0.012, 0.06, 0.012, 0.15, 0.085, 'metal_black')
    lbox(B, M, -0.065, 0.085, -0.13, 0.065, 0.215, 0.06, 'emit_' + group)
    for (xa, ya) in ((-0.07, 0.08), (0.056, 0.08), (-0.07, 0.206), (0.056, 0.206)):
        lbox(B, M, xa, ya, -0.135, xa + 0.014, ya + 0.014, 0.06, 'metal_black')
    lbox(B, M, -0.085, 0.065, 0.06, 0.085, 0.235, 0.075, 'metal_black')
    lbox(B, M, -0.05, 0.10, 0.075, 0.05, 0.20, 0.11, 'metal_black')
    lbox(B, M, -0.075, 0.075, -0.15, 0.075, 0.225, -0.13, 'metal_black')
    return lpt(M, (0.0, 0.15, -0.03))


def picture(M, w, h, index, frame_mat='timber'):
    """Framed picture; local frame: wall at y=0, centred on x / z."""
    B = S.B['fit']
    fw = 0.035
    for (xa, xb, za, zb) in ((-w / 2, -w / 2 + fw, -h / 2, h / 2), (w / 2 - fw, w / 2, -h / 2, h / 2),
                             (-w / 2 + fw, w / 2 - fw, -h / 2, -h / 2 + fw), (-w / 2 + fw, w / 2 - fw, h / 2 - fw, h / 2)):
        lbox(B, M, xa, 0.0, za, xb, 0.028, zb, frame_mat, skip='-y')
    u0, u1 = index / 3.0 + 0.004, (index + 1) / 3.0 - 0.004
    pts = [lpt(M, (w / 2 - fw, 0.012, -h / 2 + fw)), lpt(M, (-w / 2 + fw, 0.012, -h / 2 + fw)),
           lpt(M, (-w / 2 + fw, 0.012, h / 2 - fw)), lpt(M, (w / 2 - fw, 0.012, h / 2 - fw))]
    B.face(pts, 'pictures', uv=[(u0, 0.0), (u1, 0.0), (u1, 1.0), (u0, 1.0)])


def books(M, x0, x1, z0, depth=0.20, seed=0):
    """Row of books standing on a shelf; local y=0 is the shelf front edge, books sit behind it."""
    B = S.B['fit']
    rng = np.random.default_rng(seed)
    x = x0
    while x < x1 - 0.08:
        w = min(float(rng.uniform(0.10, 0.34)), x1 - x)
        h = float(rng.uniform(0.19, 0.27))
        lbox(B, M, x, -depth, z0, x + w, -0.015, z0 + h, 'paper', mats={'+y': 'spines', '+x': 'spines', '-x': 'spines'}, skip='-y-z',
             uvoff=(float(rng.uniform(0, 1.6)), -(M.translation.z + z0)))
        x += w + (0.0 if rng.random() < 0.7 else float(rng.uniform(0.03, 0.10)))


# ---------------------------------------------------------------------------------------------
# kitchen
# ---------------------------------------------------------------------------------------------

def build_kitchen():
    B = S.B['fit']
    M = T(0, IY0, FL)
    cp, cd = 'cabinet_paint', 'cabinet_dark'

    def front(x0, x1, za, zb, drawer, yf=0.58, hinge_left=True):
        lbox(B, M, x0 + 0.003, yf, za + 0.003, x1 - 0.003, yf + 0.018, zb - 0.003, cp, skip='-y', bevel=0.004)
        if drawer:
            xm = (x0 + x1) / 2
            hbar_handle(B, M, xm - 0.08, xm + 0.08, yf + 0.018, zb - 0.065)
        else:
            xh = x1 - 0.045 if hinge_left else x0 + 0.045
            if zb > 1.2:
                bar_handle(B, M, xh, yf + 0.018, za + 0.05, za + 0.19)
            else:
                bar_handle(B, M, xh, yf + 0.018, zb - 0.20, zb - 0.06)

    def base(x0, x1, kind):
        ztop = 0.69 if kind == 'sink' else 0.86
        lbox(B, M, x0, 0.0, 0.10, x1, 0.58, ztop, cp, skip='-y-z')
        lbox(B, M, x0, 0.0, 0.0, x1, 0.52, 0.10, cd, skip='-y-z+z')
        if kind == 'sink':
            lbox(B, M, x0, 0.55, 0.69, x1, 0.58, 0.86, cp, skip='-z')
        if kind == 'drawers':
            zs = (0.10, 0.36, 0.61, 0.86)
            for a, b in zip(zs[:-1], zs[1:]):
                front(x0, x1, a, b, True)
        else:
            n = 2 if x1 - x0 > 0.65 else 1
            for i in range(n):
                front(x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n, 0.10, 0.86, False, hinge_left=(i == 0))
    base(-0.38, 0.42, 'drawers')
    base(0.42, 1.72, 'sink')
    base(1.72, 2.22, 'door')
    base(2.92, 3.62, 'door')
    lbox(B, M, 3.62, 0.0, 0.0, 3.64, 0.58, 0.86, cp, skip='-x-y-z')
    # worktop (around the sink bowl)
    wt = 'timber_light'
    for (xa, ya, xb, yb) in ((-0.38, 0.0, 0.75, 0.62), (0.75, 0.0, 1.45, 0.15), (0.75, 0.50, 1.45, 0.62), (1.45, 0.0, 2.22, 0.62), (2.92, 0.0, 3.65, 0.62)):
        lbox(B, M, xa, ya, 0.86, xb, yb, 0.90, wt, grain='x', skip='-z' if ya == 0.0 and yb == 0.62 and xa != 0.75 else '')
    B.inner_box(0.75, IY0 + 0.15, FL + 0.71, 1.45, IY0 + 0.50, FL + 0.90, 'steel')
    B.cyl((1.10, IY0 + 0.325, FL + 0.71), (1.10, IY0 + 0.325, FL + 0.713), 0.03, 'metal_black', n=10, caps=(False, True))
    # tap
    B.cyl((1.10, IY0 + 0.075, FL + 0.90), (1.10, IY0 + 0.075, FL + 1.17), 0.016, 'chrome', n=10, caps=(False, True))
    B.cyl((1.10, IY0 + 0.075, FL + 1.15), (1.10, IY0 + 0.29, FL + 1.19), 0.012, 'chrome', n=8)
    B.cyl((1.10, IY0 + 0.285, FL + 1.19), (1.10, IY0 + 0.285, FL + 1.14), 0.013, 'chrome', n=8, caps=(False, True))
    B.box(1.14, IY0 + 0.06, FL + 0.94, 1.21, IY0 + 0.09, FL + 0.955, 'chrome')
    marker('water_sink_kitchen', (1.10, IY0 + 0.285, FL + 1.13))
    ix('sink_kitchen', (1.10, IY0 + 0.33, FL + 0.95), (0, 1))
    # range cooker
    lbox(B, M, 2.225, 0.0, 0.0, 2.915, 0.60, 0.90, 'metal_black', skip='-y-z')
    lbox(B, M, 2.25, 0.60, 0.14, 2.89, 0.616, 0.72, 'steel', skip='-y', bevel=0.004)
    lbox(B, M, 2.33, 0.616, 0.30, 2.81, 0.619, 0.60, 'plastic_black', skip='-y')
    hbar_handle(B, M, 2.31, 2.83, 0.616, 0.675)
    lbox(B, M, 2.225, 0.60, 0.75, 2.915, 0.612, 0.90, 'steel', skip='-y')
    for i in range(5):
        lcyl(B, M, (2.31 + 0.13 * i, 0.612, 0.825), (2.31 + 0.13 * i, 0.64, 0.825), 0.021, 'plastic_black', n=10, caps=(False, True))
    lbox(B, M, 2.225, 0.0, 0.90, 2.915, 0.60, 0.915, 'cast_iron', skip='-z')
    for (bx, by, br) in ((2.40, 0.17, 0.075), (2.74, 0.17, 0.095), (2.40, 0.44, 0.095), (2.74, 0.44, 0.075)):
        lcyl(B, M, (bx, by, 0.915), (bx, by, 0.925), br, 'metal_black', n=16, caps=(False, True))
        lcyl(B, M, (bx, by, 0.925), (bx, by, 0.932), br * 0.5, 'soot', n=12, caps=(False, True))
    lbox(B, M, 2.225, 0.0, 0.915, 2.915, 0.025, 1.02, 'steel', skip='-y-z')
    ix('stove_hob', (2.57, IY0 + 0.35, FL + 0.95), (0, 1))
    # hood
    lbox(B, M, 2.22, 0.0, 1.55, 2.92, 0.50, 1.63, 'steel', skip='-y', bevel=0.006)
    lbox(B, M, 2.42, 0.0, 1.63, 2.72, 0.30, CEIL - FL, 'steel', skip='-y+z-z')
    # upper cabinets
    for (xa, xb) in ((-0.38, 0.42), (1.78, 2.22)):
        lbox(B, M, xa, 0.0, 1.45, xb, 0.34, 2.20, cp, skip='-y')
        n = 2 if xb - xa > 0.65 else 1
        for i in range(n):
            front(xa + (xb - xa) * i / n, xa + (xb - xa) * (i + 1) / n, 1.45, 2.20, False, yf=0.34, hinge_left=(i == 0))
    lbox(B, M, -1.08, 0.0, 1.92, -0.38, 0.58, 2.20, cp, skip='-y')
    front(-1.08, -0.38, 1.92, 2.20, True, yf=0.58)
    # tiles
    for (xa, xb, zb) in ((-0.38, 0.425, 1.45), (0.425, 1.775, 1.06), (1.775, 2.975, 1.45), (2.975, 3.64, 1.06)):
        lbox(B, M, xa, 0.0, 0.90, xb, 0.008, zb, 'tile_white', skip='-y-z')
    socket((-0.05, IY0 + 0.008, FL + 1.18), (0, 1))
    socket((1.95, IY0 + 0.008, FL + 1.18), (0, 1))
    # coffee machine
    lbox(B, M, -0.10, 0.10, 0.90, 0.14, 0.42, 0.925, 'plastic_black', bevel=0.005, skip='-z')
    lbox(B, M, -0.10, 0.10, 0.925, 0.14, 0.20, 1.22, 'plastic_black', skip='-z+z')
    lbox(B, M, -0.10, 0.10, 1.22, 0.14, 0.40, 1.31, 'plastic_black', bevel=0.008)
    lbox(B, M, -0.085, 0.40, 1.235, 0.125, 0.404, 1.295, 'steel', skip='-y')
    lcyl(B, M, (0.02, 0.31, 1.22), (0.02, 0.31, 1.13), 0.07, 'plastic_black', n=14, r1=0.05, caps=(False, True))
    lcyl(B, M, (0.02, 0.31, 0.927), (0.02, 0.31, 1.07), 0.072, 'coffee', n=16, caps=(False, False))
    lcyl(B, M, (0.02, 0.31, 1.07), (0.02, 0.31, 1.09), 0.072, 'plastic_black', n=16, r1=0.06, caps=(False, True))
    lbox(B, M, 0.095, 0.30, 0.96, 0.135, 0.32, 1.06, 'plastic_black')
    lbox(B, M, -0.07, 0.401, 1.25, -0.04, 0.408, 1.28, 'red_paint', skip='-y')
    ix('coffee_machine', (0.02, IY0 + 0.42, FL + 1.10), (0, 1))
    spawn('coffee_cup', (0.30, IY0 + 0.36, FL + 0.90), (0, 1))
    lcol(M, -0.38, 0.0, 0.0, 3.65, 0.62, 0.92)
    lcol(M, -0.38, 0.0, 1.45, 0.42, 0.34, 2.20)
    lcol(M, 1.78, 0.0, 1.45, 2.92, 0.40, 2.20)
    # fridge (body open at the front, door is a separate node)
    x0, x1, y0, y1 = -1.08, -0.38, IY0 + 0.02, IY0 + 0.68
    e = 'enamel_cream'
    B.box(x0, y0, FL, x0 + 0.04, y1, FL + 1.85, e)
    B.box(x1 - 0.04, y0, FL, x1, y1, FL + 1.85, e)
    B.box(x0 + 0.04, y0, FL + 1.80, x1 - 0.04, y1, FL + 1.85, e)
    B.box(x0 + 0.04, y0, FL, x1 - 0.04, y1, FL + 0.12, e)
    B.box(x0 + 0.04, y0, FL + 0.12, x1 - 0.04, y0 + 0.05, FL + 1.80, 'plastic_white')
    for z in (0.48, 0.80, 1.12):
        B.box(x0 + 0.04, y0 + 0.05, FL + z, x1 - 0.04, y1 - 0.06, FL + z + 0.012, 'plastic_white')
    B.box(x0 + 0.04, y0 + 0.05, FL + 1.42, x1 - 0.04, y1 - 0.01, FL + 1.45, e)
    B.box(x0 + 0.06, y0 + 0.06, FL + 0.13, x1 - 0.06, y1 - 0.08, FL + 0.38, 'plastic_white', skip='-z')
    for (bx, bz, bm_) in ((x0 + 0.14, 0.492, 'glass_frosted'), (x0 + 0.26, 0.492, 'red_paint'), (x0 + 0.45, 0.812, 'enamel_white'), (x0 + 0.20, 1.132, 'coffee')):
        B.cyl((bx, y0 + 0.25, FL + bz), (bx, y0 + 0.25, FL + bz + 0.21), 0.04, bm_, n=10, caps=(False, True))
    B.box(x0 + 0.34, y0 + 0.14, FL + 1.132, x0 + 0.56, y0 + 0.36, FL + 1.21, 'fabric_towel')
    col(x0, y0, FL, x1, y1, FL + 1.85)
    t = 0.06
    Bd, Md, _ = door_leaf('door_fridge', (x0, y1 + t, FL), 0, x1 - x0, 1.85, 90, 'flat', t=t, mat=e, z0=0.05)
    bar_handle(Bd, Md, x1 - x0 - 0.06, 0.0, 0.95, 1.45, 'chrome')
    lbox(Bd, Md, 0.05, -t - 0.045, 0.30, x1 - x0 - 0.05, -t, 0.36, 'plastic_white', skip='+y')
    lbox(Bd, Md, 0.05, -t - 0.045, 0.90, x1 - x0 - 0.05, -t, 0.96, 'plastic_white', skip='+y')
    ix('fridge_main', ((x0 + x1) / 2, y1 + t + 0.02, FL + 1.10), (0, 1))
    # wall clock (north partition of the kitchen)
    B.cyl((1.3, PY0, FL + 2.0), (1.3, PY0 - 0.035, FL + 2.0), 0.17, 'metal_black', n=24, caps=(False, True))
    B.cyl((1.3, PY0 - 0.03, FL + 2.0), (1.3, PY0 - 0.038, FL + 2.0), 0.152, 'metal_black', n=24, cap_mat='clockface', caps=(False, True))
    # pendant over the dining table
    pendant(2.7, 2.9, CEIL, FL + 1.62, 'kitchen', r=0.21, h=0.19)
    light('kitchen', (2.7, 2.9, FL + 1.60), 'kitchen', 0.9, 7.0)
    switch('kitchen', (PXW1, 1.74, FL + 1.1), (1, 0))


# ---------------------------------------------------------------------------------------------
# entrance
# ---------------------------------------------------------------------------------------------

def build_entrance():
    B = S.B['fit']
    x0 = IX0
    # boot bench
    B.box(x0, 0.95, FL + 0.44, x0 + 0.42, 2.55, FL + 0.48, 'timber_light', grain='y', bevel=0.006)
    B.box(x0 + 0.02, 0.97, FL, x0 + 0.40, 1.02, FL + 0.44, 'timber', grain='z')
    B.box(x0 + 0.02, 2.48, FL, x0 + 0.40, 2.53, FL + 0.44, 'timber', grain='z')
    B.box(x0 + 0.02, 1.02, FL + 0.03, x0 + 0.38, 2.48, FL + 0.05, 'timber', grain='y')
    col(x0, 0.95, FL, x0 + 0.42, 2.55, FL + 0.48)
    # coat rack + hat shelf
    B.box(x0, 0.95, FL + 1.58, x0 + 0.022, 2.55, FL + 1.70, 'timber', grain='y')
    for y in np.linspace(1.10, 2.40, 6):
        B.obox((x0 + 0.022, y, FL + 1.63), (x0 + 0.085, y, FL + 1.665), 0.018, 0.018, 'metal_black')
    B.box(x0, 0.95, FL + 1.80, x0 + 0.24, 2.55, FL + 1.825, 'timber_light', grain='y')
    for y in (1.05, 2.45):
        B.obox((x0 + 0.01, y, FL + 1.66), (x0 + 0.20, y, FL + 1.80), 0.02, 0.03, 'metal_black')
    B.box(x0 + 0.03, 1.14, FL + 0.80, x0 + 0.15, 1.58, FL + 1.63, 'fabric_green', bevel=0.04)
    B.box(x0 + 0.03, 1.94, FL + 0.92, x0 + 0.14, 2.36, FL + 1.63, 'fabric_plaid', bevel=0.04)
    # rifle rack
    for y in (1.33, 2.17):
        B.box(x0, y - 0.02, FL + 2.02, x0 + 0.13, y + 0.02, FL + 2.055, 'timber', grain='x')
        B.box(x0 + 0.11, y - 0.02, FL + 2.055, x0 + 0.13, y + 0.02, FL + 2.10, 'timber', grain='z')
    # doormat, map
    B.box(-2.95, IY0 + 0.10, FL, -2.05, IY0 + 0.70, FL + 0.012, 'fabric_mat', skip='-z')
    picture(frame((PXW0, 1.30, FL + 1.58), 90), 0.66, 0.48, 2)
    # gear / gun cabinet (north-east corner), door = separate node
    cx0, cx1, cy0, cy1, ch = -1.70, PXW0, 3.15, 3.95, 1.95
    g = 'locker_green'
    B.box(cx0, cy0, FL, cx1, cy0 + 0.025, FL + ch, g)
    B.box(cx0, cy1 - 0.025, FL, cx1, cy1, FL + ch, g)
    B.box(cx0, cy0 + 0.025, FL + ch - 0.025, cx1, cy1 - 0.025, FL + ch, g)
    B.box(cx0, cy0 + 0.025, FL, cx1, cy1 - 0.025, FL + 0.06, g)
    B.box(cx1 - 0.015, cy0 + 0.025, FL + 0.06, cx1, cy1 - 0.025, FL + ch - 0.025, g)
    for z in (0.55, 1.0, 1.45):
        B.box(cx0 + 0.03, cy0 + 0.025, FL + z, cx1 - 0.015, cy1 - 0.025, FL + z + 0.018, g)
    B.box(cx0 + 0.08, cy0 + 0.10, FL + 0.078, cx0 + 0.36, cy0 + 0.42, FL + 0.30, 'fabric_plaid', bevel=0.02)       # folded blanket
    B.box(cx0 + 0.07, cy0 + 0.45, FL + 0.568, cx0 + 0.37, cy0 + 0.70, FL + 0.70, 'osb')                            # cartridge box
    col(cx0, cy0, FL, cx1, cy1, FL + ch)
    t = 0.03
    Bd, Md, _ = door_leaf('door_cabinet', (cx0 - t, cy0, FL), 90, cy1 - cy0, ch, 95, 'flat', t=t, mat=g, z0=0.02)
    bar_handle(Bd, Md, cy1 - cy0 - 0.06, 0.0, 0.95, 1.15, 'steel')
    lbox(Bd, Md, cy1 - cy0 - 0.08, 0.0, 1.22, cy1 - cy0 - 0.04, 0.006, 1.26, 'steel', skip='-y')
    ix('storage_cabinet', (cx0 - t - 0.02, (cy0 + cy1) / 2, FL + 1.10), (-1, 0))
    ceiling_lamp(-2.5, 2.3, CEIL, 'entrance')
    light('entrance', (-2.5, 2.3, CEIL - 0.18), 'entrance', 0.75, 6.0)
    switch('entrance', (PXW0, 1.74, FL + 1.1), (-1, 0))
    switch('porch', (PXW0, 1.60, FL + 1.1), (-1, 0))


# ---------------------------------------------------------------------------------------------
# bathroom
# ---------------------------------------------------------------------------------------------

def build_bathroom():
    B = S.B['fit']
    Bgl = S.B['glass']
    sx0, sx1, sy0, sy1 = IX0, IX0 + 1.0, IY1 - 1.0, IY1
    # shower
    B.box(sx0, sy0, FL, sx1, sy1, FL + 0.06, 'ceramic', skip='-z', bevel=0.01)
    B.box(sx0, sy0 - 0.02, FL + 0.06, sx0 + 0.008, sy1, FL + 2.15, 'tile_white', skip='-x')
    B.box(sx0 + 0.008, sy1 - 0.008, FL + 0.06, sx1 + 0.02, sy1, FL + 2.15, 'tile_white', skip='+y')
    B.cyl((sx0 + 0.50, sy0 + 0.50, FL + 0.06), (sx0 + 0.50, sy0 + 0.50, FL + 0.063), 0.04, 'chrome', n=10, caps=(False, True))
    Bgl.quad((sx1, sy0, FL + 0.06), (sx1, sy1 - 0.008, FL + 0.06), (sx1, sy1 - 0.008, FL + 2.0), (sx1, sy0, FL + 2.0), 'glass')
    B.box(sx1 - 0.015, sy0 - 0.015, FL + 0.06, sx1 + 0.015, sy0 + 0.015, FL + 2.02, 'chrome')
    B.box(sx0, sy0 - 0.012, FL + 2.0, sx1 + 0.015, sy0 + 0.012, FL + 2.025, 'chrome')
    B.box(sx1 - 0.012, sy0, FL + 2.0, sx1 + 0.012, sy1, FL + 2.025, 'chrome')
    col(sx1 - 0.02, sy0, FL, sx1 + 0.02, sy1, FL + 2.0)
    col(sx0, sy0 - 0.02, FL, sx0 + 0.05, sy0 + 0.02, FL + 2.0)
    # shower column on the west wall
    yc = sy0 + 0.55
    B.cyl((sx0 + 0.04, yc, FL + 1.0), (sx0 + 0.04, yc, FL + 2.08), 0.011, 'chrome', n=8)
    B.cyl((sx0 + 0.04, yc, FL + 2.07), (sx0 + 0.30, yc, FL + 2.07), 0.010, 'chrome', n=8)
    B.cyl((sx0 + 0.30, yc, FL + 2.07), (sx0 + 0.30, yc, FL + 2.04), 0.10, 'chrome', n=16)
    B.box(sx0 + 0.008, yc - 0.07, FL + 1.02, sx0 + 0.06, yc + 0.07, FL + 1.10, 'chrome', bevel=0.008)
    B.cyl((sx0 + 0.06, yc, FL + 1.06), (sx0 + 0.10, yc, FL + 1.06), 0.022, 'chrome', n=10)
    marker('water_shower', (sx0 + 0.30, yc, FL + 2.03))
    Bs, Ms, _ = door_leaf('door_shower', (sx0 + 0.05, sy0, FL + 0.065), 0, 0.92, 1.93, -90, 'glass', t=0.012)
    bar_handle(Bs, Ms, 0.86, 0.0, 0.85, 1.15, 'chrome', sgn=-1)
    ix('shower_main', ((sx0 + sx1) / 2, sy0 - 0.03, FL + 1.2), (0, -1))
    # toilet (north wall)
    tx = -1.85
    B.box(tx - 0.19, IY1 - 0.19, FL + 0.40, tx + 0.19, IY1 - 0.01, FL + 0.80, 'ceramic', bevel=0.02)
    B.box(tx - 0.20, IY1 - 0.20, FL + 0.80, tx + 0.20, IY1, FL + 0.83, 'ceramic', bevel=0.008)
    B.cyl((tx, IY1 - 0.10, FL + 0.83), (tx, IY1 - 0.10, FL + 0.845), 0.025, 'chrome', n=10, caps=(False, True))
    B.box(tx - 0.11, IY1 - 0.58, FL, tx + 0.11, IY1 - 0.02, FL + 0.36, 'ceramic', bevel=0.03, skip='-z')
    B.cyl((tx, IY1 - 0.45, FL + 0.20), (tx, IY1 - 0.45, FL + 0.40), 0.13, 'ceramic', n=16, r1=0.19, caps=(False, False))
    B.box(tx - 0.17, IY1 - 0.42, FL + 0.30, tx + 0.17, IY1 - 0.19, FL + 0.40, 'ceramic', bevel=0.02)
    B.cyl((tx, IY1 - 0.45, FL + 0.40), (tx, IY1 - 0.45, FL + 0.425), 0.20, 'enamel_white', n=16, caps=(False, True))
    B.box(tx - 0.18, IY1 - 0.44, FL + 0.40, tx + 0.18, IY1 - 0.20, FL + 0.425, 'enamel_white')
    col(tx - 0.21, IY1 - 0.66, FL, tx + 0.21, IY1, FL + 0.83)
    ix('toilet_main', (tx, IY1 - 0.45, FL + 0.45), (0, -1))
    B.cyl((tx + 0.42, IY1, FL + 0.70), (tx + 0.42, IY1 - 0.09, FL + 0.70), 0.008, 'chrome', n=6)        # paper holder
    B.cyl((tx + 0.36, IY1 - 0.085, FL + 0.70), (tx + 0.48, IY1 - 0.085, FL + 0.70), 0.05, 'paper', n=12)
    # vanity (east wall), local frame facing west
    M = frame((PXW0, 5.40, FL), 90)
    cp = 'cabinet_paint'
    lbox(B, M, -0.45, 0.0, 0.25, 0.45, 0.48, 0.69, cp, skip='-y')
    lbox(B, M, -0.45, 0.45, 0.69, 0.45, 0.48, 0.80, cp, skip='-z')
    for (xa, xb) in ((-0.45, 0.0), (0.0, 0.45)):
        lbox(B, M, xa + 0.003, 0.48, 0.253, xb - 0.003, 0.496, 0.797, cp, skip='-y', bevel=0.004)
    bar_handle(B, M, -0.04, 0.496, 0.58, 0.72)
    bar_handle(B, M, 0.04, 0.496, 0.58, 0.72)
    for (xa, ya, xb, yb) in ((-0.47, 0.0, -0.25, 0.50), (0.25, 0.0, 0.47, 0.50), (-0.25, 0.0, 0.25, 0.10), (-0.25, 0.40, 0.25, 0.50)):
        lbox(B, M, xa, ya, 0.80, xb, yb, 0.835, 'ceramic')
    a, b = M @ Vector((-0.25, 0.10, 0.70)), M @ Vector((0.25, 0.40, 0.835))
    B.inner_box(min(a.x, b.x), min(a.y, b.y), a.z, max(a.x, b.x), max(a.y, b.y), b.z, 'ceramic')
    lcyl(B, M, (0.0, 0.25, 0.70), (0.0, 0.25, 0.703), 0.022, 'chrome', n=10, caps=(False, True))
    lcyl(B, M, (0.0, 0.05, 0.835), (0.0, 0.05, 0.97), 0.014, 'chrome', n=10, caps=(False, True))
    lcyl(B, M, (0.0, 0.05, 0.955), (0.0, 0.19, 0.975), 0.011, 'chrome', n=8)
    lcyl(B, M, (0.0, 0.185, 0.975), (0.0, 0.185, 0.94), 0.012, 'chrome', n=8, caps=(False, True))
    lbox(B, M, 0.03, 0.04, 0.87, 0.085, 0.06, 0.885, 'chrome')
    marker('water_sink_bathroom', lpt(M, (0.0, 0.185, 0.93)))
    ix('sink_bathroom', lpt(M, (0.0, 0.30, 0.90)), ldir(M, (0, 1)))
    lcol(M, -0.47, 0.0, 0.0, 0.47, 0.50, 0.84)
    lbox(B, M, 0.26, 0.10, 0.835, 0.33, 0.17, 0.95, 'glass_frosted', bevel=0.01)          # soap bottle / tumbler
    lcyl(B, M, (-0.34, 0.14, 0.835), (-0.34, 0.14, 0.93), 0.035, 'enamel_white', n=10, caps=(False, True))
    # mirror with frame + light bar
    mw, mz0, mz1 = 0.70, 1.05, 1.80
    for (xa, xb, za, zb) in ((-mw / 2 - 0.03, -mw / 2, mz0 - 0.03, mz1 + 0.03), (mw / 2, mw / 2 + 0.03, mz0 - 0.03, mz1 + 0.03),
                             (-mw / 2, mw / 2, mz0 - 0.03, mz0), (-mw / 2, mw / 2, mz1, mz1 + 0.03)):
        lbox(B, M, xa, 0.0, za, xb, 0.022, zb, 'timber_light', skip='-y')
    Bm = Builder('mirror_bathroom', lm=None, static=False, coll='chalet')
    ctr = lpt(M, (0.0, 0.012, (mz0 + mz1) / 2))
    Bm.origin = ctr
    Bm.quad(lpt(M, (mw / 2, 0.012, mz0)), lpt(M, (-mw / 2, 0.012, mz0)), lpt(M, (-mw / 2, 0.012, mz1)), lpt(M, (mw / 2, 0.012, mz1)), 'mirror', uvfit=True)
    S.special.append(dict(name='mirror_bathroom', pos=list(ctr), size=[mw, mz1 - mz0], normal=list(ldir(M, (0, 1)))))
    lbox(B, M, -0.30, 0.0, 1.90, 0.30, 0.05, 1.94, 'chrome', skip='-y')
    lbox(B, M, -0.28, 0.05, 1.895, 0.28, 0.085, 1.945, 'emit_bathroom')
    # towel radiator (west wall) + towel
    yt0, yt1 = 5.25, 5.85
    for y in (yt0, yt1):
        B.cyl((IX0 + 0.06, y, FL + 0.45), (IX0 + 0.06, y, FL + 1.65), 0.014, 'chrome', n=8)
        for z in (0.55, 1.55):
            B.cyl((IX0, y, FL + z), (IX0 + 0.06, y, FL + z), 0.008, 'chrome', n=5, caps=(False, False))
    for z in np.linspace(0.52, 1.58, 9):
        B.cyl((IX0 + 0.06, yt0, FL + z), (IX0 + 0.06, yt1, FL + z), 0.009, 'chrome', n=6, caps=(False, False))
    B.box(IX0 + 0.04, yt0 + 0.08, FL + 0.98, IX0 + 0.085, yt1 - 0.10, FL + 1.50, 'fabric_towel', bevel=0.012)
    col(IX0, yt0, FL + 0.4, IX0 + 0.09, yt1, FL + 1.65)
    # bath mat, lights
    B.box(sx1 + 0.12, sy0 - 0.75, FL, sx1 + 0.72, sy0 + 0.10, FL + 0.014, 'fabric_green', skip='-z', bevel=0.004)
    ceiling_lamp(-2.5, 5.75, CEIL, 'bathroom')
    light('bathroom', (-2.5, 5.75, CEIL - 0.18), 'bathroom', 0.8, 6.0, color=(1.0, 0.93, 0.82))
    switch('bathroom', (-2.16, PY1, FL + 1.1), (0, 1))
    socket((PXW0, 4.82, FL + 1.15), (-1, 0))


# ---------------------------------------------------------------------------------------------
# bedroom
# ---------------------------------------------------------------------------------------------

def build_bedroom():
    B = S.B['fit']
    # wardrobe on the west wall (front faces east)
    wx0, wx1, wy0, wy1, wh = PXW1, PXW1 + 0.60, 6.20, 7.60, 2.10
    m = 'timber_light'
    B.box(wx0, wy0, FL, wx1, wy0 + 0.025, FL + wh, m, grain='z')
    B.box(wx0, wy1 - 0.025, FL, wx1, wy1, FL + wh, m, grain='z')
    B.box(wx0, wy0 + 0.025, FL + wh - 0.03, wx1, wy1 - 0.025, FL + wh, m, grain='y')
    B.box(wx0, wy0 + 0.025, FL, wx1, wy1 - 0.025, FL + 0.08, m, grain='y')
    B.box(wx0, wy0 + 0.025, FL + 0.08, wx0 + 0.012, wy1 - 0.025, FL + wh - 0.03, m, grain='z')
    B.box(wx0 + 0.012, wy0 + 0.025, FL + 1.74, wx1 - 0.02, wy1 - 0.025, FL + 1.76, m, grain='y')
    B.cyl((wx0 + 0.30, wy0 + 0.025, FL + 1.66), (wx0 + 0.30, wy1 - 0.025, FL + 1.66), 0.012, 'steel', n=6, caps=(False, False))
    cols = ('fabric_green', 'fabric_plaid', 'fabric_towel', 'fabric_mat', 'fabric_curtain', 'fabric_green')
    for i, y in enumerate(np.linspace(wy0 + 0.22, wy1 - 0.25, 6)):
        ln = 0.75 + 0.2 * ((i * 7) % 3)
        B.box(wx0 + 0.06, y - 0.03, FL + 1.64 - ln, wx0 + 0.52, y + 0.03, FL + 1.63, cols[i], bevel=0.02)
    B.box(wx0 + 0.05, wy0 + 0.08, FL + 1.76, wx0 + 0.50, wy0 + 0.60, FL + 1.92, 'fabric_towel', bevel=0.02)
    B.box(wx0 + 0.08, wy1 - 0.62, FL + 0.08, wx0 + 0.48, wy1 - 0.10, FL + 0.30, 'osb')
    col(wx0, wy0, FL, wx1, wy1, FL + wh)
    t = 0.022
    dw = (wy1 - wy0) / 2
    Bd, Md, _ = door_leaf('door_wardrobe_l', (wx1 + t, wy0, FL), 90, dw, wh, -92, 'flat', t=t, mat=m, z0=0.02)
    bar_handle(Bd, Md, dw - 0.05, 0.0, 0.95, 1.15, 'metal_black', sgn=-1)
    Bd, Md, _ = door_leaf('door_wardrobe_r', (wx1 + t, wy1, FL), -90, dw, wh, 92, 'flat', t=t, mat=m, z0=0.02)
    bar_handle(Bd, Md, dw - 0.05, 0.0, 0.95, 1.15, 'metal_black', sgn=1)
    ix('storage_wardrobe', (wx1 + t + 0.02, (wy0 + wy1) / 2, FL + 1.10), (1, 0))
    # radiator, pictures, rug, lamp
    radiator(frame((2.45, IY1, FL), 180), 0.9)
    picture(frame((PXE0, 5.55, FL + 1.72), 90), 0.56, 0.44, 0)
    picture(frame((PXE0, 6.45, FL + 1.72), 90), 0.56, 0.44, 1)
    B.box(1.05, 4.95, FL, 2.45, 7.05, FL + 0.012, 'rug_b', skip='-z', grain='x', uvoff=(7.05, -1.05))
    pendant(1.7, 5.9, CEIL, FL + 2.18, 'bedroom', r=0.20, h=0.22, cone=False)
    light('bedroom', (1.7, 5.9, FL + 2.15), 'bedroom', 0.85, 7.0)
    light('bedside', (4.05, 4.85, FL + 1.02), 'bedroom', 0.35, 3.5)
    switch('bedroom', (0.36, PY1, FL + 1.1), (0, 1))
    socket((3.9, PY1, FL + 0.35), (0, 1))
    socket((0.25, IY1, FL + 0.35), (0, -1))
    # laptop on the desk (desk prop top at FL + 0.80)
    dz = FL + 0.80
    M = frame((1.02, 7.50, dz), 0)
    lbox(B, M, -0.17, -0.12, 0.0, 0.17, 0.12, 0.016, 'plastic_black', skip='-z', bevel=0.003)
    B.face([lpt(M, (-0.155, -0.105, 0.0165)), lpt(M, (0.155, -0.105, 0.0165)), lpt(M, (0.155, 0.105, 0.0165)), lpt(M, (-0.155, 0.105, 0.0165))],
           'keyboard', uv=[(0, 0), (1, 0), (1, 1), (0, 1)])
    Ml = M @ T(0, 0.12, 0.016) @ Matrix.Rotation(math.radians(-18), 4, 'X')
    lbox(B, Ml, -0.17, 0.0, 0.0, 0.17, 0.010, 0.225, 'plastic_black', bevel=0.003)
    Bs = Builder('computer_screen', lm=None, static=False, coll='chalet')
    q = [lpt(Ml, (-0.155, -0.0006, 0.012)), lpt(Ml, (0.155, -0.0006, 0.012)), lpt(Ml, (0.155, -0.0006, 0.212)), lpt(Ml, (-0.155, -0.0006, 0.212))]
    ctr = tuple(sum((Vector(v) for v in q), Vector((0, 0, 0))) / 4)
    Bs.origin = ctr
    Bs.quad(*q, 'screen_computer', uvfit=True)
    S.special.append(dict(name='computer_screen', pos=list(ctr), size=[0.31, 0.20], normal=[0, -1]))
    ix('computer_desk', ctr, (0, -1))
    ix('bed_main', (3.3, 6.0, FL + 0.62), (-1, 0))
    spawn('player_bed', (2.9, 4.78, FL), (-1, 0))


# ---------------------------------------------------------------------------------------------
# living room
# ---------------------------------------------------------------------------------------------

def build_living():
    B = S.B['fit']
    br = S.breast
    # --- wood stove -------------------------------------------------------------------------
    sx0, sx1, sy0, sy1 = 6.95, 7.65, 6.62, 7.20
    zb, zt = FL + 0.07 + 0.14, FL + 0.07 + 0.86
    ci = 'cast_iron'
    for (lx, ly) in ((sx0 + 0.05, sy0 + 0.05), (sx1 - 0.05, sy0 + 0.05), (sx0 + 0.05, sy1 - 0.05), (sx1 - 0.05, sy1 - 0.05)):
        B.cyl((lx, ly, FL + 0.07), (lx, ly, zb), 0.025, ci, n=8, r1=0.035, caps=(False, False))
    B.box(sx0, sy0, zb, sx0 + 0.035, sy1, zt, ci, mats={'+x': 'soot'})
    B.box(sx1 - 0.035, sy0, zb, sx1, sy1, zt, ci, mats={'-x': 'soot'})
    B.box(sx0 + 0.035, sy1 - 0.035, zb, sx1 - 0.035, sy1, zt, ci, mats={'-y': 'soot'})
    B.box(sx0 + 0.035, sy0, zb, sx1 - 0.035, sy1 - 0.035, zb + 0.05, ci, mats={'+z': 'ash'})
    B.box(sx0 + 0.035, sy0, zt - 0.05, sx1 - 0.035, sy1 - 0.035, zt, ci, mats={'-z': 'soot'})
    B.box(sx0 - 0.02, sy0 - 0.02, zt, sx1 + 0.02, sy1 + 0.02, zt + 0.03, ci, bevel=0.008)
    B.box(sx0 + 0.035, sy0, zb + 0.05, sx0 + 0.115, sy0 + 0.03, zt - 0.05, ci)                 # front stiles / rails
    B.box(sx1 - 0.115, sy0, zb + 0.05, sx1 - 0.035, sy0 + 0.03, zt - 0.05, ci)
    B.box(sx0 + 0.115, sy0, zb + 0.05, sx1 - 0.115, sy0 + 0.03, zb + 0.17, ci)
    B.box(sx0 + 0.115, sy0, zt - 0.13, sx1 - 0.115, sy0 + 0.03, zt - 0.05, ci)
    for (xa, xb, an) in ((7.13, 7.47, 12), (7.18, 7.50, -20)):                                   # logs in the firebox
        a = math.radians(an)
        ym = (sy0 + sy1) / 2 + 0.03
        B.cyl((xa, ym - 0.5 * math.sin(a) * (xb - xa), zb + 0.10), (xb, ym + 0.5 * math.sin(a) * (xb - xa), zb + 0.11 + (0.05 if an < 0 else 0)),
              0.045, 'bark', n=7, cap_mat='endgrain')
    xm, ym = (sx0 + sx1) / 2, sy1 - 0.16
    B.cyl((xm, ym, zt + 0.03), (xm, ym, FL + 2.05), 0.075, 'metal_black', n=14, caps=(False, False))
    B.cyl((xm, ym, FL + 2.05), (xm, br['y0'] + 0.02, FL + 2.22), 0.075, 'metal_black', n=14, caps=(False, False))
    B.cyl((xm, ym, zt + 0.03), (xm, ym, zt + 0.07), 0.09, 'metal_black', n=14, caps=(False, True))
    col(sx0, sy0, FL, sx1, sy1, zt + 0.03)
    dw_, dh_ = sx1 - sx0 - 0.23 - 0.006, zt - 0.13 - (zb + 0.17) - 0.006
    t = 0.028
    Bd, Md, _ = door_leaf('door_stove', (sx0 + 0.118, sy0 - t, zb + 0.173), 0, dw_, dh_, -110, 'none', t=t)
    for (xa, xb, za, zb_) in ((0.0, 0.05, 0.0, dh_), (dw_ - 0.05, dw_, 0.0, dh_), (0.05, dw_ - 0.05, 0.0, 0.05), (0.05, dw_ - 0.05, dh_ - 0.05, dh_)):
        lbox(Bd, Md, xa, 0.0, za, xb, t, zb_, ci)
    Bd.quad(lpt(Md, (0.05, t / 2, 0.05)), lpt(Md, (dw_ - 0.05, t / 2, 0.05)), lpt(Md, (dw_ - 0.05, t / 2, dh_ - 0.05)), lpt(Md, (0.05, t / 2, dh_ - 0.05)), 'glass')
    lcyl(Bd, Md, (dw_ - 0.025, 0.0, dh_ / 2), (dw_ - 0.025, -0.04, dh_ / 2), 0.008, 'steel', n=6, caps=(False, False))
    lcyl(Bd, Md, (dw_ - 0.025, -0.04, dh_ / 2 - 0.06), (dw_ - 0.025, -0.04, dh_ / 2 + 0.06), 0.011, 'timber_light', n=8)
    marker('fire_stove', (xm, (sy0 + sy1) / 2, zb + 0.22))
    ix('fireplace_main', (xm, sy0 - t - 0.02, zb + 0.30), (0, -1))
    # --- built-in shelving with TV niche (north wall, west of the chimney breast) -------------
    M = frame((5.54, IY1, FL), 180)            # local x: +x = world -x ; y toward the room (south)
    hw, dp = 0.92, 0.40
    tl = 'timber_light'
    lbox(B, M, -hw, 0.0, 0.0, -hw + 0.03, dp, 2.20, tl, grain='z')
    lbox(B, M, hw - 0.03, 0.0, 0.0, hw, dp, 2.20, tl, grain='z')
    lbox(B, M, -hw + 0.03, 0.0, 0.0, hw - 0.03, 0.012, 2.20, 'pine', skip='-y')
    for z in (0.52, 1.42, 1.80, 2.17):
        lbox(B, M, -hw + 0.03, 0.012, z, hw - 0.03, dp, z + 0.03, tl, grain='x')
    lbox(B, M, -hw + 0.03, 0.012, 0.0, hw - 0.03, dp - 0.02, 0.08, 'timber', skip='-z-y')
    for i in range(3):
        xa = -hw + 0.03 + (2 * hw - 0.06) * i / 3
        xb = -hw + 0.03 + (2 * hw - 0.06) * (i + 1) / 3
        lbox(B, M, xa + 0.003, dp - 0.02, 0.083, xb - 0.003, dp, 0.517, tl, grain='z', bevel=0.004, skip='-y')
        lcyl(B, M, ((xa + xb) / 2, dp, 0.42), ((xa + xb) / 2, dp + 0.022, 0.42), 0.014, 'metal_black', n=8, caps=(False, True))
    lbox(B, M, -hw + 0.03, 0.012, 0.08, hw - 0.03, dp - 0.02, 0.52, 'soot', skip='-y-z+z+y')
    books(M @ T(0, dp - 0.04, 0), -hw + 0.06, -0.10, 1.45, seed=1)
    books(M @ T(0, dp - 0.04, 0), 0.25, hw - 0.06, 1.45, seed=2)
    books(M @ T(0, dp - 0.04, 0), -hw + 0.06, 0.30, 1.83, seed=3)
    lcyl(B, M, (0.08, 0.20, 1.45), (0.08, 0.20, 1.62), 0.055, 'enamel_cream', n=12, r1=0.035, caps=(False, True))
    lbox(B, M, 0.52, 0.10, 1.83, 0.78, 0.30, 1.95, 'osb', bevel=0.004)
    lcol(M, -hw, 0.0, 0.0, hw, dp, 2.20)
    # television (own model, generic)
    tw, th, tz = 1.02, 0.60, 0.62
    lbox(B, M, -0.20, 0.14, 0.55, 0.20, 0.30, 0.565, 'plastic_black', bevel=0.004)
    lbox(B, M, -0.03, 0.20, 0.565, 0.03, 0.235, tz + 0.05, 'plastic_black')
    lbox(B, M, -tw / 2, 0.20, tz, tw / 2, 0.245, tz + th, 'plastic_black', bevel=0.006)
    Bs = Builder('tv_screen', lm=None, static=False, coll='chalet')
    q = [lpt(M, (tw / 2 - 0.018, 0.2462, tz + 0.02)), lpt(M, (-tw / 2 + 0.018, 0.2462, tz + 0.02)),
         lpt(M, (-tw / 2 + 0.018, 0.2462, tz + th - 0.018)), lpt(M, (tw / 2 - 0.018, 0.2462, tz + th - 0.018))]
    ctr = tuple(sum((Vector(v) for v in q), Vector((0, 0, 0))) / 4)
    Bs.origin = ctr
    Bs.quad(*q, 'screen_tv', uvfit=True)
    S.special.append(dict(name='tv_screen', pos=list(ctr), size=[tw - 0.036, th - 0.038], normal=[0, -1]))
    ix('tv_main', ctr, (0, -1))
    # --- window seat under the fixed south window --------------------------------------------
    B.box(6.70, IY0, FL, 8.50, IY0 + 0.50, FL + 0.40, 'timber_light', grain='x', skip='-z-y')
    for xa in (6.70, 7.30, 7.90):
        B.box(xa + 0.02, IY0 + 0.50, FL + 0.06, xa + 0.58, IY0 + 0.515, FL + 0.37, 'timber', grain='z', skip='-y', bevel=0.004)
    B.box(6.72, IY0 + 0.01, FL + 0.40, 8.48, IY0 + 0.50, FL + 0.49, 'fabric_green', bevel=0.03, skip='-z')
    B.box(6.76, IY0 + 0.03, FL + 0.49, 7.16, IY0 + 0.15, FL + 0.84, 'fabric_plaid', bevel=0.05)
    B.box(8.04, IY0 + 0.03, FL + 0.49, 8.44, IY0 + 0.15, FL + 0.84, 'fabric_curtain', bevel=0.05)
    col(6.70, IY0, FL, 8.50, IY0 + 0.50, FL + 0.49)
    # --- rug, lamps, dog bed ------------------------------------------------------------------
    B.box(4.90, 4.45, FL, 7.70, 6.25, FL + 0.012, 'rug', skip='-z', uvoff=(-4.90, -4.45))
    pendant(6.9, RIDGE_Y, RIDGE_Z - 0.26, FL + 2.30, 'living', r=0.30, h=0.26, cone=False)
    light('living', (6.9, RIDGE_Y, FL + 2.25), 'living', 1.0, 10.0)
    fx, fy = 9.30, 6.30                                                          # floor lamp
    B.cyl((fx, fy, FL), (fx, fy, FL + 0.03), 0.15, 'metal_black', n=16, caps=(False, True))
    B.cyl((fx, fy, FL + 0.03), (fx, fy, FL + 1.42), 0.012, 'metal_black', n=6, caps=(False, False))
    B.cyl((fx, fy, FL + 1.38), (fx, fy, FL + 1.66), 0.21, 'emit_living', n=20, r1=0.14, caps=(True, True))
    light('living_lamp', (fx, fy, FL + 1.50), 'living', 0.5, 5.5)
    col(fx - 0.12, fy - 0.12, FL, fx + 0.12, fy + 0.12, FL + 1.66)
    dx, dy = 8.95, 7.38                                                          # dog bed
    B.box(dx - 0.48, dy - 0.36, FL, dx + 0.48, dy + 0.36, FL + 0.10, 'fabric_plaid', bevel=0.045, skip='-z')
    B.box(dx - 0.40, dy - 0.28, FL + 0.08, dx + 0.40, dy + 0.28, FL + 0.15, 'fabric_curtain', bevel=0.035, skip='-z')
    spawn('dog', (dx, dy, FL + 0.15), (0, -1))
    ix('dogbed_main', (dx, dy, FL + 0.18), (0, -1))
    ix('sofa_main', (6.3, 4.62, FL + 0.45), (0, 1))
    radiator(frame((8.9, IY1, FL), 180), 0.8, h=0.45)
    switch('living', (PXE1 + 0.02, 4.075, FL + 1.1), (1, 0))
    switch('deck', (IX1, 1.02, FL + 1.1), (-1, 0))
    socket((5.0, IY0, FL + 0.35), (0, 1))
    socket((IX1, 7.0, FL + 0.35), (-1, 0))


# ---------------------------------------------------------------------------------------------
# garage
# ---------------------------------------------------------------------------------------------

def build_garage():
    B = S.B['fit']
    z = GS
    # landing + steps at the house door
    lx0, ly1 = -5.0, 4.05
    B.box(lx0, GIY0, z, GIX1, ly1, FL, 'timber_light', grain='x', skip='-z+x-y')
    B.box(lx0 - 0.30, GIY0, z, lx0, ly1 + 0.30, 0.18, 'timber_light', grain='y', skip='-z-y')
    B.box(lx0, ly1, z, GIX1, ly1 + 0.30, 0.18, 'timber_light', grain='x', skip='-z+x')
    floor(lx0, GIY0, GIX1 + 0.26, ly1, FL, 'wood')
    ramp((lx0 - 0.42, (GIY0 + ly1) / 2, z), (lx0, (GIY0 + ly1) / 2, FL), ly1 - GIY0, 'wood')
    ramp(((lx0 + GIX1) / 2, ly1 + 0.42, z), ((lx0 + GIX1) / 2, ly1, FL), GIX1 - lx0, 'wood')
    # workbench (north wall)
    M = frame((-6.80, GIY1, z), 180)
    hw, dp, ht = 1.40, 0.66, 0.90
    lbox(B, M, -hw, 0.0, ht - 0.05, hw, dp, ht, 'timber_light', grain='x', bevel=0.006)
    for xa in (-hw + 0.04, hw - 0.12):
        for ya in (0.04, dp - 0.12):
            lbox(B, M, xa, ya, 0.0, xa + 0.08, ya + 0.08, ht - 0.05, 'timber', grain='z', skip='-z+z')
    lbox(B, M, -hw + 0.04, 0.06, 0.18, hw - 0.04, dp - 0.06, 0.21, 'timber_light', grain='x')
    lbox(B, M, -hw + 0.12, dp - 0.10, ht - 0.14, hw - 0.12, dp - 0.06, ht - 0.05, 'timber', grain='x')
    lbox(B, M, -hw + 0.12, 0.04, ht - 0.14, hw - 0.12, 0.08, ht - 0.05, 'timber', grain='x')
    lcol(M, -hw, 0.0, 0.0, hw, dp, ht)
    # vice (generic), drawer unit under the bench
    lbox(B, M, 1.05, dp - 0.22, ht, 1.25, dp - 0.04, ht + 0.035, 'steel', bevel=0.004)
    lbox(B, M, 1.09, dp - 0.19, ht + 0.035, 1.21, dp - 0.10, ht + 0.15, 'garage_paint', bevel=0.006)
    lbox(B, M, 1.07, dp - 0.06, ht + 0.035, 1.23, dp - 0.03, ht + 0.16, 'steel')
    lbox(B, M, 1.07, dp + 0.02, ht + 0.035, 1.23, dp + 0.05, ht + 0.16, 'steel')
    lcyl(B, M, (1.15, dp - 0.10, ht + 0.075), (1.15, dp + 0.16, ht + 0.075), 0.012, 'steel', n=8)
    lcyl(B, M, (1.15, dp + 0.145, ht + 0.01), (1.15, dp + 0.145, ht + 0.14), 0.006, 'steel', n=6)
    lbox(B, M, -1.25, 0.10, 0.21, -0.65, dp - 0.08, ht - 0.14, 'red_paint', bevel=0.005)
    for zz_ in (0.26, 0.42, 0.58):
        lbox(B, M, -1.23, dp - 0.08, zz_, -0.67, dp - 0.068, zz_ + 0.14, 'red_paint', skip='-y', bevel=0.003)
        hbar_handle(B, M, -1.05, -0.85, dp - 0.068, zz_ + 0.10)
    # pegboard with a few generic hand tools
    lbox(B, M, 0.05, 0.0, 1.05, 1.40, 0.022, 1.95, 'pegboard', skip='-y')
    for i, xc in enumerate((0.20, 0.32, 0.44, 0.56)):                              # spanners
        ln = 0.16 + 0.03 * i
        lbox(B, M, xc - 0.009, 0.022, 1.80 - ln, xc + 0.009, 0.03, 1.80, 'steel', skip='-y')
        lcyl(B, M, (xc, 0.022, 1.80), (xc, 0.03, 1.80), 0.018, 'steel', n=8, caps=(False, True))
    for i, xc in enumerate((0.75, 0.84, 0.93)):                                    # screwdrivers
        lcyl(B, M, (xc, 0.04, 1.72), (xc, 0.04, 1.82), 0.014, ('red_paint', 'garage_paint', 'timber_light')[i], n=8)
        lcyl(B, M, (xc, 0.04, 1.56), (xc, 0.04, 1.72), 0.004, 'steel', n=5, caps=(True, False))
    lbox(B, M, 0.70, 0.022, 1.70, 0.98, 0.06, 1.715, 'timber', skip='-y')
    ix('workbench_garage', lpt(M, (0.0, dp, ht + 0.05)), ldir(M, (0, 1)))
    socket(lpt(M, (-0.6, 0.0, 1.20)), ldir(M, (0, 1)))
    # steel shelving (north wall, west part)
    M = frame((-10.15, GIY1, z), 180)
    hw, dp = 1.45, 0.50
    for xa in (-hw, 0.0 - 0.02, hw - 0.04):
        for ya in (0.02, dp - 0.04):
            lbox(B, M, xa, ya, 0.0, xa + 0.04, ya + 0.04, 2.0, 'metal_black', skip='-z')
    S.shelf_z = []
    for zs in (0.12, 0.62, 1.12, 1.62):
        lbox(B, M, -hw, 0.02, zs, hw, dp, zs + 0.03, 'timber_light', grain='x')
        S.shelf_z.append(z + zs + 0.03)
    lbox(B, M, -1.35, 0.08, 0.15, -0.85, 0.42, 0.45, 'osb', bevel=0.004)                       # boxes / paint cans
    lbox(B, M, 0.20, 0.08, 0.65, 0.75, 0.44, 0.93, 'osb', bevel=0.004)
    for i, (xc, mt) in enumerate(((-0.55, 'red_paint'), (-0.30, 'enamel_white'), (-0.05, 'garage_paint'))):
        lcyl(B, M, (xc, 0.25, 1.15), (xc, 0.25, 1.36), 0.085, mt, n=12, caps=(False, True))
    for i, (xc, mt) in enumerate(((0.35, 'steel'), (0.62, 'enamel_cream'))):
        lcyl(B, M, (xc, 0.25, 1.65), (xc, 0.25, 1.90), 0.10, mt, n=12, caps=(False, True))
    lcol(M, -hw, 0.0, 0.0, hw, dp, 2.0)
    # chest freezer (east wall)
    fx0, fx1, fy0, fy1 = GIX1 - 0.72, GIX1 - 0.02, 5.25, 6.75
    B.box(fx0, fy0, z + 0.03, fx1, fy1, z + 0.80, 'enamel_white', bevel=0.015)
    B.box(fx0 + 0.03, fy0 + 0.03, z, fx1 - 0.03, fy1 - 0.03, z + 0.03, 'plastic_black', skip='+z-z')
    B.box(fx0 - 0.012, fy0 - 0.01, z + 0.80, fx1, fy1 + 0.01, z + 0.875, 'enamel_white', bevel=0.012)
    B.box(fx0 - 0.04, (fy0 + fy1) / 2 - 0.12, z + 0.815, fx0 - 0.012, (fy0 + fy1) / 2 + 0.12, z + 0.845, 'plastic_black')
    B.box(fx0 - 0.004, fy1 - 0.25, z + 0.12, fx0, fy1 - 0.08, z + 0.20, 'plastic_black', skip='+x')
    col(fx0, fy0, z, fx1, fy1, z + 0.88)
    ix('storage_freezer', (fx0 - 0.03, (fy0 + fy1) / 2, z + 0.90), (-1, 0))
    # strip light under the middle tie beam
    lx = -8.0
    B.box(lx - 0.07, GRIDGE_Y - 0.65, GPLATE - 0.075, lx + 0.07, GRIDGE_Y + 0.65, GPLATE - 0.02, 'enamel_white', skip='+z')
    for dxx in (-0.035, 0.035):
        B.cyl((lx + dxx, GRIDGE_Y - 0.60, GPLATE - 0.09), (lx + dxx, GRIDGE_Y + 0.60, GPLATE - 0.09), 0.016, 'emit_garage', n=8)
    light('garage', (lx, GRIDGE_Y, GPLATE - 0.16), 'garage', 1.0, 11.0, color=COOL)
    switch('garage', (GIX1, 4.02, FL + 1.1), (-1, 0))
    socket((GIX1, 4.9, z + 1.1), (-1, 0))


# ---------------------------------------------------------------------------------------------
# exterior fixtures and markers
# ---------------------------------------------------------------------------------------------

def build_exterior_fixtures():
    p = wall_lantern((-3.32, HY0, FL + 1.80), (0, -1), 'porch')
    light('porch', (p[0], p[1] - 0.25, p[2]), 'porch', 0.6, 7.0)
    p = wall_lantern((HX1, 0.86, FL + 1.85), (1, 0), 'deck')
    light('deck', (p[0] + 0.3, p[1], p[2]), 'deck', 0.7, 9.0)
    ix('mailbox_main', S.mailbox, (-1, 0))
    ix('woodpile_main', S.woodpile, (0, -1))
    ix('radio_kitchen', (3.27, IY0 + 0.30, FL + 1.10), (0, 1))
    for name, pos in S.misc_plan:
        marker(name, pos)
    spawn('pickup', (-15.5, GRIDGE_Y, 0.0), (-1, 0), heading_deg=270.0)


def build_all():
    S.special = []
    S.misc_plan = list(S.misc)
    S.misc = []
    build_doors()
    build_windows()
    build_kitchen()
    build_entrance()
    build_bathroom()
    build_bedroom()
    build_living()
    build_garage()
    build_exterior_fixtures()
