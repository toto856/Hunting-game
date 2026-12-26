"""Wild Horizons - shared helpers for the big-game animals (red deer, roe deer, wild boar).

Used by build_deer.py, build_roe_deer.py and build_boar.py. Everything is rebuilt from scratch:

  cage (lofted cross-sections, quads only)  ->  Catmull-Clark x1  ->  analytic "sculpt" displacements
  ->  seams + unwrap + pack  ->  numpy texture synthesis (coat pattern, fur-flow strands, ORM with
  Cycles-baked AO)  ->  armature + analytic skin weights  ->  procedural clips (planted-foot IK gaits)
  ->  raw GLB.

Authoring convention: side view coordinates (f, z) with f = forward and z = up, in metres, plus the
lateral coordinate x (animal's left = +x). Blender coordinates are (x, -f, z): the animal faces -Y in
Blender, i.e. +Z in glTF.
"""
import bpy
import bmesh
import json
import math
import os
import sys
import time

import numpy as np
from mathutils import Matrix, Quaternion, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
CACHE = os.path.join(HERE, '..', '.cache', 'animals')
PREVIEWS = os.path.join(CACHE, 'previews')
ASSETS = os.path.join(ROOT, 'assets', 'models', 'animals')
for _d in (CACHE, PREVIEWS, ASSETS):
    os.makedirs(_d, exist_ok=True)

T0 = time.time()


def log(*a):
    print('[%6.1fs]' % (time.time() - T0), *a, flush=True)


# ----------------------------------------------------------------------------------------------
# small math helpers
# ----------------------------------------------------------------------------------------------
def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def sstep(e0, e1, x):
    return smoothstep((np.asarray(x, dtype=float) - e0) / (e1 - e0))


def lerp(a, b, t):
    return a + (b - a) * t


def catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


def bl(x, f, z):
    """authoring (x, f, z) -> Blender coordinates."""
    return (x, -f, z)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    sc.render.fps = 30
    return sc


# ----------------------------------------------------------------------------------------------
# stations (cross-sections) and cage
# ----------------------------------------------------------------------------------------------
def S(fa, za, fb, zb, w, sub=0, bias=0.5, pa=2.0, pb=2.0, x0=0.0, tag=None):
    """One cross-section given by two silhouette points of the side view: a (dorsal, or front for a leg)
    and b (ventral, or back for a leg); w = lateral half-width; bias = where the widest point sits between
    b (0) and a (1); pa / pb = super-ellipse exponents of the a and b halves; x0 = lateral centre;
    sub = number of interpolated rings inserted between this station and the next one."""
    return dict(a=(fa, za), b=(fb, zb), w=w, sub=sub, bias=bias, pa=pa, pb=pb, x0=x0, tag=tag)


def expand_stations(sts):
    """Insert the interpolated rings (Catmull-Rom on every parameter). Returns (rings, tags)."""
    keys = ['w', 'bias', 'pa', 'pb', 'x0']

    def vec(s):
        return np.array([s['a'][0], s['a'][1], s['b'][0], s['b'][1]] + [s[k] for k in keys], dtype=float)

    V = [vec(s) for s in sts]
    out, tags = [], {}
    n = len(sts)
    for i, s in enumerate(sts):
        if s.get('tag'):
            tags[s['tag']] = len(out)
        out.append(dict(a=s['a'], b=s['b'], **{k: s[k] for k in keys}))
        if i < n - 1 and s['sub'] > 0:
            p0, p1, p2, p3 = V[max(i - 1, 0)], V[i], V[i + 1], V[min(i + 2, n - 1)]
            for m in range(1, s['sub'] + 1):
                t = m / (s['sub'] + 1.0)
                v = catmull(p0, p1, p2, p3, t)
                lin = lerp(p1, p2, t)
                v[4:] = 0.5 * (v[4:] + lin[4:])  # damp overshoot on shape parameters
                v[4] = max(v[4], 1e-4)
                out.append(dict(a=(v[0], v[1]), b=(v[2], v[3]), **{k: float(v[4 + j]) for j, k in enumerate(keys)}))
    return out, tags


def station_ring(st, n, inflate=1.0):
    """n points of the cross-section in Blender coordinates. k = 0 at a, k = n/2 at b, +x side first."""
    a = np.array(st['a'], dtype=float)
    b = np.array(st['b'], dtype=float)
    c = b + (a - b) * st['bias']
    ra = np.linalg.norm(a - c) * inflate
    rb = np.linalg.norm(c - b) * inflate
    d = (a - b) / max(np.linalg.norm(a - b), 1e-9)
    w = st['w'] * inflate
    pts = []
    for k in range(n):
        th = 2 * math.pi * k / n
        cs, sn = math.cos(th), math.sin(th)
        if abs(cs) < 1e-9:
            cs = 0.0
        if abs(sn) < 1e-9:
            sn = 0.0
        p = st['pa'] if cs >= 0 else st['pb']
        v = (ra if cs >= 0 else rb) * math.copysign(abs(cs) ** (2.0 / p), cs)
        u = w * math.copysign(abs(sn) ** (2.0 / p), sn)
        f = c[0] + d[0] * v
        z = c[1] + d[1] * v
        pts.append(bl(st['x0'] + u, f, z))
    return pts


def station_center(st):
    a = np.array(st['a'], dtype=float)
    b = np.array(st['b'], dtype=float)
    return b + (a - b) * st['bias']


class Cage:
    """Quad cage made of tubes (rings of n vertices) joined by bridges. Vertex data that must survive the
    subdivision (skin weights, masks, fur-flow potential) is stored as vertex groups."""

    def __init__(self):
        self.verts = []
        self.faces = []      # tuple of vertex ids, or None when deleted
        self.fmat = []       # material slot per face
        self.dead = set()
        self.seams = set()
        self.grid = {}       # tube name -> list of rings (list of vertex ids)
        self.quad = {}       # (tube, j, k) -> face index
        self.cap = {}        # (tube, 'start'|'end') -> vertex id
        self.info = {}       # vertex id -> dict(tube=, j=, k=)
        self.groups = {}     # group name -> {vertex id: weight}

    def add_vert(self, p, **info):
        self.verts.append(tuple(float(c) for c in p))
        i = len(self.verts) - 1
        self.info[i] = info
        return i

    def add_face(self, ids, mat=0):
        self.faces.append(tuple(ids))
        self.fmat.append(mat)
        return len(self.faces) - 1

    def add_tube(self, name, rings, cap_start=None, cap_end=None, mat=0, mats=None):
        """rings: list of lists of 3D points (same count). cap_*: 3D point closing the end with a fan."""
        n = len(rings[0])
        g = []
        for j, r in enumerate(rings):
            g.append([self.add_vert(p, tube=name, j=j, k=k) for k, p in enumerate(r)])
        self.grid[name] = g
        for j in range(len(rings) - 1):
            m = mats[j] if mats else mat
            for k in range(n):
                k2 = (k + 1) % n
                self.quad[(name, j, k)] = self.add_face((g[j][k], g[j][k2], g[j + 1][k2], g[j + 1][k]), m)
        if cap_start is not None:
            c = self.add_vert(cap_start, tube=name, j=-1, k=-1)
            self.cap[(name, 'start')] = c
            for k in range(n):
                self.add_face((c, g[0][(k + 1) % n], g[0][k]), mats[0] if mats else mat)
        if cap_end is not None:
            c = self.add_vert(cap_end, tube=name, j=len(rings), k=-1)
            self.cap[(name, 'end')] = c
            for k in range(n):
                self.add_face((c, g[-1][k], g[-1][(k + 1) % n]), mats[-1] if mats else mat)
        return g

    def cut_hole(self, name, j, cols):
        """Remove the 2x2 quad patch centred on ring j / column cols[1]; returns the ordered boundary loop."""
        g = self.grid[name]
        k0, k1, k2 = cols
        for jj in (j - 1, j):
            for kk in (k0, k1):
                fi = self.quad[(name, jj, kk)]
                self.faces[fi] = None
        self.dead.add(g[j][k1])
        return [g[j - 1][k0], g[j - 1][k1], g[j - 1][k2], g[j][k2], g[j + 1][k2], g[j + 1][k1], g[j + 1][k0], g[j][k0]]

    def bridge(self, loop_a, loop_b, mat=0):
        """Quads between two loops with the same vertex count (best rotation / direction is searched)."""
        n = len(loop_a)
        A = np.array([self.verts[i] for i in loop_a])
        B = np.array([self.verts[i] for i in loop_b])
        best = None
        for rev in (False, True):
            Bb = B[::-1] if rev else B
            for r in range(n):
                d = np.sum((A - np.roll(Bb, -r, axis=0)) ** 2)
                if best is None or d < best[0]:
                    best = (d, rev, r)
        _, rev, r = best
        lb = list(loop_b[::-1]) if rev else list(loop_b)
        lb = lb[r:] + lb[:r]
        for i in range(n):
            i2 = (i + 1) % n
            self.add_face((loop_a[i], loop_a[i2], lb[i2], lb[i]), mat)
        return lb

    def seam_path(self, ids, closed=False):
        for i in range(len(ids) - 1):
            self.seams.add(frozenset((ids[i], ids[i + 1])))
        if closed:
            self.seams.add(frozenset((ids[-1], ids[0])))

    def set_w(self, group, vid, w):
        if w > 1e-5:
            self.groups.setdefault(group, {})[vid] = float(min(max(w, 0.0), 1.0))

    def get_w(self, group, vid):
        return self.groups.get(group, {}).get(vid, 0.0)

    def to_object(self, name, materials=()):
        """Build the Blender mesh (dead vertices removed), with vertex groups, seams and smooth shading."""
        remap, verts = {}, []
        for i, v in enumerate(self.verts):
            if i in self.dead:
                continue
            remap[i] = len(verts)
            verts.append(v)
        faces, fmat = [], []
        for f, m in zip(self.faces, self.fmat):
            if f is None:
                continue
            faces.append([remap[i] for i in f])
            fmat.append(m)
        me = bpy.data.meshes.new(name)
        me.from_pydata(verts, [], faces)
        me.update()
        for m in materials:
            me.materials.append(m)
        me.polygons.foreach_set('material_index', fmat)
        me.polygons.foreach_set('use_smooth', [True] * len(faces))
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        for gname, d in self.groups.items():
            vg = ob.vertex_groups.new(name=gname)
            for vid, w in d.items():
                if vid in remap:
                    vg.add([remap[vid]], w, 'REPLACE')
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.verts.ensure_lookup_table()
        seams = set(frozenset((remap[a], remap[b])) for a, b in (tuple(s) for s in self.seams) if a in remap and b in remap)
        for e in bm.edges:
            if frozenset((e.verts[0].index, e.verts[1].index)) in seams:
                e.seam = True
        bm.to_mesh(me)
        bm.free()
        me.update()
        return ob


def mirror_ring(r):
    """Mirror a ring across x = 0 keeping the same k -> side convention (k=2 stays the outer side)."""
    return [(-p[0], p[1], p[2]) for p in r]


def activate(ob):
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def subdivide(ob, levels=1):
    activate(ob)
    m = ob.modifiers.new('subd', 'SUBSURF')
    m.levels = levels
    m.render_levels = levels
    m.subdivision_type = 'CATMULL_CLARK'
    bpy.ops.object.modifier_apply(modifier=m.name)
    ob.data.polygons.foreach_set('use_smooth', [True] * len(ob.data.polygons))
    ob.data.update()


# ----------------------------------------------------------------------------------------------
# numpy access to meshes
# ----------------------------------------------------------------------------------------------
def get_P(ob):
    me = ob.data
    P = np.zeros(len(me.vertices) * 3)
    me.vertices.foreach_get('co', P)
    return P.reshape(-1, 3)


def set_P(ob, P):
    me = ob.data
    me.vertices.foreach_set('co', np.asarray(P, dtype=float).ravel())
    me.update()


def get_N(ob):
    me = ob.data
    N = np.zeros(len(me.vertices) * 3)
    me.vertices.foreach_get('normal', N)
    return N.reshape(-1, 3)


def get_group(ob, name):
    """Vertex-group weights as an array (0 where unassigned)."""
    me = ob.data
    out = np.zeros(len(me.vertices))
    if name not in ob.vertex_groups:
        return out
    gi = ob.vertex_groups[name].index
    for v in me.vertices:
        for g in v.groups:
            if g.group == gi:
                out[v.index] = g.weight
                break
    return out


def all_groups(ob):
    """dict name -> weight array for every vertex group (single pass)."""
    me = ob.data
    names = [g.name for g in ob.vertex_groups]
    W = np.zeros((len(names), len(me.vertices)))
    for v in me.vertices:
        for g in v.groups:
            W[g.group, v.index] = g.weight
    return {n: W[i] for i, n in enumerate(names)}


def set_group(ob, name, arr, eps=1e-4):
    if name in ob.vertex_groups:
        ob.vertex_groups.remove(ob.vertex_groups[name])
    vg = ob.vertex_groups.new(name=name)
    for i, w in enumerate(arr):
        if w > eps:
            vg.add([i], float(min(w, 1.0)), 'REPLACE')
    return vg


def remove_groups(ob, names):
    for n in names:
        if n in ob.vertex_groups:
            ob.vertex_groups.remove(ob.vertex_groups[n])


# ----------------------------------------------------------------------------------------------
# analytic "sculpt" tools working on the subdivided mesh (arrays in authoring coords x, f, z)
# ----------------------------------------------------------------------------------------------
class Sculpt:
    """Small analytic displacement toolbox. Positions are handled in authoring coordinates (x, f, z)."""

    def __init__(self, ob):
        self.ob = ob
        P = get_P(ob)
        self.P = np.stack([P[:, 0], -P[:, 1], P[:, 2]], axis=1)
        self.refresh_normals()

    def refresh_normals(self):
        self.commit()
        N = get_N(self.ob)
        self.N = np.stack([N[:, 0], -N[:, 1], N[:, 2]], axis=1)

    def commit(self):
        set_P(self.ob, np.stack([self.P[:, 0], -self.P[:, 1], self.P[:, 2]], axis=1))

    def falloff(self, c, r, mask=None):
        """Gaussian-like falloff around centre c with radii r (scalar or 3-vector)."""
        r = np.broadcast_to(np.asarray(r, dtype=float), (3,))
        d2 = np.sum(((self.P - np.asarray(c, dtype=float)) / r) ** 2, axis=1)
        w = np.exp(-d2)
        if mask is not None:
            w = w * mask
        return w

    def bump(self, c, r, amp, mask=None, direction=None, mirror=True):
        """Move along the normal (or a fixed direction) by amp * falloff. Mirrored across x when asked."""
        sides = [(1.0, c)] + ([(-1.0, (-c[0], c[1], c[2]))] if mirror and abs(c[0]) > 1e-6 else [])
        for sx, cc in sides:
            w = self.falloff(cc, r, mask)
            if direction is None:
                self.P += self.N * (amp * w)[:, None]
            else:
                d = np.array([direction[0] * sx, direction[1], direction[2]], dtype=float)
                self.P += d[None, :] * (amp * w)[:, None]

    def pull_to(self, c, r, target, strength, mask=None, mirror=True):
        """Attract vertices toward a point (used for tips)."""
        sides = [(c, target)] + ([((-c[0], c[1], c[2]), (-target[0], target[1], target[2]))] if mirror and abs(c[0]) > 1e-6 else [])
        for cc, tt in sides:
            w = self.falloff(cc, r, mask) * strength
            self.P += (np.asarray(tt, dtype=float)[None, :] - self.P) * w[:, None]


# ----------------------------------------------------------------------------------------------
# tubes along 3D paths (antlers, tusks) and small primitives
# ----------------------------------------------------------------------------------------------
def path_frames(pts):
    """Parallel-transport frames along a polyline. Returns tangents, normals, binormals."""
    pts = np.asarray(pts, dtype=float)
    n = len(pts)
    T = np.zeros_like(pts)
    for i in range(n):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, n - 1)]
        t = b - a
        T[i] = t / max(np.linalg.norm(t), 1e-9)
    up = np.array([0.0, 0.0, 1.0])
    if abs(np.dot(T[0], up)) > 0.9:
        up = np.array([1.0, 0.0, 0.0])
    Nn = np.zeros_like(pts)
    B = np.zeros_like(pts)
    nrm = np.cross(T[0], up)
    nrm /= np.linalg.norm(nrm)
    for i in range(n):
        nrm = nrm - T[i] * np.dot(nrm, T[i])
        nrm /= max(np.linalg.norm(nrm), 1e-9)
        Nn[i] = nrm
        B[i] = np.cross(T[i], nrm)
    return T, Nn, B


def spline_path(ctrl, n):
    """Catmull-Rom resampling of control points (list of 3D points) into n points."""
    ctrl = [np.asarray(c, dtype=float) for c in ctrl]
    m = len(ctrl)
    out = []
    for i in range(n):
        u = i / (n - 1.0) * (m - 1)
        k = min(int(u), m - 2)
        t = u - k
        out.append(catmull(ctrl[max(k - 1, 0)], ctrl[k], ctrl[k + 1], ctrl[min(k + 2, m - 1)], t))
    return np.array(out)


def sweep_tube(verts, faces, uvinfo, pts, radii, sides=6, flat=1.0, cap=True):
    """Append a tapered tube along pts (Blender coords) to verts / faces lists. radii per point.
    uvinfo collects (first vertex index, ring count, sides) for the UV layout."""
    pts = np.asarray(pts, dtype=float)
    T, Nn, B = path_frames(pts)
    base = len(verts)
    n = len(pts)
    for i in range(n):
        for k in range(sides):
            th = 2 * math.pi * k / sides
            p = pts[i] + radii[i] * (math.cos(th) * Nn[i] + math.sin(th) * flat * B[i])
            verts.append(tuple(p))
    for i in range(n - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            a = base + i * sides
            b = a + sides
            faces.append((a + k, a + k2, b + k2, b + k))
    if cap:
        tip = len(verts)
        verts.append(tuple(pts[-1] + T[-1] * radii[-1] * 1.5))
        a = base + (n - 1) * sides
        for k in range(sides):
            faces.append((a + k, a + (k + 1) % sides, tip))
    uvinfo.append(dict(base=base, rings=n, sides=sides, tip=cap))
    return base


def mesh_object(name, verts, faces, materials=(), smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    for m in materials:
        me.materials.append(m)
    me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()
    return ob


def uv_sphere(center, radius, segs=10, rings=6, squash=(1, 1, 1)):
    """Vertices / quad+tri faces of a small UV sphere (Blender coords)."""
    verts, faces = [], []
    cx, cy, cz = center
    verts.append((cx, cy, cz + radius * squash[2]))
    for j in range(1, rings):
        ph = math.pi * j / rings
        for k in range(segs):
            th = 2 * math.pi * k / segs
            verts.append((cx + radius * squash[0] * math.sin(ph) * math.cos(th), cy + radius * squash[1] * math.sin(ph) * math.sin(th), cz + radius * squash[2] * math.cos(ph)))
    verts.append((cx, cy, cz - radius * squash[2]))
    for k in range(segs):
        faces.append((0, 1 + k, 1 + (k + 1) % segs))
    for j in range(rings - 2):
        a = 1 + j * segs
        b = a + segs
        for k in range(segs):
            k2 = (k + 1) % segs
            faces.append((a + k, b + k, b + k2, a + k2))
    last = len(verts) - 1
    a = 1 + (rings - 2) * segs
    for k in range(segs):
        faces.append((last, a + (k + 1) % segs, a + k))
    return verts, faces


def join_objects(obs, name):
    activate(obs[0])
    for o in obs:
        o.select_set(True)
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    ob.data.name = name
    return ob


# ----------------------------------------------------------------------------------------------
# preview rendering (Cycles CPU)
# ----------------------------------------------------------------------------------------------
def clay_material(name='clay', color=(0.42, 0.33, 0.25)):
    m = bpy.data.materials.new(name)
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = 0.75
    return m


def setup_preview_scene(ground=True, samples=24, res=(960, 540)):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 3
    sc.cycles.diffuse_bounces = 2
    sc.cycles.use_adaptive_sampling = True
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 4
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.view_settings.view_transform = 'Standard'
    sc.render.film_transparent = False
    w = bpy.data.worlds.new('preview_world')
    sc.world = w
    bg = w.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (0.62, 0.70, 0.82, 1)
    bg.inputs['Strength'].default_value = 0.6
    sun = bpy.data.lights.new('sun', 'SUN')
    sun.energy = 3.6
    sun.angle = math.radians(4)
    so = bpy.data.objects.new('preview_sun', sun)
    sc.collection.objects.link(so)
    so.rotation_euler = (math.radians(52), math.radians(8), math.radians(-38))
    objs = [so]
    if ground:
        bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0))
        g = bpy.context.active_object
        g.name = 'preview_ground'
        gm = bpy.data.materials.new('preview_ground')
        gb = gm.node_tree.nodes.get('Principled BSDF')
        gb.inputs['Base Color'].default_value = (0.36, 0.40, 0.30, 1)
        gb.inputs['Roughness'].default_value = 0.95
        g.data.materials.append(gm)
        objs.append(g)
    cam = bpy.data.cameras.new('preview_cam')
    co = bpy.data.objects.new('preview_cam', cam)
    sc.collection.objects.link(co)
    sc.camera = co
    objs.append(co)
    return objs


def aim_camera(target, direction, dist=None, ortho=None, lens=70):
    """direction = vector from the target toward the camera (Blender coords)."""
    co = bpy.context.scene.camera
    cam = co.data
    d = Vector(direction).normalized()
    if ortho:
        cam.type = 'ORTHO'
        cam.ortho_scale = ortho
        dist = dist or 12.0
    else:
        cam.type = 'PERSP'
        cam.lens = lens
    co.location = Vector(target) + d * dist
    co.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    cam.clip_start = 0.05
    cam.clip_end = 200


def render_to(path):
    sc = bpy.context.scene
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def contact_sheet(paths, out, cols=2, labels=None):
    from PIL import Image, ImageDraw
    ims = [Image.open(p).convert('RGB') for p in paths]
    w, h = ims[0].size
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new('RGB', (w * cols, h * rows), (20, 20, 20))
    dr = ImageDraw.Draw(sheet)
    for i, im in enumerate(ims):
        x, y = (i % cols) * w, (i // cols) * h
        sheet.paste(im, (x, y))
        if labels:
            dr.text((x + 8, y + 6), labels[i], fill=(255, 255, 0))
    sheet.save(out)
    return out


STD_VIEWS = {
    # name: (direction toward the camera in authoring coords (x, f, z), ortho?)
    'side': ((1, 0, 0.0), True),
    'side_r': ((-1, 0, 0.0), True),
    'front34': ((0.75, 1.0, 0.28), False),
    'rear34': ((0.8, -1.0, 0.35), False),
    'low34': ((0.9, 1.0, 0.05), False),
    'top': ((0.0, 0.0, 1), True),
    'front': ((0, 1, 0.0), True),
    'rear': ((0, -1, 0.0), True),
}


def render_views(prefix, views, bmin, bmax, sheet=None, res=(960, 540), samples=24, cols=2, margin=1.1):
    """bmin / bmax: framed box in authoring coords (x, f, z). Returns the list of PNG paths."""
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.cycles.samples = samples
    aspect = res[0] / float(res[1])
    bmin = np.asarray(bmin, dtype=float)
    bmax = np.asarray(bmax, dtype=float)
    ctr = 0.5 * (bmin + bmax)
    ext = bmax - bmin
    paths = []
    tgt = bl(*ctr)
    co = sc.camera
    for v in views:
        d, ortho = STD_VIEWS[v]
        dd = bl(*d)
        if ortho:
            if v.startswith('side'):
                hw, hh = ext[1], ext[2]
            elif v == 'top':
                hw, hh = ext[1], ext[0]
            else:
                hw, hh = ext[0], ext[2]
            aim_camera(tgt, dd, ortho=max(hw, hh * aspect) * margin)
            if v == 'top':
                co.rotation_euler = (0.0, 0.0, math.pi / 2)
        else:
            r = 0.5 * float(np.linalg.norm(ext))
            vfov = 2 * math.atan(18.0 / 85.0 / aspect)
            aim_camera(tgt, dd, dist=margin * 0.86 * r / math.tan(vfov / 2), lens=85)
        p = os.path.join(PREVIEWS, '%s_%s.png' % (prefix, v))
        render_to(p)
        paths.append(p)
    if sheet:
        contact_sheet(paths, os.path.join(PREVIEWS, sheet), cols=cols, labels=views)
    return paths


# ----------------------------------------------------------------------------------------------
# generic quadruped cage: body tube (nose -> tail), four legs, two ears
# ----------------------------------------------------------------------------------------------
def ear_rings(ear, base, side):
    """Rings (8 points, Blender coords) of a cupped ear. ear: dict(axis, open, length, width, depth,
    thick, base_r, profile). base = centre of the hole on the head (authoring coords). side = +1 / -1."""
    A = np.array(ear['axis'], dtype=float)
    A[0] *= side
    A /= np.linalg.norm(A)
    O = np.array(ear['open'], dtype=float)
    O[0] *= side
    O = O - A * np.dot(O, A)
    O /= np.linalg.norm(O)
    Sd = np.cross(A, O) * side
    L, W, D, th = ear['length'], ear['width'] * 0.5, ear['depth'], ear['thick']
    prof = ear.get('profile', [(0.0, 0.55), (0.18, 0.85), (0.42, 1.0), (0.68, 0.80), (0.88, 0.42)])
    rings = []
    base = np.asarray(base, dtype=float) + A * ear.get('lift', 0.012)
    for t, wf in prof:
        w = W * wf
        d = D * wf
        blend = float(smoothstep(t / 0.3))
        c = base + A * (L * t) + O * (ear.get('lean', 0.0) * L * t * t)
        round_pts = [(-w, 0), (-0.707 * w, -0.707 * d), (0, -d), (0.707 * w, -0.707 * d), (w, 0), (0.707 * w, 0.707 * d), (0, d), (-0.707 * w, 0.707 * d)]
        if t == 0.0:
            rr = ear['base_r']
            round_pts = [(rr * math.sin(a), -rr * math.cos(a)) for a in [math.radians(x) for x in (-90, -45, 0, 45, 90, 135, 180, 225)]]
        di = max(d - th, 0.0)
        cres = [(-w, 0), (-0.707 * w, -0.707 * d), (0, -d), (0.707 * w, -0.707 * d), (w, 0), (0.6 * w, -0.62 * di), (0, -di), (-0.6 * w, -0.62 * di)]
        ring = []
        for (rs, ro), (cs_, co_) in zip(round_pts, cres):
            s_ = lerp(rs, cs_, blend)
            o_ = lerp(ro, co_, blend)
            p = c + Sd * s_ + O * o_
            ring.append(bl(p[0], p[1], p[2]))
        rings.append(ring)
    tip = base + A * L + O * (ear.get('lean', 0.0) * L)
    return rings, bl(*tip), A


def build_animal_cage(spec):
    """Builds the quad cage of a quadruped. Returns (cage, ctx) where ctx keeps the bookkeeping needed
    for weights / materials / sculpting."""
    cg = Cage()
    n = 16
    rings, tags = expand_stations(spec['body'])
    R = [station_ring(st, n, inflate=spec.get('inflate16', 1.02)) for st in rings]
    grid = cg.add_tube('body', R, cap_start=bl(0, *spec['nose_tip']), cap_end=bl(0, *spec['tail_tip']))
    J = len(rings)
    ctx = dict(rings=rings, tags=tags, legs={}, ears={}, J=J)
    cs, ce = cg.cap[('body', 'start')], cg.cap[('body', 'end')]
    cg.seam_path([cs] + [grid[j][8] for j in range(J)] + [ce])
    if 'headcut' in tags:
        cg.seam_path(grid[tags['headcut']], closed=True)
    # fur-flow potential and masks
    for j in range(J):
        for k in range(n):
            cg.set_w('flow', grid[j][k], 0.05 + 0.85 * j / (J - 1.0))
    cg.set_w('flow', cs, 0.045)
    cg.set_w('flow', ce, 0.905)
    if 'tail' in tags:
        for j in range(tags['tail'], J):
            for k in range(n):
                cg.set_w('m_tail', grid[j][k], 1.0)
        cg.set_w('m_tail', ce, 1.0)

    # legs
    for leg in ('front', 'hind'):
        lr, ltags = expand_stations(spec[leg + '_leg'])
        jc = ltags['coronet']
        for side in (1, -1):
            name = '%s_%s' % (leg, 'l' if side > 0 else 'r')
            LR = [station_ring(st, 8, inflate=spec.get('inflate8', 1.07)) for st in lr]
            if side < 0:
                LR = [mirror_ring(r) for r in LR]
            mats = [1 if j >= jc else 0 for j in range(len(LR) - 1)]
            c = station_center(lr[-1])
            cap = bl(side * lr[-1]['x0'], c[0], 0.0)
            g = cg.add_tube(name, LR, cap_end=cap, mats=mats)
            cols = spec.get('leg_cols', (5, 6, 7))
            if side < 0:
                cols = tuple(sorted(n - k for k in cols))
            jh = tags[leg]
            loop = cg.cut_hole('body', jh, cols)
            cg.bridge(loop, g[0])
            cg.seam_path(loop, closed=True)
            capid = cg.cap[(name, 'end')]
            cg.seam_path([g[j][6] for j in range(len(g))] + [capid])
            phi0 = 0.05 + 0.85 * jh / (J - 1.0)
            for j in range(len(g)):
                for k in range(8):
                    cg.set_w('flow', g[j][k], phi0 + 0.004 * (j + 1))
                    cg.set_w('m_leg', g[j][k], 1.0)
                    cg.set_w('legt', g[j][k], (j + 1.0) / (len(g) + 1.0))
                    if j >= jc:
                        cg.set_w('m_hoof', g[j][k], 1.0)
            cg.set_w('flow', capid, phi0 + 0.004 * (len(g) + 1))
            cg.set_w('m_leg', capid, 1.0)
            cg.set_w('legt', capid, 1.0)
            cg.set_w('m_hoof', capid, 1.0)
            ctx['legs'][name] = dict(grid=g, rings=lr, tags=ltags, side=side, hole=loop, cap=capid)

    # ears
    if 'ear' in spec:
        for side in (1, -1):
            name = 'ear_' + ('l' if side > 0 else 'r')
            cols = spec.get('ear_cols', (1, 2, 3))
            if side < 0:
                cols = tuple(sorted(n - k for k in cols))
            jh = tags['ear']
            loop = cg.cut_hole('body', jh, cols)
            ctr = np.mean([cg.verts[i] for i in loop], axis=0)
            base = (ctr[0], -ctr[1], ctr[2])
            er, tip, axis = ear_rings(spec['ear'], base, side)
            g = cg.add_tube(name, er, cap_end=tip)
            cg.bridge(loop, g[0])
            cg.seam_path(loop, closed=True)
            capid = cg.cap[(name, 'end')]
            cg.seam_path([g[j][0] for j in range(len(g))] + [capid])
            phi0 = 0.05 + 0.85 * jh / (J - 1.0)
            for j in range(len(g)):
                for k in range(8):
                    cg.set_w('flow', g[j][k], phi0 + 0.006 * (j + 1))
                    cg.set_w('m_ear', g[j][k], 1.0)
                    cg.set_w('eart', g[j][k], (j + 0.5) / (len(g) + 0.5))
                    if k in (5, 6, 7) and j >= 1:
                        cg.set_w('m_inear', g[j][k], 1.0)
            cg.set_w('flow', capid, phi0 + 0.006 * (len(g) + 1))
            cg.set_w('m_ear', capid, 1.0)
            cg.set_w('eart', capid, 1.0)
            ctx['ears'][name] = dict(grid=g, side=side, hole=loop, cap=capid, base=base, tip=(tip[0], -tip[1], tip[2]), axis=axis)
    return cg, ctx


# ----------------------------------------------------------------------------------------------
# armature + analytic skin weights
# ----------------------------------------------------------------------------------------------
def build_armature(name, bones):
    """bones: list of (name, head (x, f, z), tail (x, f, z), parent or None), parents first."""
    arm = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, arm)
    bpy.context.scene.collection.objects.link(ob)
    activate(ob)
    bpy.ops.object.mode_set(mode='EDIT')
    for bname, head, tail, parent in bones:
        eb = arm.edit_bones.new(bname)
        eb.head = bl(*head)
        eb.tail = bl(*tail)
        if parent:
            eb.parent = arm.edit_bones[parent]
            eb.use_connect = False
        d = (eb.tail - eb.head).normalized()
        eb.align_roll(Vector((0, 0, 1)) if abs(d.x) > 0.6 else Vector((1, 0, 0)))
    bpy.ops.object.mode_set(mode='OBJECT')
    arm.display_type = 'STICK'
    return ob


def _seg_dist(P, a, b):
    ab = b - a
    t = np.clip(np.dot(P - a, ab) / max(np.dot(ab, ab), 1e-12), 0.0, 1.0)
    return float(np.linalg.norm(P - (a + ab * t)))


def assign_skin(cg, ctx, bones, prm):
    """Analytic skin weights on the cage (they are interpolated by the subdivision afterwards).

    prm: chain (bone names nose -> tail), blend {joint bone: half-width in metres along the body},
    jaw (function (x, f, z) -> 0..1), leg {kind: dict(R, wmax, hole, blend=(h1, h2, h3), mix=[..], parent)},
    ear dict(base=..)"""
    B = {n: (np.array(h, dtype=float), np.array(t, dtype=float)) for n, h, t, p in bones}
    grid = cg.grid['body']
    rings = ctx['rings']
    J = len(rings)
    C = np.array([station_center(r) for r in rings])
    seg = np.linalg.norm(np.diff(C, axis=0), axis=1)
    s = np.concatenate([[0.0], np.cumsum(seg)])

    def proj(pt):
        best = (1e9, 0.0)
        for j in range(J - 1):
            a, b = C[j], C[j + 1]
            ab = b - a
            t = float(np.clip(np.dot(pt - a, ab) / max(np.dot(ab, ab), 1e-12), 0, 1))
            d = float(np.linalg.norm(pt - (a + ab * t)))
            if d < best[0]:
                best = (d, s[j] + t * seg[j])
        return best[1]

    chain = prm['chain']
    ih = chain.index('hips')
    jn, js, jh = [], [], []
    for i in range(len(chain) - 1):
        jb = chain[i] if i < ih else chain[i + 1]
        jn.append(jb)
        js.append(proj(B[jb][0][1:]))
        jh.append(prm['blend'].get(jb, 0.08))

    def chain_w(sv):
        t = [float(smoothstep((sv - js[i] + jh[i]) / (2 * jh[i]))) for i in range(len(js))]
        w = []
        for i in range(len(chain)):
            a = t[i - 1] if i > 0 else 1.0
            b = (1.0 - t[i]) if i < len(js) else 1.0
            w.append(a * b)
        tot = sum(w)
        return [x / tot for x in w]

    body_w = {}
    for j in range(J):
        w = chain_w(s[j])
        for k in range(16):
            body_w[grid[j][k]] = dict(zip(chain, w))
    body_w[cg.cap[('body', 'start')]] = dict(zip(chain, chain_w(-0.01)))
    body_w[cg.cap[('body', 'end')]] = dict(zip(chain, chain_w(s[-1] + 0.01)))

    # jaw
    jawfn = prm.get('jaw')
    if jawfn:
        for vid, w in body_w.items():
            hw = w.get('head', 0.0)
            if hw > 1e-4:
                x, y, z = cg.verts[vid]
                wj = float(jawfn(x, -y, z)) * hw
                if wj > 0:
                    w['jaw'] = wj
                    w['head'] = hw - wj

    # legs: influence of the upper bones on the trunk, then the leg tubes themselves
    holes = {}
    for name, L in ctx['legs'].items():
        for v in L['hole']:
            holes[v] = name
    for vid, w in body_w.items():
        if vid in cg.dead:
            continue
        x, y, z = cg.verts[vid]
        p = np.array([x, -y, z])
        add = {}
        for name, L in ctx['legs'].items():
            kind, sd = name.split('_')
            lp = prm['leg'][kind]
            ub = '%s_upper_%s' % (kind, sd)
            d = _seg_dist(p, B[ub][0], B[ub][1])
            wl = lp['wmax'] * float(smoothstep(1.0 - d / lp['R']))
            if holes.get(vid) == name:
                wl = max(wl, lp['hole'])
            if wl > 1e-4:
                add[ub] = wl
        tot = sum(add.values())
        if tot > 0:
            if tot > 0.9:
                add = {k: v * 0.9 / tot for k, v in add.items()}
                tot = 0.9
            for k in list(w.keys()):
                w[k] *= (1.0 - tot)
            w.update(add)
    for vid, w in body_w.items():
        for b, x in w.items():
            cg.set_w(b, vid, x)

    for name, L in ctx['legs'].items():
        kind, sd = name.split('_')
        lp = prm['leg'][kind]
        names = ['%s_%s_%s' % (kind, part, sd) for part in ('upper', 'lower', 'cannon', 'hoof')]
        jz = [B[names[1]][0][2], B[names[2]][0][2], B[names[3]][0][2]]
        hb = lp['blend']
        g = L['grid']
        for j in range(len(g) + 1):
            if j < len(g):
                zc = station_center(L['rings'][j])[1]
                vids = g[j]
            else:
                zc = 0.0
                vids = [L['cap']]
            t = [float(smoothstep((jz[i] - zc + hb[i]) / (2 * hb[i]))) for i in range(3)]
            w = [1 - t[0], t[0] * (1 - t[1]), t[1] * (1 - t[2]), t[2]]
            tot = sum(w)
            w = [x / tot for x in w]
            mix = lp['mix'][j] if j < len(lp['mix']) else 0.0
            for v in vids:
                for b, x in zip(names, w):
                    cg.set_w(b, v, x * (1 - mix))
                if mix > 0:
                    cg.set_w(lp['parent'], v, mix)

    for name, E in ctx['ears'].items():
        g = E['grid']
        mixes = prm.get('ear_mix', [0.45, 0.1])
        for j in range(len(g) + 1):
            vids = g[j] if j < len(g) else [E['cap']]
            mix = mixes[j] if j < len(mixes) else 0.0
            for v in vids:
                cg.set_w(name, v, 1 - mix)
                if mix > 0:
                    cg.set_w('head', v, mix)
        for v in E['hole']:
            hw = cg.get_w('head', v)
            cg.set_w(name, v, 0.2)
            cg.set_w('head', v, max(hw - 0.2, 0.0))


def finalize_weights(ob, bone_names, limit=4):
    """Keep the `limit` strongest deform influences per vertex, normalise. Returns (deform, others) dicts."""
    G = all_groups(ob)
    bn = [b for b in bone_names if b in G]
    W = np.stack([G[b] for b in bn], axis=0)           # (nb, nv)
    if W.shape[0] > limit:
        idx = np.argsort(-W, axis=0)[limit:]
        np.put_along_axis(W, idx, 0.0, axis=0)
    W[W < 0.004] = 0.0
    tot = W.sum(axis=0)
    bad = tot < 1e-6
    W /= np.where(bad, 1.0, tot)[None, :]
    others = {k: v for k, v in G.items() if k not in bn}
    for g in list(ob.vertex_groups):
        ob.vertex_groups.remove(g)
    for i, b in enumerate(bn):
        vg = ob.vertex_groups.new(name=b)
        nz = np.nonzero(W[i] > 0)[0]
        for vi in nz:
            vg.add([int(vi)], float(W[i, vi]), 'REPLACE')
    return {b: W[i] for i, b in enumerate(bn)}, others, int(bad.sum())


def bind(ob, arm):
    ob.parent = arm
    m = ob.modifiers.new('armature', 'ARMATURE')
    m.object = arm
    return m


def rigid_bind(ob, arm, bone):
    """Skin a whole object to a single bone (weight 1)."""
    vg = ob.vertex_groups.new(name=bone)
    vg.add(list(range(len(ob.data.vertices))), 1.0, 'REPLACE')
    bind(ob, arm)


# ----------------------------------------------------------------------------------------------
# pose mathematics (pure FK on rest matrices) + sagittal leg IK
# ----------------------------------------------------------------------------------------------
def pitch(a):
    """Rotation about the lateral axis: positive = nose up (a down-pointing segment swings forward)."""
    return Matrix.Rotation(-a, 3, 'X')


def yaw(a):
    """Rotation about the vertical axis: positive = turn to the animal's left."""
    return Matrix.Rotation(-a, 3, 'Z')


def roll(a):
    """Rotation about the forward axis: positive = left side down."""
    return Matrix.Rotation(-a, 3, 'Y')


def pyr(p=0.0, y=0.0, r=0.0):
    return yaw(y) @ pitch(p) @ roll(r)


class Rig:
    def __init__(self, arm_ob):
        self.ob = arm_ob
        bones = arm_ob.data.bones
        self.names = [b.name for b in bones]
        self.parent = {b.name: (b.parent.name if b.parent else None) for b in bones}
        self.rest = {b.name: b.matrix_local.copy() for b in bones}
        self.rrot = {n: m.to_3x3() for n, m in self.rest.items()}
        self.local = {}
        for n in self.names:
            p = self.parent[n]
            self.local[n] = (self.rest[p].inverted() @ self.rest[n]) if p else self.rest[n].copy()
        self.head = {b.name: np.array([b.head_local.x, -b.head_local.y, b.head_local.z]) for b in bones}
        self.tail = {b.name: np.array([b.tail_local.x, -b.tail_local.y, b.tail_local.z]) for b in bones}
        self.legs = {}
        for kind in ('front', 'hind'):
            for sd in ('l', 'r'):
                nm = ['%s_%s_%s' % (kind, part, sd) for part in ('upper', 'lower', 'cannon', 'hoof')]
                if nm[0] not in self.rest:
                    continue
                L, psi = [], []
                for b in nm:
                    v = self.tail[b] - self.head[b]
                    L.append(math.hypot(v[1], v[2]))
                    psi.append(math.atan2(v[1], -v[2]))
                self.legs['%s_%s' % (kind, sd)] = dict(names=nm, L=L, psi=psi, toe=self.tail[nm[3]].copy(), hip=self.head[nm[0]].copy(),
                                                       kind=kind, side=1 if sd == 'l' else -1)


class Pose:
    """rot: rotation relative to the posed parent, expressed in rest armature axes (3x3).
    abs: absolute armature-space rotation applied to the rest orientation (3x3).
    off: armature-axes translation of the bone (applied in the posed parent frame)."""

    def __init__(self):
        self.rot, self.abs, self.off = {}, {}, {}

    def r(self, bone, p=0.0, y=0.0, r=0.0):
        m = pyr(p, y, r)
        self.rot[bone] = (self.rot[bone] @ m) if bone in self.rot else m
        return self

    def o(self, bone, x=0.0, f=0.0, z=0.0):
        v = Vector((x, -f, z))
        self.off[bone] = (self.off[bone] + v) if bone in self.off else v
        return self


def fk(rig, pose):
    """Returns (world matrices, local basis {bone: (loc Vector, quat Quaternion)})."""
    W, Bs = {}, {}
    for n in rig.names:
        p = rig.parent[n]
        PL = (W[p] @ rig.local[n]) if p else rig.local[n].copy()
        PLr = PL.to_3x3()
        if n in pose.abs:
            R = PLr.inverted() @ (pose.abs[n] @ rig.rrot[n])
        elif n in pose.rot:
            R = rig.rrot[n].inverted() @ pose.rot[n] @ rig.rrot[n]
        else:
            R = Matrix.Identity(3)
        t = PLr.inverted() @ pose.off[n] if n in pose.off else Vector((0, 0, 0))
        Bm = Matrix.Translation(t) @ R.to_4x4()
        W[n] = PL @ Bm
        Bs[n] = (t.copy(), R.to_quaternion())
    return W, Bs


def _dir(psi):
    return np.array([math.sin(psi), -math.cos(psi)])   # (f, z) of a segment at angle psi from straight down


def solve_leg(rig, pose, W, leg, toe, alpha=0.0, gamma=0.0, scap=None, stats=None):
    """Planted-foot IK in the (leaned) sagittal plane. toe = target (x, f, z) of the hoof tip;
    alpha = heel-up rotation of the hoof; gamma = flexion of the carpus / hock; scap = dict(k, pivot (df, dz), max)
    virtual shoulder blade for the front legs (slides the upper bone). Writes pose.abs / pose.off."""
    G = rig.legs[leg]
    nm, L, psi0 = G['names'], G['L'], G['psi']
    par = rig.parent[nm[0]]
    Hm = (W[par] @ rig.local[nm[0]]).translation
    H = np.array([Hm.x, -Hm.y, Hm.z])
    toe = np.asarray(toe, dtype=float)
    xoff = G['toe'][0] - G['hip'][0]
    front = G['kind'] == 'front'
    off = np.zeros(3)
    if scap and front:
        pv = H + np.array([0.0, scap['pivot'][0], scap['pivot'][1]])
        la = math.atan2(toe[1] - pv[1], pv[2] - toe[2])
        sg = max(-scap['max'], min(scap['max'], scap['k'] * la + scap.get('bias', 0.0)))
        sv = H - pv
        c, s_ = math.cos(sg), math.sin(sg)
        # rotate the shoulder joint about the pivot (positive sg = lower end forward)
        nf = sv[1] * c - sv[2] * s_
        nz = sv[1] * s_ + sv[2] * c
        off = np.array([0.0, nf - sv[1], nz - sv[2]])
        H = H + off
    dx = toe[0] - (H[0] + xoff)
    D = H[2] - toe[2]
    lam = math.atan2(dx, max(D, 1e-4))
    depth = math.hypot(D, dx)
    # in-plane coordinates: (f, z') with z' downward distance measured along the leaned plane
    psi4 = psi0[3] - alpha
    K = np.array([toe[1] - H[1], -depth]) - L[3] * _dir(psi4)       # fetlock relative to H
    sflex = -1.0 if front else 1.0
    rho = (psi0[2] - psi0[1]) + sflex * gamma
    e = L[1] * _dir(0.0) + L[2] * _dir(rho)
    Le = float(np.linalg.norm(e))
    eoff = math.atan2(e[0], -e[1])
    d = float(np.linalg.norm(K))
    dmax = (L[0] + Le) * 0.992
    dmin = abs(L[0] - Le) * 1.05 + 1e-3
    over = max(d - dmax, 0.0)
    if stats is not None:
        stats['over'] = max(stats.get('over', 0.0), over)
    d = min(max(d, dmin), dmax)
    psid = math.atan2(K[0], -K[1])
    A = math.acos(max(-1.0, min(1.0, (L[0] ** 2 + d * d - Le * Le) / (2 * L[0] * d))))
    bend = -1.0 if front else 1.0
    psi1 = psid + bend * A
    E = L[0] * _dir(psi1)
    Kc = d * _dir(psid)
    ev = Kc - E
    psie = math.atan2(ev[0], -ev[1])
    psi2 = psie - eoff
    psi3 = psi2 + rho
    lean = Matrix.Rotation(-lam, 3, 'Y')
    for b, ps, p0 in zip(nm, (psi1, psi2, psi3, psi4), psi0):
        pose.abs[b] = lean @ pitch(ps - p0)
    if front and scap:
        pose.off[nm[0]] = Vector((off[0], -off[1], off[2]))
    return dict(psi=(psi1, psi2, psi3, psi4), over=over)


def apply_pose(rig, Bs):
    """Write an evaluated pose on the armature (for previews)."""
    for n, (t, q) in Bs.items():
        pb = rig.ob.pose.bones[n]
        pb.rotation_mode = 'QUATERNION'
        pb.location = t
        pb.rotation_quaternion = q
    bpy.context.view_layer.update()


def blend_poses(A, B, t):
    out = {}
    for n in A:
        ta, qa = A[n]
        tb, qb = B[n]
        out[n] = (ta.lerp(tb, t), qa.slerp(qb, t))
    return out


# ----------------------------------------------------------------------------------------------
# UV unwrap (seams from the cage) and packing
# ----------------------------------------------------------------------------------------------
def unwrap_and_pack(ob, scale_fn=None, margin=0.004, region=(0.0, 0.0, 1.0, 1.0), skip_mat=None):
    """Unwrap along the marked seams, equalise texel density, apply per-island scale factors
    (scale_fn(face indices) -> factor), pack, then fit the result into region (u0, v0, u1, v1).
    Faces using material slot skip_mat (eyes) are left out and get a constant UV."""
    activate(ob)
    me = ob.data
    if not me.uv_layers:
        me.uv_layers.new(name='UVMap')
    skip = np.array([p.material_index == skip_mat for p in me.polygons]) if skip_mat is not None else np.zeros(len(me.polygons), dtype=bool)
    me.polygons.foreach_set('hide', skip)
    me.update()
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    try:
        bpy.ops.uv.unwrap(method='MINIMUM_STRETCH', margin=margin)
    except Exception:
        bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=margin)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode='OBJECT')
    if scale_fn:
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        uvl = bm.loops.layers.uv.active
        seen = set()
        for f0 in bm.faces:
            if f0.index in seen or skip[f0.index]:
                continue
            isl, stack = [], [f0]
            seen.add(f0.index)
            while stack:
                f = stack.pop()
                isl.append(f)
                for e in f.edges:
                    if e.seam:
                        continue
                    for g in e.link_faces:
                        if g.index not in seen:
                            seen.add(g.index)
                            stack.append(g)
            k = scale_fn([f.index for f in isl])
            if abs(k - 1.0) > 1e-3:
                uvs = [l[uvl] for f in isl for l in f.loops]
                c = Vector((sum(u.uv.x for u in uvs) / len(uvs), sum(u.uv.y for u in uvs) / len(uvs)))
                for u in uvs:
                    u.uv = c + (u.uv - c) * k
        bm.to_mesh(me)
        bm.free()
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, rotate_method='ANY', shape_method='CONCAVE', margin_method='FRACTION', margin=margin, scale=True)
    bpy.ops.object.mode_set(mode='OBJECT')
    uv = np.zeros(len(me.loops) * 2)
    me.uv_layers.active.data.foreach_get('uv', uv)
    uv = uv.reshape(-1, 2)
    lskip = np.zeros(len(me.loops), dtype=bool)
    for p in me.polygons:
        if skip[p.index]:
            lskip[list(p.loop_indices)] = True
    lo, hi = uv[~lskip].min(0), uv[~lskip].max(0)
    u0, v0, u1, v1 = region
    k = min((u1 - u0) / (hi[0] - lo[0]), (v1 - v0) / (hi[1] - lo[1]))
    uv = (uv - lo) * k + np.array([u0, v1 - (hi[1] - lo[1]) * k])
    uv[lskip] = (0.002, 0.002)
    me.uv_layers.active.data.foreach_set('uv', uv.ravel())
    me.polygons.foreach_set('hide', np.zeros(len(me.polygons), dtype=bool))
    me.update()
    return k


class TubeSet:
    """Antlers / tusks: tapered tubes along 3D paths with strip UVs packed in rows inside a UV region."""

    def __init__(self):
        self.tubes = []

    def add(self, pts, radii, sides=6, group=0):
        self.tubes.append(dict(pts=np.asarray(pts, dtype=float), radii=list(radii), sides=sides, group=group))

    def mirrored(self):
        for t in list(self.tubes):
            p = t['pts'].copy()
            p[:, 0] *= -1
            self.tubes.append(dict(pts=p, radii=list(t['radii']), sides=t['sides'], group=t['group']))

    def build(self, name, materials, region, rows=4, pad=0.004):
        verts, faces, info = [], [], []
        for t in self.tubes:
            sweep_tube(verts, faces, info, t['pts'], t['radii'], sides=t['sides'])
        ob = mesh_object(name, verts, faces, materials)
        me = ob.data
        # strip layout
        lens = [float(np.sum(np.linalg.norm(np.diff(t['pts'], axis=0), axis=1))) for t in self.tubes]
        u0, v0, u1, v1 = region
        rowh = (v1 - v0) / rows
        total = sum(lens)
        scale = (u1 - u0 - pad * (len(lens) + rows)) * rows / total
        while True:
            place, ru, row, ok = [], u0, 0, True
            for i in np.argsort(lens)[::-1]:
                w = lens[i] * scale
                if ru + w > u1:
                    row += 1
                    ru = u0
                if row >= rows:
                    ok = False
                    break
                place.append((i, ru, v0 + row * rowh))
                ru += w + pad
            if ok:
                break
            scale *= 0.94
        rect = {i: (a, b, lens[i] * scale) for i, a, b in place}
        uvl = me.uv_layers.new(name='UVMap')
        vinfo = {}
        for ti, (t, inf) in enumerate(zip(self.tubes, info)):
            seg = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(t['pts'], axis=0), axis=1))])
            seg = seg / max(seg[-1], 1e-9)
            for i in range(inf['rings']):
                for k in range(inf['sides']):
                    vinfo[inf['base'] + i * inf['sides'] + k] = (ti, seg[i], k)
            if inf['tip']:
                vinfo[inf['base'] + inf['rings'] * inf['sides']] = (ti, 1.0, -1)
        for poly in me.polygons:
            vs = list(poly.vertices)
            ks = [vinfo[v][2] for v in vs]
            sides = self.tubes[vinfo[vs[0]][0]]['sides']
            wrap = (0 in ks) and (sides - 1 in ks)
            kk = [k for k in ks if k >= 0]
            for li, v in zip(poly.loop_indices, vs):
                ti, s_, k = vinfo[v]
                a, b, w = rect[ti]
                if k < 0:
                    kf = (np.mean([sides if (wrap and x == 0) else x for x in kk])) / sides
                else:
                    kf = (sides if (wrap and k == 0) else k) / sides
                uvl.data[li].uv = (a + s_ * w, b + (0.06 + 0.88 * kf) * (rowh - pad))
        # per-vertex flow potential along the tubes (base -> tip) and group id
        fl = ob.vertex_groups.new(name='flow')
        for v, (ti, s_, k) in vinfo.items():
            fl.add([v], 0.1 + 0.8 * s_, 'REPLACE')
        return ob, vinfo


# ----------------------------------------------------------------------------------------------
# texture atlas: numpy rasteriser, fur-flow LIC, padding
# ----------------------------------------------------------------------------------------------
def vnoise3(P, freq, seed=0):
    """Trilinear value noise in [0, 1] at points P (..., 3)."""
    X = P * freq
    I = np.floor(X).astype(np.int64)
    F = X - I
    F = F * F * (3 - 2 * F)

    def h(i, j, k):
        n = (i * 73856093) ^ (j * 19349663) ^ (k * 83492791) ^ (seed * 2654435761)
        n = (n ^ (n >> 13)) * 1274126177
        n = n ^ (n >> 16)
        return (n & 0xFFFF) / 65535.0

    i, j, k = I[..., 0], I[..., 1], I[..., 2]
    fx, fy, fz = F[..., 0], F[..., 1], F[..., 2]
    c000, c100 = h(i, j, k), h(i + 1, j, k)
    c010, c110 = h(i, j + 1, k), h(i + 1, j + 1, k)
    c001, c101 = h(i, j, k + 1), h(i + 1, j, k + 1)
    c011, c111 = h(i, j + 1, k + 1), h(i + 1, j + 1, k + 1)
    x00 = c000 + (c100 - c000) * fx
    x10 = c010 + (c110 - c010) * fx
    x01 = c001 + (c101 - c001) * fx
    x11 = c011 + (c111 - c011) * fx
    y0 = x00 + (x10 - x00) * fy
    y1 = x01 + (x11 - x01) * fy
    return y0 + (y1 - y0) * fz


def fbm3(P, freq, octaves=4, seed=0):
    out = np.zeros(P.shape[:-1])
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        out += amp * vnoise3(P, freq * (2 ** o), seed + o * 17)
        tot += amp
        amp *= 0.5
    return out / tot


class Atlas:
    def __init__(self, size=1024):
        self.size = size
        self.V, self.Nn, self.tri, self.uv = [], [], [], []
        self.attr = {}
        self.nv = 0

    def add_object(self, ob, attrs):
        """attrs: dict name -> per-vertex array. Positions / normals are taken in object (rest) space."""
        me = ob.data
        me.calc_loop_triangles()
        P, N = get_P(ob), get_N(ob)
        n = len(P)
        for k in set(list(self.attr.keys()) + list(attrs.keys())):
            old = self.attr.get(k, np.zeros(self.nv))
            new = np.asarray(attrs[k], dtype=float) if k in attrs else np.zeros(n)
            self.attr[k] = np.concatenate([old, new])
        uvd = np.zeros(len(me.loops) * 2)
        me.uv_layers.active.data.foreach_get('uv', uvd)
        uvd = uvd.reshape(-1, 2)
        T = np.zeros(len(me.loop_triangles) * 3, dtype=np.int32)
        me.loop_triangles.foreach_get('vertices', T)
        Lp = np.zeros(len(me.loop_triangles) * 3, dtype=np.int32)
        me.loop_triangles.foreach_get('loops', Lp)
        self.tri.append(T.reshape(-1, 3) + self.nv)
        self.uv.append(uvd[Lp].reshape(-1, 3, 2))
        self.V.append(np.stack([P[:, 0], -P[:, 1], P[:, 2]], axis=1))
        self.Nn.append(np.stack([N[:, 0], -N[:, 1], N[:, 2]], axis=1))
        self.nv += n

    def rasterize(self, down=None):
        """Fills per-texel fields. down: per-vertex weight of the 'gravity' component of the fur flow."""
        S = self.size
        V = np.concatenate(self.V)
        Nn = np.concatenate(self.Nn)
        tri = np.concatenate(self.tri)
        uv = np.concatenate(self.uv) * S
        nt = len(tri)
        # per-vertex fur flow = surface gradient of the flow potential (+ gravity)
        phi = self.attr['flow']
        p0, p1, p2 = V[tri[:, 0]], V[tri[:, 1]], V[tri[:, 2]]
        e1, e2 = p1 - p0, p2 - p0
        nrm = np.cross(e1, e2)
        n2 = np.maximum(np.sum(nrm * nrm, axis=1), 1e-18)
        g = ((phi[tri[:, 1]] - phi[tri[:, 0]])[:, None] * np.cross(e2, nrm) + (phi[tri[:, 2]] - phi[tri[:, 0]])[:, None] * np.cross(nrm, e1)) / n2[:, None]
        gl = np.linalg.norm(g, axis=1)
        g = g / np.maximum(gl, 1e-9)[:, None] * np.sqrt(n2)[:, None]       # area weighted unit gradient
        F = np.zeros_like(V)
        for c in range(3):
            np.add.at(F, tri[:, c], g)
        F /= np.maximum(np.linalg.norm(F, axis=1), 1e-9)[:, None]
        if down is not None:
            dn = np.array([0.0, 0.0, -1.0])[None, :] - Nn * (-Nn[:, 2])[:, None]
            F = F + dn * np.asarray(down)[:, None]
            F /= np.maximum(np.linalg.norm(F, axis=1), 1e-9)[:, None]
        self.flow3 = F
        # uv-space flow per corner (pixels per metre)
        G11, G12, G22 = np.sum(e1 * e1, 1), np.sum(e1 * e2, 1), np.sum(e2 * e2, 1)
        det = np.maximum(G11 * G22 - G12 * G12, 1e-18)
        d1, d2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
        cfl = np.zeros((nt, 3, 2))
        for c in range(3):
            t = F[tri[:, c]]
            b1, b2 = np.sum(t * e1, 1), np.sum(t * e2, 1)
            a = (G22 * b1 - G12 * b2) / det
            b = (G11 * b2 - G12 * b1) / det
            cfl[:, c] = a[:, None] * d1 + b[:, None] * d2
        tid = -np.ones((S, S), dtype=np.int32)
        bary = np.zeros((S, S, 3), dtype=np.float32)
        for t in range(nt):
            (x0, y0), (x1, y1), (x2, y2) = uv[t]
            den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
            if abs(den) < 1e-9:
                continue
            ax, bx = max(int(math.floor(min(x0, x1, x2) - 1)), 0), min(int(math.ceil(max(x0, x1, x2) + 1)), S - 1)
            ay, by = max(int(math.floor(min(y0, y1, y2) - 1)), 0), min(int(math.ceil(max(y0, y1, y2) + 1)), S - 1)
            if bx < ax or by < ay:
                continue
            gx, gy = np.meshgrid(np.arange(ax, bx + 1) + 0.5, np.arange(ay, by + 1) + 0.5)
            w0 = ((y1 - y2) * (gx - x2) + (x2 - x1) * (gy - y2)) / den
            w1 = ((y2 - y0) * (gx - x2) + (x0 - x2) * (gy - y2)) / den
            w2 = 1.0 - w0 - w1
            ad = abs(den)
            t0 = 0.75 * math.hypot(x2 - x1, y2 - y1) / ad
            t1 = 0.75 * math.hypot(x0 - x2, y0 - y2) / ad
            t2 = 0.75 * math.hypot(x1 - x0, y1 - y0) / ad
            strict = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            loose = (w0 >= -t0) & (w1 >= -t1) & (w2 >= -t2)
            sub = tid[ay:by + 1, ax:bx + 1]
            m = strict | (loose & (sub < 0))
            if not m.any():
                continue
            sub[m] = t
            bs = bary[ay:by + 1, ax:bx + 1]
            bs[m, 0], bs[m, 1], bs[m, 2] = w0[m], w1[m], w2[m]
        self.mask = tid >= 0
        tt = np.where(self.mask, tid, 0)
        b = np.clip(bary, 0, 1)
        b /= np.maximum(b.sum(axis=2, keepdims=True), 1e-9)
        tv = tri[tt]                                        # (S, S, 3)

        def interp(A):
            A = np.asarray(A)
            if A.ndim == 1:
                return np.sum(A[tv] * b, axis=2)
            return np.sum(A[tv] * b[..., None], axis=2)

        self.P = interp(V)
        N = interp(Nn)
        self.N = N / np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)
        self.F = {k: interp(v) for k, v in self.attr.items()}
        self.flow = np.sum(cfl[tt] * b[..., None], axis=2) * self.mask[..., None]   # px per metre
        self.tid = tid
        return self

    def lic(self, noise, length_px, scale=None):
        """Line integral convolution of a noise image along the fur flow: strands of ~2*length_px texels
        (unit-pixel steps; scale = optional per-texel factor <= 1 shortening the strands locally)."""
        S = self.size
        fl = self.flow
        mag = np.linalg.norm(fl, axis=2, keepdims=True)
        dirn = (fl / np.maximum(mag, 1e-6)).astype(np.float32)
        if scale is not None:
            dirn = dirn * np.asarray(scale, dtype=np.float32)[..., None]
        yy, xx = np.meshgrid(np.arange(S, dtype=np.float32), np.arange(S, dtype=np.float32), indexing='ij')
        acc = noise.astype(np.float32).copy()
        steps = int(length_px)
        for sgn in (1.0, -1.0):
            px, py = xx.copy(), yy.copy()
            for i in range(steps):
                ix = np.clip(np.rint(px), 0, S - 1).astype(np.int32)
                iy = np.clip(np.rint(py), 0, S - 1).astype(np.int32)
                f = dirn[iy, ix]
                px += sgn * f[..., 0]
                py += sgn * f[..., 1]
                ix = np.clip(np.rint(px), 0, S - 1).astype(np.int32)
                iy = np.clip(np.rint(py), 0, S - 1).astype(np.int32)
                acc += noise[iy, ix]
        return acc / (2 * steps + 1)

    def dilate(self, img, iters=12):
        """Edge padding: fill empty texels from their filled neighbours."""
        img = img.copy()
        m = self.mask.copy()
        for _ in range(iters):
            if m.all():
                break
            acc = np.zeros_like(img)
            cnt = np.zeros(m.shape, dtype=np.float32)
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                sm = np.roll(np.roll(m, dy, 0), dx, 1)
                si = np.roll(np.roll(img, dy, 0), dx, 1)
                if img.ndim == 3:
                    acc += si * sm[..., None]
                else:
                    acc += si * sm
                cnt += sm
            new = (~m) & (cnt > 0)
            if img.ndim == 3:
                img[new] = acc[new] / cnt[new][:, None]
            else:
                img[new] = acc[new] / cnt[new]
            m = m | new
        return img


def norm01(a, mask=None, lo=2, hi=98):
    v = a[mask] if mask is not None else a
    p0, p1 = np.percentile(v, lo), np.percentile(v, hi)
    return np.clip((a - p0) / max(p1 - p0, 1e-9), 0, 1)


def height_to_normal(h, strength):
    """Tangent-space normal map (OpenGL convention, +v up) from a height field indexed [v, u]."""
    du = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
    dv = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
    st = strength if np.ndim(strength) == 0 else np.asarray(strength)
    nx, ny = -du * st, -dv * st
    nz = np.ones_like(h)
    l = np.sqrt(nx * nx + ny * ny + nz * nz)
    return np.stack([nx / l, ny / l, nz / l], axis=2)


def save_png(path, arr):
    """arr indexed [v, u] (v = 0 at the bottom), values 0..1, 1 or 3 channels."""
    from PIL import Image
    a = np.clip(np.asarray(arr), 0, 1)[::-1]
    a8 = (a * 255.0 + 0.5).astype(np.uint8)
    Image.fromarray(a8).save(path)
    return path


def blur(a, r):
    """Cheap separable box blur (r pixels), wraps around."""
    if r <= 0:
        return a
    out = a.astype(np.float32).copy()
    for ax in (0, 1):
        acc = np.zeros_like(out)
        for d in range(-r, r + 1):
            acc += np.roll(out, d, ax)
        out = acc / (2 * r + 1)
    return out


def bake_ao(objs, size, samples=24, margin=8, distance=0.6):
    """Cycles AO bake of the given objects (shared atlas) -> array [v, u] in 0..1."""
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    img = bpy.data.images.new('ao_bake', size, size, alpha=False, float_buffer=True)
    img.colorspace_settings.name = 'Non-Color'
    img.generated_color = (1, 1, 1, 1)
    mat = bpy.data.materials.new('ao_bake_mat')
    nt = mat.node_tree
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = img
    nt.nodes.active = tex
    saved = []
    for ob in objs:
        saved.append([s.material for s in ob.material_slots])
        for s in ob.material_slots:
            s.material = mat
    try:
        sc.world.light_settings.distance = distance
    except Exception:
        pass
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.bake(type='AO', margin=margin, use_clear=False)
    px = np.zeros(size * size * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    ao = px.reshape(size, size, 4)[..., 0].copy()
    for ob, mats in zip(objs, saved):
        for s, m in zip(ob.material_slots, mats):
            s.material = m
    bpy.data.materials.remove(mat)
    bpy.data.images.remove(img)
    return ao


# ----------------------------------------------------------------------------------------------
# final materials (glTF friendly) 
# ----------------------------------------------------------------------------------------------
def gltf_output_group():
    name = 'glTF Material Output'
    if name in bpy.data.node_groups:
        return bpy.data.node_groups[name]
    ng = bpy.data.node_groups.new(name, 'ShaderNodeTree')
    ng.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    ng.nodes.new('NodeGroupInput')
    return ng


def load_image(path, srgb):
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
    return img


def pbr_material(name, base, normal, orm, sheen=0.0, sheen_tint=(1, 1, 1), sheen_rough=0.5, normal_strength=1.0):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = nt.nodes.get('Principled BSDF')
    tb = nt.nodes.new('ShaderNodeTexImage')
    tb.image = base
    nt.links.new(tb.outputs['Color'], b.inputs['Base Color'])
    tn = nt.nodes.new('ShaderNodeTexImage')
    tn.image = normal
    nm = nt.nodes.new('ShaderNodeNormalMap')
    nm.inputs['Strength'].default_value = normal_strength
    nt.links.new(tn.outputs['Color'], nm.inputs['Color'])
    nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    to = nt.nodes.new('ShaderNodeTexImage')
    to.image = orm
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(to.outputs['Color'], sep.inputs['Color'])
    nt.links.new(sep.outputs['Green'], b.inputs['Roughness'])
    nt.links.new(sep.outputs['Blue'], b.inputs['Metallic'])
    grp = nt.nodes.new('ShaderNodeGroup')
    grp.node_tree = gltf_output_group()
    nt.links.new(sep.outputs['Red'], grp.inputs['Occlusion'])
    if sheen > 0:
        # glTF only carries the sheen colour: the weight is folded into the tint so that the export matches the render
        b.inputs['Sheen Weight'].default_value = 1.0
        b.inputs['Sheen Roughness'].default_value = sheen_rough
        b.inputs['Sheen Tint'].default_value = (sheen_tint[0] * sheen, sheen_tint[1] * sheen, sheen_tint[2] * sheen, 1)
    return m


def eye_material(name='eye'):
    m = bpy.data.materials.new(name)
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (0.010, 0.007, 0.005, 1)
    b.inputs['Roughness'].default_value = 0.16
    b.inputs['Specular IOR Level'].default_value = 0.45
    return m


# ----------------------------------------------------------------------------------------------
# procedural clips
# ----------------------------------------------------------------------------------------------
def ramp(t, a, b):
    return float(smoothstep((t - a) / (b - a)))


def pulse(t, t0, w):
    return math.exp(-((t - t0) / w) ** 2)


def wave(ph, cycles=1.0, shift=0.0):
    return math.sin(2 * math.pi * (cycles * ph - shift))


class Animator:
    """Builds the clips of one animal. ap = species parameters (see the build scripts)."""

    def __init__(self, rig, ob, extras, ap):
        self.rig, self.ob, self.extras, self.ap = rig, ob, list(extras), ap
        P = get_P(ob)
        G = all_groups(ob)
        fr = np.zeros(len(P), dtype=bool)
        hd = np.zeros(len(P), dtype=bool)
        for n, w in G.items():
            if n.startswith('front_') or n in ('chest', 'spine_3', 'neck_1'):
                fr |= w > 0.5
            if n in ('head', 'jaw', 'neck_2') or n.startswith('ear_'):
                hd |= w > 0.5
        self.sets = dict(front=np.nonzero(fr & ~hd)[0], hind=np.nonzero(~fr & ~hd)[0], head=np.nonzero(hd)[0])
        self.nose_local = rig.rest['head'].inverted() @ Vector(bl(*ap['nose']))
        self.stats = {}

    # ---- helpers -----------------------------------------------------------------------------
    def plant(self, pose, offs=None, stats=None, alpha=None, gamma=None):
        """Solve the four legs with the hoof tips planted at their rest positions (+ offsets)."""
        rig = self.rig
        W, _ = fk(rig, pose)
        for leg, G in rig.legs.items():
            o = np.asarray((offs or {}).get(leg, (0, 0, 0)), dtype=float)
            solve_leg(rig, pose, W, leg, G['toe'] + o, alpha=(alpha or {}).get(leg, 0.0), gamma=(gamma or {}).get(leg, 0.0),
                      scap=self.ap.get('scap'), stats=stats)
        return fk(rig, pose)[1]

    def leg_fk(self, pose, leg, psis, k=1.0, lean=0.0):
        """Relative FK for a folded leg: psis = sagittal angles of the 4 segments in the body frame.
        k blends from the rest angles (0) to psis (1); lean = abduction of the whole leg (rad)."""
        G = self.rig.legs[leg]
        prev = 0.0
        for i, (b, p0) in enumerate(zip(G['names'], G['psi'])):
            d = (psis[i] - p0) * k
            m = pitch(d - prev)
            if i == 0 and lean:
                m = roll(-lean * G['side'] * k) @ m
            pose.rot[b] = m
            prev = d
        return pose

    def mesh_z(self, B):
        """Evaluated (skinned) vertex positions of the body for an evaluated pose."""
        apply_pose(self.rig, B)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = self.ob.evaluated_get(dg)
        co = np.zeros(len(ev.data.vertices) * 3)
        ev.data.vertices.foreach_get('co', co)
        co = co.reshape(-1, 3)
        ex = []
        for e in self.extras:
            me = e.evaluated_get(dg).data
            c = np.zeros(len(me.vertices) * 3)
            me.vertices.foreach_get('co', c)
            ex.append(c.reshape(-1, 3))
        return co, ex

    def nose(self, W):
        p = W['head'] @ self.nose_local
        return np.array([p.x, -p.y, p.z])

    def grounded(self, build, hz=0.0, hp=0.0, iters=4, with_head=False):
        """Two-point grounding: adjusts the hips height / pitch so that the lowest points of the front
        and hind halves both touch z = 0. build(hz, hp) -> Pose. Returns (B, hz, hp)."""
        B = None
        for it in range(iters):
            B = fk(self.rig, build(hz, hp))[1]
            co, ex = self.mesh_z(B)
            zf_i = self.sets['front'][np.argmin(co[self.sets['front'], 2])]
            zh_i = self.sets['hind'][np.argmin(co[self.sets['hind'], 2])]
            zf, zh = co[zf_i, 2], co[zh_i, 2]
            Lb = max(-(co[zf_i, 1] - co[zh_i, 1]), 0.35)
            if it % 2 == 0:
                hp += -(zf - zh) / Lb * 0.9
            else:
                hz += -min(zf, zh)
        B = fk(self.rig, build(hz, hp))[1]
        co, ex = self.mesh_z(B)
        hz += -min(co[self.sets['front'], 2].min(), co[self.sets['hind'], 2].min())
        return fk(self.rig, build(hz, hp))[1], hz, hp

    # ---- locomotion --------------------------------------------------------------------------
    def gait(self, g):
        rig, ap = self.rig, self.ap
        N = int(round(g['T'] * 30))
        T = g['T'] = N / 30.0
        frames, st = [], {}
        for i in range(N + 1):
            ph = (i / float(N)) % 1.0
            pose = Pose()
            g['body'](pose, ph, g)
            W, _ = fk(rig, pose)
            for leg, G in rig.legs.items():
                kind = G['kind']
                duty = g['duty'][kind]
                A = g['v'] * T * duty
                phi = (ph - g['td'][leg]) % 1.0
                f0 = g['f0'][kind]
                to = g.get('toe_off', 0.55)
                if phi < duty and not g.get('swim'):
                    u = phi / duty
                    df, dz = f0 + A * (0.5 - u), 0.0
                    al = to * float(smoothstep((u - 0.70) / 0.30))
                    ga = g.get('stance_flex', {}).get(kind, 0.0) * math.sin(math.pi * u)
                elif g.get('swim'):
                    u = phi
                    df = f0 + 0.5 * A * math.cos(2 * math.pi * u)
                    dz = g['lift'][kind] * (0.5 - 0.5 * math.sin(2 * math.pi * u)) + g.get('raise', 0.25)
                    al = 0.5 + 0.4 * math.sin(2 * math.pi * u)
                    ga = g['flex'][kind] * (0.5 - 0.5 * math.sin(2 * math.pi * u))
                else:
                    u = (phi - duty) / (1.0 - duty)
                    m = -A * min((1.0 - duty) / duty, g.get('retract', 0.9))
                    u2, u3 = u * u, u * u * u
                    df = f0 + (2 * u3 - 3 * u2 + 1) * (-A / 2) + (u3 - 2 * u2 + u) * m + (-2 * u3 + 3 * u2) * (A / 2) + (u3 - u2) * m
                    dz = g['lift'][kind] * math.sin(math.pi * u ** 0.9) ** 1.2
                    pk = g.get('swing_toe', 0.9)
                    if u < 0.3:
                        al = to + (pk - to) * float(smoothstep(u / 0.3))
                    else:
                        al = pk * (1.0 - float(smoothstep((u - 0.3) / 0.6))) - 0.12 * pulse(u, 0.9, 0.08)
                    ga = g['flex'][kind] * math.sin(math.pi * u ** 0.8)
                toe = G['toe'] + np.array([g.get('dx', {}).get(kind, 0.0) * G['side'], df, dz])
                solve_leg(rig, pose, W, leg, toe, alpha=al, gamma=ga, scap=ap.get('scap'), stats=st)
            frames.append(fk(rig, pose)[1])
        self.stats[g.get('name', 'gait')] = st.get('over', 0.0)
        return frames

    # ---- standing clips ----------------------------------------------------------------------
    def clip(self, T, fn, planted=True, offs=None):
        """Generic clip: fn(pose, t, ph) fills a Pose; the feet stay planted by IK when asked."""
        N = int(round(T * 30))
        frames, st = [], {}
        for i in range(N + 1):
            pose = Pose()
            r = fn(pose, i / 30.0, i / float(N))
            if planted:
                frames.append(self.plant(pose, offs=r if isinstance(r, dict) else offs, stats=st))
            else:
                frames.append(fk(self.rig, pose)[1])
        return frames, st.get('over', 0.0)

    def reach_down(self, base, target_z, lo=0.0, hi=1.6):
        """Finds d so that the muzzle reaches target_z with base(d) -> Pose (bisection)."""
        for _ in range(22):
            mid = 0.5 * (lo + hi)
            W, _ = fk(self.rig, base(mid))
            if self.nose(W)[2] > target_z:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)


def hold(frames, n):
    return frames + [frames[-1]] * n


def write_actions(rig, clips, fps=30):
    """clips: dict name -> list of evaluated poses. One Blender action per clip (slotted), keys on every
    frame, each action stashed on its own NLA track so that the glTF exporter writes all of them."""
    arm = rig.ob
    bpy.context.scene.render.fps = fps
    ad = arm.animation_data_create()
    names = [n for n in rig.names if n != 'root']
    loc_bones = set()
    for frames in clips.values():
        for B in frames:
            for n in names:
                if B[n][0].length > 1e-6:
                    loc_bones.add(n)
    for n in names:
        arm.pose.bones[n].rotation_mode = 'QUATERNION'
    actions = {}
    for cname, frames in clips.items():
        act = bpy.data.actions.new(cname)
        slot = act.slots.new(id_type='OBJECT', name=arm.name)
        layer = act.layers.new('Layer')
        strip = layer.strips.new(type='KEYFRAME')
        cb = strip.channelbag(slot, ensure=True)
        nf = len(frames)
        t = np.arange(nf, dtype=float)
        for n in names:
            Q = np.array([[B[n][1].w, B[n][1].x, B[n][1].y, B[n][1].z] for B in frames])
            for i in range(1, nf):
                if np.dot(Q[i], Q[i - 1]) < 0:
                    Q[i] = -Q[i]
            path = 'pose.bones["%s"].rotation_quaternion' % n
            for c in range(4):
                fc = cb.fcurves.new(path, index=c, group_name=n)
                fc.keyframe_points.add(nf)
                fc.keyframe_points.foreach_set('co', np.stack([t, Q[:, c]], axis=1).ravel())
                fc.keyframe_points.foreach_set('interpolation', [1] * nf)   # LINEAR
                fc.update()
            if n in loc_bones:
                Lc = np.array([[B[n][0].x, B[n][0].y, B[n][0].z] for B in frames])
                path = 'pose.bones["%s"].location' % n
                for c in range(3):
                    fc = cb.fcurves.new(path, index=c, group_name=n)
                    fc.keyframe_points.add(nf)
                    fc.keyframe_points.foreach_set('co', np.stack([t, Lc[:, c]], axis=1).ravel())
                    fc.keyframe_points.foreach_set('interpolation', [1] * nf)
                    fc.update()
        act.use_fake_user = True
        act.frame_range = (0, nf - 1)
        tr = ad.nla_tracks.new()
        tr.name = cname
        st = tr.strips.new(cname, 0, act)
        try:
            st.action_slot = slot
        except Exception:
            pass
        tr.mute = True
        actions[cname] = act
    ad.action = None
    for n in rig.names:
        pb = arm.pose.bones[n]
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
    return actions


def export_glb(path, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(
        filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=True,
        export_extras=True, export_animations=True, export_animation_mode='ACTIONS', export_force_sampling=True,
        export_frame_step=1, export_skins=True, export_def_bones=False, export_tangents=False,
        export_materials='EXPORT', export_image_format='AUTO', export_draco_mesh_compression_enable=False,
        export_anim_slide_to_zero=True, export_optimize_animation_size=True, export_all_influences=False,
        export_cameras=False, export_lights=False)
    return path


# ----------------------------------------------------------------------------------------------
# the standard clip set (parameters in an.ap; all amplitudes in metres / radians)
# ----------------------------------------------------------------------------------------------
TD_WALK = dict(hind_l=0.0, front_l=0.25, hind_r=0.5, front_r=0.75)        # lateral sequence
TD_TROT = dict(hind_l=0.0, front_r=0.0, hind_r=0.5, front_l=0.5)          # diagonal pairs
TD_GALLOP = dict(hind_l=0.0, hind_r=0.09, front_r=0.42, front_l=0.52)     # rotary gallop


def body_walk(pose, ph, g):
    w = 2 * math.pi * ph
    pose.o('hips', z=g['drop'] + g['bob'] * math.cos(2 * w - g.get('bob_ph', 0.6)))
    yh = -g['yaw'] * math.cos(w)
    rh = g['roll'] * math.sin(w + 0.5)
    pose.r('hips', y=yh, r=rh)
    pose.r('spine_1', y=-yh * 0.5, r=-rh * 0.5)
    pose.r('spine_2', y=-yh * 0.5, r=-rh * 0.5)
    yc = -g['yaw'] * 0.8 * math.cos(w - 2 * math.pi * g['td']['front_l'])
    pose.r('chest', y=yc)
    nod = g['nod'] * math.cos(2 * w - g.get('nod_ph', 1.2))
    nk = g.get('neck', 0.0)
    pose.r('neck_1', p=nod + nk, y=-yc * 0.6)
    pose.r('neck_2', p=-nod * 0.3)
    pose.r('head', p=-nod * 0.6 - nk * 0.8, y=-yc * 0.4)
    pose.r('tail_1', r=g.get('tail', 0.10) * math.sin(w))
    pose.r('tail_2', r=g.get('tail', 0.10) * math.sin(w - 0.8))
    e = g.get('ears', 0.0)
    for s in 'lr':
        pose.r('ear_' + s, p=e + 0.04 * math.sin(2 * w))


def body_gallop(pose, ph, g):
    def c(p0):
        return math.cos(2 * math.pi * (ph - p0))
    a = g['spine'] * (0.72 * c(g['flex_ph']) + 0.28)
    pit = g['pitch'] * c(g['pitch_ph'])
    pose.o('hips', z=g['drop'] + g['bob'] * c(g['bob_ph']))
    pose.r('hips', p=pit + a * 0.9)
    pose.r('spine_1', p=-a * 0.6)
    pose.r('spine_2', p=-a * 0.6)
    pose.r('spine_3', p=-a * 0.45)
    pose.r('chest', p=-a * 0.15)
    ch = pit - a * 0.9
    nk = g.get('neck', 0.0)
    pose.r('neck_1', p=-ch * 0.65 + nk)
    pose.r('neck_2', p=-ch * 0.2)
    pose.r('head', p=-ch * 0.15 - nk * 0.8)
    pose.r('tail_1', p=g.get('tail', -0.3) + 0.15 * c(g['flex_ph'] + 0.2))
    pose.r('tail_2', p=0.2 * c(g['flex_ph'] + 0.35))
    for s in 'lr':
        pose.r('ear_' + s, p=g.get('ears', 0.5) + 0.06 * c(0.3))


def standard_clips(an):
    rig, ap = an.rig, an.ap
    sz = ap.get('size', 1.0)
    clips, meta = {}, {}
    hipR = rig.rrot['hips'].inverted()

    def add(name, frames, loop, **kw):
        clips[name] = frames
        meta[name] = dict(duration=round((len(frames) - 1) / 30.0, 3), loop=loop, **kw)

    def shift_z(B, dz):
        t, q = B['hips']
        B['hips'] = (t + hipR @ Vector((0, 0, dz)), q)

    def minz(B, sets=('front', 'hind', 'head')):
        co, _ = an.mesh_z(B)
        return [co[an.sets[s], 2].min() for s in sets]

    # ---- locomotion ----
    for name in ('walk', 'trot', 'run', 'swim'):
        if name not in ap:
            continue
        g = dict(ap[name])
        g['name'] = name
        g.setdefault('body', body_gallop if name == 'run' else body_walk)
        g.setdefault('td', TD_GALLOP if name == 'run' else (TD_WALK if name == 'walk' else TD_TROT))
        frames = an.gait(g)
        stride = g['v'] * g['T']
        add(name, frames, True, speed=round(g['v'], 2), stride=round(stride, 2), cycles_per_s=round(1.0 / g['T'], 3))
        log('%s: over-reach %.3f m' % (name, an.stats.get(name, 0.0)))

    # ---- idle ----
    I = ap.get('idle', {})

    def idle(pose, t, ph):
        w = 2 * math.pi * ph
        br, sh = math.sin(2 * w), math.sin(w)
        pose.o('hips', x=0.012 * sz * sh, z=-0.003 * sz * (1 - math.cos(w)))
        pose.r('hips', r=0.012 * sh)
        pose.r('spine_2', p=0.007 * br)
        pose.r('spine_3', p=-0.014 * br)
        pose.r('chest', p=0.007 * br)
        look = I.get('look', 0.12) * math.sin(w - 0.6)
        pose.r('neck_1', y=look * 0.4, p=0.025 * math.sin(w + 1.0))
        pose.r('neck_2', y=look * 0.3)
        pose.r('head', y=look * 0.5, p=0.02 * math.sin(w + 2.0))
        e1 = pulse(t, 1.10, 0.07) - 0.6 * pulse(t, 1.27, 0.07)
        e2 = pulse(t, 2.70, 0.07) - 0.6 * pulse(t, 2.86, 0.07)
        pose.r('ear_l', y=0.55 * e1, p=-0.25 * e1 + 0.05 * sh)
        pose.r('ear_r', y=-0.55 * e2, p=-0.25 * e2 - 0.05 * sh)
        tl = pulse(t, 3.15, 0.07) - pulse(t, 3.32, 0.07)
        pose.r('tail_1', r=I.get('tail', 0.5) * tl)
        pose.r('tail_2', r=I.get('tail', 0.5) * 0.8 * tl)

    fr, _ = an.clip(4.0, idle)
    add('idle', fr, True)

    # ---- eat / drink ----
    Gz = ap['graze']

    def graze(d, nod=0.0, yh=0.0, jaw=0.0):
        pose = Pose()
        pose.r('hips', p=-Gz['hips'] * d)
        pose.o('hips', z=-Gz.get('drop', 0.0) * d)
        pose.r('spine_3', p=-Gz['spine'] * d)
        pose.r('chest', p=-Gz['chest'] * d)
        pose.r('neck_1', p=-Gz['n1'] * d + nod, y=yh * 0.5)
        pose.r('neck_2', p=-Gz['n2'] * d, y=yh * 0.3)
        pose.r('head', p=Gz['head'] * d - nod * 0.5, y=yh * 0.3)
        pose.r('jaw', p=-jaw)
        return pose

    dg = an.reach_down(graze, Gz['target'], hi=Gz.get('hi', 2.6))
    Wn, _ = fk(rig, graze(dg))
    log('graze d=%.2f muzzle z=%.3f' % (dg, an.nose(Wn)[2]))

    def eat(pose, t, ph):
        w = 2 * math.pi * ph
        chew = max(0.0, math.sin(4 * w)) ** 2
        p = graze(dg * (1 - 0.035 * (0.5 - 0.5 * math.cos(2 * w))), nod=0.05 * math.sin(3 * w) * Gz.get('tug', 1.0),
                  yh=0.22 * math.sin(w), jaw=Gz.get('jaw', 0.10) * chew)
        pose.rot.update(p.rot)
        pose.off.update(p.off)
        fl = pulse(t, 1.9, 0.07) - 0.6 * pulse(t, 2.06, 0.07)
        pose.r('ear_l', y=0.5 * fl, p=0.1)
        pose.r('ear_r', p=0.1 + 0.2 * pulse(t, 0.7, 0.08))
        pose.r('tail_1', r=0.35 * math.sin(2 * w) * I.get('tail', 0.5) * 2)
        pose.r('tail_2', r=0.35 * math.sin(2 * w - 0.9) * I.get('tail', 0.5) * 2)

    fr, _ = an.clip(3.0, eat)
    add('eat', fr, True)

    def drink(pose, t, ph):
        k = ramp(t, 0.0, 1.0) * (1.0 - ramp(t, 3.3, 4.2))
        lap = max(0.0, math.sin(2 * math.pi * 2.2 * t)) * (k > 0.97)
        p = graze(dg * 0.97 * k, jaw=0.06 * lap, nod=0.015 * lap)
        pose.rot.update(p.rot)
        pose.off.update(p.off)

    fr, _ = an.clip(4.2, drink)
    add('drink', fr, False)

    # ---- alert ----
    Al = ap.get('alert', {})

    def alert(pose, t, ph):
        e = ramp(t, 0.0, 0.20) + 0.14 * pulse(t, 0.24, 0.07)
        pose.o('hips', f=-0.02 * sz * e, z=-0.012 * sz * e)
        pose.r('neck_1', p=Al.get('n1', 0.16) * e)
        pose.r('neck_2', p=Al.get('n2', 0.10) * e)
        pose.r('head', p=Al.get('head', 0.12) * e, y=Al.get('yaw', 0.0) * e)
        tw = pulse(t, 0.95, 0.06)
        pose.r('ear_l', p=-Al.get('ears', 0.35) * e, y=-0.25 * e + 0.25 * tw)
        pose.r('ear_r', p=-Al.get('ears', 0.35) * e, y=0.25 * e)
        pose.r('tail_1', p=-Al.get('tail', 0.5) * e)
        pose.r('tail_2', p=-Al.get('tail', 0.5) * 0.6 * e)

    fr, _ = an.clip(1.5, alert)
    add('alert', fr, False)

    # ---- shake ----
    def shake(pose, t, ph):
        env = math.sin(math.pi * min(1.0, t / 1.3)) ** 0.8
        def s(lag):
            return 0.24 * env * math.sin(2 * math.pi * 6.5 * (t - lag))
        pose.r('neck_1', p=-0.18 * env, r=s(0.03) * 0.7)
        pose.r('neck_2', r=s(0.0) * 0.6)
        pose.r('head', r=s(-0.02) * 0.9, p=0.08 * env)
        pose.r('chest', r=s(0.05) * 0.45)
        pose.r('spine_3', r=s(0.07) * 0.3)
        pose.r('spine_2', r=s(0.09) * 0.3)
        pose.r('spine_1', r=s(0.11) * 0.25)
        pose.r('hips', r=s(0.13) * 0.15)
        pose.r('tail_1', r=s(0.16) * 1.5)
        pose.r('ear_l', r=s(-0.04) * 1.2)
        pose.r('ear_r', r=s(-0.04) * 1.2)

    fr, _ = an.clip(1.6, shake)
    add('shake', fr, False)

    # ---- lying ----
    L = ap['lie']
    hind = [b for leg, G in rig.legs.items() if G['kind'] == 'hind' for b in G['names']]
    state = dict(hz=L.get('hz0', -0.6 * sz), hp=L.get('hp0', 0.0))

    def lie_B(kf, kh, hz, hp, ex=None):
        def mk(ik):
            pose = Pose()
            pose.o('hips', z=hz)
            pose.r('hips', p=hp)
            kk = max(kf, kh)
            pose.r('neck_1', p=-hp * 0.6 + L['neck'][0] * kk)
            pose.r('neck_2', p=-hp * 0.2 + L['neck'][1] * kk)
            pose.r('head', p=-hp * 0.2 + L['neck'][2] * kk)
            pose.r('tail_1', p=L.get('tail', 0.0) * kh)
            if ex:
                ex(pose)
            for leg, G in rig.legs.items():
                if G['kind'] == 'front':
                    an.leg_fk(pose, leg, L['front'], k=kf, lean=L.get('lean_f', 0.0))
                elif not ik:
                    an.leg_fk(pose, leg, L['hind'], k=1.0, lean=L.get('lean_h', 0.0))
            if ik:
                W, _ = fk(rig, pose)
                for leg, G in rig.legs.items():
                    if G['kind'] == 'hind':
                        solve_leg(rig, pose, W, leg, G['toe'])
            return fk(rig, pose)[1]
        if kh >= 0.999:
            return mk(False)
        Bi = mk(True)
        b_ = ramp(kh, 0.55, 1.0)
        if b_ <= 0.001:
            return Bi
        Bf = mk(False)
        for b in hind:
            Bi[b] = (Bi[b][0].lerp(Bf[b][0], b_), Bi[b][1].slerp(Bf[b][1], b_))
        return Bi

    def settle(kf, kh, ex=None, iters=6):
        hz, hp = state['hz'], state['hp']
        if kh < 0.999 and 'lie_hz' in state:
            # hind legs planted: the hips are lowered in a crouch before the legs fold onto the ground
            c, b_ = min(kh / 0.6, 1.0), ramp(kh, 0.55, 1.0)
            hz_c = smoothstep(c) * (state['lie_hz'] + L.get('crouch', 0.10) * sz)
            hz = (1 - b_) * hz_c + b_ * state['lie_hz']
        for it in range(iters):
            co, _ = an.mesh_z(lie_B(kf, kh, hz, hp, ex))
            i_f = an.sets['front'][np.argmin(co[an.sets['front'], 2])]
            i_h = an.sets['hind'][np.argmin(co[an.sets['hind'], 2])]
            zf, zh = co[i_f, 2], co[i_h, 2]
            if it % 2 == 0:
                Lb = max(co[i_h, 1] - co[i_f, 1], 0.3 * sz)
                hp = max(-0.9, min(0.9, hp - (zf - zh) / Lb * 0.9))
            else:
                hz -= min(zf, zh)
        B = lie_B(kf, kh, hz, hp, ex)
        m = min(minz(B, ('front', 'hind')))
        hz -= m
        state['hz'], state['hp'] = hz, hp
        return lie_B(kf, kh, hz, hp, ex)

    state['hz'], state['hp'] = L.get('hz0', -0.6 * sz), 0.0
    settle(1, 1, iters=12)
    lie_hz, lie_hp = state['hz'], state['hp']
    state['lie_hz'] = lie_hz
    log('lie: hips dz=%.3f pitch=%.1f deg' % (lie_hz, math.degrees(lie_hp)))

    def lie_extra(t):
        w = 2 * math.pi * t / 4.0
        br = math.sin(2 * w)
        def ex(pose):
            pose.r('spine_2', p=0.008 * br)
            pose.r('spine_3', p=-0.016 * br)
            pose.r('chest', p=0.008 * br)
            pose.r('neck_1', p=0.012 * br, y=0.05 * math.sin(w))
            pose.r('head', y=0.10 * math.sin(w - 0.5), p=-0.01 * br)
            e1 = pulse(t, 1.6, 0.07) - 0.6 * pulse(t, 1.77, 0.07)
            pose.r('ear_r', y=-0.5 * e1, p=-0.2 * e1)
            pose.r('ear_l', p=0.06 * math.sin(w))
        return ex

    add('lie', [lie_B(1, 1, lie_hz, lie_hp, lie_extra(i / 30.0)) for i in range(121)], True)

    def transition(T, kf_fn, kh_fn, dip):
        frames = []
        state['hz'], state['hp'] = (0.0, 0.0) if kf_fn(0) < 0.5 else (lie_hz, lie_hp)
        N = int(round(T * 30))
        for i in range(N + 1):
            t = i / 30.0
            kf, kh = kf_fn(t), kh_fn(t)
            if kf >= 0.999 and kh >= 0.999:
                frames.append(lie_B(1, 1, lie_hz, lie_hp, lie_extra(0.0)))
                continue
            d = dip(t)
            frames.append(settle(kf, kh, (lambda pose, d=d: pose.r('neck_1', p=d).r('head', p=-d * 0.5)) if d else None, iters=4))
        return frames

    Tr = L.get('down', dict(T=2.6, kf=(0.15, 1.05), kh=(0.95, 2.1)))
    add('lie_down', transition(Tr['T'], lambda t: ramp(t, *Tr['kf']), lambda t: ramp(t, *Tr['kh']),
                               lambda t: -0.3 * pulse(t, 0.5 * (Tr['kf'][0] + Tr['kf'][1]), 0.35)), False)
    Tu = L.get('up', dict(T=2.2, kh=(0.15, 1.05), kf=(0.85, 1.9)))
    add('get_up', transition(Tu['T'], lambda t: 1 - ramp(t, *Tu['kf']), lambda t: 1 - ramp(t, *Tu['kh']),
                             lambda t: -0.25 * pulse(t, 0.5 * (Tu['kf'][0] + Tu['kf'][1]), 0.35)), False)

    # ---- death ----
    D = ap['death']
    sg = -1.0 if D['roll'] < 0 else 1.0          # -1: falls on its right side
    down = 'r' if sg < 0 else 'l'

    def dead(q):
        pose = Pose()
        pose.r('hips', r=D['roll'])
        pose.r('spine_2', y=-sg * 0.05)
        pose.r('neck_1', p=D['neck'][0], r=sg * q * 0.50)
        pose.r('neck_2', p=D['neck'][1], r=sg * q * 0.30)
        pose.r('head', p=D['neck'][2], r=sg * q * 0.25)
        pose.r('jaw', p=-0.07)
        pose.r('tail_1', p=-0.2)
        for leg, G in rig.legs.items():
            dn = leg.endswith(down)
            key = ('down_' if dn else 'up_') + G['kind'][0]
            an.leg_fk(pose, leg, D[key], k=1.0, lean=D.get('lean_down', 0.04) if dn else -D.get('droop', 0.3))
        B = fk(rig, pose)[1]
        shift_z(B, -min(minz(B, ('front', 'hind'))))
        return B

    lo, hi = 0.0, 2.2
    for _ in range(12):
        mid = 0.5 * (lo + hi)
        if minz(dead(mid), ('head',))[0] > 0.004:
            lo = mid
        else:
            hi = mid
    qf = 0.5 * (lo + hi)
    log('death: neck settle q=%.2f' % qf)
    K0 = fk(rig, Pose())[1]
    pb = Pose()
    pb.o('hips', x=-sg * 0.04 * sz, z=-D.get('buckle', 0.22) * sz)
    pb.r('hips', r=sg * 0.16, p=-0.05)
    pb.r('neck_1', p=-0.30)
    pb.r('head', p=0.15)
    K1 = an.plant(pb)
    T = D.get('T', 2.0)
    frames = []
    for i in range(int(round(T * 30)) + 1):
        t = i / 30.0 / T
        s1 = ramp(t, 0.0, 0.34) ** 1.5
        s2 = ramp(t, 0.22, 0.70) ** 1.7
        qh = qf * (0.35 + 0.65 * ramp(t, 0.55, 0.86) ** 2)
        B = blend_poses(K0, K1, s1)
        if s2 > 0:
            B = blend_poses(B, dead(qh), s2)
            shift_z(B, -min(minz(B)))
        frames.append(B)
    add('death', hold(frames, 12), False)
    return clips, meta


def preview_clips(rig, clips, name, picks, bmin, bmax, res=(640, 400), samples=10, cols=4, sheet='anim'):
    """picks: list of (clip, frame index or 0..1 fraction, view). Renders one contact sheet."""
    paths, labels = [], []
    for cname, fr, view in picks:
        frames = clips[cname]
        i = int(round(fr * (len(frames) - 1))) if isinstance(fr, float) else fr
        apply_pose(rig, frames[i])
        paths += render_views('%s_%s_%s_%03d' % (name, sheet, cname, i), [view], bmin, bmax, res=res, samples=samples)
        labels.append('%s %d/%d' % (cname, i, len(frames) - 1))
    out = os.path.join(PREVIEWS, '%s_%s.png' % (name, sheet))
    contact_sheet(paths, out, cols=cols, labels=labels)
    apply_pose(rig, fk(rig, Pose())[1])
    return out


# ----------------------------------------------------------------------------------------------
# delivery: clips -> actions -> raw GLB -> optimised GLB + spec sheet
# ----------------------------------------------------------------------------------------------
def glb_json(path):
    import struct
    with open(path, 'rb') as f:
        f.read(12)
        clen, _ = struct.unpack('<II', f.read(8))
        return json.loads(f.read(clen))


def gl(p):
    """authoring (x, f, z) -> glTF / game (x, y, z), rounded."""
    return [round(float(p[0]), 3), round(float(p[2]), 3), round(float(p[1]), 3)]


def finish(name, ob, extras, arm, rig, ap, info, boxes, picks):
    """boxes = dict(body=(bmin, bmax), head=(bmin, bmax), anim=(bmin, bmax)) preview framing in authoring coords."""
    import subprocess
    an = Animator(rig, ob, extras, ap)
    clips, meta = standard_clips(an)
    setup_preview_scene(samples=32)
    render_views(name + '_final', ['side', 'front34', 'rear34', 'top'], boxes['body'][0], boxes['body'][1], sheet=name + '_final_sheet.png')
    render_views(name + '_finalhead', ['front34', 'side'], boxes['head'][0], boxes['head'][1], sheet=name + '_final_head.png', samples=48)
    preview_clips(rig, clips, name, picks, boxes['anim'][0], boxes['anim'][1], res=(800, 500), samples=20, cols=3, sheet='final_anim')
    write_actions(rig, clips)
    raw = os.path.join(CACHE, name + '_raw.glb')
    export_glb(raw, [arm, ob] + list(extras))
    out = os.path.join(ASSETS, name + '.glb')
    optimiser = 'tools/optimize-glb.mjs'
    r = subprocess.run(['node', os.path.join(ROOT, 'tools', 'optimize-glb.mjs'), raw, out, '--tex', '1024'], capture_output=True, text=True)
    if r.returncode != 0:
        # the project tool currently fails with @gltf-transform 4.5 (dedup property types): same pipeline, fixed call
        log('tools/optimize-glb.mjs failed (%s) -> fallback tools/blender/animal_optimize.mjs' % r.stderr.strip().splitlines()[-4][:120])
        optimiser = 'tools/blender/animal_optimize.mjs (fallback, same options)'
        r = subprocess.run(['node', os.path.join(HERE, 'animal_optimize.mjs'), raw, out, '--tex', '1024'], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError('optimisation failed: ' + r.stderr[-2000:])
    rep = json.loads(r.stdout.strip().splitlines()[-1])
    log('optimised:', r.stdout.strip().splitlines()[-1])
    G = glb_json(out)
    nodes = G.get('nodes', [])
    nn = [n.get('name') for n in nodes]
    acc = G.get('accessors', [])
    adur, moved = {}, set()
    for a in G.get('animations', []):
        adur[a['name']] = round(max(acc[s['input']]['max'][0] for s in a['samplers']), 3)
        for c in a['channels']:
            if nn[c['target']['node']] == 'root':
                moved.add(a['name'])
    skins = G.get('skins', [])
    joints = [nn[j] for j in skins[0]['joints']] if skins else []
    P = get_P(ob)
    lo, hi = P.min(0), P.max(0)
    sheet = dict(
        name=name, generator='tools/blender/build_%s.py' % name, optimiser=optimiser, units='m', up='+Y', forward='+Z',
        origin='ground level, under the centre of the body', triangles=rep['triangles'], file_kb=rep['ko'],
        bbox_min=gl(lo), bbox_max=gl(hi),
        nodes=dict(armature=arm.name, meshes=[ob.name] + [e.name for e in extras], optional=[e.name for e in extras]),
        materials=[m.get('name') for m in G.get('materials', [])],
        material_extensions=sorted({k for m in G.get('materials', []) for k in m.get('extensions', {})}),
        textures=dict(size=1024, maps=['baseColor (sRGB)', 'normal (tangent, +Y)', 'ORM (R occlusion, G roughness, B metal)'], uv_sets=1),
        skeleton=dict(root='root', bones=joints, count=len(joints), max_influences=4),
        animations={k: dict(meta[k], duration=adur.get(k, meta[k]['duration'])) for k in meta},
        animation_notes='30 fps, in place (the root bone is never animated). speed = natural ground speed in m/s of a '
                        'locomotion clip at time scale 1 (stride x cycles_per_s); scale playback by actual speed / speed.',
    )
    sheet.update(info)
    missing = [k for k in meta if k not in adur]
    if missing or moved:
        log('WARNING missing clips', missing, 'root animated in', sorted(moved))
    with open(os.path.join(ASSETS, name + '.json'), 'w') as f:
        json.dump(sheet, f, indent=1)
    log('wrote', name + '.json', 'bones', len(joints), 'clips', len(adur), 'tris', rep['triangles'], 'kB', rep['ko'])
    return sheet
