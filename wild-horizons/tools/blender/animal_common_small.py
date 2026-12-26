"""Wild Horizons - shared helpers for the small animals and the companion dog
(red fox, European rabbit, mallard, red squirrel, Labrador retriever).

Used by build_fox.py, build_rabbit.py, build_duck.py, build_squirrel.py, build_labrador.py.
Everything is rebuilt from scratch by each build script:

  quad cage (lofted cross-sections, legs bridged into holes of the trunk loft)
  -> Catmull-Clark x1 -> analytic sculpt (bulges / dents) -> pelt UVs + pack
  -> Cycles bakes (position / normal / flow-UV / masks / AO) -> numpy texture synthesis
     (coat pattern, fur-strand normal map following the loft flow, ORM)
  -> armature + analytic skin weights -> procedural clips (planted-foot IK) -> raw GLB.

Blender coordinates: +Z up, the animal faces -Y (i.e. +Z in glTF), its left side is +X.
Angles of the pose layer are in degrees: pitch > 0 = nose up (a hanging leg swings forward),
yaw > 0 = turn left, roll > 0 = roll to the animal's right.
"""
import bpy
import bmesh
import json
import math
import os
import subprocess
import sys
import time

import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.kdtree import KDTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
CACHE = os.path.normpath(os.path.join(HERE, '..', '.cache', 'animals'))
PREV = os.path.join(CACHE, 'previews')
ASSETS = os.path.join(ROOT, 'assets', 'models', 'animals')
for _d in (CACHE, PREV, ASSETS):
    os.makedirs(_d, exist_ok=True)

X = Vector((1.0, 0.0, 0.0))
Y = Vector((0.0, 1.0, 0.0))
Z = Vector((0.0, 0.0, 1.0))
T0 = time.time()
ARGS = set(a for a in sys.argv[1:] if a.startswith('--'))
FAST = '--fast' in ARGS


def log(*a):
    print('[%6.1fs]' % (time.time() - T0), *a, flush=True)


# ------------------------------------------------------------------------------------------
# scalar helpers
# ------------------------------------------------------------------------------------------
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = clamp(t)
    return t * t * (3.0 - 2.0 * t)


def sstep(a, b, x):
    if a == b:
        return 1.0 if x >= a else 0.0
    return smooth((x - a) / (b - a))


def nstep(a, b, x):
    """numpy smoothstep"""
    t = np.clip((np.asarray(x, dtype=np.float32) - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def keyed(t, keys, periodic=False):
    """Smooth (cosine eased) interpolation through (time, value) keys; values are floats or tuples."""
    ks = list(keys)
    if periodic:
        ks = ks + [(ks[0][0] + 1.0, ks[0][1])]
        t = t % 1.0
        if t < ks[0][0]:
            t += 1.0
    if t <= ks[0][0]:
        return ks[0][1]
    for (t0, v0), (t1, v1) in zip(ks, ks[1:]):
        if t <= t1:
            s = smooth((t - t0) / (t1 - t0)) if t1 > t0 else 1.0
            if isinstance(v0, (tuple, list)):
                return tuple(a + (b - a) * s for a, b in zip(v0, v1))
            return v0 + (v1 - v0) * s
    return ks[-1][1]


def catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


def srgb(hexstr):
    """'#rrggbb' -> linear RGB numpy triple"""
    h = hexstr.lstrip('#')
    c = np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def to_srgb(lin):
    lin = np.clip(lin, 0.0, 1.0)
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * np.power(lin, 1 / 2.4) - 0.055)


# ------------------------------------------------------------------------------------------
# scene
# ------------------------------------------------------------------------------------------
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 4
    sc.render.fps = 30
    sc.unit_settings.system = 'METRIC'
    return sc


def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def activate(ob):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


# ------------------------------------------------------------------------------------------
# cage construction
# ------------------------------------------------------------------------------------------
def _sup(c, e):
    return math.copysign(abs(c) ** (2.0 / e), c)


def ring_pts(c, xd, zd, hw, ht, hb=None, et=2.0, eb=None, n=16, phase=0.0, sgn=1.0, comp=True):
    """Superellipse ring around c in the plane (xd, zd). k=0 lies on +zd, then turns towards +xd.
    hw: half width (xd), ht / hb: extent towards +zd / -zd. `comp` pre-compensates the
    Catmull-Clark shrink so that the subdivided surface has the requested size."""
    hb = ht if hb is None else hb
    eb = et if eb is None else eb
    k = 3.0 / (2.0 + math.cos(2 * math.pi / n)) if comp else 1.0
    pts, angs = [], []
    for i in range(n):
        th = phase + sgn * 2 * math.pi * i / n
        s, co = math.sin(th), math.cos(th)
        e = et if co >= 0 else eb
        h = ht if co >= 0 else hb
        pts.append(c + xd * (hw * k * _sup(s, e)) + zd * (h * k * _sup(co, e)))
        angs.append(th)
    return pts, angs


SP_FIELDS = ('y', 'z', 'hw', 'ht', 'hb', 'et', 'eb', 'dens', 'x')


def expand_keys(keys):
    """Catmull-Rom resampling of station keys. key['sub'] = number of segments to the next key."""
    ks = []
    for k in keys:
        d = dict(y=0.0, z=0.0, hw=0.05, ht=0.05, hb=None, et=2.0, eb=None, dens=1.0, sub=1, tag=None, tilt=None, x=0.0)
        d.update(k)
        if d['hb'] is None:
            d['hb'] = d['ht']
        if d['eb'] is None:
            d['eb'] = d['et']
        ks.append(d)
    out = []
    for i, k in enumerate(ks):
        out.append(dict(k))
        if i == len(ks) - 1:
            break
        m = int(k['sub'])
        p0, p1, p2, p3 = ks[max(i - 1, 0)], k, ks[i + 1], ks[min(i + 2, len(ks) - 1)]
        for j in range(1, m):
            t = j / m
            d = dict(tag=None, tilt=None, sub=1)
            for f in SP_FIELDS:
                v = catmull(p0[f], p1[f], p2[f], p3[f], t)
                if f in ('hw', 'ht', 'hb', 'et', 'eb', 'dens'):
                    lo, hi = min(p1[f], p2[f]), max(p1[f], p2[f])
                    v = clamp(v, lo * 0.97, hi * 1.04)
                d[f] = v
            if p1['tilt'] is not None and p2['tilt'] is not None:
                d['tilt'] = lerp(p1['tilt'], p2['tilt'], t)
            out.append(d)
    return out


class Cage:
    """Quad cage builder. Carries per-vertex data through the subdivision as vertex groups:
    p_<part> (part mask), v_spine / v_limb (normalised position along the loft), a (0 = dorsal or
    front of the ring, 1 = ventral or back)."""

    def __init__(self):
        self.bm = bmesh.new()
        self.uv_flow = self.bm.loops.layers.uv.new('flow')
        self.uv_map = self.bm.loops.layers.uv.new('UVMap')
        self.dl = self.bm.verts.layers.deform.verify()
        self.groups = {}
        self.axes = {}
        self.uv_x = 0.0

    def gi(self, name):
        if name not in self.groups:
            self.groups[name] = len(self.groups)
        return self.groups[name]

    def setw(self, v, name, w):
        v[self.dl][self.gi(name)] = w

    # -- generic loft through explicit rings ------------------------------------------------
    def add_loft(self, rings, angs, part, key=None, vkind='limb', seam=0, cap0=None, cap1=None,
                 dens=None, first=None, vspine=None, extra=None):
        bm = self.bm
        m, n = len(rings), len(rings[0])
        if dens is None:
            dens = [1.0] * m
        elif isinstance(dens, (int, float)):
            dens = [float(dens)] * m
        RV = []
        for i, ring in enumerate(rings):
            if i == 0 and first is not None:
                RV.append(list(first))
            else:
                RV.append([bm.verts.new(p) for p in ring])
        cents = [sum(r, Vector()) / n for r in rings]
        vv = [0.0]
        for i in range(1, m):
            vv.append(vv[-1] + (cents[i] - cents[i - 1]).length)
        d0 = (cap0[1] - cents[0]).length if cap0 else 0.0
        d1 = (cap1[1] - cents[-1]).length if cap1 else 0.0
        vv = [v + d0 for v in vv]
        vtot = max(vv[-1] + d1, 1e-6)
        U = []
        for i in range(m):
            acc = [0.0]
            for j in range(n):
                a = rings[i][(seam + j) % n]
                b = rings[i][(seam + j + 1) % n]
                acc.append(acc[-1] + (b - a).length)
            c = acc[-1]
            U.append([x - c / 2 for x in acc])
        vm = [d0 * dens[0]]
        for i in range(1, m):
            vm.append(vm[-1] + (vv[i] - vv[i - 1]) * 0.5 * (dens[i] + dens[i - 1]))
        half = max(-U[i][0] * dens[i] for i in range(m))
        x0 = self.uv_x + half
        self.uv_x += 2 * half + 0.02
        faces = {}

        def setuv(f, fl, mp):
            for lp, a, b in zip(f.loops, fl, mp):
                lp[self.uv_flow].uv = a
                lp[self.uv_map].uv = b

        for i in range(m - 1):
            for j in range(n):
                k0, k1 = (seam + j) % n, (seam + j + 1) % n
                f = bm.faces.new((RV[i][k0], RV[i][k1], RV[i + 1][k1], RV[i + 1][k0]))
                fl = [(U[i][j], vv[i]), (U[i][j + 1], vv[i]), (U[i + 1][j + 1], vv[i + 1]), (U[i + 1][j], vv[i + 1])]
                mp = [(x0 + U[i][j] * dens[i], vm[i]), (x0 + U[i][j + 1] * dens[i], vm[i]),
                      (x0 + U[i + 1][j + 1] * dens[i + 1], vm[i + 1]), (x0 + U[i + 1][j] * dens[i + 1], vm[i + 1])]
                setuv(f, fl, mp)
                f.smooth = True
                faces[(i, k0)] = f
        poles = []
        for cap, i, vcap, vmcap in ((cap0, 0, 0.0, 0.0), (cap1, m - 1, vtot, vm[-1] + d1 * dens[-1])):
            if not cap:
                poles.append(None)
                continue
            pv = bm.verts.new(cap[1])
            poles.append(pv)
            for j in range(n):
                k0, k1 = (seam + j) % n, (seam + j + 1) % n
                f = bm.faces.new((RV[i][k0], RV[i][k1], pv))
                um = 0.5 * (U[i][j] + U[i][j + 1])
                fl = [(U[i][j], vv[i]), (U[i][j + 1], vv[i]), (um, vcap)]
                mp = [(x0 + U[i][j] * dens[i], vm[i]), (x0 + U[i][j + 1] * dens[i], vm[i]), (x0 + um * dens[i], vmcap)]
                setuv(f, fl, mp)
                f.smooth = True
            self.setw(pv, 'p_' + part, 1.0)
            self.setw(pv, 'v_' + vkind, 0.0 if i == 0 else 1.0)
            self.setw(pv, 'a', 0.5)
            if vspine is not None:
                self.setw(pv, 'v_spine', vspine)
            if extra:
                for g, w in extra.items():
                    self.setw(pv, g, w)
        for i in range(m):
            if i == 0 and first is not None:
                continue
            for k, v in enumerate(RV[i]):
                self.setw(v, 'p_' + part, 1.0)
                self.setw(v, 'v_' + vkind, vv[i] / vtot)
                self.setw(v, 'a', (1.0 - math.cos(angs[i][k])) / 2.0)
                if vspine is not None:
                    self.setw(v, 'v_spine', vspine)
                if extra:
                    for g, w in extra.items():
                        self.setw(v, g, w)
        pc = ([cap0[1]] if cap0 else []) + cents + ([cap1[1]] if cap1 else [])
        pv_ = ([0.0] if cap0 else []) + vv + ([vtot] if cap1 else [])
        self.axes[key or part] = dict(cents=pc, vv=pv_, vtot=vtot)
        return dict(RV=RV, faces=faces, poles=poles, n=n)

    # -- tube symmetric about the sagittal plane (trunk, jaw, tongue, bill ...) ----------------
    def add_sagittal(self, keys, part, key=None, n=16, vkind='spine', cap0=True, cap1=True, caplen=0.6, extra=None):
        sts = expand_keys(keys)
        m = len(sts)
        cents = [Vector((s['x'], s['y'], s['z'])) for s in sts]
        rings, angs, axes = [], [], []
        for i, s in enumerate(sts):
            if s['tilt'] is not None:
                t = math.radians(s['tilt'])
                a = Vector((0.0, -math.cos(t), math.sin(t)))
            else:
                a = cents[min(i + 1, m - 1)] - cents[max(i - 1, 0)]
                a.x = 0.0
                a.normalize()
            up = Vector((0.0, a.z, -a.y))
            pts, an = ring_pts(cents[i], X, up, s['hw'], s['ht'], s['hb'], s['et'], s['eb'], n)
            rings.append(pts)
            angs.append(an)
            axes.append(a)
        c0 = c1 = None
        if cap0:
            c0 = ('pole', cents[0] - axes[0] * (sts[0].get('cap', caplen * min(sts[0]['hw'], sts[0]['ht']))))
        if cap1:
            c1 = ('pole', cents[-1] + axes[-1] * (sts[-1].get('cap', caplen * min(sts[-1]['hw'], sts[-1]['ht']))))
        r = self.add_loft(rings, angs, part, key, vkind, seam=n // 2, cap0=c0, cap1=c1,
                          dens=[s['dens'] for s in sts], extra=extra)
        r['sts'] = sts
        r['tags'] = {s['tag']: i for i, s in enumerate(sts) if s['tag']}
        r['key'] = key or part
        return r

    def hole(self, sp, i0, k0, ni=2, nk=2):
        RV, faces, n = sp['RV'], sp['faces'], sp['n']
        fs = [faces[(i, (k0 + dk) % n)] for i in range(i0, i0 + ni) for dk in range(nk)]
        bmesh.ops.delete(self.bm, geom=fs, context='FACES')
        loop = []
        for dk in range(nk + 1):
            loop.append(RV[i0][(k0 + dk) % n])
        for di in range(1, ni + 1):
            loop.append(RV[i0 + di][(k0 + nk) % n])
        for dk in range(nk - 1, -1, -1):
            loop.append(RV[i0 + ni][(k0 + dk) % n])
        for di in range(ni - 1, 0, -1):
            loop.append(RV[i0 + di][k0 % n])
        return loop

    # -- limb bridged into a hole of the trunk -------------------------------------------------
    def add_leg(self, sp, tag, kq, stations, tip, part, key, side=1, ni=2, nk=2, dens=1.0, extra=None):
        """tag: tag (or index) of the first trunk ring of the hole (ni x nk quads, starting at ring vertex kq).
        stations (left side): (x, y, z, rf, rw[, mode[, e]]) rf = fore-aft half size, rw = lateral.
        mode 'h' keeps the ring horizontal, a number is a fixed pitch of the ring axis in degrees
        (0 = pointing down, 90 = pointing forward)."""
        n = sp['n']
        i0 = sp['tags'][tag] if isinstance(tag, str) else tag
        k0 = kq if side > 0 else (n - kq - nk) % n
        B = self.hole(sp, i0, k0, ni, nk)
        nb = len(B)
        cB = sum((v.co for v in B), Vector()) / nb
        cs = [Vector((side * s[0], s[1], s[2])) for s in stations]
        tipv = Vector((side * tip[0], tip[1], tip[2]))
        path = [cB] + cs + [tipv]
        frames = []
        for j, s in enumerate(stations):
            mode = s[5] if len(s) > 5 else None
            if mode == 'h':
                a = Vector((0, 0, -1))
            elif isinstance(mode, (int, float)):
                t = math.radians(mode)
                a = Vector((0, -math.sin(t), -math.cos(t)))
            else:
                a = (path[j + 2] - path[j]).normalized()
            o = (X - a * X.dot(a)).normalized()
            f = a.cross(o)
            frames.append((a, o, f))
        a0, o0, f0 = frames[0]
        th = [math.atan2((b.co - cB).dot(o0), (b.co - cB).dot(f0)) for b in B]

        def wrap(x):
            return (x + math.pi) % (2 * math.pi) - math.pi

        tot = sum(wrap(th[(i + 1) % nb] - th[i]) for i in range(nb))
        sgn = 1.0 if tot > 0 else -1.0
        sx = sum(math.cos(th[i] - sgn * 2 * math.pi * i / nb) for i in range(nb))
        sy = sum(math.sin(th[i] - sgn * 2 * math.pi * i / nb) for i in range(nb))
        phase = math.atan2(sy, sx)
        rings = [[b.co.copy() for b in B]]
        angs = [th]
        for s, (a, o, f) in zip(stations, frames):
            e = s[6] if len(s) > 6 else 2.0
            pts, an = ring_pts(Vector((side * s[0], s[1], s[2])), o, f, s[4], s[3], None, e, None, nb, phase, sgn)
            rings.append(pts)
            angs.append(an)
        seam = max(range(nb), key=lambda i: -side * math.sin(phase + sgn * 2 * math.pi * i / nb))
        ax = self.axes[sp['key']]
        vs = sum(ax['vv'][i + 1] for i in range(i0, i0 + ni + 1)) / (ni + 1) / ax['vtot']
        return self.add_loft(rings, angs, part, key, 'limb', seam=seam, cap1=('pole', tipv), dens=dens,
                             first=B, vspine=vs, extra=extra)

    # -- flat leaf (ear, feather) as a thin closed loft -----------------------------------------
    def add_leaf(self, mids, widths, across, thick, part, key, curl=0.0, n=8, dens=1.0, vspine=None,
                 tip_len=None, extra=None, flip=False):
        """mids: midline points base -> tip; widths: half widths; across: vector(s) across the leaf.
        The leaf faces +-(tangent x across); curl bends the rim towards the face normal."""
        m = len(mids)
        mids = [Vector(p) for p in mids]
        if isinstance(across, Vector) or not isinstance(across[0], (list, tuple, Vector)):
            across = [Vector(across)] * m
        if isinstance(thick, (int, float)):
            thick = [thick] * m
        if isinstance(curl, (int, float)):
            curl = [curl] * m
        rings, angs, tans = [], [], []
        for i in range(m):
            t = (mids[min(i + 1, m - 1)] - mids[max(i - 1, 0)]).normalized()
            r = Vector(across[i])
            r = (r - t * r.dot(t)).normalized()
            nrm = t.cross(r)
            if flip:
                nrm = -nrm
            pts, an = ring_pts(mids[i], r, nrm, widths[i], thick[i] / 2, None, 2.0, None, n)
            if curl[i]:
                for q in range(n):
                    xl = (pts[q] - mids[i]).dot(r) / max(widths[i], 1e-6)
                    pts[q] = pts[q] + nrm * (curl[i] * widths[i] * (xl * xl - 0.35))
            rings.append(pts)
            angs.append(an)
            tans.append(t)
        tl = tip_len if tip_len is not None else widths[-1] * 0.7
        c1 = ('pole', mids[-1] + tans[-1] * tl)
        c0 = ('pole', mids[0] - tans[0] * widths[0] * 0.3)
        return self.add_loft(rings, angs, part, key, 'limb', seam=n // 2, cap0=c0, cap1=c1, dens=dens,
                             vspine=vspine, extra=extra)

    def to_object(self, name, levels=1):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        ob = link(bpy.data.objects.new(name, me))
        for g, _ in sorted(self.groups.items(), key=lambda kv: kv[1]):
            ob.vertex_groups.new(name=g)
        if levels:
            md = ob.modifiers.new('sub', 'SUBSURF')
            md.levels = levels
            md.render_levels = levels
            md.uv_smooth = 'PRESERVE_BOUNDARIES'
            activate(ob)
            bpy.ops.object.modifier_apply(modifier='sub')
        for p in ob.data.polygons:
            p.use_smooth = True
        return ob


def read_groups(ob):
    me = ob.data
    n = len(me.vertices)
    out = {g.name: np.zeros(n, dtype=np.float32) for g in ob.vertex_groups}
    names = [g.name for g in ob.vertex_groups]
    for v in me.vertices:
        for g in v.groups:
            out[names[g.group]][v.index] = g.weight
    return out


def get_co(ob):
    me = ob.data
    co = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get('co', co)
    return co.reshape(-1, 3)


def set_co(ob, co):
    ob.data.vertices.foreach_set('co', np.asarray(co, dtype=np.float32).ravel())
    ob.data.update()


def get_normals(ob):
    me = ob.data
    nn = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertex_normals.foreach_get('vector', nn)
    return nn.reshape(-1, 3)


class Sculpt:
    """Analytic sculpt brushes on the subdivided mesh (mirrored across X by default)."""

    def __init__(self, ob, groups=None):
        self.ob = ob
        self.g = groups or {}

    def _mask(self, parts):
        if not parts:
            return None
        m = None
        for p in parts:
            a = self.g.get('p_' + p)
            if a is not None:
                m = a.copy() if m is None else m + a
        return m

    def bulge(self, c, r, amt, dir=None, mirror=True, parts=None, power=2.0):
        """Displace vertices within (ellipsoidal) radius r of c by amt along the normal or `dir`."""
        co = get_co(self.ob)
        nn = get_normals(self.ob) if dir is None else None
        r = np.array([r, r, r], dtype=np.float32) if isinstance(r, (int, float)) else np.array(r, dtype=np.float32)
        msk = self._mask(parts)
        sides = (1.0, -1.0) if (mirror and abs(c[0]) > 1e-5) else (1.0,)
        for sx in sides:
            cc = np.array([c[0] * sx, c[1], c[2]], dtype=np.float32)
            d2 = (((co - cc) / r) ** 2).sum(axis=1)
            w = np.clip(1.0 - d2, 0.0, 1.0) ** power
            if msk is not None:
                w = w * msk
            if dir is None:
                co = co + nn * (w * amt)[:, None]
            else:
                dd = np.array([dir[0] * sx, dir[1], dir[2]], dtype=np.float32)
                co = co + dd[None, :] * (w * amt)[:, None]
        set_co(self.ob, co)

    def smooth(self, c, r, iters=2, mirror=True, strength=0.6):
        me = self.ob.data
        co = get_co(self.ob)
        ed = np.empty(len(me.edges) * 2, dtype=np.int32)
        me.edges.foreach_get('vertices', ed)
        ed = ed.reshape(-1, 2)
        r = np.array([r, r, r], dtype=np.float32) if isinstance(r, (int, float)) else np.array(r, dtype=np.float32)
        w = np.zeros(len(co), dtype=np.float32)
        for sx in ((1.0, -1.0) if mirror else (1.0,)):
            cc = np.array([c[0] * sx, c[1], c[2]], dtype=np.float32)
            d2 = (((co - cc) / r) ** 2).sum(axis=1)
            w = np.maximum(w, np.clip(1.0 - d2, 0.0, 1.0))
        deg = np.zeros(len(co), dtype=np.float32)
        np.add.at(deg, ed[:, 0], 1)
        np.add.at(deg, ed[:, 1], 1)
        for _ in range(iters):
            acc = np.zeros_like(co)
            np.add.at(acc, ed[:, 0], co[ed[:, 1]])
            np.add.at(acc, ed[:, 1], co[ed[:, 0]])
            avg = acc / np.maximum(deg, 1)[:, None]
            co = co + (avg - co) * (w * strength)[:, None]
        set_co(self.ob, co)


def surface_point(ob, origin, direction):
    """First hit of a ray on the object (object space)."""
    hit, loc, nrm, idx = ob.ray_cast(Vector(origin), Vector(direction).normalized())
    return (loc, nrm) if hit else (None, None)


# ------------------------------------------------------------------------------------------
# extra geometry: eyes, collar
# ------------------------------------------------------------------------------------------
def make_eye_texture(path, iris='#5a3a1c', pupil='round', size=128, sclera='#120c08', iris_r=0.62, pupil_r=0.30):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = (xx + 0.5) / size * 2 - 1
    v = (yy + 0.5) / size * 2 - 1
    r = np.sqrt(u * u + v * v)
    ang = np.arctan2(v, u)
    ic = srgb(iris)
    streak = 0.85 + 0.3 * vnoise2(ang * 9.0, r * 3.0, 3)
    col = np.zeros((size, size, 3), dtype=np.float32)
    grad = (0.55 + 0.6 * nstep(pupil_r, iris_r, r)) * streak
    col[:] = ic[None, None, :] * grad[:, :, None]
    if pupil == 'slit':
        pm = nstep(1.0, 0.8, np.sqrt((u / (pupil_r * 0.42)) ** 2 + (v / (pupil_r * 1.5)) ** 2))
    else:
        pm = nstep(pupil_r * 1.08, pupil_r * 0.9, r)
    col *= (1.0 - pm)[:, :, None]
    limb = nstep(iris_r * 0.86, iris_r, r)
    col *= (1.0 - 0.75 * limb)[:, :, None]
    sc = srgb(sclera)
    out = nstep(iris_r * 0.98, iris_r * 1.06, r)
    col = col * (1 - out)[:, :, None] + sc[None, None, :] * out[:, :, None]
    save_png(path, col, True)
    return path


def add_eyes(body, centers_hint, radius, look, mat, embed=0.45, name='eyes', segs=12, rings=8, mirror=True):
    """Glossy eye spheres. centers_hint: point near the surface (left side); look: outward direction.
    The eye is snapped on the surface along -look and embedded. Returns (object, list of centres)."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new('UVMap')
    cents = []
    for sx in ((1.0, -1.0) if mirror else (1.0,)):
        lk = Vector((look[0] * sx, look[1], look[2])).normalized()
        hint = Vector((centers_hint[0] * sx, centers_hint[1], centers_hint[2]))
        loc, _ = surface_point(body, hint + lk * 0.3, -lk)
        if loc is None:
            loc = hint
        c = loc - lk * (radius * embed)
        cents.append(c)
        zax = lk
        xax = (Z.cross(zax)).normalized()
        yax = zax.cross(xax)
        rot = Matrix((xax, yax, zax)).transposed()
        geom = bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
        vs = geom['verts']
        for v in vs:
            lc = v.co.copy()
            v.co = c + rot @ lc
        fs = set()
        for v in vs:
            for f in v.link_faces:
                fs.add(f)
        for f in fs:
            f.smooth = True
            for lp in f.loops:
                d = rot.transposed() @ (lp.vert.co - c) / radius
                lp[uvl].uv = (0.5 + 0.5 * d.x, 0.5 + 0.5 * d.y)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = link(bpy.data.objects.new(name, me))
    me.materials.append(mat)
    return ob, cents


def make_simple_material(name, color, rough=0.5, metal=0.0, coat=0.0, tex=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Base Color'].default_value = (color[0], color[1], color[2], 1.0)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if coat:
        bsdf.inputs['Coat Weight'].default_value = coat
        bsdf.inputs['Coat Roughness'].default_value = 0.05
    if tex:
        img = bpy.data.images.load(tex)
        tn = nt.nodes.new('ShaderNodeTexImage')
        tn.image = img
        nt.links.new(tn.outputs['Color'], bsdf.inputs['Base Color'])
    return mat


def make_collar(body, center, axis, width=0.024, thick=0.005, gap=0.004, segs=24, name='collar',
                color=(0.33, 0.085, 0.045), tag=True):
    """Leather collar hugging the neck (ray-cast fit) plus a round metal tag."""
    axis = Vector(axis).normalized()
    center = Vector(center)
    u = (X - axis * X.dot(axis)).normalized()
    w = axis.cross(u)
    bm = bmesh.new()
    prof = [(-width / 2, 0.0), (-width / 2, thick), (width / 2, thick), (width / 2, 0.0)]
    rings = []
    rad = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        d = u * math.cos(a) + w * math.sin(a)
        loc, _ = surface_point(body, center, d)
        r = (loc - center).length if loc is not None else 0.08
        rad.append(r)
    # smooth the radii a little so the band stays a clean loop
    rad = [(rad[i - 1] + 2 * rad[i] + rad[(i + 1) % segs]) / 4 for i in range(segs)]
    for i in range(segs):
        a = 2 * math.pi * i / segs
        d = u * math.cos(a) + w * math.sin(a)
        rings.append([bm.verts.new(center + d * (rad[i] + gap + pr) + axis * pa) for pa, pr in prof])
    for i in range(segs):
        r0, r1 = rings[i], rings[(i + 1) % segs]
        for j in range(4):
            f = bm.faces.new((r0[j], r0[(j + 1) % 4], r1[(j + 1) % 4], r1[j]))
            f.smooth = True
            f.material_index = 0
    for e in bm.edges:
        # ring-direction edges are the creases of the band
        a, b = e.verts
        ia = next(i for i, r in enumerate(rings) if a in r)
        ib = next(i for i, r in enumerate(rings) if b in r)
        if ia != ib:
            e.smooth = False
    if tag:
        # tag hangs at the ventral side of the neck (direction -w is "down" for a forward axis)
        dn = -w if (-w).z < 0 else w
        i_dn = min(range(segs), key=lambda i: (u * math.cos(2 * math.pi * i / segs) + w * math.sin(2 * math.pi * i / segs) - dn).length)
        base = center + dn * (rad[i_dn] + gap + thick)
        tc = base + dn * 0.016 + axis * 0.004
        n_t = 12
        tr = 0.0115
        fr, bk = [], []
        for i in range(n_t):
            a = 2 * math.pi * i / n_t
            p = tc + u * (math.cos(a) * tr) + dn * (math.sin(a) * tr)
            fr.append(bm.verts.new(p + axis * 0.0012))
            bk.append(bm.verts.new(p - axis * 0.0012))
        cf = bm.verts.new(tc + axis * 0.0012)
        cb = bm.verts.new(tc - axis * 0.0012)
        for i in range(n_t):
            j = (i + 1) % n_t
            for f in (bm.faces.new((fr[i], fr[j], cf)), bm.faces.new((bk[j], bk[i], cb)),
                      bm.faces.new((fr[i], bk[i], bk[j], fr[j]))):
                f.material_index = 1
                f.smooth = False
        # small ring linking tag and collar
        lr, ls = 0.0055, 6
        lc = base + dn * 0.004
        prev = None
        loops = []
        for i in range(8):
            a = 2 * math.pi * i / 8
            cdir = axis * math.cos(a) + dn * math.sin(a)
            cc = lc + cdir * lr
            lp = []
            for j in range(ls):
                b = 2 * math.pi * j / ls
                lp.append(bm.verts.new(cc + (cdir * math.cos(b) + u * math.sin(b)) * 0.0011))
            loops.append(lp)
        for i in range(8):
            l0, l1 = loops[i], loops[(i + 1) % 8]
            for j in range(ls):
                f = bm.faces.new((l0[j], l0[(j + 1) % ls], l1[(j + 1) % ls], l1[j]))
                f.material_index = 1
                f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = link(bpy.data.objects.new(name, me))
    me.materials.append(make_simple_material('collar', color, rough=0.62))
    me.materials.append(make_simple_material('collar_tag', (0.83, 0.62, 0.25), rough=0.28, metal=1.0))
    return ob


# ------------------------------------------------------------------------------------------
# numpy noise
# ------------------------------------------------------------------------------------------
def _hash(ix, iy, seed):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + int(seed) * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = h ^ (h >> 16)
    return (h & 0xFFFFFF).astype(np.float32) / np.float32(0xFFFFFF)


def vnoise2(x, y, seed=0):
    x = np.asarray(x, dtype=np.float32)
    y = np.asarray(y, dtype=np.float32)
    x0 = np.floor(x)
    y0 = np.floor(y)
    fx = x - x0
    fy = y - y0
    fx = fx * fx * (3 - 2 * fx)
    fy = fy * fy * (3 - 2 * fy)
    ix = x0.astype(np.int64)
    iy = y0.astype(np.int64)
    a = _hash(ix, iy, seed)
    b = _hash(ix + 1, iy, seed)
    c = _hash(ix, iy + 1, seed)
    d = _hash(ix + 1, iy + 1, seed)
    return (a + (b - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy


def fbm2(x, y, octaves=4, seed=0, gain=0.5):
    tot = np.zeros_like(np.asarray(x, dtype=np.float32))
    amp, f, norm = 1.0, 1.0, 0.0
    for o in range(octaves):
        tot += amp * vnoise2(np.asarray(x) * f, np.asarray(y) * f, seed + o * 17)
        norm += amp
        amp *= gain
        f *= 2.0
    return tot / norm


def fbm3(P, scale, octaves=4, seed=0):
    """Cheap 3D-ish fbm: three 2D projections averaged (object-space mottling without UV seams)."""
    x, y, z = P[..., 0] * scale, P[..., 1] * scale, P[..., 2] * scale
    return (fbm2(x, y, octaves, seed) + fbm2(y + 31.7, z, octaves, seed + 5) + fbm2(z + 11.3, x + 7.1, octaves, seed + 9)) / 3.0


def strands(u, v, width=0.004, length=0.05, seed=0, wander=0.6):
    """Fur strand height field (0..1) from flow coordinates in metres; strands run along v."""
    uu = u / width + wander * (fbm2(u / 0.035, v / 0.07, 2, seed + 3) - 0.5) * 8.0
    col = np.floor(uu)
    off = _hash(col.astype(np.int64), np.zeros_like(col, dtype=np.int64), seed + 7) * 13.0
    a = vnoise2(uu, v / length + off, seed)
    b = vnoise2(uu * 2.3 + 5.0, v / (length * 0.6) + off * 1.7, seed + 11)
    c = vnoise2(uu * 0.45, v / (length * 2.0), seed + 23)
    return np.clip(0.5 * a + 0.3 * b + 0.2 * c, 0.0, 1.0)


def scallops(u, v, fw=0.02, fl=0.03, seed=0, jitter=0.25):
    """Overlapping feather rows running along +v. Returns (height 0..1, edge 0..1, cell id noise)."""
    row = np.floor(v / fl)
    uo = u / fw + 0.5 * (row % 2) + jitter * (_hash(row.astype(np.int64), np.zeros_like(row, dtype=np.int64), seed) - 0.5)
    a = uo - np.floor(uo) - 0.5
    b = v / fl - row
    # rounded tip of the feather at the far end (b -> 1)
    tip = 1.0 - (2.0 * a) ** 2
    edge_d = (b - (0.25 + 0.75 * tip))
    h = np.clip(0.35 + 0.65 * b, 0, 1) * nstep(0.02, -0.12, edge_d)
    edge = nstep(-0.22, -0.02, edge_d) * nstep(0.10, 0.0, edge_d)
    cid = _hash(np.floor(uo).astype(np.int64), row.astype(np.int64), seed + 3)
    shaft = nstep(0.07, 0.0, np.abs(a)) * nstep(0.0, 0.3, b)
    return h, edge, cid, shaft


# ------------------------------------------------------------------------------------------
# images / baking
# ------------------------------------------------------------------------------------------
def save_png(path, arr, is_srgb):
    """arr: (H, W, 3|4) float, row 0 = bottom (Blender / UV convention). Linear input; sRGB encoded if asked."""
    h, w = arr.shape[:2]
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgb = arr[..., :3]
    rgba[..., :3] = to_srgb(rgb) if is_srgb else np.clip(rgb, 0, 1)
    if arr.shape[2] == 4:
        rgba[..., 3] = arr[..., 3]
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = 'sRGB' if is_srgb else 'Non-Color'
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)
    return path


def load_png(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)


class Baker:
    """Bakes geometry buffers of the body mesh into UV space with Cycles (emission / AO passes)."""

    def __init__(self, ob, res, margin=None):
        self.ob = ob
        self.res = res
        self.margin = margin if margin is not None else max(4, res // 96)
        sc = bpy.context.scene
        sc.render.engine = 'CYCLES'
        sc.cycles.device = 'CPU'
        sc.render.bake.use_selected_to_active = False
        sc.render.bake.target = 'IMAGE_TEXTURES'
        sc.render.bake.margin_type = 'EXTEND'
        if sc.world is None:
            sc.world = bpy.data.worlds.new('world')
        self.mat = bpy.data.materials.new('bake_tmp')
        self.mat.use_nodes = True
        nt = self.mat.node_tree
        nt.nodes.clear()
        self.out = nt.nodes.new('ShaderNodeOutputMaterial')
        self.em = nt.nodes.new('ShaderNodeEmission')
        self.diff = nt.nodes.new('ShaderNodeBsdfDiffuse')
        self.tex = nt.nodes.new('ShaderNodeTexImage')
        self.img = bpy.data.images.new('bake_img', res, res, alpha=False, float_buffer=True, is_data=True)
        self.tex.image = self.img
        nt.nodes.active = self.tex
        self.tex.select = True
        ob.data.materials.clear()
        ob.data.materials.append(self.mat)
        ob.data.uv_layers.active = ob.data.uv_layers['UVMap']
        ob.data.uv_layers['UVMap'].active_render = True

    def _bake(self, kind, samples, margin, denoise=False):
        sc = bpy.context.scene
        sc.cycles.samples = samples
        sc.cycles.use_denoising = denoise
        sc.render.bake.margin = margin
        activate(self.ob)
        bpy.ops.object.bake(type=kind, margin=margin, use_clear=True)
        a = np.empty(self.res * self.res * 4, dtype=np.float32)
        self.img.pixels.foreach_get(a)
        return a.reshape(self.res, self.res, 4)[..., :3].copy()

    def emit(self, build, margin=None):
        nt = self.mat.node_tree
        for l in list(self.em.inputs['Color'].links):
            nt.links.remove(l)
        src = build(nt)
        nt.links.new(src, self.em.inputs['Color'])
        nt.links.new(self.em.outputs[0], self.out.inputs['Surface'])
        return self._bake('EMIT', 1, self.margin if margin is None else margin)

    def position(self, scale=2.5):
        def build(nt):
            tc = nt.nodes.new('ShaderNodeTexCoord')
            mp = nt.nodes.new('ShaderNodeVectorMath')
            mp.operation = 'MULTIPLY_ADD'
            mp.inputs[1].default_value = (1 / scale, 1 / scale, 1 / scale)
            mp.inputs[2].default_value = (0.5, 0.5, 0.5)
            nt.links.new(tc.outputs['Object'], mp.inputs[0])
            return mp.outputs[0]
        return (self.emit(build) - 0.5) * scale

    def normal(self):
        def build(nt):
            g = nt.nodes.new('ShaderNodeNewGeometry')
            mp = nt.nodes.new('ShaderNodeVectorMath')
            mp.operation = 'MULTIPLY_ADD'
            mp.inputs[1].default_value = (0.5, 0.5, 0.5)
            mp.inputs[2].default_value = (0.5, 0.5, 0.5)
            nt.links.new(g.outputs['Normal'], mp.inputs[0])
            return mp.outputs[0]
        n = self.emit(build) * 2.0 - 1.0
        return n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)

    def flow(self, scale=4.0):
        def build(nt):
            uv = nt.nodes.new('ShaderNodeUVMap')
            uv.uv_map = 'flow'
            mp = nt.nodes.new('ShaderNodeVectorMath')
            mp.operation = 'MULTIPLY_ADD'
            mp.inputs[1].default_value = (1 / scale, 1 / scale, 0)
            mp.inputs[2].default_value = (0.5, 0.25, 0)
            nt.links.new(uv.outputs['UV'], mp.inputs[0])
            return mp.outputs[0]
        a = self.emit(build)
        return (a[..., 0] - 0.5) * scale, (a[..., 1] - 0.25) * scale

    def attrs(self, arrays):
        """arrays: dict name -> per-vertex float array in [0,1]. Returns dict name -> (res,res) map."""
        me = self.ob.data
        names = list(arrays.keys())
        out = {}
        nv = len(me.vertices)
        for i in range(0, len(names), 3):
            trio = names[i:i + 3]
            col = np.zeros((nv, 4), dtype=np.float32)
            col[:, 3] = 1.0
            for j, nm in enumerate(trio):
                col[:, j] = arrays[nm]
            an = 'bk%d' % (i // 3)
            ca = me.color_attributes.new(an, 'FLOAT_COLOR', 'POINT')
            ca.data.foreach_set('color', col.ravel())

            def build(nt, an=an):
                at = nt.nodes.new('ShaderNodeAttribute')
                at.attribute_name = an
                return at.outputs['Color']
            a = self.emit(build)
            for j, nm in enumerate(trio):
                out[nm] = a[..., j]
            me.color_attributes.remove(me.color_attributes[an])
        return out

    def coverage(self):
        def build(nt):
            rgb = nt.nodes.new('ShaderNodeRGB')
            rgb.outputs[0].default_value = (1, 1, 1, 1)
            return rgb.outputs[0]
        inner = self.emit(build, margin=0)[..., 0] > 0.5
        outer = self.emit(build)[..., 0] > 0.5
        return inner, outer

    def ao(self, samples=32, distance=0.2):
        nt = self.mat.node_tree
        nt.links.new(self.diff.outputs[0], self.out.inputs['Surface'])
        w = bpy.context.scene.world
        w.light_settings.distance = distance
        return self._bake('AO', samples, self.margin, denoise=True)[..., 0]

    def done(self):
        self.ob.data.materials.clear()
        bpy.data.materials.remove(self.mat)
        bpy.data.images.remove(self.img)


class G:
    """Texel-space geometry buffers handed to the species paint function."""
    pass


def bake_gbuffer(ob, res, groups, ao_samples=32, ao_dist=0.2, extra=None):
    bk = Baker(ob, res)
    g = G()
    g.res = res
    g.P = bk.position()
    g.N = bk.normal()
    g.fu, g.fv = bk.flow()
    arrays = {k: np.clip(v, 0, 1) for k, v in groups.items() if k.startswith(('p_', 'v_', 'a', 'x_'))}
    if extra:
        arrays.update(extra)
    g.m = bk.attrs(arrays)
    g.inner, g.cov = bk.coverage()
    log('  g-buffer baked, AO ...')
    g.ao = bk.ao(ao_samples, ao_dist)
    bk.done()
    return g


def gdist(g, p, mirror=True):
    """Distance map to a point (mirrored across X)."""
    d = np.linalg.norm(g.P - np.array(p, dtype=np.float32), axis=2)
    if mirror and abs(p[0]) > 1e-6:
        d = np.minimum(d, np.linalg.norm(g.P - np.array([-p[0], p[1], p[2]], dtype=np.float32), axis=2))
    return d


def gdist_seg(g, a, b, mirror=True):
    def one(a, b):
        a = np.array(a, dtype=np.float32)
        b = np.array(b, dtype=np.float32)
        ab = b - a
        t = np.clip(((g.P - a) @ ab) / max(float(ab @ ab), 1e-9), 0, 1)
        return np.linalg.norm(g.P - (a + t[..., None] * ab), axis=2)
    d = one(a, b)
    if mirror:
        d = np.minimum(d, one((-a[0], a[1], a[2]), (-b[0], b[1], b[2])))
    return d


def mixc(a, b, t):
    """Mix colour images / triples with a (H, W) factor."""
    t = np.asarray(t, dtype=np.float32)[..., None]
    return np.asarray(a, dtype=np.float32) * (1 - t) + np.asarray(b, dtype=np.float32) * t


def height_to_normal(h, strength):
    gy, gx = np.gradient(h.astype(np.float32))
    nx, ny = -gx * strength, -gy * strength
    nz = np.ones_like(h, dtype=np.float32)
    l = np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([nx / l * 0.5 + 0.5, ny / l * 0.5 + 0.5, nz / l * 0.5 + 0.5], axis=2)


def write_textures(name, g, base, rough, height, nstrength=6.0, ao_mix=0.35, ao_floor=0.35, suffix=''):
    """Compose and save base colour (sRGB), normal and ORM PNGs. Returns paths."""
    ao = np.clip(g.ao, 0, 1)
    ao = np.clip((ao - 0.0) / 1.0, ao_floor, 1.0)
    bc = base * (1.0 - ao_mix + ao_mix * ao)[..., None]
    mean = bc[g.inner].mean(axis=0) if g.inner.any() else np.array([0.5, 0.5, 0.5])
    bc = np.where(g.cov[..., None], bc, mean[None, None, :])
    paths = {}
    paths['base'] = save_png(os.path.join(CACHE, '%s_basecolor%s.png' % (name, suffix)), bc, True)
    if height is not None:
        nm = height_to_normal(np.where(g.cov, height, 0.5), nstrength)
        nm = np.where(g.cov[..., None], nm, np.array([0.5, 0.5, 1.0], dtype=np.float32)[None, None, :])
        paths['normal'] = save_png(os.path.join(CACHE, '%s_normal%s.png' % (name, suffix)), nm, False)
        orm = np.stack([np.where(g.cov, ao, 1.0), np.where(g.cov, np.clip(rough, 0.04, 1.0), 0.8), np.zeros_like(ao)], axis=2)
        paths['orm'] = save_png(os.path.join(CACHE, '%s_orm%s.png' % (name, suffix)), orm, False)
    return paths


def gltf_output_group():
    ng = bpy.data.node_groups.get('glTF Material Output')
    if ng is None:
        ng = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
        ng.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
        ng.nodes.new('NodeGroupInput')
    return ng


def make_pbr_material(name, paths, sheen=0.35, sheen_rough=0.5, sheen_tint=(1.0, 0.95, 0.85)):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tb = nt.nodes.new('ShaderNodeTexImage')
    tb.image = bpy.data.images.load(paths['base'])
    nt.links.new(tb.outputs['Color'], bsdf.inputs['Base Color'])
    if 'normal' in paths:
        tn = nt.nodes.new('ShaderNodeTexImage')
        tn.image = bpy.data.images.load(paths['normal'])
        tn.image.colorspace_settings.name = 'Non-Color'
        nm = nt.nodes.new('ShaderNodeNormalMap')
        nt.links.new(tn.outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    if 'orm' in paths:
        to = nt.nodes.new('ShaderNodeTexImage')
        to.image = bpy.data.images.load(paths['orm'])
        to.image.colorspace_settings.name = 'Non-Color'
        sep = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(to.outputs['Color'], sep.inputs[0])
        nt.links.new(sep.outputs[1], bsdf.inputs['Roughness'])
        nt.links.new(sep.outputs[2], bsdf.inputs['Metallic'])
        grp = nt.nodes.new('ShaderNodeGroup')
        grp.node_tree = gltf_output_group()
        nt.links.new(sep.outputs[0], grp.inputs['Occlusion'])
    if sheen:
        # glTF only carries the sheen colour: the weight is folded into the tint so that the export matches the render
        bsdf.inputs['Sheen Weight'].default_value = 1.0
        bsdf.inputs['Sheen Roughness'].default_value = sheen_rough
        bsdf.inputs['Sheen Tint'].default_value = (sheen_tint[0] * sheen, sheen_tint[1] * sheen, sheen_tint[2] * sheen, 1.0)
    return mat


def pack_uvs(ob, margin=0.006, merge_overlap=False):
    me = ob.data
    me.uv_layers.active = me.uv_layers['UVMap']
    activate(ob)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, rotate_method='CARDINAL', scale=True, margin_method='FRACTION',
                            margin=margin, shape_method='CONCAVE', merge_overlap=merge_overlap)
    bpy.ops.object.mode_set(mode='OBJECT')


# ------------------------------------------------------------------------------------------
# armature
# ------------------------------------------------------------------------------------------
def mirror_bones(bones):
    """bones: list of dict(name, head, tail, parent, ...). '_l' bones are duplicated as '_r'."""
    out = []
    for b in bones:
        out.append(b)
    for b in bones:
        if b['name'].endswith('_l'):
            r = dict(b)
            r['name'] = b['name'][:-2] + '_r'
            r['head'] = (-b['head'][0], b['head'][1], b['head'][2])
            r['tail'] = (-b['tail'][0], b['tail'][1], b['tail'][2])
            if b.get('parent', '') and b['parent'].endswith('_l'):
                r['parent'] = b['parent'][:-2] + '_r'
            if b.get('zaxis') is not None:
                r['zaxis'] = (-b['zaxis'][0], b['zaxis'][1], b['zaxis'][2])
            out.append(r)
    return out


def build_armature(name, bones):
    arm = bpy.data.armatures.new(name)
    ob = link(bpy.data.objects.new(name, arm))
    activate(ob)
    bpy.ops.object.mode_set(mode='EDIT')
    for b in bones:
        eb = arm.edit_bones.new(b['name'])
        eb.head = Vector(b['head'])
        eb.tail = Vector(b['tail'])
        d = (eb.tail - eb.head).normalized()
        if b.get('zaxis') is not None:
            eb.align_roll(Vector(b['zaxis']))
        else:
            zz = X.cross(d)
            if zz.length < 1e-4:
                zz = Z
            eb.align_roll(zz.normalized())
        if b.get('parent'):
            eb.parent = arm.edit_bones[b['parent']]
        eb.use_connect = False
        eb.use_deform = b.get('deform', True)
    bpy.ops.object.mode_set(mode='OBJECT')
    arm.display_type = 'STICK'
    return ob


# ------------------------------------------------------------------------------------------
# skin weights
# ------------------------------------------------------------------------------------------
class Skinner:
    def __init__(self, ob, arm, axes, groups):
        self.ob, self.arm, self.axes, self.g = ob, arm, axes, groups
        self.co = get_co(ob)
        self.bones = [b.name for b in arm.data.bones]
        self.bi = {n: i for i, n in enumerate(self.bones)}
        self.W = np.zeros((len(self.co), len(self.bones)), dtype=np.float32)
        self.locked = np.zeros(len(self.co), dtype=bool)

    def head(self, b):
        return np.array(self.arm.data.bones[b].head_local, dtype=np.float32)

    def tail(self, b):
        return np.array(self.arm.data.bones[b].tail_local, dtype=np.float32)

    def _proj_v(self, axis, p):
        ax = self.axes[axis]
        best, bv = 1e9, 0.0
        p = Vector(p)
        for i in range(len(ax['cents']) - 1):
            a, b = ax['cents'][i], ax['cents'][i + 1]
            ab = b - a
            t = clamp((p - a).dot(ab) / max(ab.length_squared, 1e-12))
            d = (p - (a + ab * t)).length
            if d < best:
                best = d
                bv = ax['vv'][i] + t * (ax['vv'][i + 1] - ax['vv'][i])
        return bv / ax['vtot']

    def chain(self, part, vname, axis, chain, side=0, bw=0.5, joints=None, bw_abs=None, mask=None):
        """Blend a chain of bones along the loft parameter. joints: optional explicit v positions."""
        par = {b.name: (b.parent.name if b.parent else None) for b in self.arm.data.bones}
        jv = []
        for i in range(len(chain) - 1):
            a, b = chain[i], chain[i + 1]
            if joints and joints[i] is not None:
                jv.append(joints[i])
                continue
            jp = self.head(a) if par.get(a) == b else self.head(b)
            jv.append(self._proj_v(axis, jp))
        v = self.g[vname]
        m = self.g['p_' + part].copy() if mask is None else mask.copy()
        if side:
            m = m * (self.co[:, 0] * side > 0)
        nb = len(chain)
        spans = []
        for i in range(nb):
            lo = jv[i - 1] if i > 0 else 0.0
            hi = jv[i] if i < nb - 1 else 1.0
            spans.append(max(hi - lo, 1e-4))
        prod = np.ones(len(v), dtype=np.float32)
        for i in range(nb):
            if i < nb - 1:
                h = bw * min(spans[i], spans[i + 1])
                if bw_abs is not None:
                    h = bw_abs[i] if isinstance(bw_abs, (list, tuple)) else bw_abs
                t = nstep(jv[i] - h, jv[i] + h, v)
                w = prod * (1 - t)
                prod = prod * t
            else:
                w = prod
            self.W[:, self.bi[chain[i]]] += m * w
        return jv

    def rigid(self, part, bone, side=0, lock=True):
        m = self.g['p_' + part].copy()
        if side:
            m = m * (self.co[:, 0] * side > 0)
        self.W[:, self.bi[bone]] += m
        if lock:
            self.locked |= m > 0.5

    def envelope(self, bone, r_in, r_out, wmax=0.9, side=0, parts=('spine',), a=None, b=None, zmax=None):
        a = self.head(bone) if a is None else np.array(a, dtype=np.float32)
        b = self.tail(bone) if b is None else np.array(b, dtype=np.float32)
        ab = b - a
        t = np.clip(((self.co - a) @ ab) / max(float(ab @ ab), 1e-9), 0, 1)
        d = np.linalg.norm(self.co - (a + t[:, None] * ab), axis=1)
        e = wmax * nstep(r_out, r_in, d)
        pm = np.zeros(len(self.co), dtype=np.float32)
        for p in parts:
            pm += self.g.get('p_' + p, 0)
        e = e * np.clip(pm, 0, 1)
        if side:
            e = e * nstep(0.0, 0.02, self.co[:, 0] * side)
        if zmax is not None:
            e = e * nstep(zmax[1], zmax[0], self.co[:, 2])
        self.W *= (1 - e)[:, None]
        self.W[:, self.bi[bone]] += e

    def smooth(self, iters=2, strength=0.5):
        me = self.ob.data
        ed = np.empty(len(me.edges) * 2, dtype=np.int32)
        me.edges.foreach_get('vertices', ed)
        ed = ed.reshape(-1, 2)
        deg = np.zeros(len(self.co), dtype=np.float32)
        np.add.at(deg, ed[:, 0], 1)
        np.add.at(deg, ed[:, 1], 1)
        for _ in range(iters):
            acc = np.zeros_like(self.W)
            np.add.at(acc, ed[:, 0], self.W[ed[:, 1]])
            np.add.at(acc, ed[:, 1], self.W[ed[:, 0]])
            avg = acc / np.maximum(deg, 1)[:, None]
            new = self.W + (avg - self.W) * strength
            new[self.locked] = self.W[self.locked]
            self.W = new

    def write(self, max_inf=4):
        ob = self.ob
        for g in list(ob.vertex_groups):
            ob.vertex_groups.remove(g)
        W = self.W.copy()
        if W.shape[1] > max_inf:
            idx = np.argsort(-W, axis=1)[:, max_inf:]
            np.put_along_axis(W, idx, 0.0, axis=1)
        s = W.sum(axis=1, keepdims=True)
        bad = int((s[:, 0] < 1e-5).sum())
        if bad:
            log('  WARNING: %d vertices without weights' % bad)
        W = W / np.maximum(s, 1e-6)
        vgs = [ob.vertex_groups.new(name=n) for n in self.bones]
        nz = np.argwhere(W > 0.004)
        for vi, bi in nz:
            vgs[bi].add([int(vi)], float(W[vi, bi]), 'REPLACE')
        for vg in list(ob.vertex_groups):
            pass
        self.Wn = W
        return W


def skin_rigid(ob, bone):
    vg = ob.vertex_groups.new(name=bone)
    vg.add(list(range(len(ob.data.vertices))), 1.0, 'REPLACE')


def skin_from_nearest(ob, src, W, bones, k=3):
    """Copy skin weights to `ob` from the nearest vertices of `src` (weights W, bone name list)."""
    sco = get_co(src)
    kd = KDTree(len(sco))
    for i, c in enumerate(sco):
        kd.insert(Vector(c), i)
    kd.balance()
    vgs = {}
    for v in ob.data.vertices:
        acc = {}
        tot = 0.0
        for (_, idx, d) in kd.find_n(v.co, k):
            wd = 1.0 / (d + 1e-4)
            tot += wd
            for bi in np.nonzero(W[idx] > 0.01)[0]:
                acc[bi] = acc.get(bi, 0.0) + wd * float(W[idx, bi])
        top = sorted(acc.items(), key=lambda kv: -kv[1])[:4]
        s = sum(w for _, w in top) or 1.0
        for bi, w in top:
            nm = bones[bi]
            if nm not in vgs:
                vgs[nm] = ob.vertex_groups.new(name=nm)
            vgs[nm].add([v.index], w / s, 'REPLACE')


def bind(ob, arm):
    ob.parent = arm
    md = ob.modifiers.new('armature', 'ARMATURE')
    md.object = arm
    return md


# ------------------------------------------------------------------------------------------
# pose engine (pure python FK / IK, then baked to dense keys)
# ------------------------------------------------------------------------------------------
def _qx(deg):
    return Quaternion(X, math.radians(deg))


def _qy(deg):
    return Quaternion(Y, math.radians(deg))


def _qz(deg):
    return Quaternion(Z, math.radians(deg))


def pyr_quat(pitch, yaw, roll):
    """Armature-axis rotation: roll (about forward, -Y), then pitch (nose up), then yaw (left)."""
    return _qz(yaw) @ _qx(-pitch) @ _qy(-roll)


class Poser:
    def __init__(self, arm):
        self.arm = arm
        bones = arm.data.bones
        self.names = []

        def walk(b):
            self.names.append(b.name)
            for c in b.children:
                walk(c)
        for b in bones:
            if b.parent is None:
                walk(b)
        self.parent = {b.name: (b.parent.name if b.parent else None) for b in bones}
        self.rest = {b.name: b.matrix_local.copy() for b in bones}
        self.rel = {}
        for b in bones:
            self.rel[b.name] = (self.rest[b.parent.name].inverted() @ self.rest[b.name]) if b.parent else self.rest[b.name].copy()
        self.restq = {n: m.to_quaternion() for n, m in self.rest.items()}
        self.length = {b.name: b.length for b in bones}
        self.head0 = {b.name: b.head_local.copy() for b in bones}
        self.tail0 = {b.name: b.tail_local.copy() for b in bones}
        self.reset()

    def reset(self):
        self.loc = {n: Vector((0, 0, 0)) for n in self.names}
        self.rot = {n: Quaternion() for n in self.names}
        self.scl = {n: Vector((1, 1, 1)) for n in self.names}

    def basis(self, n):
        return Matrix.LocRotScale(self.loc[n], self.rot[n], self.scl[n])

    def world(self, n):
        p = self.parent[n]
        m = self.rel[n] @ self.basis(n)
        return (self.world(p) @ m) if p else m

    def frame(self, n):
        """World matrix of the bone's rest frame under the current parent pose (before its own basis)."""
        p = self.parent[n]
        return (self.world(p) @ self.rel[n]) if p else self.rel[n].copy()

    def rotw(self, n, pitch=0.0, yaw=0.0, roll=0.0):
        q = pyr_quat(pitch, yaw, roll)
        rq = self.restq[n]
        self.rot[n] = self.rot[n] @ (rq.inverted() @ q @ rq)

    def move(self, n, d):
        """Translate bone by armature-space vector (parent assumed un-rotated)."""
        self.loc[n] = self.loc[n] + self.restq[n].inverted() @ Vector(d)

    def aim(self, n, d, xh=None, zh=None):
        yv = Vector(d).normalized()
        if zh is not None:
            zv = Vector(zh)
            zv = (zv - yv * zv.dot(yv)).normalized()
            xv = yv.cross(zv)
        else:
            xv = Vector(xh) if xh is not None else X.copy()
            xv = (xv - yv * xv.dot(yv)).normalized()
            zv = xv.cross(yv)
        m = Matrix((xv, yv, zv)).transposed()
        fq = self.frame(n).to_quaternion()
        self.rot[n] = fq.inverted() @ m.to_quaternion()

    def delta(self, n):
        """Rotation of bone n's rest frame (under current parents) relative to the rest pose."""
        return self.frame(n).to_quaternion() @ self.restq[n].inverted()

    def to_pose_bones(self):
        for n in self.names:
            pb = self.arm.pose.bones[n]
            pb.rotation_mode = 'QUATERNION'
            pb.location = self.loc[n]
            pb.rotation_quaternion = self.rot[n]
            pb.scale = self.scl[n]


def solve_leg(P, leg, off, foot_pitch=0.0, paw_pitch=0.0, bodyw=0.0, knee_out=0.0):
    """leg: dict(bones=(upper, lower, foot, paw), pole=+1 back / -1 forward).
    off: offset of the paw joint from its rest position (armature space when bodyw = 0, relative to
    the limb's parent bone when bodyw = 1)."""
    if len(leg['bones']) == 3:          # bird leg: the IK target is the foot joint itself
        U, L, F = leg['bones']
        W = None
        lF = 0.0
        p0 = P.head0[F]
    else:
        U, L, F, W = leg['bones']
        lF = P.length[F]
        p0 = P.head0[W]
    par = P.parent[U]
    lU, lL = P.length[U], P.length[L]
    off = Vector(off)
    tw = p0 + off
    dq = P.delta(U)
    bodyw = clamp(bodyw, 0.0, 1.0)      # pose mixes may overshoot
    if bodyw > 0.0:
        pm = P.world(par) @ P.rest[par].inverted()
        tb = pm @ (p0 + off)
        tw = tw.lerp(tb, bodyw)
        dq = Quaternion().slerp(dq, bodyw)
    else:
        dq = Quaternion()
    S = P.frame(U).translation
    side = 1.0 if p0.x >= 0 else -1.0
    dF0 = (P.tail0[F] - P.head0[F]).normalized()
    dF = dq @ (_qx(-foot_pitch) @ dF0)
    wp = tw - dF * lF
    glide = leg.get('glide', 0.0)
    if glide:
        # scapular / pelvic glide: the limb root follows the paw a little (more reach, livelier shoulders)
        rest_off = (P.head0[F] - P.head0[U])
        dv = dq.inverted() @ (wp - S) - rest_off
        gsh = Vector((0.0, clamp(0.35 * dv.y, -glide, glide), clamp(0.25 * dv.z, -glide * 0.6, glide * 0.6)))
        P.loc[U] = P.frame(U).to_quaternion().inverted() @ (dq @ gsh)
        S = S + dq @ gsh
    v = wp - S
    d = v.length
    dmax = (lU + lL) * 0.9995
    dmin = abs(lU - lL) * 1.02 + 1e-4
    if d > dmax:
        v = v * (dmax / d)
        d = dmax
        wp = S + v
    if d < dmin:
        v = v.normalized() * dmin if d > 1e-6 else Vector((0, 0, -dmin))
        d = dmin
        wp = S + v
    nv = v / d
    pole = dq @ Vector((0.0, float(leg.get('pole', 1)), 0.0))
    pole = pole + dq @ Vector((side * (leg.get('pole_out', 0.0) + knee_out), 0, 0))
    mv = pole - nv * pole.dot(nv)
    if mv.length < 1e-5:
        mv = Vector((0, 0, 1))
    mv.normalize()
    ca = clamp((lU * lU + d * d - lL * lL) / (2 * lU * d), -1.0, 1.0)
    sa = math.sqrt(max(0.0, 1 - ca * ca))
    E = S + (nv * ca + mv * sa) * lU
    xh = dq @ X
    if knee_out or leg.get('pole_out'):
        # keep the hinge axis perpendicular to the (tilted) leg plane
        pl = (E - S).cross(wp - E)
        if pl.length > 1e-6:
            pl.normalize()
            xh = pl if pl.dot(xh) > 0 else -pl
    P.aim(U, E - S, xh=xh)
    P.aim(L, wp - E, xh=xh)
    P.aim(F, dF, xh=dq @ X if W is None else xh)
    if W is not None:
        dW0 = (P.tail0[W] - P.head0[W]).normalized()
        P.aim(W, dq @ (_qx(-paw_pitch) @ dW0), xh=xh)
    return wp


LEG_KEYS = ('fl', 'fr', 'hl', 'hr')


def L(dx=0.0, dy=0.0, dz=0.0, foot=0.0, paw=0.0, bw=0.0, ko=0.0):
    """Leg pose tuple: paw-joint offset, foot pitch, paw pitch, body-relative weight, knee-out."""
    return (dx, dy, dz, foot, paw, bw, ko)


def transition(A, B, t, body=(0.0, 1.0), steps=None, mid=None):
    """Blend pose A -> B. body: (t0, t1) of the body move; steps: {leg: (t0, t1, lift)} foot steps."""
    s = sstep(body[0], body[1], t)
    out = pose_mix(A, B, s)
    if mid:
        out = pose_add(out, mid, math.sin(math.pi * s))
    for leg, (t0, t1, h) in (steps or {}).items():
        sl = sstep(t0, t1, t)
        a = A.get(leg, L())
        b = B.get(leg, L())
        v = [x + (y - x) * sl for x, y in zip(a, b)]
        v[2] += h * math.sin(math.pi * sl)
        out[leg] = tuple(v)
    return out


def pose_mix(a, b, t):
    out = {}
    for k in set(a) | set(b):
        va, vb = a.get(k), b.get(k)
        ref = va if va is not None else vb
        dflt = tuple(1.0 for _ in ref) if k.startswith('scale:') else tuple(0.0 for _ in ref)
        va = dflt if va is None else va
        vb = dflt if vb is None else vb
        out[k] = tuple(x + (y - x) * t for x, y in zip(va, vb))
    return out


def pose_add(a, b, w=1.0):
    out = dict(a)
    for k, vb in b.items():
        if k in out:
            if k.startswith('scale:'):
                out[k] = tuple(x * (1 + (y - 1) * w) for x, y in zip(out[k], vb))
            else:
                out[k] = tuple(x + y * w for x, y in zip(out[k], vb))
        else:
            if k.startswith('scale:'):
                out[k] = tuple(1 + (y - 1) * w for y in vb)
            else:
                out[k] = tuple(y * w for y in vb)
    return out


def pose_seq(t, keys):
    """Eased blend through a list of (time, pose) keys."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, p0), (t1, p1) in zip(keys, keys[1:]):
        if t <= t1:
            return pose_mix(p0, p1, smooth((t - t0) / (t1 - t0)))
    return keys[-1][1]


def apply_pose(P, cfg, pose):
    """pose keys: 'hips': (dx,dy,dz,pitch,yaw,roll); '<bone>' or '<group>': (pitch,yaw,roll);
    'loc:<bone>': (x,y,z); 'scale:<bone>': (sx,sy,sz); leg keys: (dx,dy,dz,foot,paw,bodyw[,splay])."""
    P.reset()
    groups = cfg.get('groups', {})
    legs = cfg.get('legs', {})
    custom = cfg.get('custom_keys', ())
    for k, v in pose.items():
        if k in legs or k in custom:
            continue
        if k == 'hips':
            P.move(cfg.get('hips', 'hips'), v[0:3])
            P.rotw(cfg.get('hips', 'hips'), v[3], v[4], v[5])
        elif k.startswith('loc:'):
            P.move(k[4:], v)
        elif k.startswith('scale:'):
            P.scl[k[6:]] = Vector(v)
        elif k in groups:
            bl = groups[k]
            for b in bl:
                P.rotw(b, v[0] / len(bl), v[1] / len(bl), v[2] / len(bl))
        elif k in cfg.get('each', {}):
            for b in cfg['each'][k]:
                P.rotw(b, v[0], v[1], v[2])
        else:
            P.rotw(k, v[0], v[1], v[2])
    for k, leg in legs.items():
        v = pose.get(k, (0, 0, 0, 0, 0, 0, 0))
        solve_leg(P, leg, v[0:3], v[3], v[4], v[5] if len(v) > 5 else 0.0, v[6] if len(v) > 6 else 0.0)
    for fn in cfg.get('solvers', ()):
        fn(P, pose)


def foot_cycle(ph, duty, stride, lift, toe_off=18.0, fold=30.0, curl=25.0):
    """One leg of a gait in place: returns (dy, dz, foot_pitch, paw_pitch). +dy is backwards."""
    if ph < duty:
        s = ph / duty
        y = (s - 0.5) * stride
        k = sstep(0.72, 1.0, s)
        return y, 0.0, -toe_off * k, -toe_off * 0.6 * k
    s = (ph - duty) / (1.0 - duty)
    vel = stride / duty * (1.0 - duty)
    y0, y1 = 0.5 * stride, -0.5 * stride
    h00 = 2 * s ** 3 - 3 * s ** 2 + 1
    h10 = s ** 3 - 2 * s ** 2 + s
    h01 = -2 * s ** 3 + 3 * s ** 2
    h11 = s ** 3 - s ** 2
    y = h00 * y0 + h10 * vel + h01 * y1 + h11 * vel
    z = lift * math.sin(math.pi * s ** 0.85) ** 1.2
    rel = 1.0 - sstep(0.0, 0.35, s)
    foot = -(toe_off * rel + fold * math.sin(math.pi * s) ** 1.5)
    paw = -(toe_off * 0.6 * rel + curl * math.sin(math.pi * min(1.0, s * 1.15)))
    return y, z, foot, paw


def quad_gait(u, g):
    """Generic quadruped gait pose. g keys: phase {leg: offset}, duty, stride, lift, plus body terms
    (bob, bob_n, bob_ph, pitch, pitch_ph, roll, yaw, sway, flex, flex_ph, head, tail_sway, tail_lift,
    bias {leg: dy}, lift_h, stride_h, dz)."""
    pose = {}
    w = 2 * math.pi * u
    for leg in LEG_KEYS:
        ph = (u + g['phase'][leg]) % 1.0
        hind = leg[0] == 'h'
        stride = g.get('stride_h', g['stride']) if hind else g['stride']
        lift = g.get('lift_h', g['lift']) if hind else g['lift']
        duty = g.get('duty_h', g['duty']) if hind else g['duty']
        y, z, foot, paw = foot_cycle(ph, duty, stride, lift, g.get('toe_off', 18.0),
                                     g.get('fold_h', g.get('fold', 30.0)) if hind else g.get('fold', 30.0),
                                     g.get('curl', 25.0))
        pose[leg] = (0.0, y + g.get('bias', {}).get(leg, 0.0), z, foot, paw, 0.0, 0.0)
    n = g.get('bob_n', 2)
    dz = g.get('dz', 0.0) - g.get('bob', 0.0) * math.cos(n * w + g.get('bob_ph', 0.0))
    pitch = g.get('pitch0', 0.0) + g.get('pitch', 0.0) * math.sin(n * w + g.get('pitch_ph', 0.0))
    roll = g.get('roll', 0.0) * math.sin(w + g.get('roll_ph', 0.0))
    yaw = g.get('yaw', 0.0) * math.sin(w + g.get('yaw_ph', 0.0))
    flex = g.get('flex0', 0.0) + g.get('flex', 0.0) * math.sin(w + g.get('flex_ph', 0.0))
    pose['hips'] = (g.get('sway', 0.0) * math.sin(w + g.get('sway_ph', 0.0)), 0.0, dz, pitch + 0.5 * flex, yaw, roll)
    pose['spine'] = (-flex - 0.3 * pitch, -1.7 * yaw, -roll * 0.7)
    hb = g.get('head', 0.0) * math.sin(n * w + g.get('head_ph', 0.0))
    pose['neck'] = (0.45 * flex - 0.5 * pitch + hb + g.get('neck0', 0.0), 0.5 * yaw, -roll * 0.2)
    pose['head'] = (0.1 * flex - 0.2 * pitch - hb * 0.6 + g.get('head0', 0.0), 0.2 * yaw, -roll * 0.1)
    ts = g.get('tail_sway', 0.0)
    pose['tail'] = (-g.get('tail_lift', 0.0) + g.get('tail_bob', 0.0) * math.sin(n * w + 1.0), ts * math.sin(w + 0.6), 0.0)
    return pose


def quad_death(u, hz, hw, side=1, extra=None):
    """Collapse onto one flank (side=1: the animal's right) and stay there. hz: rest height of the hips
    bone, hw: half width of the trunk. Ends lying on the side with relaxed legs."""
    k = keyed(u, [(0, 0.0), (.10, .05), (.46, 1.0), (.56, .93), (.70, 1.0), (1, 1.0)])
    buck = keyed(u, [(0, 0.0), (.16, 1.0), (.5, .5), (1, .3)])
    bw = sstep(.08, .34, u)
    p = {'hips': (-side * hw * 1.1 * k, 0, -(hz - hw) * k - .12 * hz * buck * (1 - k), -3 * buck * (1 - k), 5 * k * side, 90 * k * side),
         'spine': (-5 * k, -6 * k * side, 0), 'neck': (-16 * k + 10 * buck * (1 - k), -14 * k * side, 0),
         'head': (-6 * k, -6 * k * side, 6 * k * side), 'jaw': (-9 * k, 0, 0), 'tail': (12 * k, -10 * k * side, 0)}
    for leg in LEG_KEYS:
        ls = 1 if leg[1] == 'l' else -1
        upper = (ls == side)          # legs of the upper flank droop towards the ground
        hind = leg[0] == 'h'
        dx = (-side * hw * 1.25 * k) if upper else 0.0
        dy = ((.12 if hind else -.10) * hz) * k
        dz = (.14 * hz * buck) + (.10 * hz * k if upper else .05 * hz * k)
        p[leg] = L(dx=dx, dy=dy, dz=dz, foot=(-18 if hind else -25) * k, paw=-30 * k, bw=bw)
    if extra:
        p = pose_add(p, extra, k)
    return p


def quad_bones(J, tail_n, tongue=False, ears=True):
    """Standard quadruped skeleton from a joint dict (left side)."""
    B = [dict(name='root', head=(0, 0, 0), tail=(0, -.5 * abs(J['hips'][2]), 0), parent=None, deform=False)]

    def add(name, h, t, parent, **kw):
        B.append(dict(name=name, head=h, tail=t, parent=parent, **kw))
    add('hips', J['hips'], J['spine_1'], 'root')
    add('spine_1', J['spine_1'], J['spine_2'], 'hips')
    add('spine_2', J['spine_2'], J['chest'], 'spine_1')
    add('chest', J['chest'], J['neck_1'], 'spine_2')
    if 'neck_2' in J:
        add('neck_1', J['neck_1'], J['neck_2'], 'chest')
        add('neck_2', J['neck_2'], J['head'], 'neck_1')
        add('head', J['head'], J['head_tip'], 'neck_2')
    else:
        add('neck_1', J['neck_1'], J['head'], 'chest')
        add('head', J['head'], J['head_tip'], 'neck_1')
    add('jaw', J['jaw'], J['jaw_tip'], 'head')
    if tongue:
        add('tongue', J['tongue'], J['tongue_tip'], 'jaw')
    if ears:
        add('ear_l', J['ear'], J['ear_tip'], 'head')
    par = 'hips'
    for i in range(tail_n):
        add('tail_%d' % (i + 1), J['tail'][i], J['tail'][i + 1], par)
        par = 'tail_%d' % (i + 1)
    add('leg_front_upper_l', J['shoulder'], J['elbow'], 'chest')
    add('leg_front_lower_l', J['elbow'], J['wrist'], 'leg_front_upper_l')
    add('leg_front_foot_l', J['wrist'], J['fpaw'], 'leg_front_lower_l')
    add('leg_front_paw_l', J['fpaw'], J['ftoe'], 'leg_front_foot_l')
    add('leg_hind_upper_l', J['hip'], J['stifle'], 'hips')
    add('leg_hind_lower_l', J['stifle'], J['hock'], 'leg_hind_upper_l')
    add('leg_hind_foot_l', J['hock'], J['hpaw'], 'leg_hind_lower_l')
    add('leg_hind_paw_l', J['hpaw'], J['htoe'], 'leg_hind_foot_l')
    return mirror_bones(B)


def quad_cfg(tail_n, neck_n=2, glide=0.0):
    legs = {}
    for k, nm, pole in (('fl', 'front', 1), ('fr', 'front', 1), ('hl', 'hind', -1), ('hr', 'hind', -1)):
        s = k[1]
        legs[k] = dict(bones=tuple('leg_%s_%s_%s' % (nm, part, s) for part in ('upper', 'lower', 'foot', 'paw')),
                       pole=pole, glide=glide if nm == 'front' else glide * 0.5)
    return dict(legs=legs,
                groups={'spine': ['spine_1', 'spine_2', 'chest'], 'neck': ['neck_%d' % (i + 1) for i in range(neck_n)],
                        'tail': ['tail_%d' % (i + 1) for i in range(tail_n)]},
                each={'ears': ['ear_l', 'ear_r']})


QUAD_LOC = ('hips', 'leg_front_upper_l', 'leg_front_upper_r', 'leg_hind_upper_l', 'leg_hind_upper_r')


def stand(**kw):
    p = {'hips': (0, 0, 0, 0, 0, 0), 'fl': L(), 'fr': L(), 'hl': L(), 'hr': L()}
    p.update(kw)
    return p


def gait_speed(g, T):
    return round(g['stride'] / (g['duty'] * T), 2)


def breathe(u, n=1, amp=1.0, dz=.002):
    w = math.sin(2 * math.pi * n * u)
    return {'spine': (0.6 * amp * w, 0, 0), 'neck': (-0.5 * amp * w, 0, 0), 'hips': (0, 0, dz * amp * w, 0, 0, 0)}


# ------------------------------------------------------------------------------------------
# clips
# ------------------------------------------------------------------------------------------
def bake_clip(arm, P, cfg, name, fn, duration, loop, fps=30, loc_bones=('hips',), scale_bones=()):
    """fn(u) -> pose dict, u in 0..1 (periodic for loops). Writes one action with dense keys."""
    N = max(1, int(round(duration * fps)))
    names = [n for n in P.names]
    rots = {n: [] for n in names}
    locs = {n: [] for n in loc_bones}
    scls = {n: [] for n in scale_bones}
    for f in range(N + 1):
        u = (f % N) / N if loop else f / N
        apply_pose(P, cfg, fn(u))
        for n in names:
            rots[n].append(P.rot[n].copy())
        for n in loc_bones:
            locs[n].append(P.loc[n].copy())
        for n in scale_bones:
            scls[n].append(P.scl[n].copy())
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    slot = act.slots.new(id_type='OBJECT', name=arm.name)
    layer = act.layers.new('Layer')
    strip = layer.strips.new(type='KEYFRAME')
    cb = strip.channelbag(slot, ensure=True)
    fr = np.arange(N + 1, dtype=np.float32)

    def curve(path, idx, vals, grp):
        fc = cb.fcurves.new(path, index=idx, group_name=grp)
        fc.keyframe_points.add(N + 1)
        co = np.empty((N + 1) * 2, dtype=np.float32)
        co[0::2] = fr
        co[1::2] = vals
        fc.keyframe_points.foreach_set('co', co)
        fc.keyframe_points.foreach_set('interpolation', [1] * (N + 1))
        fc.update()

    for n in names:
        qs = rots[n]
        for i in range(1, len(qs)):
            if qs[i].dot(qs[i - 1]) < 0:
                qs[i].negate()
        if loop and qs[-1].dot(qs[0]) < 0.999999:
            pass
        for c in range(4):
            curve('pose.bones["%s"].rotation_quaternion' % n, c, [q[c] for q in qs], n)
    for n in loc_bones:
        for c in range(3):
            curve('pose.bones["%s"].location' % n, c, [v[c] for v in locs[n]], n)
    for n in scale_bones:
        for c in range(3):
            curve('pose.bones["%s"].scale' % n, c, [v[c] for v in scls[n]], n)
    act['loop'] = bool(loop)
    return act


def set_action(arm, act, frame=0):
    if arm.animation_data is None:
        arm.animation_data_create()
    arm.animation_data.action = act
    if act is not None:
        try:
            arm.animation_data.action_slot = act.slots[0]
        except Exception:
            pass
    else:
        for pb in arm.pose.bones:
            pb.location = (0, 0, 0)
            pb.rotation_quaternion = (1, 0, 0, 0)
            pb.scale = (1, 1, 1)
    bpy.context.scene.frame_set(int(frame))
    bpy.context.view_layer.update()


def push_nla(arm):
    ad = arm.animation_data or arm.animation_data_create()
    ad.action = None
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.scale = (1, 1, 1)
    for act in bpy.data.actions:
        tr = ad.nla_tracks.new()
        tr.name = act.name
        st = tr.strips.new(act.name, 0, act)
        st.name = act.name
        tr.mute = True


# ------------------------------------------------------------------------------------------
# previews
# ------------------------------------------------------------------------------------------
class Studio:
    def __init__(self, ground_z=0.0):
        sc = bpy.context.scene
        self.sc = sc
        sc.render.engine = 'CYCLES'
        sc.cycles.device = 'CPU'
        sc.cycles.use_denoising = True
        sc.cycles.max_bounces = 3
        sc.cycles.use_adaptive_sampling = True
        sc.view_settings.view_transform = 'Standard'
        try:
            sc.view_settings.look = 'None'
        except Exception:
            pass
        sc.render.image_settings.file_format = 'PNG'
        sc.render.film_transparent = False
        w = sc.world or bpy.data.worlds.new('world')
        sc.world = w
        w.use_nodes = True
        bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
        bg.inputs[0].default_value = (0.62, 0.70, 0.80, 1.0)
        bg.inputs[1].default_value = 0.9
        sun = bpy.data.lights.new('sun', 'SUN')
        sun.energy = 3.2
        sun.angle = math.radians(6)
        self.sun = link(bpy.data.objects.new('prev_sun', sun))
        self.sun.rotation_euler = (math.radians(52), math.radians(8), math.radians(-38))
        me = bpy.data.meshes.new('prev_ground')
        s = 30.0
        me.from_pydata([(-s, -s, ground_z), (s, -s, ground_z), (s, s, ground_z), (-s, s, ground_z)], [], [(0, 1, 2, 3)])
        self.ground = link(bpy.data.objects.new('prev_ground', me))
        me.materials.append(make_simple_material('prev_ground', (0.23, 0.26, 0.20), rough=0.95))
        cam = bpy.data.cameras.new('prev_cam')
        cam.lens = 85
        cam.sensor_width = 36
        self.cam = link(bpy.data.objects.new('prev_cam', cam))
        sc.camera = self.cam
        self.objs = [self.sun, self.ground, self.cam]

    def shot(self, path, center, radius, az, el, res=(960, 540), samples=24):
        sc = self.sc
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.render.resolution_percentage = 100
        sc.cycles.samples = samples
        sc.cycles.use_denoising = True
        cam = self.cam
        fov = 2 * math.atan(18.0 / cam.data.lens)
        vfov = 2 * math.atan(math.tan(fov / 2) * res[1] / res[0])
        dist = radius / math.sin(min(fov, vfov) / 2) * 1.02
        a, e = math.radians(az), math.radians(el)
        d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        cam.location = Vector(center) + d * dist
        cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        cam.data.clip_start = 0.01
        cam.data.clip_end = 200
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        return path

    def remove(self):
        for o in self.objs:
            bpy.data.objects.remove(o, do_unlink=True)


def contact_sheet(paths, out, cols=3):
    ims = [load_png(p) for p in paths]
    h, w = ims[0].shape[:2]
    rows = (len(ims) + cols - 1) // cols
    sheet = np.zeros((rows * h, cols * w, 4), dtype=np.float32)
    sheet[..., 3] = 1
    for i, im in enumerate(ims):
        r, c = i // cols, i % cols
        y0 = (rows - 1 - r) * h
        sheet[y0:y0 + h, c * w:(c + 1) * w, :] = im
    img = bpy.data.images.new('sheet', cols * w, rows * h, alpha=False)
    img.pixels.foreach_set(sheet.ravel())
    img.filepath_raw = out
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)
    return out


def bbox(objs):
    lo = Vector((1e9, 1e9, 1e9))
    hi = -lo
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in objs:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        for v in me.vertices:
            p = ev.matrix_world @ v.co
            for i in range(3):
                lo[i] = min(lo[i], p[i])
                hi[i] = max(hi[i], p[i])
        ev.to_mesh_clear()
    return lo, hi


def model_previews(name, objs, head_c, head_r, tag='', res=(960, 540), samples=24, extra_views=(), nviews=6, cols=3):
    """Side, front 3/4, rear 3/4, head close-up, front, top. Returns the contact sheet path."""
    st = Studio()
    lo, hi = bbox(objs)
    c = (lo + hi) / 2
    r = (hi - lo).length / 2 * 0.92
    views = [('side', c, r, 90, 6), ('front34', c, r, 38, 14), ('rear34', c, r, 142, 16),
             ('head', head_c, head_r, 52, 8), ('front', c, r * 0.8, 0, 5), ('top', c, r, 90, 80)]
    views = views[:nviews] + list(extra_views)
    paths = []
    for vn, vc, vr, az, el in views:
        p = os.path.join(PREV, '%s_%s%s.png' % (name, vn, tag))
        st.shot(p, vc, vr, az, el, res, samples)
        paths.append(p)
    st.remove()
    out = os.path.join(PREV, '%s_sheet_model%s.png' % (name, tag))
    contact_sheet(paths, out, cols)
    log('  model previews ->', out)
    return out


def anim_previews(name, arm, objs, shots, tag='', res=(960, 540), samples=24, cols=3):
    """shots: list of (clip, frame_fraction 0..1, az, el[, radius_scale]). Poses via the baked actions."""
    st = Studio()
    set_action(arm, None)
    lo, hi = bbox(objs)
    r0 = (hi - lo).length / 2
    paths = []
    for s in shots:
        clip, ff, az, el = s[:4]
        act = bpy.data.actions[clip]
        f0, f1 = act.frame_range
        fr = int(round(f0 + (f1 - f0) * ff))
        set_action(arm, act, fr)
        lo, hi = bbox(objs)
        c = (lo + hi) / 2
        r = max((hi - lo).length / 2, r0 * 0.75) * (s[4] if len(s) > 4 else 1.0)
        p = os.path.join(PREV, '%s_anim_%s_%02d%s.png' % (name, clip, int(ff * 100), tag))
        st.shot(p, c, r, az, el, res, samples)
        paths.append(p)
    st.remove()
    set_action(arm, None)
    out = os.path.join(PREV, '%s_sheet_anim%s.png' % (name, tag))
    contact_sheet(paths, out, cols)
    log('  anim previews ->', out)
    return out


# ------------------------------------------------------------------------------------------
# export
# ------------------------------------------------------------------------------------------
def export_glb(path, objs, image_format='AUTO', quality=85):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    sc = bpy.context.scene
    sc.frame_set(0)
    bpy.ops.export_scene.gltf(
        filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=True,
        export_extras=True, export_draco_mesh_compression_enable=False,
        export_animations=True, export_animation_mode='ACTIONS', export_frame_range=False,
        export_force_sampling=True, export_optimize_animation_size=True,
        export_optimize_animation_keep_anim_armature=True, export_anim_slide_to_zero=False,
        export_skins=True, export_all_influences=False, export_tangents=True,
        export_materials='EXPORT', export_image_format=image_format, export_image_quality=quality,
        export_rest_position_armature=True,
        export_def_bones=False, export_morph=False)
    log('  raw glb', path, '%d kB' % (os.path.getsize(path) // 1024))
    return path


def deliver(name, raw, export_objs, mesh_objs, tris, tex=1024):
    """Final GLB in assets/models/animals. Normal path: the shared tools/optimize-glb.mjs (WebP + meshopt).
    If that tool fails, fall back to a plain Blender export with WebP textures (no meshopt, no resample) so
    that the game still gets a loadable file; the returned report then says optimised=False and why."""
    rep = optimize_glb(raw, name, tex)
    if rep is not None:
        rep['optimised'] = True
        return rep
    dst = os.path.join(ASSETS, name + '.glb')
    os.makedirs(ASSETS, exist_ok=True)
    export_glb(dst, export_objs, image_format='WEBP', quality=85)
    lo, hi = bbox(mesh_objs)
    d = hi - lo
    log('FALLBACK: %s written by Blender (WebP textures, NOT meshopt-optimised) because optimize-glb.mjs failed' % dst)
    return dict(file=dst, ko=int(round(os.path.getsize(dst) / 1024)), triangles=int(tris),
                size=[round(d.x, 2), round(d.z, 2), round(d.y, 2)], optimised=False,
                optimiser_error=LAST_OPT_ERROR[0])


LAST_OPT_ERROR = ['']


def optimize_glb(raw, name, tex=1024):
    dst = os.path.join(ASSETS, name + '.glb')
    r = subprocess.run(['node', os.path.join(ROOT, 'tools', 'optimize-glb.mjs'), raw, dst, '--tex', str(tex)],
                       capture_output=True, text=True, cwd=os.path.join(ROOT, 'tools'))
    if r.returncode != 0:
        err = [l for l in r.stderr.strip().splitlines() if 'Error' in l]
        LAST_OPT_ERROR[0] = (err[-1] if err else r.stderr.strip()[-200:]).strip()
        log('optimize-glb.mjs failed:', LAST_OPT_ERROR[0])
        return None
    line = [l for l in r.stdout.strip().splitlines() if l.startswith('{')][-1]
    rep = json.loads(line)
    log('  optimised', json.dumps(rep))
    return rep


def write_spec(name, spec):
    p = os.path.join(ASSETS, name + '.json')
    with open(p, 'w') as f:
        json.dump(spec, f, indent=2)
    return p


def tri_count(ob):
    me = ob.data
    return sum(len(p.vertices) - 2 for p in me.polygons)


def build_animal(D):
    """Shared pipeline. D keys: name, species, build_mesh() -> (body, axes, groups), eye (dict hint, look,
    r, iris, pupil, embed, iris_r, pupil_r) or None, paint(g, eye_centres) -> (colour, roughness, height) or
    dict of variants, bones() -> list, skin(body, arm, axes, groups) -> (Skinner, W), cfg, clips() -> list of
    (name, fn, duration, loop, speed), head (centre, radius), anim_shots, extras(body, arm, sk, W) -> objects,
    spec (dict merged into the sheet), loc_bones, scale_bones, sheen, ao_dist, tex_out, nstrength."""
    name = D['name']
    reset_scene()
    res = 512 if FAST else D.get('tex', 1024)
    body, axes, groups = D['build_mesh']()
    log('%s mesh: %d verts, %d tris' % (name, len(body.data.vertices), tri_count(body)))
    lo, hi = bbox([body])
    log('bbox', [round(v, 3) for v in lo], [round(v, 3) for v in hi])
    eyes, eye_c = None, []
    E = D.get('eye')
    if E:
        eye_tex = make_eye_texture(os.path.join(CACHE, name + '_eye.png'), iris=E.get('iris', '#5b3413'),
                                   pupil=E.get('pupil', 'round'), iris_r=E.get('iris_r', 0.70), pupil_r=E.get('pupil_r', 0.34))
        eye_mat = make_simple_material('eye', (1, 1, 1), rough=0.06, coat=1.0, tex=eye_tex)
        eyes, eye_c = add_eyes(body, E['hint'], E['r'], E['look'], eye_mat, embed=E.get('embed', 0.5))
    hc, hr = D['head']
    if '--mesh' in ARGS:
        body.data.materials.append(make_simple_material('clay', (0.62, 0.55, 0.42), rough=0.7))
        model_previews(name, [body] + ([eyes] if eyes else []), Vector(hc), hr, tag='_clay', res=(800, 500), samples=16,
                       nviews=4, cols=2)
        return None
    # ---- textures ----
    pack_uvs(body, merge_overlap=D.get('merge_overlap', False))
    g = bake_gbuffer(body, res, groups, ao_samples=8 if FAST else 32, ao_dist=D.get('ao_dist', 0.2),
                     extra=D['bake_extra'](body) if D.get('bake_extra') else None)
    painted = D['paint'](g, eye_c)
    if not isinstance(painted, dict):
        painted = {'': painted}
    variants = {}
    paths = None
    for vn, (col, rough, height) in painted.items():
        if vn == '':
            paths = write_textures(name, g, col, rough, height, nstrength=D.get('nstrength', 1.4))
        else:
            variants[vn] = write_textures(name, g, col, None, None, suffix='_' + vn)
    mat = make_pbr_material(name + '_body', paths, sheen=D.get('sheen', 0.35), sheen_rough=D.get('sheen_rough', 0.45),
                            sheen_tint=D.get('sheen_tint', (1.0, 0.93, 0.78)))
    body.data.materials.clear()
    body.data.materials.append(mat)
    body.data.uv_layers.remove(body.data.uv_layers['flow'])
    log('textures done')
    # ---- rig ----
    arm = build_armature(name, D['bones']())
    sk, W = D['skin'](body, arm, axes, groups)
    objs = [body]
    if eyes:
        skin_rigid(eyes, D.get('eye_bone', 'head'))
    extra_objs = D['extras'](body, arm, sk, W) if D.get('extras') else []
    if eyes:
        activate(body)
        eyes.select_set(True)
        bpy.ops.object.join()
    for vn, vp in variants.items():
        # material variant: a tiny hidden triangle carries the alternative material inside the GLB
        vpaths = dict(paths)
        vpaths['base'] = vp['base']
        vmat = make_pbr_material(name + '_' + vn, vpaths, sheen=D.get('sheen', 0.35), sheen_rough=D.get('sheen_rough', 0.45),
                                 sheen_tint=D.get('sheen_tint', (1.0, 0.93, 0.78)))
        me = bpy.data.meshes.new('variant_' + vn)
        zc = float(hi.z) * 0.5
        me.from_pydata([(0, 0, zc), (.002, 0, zc), (0, 0, zc + .002)], [], [(0, 1, 2)])
        me.uv_layers.new(name='UVMap')
        vo = link(bpy.data.objects.new('variant_' + vn, me))
        me.materials.append(vmat)
        skin_rigid(vo, D.get('variant_bone', 'hips'))
        extra_objs.append(vo)
    objs += extra_objs
    for ob in objs:
        bind(ob, arm)
    nbones = len(arm.data.bones)
    tris = sum(tri_count(o) for o in objs)
    log('rig: %d bones, %d tris total' % (nbones, tris))
    # ---- clips ----
    P = Poser(arm)
    info = []
    for cname, fn, dur, loop, speed in D['clips']():
        act = bake_clip(arm, P, D['cfg'], cname, fn, dur, loop, loc_bones=D.get('loc_bones', QUAD_LOC),
                        scale_bones=D.get('scale_bones', ()))
        d = dict(name=cname, duration=round(act.frame_range[1] / 30.0, 4), loop=bool(loop))
        if speed is not None:
            d['speed'] = speed
        info.append(d)
    log('clips: %d' % len(info))
    if '--noprev' not in ARGS:
        if '--nomodel' not in ARGS:
            if D.get('preview_pose'):       # e.g. the duck: rest pose has spread wings, show it standing
                set_action(arm, bpy.data.actions[D['preview_pose']], 0)
            model_previews(name, objs, Vector(hc), hr, res=(800, 450), samples=20)
            set_action(arm, None)
        if '--noanim' not in ARGS:
            anim_previews(name, arm, objs, D['anim_shots'], res=(640, 400), samples=16)
    # ---- export ----
    push_nla(arm)
    arm['species'] = D.get('species', name)
    raw = export_glb(os.path.join(CACHE, name + '_raw.glb'), [arm] + objs)
    rep = deliver(name, raw, [arm] + objs, objs, tris, tex=D.get('tex_out', 1024))
    spec = dict(
        name=name, species=D.get('species', name), file=name + '.glb', units='metres', forward='+Z (glTF)', up='+Y',
        origin='ground, under the centre of the trunk',
        nodes=dict(armature=name, body_mesh=name + '_body', root_bone='root'),
        materials=[m.name for o in objs for m in o.data.materials],
        bones=[b.name for b in arm.data.bones], bone_count=nbones,
        textures=dict(resolution=min(res, D.get('tex_out', 1024)), maps=['baseColor', 'normal', 'occlusionRoughnessMetallic'],
                      sheen='KHR_materials_sheen'),
        animations=info, fps=30,
        notes=['all clips are in place (no root translation): the game moves the node; "speed" is the natural ground '
               'speed in m/s at playback rate 1'],
        budget=dict(triangles=rep['triangles'], kB=rep['ko'], bbox=rep['size'], optimised=rep['optimised']),
    )
    if not rep['optimised']:
        spec['budget']['note'] = ('NOT processed by tools/optimize-glb.mjs (it failed: %s). This file is a plain Blender '
                                  'export with WebP textures; re-run the optimiser on tools/.cache/animals/%s_raw.glb '
                                  'once it works.' % (rep.get('optimiser_error', ''), name))
    for k, v in D.get('spec', {}).items():
        if k == 'notes':
            spec['notes'] = spec['notes'] + v
        elif isinstance(v, dict) and isinstance(spec.get(k), dict):
            spec[k].update(v)
        else:
            spec[k] = v
    if variants:
        spec['variants'] = {vn: dict(material=name + '_' + vn, holder_node='variant_' + vn,
                                     note='hide the holder node; assign its material to the body mesh for this variant')
                            for vn in variants}
    write_spec(name, spec)
    log('done')
    return dict(raw=raw, rep=rep, tris=tris, bones=nbones, clips=info)
