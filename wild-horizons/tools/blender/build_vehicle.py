#!/usr/bin/env python3
"""Véhicules du joueur — dessins originaux, sans marque, engendrés à partir d'une fiche de cotes.

    python3 -I tools/blender/build_vehicle.py <pickup|warden|marten|all> [--previews] [--no-export]

Carrosserie : une coque lissée, tendue entre des sections transversales (bas de caisse, flanc galbé, épaule, serre en
super-ellipse) le long de profils continus (capot, pare-brise, pavillon, poupe). Les passages de roue sont découpés
dans la coque, les ouvrants (portières, capot, hayon) en sont détachés avec leur charnière.
Repère de construction : (x latéral, f vers l'avant, z haut), +x = côté GAUCHE du véhicule (conducteur).
Blender (x, -f, z)  ->  glTF (x, z, f) : le modèle regarde +Z, origine au sol entre les essieux.
Sortie : assets/models/vehicles/<id>.glb + <id>.json. Aucune texture : couleurs unies, occlusion ambiante par sommet.
"""
import bpy, bmesh, math, os, sys, json, subprocess, time
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
WORK = os.environ.get('WH_WORK') or os.path.join(ROOT, 'tools', '.cache', 'vehicles')
OUT = os.path.join(ROOT, 'assets', 'models', 'vehicles')
os.makedirs(WORK, exist_ok=True); os.makedirs(OUT, exist_ok=True)
T0 = time.time()
def log(*a): print(f'[véhicule {time.time() - T0:6.1f}s]', *a, flush=True)

# ----------------------------------------------------------------------------- fiches
BASE = dict(taper_n=0.05, taper_t=0.03, rn=0.17, rt=0.10, rz=0.10, lift_n=0.12, lift_t=0.10, belt_rise=0.02, deck=0.05, roof_sag=0.03,
            tuck=0.05, shoulder_in=0.012, crease=0.006, flare=0.03, flare_w=0.085, rs=0.05, bow=0.05, crown_h=0.012, crown_r=0.022,
            n_hood=3.4, n_cab=7.5, tum=0.1, clad_rows=0, privacy=False, spare=False, rails=False, steps=False, bar=False,
            pillars=[], solid=[], seats_rear=False, flare_mat='trim_black', bumper_mat='trim_black', grille='bars', lamps='rect', rim='six',
            rim_r=0.225, paint='#2a3f31', vinyl='#6d4f36', vinyl_dark='#3f2d20', tyre_text='#0e0e0e', tyre='TRAILGRIP H/T', tyre_size='265/65 R17', rub=False)
SPECS = {
    'pickup': dict(label='Pick-up Timberline', kind='pickup', WB=1.65, TRACK=0.83, WR=0.39, WW=0.27, ARCH=0.50, NOSE=2.58, TAIL=-2.72,
                   COWL=0.98, ROOF_F=0.40, ROOF_R=-0.50, CAB_R=-0.585, ROCK=0.44, BELT=1.12, SH_N=1.07, HOOD=1.17, HOOD_N=1.12, ROOF=1.84, W=0.975,
                   DOOR_F=0.90, DOOR_R=-0.28, DRV=0.42, BED_F=-0.66, BED_Z=0.70, pillars=[(-0.38, -0.28)], solid=[(-0.585, -0.38)],
                   bumper_mat='chrome', grille='bars', lamps='rect', rim='six', steps=True, bar=True, paint='#27402f', plate='BPV 483', tyre_text='#d8d5ca', tyre='TRAILGRIP A/T', tyre_size='LT265/75 R16', rub=True),
    'warden': dict(label='4×4 Warden', kind='suv', WB=1.40, TRACK=0.82, WR=0.40, WW=0.275, ARCH=0.51, NOSE=2.30, TAIL=-2.40,
                   COWL=0.80, ROOF_F=0.22, ROOF_R=-2.08, CAB_R=-2.30, ROCK=0.45, BELT=1.14, SH_N=1.10, HOOD=1.20, HOOD_N=1.15, ROOF=1.88, W=0.965,
                   DOOR_F=0.72, DOOR_R=-0.38, DRV=0.41, pillars=[(-0.48, -0.38), (-1.36, -1.27)], solid=[(-2.40, -1.96)], n_hood=3.6, n_cab=8.0, tum=0.1,
                   clad_rows=1, privacy=True, rails=True, steps=True, seats_rear=True, grille='bands', lamps='wide', rim='twin', paint='#3a4a55',
                   vinyl='#2b2b2d', vinyl_dark='#1c1c1e', plate='BPV 716'),
    'marten': dict(label='Tout-terrain Marten', kind='suv', WB=1.15, TRACK=0.735, WR=0.36, WW=0.235, ARCH=0.46, NOSE=1.90, TAIL=-1.90,
                   COWL=0.62, ROOF_F=0.16, ROOF_R=-1.66, CAB_R=-1.82, ROCK=0.41, BELT=1.05, SH_N=1.02, HOOD=1.10, HOOD_N=1.07, ROOF=1.74, W=0.85,
                   DOOR_F=0.56, DOOR_R=-0.52, DRV=0.36, pillars=[(-0.62, -0.52)], solid=[(-1.90, -1.56)], n_hood=4.4, n_cab=9.0, tum=0.075, rn=0.13, rt=0.08,
                   flare=0.045, clad_rows=2, spare=True, rails=True, seats_rear=True, grille='mesh', lamps='round', rim='steel', rim_r=0.205,
                   paint='#b9a472', vinyl='#3a3a38', vinyl_dark='#232322', taper_n=0.03, bow=0.035, plate='BPV 259', tyre='TRAILGRIP M/T', tyre_size='215/80 R15'),
}
class Spec:
    def __init__(s, name):
        s.__dict__.update(BASE); s.__dict__.update(SPECS[name]); s.name = name
S = None

def P(x, f, z): return Vector((x, -f, z))
def clamp(v, a=0.0, b=1.0): return a if v < a else b if v > b else v
def smooth(t): t = clamp(t); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
def quarter(u): return 1 - math.sqrt(max(0.0, 1 - clamp(u) ** 2))      # 0 → 1, tangente verticale à l'arrivée

# ----------------------------------------------------------------------------- profils continus
def w_plan(f):
    w = S.W * (1 - S.taper_n * smooth((f - (S.NOSE - 1.0)) / 1.0) ** 2 - S.taper_t * smooth((S.TAIL + 0.8 - f) / 0.8) ** 2)
    return w - S.rn * 0.85 * quarter((f - (S.NOSE - S.rn)) / S.rn) - S.rt * 0.85 * quarter((S.TAIL + S.rt - f) / S.rt)
def z_bot(f): return S.ROCK + S.lift_n * smooth((f - (S.NOSE - 0.62)) / 0.62) + S.lift_t * smooth((S.TAIL + 0.55 - f) / 0.55)
def z_sh(f):
    if f >= S.COWL: return lerp(S.BELT, S.SH_N, smooth((f - S.COWL) / (S.NOSE - S.COWL)))
    return S.BELT + S.belt_rise * smooth((S.COWL - f) / (S.COWL - S.TAIL))
def green_t(f):
    """0 sur le capot, 1 sous le pavillon : part de hauteur de serre à cette station."""
    if f >= S.COWL or f <= S.CAB_R: return 0.0
    if f >= S.ROOF_F: return (S.COWL - f) / (S.COWL - S.ROOF_F)
    if f >= S.ROOF_R: return 1.0
    return ((f - S.CAB_R) / (S.ROOF_R - S.CAB_R)) ** 0.8
def z_top(f):
    if f >= S.COWL:
        return lerp(S.HOOD, S.HOOD_N, smooth((f - S.COWL) / (S.NOSE - S.COWL)) ** 1.3) - S.rz * 0.5 * quarter((f - (S.NOSE - S.rz)) / S.rz)
    base = S.HOOD if f >= S.ROOF_F else z_sh(f) + S.deck
    k = clamp((f - (S.ROOF_F + S.ROOF_R) / 2) / ((S.ROOF_F - S.ROOF_R) / 2), -1, 1)
    return lerp(base, S.ROOF - S.roof_sag * k * k, green_t(f)) - (S.rt * 0.4 * quarter((S.TAIL + S.rt - f) / S.rt) if f < S.CAB_R else 0)
def in_bed(f): return S.kind == 'pickup' and f <= S.BED_F + 1e-6
def arch_d(f, z):
    """Distance au bord du passage de roue le plus proche (négative à l'intérieur) et centre de ce passage."""
    best = (9.0, 0.0)
    for fa in (S.WB, -S.WB):
        d = math.hypot(f - fa, z - S.WR) - S.ARCH
        if d < best[0]: best = (d, fa)
    return best
def side_x(f, z):
    zb, zs = z_bot(f), z_sh(f); t = clamp((z - zb) / (zs - zb))
    x = w_plan(f) * (1 - S.tuck * (1 - t) ** 2.2 - S.shoulder_in * t ** 4) + S.crease * math.exp(-((t - 0.74) / 0.05) ** 2)
    d, _ = arch_d(f, z)
    return x + S.flare * math.exp(-(max(d, 0.0) / S.flare_w) ** 2) * smooth((0.34 - d) / 0.1)
def bow(f, x):
    """Galbe en plan du pare-brise et de la lunette : le milieu avance par rapport aux montants."""
    k = smooth((S.COWL + 0.22 - f) / 0.2) * smooth((f - (S.ROOF_F - 0.3)) / 0.25)
    return S.bow * k * (1 - clamp(abs(x) / S.W) ** 2)

TS = [0.12, 0.25, 0.38, 0.5, 0.62, 0.72, 0.8, 0.9, 1.0]
KS, KC = [0.05, 0.3, 0.56, 0.8, 0.965], [0.955, 0.72, 0.48, 0.22, 0.0]
J_SILL, J_SIDE, J_SH, J_GLASS, J_RAIL, J_TOP, NR = 2, 3, 12, 13, 17, 19, 24

def lower(f):
    zb, zs = z_bot(f), z_sh(f); xs = side_x(f, zb); r = S.rs
    xin = S.TRACK - S.WW / 2 - 0.07 if any(abs(f - fa) < S.ARCH + 0.02 for fa in (S.WB, -S.WB)) else None
    rows = [(0.0, f, zb), (0.55 * (xin or xs), f, zb), ((xin or xs - r), f, zb), (xs - 0.012, f, zb + r * 0.75)]
    raw = [(f, zb), (f, zb), (f, zb), (f, zb + r * 0.75)]
    for t in TS:
        z = lerp(zb + r, zs, t); raw.append((f, z)); ff, zz = f, z
        d, fa = arch_d(f, z)
        if d < 0:                       # dans le passage de roue : ramené sur son bord
            v = Vector((f - fa, z - S.WR)); v = v * (S.ARCH / max(v.length, 1e-5)); ff, zz = fa + v.x, S.WR + v.y
        rows.append((side_x(ff, zz), ff, zz))
    d, fa = arch_d(f, zb + r * 0.75)
    if d < 0:
        v = Vector((f - fa, zb + r * 0.75 - S.WR)); v = v * (S.ARCH / max(v.length, 1e-5)); rows[3] = (side_x(fa + v.x, S.WR + v.y), fa + v.x, S.WR + v.y)
    return rows, raw

def upper(f):
    zs = z_sh(f); w = side_x(f, zs)
    if in_bed(f):                                                      # benne : ridelle, paroi intérieure, plancher
        zr, xi, zf = zs + 0.022, w - 0.085, S.BED_Z
        return [(w - 0.012, f, zr), (w - 0.07, f, zr), (w - 0.082, f, zs + 0.004), (xi, f, lerp(zf, zs, 0.66)), (xi, f, lerp(zf, zs, 0.33)), (xi, f, zf + 0.04),
                (xi - 0.035, f, zf), (0.66 * xi, f, zf), (0.4 * xi, f, zf), (0.2 * xi, f, zf), (0.0, f, zf)]
    zt, g = z_top(f), green_t(f); n = lerp(S.n_hood, S.n_cab, smooth(g * 3)); e = 2 / n; tum = S.tum * smooth(g * 1.5); h = zt - zs
    c45 = math.cos(math.pi / 4) ** e; crown = lerp(S.crown_h, S.crown_r, g); out = []
    def pt(c, s_):
        x = w * c * (1 - tum * s_); z = zs + h * s_ + crown * (1 - c * c) * s_
        out.append((x, f + bow(f, x) * s_, z))
    for k in KS: s_ = k * c45; pt(math.cos(math.asin(s_ ** (1 / e))) ** e, s_)
    pt(c45, c45)
    for k in KC: c = k * c45; pt(c, math.sin(math.acos(c ** (1 / e))) ** e if c > 0 else 1.0)
    return out

def stations():
    fs, keys = set(), set()
    def add(v, key=False):
        if S.TAIL - 1e-6 <= v <= S.NOSE + 1e-6: fs.add(round(v, 4)); key and keys.add(round(v, 4))
    def span(a, b, step):
        n = max(1, int(math.ceil((a - b) / step)))
        for k in range(n + 1): add(a - (a - b) * k / n)
    for a in (0, 20, 40, 58, 74, 90):
        add(S.NOSE - S.rn * (1 - math.sin(math.radians(a))), True); add(S.TAIL + S.rt * (1 - math.sin(math.radians(a))), True)
    ks = {S.NOSE - S.rn, S.COWL, S.ROOF_F, S.ROOF_R, S.CAB_R, S.DOOR_F, S.DOOR_R, S.TAIL + S.rt}
    for a, b in S.pillars + S.solid: ks.update((a, b))
    if S.kind == 'pickup': ks.add(S.BED_F)
    ks = sorted((k for k in ks if S.TAIL + S.rt - 1e-6 <= k <= S.NOSE - S.rn + 1e-6), reverse=True)
    for k in ks: add(k, True)
    for a, b in zip(ks, ks[1:]): span(a, b, 0.11)
    for fa in (S.WB, -S.WB):
        span(min(fa + S.ARCH + 0.12, S.NOSE - S.rn), max(fa - S.ARCH - 0.12, S.TAIL + S.rt), 0.042); add(fa + S.ARCH, True); add(fa - S.ARCH, True)
    span(S.COWL, S.ROOF_F, 0.06); span(S.ROOF_R, S.CAB_R, 0.05)
    out = []
    for v in sorted(fs, reverse=True):
        if out and out[-1] - v < 0.014:
            if v in keys and out[-1] not in keys: out[-1] = v
            elif v not in keys: continue
            else: out.append(v)
        else: out.append(v)
    return out

# ----------------------------------------------------------------------------- matériaux
MATS = {}
def hexlin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c)
def mat(name, color, rough=0.6, metal=0.0, alpha=1.0, emit=None, double=True, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*hexlin(color), 1.0)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.05
    if alpha < 1.0: b.inputs['Alpha'].default_value = alpha; m.surface_render_method = 'BLENDED'
    if emit: b.inputs['Emission Color'].default_value = (*hexlin(emit), 1.0); b.inputs['Emission Strength'].default_value = 1.0
    m.use_backface_culling = not double
    MATS[name] = m; return m
def materials():
    mat('paint', S.paint, 0.36, 0.45, coat=1.0)
    mat('paint_bed', '#101112', 0.9); mat('underbody', '#0c0d0e', 0.88); mat('trim_black', '#0d0d0e', 0.62)
    mat('chrome', '#eef1f3', 0.06, 1.0); mat('alloy', '#b9bcc0', 0.3, 0.9); mat('disc', '#7d8085', 0.38, 1.0); mat('caliper', '#55575b', 0.5, 0.7)
    mat('rubber', '#0b0b0b', 0.9); mat('engine', '#3a4750', 0.55, 0.4); mat('gap', '#050506', 0.95); mat('lens_amber', '#c26a16', 0.18); mat('tyre_text', S.tyre_text, 0.82)
    mat('glass', '#9fb5ad', 0.03, 0.0, alpha=0.24); mat('glass_dark', '#27302e', 0.03, 0.0, alpha=0.62); mat('mirror', '#f0f2f2', 0.03, 1.0, double=False)
    mat('vinyl', S.vinyl, 0.58); mat('vinyl_dark', S.vinyl_dark, 0.62); mat('dash', '#222224', 0.7); mat('headliner', '#b7af9d', 0.92); mat('floor_mat', '#161514', 0.9)
    mat('lamp_head', '#f1efe6', 0.14, 0.95, emit='#fff1d0', double=False); mat('lamp_tail', '#7a0f0c', 0.25, emit='#ff2a14', double=False)
    mat('lamp_brake', '#8c100c', 0.25, emit='#ff2010', double=False); mat('lamp_blink', '#b86a12', 0.25, emit='#ff9a1a', double=False)
    mat('lamp_reverse', '#e8e6de', 0.2, emit='#ffffff', double=False); mat('lamp_dome', '#efe7d2', 0.4, emit='#ffe2b0', double=False)
    mat('screen_gauges', '#101010', 0.35, emit='#ffffff', double=False); mat('screen_plate', '#e9e6d8', 0.5, double=False)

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
    def face(s, pts, m, out=None):
        """Facette libre (3 ou 4 points Blender) ; out : direction vers l'extérieur pour orienter la normale."""
        uniq = []
        for p in pts:
            if not any((p - q).length < 2e-4 for q in uniq): uniq.append(p)
        if len(uniq) < 3: return None
        try: f = s.bm.faces.new([s.bm.verts.new(p) for p in uniq])
        except ValueError: return None
        f.normal_update()
        if out is not None and f.normal.dot(out) < 0: f.normal_flip()
        s._own([f], m); return f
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
        """lo/hi en repère véhicule (x, f, z). rot : Matrix 3x3 appliquée autour de pivot (repère Blender)."""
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
        vs = [[s.bm.verts.new(Vector((c.x + side * p[0], c.y + p[1] * math.cos(i * 2 * math.pi / n), c.z + p[1] * math.sin(i * 2 * math.pi / n)))) for p in prof] for i in range(n)]
        vs.append(vs[0])
        for i in range(n):
            for j in range(len(prof) - 1):
                if prof[j][1] < 1e-6 and prof[j + 1][1] < 1e-6: continue
                q = (vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1])
                if len(set(tuple(v.co) for v in q)) < 3: continue
                try: f = s.bm.faces.new(q if side > 0 else q[::-1])
                except ValueError: continue
                f.material_index = s.mi(prof[j][2] if len(prof[j]) > 2 else m); f.smooth = True
    def finish(s, origin=None, parent=None, rot=None, sharp=40.0, extras=None):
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

def revolve_f(pt, cx, cz, prof, m, n=24, hint=(0, -1, 0)):
    """Révolution autour de l'axe longitudinal passant par (cx, cz). prof : [(f, rayon)]."""
    rows = [[P(cx + r * math.cos(i * 2 * math.pi / n), f, cz + r * math.sin(i * 2 * math.pi / n)) for f, r in prof] for i in range(n + 1)]
    return pt.loft(rows, m, hint)

GLYPHS = {}
def glyph(text, size, depth):
    """Maillage d'un texte en relief (police intégrée de Blender), centré : x vers la droite, y vers le haut, z vers le lecteur."""
    key = (text, round(size, 4), round(depth, 4))
    if key in GLYPHS: return GLYPHS[key]
    def raw(t):
        cu = bpy.data.curves.new('txt', 'FONT'); cu.body = t; cu.size = size; cu.extrude = depth / 2; cu.resolution_u = 2; cu.space_character = 1.2; cu.space_word = 0.25
        ob = bpy.data.objects.new('txt', cu); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(ob); bpy.data.curves.remove(cu)
        return me
    me = raw(text)
    if 'H' not in GLYPHS: ref = raw('H'); ys = [v.co.y for v in ref.vertices]; GLYPHS['H'] = (min(ys) + max(ys)) / 2; bpy.data.meshes.remove(ref)
    xs = [v.co.x for v in me.vertices] or [0.0]; cx = (min(xs) + max(xs)) / 2; cy = GLYPHS['H']
    for v in me.vertices: v.co.x -= cx; v.co.y -= cy
    GLYPHS[key] = (me, max(xs) - min(xs)); return GLYPHS[key]

def emboss(pt, text, size, origin, right, up, m, depth=0.005):
    """Pose un texte en relief sur une pièce. right × up doit donner la normale sortante."""
    me, width = glyph(text, size, depth); right, up = Vector(right).normalized(), Vector(up).normalized(); n = right.cross(up)
    M = Matrix((right, up, n)).transposed().to_4x4(); M.translation = Vector(origin)
    tmp = me.copy(); tmp.transform(M); before = set(pt.bm.faces); pt.bm.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    pt._own([f for f in pt.bm.faces if f not in before], m, False); return width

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

# ----------------------------------------------------------------------------- coque
PARTS = {}
def part(name):
    if name not in PARTS: PARTS[name] = Part(name)
    return PARTS[name]
def door_name(s): return 'door_fl' if s > 0 else 'door_fr'

def classify(j, s, fm, culled):
    """Pièce et matériau d'une cellule de la coque (rang j, côté s, milieu fm). None : pas de tôle ici."""
    suv = S.kind == 'suv'; g = green_t(fm); door = S.DOOR_R < fm < S.DOOR_F
    if j < J_SILL: return ('body', 'underbody')
    if culled: return None
    if S.kind == 'pickup' and fm < S.CAB_R:
        if fm > S.BED_F: return None                                    # jour entre cabine et benne
        if j < J_SH: return ('body', 'trim_black' if j == J_SILL else 'paint')
        return ('body', 'paint' if j in (12, 14) else 'trim_black' if j == 13 else 'paint_bed')
    if j == J_SILL: return ('body', 'trim_black')
    if j < J_SH: return (door_name(s) if door else 'body', 'trim_black' if j < J_SIDE + S.clad_rows else 'paint')
    hood = S.COWL < fm < S.NOSE - S.rn * 0.5
    if fm > S.COWL: return ('hood' if hood and j >= J_GLASS + 1 else 'body', 'paint')
    if fm < S.CAB_R: return ('tailgate' if suv and j >= J_TOP else 'body', 'paint')
    if j == J_SH: return (door_name(s) if door else 'body', 'trim_black' if g > 0.1 else 'paint')
    if j < J_RAIL:
        if g < 0.16: return ('body', 'paint')
        if any(a < fm < b for a, b in S.solid): return ('body', 'paint')
        if any(a < fm < b for a, b in S.pillars): return ('body', 'trim_black')
        m = 'glass_dark' if S.privacy and fm < S.DOOR_R else 'glass'
        return (door_name(s) if door else 'glass', m)
    if j < J_TOP: return ('body', 'paint')
    if fm > S.ROOF_F: return ('glass', 'glass') if g > 0.05 else ('body', 'trim_black')
    if fm > S.ROOF_R: return ('body', 'paint')
    return ('tailgate' if suv else 'glass', 'glass_dark' if S.privacy else 'glass')

SHELL = {}
def build_shell():
    FS = stations(); R, RAW = [], []
    for f in FS:
        lo, raw = lower(f); R.append(lo + upper(f)); RAW.append(raw)
    SHELL.update(FS=FS, R=R)
    iDF, iDR = FS.index(round(S.DOOR_F, 4)), FS.index(round(S.DOOR_R, 4))
    def inside(i, j):
        if j >= len(RAW[i]) or j < J_SILL: return False
        return arch_d(*RAW[i][j])[0] < 1e-5
    near = [any(abs(f - fa) < S.ARCH + 0.02 for fa in (S.WB, -S.WB)) for f in FS]
    for i in range(len(FS) - 1):
        fm = (FS[i] + FS[i + 1]) / 2; zc = (z_bot(fm) + max(z_top(fm), z_sh(fm))) / 2
        for j in range(NR - 1):
            culled = (J_SILL <= j < J_SH and inside(i, j) and inside(i + 1, j) and inside(i, j + 1) and inside(i + 1, j + 1)) or (j == J_SILL and (near[i] or near[i + 1]))
            for s in (1, -1):
                cls = classify(j, s, fm, culled)
                if cls is None: continue
                pn, m = cls; q = [R[i][j], R[i + 1][j], R[i + 1][j + 1], R[i][j + 1]]
                if pn.startswith('door'):                               # jeu d'ouverture : la portière est un peu plus petite que sa baie
                    q = [(x, f - 0.005 if ii == iDF else f + 0.005 if ii == iDR else f, z + (0.006 if jj == J_SIDE else 0)) for (x, f, z), ii, jj in zip(q, (i, i + 1, i + 1, i), (j, j, j + 1, j + 1))]
                pts = [P(s * x, f, z) for x, f, z in q]; cen = sum(pts, Vector()) / 4
                out = cen - Vector((0, cen.y, zc)) if not (in_bed(fm) and j > J_SH) else Vector((-cen.x, 0, 1.5))
                part(pn).face(pts, m, out)
    # Faces avant et arrière : la dernière section, refermée d'un bord à l'autre.
    def cap(i, rows, hint, pick, K=10):
        for j in rows:
            a, b = R[i][j], R[i][j + 1]
            if abs(a[2] - b[2]) < 1e-4 and abs(a[0] - b[0]) < 1e-4: continue
            for k in range(K):
                c0, c1 = -1 + 2 * k / K, -1 + 2 * (k + 1) / K
                pn, m = pick(j, k, K, (a[2] + b[2]) / 2)
                part(pn).face([P(a[0] * c0, a[1], a[2]), P(a[0] * c1, a[1], a[2]), P(b[0] * c1, b[1], b[2]), P(b[0] * c0, b[1], b[2])], m, Vector((0, -hint, 0)))
    cap(0, range(J_SILL, NR - 1), 1, lambda j, k, K, z: ('body', 'trim_black' if j == J_SILL else 'paint'))
    last = len(FS) - 1
    if S.kind == 'suv':
        zb = z_bot(S.TAIL) + 0.2
        cap(last, range(J_SILL, NR - 1), -1, lambda j, k, K, z: ('tailgate' if 0 < k < K - 1 and z > zb else 'body', 'trim_black' if j == J_SILL else 'paint'))
    else:
        iC, iB = FS.index(round(S.CAB_R, 4)), FS.index(round(S.BED_F, 4))
        cap(iC, range(J_SILL, NR - 1), -1, lambda j, k, K, z: ('body', 'trim_black' if j == J_SILL else 'paint'))            # dos de cabine
        cap(iB, range(J_SILL, J_SH + 3), 1, lambda j, k, K, z: ('body', 'trim_black' if j == J_SILL else 'paint'))            # face avant de benne
        cap(last, range(J_SILL, 4), -1, lambda j, k, K, z: ('body', 'trim_black'))
    SHELL.update(iDF=iDF, iDR=iDR)

def arches():
    b = part('body')
    xin = S.TRACK - S.WW / 2 - 0.07
    for s in (1, -1):
        for fa in (S.WB, -S.WB):
            zb = z_bot(fa); a0 = math.asin(clamp((zb - S.WR) / S.ARCH, -1, 1)); N = 30; rows, well, fan = [], [], []
            for i in range(N + 1):
                a = a0 + (math.pi - 2 * a0) * i / N; c, sn = math.cos(a), math.sin(a)
                def at(r, dx): f = fa + c * r; z = S.WR + sn * r; return P(s * (side_x(f, z) + dx), f, z)
                rows.append([at(S.ARCH + 0.055, 0.002), at(S.ARCH + 0.048, 0.016), at(S.ARCH + 0.006, 0.02), at(S.ARCH - 0.004, 0.006), at(S.ARCH - 0.004, -0.05)])
                r = S.ARCH - 0.002; f = fa + c * r; z = S.WR + sn * r
                well.append([P(s * xin, f, z), P(s * (side_x(f, z) - 0.04), f, z)]); fan.append(P(s * xin, f, z))
            b.loft(rows, S.flare_mat, (s, 0, 0.3)); b.loft(well, 'underbody')
            b.face(fan, 'underbody', Vector((s, 0, 0)))

# ----------------------------------------------------------------------------- accastillage
LIGHTS = []
def lamp(name, m, lo, hi, bevel=0.008, parent=None):
    p = Part(name); p.box(lo, hi, m, bevel, 3); c = [(a + b) / 2 for a, b in zip(lo, hi)]
    p.finish(origin=tuple(c), parent=parent); LIGHTS.append(name)

def headlamp(light, b, cx, cz, rad, f0, lip=0.015, lens=True):
    """Optique en profondeur : couronne, parabole réfléchissante (allumée par le jeu), ampoule, glace bombée."""
    revolve_f(b, cx, cz, [(f0 - 0.012, rad + lip + 0.002), (f0 + 0.040, rad + lip), (f0 + 0.047, rad + lip * 0.45), (f0 + 0.041, rad + 0.001), (f0 + 0.012, rad - 0.001)], 'chrome', 28)
    revolve_f(light, cx, cz, [(f0 + 0.040, rad), (f0 + 0.027, rad * 0.9), (f0 + 0.017, rad * 0.7), (f0 + 0.010, rad * 0.4), (f0 + 0.007, 0.0)], 'lamp_head', 28)
    light.cyl(P(cx, f0 + 0.007, cz), P(cx, f0 + 0.024, cz), 0.012, 'lamp_head', 10); sphere(light, P(cx, f0 + 0.026, cz), 0.013, 'lamp_head', 10, 6)
    if lens: revolve_f(part('glass'), cx, cz, [(f0 + 0.041, rad + 0.001), (f0 + 0.047, rad * 0.84), (f0 + 0.051, rad * 0.5), (f0 + 0.052, 0.0)], 'glass', 28)

def bumper(front):
    b = part('body'); sg = 1 if front else -1; E = S.NOSE if front else S.TAIL; r = S.rn if front else S.rt
    z0 = z_bot(E) - 0.03
    prof = [(0.0, -0.01), (0.012, 0.03), (0.05, 0.052), (0.13, 0.055), (0.185, 0.04), (0.205, 0.012), (0.21, -0.01)]       # (hauteur, saillie)
    path = []                                                            # (x, f, nx, nf) de l'aile jusqu'au milieu
    for k in range(5):
        f = E - sg * (0.5 - (0.5 - r) * k / 4); path.append((w_plan(f), f, 1.0, 0.0))
    wb = w_plan(E - sg * r)
    for k in range(1, 9):
        a = math.pi / 2 * k / 8; path.append((wb - 0.85 * r * (1 - math.cos(a)), E - sg * r * (1 - math.sin(a)), math.cos(a), sg * math.sin(a)))
    x_end = path[-1][0]
    for k in range(1, 7): path.append((x_end * (1 - k / 6), E, 0.0, sg * 1.0))
    full = path + [(-x, f, -nx, nf) for x, f, nx, nf in reversed(path[:-1])]
    rows = [[P(x + nx * o, f + nf * o, z0 + h) for h, o in prof] for x, f, nx, nf in full]
    b.loft(rows, S.bumper_mat, (0, -sg, 0))
    # Protection basse et crochets.
    b.box((-0.42, E + sg * 0.03, z0 - 0.05), (0.42, E - sg * 0.16, z0 + 0.03), 'alloy', 0.02, 2, rot=Matrix.Rotation(sg * 0.35, 3, 'X'))
    for x in (-0.3, 0.3): b.box((x - 0.022, E + sg * 0.075, z0 + 0.02), (x + 0.022, E + sg * 0.02, z0 + 0.075), 'underbody', 0.008)
    name = 'plate_front' if front else 'plate_rear'; p = Part(name); f = E + sg * 0.062; z = z0 + 0.118; w, h = 0.16, 0.058
    p.quad(P(-sg * w, f, z - h), P(sg * w, f, z - h), P(sg * w, f, z + h), P(-sg * w, f, z + h), 'screen_plate', (0, -sg, 0), uv=True)   # lu de l'extérieur : la gauche du lecteur est à -sg·x
    p.finish(origin=(0, f, z))
    b.box((-w - 0.012, f - sg * 0.003, z - h - 0.011), (w + 0.012, f - sg * 0.014, z + h + 0.011), 'trim_black', 0.004)
    return z0 + 0.21

def front_face(zb):
    b = part('body'); N = S.NOSE; xw = side_x(N, S.SH_N - 0.12); zt = S.SH_N - 0.02; z0 = zb + 0.035
    gx = xw - (0.33 if S.lamps != 'round' else 0.27)
    b.box((-gx, N - 0.03, z0), (gx, N + 0.008, zt), 'trim_black', 0.012)
    if S.grille == 'bars':
        for z in (z0, zt): b.box((-gx - 0.012, N, z - 0.014), (gx + 0.012, N + 0.02, z + 0.014), 'chrome', 0.006)
        for x in (-gx, gx): b.box((x - 0.014, N, z0), (x + 0.014, N + 0.02, zt), 'chrome', 0.006)
        n = 4
        for k in range(1, n + 1): z = lerp(z0, zt, k / (n + 1)); b.box((-gx, N + 0.002, z - 0.011), (gx, N + 0.017, z + 0.011), 'chrome', 0.004)
        b.box((-0.07, N + 0.012, (z0 + zt) / 2 - 0.035), (0.07, N + 0.024, (z0 + zt) / 2 + 0.035), 'chrome', 0.012)
    elif S.grille == 'bands':                                           # trois larges bandeaux couleur caisse
        for k in range(3):
            z = lerp(z0 + 0.045, zt - 0.045, k / 2); b.box((-gx + 0.02, N + 0.004, z - 0.028), (gx - 0.02, N + 0.018, z + 0.028), 'paint', 0.014, 3)
    else:                                                                # grillage fin dans un cadre
        for z in (z0, zt): b.box((-gx - 0.008, N, z - 0.01), (gx + 0.008, N + 0.016, z + 0.01), 'alloy', 0.005)
        for x in (-gx, gx): b.box((x - 0.01, N, z0), (x + 0.01, N + 0.016, zt), 'alloy', 0.005)
        for k in range(1, 6): z = lerp(z0, zt, k / 6); b.box((-gx, N + 0.002, z - 0.005), (gx, N + 0.011, z + 0.005), 'underbody')
        for k in range(1, 12): x = lerp(-gx, gx, k / 12); b.box((x - 0.005, N + 0.002, z0), (x + 0.005, N + 0.011, zt), 'underbody')
    for s, sd in ((1, 'l'), (-1, 'r')):
        if S.lamps == 'round':
            c = (s * (xw - 0.125), N + 0.012, (z0 + zt) / 2 + 0.01); rad = 0.092
            b.cyl(P(c[0], N - 0.03, c[2]), P(c[0], N - 0.008, c[2]), rad + 0.016, 'trim_black', 28)
            p = Part('light_head_' + sd); headlamp(p, b, c[0], c[2], rad, N - 0.004, 0.016)
            p.finish(origin=c); LIGHTS.append('light_head_' + sd)
            lamp('light_blink_f' + sd, 'lamp_blink', (s * (xw - 0.20), N + 0.002, z0 - 0.002), (s * (xw - 0.05), N + 0.014, z0 + 0.04))
        else:
            x0, x1 = s * (gx + 0.035), s * (xw - 0.015); wide = S.lamps == 'wide'; zl = zt - (0.11 if wide else 0.16); zm = (zl + zt - 0.008) / 2
            fm_ = 'chrome' if not wide else 'trim_black'; ft = N + 0.052                         # cadre creux : l'optique est au fond
            b.box((x0, N - 0.03, zl), (x1, N + 0.006, zt - 0.008), 'trim_black', 0.004)
            b.box((x0 - s * 0.013, N - 0.03, zt - 0.008), (x1 + s * 0.013, ft, zt + 0.005), fm_, 0.005); b.box((x0 - s * 0.013, N - 0.03, zl - 0.013), (x1 + s * 0.013, ft, zl), fm_, 0.005)
            b.box((x0 - s * 0.013, N - 0.03, zl), (x0, ft, zt - 0.008), fm_, 0.005); b.box((x1, N - 0.03, zl), (x1 + s * 0.013, ft, zt - 0.008), fm_, 0.005)
            p = Part('light_head_' + sd); rad = (zt - 0.008 - zl) / 2 - 0.011
            for u in ((0.27, 0.73) if not wide else (0.19, 0.5, 0.81)):
                headlamp(p, b, lerp(x0, x1, u), zm, rad, N + 0.002, 0.008, lens=False)
            p.finish(origin=((x0 + x1) / 2, N + 0.012, zm)); LIGHTS.append('light_head_' + sd)
            part('glass').box((x0, N + 0.045, zl), (x1, N + 0.05, zt - 0.008), 'glass', 0.003)
            lamp('light_blink_f' + sd, 'lamp_blink', (x0, N, zl - (0.05 if wide else 0.06)), (x1, N + 0.03, zl - 0.016))
    # Antibrouillards dans le bouclier.
    for s in (1, -1):
        b.cyl(P(s * (xw - 0.2), N + 0.03, zb - 0.085), P(s * (xw - 0.2), N + 0.062, zb - 0.085), 0.04, 'chrome', 16)
        revolve_f(part('glass'), s * (xw - 0.2), zb - 0.085, [(N + 0.062, 0.037), (N + 0.068, 0.024), (N + 0.07, 0.0)], 'glass', 16)

def rear_face(zb):
    b = part('body'); T = S.TAIL; top = z_sh(T) - 0.03
    for s, sd in ((1, 'l'), (-1, 'r')):
        z = top; stack = (('light_tail_', 'lamp_tail', 0.09), ('light_brake_', 'lamp_brake', 0.09), ('light_blink_r', 'lamp_blink', 0.07), ('light_reverse_', 'lamp_reverse', 0.055))
        xo = side_x(T, top - 0.15) - 0.012; x0, x1 = s * (xo - 0.125), s * xo
        if S.kind == 'pickup': x0 = s * (xo - LAMP_W)                       # tout le bloc reste sur l'aile : l'abattant passe à côté
        b.box((x0 - s * 0.008, T + 0.02, top - sum(h for _, _, h in stack) - 0.03), (x1 + s * 0.006, T - 0.006, top + 0.01), 'trim_black', 0.012)
        for nm, m, h in stack:
            lamp(nm + sd, m, (x0, T + 0.004, z - h), (x1, T - 0.016, z - 0.006))
            for q in (0.36, 0.68): zr = z - h + (h - 0.006) * q; b.box((x0 + s * 0.012, T - 0.0145, zr - 0.0017), (x1 - s * 0.012, T - 0.0172, zr + 0.0017), 'gap')
            z -= h
    if S.kind == 'suv':                                                  # hayon : bandeau, poignée, essuie-glace
        t = part('tailgate'); xo = side_x(T, top - 0.15) - 0.16
        t.box((-xo, T + 0.004, top - 0.2), (xo, T - 0.014, top - 0.12), 'trim_black', 0.012, 3)
        t.box((-0.09, T - 0.01, top - 0.185), (0.09, T - 0.022, top - 0.135), 'chrome', 0.008)
        emboss(t, S.label.split()[-1].upper(), 0.058, P((0.5 if S.spare else -0.46), T - 0.002, top - 0.29), (-1, 0, 0), (0, 0, 1), 'chrome', 0.006)
        zg = z_sh(S.CAB_R) + S.deck + 0.02
        t.cyl(P(0.0, S.CAB_R - 0.01, zg), P(0.0, S.CAB_R - 0.03, zg + 0.02), 0.016, 'trim_black', 10)
        t.box((-0.3, S.CAB_R - 0.004, zg + 0.012), (0.0, S.CAB_R - 0.016, zg + 0.024), 'trim_black', 0.004)
    b.cyl(P(-0.5, T + 0.25, S.ROCK - 0.06), P(-0.56, T - 0.03, S.ROCK - 0.02), 0.03, 'chrome', 14)                     # échappement
    b.box((-0.05, T + 0.1, S.ROCK - 0.02), (0.05, T - 0.06, S.ROCK + 0.04), 'underbody', 0.01)                          # attelage
    b.cyl(P(0, T - 0.04, S.ROCK + 0.04), P(0, T - 0.04, S.ROCK + 0.08), 0.014, 'chrome', 10); sphere(b, P(0, T - 0.04, S.ROCK + 0.1), 0.027, 'chrome')

def doors():
    for s in (1, -1):
        name = door_name(s); d = part(name); F0, F1 = S.DOOR_F, S.DOOR_R; fm = (F0 + F1) / 2; xb = side_x(fm, S.BELT)
        xi = xb - 0.075; zf = S.ROCK + 0.09
        d.box((s * (xi - 0.02), F0 - 0.03, zf), (s * xi, F1 + 0.03, S.BELT - 0.02), 'vinyl', 0.012)                      # garniture
        d.box((s * (xi - 0.075), F0 - 0.25, S.BELT - 0.3), (s * (xi - 0.015), F1 + 0.18, S.BELT - 0.24), 'vinyl_dark', 0.02, 3)       # accoudoir
        d.box((s * (xi - 0.03), F0 - 0.3, S.BELT - 0.14), (s * (xi - 0.018), F0 - 0.42, S.BELT - 0.11), 'chrome', 0.006)
        d.box((s * (xi - 0.05), F0 - 0.1, zf + 0.03), (s * (xi - 0.018), F0 - 0.5, zf + 0.2), 'vinyl_dark', 0.02)                  # vide-poche
        # Poignée extérieure et serrure.
        hz = S.BELT - 0.1; hx = side_x(F1 + 0.14, hz)
        d.box((s * (hx - 0.004), F1 + 0.21, hz - 0.019), (s * (hx + 0.024), F1 + 0.07, hz + 0.019), 'paint' if S.kind == 'suv' else 'chrome', 0.012, 3)
        d.box((s * (hx - 0.01), F1 + 0.2, hz - 0.03), (s * (hx + 0.004), F1 + 0.08, hz - 0.012), 'trim_black', 0.004)
        # Rétroviseur extérieur.
        mz = S.BELT + 0.1; mf = F0 - 0.16; mx = side_x(mf, S.BELT) - 0.02
        d.box((s * mx, mf + 0.035, mz - 0.05), (s * (mx + 0.11), mf - 0.035, mz - 0.015), 'trim_black', 0.012)
        d.box((s * (mx + 0.07), mf + 0.07, mz - 0.07), (s * (mx + 0.27), mf - 0.035, mz + 0.085), 'trim_black' if S.kind == 'suv' else 'chrome', 0.035, 3)
    for s in (1, -1):
        name = door_name(s); F0, F1 = S.DOOR_F, S.DOOR_R
        hinge = (s * side_x(F0, S.BELT), F0, S.ROCK)
        PARTS.pop(name).finish(origin=hinge, extras={'kind': 'swing', 'open_angle': -62.0 * s})
        mz = S.BELT + 0.1; mf = F0 - 0.16; mx = side_x(mf, S.BELT) - 0.02; f = mf - 0.036
        m = Part('mirror_l' if s > 0 else 'mirror_r')
        m.quad(P(s * (mx + 0.09), f, mz - 0.055), P(s * (mx + 0.25), f, mz - 0.055), P(s * (mx + 0.25), f, mz + 0.07), P(s * (mx + 0.09), f, mz + 0.07), 'mirror', (0, 1, 0))
        m.finish(origin=(s * (mx + 0.17), f, mz), parent=name)
        hz = S.BELT - 0.1
        empty('door_handle_' + ('fl' if s > 0 else 'fr'), s * (side_x(F1 + 0.14, hz) + 0.02), F1 + 0.14, hz, parent=name)

def extras_body():
    b = part('body')
    if S.rails:
        for s in (1, -1):
            x = side_x(-0.5, S.BELT) * 0.66; f0, f1 = S.ROOF_F - 0.18, S.ROOF_R + 0.12; z = S.ROOF + 0.028
            b.box((s * x - 0.02, f0, z + 0.02), (s * x + 0.02, f1, z + 0.05), 'trim_black', 0.014, 3)
            for f in (f0 - 0.03, (f0 + f1) / 2, f1 + 0.03): b.box((s * x - 0.022, f + 0.05, z - 0.05), (s * x + 0.022, f - 0.05, z + 0.03), 'trim_black', 0.012)
    if S.steps:
        for s in (1, -1):
            x = side_x(0, S.ROCK + 0.05); f0, f1 = S.DOOR_F + 0.02, (S.DOOR_R - 0.75 if S.kind == 'suv' else S.CAB_R + 0.05)
            b.box((s * (x - 0.06), f0, S.ROCK - 0.075), (s * (x + 0.13), f1, S.ROCK - 0.035), 'trim_black', 0.018, 3)
            b.box((s * (x + 0.0), f0 - 0.04, S.ROCK - 0.036), (s * (x + 0.115), f1 + 0.04, S.ROCK - 0.03), 'alloy', 0.002)
    if S.spare:                                                           # roue de secours sur la porte arrière
        c = P(-0.1, S.TAIL - 0.13, S.BELT - 0.12); h = S.WW / 2 - 0.01
        prof = [(-h, S.rim_r), (-h, S.WR - 0.04), (-h + 0.03, S.WR - 0.008), (h - 0.03, S.WR - 0.008), (h, S.WR - 0.04), (h, S.rim_r + 0.01), (h + 0.012, S.rim_r - 0.03, 'paint'), (h + 0.02, 0.0, 'paint')]
        sw = part('tailgate'); n = 36
        vs = [[sw.bm.verts.new(c + Vector((p[1] * math.cos(i * 2 * math.pi / n), p[0], p[1] * math.sin(i * 2 * math.pi / n)))) for p in prof] for i in range(n)]; vs.append(vs[0])
        for i in range(n):
            for j in range(len(prof) - 1):
                try: fc = sw.bm.faces.new((vs[i][j], vs[i][j + 1], vs[i + 1][j + 1], vs[i + 1][j]))
                except ValueError: continue
                fc.material_index = sw.mi(prof[j][2] if len(prof[j]) > 2 else 'rubber'); fc.smooth = True
    if S.bar:                                                             # arceau de benne
        for s in (1, -1):
            x = side_x(S.BED_F - 0.3, S.BELT) - 0.05
            b.cyl(P(s * x, S.BED_F - 0.12, S.BELT), P(s * (x - 0.1), S.BED_F - 0.2, S.ROOF - 0.1), 0.028, 'trim_black', 12)
            b.cyl(P(s * x, S.BED_F - 0.75, S.BELT), P(s * (x - 0.1), S.BED_F - 0.24, S.ROOF - 0.12), 0.024, 'trim_black', 12)
        x = side_x(S.BED_F - 0.3, S.BELT) - 0.15
        b.cyl(P(-x, S.BED_F - 0.2, S.ROOF - 0.1), P(x, S.BED_F - 0.2, S.ROOF - 0.1), 0.028, 'trim_black', 12)
    # Antenne, trappe à carburant, bavettes.
    b.cyl(P(-0.3, S.ROOF_F - 0.25, S.ROOF - 0.02), P(-0.3, S.ROOF_F - 0.42, S.ROOF + 0.22), 0.004, 'trim_black', 6)
    fc = -S.WB - S.ARCH - 0.18 if S.kind == 'pickup' else -S.WB + S.ARCH + 0.22
    b.cyl(P(side_x(fc, S.BELT - 0.2) - 0.01, fc, S.BELT - 0.2), P(side_x(fc, S.BELT - 0.2) + 0.004, fc, S.BELT - 0.2), 0.07, 'paint', 20)
    for s in (1, -1):
        for fa in (S.WB, -S.WB):
            x = side_x(fa - S.ARCH, S.ROCK) - 0.02; b.box((s * (x - S.WW + 0.03), fa - S.ARCH + 0.03, S.ROCK - 0.17), (s * x, fa - S.ARCH + 0.015, S.ROCK + 0.04), 'trim_black', 0.004)
    SHELL['fuel'] = (side_x(fc, S.BELT - 0.2), fc, S.BELT - 0.2)

def tube(pt, pts, r, m, n=5):
    for a, b_ in zip(pts, pts[1:]):
        if (a - b_).length > 1e-4: pt.cyl(a, b_, r, m, n, caps=False)

def mirror_row(row):
    """Demi-rangée (du flanc vers l'axe) → rangée complète d'un flanc à l'autre."""
    return [P(x, f, z) for x, f, z in row] + [P(-x, f, z) for x, f, z in reversed(row[:-1])]

def trims():
    """Joints de vitres, gouttières, nervures de capot, baguettes latérales, monogrammes : la petite quincaillerie d'une vraie caisse."""
    b = part('body'); gl = 'trim_black'
    # Pare-brise : joint sur tout le pourtour.
    f0 = S.COWL - 0.055 * (S.COWL - S.ROOF_F); n = 16
    for s in (1, -1):
        side = [upper(lerp(f0, S.ROOF_F, i / n))[6] for i in range(n + 1)]
        tube(b, [P(s * x, f, z) for x, f, z in side], 0.007, gl, 6)
        # Gouttière au-dessus des vitres latérales.
        rail = [upper(lerp(f0, S.ROOF_R, i / 30))[4] for i in range(31)]
        tube(b, [P(s * (x + 0.002), f, z + 0.002) for x, f, z in rail], 0.0055, 'chrome' if S.kind == 'pickup' else gl, 6)
    for f in (f0, S.ROOF_F): tube(b, mirror_row(upper(f)[6:]), 0.007, gl, 6)
    if S.kind == 'pickup':                                             # lunette arrière de la cabine
        fr = S.CAB_R + 0.012
        for s in (1, -1): tube(b, [P(s * x, f, z) for x, f, z in (upper(lerp(fr, S.ROOF_R, i / 6))[6] for i in range(7))], 0.006, gl, 6)
        for f in (fr, S.ROOF_R): tube(b, mirror_row(upper(f)[6:]), 0.006, gl, 6)
    # Auvent : la grille noire entre le capot et le pare-brise ferme la baie moteur vue du poste de conduite.
    def sunk(f, d): return mirror_row([(x, ff, z - d) for x, ff, z in upper(f)[1:]])
    b.loft([sunk(S.COWL + 0.1, 0.018), sunk(S.COWL + 0.035, 0.015), sunk(S.COWL, 0.002)], gl, (0, 0, 1))
    for k in range(-7, 8):
        if k: x = k * 0.085; b.box((x - 0.03, S.COWL + 0.027, S.HOOD - 0.016), (x + 0.03, S.COWL + 0.012, S.HOOD - 0.006), 'gap', 0.002)
    # Capot : deux nervures qui prennent la lumière.
    h = part('hood'); f1, f2 = S.COWL + 0.07, S.NOSE - S.rn * 0.5 - 0.07; n = 22
    for s in (1, -1):
        pts = []
        for i in range(n + 1):
            u = i / n; x, f, z = upper(lerp(f1, f2, u))[8]; sink = 0.0085 + 0.014 * (1 - smooth(min(u, 1 - u) / 0.14))
            pts.append(P(s * x, f, z - sink))
        tube(h, pts, 0.014, 'paint', 8)
    # Baguette latérale (caisse et portières).
    if S.rub:
        zr = lerp(S.ROCK, S.BELT, 0.40)
        for s in (1, -1):
            d = part(door_name(s))
            def run(pt, fa, fb):
                pts = []
                for i in range(21):
                    f = lerp(fa, fb, i / 20)
                    if arch_d(f, zr)[0] < 0.075 or (S.kind == 'pickup' and S.BED_F - 0.02 < f < S.CAB_R + 0.02):
                        tube(pt, pts, 0.013, gl, 6); pts = []; continue
                    pts.append(P(s * (side_x(f, zr) - 0.0055), f, zr))
                tube(pt, pts, 0.013, gl, 6)
            run(d, S.DOOR_R + 0.012, S.DOOR_F - 0.012); run(b, S.DOOR_F + 0.012, S.WB); run(b, -S.WB, S.DOOR_R - 0.012)
    # Troisième feu stop, en haut de la lunette.
    x_, f_, z_ = upper(S.ROOF_R)[-1]
    if S.kind == 'pickup':
        fa, za = lerp(S.ROOF_R, S.CAB_R + 0.012, 0.16), lerp(z_, upper(S.CAB_R + 0.012)[6][2], 0.16)
        b.box((-0.13, fa + 0.012, za - 0.02), (0.13, fa - 0.02, za + 0.014), gl, 0.006); lamp('light_brake_c', 'lamp_brake', (-0.115, fa - 0.012, za - 0.012), (0.115, fa - 0.026, za + 0.006), 0.004)
    else:
        b.box((-0.15, f_ + 0.05, z_ - 0.004), (0.15, f_ - 0.035, z_ + 0.022), gl, 0.008); lamp('light_brake_c', 'lamp_brake', (-0.13, f_ - 0.028, z_ + 0.001), (0.13, f_ - 0.042, z_ + 0.016), 0.004)
    # Monogramme sur les ailes avant.
    word = S.label.split()[-1].upper()
    for s in (1, -1):
        fb = S.DOOR_F + 0.2; zb2 = z_sh(fb) - 0.22
        if arch_d(fb, zb2)[0] > 0.1: emboss(b, word, 0.042, P(s * (side_x(fb, zb2) + 0.0008), fb, zb2), (0, s, 0), (0, 0, 1), 'chrome', 0.006)

def seams():
    """Jeux d'ouvrants, joints et petits équipements : ce qui fait lire la tôle comme des panneaux assemblés."""
    b = part('body'); R = 0.0042; IN = 0.0018
    def side_line(s, f, z0=None, z1=None, n=18):
        pts = []; zb = z_bot(f) + S.rs + 0.03 if z0 is None else z0; zt = z_sh(f) - 0.004 if z1 is None else z1
        for i in range(n + 1):
            z = lerp(zb, zt, i / n)
            if arch_d(f, z)[0] < 0.035: continue
            pts.append(P(s * (side_x(f, z) - IN), f, z))
        return pts
    def hood_line(s, k, f0, f1, n=22):
        pts = []
        for i in range(n + 1):
            f = lerp(f0, f1, i / n); x, ff, z = upper(f)[k]; pts.append(P(s * x, ff, z - IN))
        return pts
    for s in (1, -1):
        for f in (S.DOOR_F, S.DOOR_R): tube(b, side_line(s, f), R, 'gap')                        # portières
        zl = z_bot(0) + S.rs + 0.035
        tube(b, [P(s * (side_x(f, zl) - IN), f, zl) for f in [lerp(S.DOOR_R, S.DOOR_F, i / 14) for i in range(15)]], R, 'gap')
        if S.kind == 'suv' and len(S.pillars) > 1:                                              # portière arrière
            fr = S.pillars[1][0] + 0.03; tube(b, side_line(s, fr), R, 'gap')
            hz = S.BELT - 0.1; hf = fr + 0.16; hx = side_x(hf, hz)
            b.box((s * (hx - 0.004), hf + 0.07, hz - 0.019), (s * (hx + 0.024), hf - 0.07, hz + 0.019), 'paint', 0.012, 3)
            b.box((s * (hx - 0.01), hf + 0.06, hz - 0.03), (s * (hx + 0.004), hf - 0.06, hz - 0.012), 'trim_black', 0.004)
        f0, f1 = S.COWL + 0.03, S.NOSE - S.rn * 0.5
        tube(b, hood_line(s, 1, f0, f1), R, 'gap')                                               # capot / aile
        # Répétiteur de clignotant et monogramme sur l'aile avant.
        fa = S.WB + S.ARCH + 0.16 if S.NOSE - S.WB - S.ARCH > 0.42 else S.WB - S.ARCH - 0.14; za = z_sh(fa) - 0.13; xa = side_x(fa, za)
        b.box((s * (xa - 0.006), fa + 0.045, za - 0.016), (s * (xa + 0.009), fa - 0.045, za + 0.016), 'lens_amber', 0.007, 3)
    for f in (S.COWL + 0.03, S.NOSE - S.rn * 0.5):                                               # bords avant et arrière du capot
        row = upper(f)[1:]; right = [P(x, ff, z - IN) for x, ff, z in row]; left = [P(-x, ff, z - IN) for x, ff, z in row]
        tube(b, right + left[::-1][1:], R, 'gap')
    fx, ff, fz = SHELL['fuel']; n = 20                                                           # trappe à carburant
    tube(b, [P(fx - 0.004, ff + 0.082 * math.cos(i * 2 * math.pi / n), fz + 0.082 * math.sin(i * 2 * math.pi / n)) for i in range(n + 1)], 0.0035, 'gap')

def underbody():
    b = part('body'); T, N = S.TAIL, S.NOSE; z = S.ROCK
    for s in (1, -1):
        b.box((s * 0.36, N - 0.2, z - 0.14), (s * 0.44, T + 0.15, z - 0.02), 'underbody')
        b.box((s * 0.47, -S.WB + 0.6, z - 0.04), (s * 0.53, -S.WB - 0.55, z - 0.01), 'underbody')
        b.box((s * (S.TRACK - 0.2), S.WB + 0.07, S.WR + 0.05), (s * (S.TRACK - 0.13), S.WB - 0.07, S.WR + 0.45), 'underbody')
    b.cyl(P(-S.TRACK + 0.1, -S.WB, S.WR), P(S.TRACK - 0.1, -S.WB, S.WR), 0.05, 'underbody', 12)
    b.cyl(P(-S.TRACK + 0.1, S.WB, S.WR - 0.03), P(S.TRACK - 0.1, S.WB, S.WR - 0.03), 0.04, 'underbody', 12)
    sphere(b, P(0, -S.WB, S.WR), 0.14, 'underbody', 14, 10); sphere(b, P(0.1, S.WB, S.WR - 0.02), 0.11, 'underbody', 12, 8)
    b.cyl(P(0, -S.WB + 0.12, S.WR), P(0, S.COWL - 0.1, z - 0.02), 0.035, 'underbody', 10)
    b.cyl(P(-0.52, S.COWL, z - 0.1), P(-0.52, T + 0.25, z - 0.08), 0.028, 'underbody', 10); b.box((-0.63, -S.WB + 0.75, z - 0.17), (-0.41, -S.WB + 0.25, z - 0.05), 'underbody', 0.04)
    b.box((0.46, -0.1, z - 0.16), (0.86, -0.8, z - 0.03), 'underbody', 0.03)
    # Compartiment moteur.
    f0, f1 = S.COWL + 0.06, N - 0.16; xw = side_x((f0 + f1) / 2, S.SH_N) - 0.13; zt = S.HOOD_N - 0.1
    for s in (1, -1): b.loft([[P(s * xw, f0, z + 0.06), P(s * xw, f0, zt + 0.04)], [P(s * xw, f1, z + 0.06), P(s * xw, f1, zt)]], 'underbody')
    b.loft([[P(-xw, f0, z), P(xw, f0, z)], [P(-xw, f0, S.HOOD - 0.03), P(xw, f0, S.HOOD - 0.03)]], 'underbody')
    b.loft([[P(-xw, f0, z + 0.06), P(xw, f0, z + 0.06)], [P(-xw, f1, z + 0.06), P(xw, f1, z + 0.06)]], 'underbody')
    b.box((-xw, f1, z + 0.06), (xw, f1 + 0.04, zt), 'underbody')
    fc = (f0 + f1) / 2
    b.box((-0.26, fc + 0.36, z + 0.1), (0.26, fc - 0.36, zt - 0.14), 'engine', 0.03)
    b.box((-0.3, fc + 0.3, zt - 0.15), (0.3, fc - 0.3, zt - 0.07), 'trim_black', 0.035, 3)
    b.box((-0.08, fc + 0.2, zt - 0.072), (0.08, fc - 0.2, zt - 0.062), 'alloy', 0.004)
    b.cyl(P(-0.5, fc + 0.2, zt - 0.2), P(-0.5, fc + 0.2, zt - 0.08), 0.1, 'trim_black', 20)
    b.cyl(P(-0.5, fc + 0.2, zt - 0.2), P(-0.28, fc + 0.1, zt - 0.14), 0.035, 'trim_black', 10)
    b.box((0.36, fc + 0.34, zt - 0.3), (0.62, fc + 0.14, zt - 0.1), 'trim_black', 0.012)
    for x in (0.42, 0.56): b.cyl(P(x, fc + 0.24, zt - 0.1), P(x, fc + 0.24, zt - 0.075), 0.014, 'chrome', 8)
    b.box((0.4, fc - 0.1, zt - 0.28), (0.6, fc - 0.3, zt - 0.1), 'headliner', 0.03)
    b.box((-xw + 0.06, f1 - 0.07, z + 0.12), (xw - 0.06, f1 - 0.02, zt - 0.02), 'trim_black')

LAMP_W = 0.108
def bed_xi(): return side_x(S.TAIL, z_sh(S.TAIL) - 0.18) - 0.012 - LAMP_W - 0.022           # l'abattant s'arrête avant les feux
def bed():
    b = part('body'); xi = bed_xi(); zf = S.BED_Z; T = S.TAIL
    for s in (1, -1): b.box((s * (xi - 0.26), -S.WB + 0.5, zf - 0.01), (s * (xi + 0.01), -S.WB - 0.5, zf + 0.26), 'paint_bed', 0.06, 3)
    for i in range(-5, 6): b.box((i * 0.13 - 0.032, S.BED_F - 0.03, zf), (i * 0.13 + 0.032, T + 0.05, zf + 0.011), 'paint_bed', 0.005)
    b.box((-xi - 0.02, S.BED_F - 0.002, zf - 0.02), (xi + 0.02, S.BED_F - 0.04, S.BELT + 0.02), 'paint_bed', 0.006)
    b.box((-xi - 0.1, S.CAB_R + 0.02, S.ROCK + 0.05), (xi + 0.1, S.BED_F - 0.02, S.BELT - 0.1), 'underbody')
    for s in (1, -1): b.box((s * (xi - 0.004), T + 0.05, zf - 0.03), (s * (side_x(T, S.BELT) - 0.004), T + 0.004, S.BELT + 0.02), 'paint', 0.004)
    for s in (1, -1):                                                   # coiffes de ridelles et anneaux d'arrimage
        pts = [P(s * (side_x(f, S.BELT + 0.02) - 0.045), f, z_sh(f) + 0.012) for f in np.linspace(S.BED_F - 0.03, T + 0.06, 9)]
        for a_, c_ in zip(pts, pts[1:]): b.box((min(a_.x, c_.x) - 0.045, -a_.y, min(a_.z, c_.z) - 0.004), (max(a_.x, c_.x) + 0.045, -c_.y, max(a_.z, c_.z) + 0.012), 'trim_black', 0.006)
        for f in (S.BED_F - 0.22, T + 0.3): b.cyl(P(s * (xi - 0.012), f, zf + 0.3), P(s * (xi - 0.03), f, zf + 0.3), 0.022, 'chrome', 10); b.cyl(P(s * (xi - 0.03), f, zf + 0.3), P(s * (xi - 0.034), f, zf + 0.3), 0.012, 'gap', 8)
    t = Part('tailgate'); f0 = T + 0.045
    t.box((-xi - 0.004, f0, zf + 0.008), (xi + 0.004, T - 0.012, S.BELT + 0.02), 'paint', 0.016, 3)
    t.box((-xi + 0.12, T - 0.006, zf + 0.09), (xi - 0.12, T - 0.016, S.BELT - 0.1), 'paint', 0.012, 2)
    t.box((-xi + 0.06, f0 + 0.004, zf + 0.06), (xi - 0.06, f0 - 0.004, S.BELT - 0.03), 'paint_bed', 0.004)
    t.box((-0.1, T - 0.01, S.BELT - 0.075), (0.1, T - 0.026, S.BELT - 0.03), 'trim_black', 0.01, 3)
    emboss(t, ' '.join(S.label.split()[-1].upper()), 0.1, P(0, T - 0.0165, (zf + 0.09 + S.BELT - 0.1) / 2 - 0.012), (-1, 0, 0), (0, 0, 1), 'paint', 0.004)
    t.finish(origin=(0, T + 0.02, zf + 0.008), extras={'kind': 'drop', 'open_angle': 90.0})

def wheel(name, s, f):
    w = Part(name); c = Vector((0, 0, 0)); h = S.WW / 2; R = S.WR; rr = S.rim_r
    mid = lerp(rr, R, 0.45); band = min(0.016, 0.4 * (R - 0.05 - mid))           # bandeau plat du flanc : il porte le marquage
    tyre = [(-h + 0.03, rr), (-h + 0.004, rr + 0.012), (-h - 0.006, mid), (-h + 0.004, R - 0.05), (-h + 0.028, R - 0.022), (-h + 0.05, R - 0.014),
            (0.0, R - 0.012), (h - 0.05, R - 0.014), (h - 0.028, R - 0.022), (h - 0.004, R - 0.05), (h + 0.0045, mid + band + 0.004), (h + 0.006, mid + band),
            (h + 0.006, mid - band), (h + 0.0045, mid - band - 0.004), (h - 0.004, rr + 0.012), (h + 0.002, rr + 0.004), (h - 0.03, rr)]
    w.lathe([(x, r, 'rubber') for x, r in tyre], c, 'rubber', 48, s)
    size = (2 * band - 0.005) / 0.72; adv = 0.74 * size / mid
    for text, a0, m_ in ((S.tyre, math.pi / 2, 'tyre_text'), (S.tyre_size, -math.pi / 2, 'rubber')):
        for i, ch in enumerate(text):
            if ch == ' ': continue
            a = a0 - s * (i - (len(text) - 1) / 2) * adv; up = Vector((0, math.cos(a), math.sin(a))); nrm = Vector((s, 0, 0))
            emboss(w, ch, size, Vector((s * (h + 0.0062), mid * math.cos(a), mid * math.sin(a))), up.cross(nrm), up, m_, 0.0036)
    q = Vector((s * (h - 0.03), 0.0, rr - 0.012)); w.cyl(q, q + Vector((s * 0.034, 0.0, -0.012)), 0.0045, 'underbody', 6)          # valve
    # Sculptures : pavés décalés et crampons d'épaule.
    def block(x0, x1, r0, r1, a, wt):
        fs = w.box((s * x0, -wt / 2, r0), (s * x1, wt / 2, r1), 'rubber'); Rm = Matrix.Rotation(a, 3, 'X')
        for v in {v for fc in fs for v in fc.verts}: v.co = Rm @ v.co
    NB = 26
    for k in range(NB):
        a = k * 2 * math.pi / NB; a2 = a + math.pi / NB; wt = 2 * math.pi * R / NB * 0.62
        block(-0.03, 0.03, R - 0.016, R, a, wt); block(-0.086, -0.04, R - 0.016, R, a2, wt); block(0.04, 0.086, R - 0.016, R, a2, wt)
        block(-h + 0.006, -0.094, R - 0.04, R - 0.002, a, wt * 0.8); block(0.094, h - 0.006, R - 0.04, R - 0.002, a, wt * 0.8)
    # Jante : fût, voile, branches, moyeu, écrous.
    alloy = 'alloy' if S.rim != 'steel' else 'paint'; xo = h - 0.045
    w.lathe([(-h + 0.03, rr), (-h + 0.04, rr - 0.014), (xo - 0.02, rr - 0.03), (xo + 0.02, rr - 0.012), (h - 0.022, rr + 0.004, 'chrome' if S.rim == 'steel' else alloy), (h - 0.012, rr + 0.002)], c, alloy, 40, s)
    if S.rim == 'steel':
        w.lathe([(xo + 0.02, rr - 0.012), (xo + 0.004, rr - 0.035), (xo - 0.012, 0.13), (xo + 0.012, 0.1), (xo + 0.03, 0.07, 'chrome'), (xo + 0.055, 0.06, 'chrome'), (xo + 0.064, 0.0, 'chrome')], c, alloy, 40, s)
        for k in range(8):
            a = k * math.pi / 4 + 0.39; q = Vector((s * (xo - 0.004), 0.155 * math.cos(a), 0.155 * math.sin(a)))
            w.cyl(q, q + Vector((s * 0.006, 0, 0)), 0.026, 'underbody', 12)
    else:
        w.lathe([(xo - 0.03, 0.075), (xo + 0.012, 0.072), (xo + 0.03, 0.05), (xo + 0.036, 0.0)], c, alloy, 24, s)
        w.lathe([(xo + 0.036, 0.032, 'chrome'), (xo + 0.044, 0.028, 'chrome'), (xo + 0.047, 0.0, 'chrome')], c, 'chrome', 16, s)
        n, twin = (6, False) if S.rim == 'six' else (5, True)
        for k in range(n):
            for off in ((-0.2, 0.2) if twin else (0.0,)):
                a = k * 2 * math.pi / n + off; Rm = Matrix.Rotation(a, 3, 'X'); wd = 0.03 if twin else 0.052
                rows = []
                for r_, wk, dx in ((0.055, 1.0, 0.012), (0.12, 0.8, 0.0), (rr - 0.04, 0.72, -0.012), (rr - 0.008, 0.95, -0.014)):
                    hw = wd * wk; rows.append([Rm @ Vector((s * (xo + dx + ox), oy, r_)) for ox, oy in ((-0.02, -hw), (0.006, -hw), (0.016, -hw * 0.55), (0.016, hw * 0.55), (0.006, hw), (-0.02, hw))])
                w.loft(rows, alloy)
    nl = 5 if S.rim != 'six' else 6
    for k in range(nl):
        a = k * 2 * math.pi / nl + 0.3; q = Vector((s * (xo + 0.028), 0.052 * math.cos(a), 0.052 * math.sin(a)))
        w.cyl(q, q + Vector((s * 0.014, 0, 0)), 0.0095, 'chrome', 6)
    # Frein : disque, étrier, moyeu.
    w.lathe([(xo - 0.07, 0.07, 'disc'), (xo - 0.07, rr - 0.045, 'disc'), (xo - 0.085, rr - 0.045, 'disc'), (xo - 0.085, 0.07, 'disc')], c, 'disc', 28, s)
    fs = w.box((s * (xo - 0.105), -0.07, rr - 0.1), (s * (xo - 0.05), 0.07, rr - 0.03), 'caliper', 0.012); Rm = Matrix.Rotation(0.5, 3, 'X')
    for v in {v for fc in fs for v in fc.verts}: v.co = Rm @ v.co
    w.lathe([(-h + 0.03, rr - 0.014, 'underbody'), (-h + 0.03, 0.1, 'underbody'), (xo - 0.1, 0.1, 'underbody'), (xo - 0.1, 0.0, 'underbody')], c, 'underbody', 18, s)
    for v in w.bm.verts: v.co += P(s * S.TRACK, f, S.WR)
    w.finish(origin=(s * S.TRACK, f, S.WR), sharp=32.0)

# ----------------------------------------------------------------------------- habitacle
CLUSTER = {}
def interior():
    i = Part('interior'); C = S.COWL; B = S.BELT; FL = S.ROCK + 0.06; D = S.DRV; wi = side_x(C - 0.6, B) - 0.05
    rear = (S.CAB_R + 0.03) if S.kind == 'pickup' else (S.TAIL + 0.14)
    i.box((-wi, C + 0.03, FL - 0.02), (wi, rear, FL), 'floor_mat')
    i.box((-0.13, C, FL), (0.13, C - 1.5, FL + 0.11), 'floor_mat', 0.04, 3)                                             # tunnel
    zc_ = S.HOOD - 0.004                                                  # le tablier et la planche montent jusqu'au pied du pare-brise : pas de jour sur le moteur
    i.loft([[P(-wi, C + 0.02, FL), P(wi, C + 0.02, FL)], [P(-wi, C + 0.02, zc_), P(wi, C + 0.02, zc_)]], 'floor_mat', (0, 1, 0))
    # Planche de bord.
    i.box((-wi, C - 0.02, B - 0.27), (wi, C - 0.3, B - 0.02), 'dash', 0.05, 3)
    i.loft([[P(-wi - 0.04, C + 0.03, zc_), P(wi + 0.04, C + 0.03, zc_)], [P(-wi - 0.04, C - 0.02, max(zc_ - 0.012, B + 0.02)), P(wi + 0.04, C - 0.02, max(zc_ - 0.012, B + 0.02))], [P(-wi, C - 0.27, B - 0.012), P(wi, C - 0.27, B - 0.012)]], 'dash', (0, 0, 1))
    i.box((D - 0.24, C - 0.27, B - 0.16), (D + 0.24, C - 0.375, B + 0.03), 'dash', 0.035, 3)                           # casquette des instruments
    i.box((-0.2, C - 0.29, B - 0.2), (0.14, C - 0.318, B - 0.03), 'trim_black', 0.008)                                # console centrale
    i.box((-0.17, C - 0.315, B - 0.13), (0.11, C - 0.322, B - 0.045), 'glass_dark', 0.004)
    for x in (-0.14, -0.03, 0.08): i.cyl(P(x, C - 0.318, B - 0.17), P(x, C - 0.335, B - 0.17), 0.017, 'chrome', 12)
    for x in (-wi + 0.08, -0.42, min(D + 0.26, wi - 0.2)):                                                              # aérateurs à lamelles
        x1 = min(x + 0.16, wi - 0.04); i.box((x, C - 0.295, B - 0.09), (x1, C - 0.305, B - 0.04), 'trim_black', 0.006)
        for k in range(4): z = B - 0.082 + k * 0.0115; i.box((x + 0.008, C - 0.303, z), (x1 - 0.008, C - 0.309, z + 0.0045), 'dash', 0.0015, 1, rot=Matrix.Rotation(-0.35, 3, 'X'))
        i.box(((x + x1) / 2 - 0.004, C - 0.305, B - 0.085), ((x + x1) / 2 + 0.004, C - 0.313, B - 0.045), 'chrome', 0.002)
    for sx in (-1, 1): i.box((sx * (wi - 0.3), C - 0.02, B - 0.011), (sx * (wi - 0.05), C - 0.07, B - 0.004), 'trim_black', 0.003)          # buses de dégivrage
    emboss(i, S.label.split()[-1].upper(), 0.022, P(-(wi - 0.07 + 0.26) / 2 - 0.0, C - 0.3045, B - 0.115), (-1, 0, 0), (0, 0, 1), 'chrome', 0.003)
    i.box((-wi + 0.07, C - 0.298, B - 0.25), (-0.26, C - 0.304, B - 0.13), 'dash', 0.008); i.cyl(P(-0.5, C - 0.304, B - 0.145), P(-0.5, C - 0.312, B - 0.145), 0.012, 'chrome', 10)
    for sx in (1, -1):                                                   # habillage des montants de pare-brise
        f0_ = C - 0.04 * (C - S.ROOF_F); pts = []
        for k in range(9):
            x, f, z = upper(lerp(f0_, S.ROOF_F, k / 8))[5]; pts.append(P(sx * (x - 0.03), f - 0.022, z - 0.014))
        tube(i, pts, 0.03, 'dash', 8)
    # Colonne, pédales, levier, frein à main, accoudoir central.
    hub = P(D, C - 0.575, B - 0.08); col = Vector((0, math.cos(math.radians(28)), math.sin(math.radians(28))))
    i.cyl(hub - col * 0.42, hub - col * 0.03, 0.03, 'dash', 12); i.box((D - 0.03, C - 0.335, B - 0.165), (D + 0.15, C - 0.37, B - 0.14), 'trim_black', 0.006)
    for x, w_, z in ((D + 0.2, 0.06, FL + 0.14), (D + 0.05, 0.07, FL + 0.16), (D - 0.12, 0.05, FL + 0.12)):
        i.box((x - w_ / 2, C - 0.09, z - 0.04), (x + w_ / 2, C - 0.11, z + 0.05), 'trim_black', 0.008, rot=Matrix.Rotation(0.5, 3, 'X'))
    i.box((-0.11, C - 0.55, FL + 0.1), (0.11, C - 1.35, FL + 0.22), 'vinyl_dark', 0.03, 3)
    i.cyl(P(0, C - 0.66, FL + 0.2), P(0.01, C - 0.7, FL + 0.37), 0.011, 'chrome', 8); sphere(i, P(0.01, C - 0.7, FL + 0.385), 0.028, 'trim_black')
    i.box((-0.07, C - 0.86, FL + 0.215), (-0.03, C - 1.04, FL + 0.25), 'trim_black', 0.01)
    i.box((-0.1, C - 1.08, FL + 0.22), (0.1, C - 1.36, FL + 0.3), 'vinyl', 0.03, 3)
    # Sièges baquets à l'avant.
    def seat(x, f, w_=0.5):
        zc = B - 0.36
        i.box((x - w_ / 2 + 0.02, f + 0.27, FL), (x + w_ / 2 - 0.02, f - 0.2, zc - 0.07), 'trim_black', 0.02)
        i.box((x - w_ / 2, f + 0.3, zc - 0.09), (x + w_ / 2, f - 0.2, zc + 0.02), 'vinyl', 0.045, 3, rot=Matrix.Rotation(-0.08, 3, 'X'))
        for sx in (-1, 1): i.box((x + sx * (w_ / 2 - 0.07), f + 0.27, zc - 0.03), (x + sx * w_ / 2, f - 0.18, zc + 0.05), 'vinyl_dark', 0.03, 3, rot=Matrix.Rotation(-0.08, 3, 'X'))
        R = Matrix.Rotation(0.2, 3, 'X'); pv = P(x, f - 0.2, zc)
        i.box((x - w_ / 2 + 0.01, f - 0.14, zc - 0.03), (x + w_ / 2 - 0.01, f - 0.27, zc + 0.6), 'vinyl', 0.05, 3, rot=R, pivot=pv)
        for sx in (-1, 1): i.box((x + sx * (w_ / 2 - 0.08), f - 0.1, zc + 0.05), (x + sx * (w_ / 2 - 0.005), f - 0.25, zc + 0.5), 'vinyl_dark', 0.035, 3, rot=R, pivot=pv)
        i.box((x - 0.13, f - 0.17, zc + 0.64), (x + 0.13, f - 0.27, zc + 0.82), 'vinyl', 0.045, 3, rot=R, pivot=pv)
        for sx in (-0.06, 0.06): i.cyl(R @ (P(x + sx, f - 0.22, zc + 0.56) - pv) + pv, R @ (P(x + sx, f - 0.22, zc + 0.68) - pv) + pv, 0.006, 'chrome', 6)
    sf = C - 1.02
    seat(D, sf, min(0.52, 2 * (wi - D) - 0.04)); seat(-D, sf, min(0.52, 2 * (wi - D) - 0.04))
    if S.seats_rear:                                                     # banquette arrière
        rf = S.DOOR_R - 0.62; zc = B - 0.36
        i.box((-wi + 0.03, rf + 0.3, FL), (wi - 0.03, rf - 0.18, zc - 0.07), 'trim_black', 0.02)
        i.box((-wi + 0.03, rf + 0.32, zc - 0.09), (wi - 0.03, rf - 0.18, zc + 0.02), 'vinyl', 0.045, 3)
        i.box((-wi + 0.03, rf - 0.12, zc - 0.03), (wi - 0.03, rf - 0.25, zc + 0.56), 'vinyl', 0.05, 3, rot=Matrix.Rotation(0.2, 3, 'X'), pivot=P(0, rf - 0.18, zc))
        i.box((-wi, rf - 0.3, FL), (wi, rear, FL + 0.22), 'floor_mat', 0.01)                                             # plancher de coffre
    else:
        i.loft([[P(-wi, rear, FL), P(wi, rear, FL)], [P(-wi, rear, B + 0.04), P(wi, rear, B + 0.04)]], 'vinyl_dark', (0, -1, 0))
    # Pavillon : doublure reprise sur la coque.
    FS, R_ = SHELL['FS'], SHELL['R']; rows = []
    for k, f in enumerate(FS):
        if S.ROOF_R - 0.02 <= f <= S.ROOF_F + 0.02: rows.append([P(sx * R_[k][j][0] * 0.975, R_[k][j][1], R_[k][j][2] - 0.028) for sx, js in ((1, range(J_RAIL, NR)), (-1, range(NR - 2, J_RAIL - 1, -1))) for j in js])
    i.loft(rows, 'headliner', (0, 0, -1))
    zh = S.ROOF - 0.06
    for s in (1, -1): i.box((s * 0.14, S.ROOF_F + 0.02, zh - 0.022), (s * 0.56, S.ROOF_F - 0.13, zh - 0.008), 'headliner', 0.005, rot=Matrix.Rotation(-0.25, 3, 'X'))
    i.cyl(P(0, S.ROOF_F + 0.05, zh - 0.01), P(0, S.ROOF_F - 0.0, zh - 0.08), 0.007, 'trim_black', 8); i.box((-0.11, S.ROOF_F + 0.0, zh - 0.115), (0.11, S.ROOF_F - 0.015, zh - 0.055), 'trim_black', 0.008)
    i.finish()
    f = S.ROOF_F - 0.016
    m = Part('mirror_center'); m.quad(P(0.1, f, zh - 0.11), P(-0.1, f, zh - 0.11), P(-0.1, f, zh - 0.06), P(0.1, f, zh - 0.06), 'mirror', (0, 1, 0)); m.finish(origin=(0, f, zh - 0.085))
    lamp('light_dome', 'lamp_dome', (-0.06, S.ROOF_F - 0.42, zh - 0.012), (0.06, S.ROOF_F - 0.52, zh + 0.004), 0.004)
    # Volant : jante, trois branches, moyeu. Axe -Y local (= +Z glTF) le long de la colonne, vers le conducteur.
    w = Part('steering_wheel'); Rw, r = 0.19, 0.015; rows = []
    for a in np.linspace(0, 2 * math.pi, 41):
        rows.append([Vector(((Rw + r * math.cos(b_)) * math.cos(a), r * math.sin(b_), (Rw + r * math.cos(b_)) * math.sin(a))) for b_ in np.linspace(0, 2 * math.pi, 9)])
    w.loft(rows, 'trim_black')
    for a in (0.0, math.pi, -math.pi / 2):
        e = Vector((math.cos(a) * Rw, 0.012, math.sin(a) * Rw)); w.cyl(Vector((0, 0.03, 0)), e, 0.017, 'trim_black', 8, r2=0.012)
    w.cyl(Vector((0, -0.005, 0)), Vector((0, 0.06, 0)), 0.058, 'trim_black', 18); w.cyl(Vector((0, -0.009, 0)), Vector((0, -0.004, 0)), 0.03, 'chrome', 14)
    rot = frame(col, (0, 0, 1)); M = Matrix.Translation(hub) @ rot.to_4x4()
    for v in w.bm.verts: v.co = M @ v.co
    w.finish(origin=(hub.x, -hub.y, hub.z), rot=rot)
    # Combiné d'instruments : quad incliné vers le conducteur, aiguilles devant.
    n = Vector((0, math.cos(math.radians(14)), math.sin(math.radians(14)))); up = Vector((0, -math.sin(math.radians(14)), math.cos(math.radians(14))))
    c = P(D, C - 0.4, B - 0.055); W_, H_ = 0.38, 0.14; left = Vector((1, 0, 0))
    cl = Part('cluster')
    a, b2, c2, d2 = c + left * W_ / 2 - up * H_ / 2, c - left * W_ / 2 - up * H_ / 2, c - left * W_ / 2 + up * H_ / 2, c + left * W_ / 2 + up * H_ / 2
    cl.quad(a, b2, c2, d2, 'screen_gauges', tuple(n), uv=True); cl.finish()
    dials = {'speed': (0.30, 0.50, 0.056), 'rpm': (0.70, 0.50, 0.056), 'fuel': (0.075, 0.50, 0.030), 'temp': (0.925, 0.50, 0.030)}
    rotn = frame(n, up)
    for k, (u, v, rad) in dials.items():
        pos = c + left * (0.5 - u) * W_ + up * (v - 0.5) * H_ + n * 0.004
        nd = Part('needle_' + k)
        nd.box((-0.0022, 0.0, -0.012), (0.0022, 0.0016, rad * 0.9), 'lamp_blink'); nd.cyl(Vector((0, 0.0, 0)), Vector((0, -0.004, 0)), 0.007, 'trim_black', 10)
        Mn = Matrix.Translation(pos) @ rotn.to_4x4()
        for vv in nd.bm.verts: vv.co = Mn @ vv.co
        nd.finish(origin=(pos.x, -pos.y, pos.z), rot=rotn)
        CLUSTER[k] = {'uv': [u, v], 'radius_m': rad, 'radius_uv_x': round(rad / W_, 4)}
    CLUSTER['_quad'] = {'width': W_, 'height': H_}

def wipers():
    df, dz = S.COWL - S.ROOF_F, (S.ROOF - S.roof_sag) - S.HOOD; n = Vector((0, -dz, df)).normalized()            # normale extérieure du pare-brise (Blender)
    xw = side_x(S.COWL, S.BELT) * 0.7
    for name, x in (('wiper_l', xw * 0.62), ('wiper_r', -xw * 0.38)):
        w = Part(name); piv = P(x, S.COWL - 0.03 + bow(S.COWL - 0.03, x) * 0.2, S.HOOD + 0.03) + n * 0.016
        rot = frame(n, Vector((-1, 0, 0)))                    # au repos : couché vers la droite du véhicule, le long du bas du vitrage
        L = xw * 0.72
        w.box((-0.006, 0.0, 0.0), (0.006, 0.006, L * 0.8), 'trim_black'); w.box((-0.009, -0.004, L * 0.25), (0.009, 0.002, L), 'rubber'); w.cyl(Vector((0, 0.004, 0)), Vector((0, -0.012, 0)), 0.014, 'trim_black', 10)
        M = Matrix.Translation(piv) @ rot.to_4x4()
        for v in w.bm.verts: v.co = M @ v.co
        w.finish(origin=(piv.x, -piv.y, piv.z), rot=rot)

# ----------------------------------------------------------------------------- occlusion ambiante par sommet
def hemi(n):
    out = []
    for i in range(n):
        u = (i + 0.5) / n; ph = i * 2.399963229728653; r = math.sqrt(u); out.append((r * math.cos(ph), r * math.sin(ph), math.sqrt(1 - u)))
    return out
def bake_ao(R=0.9, nrays=36, lo=0.4):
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
        # Grands panneaux peints : on lisse l'occlusion de proche en proche, sinon le bruit d'échantillonnage fait des taches sur la laque.
        big = [p for p in me.polygons if names[p.material_index] == 'paint' and p.use_smooth]
        if big:
            nv_ = len(me.vertices); acc = np.zeros(nv_); cnt = np.zeros(nv_); pairs = set()
            for p in big:
                vs = list(p.vertices)
                for k, li in enumerate(p.loop_indices): acc[vs[k]] += cols[li, 0]; cnt[vs[k]] += 1
                for k in range(len(vs)): pairs.add((min(vs[k], vs[k - 1]), max(vs[k], vs[k - 1])))
            val = np.where(cnt > 0, acc / np.maximum(cnt, 1), 1.0); pr = np.array(sorted(pairs), dtype=np.int64)
            for _ in range(6):
                sm = np.zeros(nv_); nb = np.zeros(nv_)
                np.add.at(sm, pr[:, 0], val[pr[:, 1]]); np.add.at(sm, pr[:, 1], val[pr[:, 0]]); np.add.at(nb, pr[:, 0], 1); np.add.at(nb, pr[:, 1], 1)
                val = np.where(nb > 0, 0.45 * val + 0.55 * sm / np.maximum(nb, 1), val)
            for p in big:
                for k, li in enumerate(p.loop_indices): cols[li, :3] = 0.76 * val[p.vertices[k]] + 0.24
        ca.data.foreach_set('color', cols.reshape(-1)); me.update()
    log(f'AO : {total} échantillons')

# ----------------------------------------------------------------------------- aperçus et export
def preview(views):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.use_denoising = True; sc.cycles.samples = 24
    sc.render.threads_mode = 'FIXED'; sc.render.threads = 4; sc.render.resolution_x, sc.render.resolution_y = 800, 450; sc.view_settings.view_transform = 'AgX'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'HOSEK_WILKIE'; sky.sun_direction = Vector((0.5, -0.6, 0.62)).normalized(); sky.turbidity = 2.6
    nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.5
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 4.0; sun.data.angle = 0.03
    sun.rotation_euler = Vector((0.5, -0.6, 0.62)).to_track_quat('Z', 'Y').to_euler(); sc.collection.objects.link(sun)
    gm = bpy.data.meshes.new('ground'); gm.from_pydata([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [], [(0, 1, 2, 3)])
    g = bpy.data.objects.new('ground', gm); sc.collection.objects.link(g); gmat = bpy.data.materials.new('g'); gmat.use_nodes = True
    next(n for n in gmat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (0.16, 0.15, 0.13, 1); gm.materials.append(gmat)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = 0.02
    glow = [next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength'] for k, m in MATS.items() if k.startswith('lamp_')]
    for g_ in glow: g_.default_value = 0.0                              # optiques éteintes : on juge la pièce, pas son halo
    for name, loc, tgt, lens, pose in views:
        if pose == 'open':
            OBJS['door_fl'].rotation_euler.z = math.radians(-62); OBJS['hood'].rotation_euler.x = math.radians(-50); OBJS['tailgate'].rotation_euler.x = math.radians(-88 if S.kind == 'pickup' else 72)
        cam.location = P(*loc); cam.rotation_euler = (P(*tgt) - P(*loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
        sc.render.filepath = os.path.join(WORK, 'previews', f'{S.name}_{name}.png'); bpy.ops.render.render(write_still=True); log('aperçu', name)
        if pose == 'open':
            OBJS['door_fl'].rotation_euler.z = 0; OBJS['hood'].rotation_euler.x = 0; OBJS['tailgate'].rotation_euler.x = 0
    for o in (sun, g, cam): bpy.data.objects.remove(o)
    for g_ in glow: g_.default_value = 1.0

def gl(v): return [round(v.x, 4), round(v.z, 4), round(-v.y, 4)]
def export():
    raw = os.path.join(WORK, S.name + '_raw.glb'); out = os.path.join(OUT, S.name + '.glb')
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=raw, export_format='GLB', export_yup=True, export_apply=True, export_extras=True, use_selection=True,
                              export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True,
                              export_cameras=False, export_lights=False, export_animations=False, export_tangents=False)
    r = subprocess.run(['node', os.path.join(ROOT, 'tools', 'optimize-glb.mjs'), raw, out, '--tex', '1024'], capture_output=True, text=True, cwd=os.path.join(ROOT, 'tools'))
    if r.returncode != 0: raise SystemExit('optimize-glb : ' + r.stderr[-1500:])
    rep = json.loads(r.stdout.strip().splitlines()[-1]); log('optimisé', rep)
    pos = {k: gl(o.matrix_world.translation) for k, o in OBJS.items()}
    spec = {
        'name': S.name, 'label': S.label + ' (dessin original, sans marque)', 'file': f'assets/models/vehicles/{S.name}.glb', 'generator': 'tools/blender/build_vehicle.py',
        'units': 'metres', 'frame': 'glTF : +Z vers l\'avant, +Y haut, +X = côté gauche du véhicule (conducteur) ; origine au sol entre les essieux',
        'triangles': rep['triangles'], 'file_kb': rep['ko'], 'size_xyz': rep['size'],
        'wheelbase': 2 * S.WB, 'track': 2 * S.TRACK, 'wheel_radius': S.WR, 'wheel_width': S.WW, 'nose': S.NOSE, 'tail': S.TAIL, 'cowl': S.COWL, 'roof': S.ROOF, 'belt': S.BELT,
        'wheels': {k: pos[k] for k in ('wheel_fl', 'wheel_fr', 'wheel_rl', 'wheel_rr')}, 'wheel_axis': 'rotation.x = roulement ; braquage : rotation.y du nœud (roues avant)',
        'doors': {'door_fl': {'hinge': pos['door_fl'], 'axis': 'y', 'open_deg': -62}, 'door_fr': {'hinge': pos['door_fr'], 'axis': 'y', 'open_deg': 62}},
        'hood': {'hinge': pos['hood'], 'axis': 'x', 'open_deg': -50}, 'tailgate': {'hinge': pos['tailgate'], 'axis': 'x', 'open_deg': -88 if S.kind == 'pickup' else 72},
        'spin_nodes': 'steering_wheel, needle_*, wiper_* : tourner autour de l\'axe Z LOCAL du nœud, q = q_repos * rotZ(angle)',
        'steering_wheel': {'pos': pos['steering_wheel'], 'diameter': 0.38, 'turns_lock_to_lock': 3.2},
        'cluster': {'material': 'screen_gauges', 'note': 'u de 0 (gauche du conducteur) à 1, v de 0 (bas) à 1 ; aiguille à 0 rad = verticale ; angle positif = sens horaire vu du conducteur = rotZ(-angle)',
                    'dials': {k: v for k, v in CLUSTER.items() if not k.startswith('_')}, 'quad': CLUSTER['_quad'],
                    'ranges': {'speed': {'min': 0, 'max': 160, 'unit': 'km/h', 'deg': [-125, 125]}, 'rpm': {'min': 0, 'max': 6, 'unit': 'x1000 tr/min', 'deg': [-125, 125]},
                               'fuel': {'min': 0, 'max': 1, 'deg': [-55, 55]}, 'temp': {'min': 0, 'max': 1, 'deg': [-55, 55]}}},
        'wipers': {'wiper_l': pos['wiper_l'], 'wiper_r': pos['wiper_r'], 'sweep_deg': 105, 'note': 'repos = couché vers la droite ; balayage : rotZ(-angle), angle de 0 à sweep_deg'},
        'lights': LIGHTS, 'light_materials': 'lamp_head, lamp_tail, lamp_brake, lamp_blink, lamp_reverse, lamp_dome : émissif piloté par le jeu (matériau à cloner par nœud)',
        'screens': {'screen_gauges': 'cluster', 'screen_plate': ['plate_front', 'plate_rear']}, 'plate_text': S.plate,
        'empties': {k: pos[k] for k, o in OBJS.items() if o.type == 'EMPTY'}, 'driver_side': 'gauche (+X)',
        'materials': sorted(MATS), 'vertex_colors': 'COLOR_0 = occlusion ambiante cuite', 'textures': [], 'nodes': sorted(OBJS),
    }
    json.dump(spec, open(os.path.join(OUT, S.name + '.json'), 'w'), indent=1, ensure_ascii=False)
    log('fiche écrite')

def build(name):
    global S
    S = Spec(name); MATS.clear(); OBJS.clear(); PARTS.clear(); LIGHTS.clear(); CLUSTER.clear(); SHELL.clear(); GLYPHS.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.unit_settings.system = 'METRIC'
    materials(); build_shell(); arches()
    zf = bumper(True); zr = bumper(False); front_face(zf); rear_face(zr); extras_body(); seams(); trims(); underbody()
    if S.kind == 'pickup': bed()
    doors()
    C, B, D = S.COWL, S.BELT, S.DRV
    part('body').finish(); part('glass'); PARTS.pop('body')
    PARTS.pop('glass').finish()
    PARTS.pop('hood').finish(origin=(0, C + 0.02, S.HOOD - 0.01), extras={'kind': 'hood', 'open_angle': -50.0})
    if S.kind == 'suv': PARTS.pop('tailgate').finish(origin=(0, S.ROOF_R, z_top(S.ROOF_R)), extras={'kind': 'lift', 'open_angle': 72.0})
    for nm, s, f in (('wheel_fl', 1, S.WB), ('wheel_fr', -1, S.WB), ('wheel_rl', 1, -S.WB), ('wheel_rr', -1, -S.WB)): wheel(nm, s, f)
    interior(); wipers()
    empty('seat_driver', D, C - 1.1, B - 0.34); empty('seat_passenger', -D, C - 1.1, B - 0.34); empty('dog_seat', -D, C - 1.06, B - 0.38)
    empty('eye_driver', D, C - 1.035, B + 0.33); empty('cam_hood', 0, C + 0.05, S.HOOD + 0.16); empty('cam_bumper', 0, S.NOSE + 0.1, S.SH_N - 0.35)
    fx, ff, fz = SHELL['fuel']
    empty('exhaust_tip', -0.56, S.TAIL - 0.04, S.ROCK - 0.02); empty('fuel_cap', fx, ff, fz); empty('hitch', 0, S.TAIL - 0.04, S.ROCK + 0.1)
    empty('bed_floor', 0, (-S.WB if S.kind == 'pickup' else S.TAIL + 0.5), (S.BED_Z if S.kind == 'pickup' else S.ROCK + 0.28))
    tris = sum(len(p.vertices) - 2 for o in OBJS.values() if o.type == 'MESH' for p in o.data.polygons); log(name, 'objets', len(OBJS), 'triangles', tris)
    bpy.context.view_layer.update()
    bake_ao()
    if '--previews' in sys.argv:
        os.makedirs(os.path.join(WORK, 'previews'), exist_ok=True); L = S.NOSE
        views = [('front34', (3.3, L + 3.0, 1.8), (0, 0.1, 0.85), 50, None), ('rear34', (-3.5, S.TAIL - 3.1, 2.1), (0, -0.2, 0.8), 50, None),
                 ('side', (7.0, 0.0, 1.1), (0, 0.0, 0.9), 60, None), ('cockpit', (D, C - 1.035, B + 0.33), (0.1, C + 1.2, B), 16, None), ('open', (4.4, 2.4, 2.3), (0.2, 0.2, 0.9), 40, 'open'),
                 ('detail_f', (1.75, L + 1.25, 1.02), (0.55, L - 0.25, 0.74), 50, None), ('detail_r', (-1.7, S.TAIL - 1.5, 1.05), (-0.35, S.TAIL + 0.3, 0.8), 50, None),
                 ('wheel', (2.5, S.WB + 0.35, 0.62), (0.85, S.WB, 0.42), 70, None)]
        only = next((a.split('=')[1].split(',') for a in sys.argv if a.startswith('--views=')), None)
        preview([v for v in views if not only or v[0] in only])
    if '--no-export' not in sys.argv: export()
    log(name, 'terminé')

names = [a for a in sys.argv[1:] if a in SPECS] or (list(SPECS) if 'all' in sys.argv else ['pickup'])
for nm in names: build(nm)
