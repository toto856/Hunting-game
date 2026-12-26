#!/usr/bin/env python3
"""Pick-up du joueur : vieux pick-up vert foncé à cabine simple, années 70-80, dessin original sans marque.

    python3 -I tools/blender/build_pickup.py [--previews] [--no-export]

Repère de construction « camion » : (x latéral, f vers l'avant, z haut), +x = côté GAUCHE du véhicule (conducteur).
Blender (x, -f, z)  ->  glTF (x, z, f) : le modèle regarde +Z, origine au sol entre les essieux.
Sortie : assets/models/vehicles/pickup.glb + pickup.json. Aucune texture : couleurs unies, occlusion ambiante par sommet (COLOR_0),
les cadrans et les plaques sont des quads « screen_* » (UV 0-1) que le jeu dessine lui-même.
"""
import bpy, bmesh, math, os, sys, json, subprocess, time
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
WORK = os.environ.get('WH_WORK') or os.path.join(ROOT, 'tools', '.cache', 'pickup')
OUT = os.path.join(ROOT, 'assets', 'models', 'vehicles')
os.makedirs(WORK, exist_ok=True); os.makedirs(OUT, exist_ok=True)
T0 = time.time()
def log(*a): print(f'[pickup {time.time() - T0:6.1f}s]', *a, flush=True)

# ----------------------------------------------------------------------------- cotes principales (m)
WB = 1.65            # demi-empattement
TRACK = 0.83         # demi-voie
WR, WW = 0.39, 0.26  # rayon et largeur du pneu
ARCH = 0.52          # rayon du passage de roue (centre au niveau du bas de caisse)
ROCK, BELT, ROOF = 0.40, 1.10, 1.80
NOSE, CABF, DOORF, DOORR, CABR, BEDF, BEDR = 2.50, 0.935, 0.915, -0.255, -0.58, -0.62, -2.58
BEDZ, BEDX = 0.62, 0.84
DRV = 0.42           # position latérale du conducteur

def P(x, f, z): return Vector((x, -f, z))
def clamp(v, a=0.0, b=1.0): return a if v < a else b if v > b else v
def smooth(t): t = clamp(t); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t

PROF = [(0.40, 0.925), (0.47, 0.965), (0.60, 0.985), (0.82, 0.992), (1.00, 0.985), (1.07, 0.972), (1.10, 0.955)]   # (z, demi-largeur)
def xz(z):
    if z <= PROF[0][0]: return PROF[0][1]
    for (z0, x0), (z1, x1) in zip(PROF, PROF[1:]):
        if z <= z1: return lerp(x0, x1, (z - z0) / (z1 - z0))
    return PROF[-1][1]
def narrow(f): return 1 - 0.035 * smooth((f - 1.9) / 0.6) ** 2 - 0.012 * smooth((-f - 2.2) / 0.4)
def zhood(f): return 1.14 - 0.07 * smooth((f - 1.35) / 1.15)
def ztop(f): return zhood(f) - 0.04 if f > CABF - 0.02 else BELT
def zlow(f):
    for fa in (WB, -WB):
        d = f - fa
        if abs(d) < ARCH: return max(ROCK, ROCK + math.sqrt(ARCH * ARCH - d * d))
    return ROCK
def green(z): return lerp(0.955, 0.80, clamp((z - BELT) / 0.60))      # demi-largeur de la serre (vitres latérales)
def G(s, f, z): return P(s * green(z), f, z)
def stations(f0, f1):
    out = {round(f0, 4), round(f1, 4)}
    lo, hi = min(f0, f1), max(f0, f1)
    f = lo
    while f < hi:
        out.add(round(f, 4)); near = any(abs(f - fa) < ARCH + 0.06 for fa in (WB, -WB)); f += 0.045 if near else 0.13
    for fa in (WB, -WB):
        for d in (-ARCH, ARCH, 0.0):
            if lo < fa + d < hi: out.add(round(fa + d, 4))
    return sorted(out, reverse=f0 > f1)
TS = [0.0, 0.06, 0.16, 0.34, 0.55, 0.74, 0.88, 0.96, 1.0]
def side_row(s, f):
    zt, zl, n = ztop(f), zlow(f), narrow(f)
    row = []
    for t in TS:
        z = lerp(zl, zt, t); zn = ROCK + (z - ROCK) * (BELT - ROCK) / (zt - ROCK)
        row.append(P(s * xz(zn) * n, f, z))
    return row

# ----------------------------------------------------------------------------- matériaux
MATS = {}
def hexlin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c)
def mat(name, color, rough=0.6, metal=0.0, alpha=1.0, emit=None, double=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*hexlin(color), 1.0)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if alpha < 1.0: b.inputs['Alpha'].default_value = alpha; m.surface_render_method = 'BLENDED'
    if emit: b.inputs['Emission Color'].default_value = (*hexlin(emit), 1.0); b.inputs['Emission Strength'].default_value = 1.0
    m.use_backface_culling = not double
    MATS[name] = m; return m
def materials():
    mat('paint', '#24382a', 0.34, 0.0, double=True)
    mat('paint_bed', '#1e2f24', 0.55, 0.0, double=True)
    mat('underbody', '#0e0f10', 0.85, 0.0, double=True)
    mat('trim_black', '#0b0b0c', 0.6, 0.0, double=True)
    mat('chrome', '#d9dcdf', 0.14, 1.0, double=True)
    mat('steel_wheel', '#c8c5b6', 0.5, 0.1, double=True)
    mat('rubber', '#0c0c0c', 0.92, 0.0, double=True)
    mat('engine', '#3a4750', 0.55, 0.4, double=True)
    mat('glass', '#a9c4b8', 0.04, 0.0, alpha=0.22, double=True)
    mat('mirror', '#f0f2f2', 0.03, 1.0)
    mat('vinyl', '#7a5638', 0.58, 0.0, double=True)
    mat('vinyl_dark', '#4c3524', 0.62, 0.0, double=True)
    mat('dash', '#141414', 0.74, 0.0, double=True)
    mat('headliner', '#b7af9d', 0.92, 0.0, double=True)
    mat('floor_mat', '#161514', 0.9, 0.0, double=True)
    mat('lamp_head', '#f4f1e4', 0.08, 0.0, emit='#fff1d0')
    mat('lamp_tail', '#7a0f0c', 0.25, 0.0, emit='#ff2a14')
    mat('lamp_brake', '#8c100c', 0.25, 0.0, emit='#ff2010')
    mat('lamp_blink', '#b86a12', 0.25, 0.0, emit='#ff9a1a')
    mat('lamp_reverse', '#e8e6de', 0.2, 0.0, emit='#ffffff')
    mat('lamp_dome', '#efe7d2', 0.4, 0.0, emit='#ffe2b0')
    mat('screen_gauges', '#101010', 0.35, 0.0, emit='#ffffff')
    mat('screen_plate', '#e9e6d8', 0.5, 0.0)

# ----------------------------------------------------------------------------- construction
OBJS = {}
class Part:
    def __init__(s, name):
        s.name = name; s.bm = bmesh.new(); s.mats = []; s.uv = s.bm.loops.layers.uv.new('UVMap') if name.startswith(('cluster', 'plate')) else None
    def mi(s, name):
        if name not in s.mats: s.mats.append(name)
        return s.mats.index(name)
    def _own(s, faces, m, smooth_=True):
        i = s.mi(m)
        for f in faces: f.material_index = i; f.smooth = smooth_
    def loft(s, rows, m, hint=None, close=False):
        vs = [[s.bm.verts.new(p) for p in r] for r in rows]; n = len(rows[0]); faces = []
        for i in range(len(rows) - 1):
            for j in range(n if close else n - 1):
                k = (j + 1) % n
                try: faces.append(s.bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][k], vs[i][k])))
                except ValueError: pass
        if hint is not None and faces:
            s.bm.normal_update(); acc = Vector((0, 0, 0))
            for f in faces: acc += f.normal * f.calc_area()
            if acc.dot(Vector(hint)) < 0: bmesh.ops.reverse_faces(s.bm, faces=faces)
        s._own(faces, m); return faces
    def quad(s, a, b, c, d, m, hint=None, uv=False):
        faces = s.loft([[a, b], [d, c]], m, hint)
        if uv and s.uv and faces:           # a = bas-gauche, b = bas-droite, c = haut-droite, d = haut-gauche (vu de face)
            f = faces[0]; key = {tuple(round(v, 5) for v in p): t for p, t in ((a, (0, 0)), (b, (1, 0)), (c, (1, 1)), (d, (0, 1)))}
            for l in f.loops: l[s.uv].uv = key[tuple(round(v, 5) for v in l.vert.co)]
        return faces
    def box(s, lo, hi, m, bevel=0.0, seg=2, rot=None, pivot=None):
        """lo/hi en repère camion (x, f, z). rot : Matrix 3x3 appliquée autour de pivot (repère Blender)."""
        before = set(s.bm.faces)
        r = bmesh.ops.create_cube(s.bm, size=1.0)
        a, b = P(*lo), P(*hi); c = (a + b) / 2; sz = Vector((abs(b.x - a.x), abs(b.y - a.y), abs(b.z - a.z)))
        for v in r['verts']: v.co = Vector((v.co.x * sz.x, v.co.y * sz.y, v.co.z * sz.z)) + c
        if bevel > 0:
            edges = list({e for v in r['verts'] for e in v.link_edges})
            bmesh.ops.bevel(s.bm, geom=edges, offset=min(bevel, min(sz) * 0.45), segments=seg, affect='EDGES', profile=0.5)
        faces = [f for f in s.bm.faces if f not in before]
        if rot is not None:
            pv = pivot if pivot is not None else c
            for v in {v for f in faces for v in f.verts}: v.co = rot @ (v.co - pv) + pv
        s._own(faces, m); return faces
    def cyl(s, a, b, r, m, n=20, caps=True, r2=None):
        a, b = Vector(a), Vector(b); ax = (b - a).normalized(); t = ax.orthogonal().normalized(); u = ax.cross(t)
        ra = [a + (t * math.cos(i * 2 * math.pi / n) + u * math.sin(i * 2 * math.pi / n)) * r for i in range(n)]
        rb = [b + (t * math.cos(i * 2 * math.pi / n) + u * math.sin(i * 2 * math.pi / n)) * (r if r2 is None else r2) for i in range(n)]
        faces = s.loft([ra, rb], m, close=True)
        s.bm.normal_update()
        if faces and faces[0].normal.dot(faces[0].calc_center_median() - (a + b) / 2) < 0: bmesh.ops.reverse_faces(s.bm, faces=faces)
        if caps:
            for ring, d in ((ra, -ax), (rb, ax)):
                f = s.bm.faces.new([s.bm.verts.new(p) for p in ring]); f.normal_update()
                if f.normal.dot(d) < 0: f.normal_flip()
                s._own([f], m, False)
        return faces
    def lathe(s, prof, c, m, n=40, side=1.0):
        """Révolution autour de l'axe X local passant par c. prof : [(x, r, matériau?)], x compté vers l'extérieur (côté = signe)."""
        rows = []
        for i in range(n):
            a = i * 2 * math.pi / n
            rows.append([Vector((c.x + side * p[0], c.y + p[1] * math.cos(a), c.z + p[1] * math.sin(a))) for p in prof])
        rows.append(rows[0])
        vs = [[s.bm.verts.new(p) for p in r] for r in rows[:-1]]; vs.append(vs[0])
        for i in range(n):
            for j in range(len(prof) - 1):
                if prof[j][1] < 1e-6 and prof[j + 1][1] < 1e-6: continue
                quad_ = (vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1])
                if len(set(tuple(v.co) for v in quad_)) < 3: continue
                try: f = s.bm.faces.new(quad_ if side > 0 else quad_[::-1])
                except ValueError: continue
                f.material_index = s.mi(prof[j][2] if len(prof[j]) > 2 else m); f.smooth = True
    def finish(s, origin=None, parent=None, rot=None, sharp=38.0, extras=None):
        bmesh.ops.remove_doubles(s.bm, verts=s.bm.verts, dist=0.0004)
        me = bpy.data.meshes.new(s.name)
        o = bpy.data.objects.new(s.name, me); bpy.context.scene.collection.objects.link(o)
        org = P(*origin) if origin is not None else Vector((0, 0, 0))
        R = rot.to_4x4() if rot is not None else Matrix.Identity(4)
        inv = (Matrix.Translation(org) @ R).inverted()
        for v in s.bm.verts: v.co = inv @ v.co
        s.bm.to_mesh(me); s.bm.free()
        for n in s.mats: me.materials.append(MATS[n])
        me.set_sharp_from_angle(angle=math.radians(sharp))
        ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
        for d in ca.data: d.color = (1, 1, 1, 1)
        me.color_attributes.active_color = ca
        o.matrix_world = Matrix.Translation(org) @ R
        if parent is not None: o.parent = OBJS[parent]; o.matrix_parent_inverse = OBJS[parent].matrix_world.inverted(); o.matrix_world = Matrix.Translation(org) @ R
        for k, v in (extras or {}).items(): o[k] = v
        OBJS[s.name] = o; return o

def sphere(part, c, r, m, u=12, v=8):
    res = bmesh.ops.create_uvsphere(part.bm, u_segments=u, v_segments=v, radius=r, matrix=Matrix.Translation(c))
    part._own(list({f for vv in res['verts'] for f in vv.link_faces}), m)

def empty(name, x, f, z, parent=None, **extras):
    o = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(o)
    o.empty_display_size = 0.08; o.matrix_world = Matrix.Translation(P(x, f, z))
    if parent: o.parent = OBJS[parent]; o.matrix_parent_inverse = OBJS[parent].matrix_world.inverted()
    for k, v in extras.items(): o[k] = v
    OBJS[name] = o; return o

def frame(z_axis, y_hint):
    """Matrice 3x3 dont l'axe -Y local (= +Z glTF) vaut z_axis et l'axe Z local (= +Y glTF) suit y_hint."""
    n = Vector(z_axis).normalized(); up = Vector(y_hint); up = (up - n * up.dot(n)).normalized()
    Y = -n; Z = up; X = Y.cross(Z)
    return Matrix((X, Y, Z)).transposed()

# ----------------------------------------------------------------------------- carrosserie fixe
def build_body():
    b = Part('body')
    for s in (1, -1):
        # Aile avant : flanc + dessus jusqu'au capot.
        rows = []
        for f in stations(NOSE, CABF):
            zt, n = ztop(f), narrow(f)
            rows.append(side_row(s, f) + [P(s * 0.93 * n, f, zt + 0.018), P(s * 0.85 * n, f, zt + 0.03), P(s * 0.745, f, zt + 0.036)])
        b.loft(rows, 'paint', (s, 0, 0.3))
        # Montant de pare-brise.
        b.loft([[P(s * 0.86, 0.90, 1.15), P(s * 0.74, 0.47, 1.71)], [G(s, DOORF, BELT), G(s, 0.49, 1.70)]], 'paint', (s, -1, 0))
        b.loft([[P(s * 0.955, CABF, BELT), P(s * 0.86, 0.90, 1.15)], [P(s * 0.955, DOORF, BELT), G(s, DOORF, BELT + 0.001)]], 'paint', (s, 0, 1))
        # Custode : flanc bas + panneau haut derrière la porte.
        b.loft([side_row(s, f) for f in stations(DOORR - 0.01, CABR)], 'paint', (s, 0, 0))
        b.loft([[G(s, DOORR - 0.01, z) for z in (BELT, 1.3, 1.5, 1.70)], [G(s, CABR, z) for z in (BELT, 1.3, 1.5, 1.70)]], 'paint', (s, 0, 0))
        # Bas de caisse sous la porte (seuil) et pied avant.
        b.loft([[P(s * 0.90, DOORF, ROCK), P(s * 0.90, DOORF, ROCK + 0.06)], [P(s * 0.90, DOORR, ROCK), P(s * 0.90, DOORR, ROCK + 0.06)]], 'paint', (s, 0, 0))
        b.loft([[P(s * 0.90, DOORF, ROCK + 0.06), P(s * 0.955, DOORF, ROCK + 0.06)], [P(s * 0.90, DOORR, ROCK + 0.06), P(s * 0.955, DOORR, ROCK + 0.06)]], 'trim_black', (0, 0, 1))
        # Benne : flanc, dessus de ridelle, paroi intérieure.
        rows = []
        for f in stations(BEDF, BEDR):
            n = narrow(f)
            rows.append(side_row(s, f) + [P(s * 0.93 * n, f, 1.118), P(s * 0.87, f, 1.118), P(s * BEDX, f, 1.10), P(s * BEDX, f, BEDZ)])
        b.loft(rows, 'paint', (s, 0, 0.2))
        # Face arrière du flanc de benne (porte-feux) et face avant.
        for f, hint in ((BEDR, (0, 1, 0)), (BEDF, (0, -1, 0))):
            zs = [0.46, 0.62, 0.78, 1.06, 1.118]
            b.loft([[P(s * xz(min(z, BELT)) * narrow(f), f, z) for z in zs], [P(s * BEDX, f, z) for z in zs]], 'paint', hint)
        # Passage de roue intérieur de la benne.
        b.box((s * 0.56, -2.12, BEDZ - 0.02), (s * BEDX, -1.18, 0.89), 'paint_bed', 0.05)
        # Coquilles de passage de roue (demi-cylindres sombres) et joue intérieure.
        for fa in (WB, -WB):
            rows = []
            for i in range(13):
                a = math.pi * i / 12
                rows.append([P(s * 0.58, fa + math.cos(a) * (ARCH + 0.01), ROCK + math.sin(a) * (ARCH + 0.01)), P(s * 0.95, fa + math.cos(a) * (ARCH + 0.01), ROCK + math.sin(a) * (ARCH + 0.01))])
            b.loft(rows, 'underbody')
            fan = [P(s * 0.58, fa + math.cos(math.pi * i / 12) * (ARCH + 0.01), ROCK + math.sin(math.pi * i / 12) * (ARCH + 0.01)) for i in range(13)]
            f_ = b.bm.faces.new([b.bm.verts.new(p) for p in fan]); b._own([f_], 'underbody', False)
            # Lèvre du passage de roue.
            lip = []
            for i in range(25):
                a = math.pi * i / 24; ff = fa + math.cos(a) * ARCH; zz = ROCK + math.sin(a) * ARCH
                zn = ROCK + (zz - ROCK) * (BELT - ROCK) / (ztop(ff) - ROCK)
                x = xz(zn) * narrow(ff)
                lip.append([P(s * x, ff, zz), P(s * (x - 0.035), ff, zz)])
            b.loft(lip, 'paint')
    # Masque avant, calandre, pare-chocs.
    nn, zt = narrow(NOSE), ztop(NOSE)
    half = [(0.955 * nn, zt), (0.93 * nn, zt + 0.018), (0.85 * nn, zt + 0.03), (0.745, zt + 0.036), (0.4, zt + 0.036)]
    top = [(-x, z) for x, z in half] + [(0.0, zt + 0.036)] + half[::-1]
    b.loft([[P(x, NOSE, z) for x, z in top], [P(x, NOSE, 0.60) for x, z in top]], 'paint', (0, -1, 0))
    b.loft([[P(x, NOSE, 0.60) for x in (-0.92, 0.92)], [P(x, NOSE - 0.25, 0.48) for x in (-0.92, 0.92)]], 'paint', (0, -1, -1))     # jupe
    b.box((-0.60, 2.44, 0.69), (0.60, 2.503, 0.99), 'trim_black')
    for z in (0.69, 0.99): b.box((-0.62, 2.495, z - 0.012), (0.62, 2.515, z + 0.012), 'chrome', 0.004)
    for x in (-0.61, 0.61): b.box((x - 0.012, 2.495, 0.69), (x + 0.012, 2.515, 0.99), 'chrome', 0.004)
    for i in range(1, 6): b.box((-0.6, 2.492, 0.69 + i * 0.05 - 0.007), (0.6, 2.508, 0.69 + i * 0.05 + 0.007), 'chrome', 0.003)
    b.box((-0.012, 2.492, 0.69), (0.012, 2.51, 0.99), 'chrome', 0.003)
    for s in (1, -1):
        b.box((s * 0.645, 2.495, 0.745), (s * 0.895, 2.52, 0.975), 'chrome', 0.012)                    # entourage de phare
        b.box((s * 0.655, 2.5, 0.755), (s * 0.885, 2.524, 0.965), 'trim_black', 0.008)
    b.box((-0.995, 2.535, 0.44), (0.995, 2.66, 0.60), 'chrome', 0.035, 3)                               # pare-chocs avant
    for s in (1, -1): b.box((s * 0.42, 2.45, 0.46), (s * 0.48, 2.56, 0.56), 'underbody')
    b.box((-0.97, -2.60, 0.45), (0.97, -2.74, 0.60), 'chrome', 0.03, 3)                                  # pare-chocs arrière
    b.box((-0.30, -2.62, 0.595), (0.30, -2.735, 0.612), 'trim_black')                                    # marchepied antidérapant
    b.box((-0.05, -2.70, 0.40), (0.05, -2.80, 0.46), 'underbody', 0.01)                                  # attelage
    b.cyl(P(0, -2.775, 0.46), P(0, -2.775, 0.50), 0.014, 'chrome', 10)
    sphere(b, P(0, -2.775, 0.52), 0.027, 'chrome')
    # Auvent, baie de pare-brise.
    b.box((-0.94, 0.90, 1.125), (0.94, 1.022, 1.148), 'trim_black', 0.006)
    b.box((-0.75, 0.455, 1.70), (0.75, 0.485, 1.725), 'trim_black', 0.006)                               # joint haut de pare-brise
    # Pavillon.
    xr = [-0.80, -0.775, -0.70, -0.45, 0.0, 0.45, 0.70, 0.775, 0.80]; zr = [1.69, 1.738, 1.768, 1.793, 1.80, 1.793, 1.768, 1.738, 1.69]
    rows = []
    for f, dz, k in ((0.50, -0.075, 0.93), (0.44, -0.02, 0.985), (0.30, 0.0, 1.0), (-0.40, 0.0, 1.0), (-0.53, -0.02, 0.985), (-0.585, -0.075, 0.96)):
        rows.append([P(x * k, f, z + dz) for x, z in zip(xr, zr)])
    b.loft(rows, 'paint', (0, 0, 1))
    for s in (1, -1): b.box((s * 0.79, 0.47, 1.672), (s * 0.815, -0.57, 1.694), 'chrome', 0.005)        # gouttière
    # Paroi arrière de cabine (autour de la lunette).
    def xw(z): return xz(z) if z <= BELT else green(z)
    for (z0, z1, x0, x1) in ((0.42, 1.18, -1, 1), (1.60, 1.70, -1, 1), (1.18, 1.60, -1, -0.63), (1.18, 1.60, 0.63, 1)):
        zs = [z0, (z0 + z1) / 2, z1]
        ra = [P(x0 * xw(z) if abs(x0) == 1 else x0, CABR, z) for z in zs]; rb = [P(x1 * xw(z) if abs(x1) == 1 else x1, CABR, z) for z in zs]
        b.loft([ra, rb], 'paint', (0, 1, 0))
    # Benne : plancher, cloison avant, plis du plancher.
    b.loft([[P(-BEDX, BEDF, BEDZ), P(BEDX, BEDF, BEDZ)], [P(-BEDX, BEDR + 0.02, BEDZ), P(BEDX, BEDR + 0.02, BEDZ)]], 'paint_bed', (0, 0, 1))
    for i in range(-5, 6): b.box((i * 0.14 - 0.035, BEDF - 0.02, BEDZ), (i * 0.14 + 0.035, BEDR + 0.04, BEDZ + 0.012), 'paint_bed', 0.005)
    b.loft([[P(-BEDX, BEDF - 0.02, BEDZ), P(BEDX, BEDF - 0.02, BEDZ)], [P(-BEDX, BEDF - 0.02, 1.10), P(BEDX, BEDF - 0.02, 1.10)]], 'paint', (0, 1, 0))
    b.box((-BEDX, BEDF - 0.02, 1.10), (BEDX, BEDF + 0.02, 1.118), 'paint')
    # Soubassement : plancher, longerons, essieux, pont, échappement, réservoir.
    b.box((-0.60, 2.42, 0.40), (0.60, 1.05, 0.44), 'underbody'); b.box((-0.94, 1.12, 0.40), (0.94, -1.12, 0.445), 'underbody'); b.box((-0.56, -1.12, 0.52), (0.56, -2.58, BEDZ - 0.005), 'underbody')
    for s in (1, -1):
        b.box((s * 0.38, 2.45, 0.30), (s * 0.46, -2.60, 0.42), 'underbody')
        b.box((s * 0.47, -1.05, 0.40), (s * 0.53, -2.25, 0.43), 'underbody')                             # lames de ressort
        b.box((s * 0.62, 1.95, 0.50), (s * 0.70, 1.35, 0.95), 'underbody')                               # amortisseur / tourelle
    b.cyl(P(-TRACK + 0.1, -WB, WR), P(TRACK - 0.1, -WB, WR), 0.05, 'underbody', 12)
    b.cyl(P(-TRACK + 0.1, WB, WR - 0.03), P(TRACK - 0.1, WB, WR - 0.03), 0.04, 'underbody', 12)
    sphere(b, P(0, -WB, WR), 0.14, 'underbody', 14, 10)
    b.cyl(P(0, -WB + 0.12, WR), P(0, 0.9, 0.42), 0.035, 'underbody', 10)                                 # arbre de transmission
    b.cyl(P(-0.55, 1.0, 0.33), P(-0.55, -1.2, 0.33), 0.028, 'underbody', 10); b.box((-0.66, -0.2, 0.26), (-0.44, -0.85, 0.38), 'underbody', 0.04)
    b.cyl(P(-0.55, -1.2, 0.33), P(-0.62, -2.62, 0.36), 0.028, 'chrome', 10)
    b.box((0.50, -0.25, 0.27), (0.90, -1.0, 0.40), 'underbody', 0.03)
    # Compartiment moteur.
    for s in (1, -1): b.loft([[P(s * 0.745, 1.03, 0.50), P(s * 0.745, 1.03, 1.10)], [P(s * 0.745, 2.44, 0.50), P(s * 0.745, 2.44, 1.03)]], 'underbody')
    b.loft([[P(-0.93, 0.985, 0.44), P(0.93, 0.985, 0.44)], [P(-0.93, 0.985, 1.13), P(0.93, 0.985, 1.13)]], 'underbody')
    b.box((-0.745, 2.40, 0.50), (0.745, 2.44, 1.02), 'underbody')
    b.box((-0.27, 2.02, 0.52), (0.27, 1.30, 0.93), 'engine', 0.03)
    for s in (1, -1): b.box((s * 0.10, 1.98, 0.90), (s * 0.30, 1.34, 0.99), 'engine', 0.03, rot=Matrix.Rotation(-s * 0.5, 3, 'Y'))
    b.cyl(P(0, 1.68, 0.99), P(0, 1.68, 1.07), 0.19, 'trim_black', 24); b.cyl(P(0, 1.68, 1.07), P(0, 1.68, 1.085), 0.20, 'chrome', 24)
    b.box((-0.36, 2.37, 0.55), (0.36, 2.30, 1.03), 'trim_black'); b.box((0.44, 2.25, 0.82), (0.70, 2.08, 1.02), 'trim_black', 0.01)
    b.finish()

def build_hood():
    h = Part('hood'); xs = [-0.738, -0.70, -0.5, -0.25, 0.0, 0.25, 0.5, 0.70, 0.738]
    rows = []
    for f in [2.495, 2.47, 2.3, 2.1, 1.9, 1.7, 1.5, 1.3, 1.15, 1.028]:
        dz = -0.035 if f > 2.48 else 0.0
        rows.append([P(x, f, zhood(min(f, 2.47)) + dz + (-0.006 if abs(x) > 0.72 else 0.012 * (1 - (x / 0.7) ** 2))) for x in xs])
    h.loft(rows, 'paint', (0, 0, 1))
    h.box((-0.02, 2.50, zhood(2.47) - 0.02), (0.02, 2.2, zhood(2.3) + 0.016), 'chrome', 0.006)          # jonc central
    h.finish(origin=(0, 1.028, 1.14))

def build_glass():
    g = Part('glass')
    g.loft([[P(-0.86, 0.90, 1.15), P(0.86, 0.90, 1.15)], [P(-0.74, 0.47, 1.71), P(0.74, 0.47, 1.71)]], 'glass', (0, -1, 1))
    g.loft([[P(-0.63, CABR - 0.004, 1.18), P(0.63, CABR - 0.004, 1.18)], [P(-0.63, CABR - 0.004, 1.60), P(0.63, CABR - 0.004, 1.60)]], 'glass', (0, 1, 0))
    g.finish()

def build_door(s, name):
    d = Part(name)
    d.loft([side_row(s, f) for f in stations(DOORF - 0.006, DOORR + 0.006)], 'paint', (s, 0, 0))
    slope = (DOORF - 0.49) / 0.60
    def fa(z): return DOORF - 0.006 - (z - BELT) * slope            # bord avant du cadre
    # Cadre de vitre : avant, haut, arrière.
    d.loft([[G(s, fa(z), z) for z in (BELT, 1.4, 1.70)], [G(s, fa(z) - 0.05, z) for z in (BELT, 1.4, 1.70)]], 'paint', (s, 0, 0))
    d.loft([[G(s, fa(1.70), 1.70), G(s, DOORR + 0.006, 1.70)], [G(s, fa(1.655) - 0.05, 1.655), G(s, DOORR + 0.05, 1.655)]], 'paint', (s, 0, 0))
    d.loft([[G(s, DOORR + 0.006, z) for z in (BELT, 1.4, 1.70)], [G(s, DOORR + 0.05, z) for z in (BELT, 1.4, 1.70)]], 'paint', (s, 0, 0))
    d.loft([[G(s * 0.997, fa(BELT) - 0.05, BELT), G(s * 0.997, DOORR + 0.05, BELT)], [G(s * 0.997, fa(1.655) - 0.05, 1.655), G(s * 0.997, DOORR + 0.05, 1.655)]], 'glass', (s, 0, 0))
    d.box((s * 0.955, DOORF - 0.03, BELT - 0.012), (s * 0.975, DOORR + 0.02, BELT + 0.012), 'chrome', 0.004)        # lèche-vitre
    # Âme et garniture intérieure.
    d.box((s * 0.885, DOORF - 0.012, ROCK + 0.07), (s * 0.95, DOORR + 0.012, BELT - 0.005), 'paint', 0.01)
    d.box((s * 0.868, DOORF - 0.05, ROCK + 0.10), (s * 0.887, DOORR + 0.04, BELT - 0.04), 'vinyl', 0.012)
    d.box((s * 0.80, 0.50, 0.80), (s * 0.872, -0.12, 0.855), 'vinyl_dark', 0.02, 3)                                  # accoudoir
    d.cyl(P(s * 0.868, 0.56, 0.72), P(s * 0.84, 0.56, 0.72), 0.02, 'chrome', 12); d.box((s * 0.835, 0.55, 0.715), (s * 0.848, 0.47, 0.728), 'chrome', 0.004)
    d.box((s * 0.84, 0.22, 0.93), (s * 0.868, 0.12, 0.955), 'chrome', 0.006)                                         # poignée intérieure
    d.box((s * 0.985, -0.03, 0.985), (s * 1.012, -0.17, 1.012), 'chrome', 0.008)                                     # poignée extérieure
    d.cyl(P(s * 0.997, -0.21, 0.94), P(s * 1.0, -0.21, 0.94), 0.012, 'chrome', 10)
    # Rétroviseur : bras et coque.
    d.cyl(P(s * 0.95, 0.80, 1.13), P(s * 1.09, 0.82, 1.20), 0.009, 'chrome', 8); d.cyl(P(s * 0.95, 0.72, 1.06), P(s * 1.09, 0.82, 1.20), 0.009, 'chrome', 8)
    d.box((s * 1.04, 0.835, 1.13), (s * 1.20, 0.803, 1.35), 'chrome', 0.012)
    d.finish(origin=(s * 0.955, DOORF - 0.006, ROCK), extras={'kind': 'swing', 'open_angle': -62.0 * s})
    m = Part('mirror_l' if s > 0 else 'mirror_r')
    m.quad(P(s * 1.05, 0.8015, 1.14), P(s * 1.19, 0.8015, 1.14), P(s * 1.19, 0.8015, 1.34), P(s * 1.05, 0.8015, 1.34), 'mirror', (0, 1, 0))
    m.finish(origin=(s * 1.12, 0.8015, 1.24), parent=name)
    empty('door_handle_' + ('fl' if s > 0 else 'fr'), s * 1.0, -0.10, 1.0, parent=name)

def build_tailgate():
    t = Part('tailgate')
    t.box((-BEDX + 0.006, BEDR + 0.035, BEDZ + 0.01), (BEDX - 0.006, BEDR - 0.02, 1.112), 'paint', 0.012)
    t.box((-0.60, BEDR - 0.018, 0.72), (0.60, BEDR - 0.024, 1.02), 'paint_bed', 0.004)
    t.box((-0.09, BEDR - 0.02, 1.03), (0.09, BEDR - 0.034, 1.07), 'chrome', 0.006)
    t.finish(origin=(0, BEDR, BEDZ + 0.01), extras={'kind': 'drop', 'open_angle': 90.0})

LIGHTS = []
def lamp(name, m, lo, hi, bevel=0.006):
    p = Part(name); p.box(lo, hi, m, bevel); c = [(a + b) / 2 for a, b in zip(lo, hi)]
    p.finish(origin=tuple(c)); LIGHTS.append(name)
def build_lights():
    for s, sd in ((1, 'l'), (-1, 'r')):
        p = Part('light_head_' + sd); c = P(s * 0.77, 2.522, 0.86)
        rows = []
        for i in range(25):
            a = i * 2 * math.pi / 24
            rows.append([c + Vector((math.cos(a) * r, -d, math.sin(a) * r)) for r, d in ((0.094, 0.0), (0.088, 0.012), (0.06, 0.02), (0.0, 0.024))])
        p.loft(rows, 'lamp_head', (0, -1, 0)); p.finish(origin=(s * 0.77, 2.522, 0.86)); LIGHTS.append('light_head_' + sd)
        lamp('light_blink_f' + sd, 'lamp_blink', (s * 0.66, 2.50, 0.635), (s * 0.88, 2.512, 0.685))
        x0, x1 = s * 0.862, s * 0.972
        for nm, m, z in (('light_tail_', 'lamp_tail', 0.985), ('light_brake_', 'lamp_brake', 0.915), ('light_blink_r', 'lamp_blink', 0.845), ('light_reverse_', 'lamp_reverse', 0.775)):
            lamp(nm + sd, m, (x0, BEDR - 0.001, z - 0.03), (x1, BEDR - 0.014, z + 0.03))
    lamp('light_dome', 'lamp_dome', (-0.06, -0.02, 1.692), (0.06, -0.12, 1.706), 0.004)

def build_plates():
    for name, f, z, hint in (('plate_front', 2.662, 0.52, -1), ('plate_rear', -2.742, 0.525, 1)):
        p = Part(name); w, h = 0.16, 0.075
        a, b2 = (hint * w, f, z - h), (-hint * w, f, z - h)
        p.quad(P(*a), P(*b2), P(-hint * w, f, z + h), P(hint * w, f, z + h), 'screen_plate', (0, hint, 0), uv=True)
        p.finish(origin=(0, f, z))

def build_wheel(name, s, f):
    w = Part(name); c = Vector((0, 0, 0)); h = WW / 2
    tyre = [(-h + 0.02, 0.24), (-h, 0.30), (-h + 0.005, 0.355), (-h + 0.035, 0.384), (-0.075, 0.39), (-0.068, 0.378), (-0.052, 0.378), (-0.045, 0.39), (-0.008, 0.39), (-0.004, 0.378),
            (0.004, 0.378), (0.008, 0.39), (0.045, 0.39), (0.052, 0.378), (0.068, 0.378), (0.075, 0.39), (h - 0.035, 0.384), (h - 0.005, 0.355), (h, 0.30), (h - 0.02, 0.24)]
    w.lathe([(x, r, 'rubber') for x, r in tyre], c, 'rubber', 44, s)
    rim = [(-h + 0.02, 0.24), (-0.03, 0.225), (0.02, 0.215), (0.055, 0.235, 'steel_wheel'), (0.09, 0.243), (0.075, 0.205), (0.05, 0.19), (0.062, 0.15), (0.07, 0.115, 'chrome'), (0.105, 0.105, 'chrome'), (0.125, 0.07, 'chrome'), (0.132, 0.0, 'chrome')]
    w.lathe([(p[0], p[1], p[2] if len(p) > 2 else 'steel_wheel') for p in rim], c, 'steel_wheel', 32, s)
    w.lathe([(-h + 0.02, 0.24, 'underbody'), (-h + 0.02, 0.16, 'underbody'), (-0.11, 0.16, 'underbody'), (-0.11, 0.0, 'underbody')], c, 'underbody', 20, s)    # tambour
    for i in range(5):
        a = i * 2 * math.pi / 5; w.cyl(Vector((s * 0.068, 0.132 * math.cos(a), 0.132 * math.sin(a))), Vector((s * 0.084, 0.132 * math.cos(a), 0.132 * math.sin(a))), 0.011, 'chrome', 6)
    for v in w.bm.verts: v.co += P(s * TRACK, f, WR)
    w.finish(origin=(s * TRACK, f, WR))

CLUSTER = {}
def build_interior():
    i = Part('interior')
    i.box((-0.93, 0.975, 0.445), (0.93, CABR + 0.03, 0.462), 'floor_mat')
    i.box((-0.16, 0.975, 0.46), (0.16, -0.10, 0.56), 'floor_mat', 0.05, 3)                                           # tunnel
    i.loft([[P(-0.93, 0.975, 0.46), P(0.93, 0.975, 0.46)], [P(-0.93, 0.975, 0.90), P(0.93, 0.975, 0.90)]], 'floor_mat', (0, 1, 0))
    for s in (1, -1): i.loft([[P(s * 0.935, 0.975, 0.46), P(s * 0.935, DOORF, 0.46)], [P(s * 0.935, 0.975, 1.08), P(s * 0.935, DOORF, 1.08)]], 'dash', (-s, 0, 0))
    # Planche de bord.
    i.box((-0.94, 0.90, 0.86), (0.94, 0.62, 1.10), 'dash', 0.04, 3)
    i.loft([[P(-0.94, 0.90, 1.125), P(0.94, 0.90, 1.125)], [P(-0.94, 0.66, 1.105), P(0.94, 0.66, 1.105)]], 'dash', (0, 0, 1))
    i.box((DRV - 0.24, 0.66, 0.955), (DRV + 0.24, 0.56, 1.135), 'dash', 0.03, 3)                                     # casquette des instruments
    i.box((-0.26, 0.625, 0.90), (0.10, 0.612, 0.99), 'trim_black', 0.004)                                             # radio
    for x in (-0.22, 0.06): i.cyl(P(x, 0.612, 0.945), P(x, 0.595, 0.945), 0.016, 'chrome', 12)
    i.box((-0.17, 0.613, 0.925), (0.01, 0.609, 0.965), 'chrome', 0.002)
    for x in (-0.82, -0.36): i.box((x, 0.622, 1.02), (x + 0.16, 0.612, 1.07), 'trim_black', 0.004)                    # aérateurs
    i.box((-0.86, 0.622, 0.89), (-0.36, 0.615, 1.0), 'dash', 0.006); i.cyl(P(-0.61, 0.615, 0.985), P(-0.61, 0.607, 0.985), 0.012, 'chrome', 10)    # boîte à gants
    for k, x in enumerate((0.12, 0.17, 0.22)): i.box((x, 0.618, 0.895), (x + 0.03, 0.606, 0.94), 'chrome', 0.004)    # commandes de chauffage
    # Colonne, pédales, levier, frein à main.
    hub = P(DRV, 0.36, 1.02); col = Vector((0, math.cos(math.radians(28)), math.sin(math.radians(28))))             # axe de la colonne, vers le conducteur (Blender)
    i.cyl(hub - col * 0.42, hub - col * 0.03, 0.026, 'dash', 12); i.box((DRV - 0.03, 0.60, 0.94), (DRV + 0.14, 0.565, 0.965), 'chrome', 0.006)
    for x, w_, z in ((DRV + 0.22, 0.06, 0.60), (DRV + 0.06, 0.07, 0.62), (DRV - 0.12, 0.05, 0.58)): i.box((x - w_ / 2, 0.86, z - 0.04), (x + w_ / 2, 0.84, z + 0.05), 'trim_black', 0.008, rot=Matrix.Rotation(0.5, 3, 'X'))
    i.cyl(P(0.02, 0.30, 0.55), P(0.07, 0.22, 0.93), 0.011, 'chrome', 8)
    sphere(i, P(0.07, 0.22, 0.945), 0.028, 'trim_black')
    i.box((0.15, 0.72, 0.80), (0.19, 0.58, 0.83), 'trim_black', 0.008)
    # Banquette : assise et dossier à bourrelets.
    def cushion(f0, f1, z0, z1, lean=0.0, piv=None):
        xs = np.linspace(-0.80, 0.80, 49); rows = []
        ring = [(f0, z0), (f0 + 0.02, z1 - 0.04), (lerp(f0, f1, 0.12), z1), (lerp(f0, f1, 0.5), z1 + 0.012), (lerp(f0, f1, 0.88), z1), (f1 - 0.02, z1 - 0.04), (f1, z0)]
        for x in xs:
            puff = 0.016 * abs(math.sin((x + 0.8) / 1.6 * math.pi * 8)) ** 0.6; edge = smooth((0.80 - abs(x)) / 0.05)
            rows.append([P(x, f, z0 + (z - z0) * edge + (puff if j in (2, 3, 4) else 0)) for j, (f, z) in enumerate(ring)])
        faces = i.loft(rows, 'vinyl', (0, 0, 1))
        for x in (-0.80, 0.80): faces += i.loft([[P(x, f, z0) for f, z in ring], [P(x, f, z0 + 0.001) for f, z in ring]], 'vinyl')
        if lean:
            R = Matrix.Rotation(lean, 3, 'X'); pv = P(*piv)
            for v in {v for f in faces for v in f.verts}: v.co = R @ (v.co - pv) + pv
    i.box((-0.80, 0.14, 0.46), (0.80, -0.50, 0.58), 'vinyl_dark', 0.02)
    cushion(0.16, -0.38, 0.56, 0.72)
    cushion(-0.30, -0.44, 0.66, 1.30, lean=-0.15, piv=(0, -0.37, 0.70))
    # Garnitures : pavillon, paroi arrière, pare-soleil, rétroviseur central.
    i.loft([[P(-0.76, 0.44, 1.705), P(0.76, 0.44, 1.705)], [P(-0.76, -0.56, 1.705), P(0.76, -0.56, 1.705)]], 'headliner', (0, 0, -1))
    for s in (1, -1): i.loft([[P(s * 0.76, 0.44, 1.705), P(s * 0.76, -0.56, 1.705)], [P(s * 0.80, 0.44, 1.675), P(s * 0.80, -0.56, 1.675)]], 'headliner', (-s, 0, -1))
    i.loft([[P(-0.93, CABR + 0.012, 0.46), P(0.93, CABR + 0.012, 0.46)], [P(-0.93, CABR + 0.012, 1.17), P(0.93, CABR + 0.012, 1.17)]], 'vinyl_dark', (0, -1, 0))
    for s in (1, -1): i.box((s * 0.18, 0.44, 1.675), (s * 0.66, 0.30, 1.69), 'headliner', 0.005, rot=Matrix.Rotation(-0.12, 3, 'X'))
    i.cyl(P(0, 0.455, 1.69), P(0, 0.40, 1.62), 0.007, 'trim_black', 8); i.box((-0.11, 0.405, 1.585), (0.11, 0.39, 1.645), 'trim_black', 0.008)
    i.finish()
    m = Part('mirror_center'); m.quad(P(0.10, 0.389, 1.59), P(-0.10, 0.389, 1.59), P(-0.10, 0.389, 1.64), P(0.10, 0.389, 1.64), 'mirror', (0, 1, 0)); m.finish(origin=(0, 0.389, 1.615))
    # Volant : jante, deux branches, moyeu. Axe -Y local (= +Z glTF) le long de la colonne, vers le conducteur.
    w = Part('steering_wheel'); R, r = 0.195, 0.013; rows = []
    for a in np.linspace(0, 2 * math.pi, 41):
        rows.append([Vector(((R + r * math.cos(b)) * math.cos(a), r * math.sin(b), (R + r * math.cos(b)) * math.sin(a))) for b in np.linspace(0, 2 * math.pi, 9)])
    w.loft(rows, 'trim_black')
    w.cyl(Vector((-R, 0.02, 0)), Vector((R, 0.02, 0)), 0.012, 'chrome', 8); w.cyl(Vector((0, 0.0, 0)), Vector((0, 0.05, 0)), 0.045, 'trim_black', 16); w.cyl(Vector((0, 0.05, 0)), Vector((0, 0.07, 0)), 0.03, 'dash', 12)
    rot = frame(col, (0, 0, 1)); M = Matrix.Translation(hub) @ rot.to_4x4()
    for v in w.bm.verts: v.co = M @ v.co
    w.finish(origin=(hub.x, -hub.y, hub.z), rot=rot)
    # Combiné d'instruments : quad incliné vers le conducteur, aiguilles devant.
    n = Vector((0, math.cos(math.radians(14)), math.sin(math.radians(14)))); up = Vector((0, -math.sin(math.radians(14)), math.cos(math.radians(14))))
    c = P(DRV, 0.535, 1.045); W, H = 0.38, 0.14; left = Vector((1, 0, 0))                                             # +x = gauche du conducteur
    cl = Part('cluster')
    a, b2, c2, d2 = c + left * W / 2 - up * H / 2, c - left * W / 2 - up * H / 2, c - left * W / 2 + up * H / 2, c + left * W / 2 + up * H / 2
    cl.quad(a, b2, c2, d2, 'screen_gauges', tuple(n), uv=True); cl.finish()
    dials = {'speed': (0.30, 0.50, 0.056), 'rpm': (0.70, 0.50, 0.056), 'fuel': (0.075, 0.50, 0.030), 'temp': (0.925, 0.50, 0.030)}
    rotn = frame(n, up)
    for k, (u, v, rad) in dials.items():
        pos = c + left * (0.5 - u) * W + up * (v - 0.5) * H + n * 0.004
        nd = Part('needle_' + k)
        nd.box((-0.0022, 0.0, -0.012), (0.0022, 0.0016, rad * 0.9), 'lamp_blink'); nd.cyl(Vector((0, 0.0, 0)), Vector((0, -0.004, 0)), 0.007, 'trim_black', 10)
        Mn = Matrix.Translation(pos) @ rotn.to_4x4()
        for vv in nd.bm.verts: vv.co = Mn @ vv.co
        nd.finish(origin=(pos.x, -pos.y, pos.z), rot=rotn)
        CLUSTER[k] = {'uv': [u, v], 'radius_m': rad, 'radius_uv_x': round(rad / W, 4)}
    CLUSTER['_quad'] = {'width': W, 'height': H}

def build_wipers():
    n = Vector((0, -0.793, 0.609))            # normale extérieure du pare-brise (Blender)
    for name, x in (('wiper_l', 0.42), ('wiper_r', -0.30)):
        w = Part(name); piv = P(x, 0.905, 1.158) + n * 0.012
        rot = frame(n, Vector((-1, 0, 0)))                    # au repos : couché vers la droite du véhicule, le long du bas du vitrage
        w.box((-0.006, 0.0, 0.0), (0.006, 0.006, 0.40), 'trim_black'); w.box((-0.009, -0.004, 0.14), (0.009, 0.002, 0.52), 'rubber'); w.cyl(Vector((0, 0.004, 0)), Vector((0, -0.012, 0)), 0.014, 'trim_black', 10)
        M = Matrix.Translation(piv) @ rot.to_4x4()
        for v in w.bm.verts: v.co = M @ v.co
        w.finish(origin=(piv.x, -piv.y, piv.z), rot=rot)

# ----------------------------------------------------------------------------- occlusion ambiante par sommet
def hemi(n):
    out = []
    for i in range(n):
        u = (i + 0.5) / n; ph = i * 2.399963229728653; r = math.sqrt(u); out.append((r * math.cos(ph), r * math.sin(ph), math.sqrt(1 - u)))
    return out
def bake_ao(R=0.9, nrays=22, lo=0.36):
    skip = ('glass', 'lamp_', 'screen_', 'mirror')
    verts, polys = [], []
    meshes = [o for o in OBJS.values() if o.type == 'MESH']
    for o in meshes:
        me, mw, base = o.data, o.matrix_world, len(verts)
        verts.extend(mw @ v.co for v in me.vertices); names = [m.name for m in me.materials]
        polys.extend(tuple(base + i for i in p.vertices) for p in me.polygons if not names[p.material_index].startswith(skip))
    b = len(verts); verts.extend([Vector((-50, -50, 0)), Vector((50, -50, 0)), Vector((50, 50, 0)), Vector((-50, 50, 0))]); polys.append((b, b + 1, b + 2, b + 3))
    bvh = BVHTree.FromPolygons(verts, polys, all_triangles=False, epsilon=0.0); dirs = hemi(nrays); total = 0
    for o in meshes:
        me, mw = o.data, o.matrix_world; m3 = mw.to_3x3(); names = [m.name for m in me.materials]
        double = [not m.use_backface_culling for m in me.materials]
        ca = me.color_attributes['Col']; cols = np.ones((len(me.loops), 4), np.float32); cache = {}
        for p in me.polygons:
            if names[p.material_index].startswith(skip): continue
            fn = (m3 @ p.normal).normalized(); fc = mw @ p.center
            for li in p.loop_indices:
                vi = me.loops[li].vertex_index; nv = (m3 @ me.vertices[vi].normal).normalized() if p.use_smooth else fn
                key = (vi, int(nv.x * 6), int(nv.y * 6), int(nv.z * 6)); a = cache.get(key)
                if a is None:
                    pw = mw @ me.vertices[vi].co; tc = fc - pw; best = 0.0
                    for sgn in ((1, -1) if double[p.material_index] else (1,)):          # tôle vue des deux côtés : on garde la face la plus dégagée
                        nn = nv * sgn; org = pw + nn * 0.012 + (tc.normalized() * min(0.02, tc.length * 0.5) if tc.length > 1e-6 else Vector())
                        t = nn.orthogonal().normalized(); bb = nn.cross(t); occ = 0.0
                        for dx, dy, dz in dirs:
                            hit = bvh.ray_cast(org, t * dx + bb * dy + nn * dz, R)
                            if hit[0] is not None: occ += 1.0 - hit[3] / R
                        best = max(best, 1.0 - occ / nrays)
                    a = lo + (1 - lo) * best; cache[key] = a; total += 1
                cols[li, :3] = a
        ca.data.foreach_set('color', cols.reshape(-1)); me.update()
    log(f'AO : {total} échantillons')

# ----------------------------------------------------------------------------- aperçus et export
def preview(views):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = True; sc.cycles.samples = 28
    sc.render.threads_mode = 'FIXED'; sc.render.threads = 4; sc.render.resolution_x, sc.render.resolution_y = 900, 506; sc.view_settings.view_transform = 'AgX'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'HOSEK_WILKIE'; sky.sun_direction = Vector((0.5, -0.6, 0.62)).normalized(); sky.turbidity = 2.6
    nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.5
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 4.0; sun.data.angle = 0.03
    sun.rotation_euler = Vector((0.5, -0.6, 0.62)).to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(sun)
    gm = bpy.data.meshes.new('ground'); gm.from_pydata([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [], [(0, 1, 2, 3)])
    g = bpy.data.objects.new('ground', gm); sc.collection.objects.link(g); gmat = bpy.data.materials.new('g'); gmat.use_nodes = True
    next(n for n in gmat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (0.16, 0.15, 0.13, 1); gm.materials.append(gmat)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = 0.02
    for name, loc, tgt, lens, pose in views:
        if pose == 'open':
            OBJS['door_fl'].rotation_euler.z = math.radians(-62); OBJS['hood'].rotation_euler.x = math.radians(-50); OBJS['tailgate'].rotation_euler.x = math.radians(-88)
        cam.location = P(*loc); cam.rotation_euler = (P(*tgt) - P(*loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
        sc.render.filepath = os.path.join(WORK, 'previews', name + '.png'); bpy.ops.render.render(write_still=True); log('aperçu', name)
        if pose == 'open':
            OBJS['door_fl'].rotation_euler.z = 0; OBJS['hood'].rotation_euler.x = 0; OBJS['tailgate'].rotation_euler.x = 0
    for o in (sun, g, cam): bpy.data.objects.remove(o)

def gl(v): return [round(v.x, 4), round(v.z, 4), round(-v.y, 4)]
def export():
    raw = os.path.join(WORK, 'pickup_raw.glb'); out = os.path.join(OUT, 'pickup.glb')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=raw, export_format='GLB', export_yup=True, export_apply=True, export_extras=True, use_selection=True,
                              export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True,
                              export_cameras=False, export_lights=False, export_animations=False, export_tangents=False)
    r = subprocess.run(['node', os.path.join(ROOT, 'tools', 'optimize-glb.mjs'), raw, out, '--tex', '1024'], capture_output=True, text=True, cwd=os.path.join(ROOT, 'tools'))
    if r.returncode != 0: raise SystemExit('optimize-glb : ' + r.stderr[-1500:])
    rep = json.loads(r.stdout.strip().splitlines()[-1]); log('optimisé', rep)
    pos = {k: gl(o.matrix_world.translation) for k, o in OBJS.items()}
    spec = {
        'name': 'pickup', 'label': 'Pick-up Timberline 75 (dessin original, sans marque)', 'file': 'assets/models/vehicles/pickup.glb', 'generator': 'tools/blender/build_pickup.py',
        'units': 'metres', 'frame': 'glTF : +Z vers l\'avant, +Y haut, +X = côté gauche du véhicule (conducteur) ; origine au sol entre les essieux',
        'triangles': rep['triangles'], 'file_kb': rep['ko'], 'size_xyz': rep['size'],
        'wheelbase': 2 * WB, 'track': 2 * TRACK, 'wheel_radius': WR, 'wheel_width': WW, 'ground_clearance': 0.26,
        'wheels': {k: pos[k] for k in ('wheel_fl', 'wheel_fr', 'wheel_rl', 'wheel_rr')}, 'wheel_axis': 'rotation.x = roulement ; braquage : rotation.y du nœud (roues avant)',
        'doors': {'door_fl': {'hinge': pos['door_fl'], 'axis': 'y', 'open_deg': -62}, 'door_fr': {'hinge': pos['door_fr'], 'axis': 'y', 'open_deg': 62}},
        'hood': {'hinge': pos['hood'], 'axis': 'x', 'open_deg': -50}, 'tailgate': {'hinge': pos['tailgate'], 'axis': 'x', 'open_deg': -88},
        'spin_nodes': 'steering_wheel, needle_*, wiper_* : tourner autour de l\'axe Z LOCAL du nœud, q = q_repos * rotZ(angle)',
        'steering_wheel': {'pos': pos['steering_wheel'], 'diameter': 0.39, 'turns_lock_to_lock': 3.2},
        'cluster': {'material': 'screen_gauges', 'note': 'u de 0 (gauche du conducteur) à 1, v de 0 (bas) à 1 ; aiguille à 0 rad = verticale ; angle positif = sens horaire vu du conducteur = rotZ(-angle)',
                    'dials': {k: v for k, v in CLUSTER.items() if not k.startswith('_')}, 'quad': CLUSTER['_quad'],
                    'ranges': {'speed': {'min': 0, 'max': 160, 'unit': 'km/h', 'deg': [-125, 125]}, 'rpm': {'min': 0, 'max': 6, 'unit': 'x1000 tr/min', 'deg': [-125, 125]},
                               'fuel': {'min': 0, 'max': 1, 'deg': [-55, 55]}, 'temp': {'min': 0, 'max': 1, 'deg': [-55, 55]}}},
        'wipers': {'wiper_l': pos['wiper_l'], 'wiper_r': pos['wiper_r'], 'sweep_deg': 105, 'note': 'repos = couché vers la droite ; balayage : rotZ(-angle), angle de 0 à sweep_deg'},
        'lights': LIGHTS, 'light_materials': 'lamp_head, lamp_tail, lamp_brake, lamp_blink, lamp_reverse, lamp_dome : émissif piloté par le jeu (matériau à cloner par nœud)',
        'screens': {'screen_gauges': 'cluster', 'screen_plate': ['plate_front', 'plate_rear']}, 'plate_text': 'BPV 483',
        'empties': {k: pos[k] for k, o in OBJS.items() if o.type == 'EMPTY'}, 'driver_side': 'gauche (+X)',
        'materials': sorted(MATS), 'vertex_colors': 'COLOR_0 = occlusion ambiante cuite', 'textures': [],
        'nodes': sorted(OBJS),
    }
    json.dump(spec, open(os.path.join(OUT, 'pickup.json'), 'w'), indent=1, ensure_ascii=False)
    log('fiche écrite')

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.unit_settings.system = 'METRIC'
    materials(); build_body(); build_hood(); build_glass()
    build_door(1, 'door_fl'); build_door(-1, 'door_fr'); build_tailgate(); build_lights(); build_plates()
    for name, s, f in (('wheel_fl', 1, WB), ('wheel_fr', -1, WB), ('wheel_rl', 1, -WB), ('wheel_rr', -1, -WB)): build_wheel(name, s, f)
    build_interior(); build_wipers()
    empty('seat_driver', DRV, -0.12, 0.78); empty('seat_passenger', -DRV, -0.12, 0.78); empty('dog_seat', -DRV, -0.08, 0.74)
    empty('eye_driver', DRV, -0.10, 1.43); empty('cam_hood', 0, 1.05, 1.32); empty('cam_bumper', 0, 2.68, 0.66)
    empty('exhaust_tip', -0.62, -2.64, 0.36); empty('fuel_cap', 0.99, -0.95, 0.95); empty('hitch', 0, -2.775, 0.52); empty('bed_floor', 0, -1.60, BEDZ)
    tris = sum(len(p.vertices) - 2 for o in OBJS.values() if o.type == 'MESH' for p in o.data.polygons); log('objets', len(OBJS), 'triangles', tris)
    bpy.context.view_layer.update()
    bake_ao()
    if '--previews' in sys.argv:
        os.makedirs(os.path.join(WORK, 'previews'), exist_ok=True)
        preview([('front34', (3.6, 5.6, 1.9), (0, 0.2, 0.85), 50, None), ('rear34', (-3.8, -5.8, 2.2), (0, -0.4, 0.8), 50, None),
                 ('cockpit', (DRV, -0.10, 1.43), (0.1, 2.0, 1.12), 16, None), ('open', (4.6, 2.6, 2.3), (0.2, 0.2, 0.9), 40, 'open')])
    if '--no-export' not in sys.argv: export()
    log('terminé')

main()
