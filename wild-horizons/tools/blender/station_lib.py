# -*- coding: utf-8 -*-
"""Wild Horizons — shared helpers for build_station.py and build_structures.py.

Procedural mesh builder (boxes, lofts, sweeps, labels), Poly Haven texture cache,
material factory (tiling PBR, palette, atlases, emissive), runtime helper nodes
(col_/floor_/ramp_/room_/light_/ix_/spawn_), vertex-colour AO, GLB export + spec sheet,
Cycles preview renders.

Blender axes: +X east, +Y north, +Z up.  Game axes: x east, y up, z south.
"""
import bpy, os, sys, math, json, random, struct, subprocess, time, urllib.request
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
CACHE = os.path.join(ROOT, 'tools', '.cache')
TEXDIR = os.path.join(CACHE, 'tex')
WORK = os.path.join(CACHE, 'buildings')
PREV = os.path.join(WORK, 'previews')
MODELS = os.path.join(ROOT, 'assets', 'models', 'buildings')
for _d in (TEXDIR, WORK, PREV, MODELS):
    os.makedirs(_d, exist_ok=True)

UA = {'User-Agent': 'asset-fetcher/1.0'}


def log(*a):
    print('[build]', *a, flush=True)


# --------------------------------------------------------------------------- textures
def tex(tid, mp, res=1024):
    """Poly Haven 1k map (diff / nor_gl / arm), cached; optional downscale copy."""
    fn = os.path.join(TEXDIR, f'Textures__jpg__1k__{tid}__{tid}_{mp}_1k.jpg')
    if not os.path.exists(fn) or os.path.getsize(fn) < 1000:
        url = f'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{tid}/{tid}_{mp}_1k.jpg'
        log('download', url)
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=120) as r:
            data = r.read()
        with open(fn, 'wb') as f:
            f.write(data)
    if res >= 1024:
        return fn
    from PIL import Image
    d = os.path.join(WORK, 'tex')
    os.makedirs(d, exist_ok=True)
    out = os.path.join(d, f'{tid}_{mp}_{res}.jpg')
    if not os.path.exists(out):
        Image.open(fn).convert('RGB').resize((res, res), Image.LANCZOS).save(out, quality=92)
    return out


# --------------------------------------------------------------------------- palette
def _hex(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _lin(c):
    return tuple(((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c)


# name: (sRGB hex, roughness, metallic)
PAL = {
    'white': ('#e9e6dc', 0.55, 0), 'offwhite': ('#d6d1c2', 0.7, 0), 'cream': ('#e3d8b8', 0.6, 0),
    'trim': ('#dcd7c8', 0.6, 0), 'black': ('#151515', 0.6, 0), 'rubber': ('#1b1b1c', 0.9, 0),
    'tyre': ('#1f1f20', 0.95, 0), 'dkgrey': ('#3a3c3d', 0.65, 0), 'grey': ('#7b7d7c', 0.6, 0),
    'ltgrey': ('#b4b5b0', 0.55, 0), 'steel': ('#8d9193', 0.42, 1), 'galv': ('#a3a8a8', 0.5, 1),
    'dksteel': ('#4b4f52', 0.5, 1), 'chrome': ('#d0d3d4', 0.15, 1), 'alu': ('#b9bcbd', 0.35, 1),
    'rust': ('#6e3d22', 0.85, 0.2), 'brand_green': ('#1f5a3c', 0.5, 0), 'dkgreen': ('#17402b', 0.55, 0),
    'brand_amber': ('#e3a021', 0.5, 0), 'brand_red': ('#b5321f', 0.5, 0), 'red': ('#a8261b', 0.45, 0),
    'dkred': ('#701a14', 0.5, 0), 'yellow': ('#d8b21c', 0.6, 0), 'safety': ('#e2c114', 0.55, 0),
    'orange': ('#d2691e', 0.55, 0), 'blue': ('#24517c', 0.5, 0), 'ltblue': ('#6f9cc0', 0.5, 0),
    'navy': ('#1c2a44', 0.55, 0), 'brown': ('#5a3f2a', 0.75, 0), 'tan': ('#b39b74', 0.8, 0),
    'khaki': ('#847a55', 0.85, 0), 'olive': ('#4f5a34', 0.85, 0), 'camo': ('#3f4a2e', 0.9, 0),
    'leather': ('#6b4426', 0.6, 0), 'card': ('#b08e60', 0.85, 0), 'paper': ('#e6e1d2', 0.85, 0),
    'plastic_w': ('#dfe0de', 0.4, 0), 'plastic_b': ('#222325', 0.4, 0), 'plastic_r': ('#b2271f', 0.4, 0),
    'plastic_bl': ('#1f4c8c', 0.4, 0), 'plastic_g': ('#2c6a3f', 0.4, 0), 'plastic_y': ('#d9b320', 0.4, 0),
    'copper': ('#a8643a', 0.4, 1), 'brass': ('#b39245', 0.35, 1), 'concrete_p': ('#9a978f', 0.9, 0),
    'ceiling': ('#d9d6cc', 0.9, 0), 'screen_off': ('#0c1014', 0.2, 0), 'coffee': ('#2b1a10', 0.3, 0),
    'rope': ('#b39a6b', 0.95, 0), 'water_can': ('#3b6fa3', 0.5, 0), 'hiviz': ('#c5d21d', 0.7, 0),
    'purple': ('#5a3a6a', 0.6, 0), 'pink': ('#c7707e', 0.6, 0), 'teal': ('#2c7a78', 0.55, 0),
    'maroon': ('#5c1e25', 0.6, 0), 'bark': ('#4a3a2b', 0.9, 0), 'green_gloss': ('#2f6b3a', 0.3, 0),
    'red_gloss': ('#b0201a', 0.28, 0), 'blue_gloss': ('#1d4f91', 0.3, 0), 'white_gloss': ('#eceae4', 0.25, 0),
    'black_gloss': ('#101011', 0.25, 0), 'amber_lens': ('#d98c1a', 0.2, 0), 'red_lens': ('#a61b16', 0.2, 0),
    'oil': ('#20170f', 0.25, 0), 'gunmetal': ('#2e3134', 0.4, 0.9), 'zinc': ('#8f9698', 0.55, 0.8),
    'paint_worn_y': ('#b79a2c', 0.8, 0), 'wood_paint': ('#8a8f86', 0.8, 0),
}
_PAL_ORDER = []


def pal_uv(name):
    if name not in PAL:
        raise KeyError('palette colour ' + name)
    if name not in _PAL_ORDER:
        _PAL_ORDER.append(name)
    i = list(PAL.keys()).index(name)
    return ((i % 16 + 0.5) / 16.0, 1.0 - (i // 16 + 0.5) / 16.0)


def _write_palette():
    from PIL import Image
    n = 256
    col = Image.new('RGB', (n, n), (128, 128, 128))
    orm = Image.new('RGB', (n, n), (255, 160, 0))
    for i, (k, (hx, r, m)) in enumerate(PAL.items()):
        c = tuple(int(round(v * 255)) for v in _hex(hx))
        x, y = (i % 16) * 16, (i // 16) * 16
        col.paste(c, (x, y, x + 16, y + 16))
        orm.paste((255, int(r * 255), int(m * 255)), (x, y, x + 16, y + 16))
    p1 = os.path.join(WORK, 'tex', 'palette_col.png')
    p2 = os.path.join(WORK, 'tex', 'palette_orm.png')
    os.makedirs(os.path.dirname(p1), exist_ok=True)
    col.save(p1)
    orm.save(p2)
    return p1, p2


# --------------------------------------------------------------------------- materials
MATS = {}       # name -> dict(kind, tile, uvrot)
ATLAS = {}      # atlas name -> dict(rect name -> (u0, v0, u1, v1))
TEXLIST = []    # textures used (for the spec sheet)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear(); ATLAS.clear(); TEXLIST.clear()
    for k in list(_COUNTERS):
        _COUNTERS[k] = 0
    SPEC.clear()
    SPEC.update({'doors': [], 'lights': [], 'anchors': [], 'spawns': [], 'floors': [], 'ramps': [],
                 'rooms': [], 'collision_count': 0, 'nodes': {}})
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    for cn in ('visual', 'collision', 'walk', 'markers', 'preview'):
        c = bpy.data.collections.new(cn)
        sc.collection.children.link(c)
    return sc


def _img(path, cs='sRGB'):
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = cs
    return img


def _newmat(name):
    m = bpy.data.materials.new(name)
    if m.node_tree is None or not len(m.node_tree.nodes):
        m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    return m, nt, bsdf


def _gltf_group():
    ng = bpy.data.node_groups.get('glTF Material Output')
    if ng is None:
        ng = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
        ng.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
        ng.nodes.new('NodeGroupInput')
    return ng


def mat_pbr(name, tid, tile=2.0, tint=None, normal=True, res=1024, arm_res=512, nor_res=1024,
            nstrength=1.0, uvrot=False, arm=True):
    """Tiling Poly Haven PBR material. `tile` = metres covered by one texture repeat."""
    m, nt, bsdf = _newmat(name)
    td = nt.nodes.new('ShaderNodeTexImage')
    td.image = _img(tex(tid, 'diff', res))
    if tint is not None:
        mix = nt.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs[0].default_value = 1.0
        nt.links.new(td.outputs['Color'], mix.inputs[6])
        tc = _lin(_hex(tint)) if isinstance(tint, str) else tuple(tint)
        mix.inputs[7].default_value = (tc[0], tc[1], tc[2], 1.0)
        nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
    else:
        nt.links.new(td.outputs['Color'], bsdf.inputs['Base Color'])
    if arm:
        ta = nt.nodes.new('ShaderNodeTexImage')
        ta.image = _img(tex(tid, 'arm', arm_res), 'Non-Color')
        sep = nt.nodes.new('ShaderNodeSeparateColor')
        nt.links.new(ta.outputs['Color'], sep.inputs[0])
        nt.links.new(sep.outputs[1], bsdf.inputs['Roughness'])
        nt.links.new(sep.outputs[2], bsdf.inputs['Metallic'])
        g = nt.nodes.new('ShaderNodeGroup'); g.node_tree = _gltf_group()
        nt.links.new(sep.outputs[0], g.inputs[0])
    else:
        bsdf.inputs['Roughness'].default_value = 0.8
    if normal:
        tn = nt.nodes.new('ShaderNodeTexImage')
        tn.image = _img(tex(tid, 'nor_gl', nor_res), 'Non-Color')
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = nstrength
        nt.links.new(tn.outputs['Color'], nm.inputs['Color'])
        nt.links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    MATS[name] = {'kind': 'tile', 'tile': tile, 'uvrot': uvrot}
    t = f'polyhaven:{tid} (CC0)'
    if t not in TEXLIST:
        TEXLIST.append(t)
    return m


def mat_palette():
    p1, p2 = _write_palette()
    m, nt, bsdf = _newmat('palette')
    td = nt.nodes.new('ShaderNodeTexImage'); td.image = _img(p1); td.interpolation = 'Closest'
    nt.links.new(td.outputs['Color'], bsdf.inputs['Base Color'])
    ta = nt.nodes.new('ShaderNodeTexImage'); ta.image = _img(p2, 'Non-Color'); ta.interpolation = 'Closest'
    sep = nt.nodes.new('ShaderNodeSeparateColor')
    nt.links.new(ta.outputs['Color'], sep.inputs[0])
    nt.links.new(sep.outputs[1], bsdf.inputs['Roughness'])
    nt.links.new(sep.outputs[2], bsdf.inputs['Metallic'])
    MATS['palette'] = {'kind': 'palette'}
    TEXLIST.append('palette_col/orm 256px (generated flat colours)')
    return m


def mat_atlas(name, path, rects=None, rough=0.7, metal=0.0, emit=0.0, alpha=False, atlas=None):
    """Material mapped with explicit atlas rectangles. emit>0 -> texture drives emission too."""
    m, nt, bsdf = _newmat(name)
    td = nt.nodes.new('ShaderNodeTexImage'); td.image = _img(path)
    nt.links.new(td.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if alpha:
        nt.links.new(td.outputs['Alpha'], bsdf.inputs['Alpha'])
        m.surface_render_method = 'BLENDED'
    if emit > 0:
        nt.links.new(td.outputs['Color'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = emit
    MATS[name] = {'kind': 'atlas', 'atlas': atlas or name}
    if rects is not None:
        ATLAS[atlas or name] = rects
    return m


def mat_flat(name, rgb, rough=0.6, metal=0.0, emit=0.0, alpha=1.0, emit_rgb=None):
    m, nt, bsdf = _newmat(name)
    c = _lin(_hex(rgb)) if isinstance(rgb, str) else rgb
    bsdf.inputs['Base Color'].default_value = (*c, 1.0)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    if alpha < 1.0:
        bsdf.inputs['Alpha'].default_value = alpha
        m.surface_render_method = 'BLENDED'
    if emit > 0:
        e = _lin(_hex(emit_rgb)) if isinstance(emit_rgb, str) else (emit_rgb or c)
        bsdf.inputs['Emission Color'].default_value = (*e, 1.0)
        bsdf.inputs['Emission Strength'].default_value = emit
    MATS[name] = {'kind': 'flat'}
    return m


def base_materials():
    mat_palette()
    mat_flat('glass', (0.55, 0.68, 0.70), rough=0.06, alpha=0.26)
    mat_flat('collision', (1.0, 0.1, 0.6), rough=0.9, alpha=0.3)


# --------------------------------------------------------------------------- geometry builder
def _unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v


def rrect(x0, x1, y0, y1, r, seg=3):
    """CCW rounded rectangle outline."""
    r = min(r, (x1 - x0) / 2 - 1e-4, (y1 - y0) / 2 - 1e-4)
    pts = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def circle(cx, cy, r, n=12, a0=0.0):
    return [(cx + r * math.cos(a0 + 2 * math.pi * i / n), cy + r * math.sin(a0 + 2 * math.pi * i / n)) for i in range(n)]


def inset(poly, d):
    """Inset a convex CCW polygon by d (miter)."""
    n = len(poly); out = []
    P = [np.array(p, float) for p in poly]
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        e1 = _unit(b - a); e2 = _unit(c - b)
        n1 = np.array([-e1[1], e1[0]]); n2 = np.array([-e2[1], e2[0]])
        m = n1 + n2; ml = np.linalg.norm(m)
        if ml < 1e-9:
            out.append(tuple(b + n1 * d)); continue
        m /= ml
        k = d / max(0.3, float(np.dot(m, n1)))
        out.append(tuple(b + m * k))
    return out


class Geo:
    """Accumulates faces in world space; one Geo -> one mesh object."""

    def __init__(self, seed=1):
        self.V = []; self.F = []; self.FM = []; self.FUV = []; self.FS = []; self.FC = []
        self.stack = [np.eye(4)]
        self.rng = random.Random(seed)
        self.tint = (1.0, 1.0, 1.0)

    # ---- transforms
    def M(self):
        return self.stack[-1]

    class _Ctx:
        def __init__(self, g): self.g = g
        def __enter__(self): return self.g
        def __exit__(self, *a): self.g.stack.pop()

    def at(self, x=0.0, y=0.0, z=0.0, rz=0.0, rx=0.0, ry=0.0, sx=1.0, sy=1.0, sz=1.0):
        T = np.eye(4); T[:3, 3] = (x, y, z)
        def R(axis, deg):
            a = math.radians(deg); c, s = math.cos(a), math.sin(a); m = np.eye(4)
            i, j = {'x': (1, 2), 'y': (2, 0), 'z': (0, 1)}[axis]
            m[i, i] = c; m[i, j] = -s; m[j, i] = s; m[j, j] = c
            return m
        S = np.diag([sx, sy, sz, 1.0])
        self.stack.append(self.M() @ T @ R('z', rz) @ R('y', ry) @ R('x', rx) @ S)
        return Geo._Ctx(self)

    def _w(self, pts):
        P = np.asarray(pts, float).reshape(-1, 3)
        M = self.M()
        return P @ M[:3, :3].T + M[:3, 3]

    def _wd(self, d):
        return _unit(self.M()[:3, :3] @ np.asarray(d, float))

    # ---- uv helpers
    def _tile_uv(self, P, mat, ax=None, off=(0.0, 0.0), uvrot=None):
        info = MATS[mat]
        t = info['tile']
        n = _unit(np.cross(P[1] - P[0], P[-1] - P[0])) if len(P) >= 3 else np.array([0, 0, 1.0])
        if len(P) > 3:
            n2 = np.cross(P[2] - P[0], P[3] - P[0])
            if np.linalg.norm(n2) > 1e-12 and np.linalg.norm(n) < 1e-9:
                n = _unit(n2)
        u = None
        if ax is not None:
            a = np.asarray(ax, float)
            a = a - n * np.dot(a, n)
            if np.linalg.norm(a) > 0.2:
                u = _unit(a)
        if u is None:
            if abs(n[2]) > 0.985:
                u = np.array([1.0, 0, 0])
            else:
                u = _unit(np.cross([0, 0, 1.0], n))
        v = np.cross(n, u)
        if abs(n[2]) > 0.985 and ax is None:
            v = np.array([0, 1.0, 0])
        rot = info.get('uvrot', False) if uvrot is None else uvrot
        uv = []
        for p in P:
            a, b = float(np.dot(p, u)) / t + off[0], float(np.dot(p, v)) / t + off[1]
            uv.append((b, -a) if rot else (a, b))
        return uv

    def _resolve(self, mat):
        """-> (material name, mode, data)"""
        if isinstance(mat, tuple):
            name, rect = mat
            if isinstance(rect, str):
                rect = ATLAS[MATS[name]['atlas']][rect]
            return name, 'rect', rect
        if mat.startswith('#'):
            return 'palette', 'point', pal_uv(mat[1:])
        k = MATS[mat]['kind']
        if k == 'tile':
            return mat, 'tile', None
        return mat, 'zero', None

    def add(self, pts, faces, mat, uvs=None, smooth=False, ax=None, off=None, local=False, col=None, uvrot=None):
        """pts: local points; faces: index tuples. uvs: optional list (per face) of per-corner uv."""
        P = np.asarray(pts, float).reshape(-1, 3) if local else self._w(pts)
        flip = np.linalg.det(self.M()[:3, :3]) < 0 and not local
        name, mode, data = self._resolve(mat)
        base = len(self.V)
        self.V.extend(map(tuple, P))
        axw = self._wd(ax) if ax is not None else None
        if off is None:
            off = (0.0, 0.0)
        c = col or self.tint
        for fi, f in enumerate(faces):
            f = list(f)
            if uvs is not None:
                fu = list(uvs[fi])
            elif mode == 'tile':
                fu = self._tile_uv(P[f], name, axw, off, uvrot)
            elif mode == 'point':
                fu = [data] * len(f)
            elif mode == 'rect':
                u0, v0, u1, v1 = data
                fu = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)][:len(f)]
            else:
                fu = [(0.5, 0.5)] * len(f)
            if flip:
                f.reverse(); fu.reverse()
            self.F.append(tuple(base + i for i in f))
            self.FM.append(name); self.FUV.append(fu); self.FS.append(smooth); self.FC.append(c)

    # ---- primitives
    def quad(self, p0, p1, p2, p3, mat, **kw):
        self.add([p0, p1, p2, p3], [(0, 1, 2, 3)], mat, **kw)

    def tri(self, p0, p1, p2, mat, **kw):
        self.add([p0, p1, p2], [(0, 1, 2)], mat, **kw)

    def _grid(self, c, mat, sub, **kw):
        """quad corners c (BL, BR, TR, TL) subdivided so no edge exceeds `sub`."""
        c = [np.asarray(p, float) for p in c]
        if not sub:
            self.add(c, [(0, 1, 2, 3)], mat, **kw); return
        lu = max(np.linalg.norm(c[1] - c[0]), np.linalg.norm(c[2] - c[3]))
        lv = max(np.linalg.norm(c[3] - c[0]), np.linalg.norm(c[2] - c[1]))
        nu = max(1, int(math.ceil(lu / sub))); nv = max(1, int(math.ceil(lv / sub)))
        if nu == 1 and nv == 1:
            self.add(c, [(0, 1, 2, 3)], mat, **kw); return
        pts = []
        for j in range(nv + 1):
            t = j / nv
            a = c[0] * (1 - t) + c[3] * t; b = c[1] * (1 - t) + c[2] * t
            for i in range(nu + 1):
                s = i / nu
                pts.append(a * (1 - s) + b * s)
        faces = []
        for j in range(nv):
            for i in range(nu):
                k = j * (nu + 1) + i
                faces.append((k, k + 1, k + nu + 2, k + nu + 1))
        uvs = kw.pop('uvs', None)
        if uvs is not None:      # bilinear atlas rect
            q = uvs[0]; U = []
            for j in range(nv):
                for i in range(nu):
                    def bl(s, t):
                        a = np.array(q[0]) * (1 - s) + np.array(q[1]) * s
                        b = np.array(q[3]) * (1 - s) + np.array(q[2]) * s
                        return tuple(a * (1 - t) + b * t)
                    U.append([bl(i / nu, j / nv), bl((i + 1) / nu, j / nv), bl((i + 1) / nu, (j + 1) / nv), bl(i / nu, (j + 1) / nv)])
            kw['uvs'] = U
        self.add(pts, faces, mat, **kw)

    def box(self, x0, x1, y0, y1, z0, z1, mat, skip='', sub=None, faces=None, labels=None, **kw):
        """Axis-aligned (in the current frame) box. skip/faces: e.g. '-z+z'. labels: {'-y': (mat, rect)}."""
        if x1 < x0: x0, x1 = x1, x0
        if y1 < y0: y0, y1 = y1, y0
        if z1 < z0: z0, z1 = z1, z0
        F = {
            '-y': [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
            '+y': [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)],
            '+x': [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
            '-x': [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)],
            '+z': [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
            '-z': [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)],
        }
        for k, c in F.items():
            if k in skip or (faces is not None and k not in faces):
                continue
            m = mat
            if labels and k in labels:
                m = labels[k]
                if m is None:
                    continue
            if isinstance(m, tuple):
                kk = dict(kw); kk.pop('ax', None); kk.pop('off', None)
                self._grid(c, m, None, **kk)
            else:
                self._grid(c, m, sub, **kw)

    def cbox(self, cx, cy, z0, sx, sy, sz, mat, **kw):
        """Box from centre (x, y), base z, sizes."""
        self.box(cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, z0, z0 + sz, mat, **kw)

    def beam(self, p0, p1, w, h, mat, up=(0, 0, 1), caps=True, **kw):
        """Rectangular member from p0 to p1 (w lateral, h along `up`), grain along its length."""
        p0 = np.asarray(p0, float); p1 = np.asarray(p1, float)
        d = _unit(p1 - p0)
        upv = np.asarray(up, float)
        if abs(np.dot(d, _unit(upv))) > 0.98:
            upv = np.array([1.0, 0, 0]) if abs(d[0]) < 0.9 else np.array([0, 1.0, 0])
        l = _unit(np.cross(upv, d)); u = np.cross(d, l)
        ring = lambda p: [p - l * w / 2 - u * h / 2, p + l * w / 2 - u * h / 2, p + l * w / 2 + u * h / 2, p - l * w / 2 + u * h / 2]
        if 'off' not in kw:
            kw['off'] = (self.rng.random(), self.rng.random())
        pts = ring(p0) + ring(p1)
        faces = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        if caps:
            faces += [(3, 2, 1, 0), (4, 5, 6, 7)]
        self.add(pts, faces, mat, ax=d, **kw)

    def loft(self, rings, mat, closed=True, caps=(True, True), smooth=True, **kw):
        """Skin between rings (same point count). Wrap UVs for tiling materials."""
        R = [np.asarray(r, float).reshape(-1, 3) for r in rings]
        n = len(R[0])
        pts = np.concatenate(R)
        name, mode, data = self._resolve(mat)
        faces = []; uvs = [] if mode == 'tile' else None
        W = [self._w(r) for r in R]
        t = MATS[name]['tile'] if mode == 'tile' else 1.0
        off = kw.pop('off', None) or (self.rng.random(), self.rng.random())
        if mode == 'tile':
            per = [0.0]
            for i in range(n if closed else n - 1):
                per.append(per[-1] + float(np.linalg.norm(W[0][(i + 1) % n] - W[0][i])))
            ln = [0.0]
            for k in range(1, len(W)):
                ln.append(ln[-1] + float(np.mean(np.linalg.norm(W[k] - W[k - 1], axis=1))))
        seg = n if closed else n - 1
        for k in range(len(R) - 1):
            for i in range(seg):
                j = (i + 1) % n
                faces.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
                if mode == 'tile':
                    # u along the loft, v around (grain along the length of logs / pipes)
                    uvs.append([(ln[k] / t + off[0], per[i] / t + off[1]), (ln[k] / t + off[0], per[i + 1] / t + off[1]),
                                (ln[k + 1] / t + off[0], per[i + 1] / t + off[1]), (ln[k + 1] / t + off[0], per[i] / t + off[1])])
        self.add(pts, faces, mat, uvs=uvs, smooth=smooth, **kw)
        if closed:
            for flag, ring, rev in ((caps[0], R[0], True), (caps[1], R[-1], False)):
                if flag:
                    self.cap(ring, mat, rev, **kw)

    def cap(self, ring, mat, rev=False, **kw):
        ring = np.asarray(ring, float).reshape(-1, 3)
        tris = tessellate_polygon([[Vector(p) for p in ring]])
        nrm = np.zeros(3)
        for i in range(len(ring)):
            a, b = ring[i], ring[(i + 1) % len(ring)]
            nrm += np.cross(a, b)
        faces = []
        for t in tris:
            a, b, c = ring[t[0]], ring[t[1]], ring[t[2]]
            tn = np.cross(b - a, c - a)
            f = tuple(t) if np.dot(tn, nrm) > 0 else tuple(reversed(t))
            faces.append(tuple(reversed(f)) if rev else f)
        self.add(ring, faces, mat, **kw)

    def prism(self, poly, z0, z1, mat, bevel=0.0, bevel_bot=0.0, caps=(True, True), smooth=True, **kw):
        """Vertical extrusion of a CCW 2D outline, optional chamfer at top / bottom."""
        rings = []
        if bevel_bot > 0:
            rings.append([(x, y, z0) for x, y in inset(poly, bevel_bot)])
            rings.append([(x, y, z0 + bevel_bot) for x, y in poly])
        else:
            rings.append([(x, y, z0) for x, y in poly])
        if bevel > 0:
            rings.append([(x, y, z1 - bevel) for x, y in poly])
            rings.append([(x, y, z1) for x, y in inset(poly, bevel)])
        else:
            rings.append([(x, y, z1) for x, y in poly])
        self.loft(rings, mat, caps=caps, smooth=smooth, **kw)

    def extrude(self, poly, a0, a1, mat, axis='y', caps=(True, True), sub=None, cap_mat=None, **kw):
        """Extrude a 2D outline along an axis with planar (non-wrapped) UVs.
        axis 'y': poly = [(x, z)] CCW seen from -y;  'x': [(y, z)] CCW seen from +x;  'z': [(x, y)] CCW seen from +z."""
        def P(p, a):
            return {'y': (p[0], a, p[1]), 'x': (a, p[0], p[1]), 'z': (p[0], p[1], a)}[axis]
        n = len(poly)
        for i in range(n):
            j = (i + 1) % n
            if axis == 'y':
                c = [P(poly[i], a0), P(poly[i], a1), P(poly[j], a1), P(poly[j], a0)]
            else:
                c = [P(poly[i], a0), P(poly[j], a0), P(poly[j], a1), P(poly[i], a1)]
            self._grid(c, mat, sub, **kw)
        cm = cap_mat or mat
        r0 = [P(p, a0) for p in poly]; r1 = [P(p, a1) for p in poly]
        if axis == 'y':
            if caps[0]: self.cap(r0, cm, False, **kw)
            if caps[1]: self.cap(r1, cm, True, **kw)
        else:
            if caps[0]: self.cap(r0, cm, True, **kw)
            if caps[1]: self.cap(r1, cm, False, **kw)

    def rbox(self, x0, x1, y0, y1, z0, z1, r, mat, seg=2, bevel=0.0, **kw):
        self.prism(rrect(x0, x1, y0, y1, r, seg), z0, z1, mat, bevel=bevel, **kw)

    def cyl(self, cx, cy, z0, z1, r, mat, n=12, r1=None, caps=(True, True), **kw):
        r1 = r if r1 is None else r1
        self.loft([[(x, y, z0) for x, y in circle(cx, cy, r, n)], [(x, y, z1) for x, y in circle(cx, cy, r1, n)]],
                  mat, caps=caps, **kw)

    def rod(self, p0, p1, r, mat, n=8, r1=None, caps=(True, True), **kw):
        """Cylinder between two arbitrary points."""
        p0 = np.asarray(p0, float); p1 = np.asarray(p1, float)
        d = _unit(p1 - p0)
        a = np.array([0, 0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0, 0])
        u = _unit(np.cross(a, d)); v = np.cross(d, u)
        r1 = r if r1 is None else r1
        ring = lambda p, rr: [p + (u * math.cos(2 * math.pi * i / n) + v * math.sin(2 * math.pi * i / n)) * rr for i in range(n)]
        self.loft([ring(p0, r), ring(p1, r1)], mat, caps=caps, **kw)

    def tube(self, path, r, mat, n=6, caps=(True, True), **kw):
        """Round tube along a polyline (parallel-transport frames)."""
        P = [np.asarray(p, float) for p in path]
        rings = []
        t0 = _unit(P[1] - P[0])
        a = np.array([0, 0, 1.0]) if abs(t0[2]) < 0.9 else np.array([1.0, 0, 0])
        u = _unit(np.cross(a, t0))
        for i, p in enumerate(P):
            if i == 0: t = _unit(P[1] - P[0])
            elif i == len(P) - 1: t = _unit(P[-1] - P[-2])
            else: t = _unit(_unit(P[i + 1] - p) + _unit(p - P[i - 1]))
            u = _unit(u - t * np.dot(u, t)); v = np.cross(t, u)
            rr = r[i] if isinstance(r, (list, tuple)) else r
            rings.append([p + (u * math.cos(2 * math.pi * k / n) + v * math.sin(2 * math.pi * k / n)) * rr for k in range(n)])
        self.loft(rings, mat, caps=caps, **kw)

    def sweep(self, profile, path, mat, closed=True, up=(0, 0, 1), caps=(True, True), smooth=False, **kw):
        """Sweep a 2D profile (a = lateral/left, b = up) along a polyline."""
        P = [np.asarray(p, float) for p in path]
        upv = np.asarray(up, float); rings = []
        for i, p in enumerate(P):
            if i == 0: t = _unit(P[1] - P[0])
            elif i == len(P) - 1: t = _unit(P[-1] - P[-2])
            else: t = _unit(_unit(P[i + 1] - p) + _unit(p - P[i - 1]))
            l = _unit(np.cross(upv, t)); u2 = np.cross(t, l)
            # keep the profile width constant through mitred corners
            k = 1.0
            if 0 < i < len(P) - 1:
                c = float(np.dot(t, _unit(P[i + 1] - p)))
                k = 1.0 / max(0.5, c)
            rings.append([p + l * a * k + u2 * b for a, b in profile])
        self.loft(rings, mat, closed=closed, caps=caps if closed else (False, False), smooth=smooth, **kw)

    def sphere(self, c, r, mat, n=8, m=5, sz=1.0, **kw):
        rings = []
        for j in range(1, m):
            ph = math.pi * j / m
            rings.append([(c[0] + r * math.sin(ph) * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(ph) * math.sin(2 * math.pi * i / n),
                           c[2] - r * sz * math.cos(ph)) for i in range(n)])
        self.loft(rings, mat, caps=(True, True), **kw)

    def label(self, mat, rect, c, n, w, h=None, up=(0, 0, 1), off=0.004, rot=0.0, **kw):
        """Atlas-mapped quad centred at c facing n (local frame). rect: name or uv tuple. h=None keeps the rect aspect."""
        if h is None:
            h = w / aspect(mat, rect)
        n = _unit(n); upv = np.asarray(up, float)
        if abs(np.dot(n, _unit(upv))) > 0.95:
            upv = np.array([0, 1.0, 0])
        r = _unit(np.cross(upv, n)); u = np.cross(n, r)
        if rot:
            a = math.radians(rot); r, u = r * math.cos(a) + u * math.sin(a), -r * math.sin(a) + u * math.cos(a)
        c = np.asarray(c, float) + n * off
        pts = [c - r * w / 2 - u * h / 2, c + r * w / 2 - u * h / 2, c + r * w / 2 + u * h / 2, c - r * w / 2 + u * h / 2]
        self.add(pts, [(0, 1, 2, 3)], (mat, rect), **kw)

    # ---- output
    def tris(self):
        return sum(len(f) - 2 for f in self.F)

    def build(self, name, origin=(0, 0, 0), rz=0.0, coll='visual', sharp=42.0):
        V = np.array(self.V, float).reshape(-1, 3) - np.asarray(origin, float)
        if rz:
            a = math.radians(-rz); c, s = math.cos(a), math.sin(a)
            V = V @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]).T
        me = bpy.data.meshes.new(name)
        me.from_pydata(V.tolist(), [], self.F)
        names = []
        for m in self.FM:
            if m not in names:
                names.append(m)
        for m in names:
            me.materials.append(bpy.data.materials[m])
        me.polygons.foreach_set('material_index', [names.index(m) for m in self.FM])
        me.polygons.foreach_set('use_smooth', self.FS)
        uv = me.uv_layers.new(name='UVMap')
        flat = [c for fu in self.FUV for p in fu for c in p]
        uv.data.foreach_set('uv', flat)
        ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
        cols = [v for f, c in zip(self.F, self.FC) for _ in f for v in (c[0], c[1], c[2], 1.0)]
        ca.data.foreach_set('color', cols)
        me.color_attributes.active_color = ca
        me.color_attributes.render_color_index = 0
        me.update()
        if any(self.FS):
            me.set_sharp_from_angle(angle=math.radians(sharp))
        ob = bpy.data.objects.new(name, me)
        ob.location = origin
        ob.rotation_euler = (0, 0, math.radians(rz))
        bpy.data.collections[coll].objects.link(ob)
        SPEC['nodes'].setdefault('mesh', []).append(name)
        return ob


# --------------------------------------------------------------------------- runtime helper nodes
SPEC = {}
_COUNTERS = {'col': 0, 'floor': 0, 'ramp': 0}
_CUBE = {}


def aspect(mat, rect):
    """Width / height of an atlas rect (atlases are square)."""
    u0, v0, u1, v1 = ATLAS[MATS[mat]['atlas']][rect] if isinstance(rect, str) else rect
    return (u1 - u0) / (v1 - v0)


def game(p):
    """Blender (x, y, z) -> game [x, y, z] (y up, z south)."""
    return [round(float(p[0]), 3), round(float(p[2]), 3), round(float(-p[1]), 3)]


def _cube():
    me = bpy.data.meshes.get('unit_cube')
    if me is None:
        me = bpy.data.meshes.new('unit_cube')
        h = 0.5
        v = [(-h, -h, -h), (h, -h, -h), (h, h, -h), (-h, h, -h), (-h, -h, h), (h, -h, h), (h, h, h), (-h, h, h)]
        f = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)]
        me.from_pydata(v, [], f)
        me.materials.append(bpy.data.materials['collision'])
        me.update()
    return me


def _helper(name, loc, scale, rz=0.0, coll='collision', rot=None):
    ob = bpy.data.objects.new(name, _cube())
    ob.location = loc; ob.scale = scale
    ob.rotation_euler = rot if rot is not None else (0, 0, math.radians(rz))
    ob.display_type = 'WIRE'
    bpy.data.collections[coll].objects.link(ob)
    return ob


def col(x0, x1, y0, y1, z0, z1, rz=0.0):
    """Collision box from extents (rz rotates about its own centre)."""
    _COUNTERS['col'] += 1
    SPEC['collision_count'] = _COUNTERS['col']
    return _helper(f"col_{_COUNTERS['col']}", ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
                   (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), rz)


def colc(cx, cy, z0, sx, sy, sz, rz=0.0):
    return col(cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, z0, z0 + sz, rz)


def floor(x0, x1, y0, y1, ztop, surface, thick=0.2, note=None):
    _COUNTERS['floor'] += 1
    n = f"floor_{_COUNTERS['floor']}"
    ob = _helper(n, ((x0 + x1) / 2, (y0 + y1) / 2, ztop - thick / 2), (abs(x1 - x0), abs(y1 - y0), thick), coll='walk')
    ob['surface'] = surface
    d = {'node': n, 'surface': surface, 'top_y': round(ztop, 3),
         'min': game((min(x0, x1), max(y0, y1), ztop))[::2], 'max': game((max(x0, x1), min(y0, y1), ztop))[::2]}
    if note: d['note'] = note
    SPEC['floors'].append(d)
    return ob


def ramp(p_low, p_high, width, surface, thick=0.2, note=None):
    """Inclined walkable box: top face runs from p_low to p_high (centre line points)."""
    _COUNTERS['ramp'] += 1
    n = f"ramp_{_COUNTERS['ramp']}"
    a = Vector(p_low); b = Vector(p_high); d = b - a
    L = d.length
    yaw = math.atan2(d.y, d.x)
    pitch = math.atan2(d.z, math.hypot(d.x, d.y))
    R = Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(-pitch, 4, 'Y')
    nrm = (R @ Vector((0, 0, 1)))
    c = (a + b) / 2 - nrm * thick / 2
    ob = _helper(n, c, (L, width, thick), coll='walk', rot=R.to_euler())
    ob['surface'] = surface
    ob['slope_deg'] = round(math.degrees(pitch), 2)
    d2 = {'node': n, 'surface': surface, 'low': game(a), 'high': game(b), 'width': width,
          'slope_deg': round(math.degrees(pitch), 2)}
    if note: d2['note'] = note
    SPEC['ramps'].append(d2)
    return ob


def room(name, x0, x1, y0, y1, z0, z1):
    ob = _helper('room_' + name, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)), coll='markers')
    SPEC['rooms'].append({'node': 'room_' + name, 'min': game((min(x0, x1), max(y0, y1), z0)), 'max': game((max(x0, x1), min(y0, y1), z1))})
    return ob


def empty(name, loc, rz=0.0, **extras):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_size = 0.3
    ob.location = loc
    ob.rotation_euler = (0, 0, math.radians(rz))
    for k, v in extras.items():
        ob[k] = v
    bpy.data.collections['markers'].objects.link(ob)
    return ob


def light(lid, loc, group, color=(1.0, 0.95, 0.85), intensity=0.8, rng=12.0, type='point', direction=None, angle_deg=None):
    ex = {'type': type, 'color': [float(c) for c in color], 'intensity': float(intensity), 'range': float(rng), 'group': group}
    d = {'node': 'light_' + lid, 'position': game(loc), **ex}
    if type == 'spot':
        dv = Vector(direction or (0, 0, -1)).normalized()
        ex['direction'] = game(dv); ex['angle_deg'] = float(angle_deg or 60.0)
        d['direction'] = ex['direction']; d['angle_deg'] = ex['angle_deg']
    empty('light_' + lid, loc, **ex)
    SPEC['lights'].append(d)


def anchor(name, loc, **info):
    """Interaction anchor ix_<kind>_<id>."""
    empty('ix_' + name, loc, **{k: v for k, v in info.items() if isinstance(v, (int, float, str))})
    SPEC['anchors'].append({'node': 'ix_' + name, 'position': game(loc), **info})


def spawn(name, loc, heading_deg, **info):
    """heading_deg = rotation about the vertical axis (three.js rotation.y) of something whose forward is +Z:
    0 = facing south (+z), 90 = east (+x), 180 = north, -90 = west."""
    empty('spawn_' + name, loc, rz=heading_deg, heading_deg=float(heading_deg))
    SPEC['spawns'].append({'node': 'spawn_' + name, 'position': game(loc), 'heading_deg': heading_deg, **info})


def door(geo, did, hinge, kind='swing', open_angle=90.0, travel=None, note=None):
    """Build a door object from a Geo with its origin on the hinge axis at floor level."""
    ob = geo.build('door_' + did, origin=hinge)
    ob['kind'] = kind
    d = {'node': 'door_' + did, 'kind': kind, 'hinge': game(hinge)}
    if kind == 'swing':
        ob['open_angle'] = float(open_angle); d['open_angle'] = open_angle
    else:
        ob['travel'] = float(travel); d['travel'] = travel
    if note: d['note'] = note
    SPEC['doors'].append(d)
    return ob


# --------------------------------------------------------------------------- building helpers
def wall(g, axis, a0, a1, o, i, z0, z1, mo, mi, openings=(), sub=0.6, collide=True, top=False):
    """Straight wall along `axis` ('x' | 'y') from a0 to a1; o / i = outer / inner face coordinate on the other axis.
    openings: (s0, s1, zb, zt, kind) along the axis; kind 'door' stays free, 'win' is solid for collision."""
    lo, hi = min(o, i), max(o, i)
    if axis == 'x':
        fi = '+y' if o < i else '-y'; ends = '-x+x'
    else:
        fi = '+x' if o < i else '-x'; ends = '-y+y'

    def bx(a, b, za, zb, skip):
        if b - a < 1e-4 or zb - za < 1e-4:
            return
        if axis == 'x':
            g.box(a, b, lo, hi, za, zb, mo, labels={fi: mi}, skip=skip, sub=sub)
        else:
            g.box(lo, hi, a, b, za, zb, mo, labels={fi: mi}, skip=skip, sub=sub)

    def cb(a, b, za, zb):
        if b - a < 1e-4 or zb - za < 1e-4:
            return
        if axis == 'x':
            col(a, b, lo, hi, za, zb)
        else:
            col(lo, hi, a, b, za, zb)
    ops = sorted(openings)
    full = '-z' + ('' if top else '+z')
    s = a0
    for (s0, s1, zb, zt, kind) in ops:
        bx(s, s0, z0, z1, full)
        if kind != 'door':
            bx(s0, s1, z0, zb, '-z' + ends)
        bx(s0, s1, zt, z1, ends + ('' if top else '+z'))
        s = s1
    bx(s, a1, z0, z1, full)
    if collide:
        s = a0
        for (s0, s1, zb, zt, kind) in ops:
            if kind != 'door':
                continue
            cb(s, s0, z0, z1)
            cb(s0, s1, zt, z1)
            if zb > z0 + 0.35:
                cb(s0, s1, z0, zb)
            s = s1
        cb(s, a1, z0, z1)


def window(g, gg, axis, s0, s1, zb, zt, o, i, frame='#trim', fw=0.06, mullions=(), transoms=(), sill=True, glass='glass'):
    """Frame + mullions + glass pane for a wall opening made with wall()."""
    lo, hi = min(o, i) - 0.02, max(o, i) + 0.02
    mid = (o + i) / 2

    def bx(a, b, za, zb_, l=lo, h=hi, mat=frame):
        if axis == 'x':
            g.box(a, b, l, h, za, zb_, mat)
        else:
            g.box(l, h, a, b, za, zb_, mat)
    bx(s0, s0 + fw, zb, zt); bx(s1 - fw, s1, zb, zt)
    bx(s0 + fw, s1 - fw, zb, zb + fw); bx(s0 + fw, s1 - fw, zt - fw, zt)
    for m in mullions:
        bx(m - fw / 2, m + fw / 2, zb + fw, zt - fw, mid - 0.04, mid + 0.04)
    for t in transoms:
        bx(s0 + fw, s1 - fw, t - fw / 2, t + fw / 2, mid - 0.04, mid + 0.04)
    if axis == 'x':
        gg.box(s0 + fw, s1 - fw, mid - 0.004, mid + 0.004, zb + fw, zt - fw, glass, faces='-y+y')
    else:
        gg.box(mid - 0.004, mid + 0.004, s0 + fw, s1 - fw, zb + fw, zt - fw, glass, faces='-x+x')
    if sill:
        so = o - 0.07 if o < i else o + 0.07
        bx(s0 - 0.05, s1 + 0.05, zb - 0.045, zb, min(so, o), max(so, o))


# --------------------------------------------------------------------------- ambient occlusion -> COLOR_0
def _hemi(n):
    out = []
    for i in range(n):
        u = (i + 0.5) / n
        ph = i * 2.399963229728653
        r = math.sqrt(u); z = math.sqrt(1 - u)
        out.append((r * math.cos(ph), r * math.sin(ph), z))
    return out


NO_AO = ('glass', 'decal', 'emit_', 'screen_', 'collision')


def bake_ao(objs, occluders=None, ground_z=None, R=2.2, nrays=20, lo=0.32, power=1.0, extra=None):
    """Distance-limited AO baked into the 'Col' corner attribute (multiplied with existing tint)."""
    t0 = time.time()
    occluders = occluders or objs
    verts = []; polys = []
    for o in occluders:
        me = o.data; mw = o.matrix_world; base = len(verts)
        verts.extend(mw @ v.co for v in me.vertices)
        names = [m.name for m in me.materials]
        for p in me.polygons:
            if names[p.material_index].startswith(NO_AO):
                continue
            polys.append(tuple(base + i for i in p.vertices))
    if ground_z is not None:
        b = len(verts); s = 500.0
        verts.extend([Vector((-s, -s, ground_z)), Vector((s, -s, ground_z)), Vector((s, s, ground_z)), Vector((-s, s, ground_z))])
        polys.append((b, b + 1, b + 2, b + 3))
    bvh = BVHTree.FromPolygons(verts, polys, all_triangles=False, epsilon=0.0)
    dirs = _hemi(nrays)
    total = 0
    for o in objs:
        me = o.data; mw = o.matrix_world; m3 = mw.to_3x3()
        names = [m.name for m in me.materials]
        nloops = len(me.loops)
        cols = np.empty(nloops * 4, np.float32)
        me.color_attributes['Col'].data.foreach_get('color', cols)
        cols = cols.reshape(-1, 4)
        vco = [mw @ v.co for v in me.vertices]
        vno = [(m3 @ v.normal).normalized() for v in me.vertices]
        lv = np.empty(nloops, np.int32); me.loops.foreach_get('vertex_index', lv)
        cache = {}
        for p in me.polygons:
            if names[p.material_index].startswith(NO_AO):
                continue
            fn = (m3 @ p.normal).normalized(); fc = mw @ p.center
            for li in p.loop_indices:
                vi = int(lv[li])
                n = vno[vi] if p.use_smooth else fn
                key = (vi, int(n.x * 8), int(n.y * 8), int(n.z * 8))
                a = cache.get(key)
                if a is None:
                    pw = vco[vi]
                    tc = fc - pw
                    org = pw + n * 0.02 + (tc.normalized() * min(0.03, tc.length * 0.5) if tc.length > 1e-6 else Vector((0, 0, 0)))
                    t = n.orthogonal().normalized(); b = n.cross(t)
                    occ = 0.0
                    for dx, dy, dz in dirs:
                        d = t * dx + b * dy + n * dz
                        hit = bvh.ray_cast(org, d, R)
                        if hit[0] is not None:
                            occ += 1.0 - hit[3] / R
                    a = 1.0 - occ / nrays
                    a = lo + (1 - lo) * (a ** power)
                    if extra is not None:
                        a *= extra(pw, n)
                    cache[key] = a
                    total += 1
                cols[li, :3] *= a
        me.color_attributes['Col'].data.foreach_set('color', cols.reshape(-1))
        me.update()
    log(f'AO baked: {total} samples x {nrays} rays in {time.time() - t0:.1f}s')


# --------------------------------------------------------------------------- export
def export_glb(name, extra_spec=None, tex_size=1024, quality=82):
    sc = bpy.context.scene
    vl = bpy.context.view_layer
    for o in sc.objects:
        o.hide_set(False)
    bpy.ops.object.select_all(action='DESELECT')
    n = 0
    for cn in ('visual', 'collision', 'walk', 'markers'):
        for o in bpy.data.collections[cn].objects:
            o.select_set(True); n += 1
    raw = os.path.join(WORK, name + '_raw.glb')
    bpy.ops.export_scene.gltf(filepath=raw, export_format='GLB', export_yup=True, export_apply=True, export_extras=True,
                              use_selection=True, export_vertex_color='ACTIVE', export_all_vertex_colors=False,
                              export_active_vertex_color_when_no_material=True, export_cameras=False, export_lights=False,
                              export_animations=False, export_draco_mesh_compression_enable=False, export_tangents=False,
                              export_image_format='AUTO')
    out = os.path.join(MODELS, name + '.glb')
    opt_used = 'tools/optimize-glb.mjs'
    r = subprocess.run(['node', os.path.join(ROOT, 'tools', 'optimize-glb.mjs'), raw, out, '--tex', str(tex_size), '--q', str(quality)],
                       capture_output=True, text=True, cwd=os.path.join(ROOT, 'tools'))
    if r.returncode != 0:
        err = [l for l in r.stderr.strip().splitlines() if l.startswith('Error')] or r.stderr.strip().splitlines()[-1:]
        log('WARNING: tools/optimize-glb.mjs failed (%s) -> using tools/blender/station_optimize.mjs (same pipeline)' % ' '.join(err))
        opt_used = 'tools/blender/station_optimize.mjs (fallback, same pipeline; tools/optimize-glb.mjs failed: %s)' % ' '.join(err)
        r = subprocess.run(['node', os.path.join(HERE, 'station_optimize.mjs'), raw, out, '--tex', str(tex_size), '--q', str(quality)],
                           capture_output=True, text=True, cwd=os.path.join(ROOT, 'tools'))
        if r.returncode != 0:
            raise RuntimeError('optimisation failed: ' + r.stderr[-2000:])
    rep = json.loads(r.stdout.strip().splitlines()[-1])
    log('optimised', rep)
    info = inspect_glb(out)
    spec = {
        'asset': name, 'file': f'assets/models/buildings/{name}.glb',
        'units': 'metres', 'axes': 'game: x east, y up, z south; origin at parcel/structure centre, finished ground y=0',
        'heading_convention': 'heading_deg = rotation.y (deg) of an object whose forward is +Z: 0 south, 90 east, 180 north, -90 west',
        'door_convention': 'door_<id> origin on hinge axis at floor level, closed at rest; swing: rotation.y += open_angle (deg); lift: position.y += travel (m)',
        'triangles': rep['triangles'], 'file_kb': rep['ko'], 'bounds_size_xyz': rep['size'], 'node_count': rep['nodes'],
        'optimizer': opt_used, 'materials': info['materials'], 'textures': list(TEXLIST),
    }
    if extra_spec:
        spec.update(extra_spec)
    for k in ('doors', 'lights', 'anchors', 'spawns', 'floors', 'ramps', 'rooms', 'collision_count'):
        spec[k] = SPEC[k]
    spec['node_inventory'] = info['inventory']
    with open(os.path.join(MODELS, name + '.json'), 'w') as f:
        json.dump(spec, f, indent=1)
    return rep, info


def inspect_glb(path):
    d = open(path, 'rb').read()
    n = struct.unpack('<I', d[12:16])[0]
    j = json.loads(d[20:20 + n])
    inv = {}
    for nd in j.get('nodes', []):
        nm = nd.get('name', '')
        pre = nm.split('_')[0]
        key = pre if pre in ('col', 'floor', 'ramp', 'room', 'door', 'light', 'ix', 'spawn', 'nozzle', 'pump', 'price') else 'mesh'
        inv.setdefault(key, []).append(nm)
    inv2 = {}
    for k, v in inv.items():
        inv2[k] = v if k not in ('col', 'floor', 'ramp') else f'{len(v)} nodes ({k}_1 .. {k}_{len(v)})'
    col0 = sum(1 for m in j.get('meshes', []) for p in m['primitives'] if 'COLOR_0' in p['attributes'])
    prim = sum(len(m['primitives']) for m in j.get('meshes', []))
    mats = [m['name'] + ('' if m.get('alphaMode', 'OPAQUE') == 'OPAQUE' else ' [' + m['alphaMode'].lower() + ']') for m in j.get('materials', [])]
    return {'inventory': inv2, 'materials': mats, 'primitives': prim, 'primitives_with_color0': col0,
            'images': len(j.get('images', [])), 'extensions': j.get('extensionsUsed', [])}


# --------------------------------------------------------------------------- previews (Cycles CPU)
def preview_setup(ground=None, ground_z=0.0, size=260.0, road=None, water=None, ground_tint=None):
    """Preview-only helpers: world, sun, ground plane / road strip / water (never exported)."""
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6
    sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    sc.render.threads_mode = 'FIXED'; sc.render.threads = 3
    sc.render.resolution_x = 960; sc.render.resolution_y = 540
    sc.render.image_settings.file_format = 'PNG'
    sc.view_settings.view_transform = 'AgX'
    w = bpy.data.worlds.new('preview_world'); sc.world = w
    if w.node_tree is None or not len(w.node_tree.nodes):
        w.use_nodes = True
    pc = bpy.data.collections['preview']
    sun = bpy.data.lights.new('preview_sun', 'SUN'); sun.energy = 4.0; sun.angle = math.radians(1.5)
    so = bpy.data.objects.new('preview_sun', sun); pc.objects.link(so)
    so.rotation_euler = Vector((0.42, 0.62, -0.66)).to_track_quat('-Z', 'Y').to_euler()
    if ground:
        g = Geo()
        if ground not in MATS:
            mat_pbr(ground, ground, tile=2.5, arm_res=1024, tint=ground_tint)
        TEXLIST[:] = [t for t in TEXLIST if ground not in t]
        s = size / 2
        g.box(-s, s, -s, s, ground_z - 0.5, ground_z, ground, faces='+z')
        if road:
            if 'asphalt_02' not in MATS:
                mat_pbr('asphalt_02', 'asphalt_02', tile=3.0, arm_res=1024)
                TEXLIST[:] = [t for t in TEXLIST if 'asphalt_02' not in t]
            y0, y1 = road
            g.box(-s, s, y0, y1, ground_z, ground_z + 0.012, 'asphalt_02', faces='+z')
            for x in np.arange(-s, s, 9.0):
                g.box(x, x + 3.0, (y0 + y1) / 2 - 0.06, (y0 + y1) / 2 + 0.06, ground_z, ground_z + 0.016, '#yellow', faces='+z')
        g.build('preview_ground', coll='preview')
    if water is not None:
        mat_flat('preview_water', (0.05, 0.12, 0.14), rough=0.08, alpha=0.82)
        g = Geo(); s = size / 2
        g.add([(-s, -s, water), (s, -s, water), (s, s, water), (-s, s, water)], [(0, 1, 2, 3)], 'preview_water')
        g.build('preview_water', coll='preview')
    SPEC['nodes']['mesh'] = [n for n in SPEC['nodes'].get('mesh', []) if not n.startswith('preview')]


def person(x, y, z=0.0, rz=0.0, name='preview_person'):
    """1.8 m mannequin for scale (preview only)."""
    g = Geo()
    with g.at(x, y, z, rz=rz):
        g.cyl(-0.1, 0, 0, 0.9, 0.075, '#navy', n=8); g.cyl(0.1, 0, 0, 0.9, 0.075, '#navy', n=8)
        g.rbox(-0.2, 0.2, -0.11, 0.11, 0.88, 1.5, 0.08, '#orange', seg=2)
        g.cyl(-0.27, 0, 0.85, 1.48, 0.05, '#orange', n=6); g.cyl(0.27, 0, 0.85, 1.48, 0.05, '#orange', n=6)
        g.cyl(0, 0, 1.5, 1.57, 0.05, '#tan', n=6)
        g.sphere((0, 0, 1.69), 0.11, '#tan', n=10, m=6)
    return g.build(name, coll='preview')


def pickup(x, y, z=0.0, rz=0.0, name='preview_pickup', colr='#blue'):
    """5.3 m pickup proxy facing -Y at rz=0 (preview only)."""
    g = Geo()
    with g.at(x, y, z, rz=rz):
        g.rbox(-0.98, 0.98, -2.65, 2.65, 0.42, 1.12, 0.12, colr, seg=2, bevel=0.06)
        g.rbox(-0.9, 0.9, -1.25, 0.75, 1.1, 1.86, 0.15, colr, seg=2, bevel=0.1)
        g.box(-0.84, 0.84, -1.27, -1.2, 1.2, 1.74, '#black')
        g.box(-0.92, -0.86, -1.1, 0.6, 1.22, 1.72, '#black'); g.box(0.86, 0.92, -1.1, 0.6, 1.22, 1.72, '#black')
        g.box(-0.86, 0.86, 0.85, 2.55, 1.0, 1.14, '#dkgrey')
        for sx in (-1, 1):
            for wy in (-1.75, 1.6):
                g.rod((sx * 0.72, wy, 0.4), (sx * 1.0, wy, 0.4), 0.4, '#tyre', n=14)
                g.rod((sx * 1.0, wy, 0.4), (sx * 1.01, wy, 0.4), 0.24, '#galv', n=10)
        g.box(-0.95, 0.95, -2.72, -2.6, 0.45, 0.62, '#chrome'); g.box(-0.95, 0.95, 2.6, 2.72, 0.45, 0.62, '#chrome')
    return g.build(name, coll='preview')


_DBG = {}


def _dbg_mat(kind):
    cols = {'col': (1.0, 0.12, 0.1), 'floor': (0.1, 0.9, 0.2), 'ramp': (0.1, 0.4, 1.0), 'room': (1.0, 0.9, 0.1),
            'ix': (0.0, 0.9, 1.0), 'spawn': (1.0, 0.85, 0.0), 'light': (1.0, 1.0, 1.0)}
    if kind not in _DBG:
        m, nt, bsdf = _newmat('dbg_' + kind)
        c = cols[kind]
        bsdf.inputs['Base Color'].default_value = (*c, 1)
        bsdf.inputs['Emission Color'].default_value = (*c, 1)
        bsdf.inputs['Emission Strength'].default_value = 0.6 if kind in ('col', 'floor', 'ramp') else 3.0
        bsdf.inputs['Alpha'].default_value = 0.42 if kind in ('col', 'floor', 'ramp') else 1.0
        _DBG[kind] = m
    return _DBG[kind]


def _show_helpers(show):
    for cn in ('collision', 'walk', 'markers'):
        for o in bpy.data.collections[cn].objects:
            kind = o.name.split('_')[0]
            o.hide_render = (not show) or kind == 'room'
            if show and o.type == 'MESH' and kind in ('col', 'floor', 'ramp'):
                o.material_slots[0].link = 'OBJECT'
                o.material_slots[0].material = _dbg_mat(kind)
    pc = bpy.data.collections['preview']
    for o in list(pc.objects):
        if o.name.startswith('dbgmark'):
            bpy.data.objects.remove(o)
    if show:
        for o in bpy.data.collections['markers'].objects:
            kind = o.name.split('_')[0]
            if o.type != 'EMPTY' or kind not in ('ix', 'spawn', 'light'):
                continue
            g = Geo()
            MATS.setdefault('dbg_' + kind, {'kind': 'flat'}); _dbg_mat(kind)
            p = o.location
            if kind == 'spawn':
                with g.at(p.x, p.y, p.z, rz=math.degrees(o.rotation_euler.z)):
                    g.rod((0, 0.3, 0.15), (0, -0.25, 0.15), 0.05, 'dbg_spawn'); g.rod((0, -0.25, 0.15), (0, -0.6, 0.15), 0.16, 'dbg_spawn', r1=0.0)
            else:
                g.sphere((p.x, p.y, p.z), 0.1 if kind == 'ix' else 0.14, 'dbg_' + kind)
            g.build('dbgmark_' + o.name, coll='preview')


_NIGHT_LIGHTS = []


def render(name, loc, target, lens=24.0, night=False, cols=False, samples=32, exposure=0.0, hide=(), res=(960, 540), sun=4.0,
           lamps=None, ao=False):
    """Cycles preview. lamps: 0..1 factor for real lights at the light_<id> empties (default 1 at night, 0 by day)."""
    sc = bpy.context.scene
    pc = bpy.data.collections['preview']
    cam = bpy.data.objects.get('preview_cam')
    if cam is None:
        cam = bpy.data.objects.new('preview_cam', bpy.data.cameras.new('preview_cam')); pc.objects.link(cam)
    cam.data.lens = lens; cam.data.clip_start = 0.05; cam.data.clip_end = 3000
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    w = sc.world; nt = w.node_tree
    for n in list(nt.nodes):
        if n.type not in ('BACKGROUND', 'OUTPUT_WORLD'):
            nt.nodes.remove(n)
    bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    sun_ob = bpy.data.objects['preview_sun']
    for o in _NIGHT_LIGHTS:
        bpy.data.objects.remove(o)
    _NIGHT_LIGHTS.clear()
    if lamps is None:
        lamps = 1.0 if night else 0.0
    if lamps > 0:
        for o in bpy.data.collections['markers'].objects:
            if o.name.startswith('light_'):
                kind = 'SPOT' if o.get('type') == 'spot' else 'POINT'
                Lt = bpy.data.lights.new('nl', kind); Lt.color = tuple(o['color'])
                Lt.energy = 900.0 * o['intensity'] * (2.5 if kind == 'SPOT' else 1.0) * lamps
                Lt.shadow_soft_size = 0.12
                lo = bpy.data.objects.new('preview_nl_' + o.name, Lt); pc.objects.link(lo); lo.location = o.location
                if kind == 'SPOT':
                    d = o['direction']; Lt.spot_size = math.radians(o['angle_deg']); Lt.spot_blend = 0.5
                    lo.rotation_euler = Vector((d[0], -d[2], d[1])).to_track_quat('-Z', 'Y').to_euler()
                _NIGHT_LIGHTS.append(lo)
    if night:
        bg.inputs[0].default_value = (0.012, 0.02, 0.045, 1); bg.inputs[1].default_value = 1.0
        sun_ob.data.energy = 0.03; sun_ob.data.color = (0.6, 0.7, 1.0)
    elif ao:
        bg.inputs[0].default_value = (0.5, 0.6, 0.8, 1); bg.inputs[1].default_value = 1.0
        sun_ob.data.energy = 0.0
    else:
        sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'HOSEK_WILKIE'
        sky.sun_direction = Vector((-0.42, -0.62, 0.66)).normalized(); sky.turbidity = 2.6; sky.ground_albedo = 0.3
        nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.6
        sun_ob.data.energy = sun; sun_ob.data.color = (1.0, 0.95, 0.88)
    vl = bpy.context.view_layer
    if ao:
        m = bpy.data.materials.get('dbg_ao')
        if m is None:
            m, mnt, bsdf = _newmat('dbg_ao')
            at = mnt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'Col'
            em = mnt.nodes.new('ShaderNodeEmission')
            out = next(n for n in mnt.nodes if n.type == 'OUTPUT_MATERIAL')
            mnt.links.new(at.outputs['Color'], em.inputs['Color']); mnt.links.new(em.outputs[0], out.inputs['Surface'])
        vl.material_override = m
        hide = tuple(hide) + ('preview_ground', 'preview_person', 'preview_pickup', 'preview_water')
    else:
        vl.material_override = None
    sc.view_settings.view_transform = 'Standard' if ao else 'AgX'
    sc.view_settings.exposure = exposure
    sc.cycles.samples = 8 if ao else samples
    sc.render.resolution_x, sc.render.resolution_y = res
    _show_helpers(cols)
    hidden = []
    for o in sc.objects:
        if any(o.name.startswith(h) for h in hide) and not o.hide_render:
            o.hide_render = True; hidden.append(o)
    sc.render.filepath = os.path.join(PREV, name + '.png')
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    for o in hidden:
        o.hide_render = False
    log(f'render {name} {time.time() - t0:.1f}s')


def save_blend(name):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, name + '.blend'), copy=True)
