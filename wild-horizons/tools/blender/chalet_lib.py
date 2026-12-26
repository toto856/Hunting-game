# Wild Horizons — chalet: geometry / material / lightmap helpers (Blender 5.x, headless).
# Everything is built from parametric primitives collected in "Builder" objects, then turned
# into a few merged meshes (one per lightmap group) plus one object per moving part.
import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
CACHE = os.path.join(TOOLS, '.cache')
TEXDIR = os.path.join(CACHE, 'tex')
WORK = os.path.join(CACHE, 'chalet')
os.makedirs(WORK, exist_ok=True)
os.makedirs(os.path.join(WORK, 'tex'), exist_ok=True)

UA = {'User-Agent': 'asset-fetcher/1.0'}
TEX_URL = 'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{id}/{id}_{map}_1k.jpg'

# --------------------------------------------------------------------------------------------
# textures
# --------------------------------------------------------------------------------------------

def fetch_texture(tex_id, tmap):
    """Returns the cached path of a Poly Haven 1k map (downloads it once)."""
    path = os.path.join(TEXDIR, f'{tex_id}_{tmap}_1k.jpg')
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return path
    import urllib.request
    os.makedirs(TEXDIR, exist_ok=True)
    req = urllib.request.Request(TEX_URL.format(id=tex_id, map=tmap), headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r, open(path, 'wb') as f:
        f.write(r.read())
    return path


def sized_texture(tex_id, tmap, px):
    """Poly Haven map resized to px (kept in the work cache) -> path."""
    src = fetch_texture(tex_id, tmap)
    if px >= 1024:
        return src
    dst = os.path.join(WORK, 'tex', f'{tex_id}_{tmap}_{px}.jpg')
    if not os.path.exists(dst):
        from PIL import Image
        Image.open(src).convert('RGB').resize((px, px), Image.LANCZOS).save(dst, quality=92)
    return dst


def load_image(path, colorspace='sRGB'):
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


# --------------------------------------------------------------------------------------------
# materials
# --------------------------------------------------------------------------------------------
MATDEFS = {}      # name -> dict(params)
_MATCACHE = {}    # (name, lm) -> material
LM_IMAGES = {}    # lm group -> image


def defmat(name, **kw):
    MATDEFS[name] = kw


def lm_image(group, size=1024):
    if group not in LM_IMAGES:
        img = bpy.data.images.new('lm_' + group, size, size, alpha=False, float_buffer=False)
        img.colorspace_settings.name = 'Non-Color'
        px = np.ones((size, size, 4), dtype=np.float32)
        img.pixels.foreach_set(px.ravel())
        LM_IMAGES[group] = img
    return LM_IMAGES[group]


def _gltf_output_group():
    ng = bpy.data.node_groups.get('glTF Material Output')
    if ng is None:
        ng = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree')
        ng.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
    return ng


def get_mat(name, lm=None):
    """Material 'name' (variant bound to lightmap group lm, or without baked occlusion)."""
    key = (name, lm)
    if key in _MATCACHE:
        return _MATCACHE[key]
    d = MATDEFS[name]
    if d.get('nolm'):
        lm = None
        key = (name, None)
        if key in _MATCACHE:
            return _MATCACHE[key]
    mat = bpy.data.materials.new(name if lm is None else f'{name}__{lm}')
    try:
        mat.use_nodes = True
    except Exception:
        pass
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    color = d.get('color', (0.8, 0.8, 0.8))
    bsdf.inputs['Base Color'].default_value = (*color, 1.0)
    bsdf.inputs['Roughness'].default_value = d.get('rough', 0.6)
    bsdf.inputs['Metallic'].default_value = d.get('metal', 0.0)
    if 'ior_spec' in d:
        bsdf.inputs['Specular IOR Level'].default_value = d['ior_spec']
    px = d.get('px', 1024)
    tex = d.get('tex')
    if tex:
        img = load_image(sized_texture(tex, d.get('diff', 'diff'), px))
        tn = nodes.new('ShaderNodeTexImage')
        tn.image = img
        tn.location = (-700, 300)
        tint = d.get('tint')
        if tint:
            mix = nodes.new('ShaderNodeMix')
            mix.data_type = 'RGBA'
            mix.blend_type = 'MULTIPLY'
            mix.inputs[0].default_value = 1.0
            links.new(tn.outputs['Color'], mix.inputs[6])
            mix.inputs[7].default_value = (*tint, 1.0)
            links.new(mix.outputs[2], bsdf.inputs['Base Color'])
        else:
            links.new(tn.outputs['Color'], bsdf.inputs['Base Color'])
        if d.get('nor', True):
            npx = d.get('npx', px)
            nimg = load_image(sized_texture(tex, 'nor_gl', npx), 'Non-Color')
            nn = nodes.new('ShaderNodeTexImage')
            nn.image = nimg
            nn.location = (-700, -300)
            nm = nodes.new('ShaderNodeNormalMap')
            nm.inputs['Strength'].default_value = d.get('nstr', 1.0)
            links.new(nn.outputs['Color'], nm.inputs['Color'])
            links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
        if d.get('arm', True):
            apx = d.get('apx', d.get('npx', px))
            aimg = load_image(sized_texture(tex, 'arm', apx), 'Non-Color')
            an = nodes.new('ShaderNodeTexImage')
            an.image = aimg
            an.location = (-700, 0)
            sep = nodes.new('ShaderNodeSeparateColor')
            links.new(an.outputs['Color'], sep.inputs['Color'])
            links.new(sep.outputs['Green'], bsdf.inputs['Roughness'])
            if d.get('use_metal'):
                links.new(sep.outputs['Blue'], bsdf.inputs['Metallic'])
    elif d.get('image'):
        img = d['image'] if not isinstance(d['image'], str) else load_image(d['image'])
        tn = nodes.new('ShaderNodeTexImage')
        tn.image = img
        if d.get('nearest'):
            tn.interpolation = 'Closest'
        links.new(tn.outputs['Color'], bsdf.inputs['Base Color'])
        if d.get('image_nor'):
            nimg = d['image_nor'] if not isinstance(d['image_nor'], str) else load_image(d['image_nor'], 'Non-Color')
            nn = nodes.new('ShaderNodeTexImage')
            nn.image = nimg
            nm = nodes.new('ShaderNodeNormalMap')
            nm.inputs['Strength'].default_value = d.get('nstr', 1.0)
            links.new(nn.outputs['Color'], nm.inputs['Color'])
            links.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    if 'emit' in d:
        bsdf.inputs['Emission Color'].default_value = (*d['emit'], 1.0)
        bsdf.inputs['Emission Strength'].default_value = d.get('emit_strength', 1.0)
    if 'alpha' in d:
        bsdf.inputs['Alpha'].default_value = d['alpha']
        try:
            mat.surface_render_method = 'BLENDED'
        except Exception:
            pass
        mat.use_backface_culling = False
    else:
        mat.use_backface_culling = not d.get('double', False)
    if 'coat' in d:
        bsdf.inputs['Coat Weight'].default_value = d['coat']
        bsdf.inputs['Coat Roughness'].default_value = 0.08
    mat.diffuse_color = (*color, 1.0)
    if lm is not None:
        grp = nodes.new('ShaderNodeGroup')
        grp.node_tree = _gltf_output_group()
        grp.location = (300, -400)
        uvn = nodes.new('ShaderNodeUVMap')
        uvn.uv_map = 'lm'
        uvn.location = (-200, -600)
        ln = nodes.new('ShaderNodeTexImage')
        ln.name = 'lightmap'
        ln.image = lm_image(lm)
        ln.location = (0, -600)
        links.new(uvn.outputs['UV'], ln.inputs['Vector'])
        links.new(ln.outputs['Color'], grp.inputs['Occlusion'])
        nodes.active = ln
    mat['wh_base'] = name
    _MATCACHE[key] = mat
    return mat


# --------------------------------------------------------------------------------------------
# collections
# --------------------------------------------------------------------------------------------

def collection(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


def link(obj, coll):
    collection(coll).objects.link(obj)
    return obj


# --------------------------------------------------------------------------------------------
# geometry builder
# --------------------------------------------------------------------------------------------
FACE_KEYS = ('-x', '+x', '-y', '+y', '-z', '+z')


class Builder:
    """Accumulates faces; finish() makes one mesh object (optionally with a lightmap UV set)."""
    all = []
    occluders = []          # axis-aligned opaque static boxes: (x0,y0,z0,x1,y1,z1)

    def __init__(self, name, lm=None, static=True, coll='chalet'):
        self.name = name
        self.lm = lm
        self.static = static
        self.coll = coll
        self.verts = []
        self.faces = []          # tuples of vertex indices
        self.fmat = []           # material slot per face
        self.fsmooth = []
        self.fuv = []            # per face: list of (u, v)
        self.fchart = []         # per face: chart id
        self.fluv = []           # per face: list of (a, b) metres inside its chart
        self.fcull = []          # per face: None or (axis, sign, c, a0, a1, b0, b1)
        self.mats = []           # slot -> material name
        self.nchart = 0
        self.obj = None
        Builder.all.append(self)

    # -- low level ---------------------------------------------------------------------------
    def slot(self, mat):
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def new_chart(self):
        self.nchart += 1
        return self.nchart - 1

    def _uv_for(self, pts, mat, grain=None, n=None, uvoff=(0.0, 0.0)):
        """Planar metre-space projection -> (texture uv list, chart coords list)."""
        d = MATDEFS[mat]
        size = d.get('size', 1.0)
        if isinstance(size, (int, float)):
            size = (size, size)
        p = [Vector(q) for q in pts]
        if n is None:
            n = Vector((0, 0, 0))
            for i in range(len(p)):
                a, b = p[i], p[(i + 1) % len(p)]
                n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
            if n.length < 1e-12:
                n = Vector((0, 0, 1))
            n.normalize()
        up = Vector((0, 0, 1))
        if abs(n.z) > 0.999:
            ud = Vector((1, 0, 0))
            vd = Vector((0, 1, 0))
        else:
            ud = up.cross(n)
            ud.normalize()
            vd = n.cross(ud)
        # grain: world direction the wood grain / plank length must follow
        if grain is not None:
            g = Vector(grain)
            g = g - n * g.dot(n)
            if g.length > 1e-6:
                g.normalize()
                o = n.cross(g)
                if d.get('g', 'v') == 'v':
                    ud, vd = -o, g
                else:
                    ud, vd = g, o
        luv = [(q.dot(ud), q.dot(vd)) for q in p]
        uv = [((a + uvoff[0]) / size[0], (b + uvoff[1]) / size[1]) for a, b in luv]
        return uv, luv

    def face(self, pts, mat, grain=None, smooth=False, chart=None, luv=None, uv=None, cull=None,
             vidx=None, uvoff=(0.0, 0.0)):
        """Adds one planar polygon (counter-clockwise seen from outside)."""
        if vidx is None:
            base = len(self.verts)
            self.verts.extend([tuple(q) for q in pts])
            vidx = tuple(range(base, base + len(pts)))
        if uv is None or luv is None:
            uv2, luv2 = self._uv_for(pts, mat, grain, uvoff=uvoff)
            uv = uv if uv is not None else uv2
            luv = luv if luv is not None else luv2
        if chart is None:
            chart = self.new_chart()
        self.faces.append(tuple(vidx))
        self.fmat.append(self.slot(mat))
        self.fsmooth.append(smooth)
        self.fuv.append(uv)
        self.fchart.append(chart)
        self.fluv.append(luv)
        self.fcull.append(cull)

    # -- primitives --------------------------------------------------------------------------
    def box(self, x0, y0, z0, x1, y1, z1, mat, mats=None, skip='', grain=None, rotz=0.0, bevel=0.0,
            occ=None, M=None, uvoff=(0.0, 0.0)):
        """Axis-aligned box (optional rotation about its vertical centre axis, or full matrix M).
        mats: {'+x': name, ...} per-face override; skip: face keys to omit, e.g. '-z+y'.
        grain: None | 'x' | 'y' | 'z' | 'long' (wood direction)."""
        if x1 < x0:
            x0, x1 = x1, x0
        if y1 < y0:
            y0, y1 = y1, y0
        if z1 < z0:
            z0, z1 = z1, z0
        mats = mats or {}
        cx, cy, cz = (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2
        hx, hy, hz = (x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2
        T = Matrix.Translation((cx, cy, cz))
        if M is not None:
            T = M
        elif rotz:
            T = T @ Matrix.Rotation(math.radians(rotz), 4, 'Z')
        axis_aligned = (M is None and not rotz)
        if grain == 'long':
            grain = 'x' if hx >= hy and hx >= hz else ('y' if hy >= hz else 'z')
        gvec = None
        if grain:
            gl = {'x': Vector((1, 0, 0)), 'y': Vector((0, 1, 0)), 'z': Vector((0, 0, 1))}[grain]
            gvec = (T.to_3x3() @ gl)
        b = min(bevel, hx * 0.9, hy * 0.9, hz * 0.9) if bevel else 0.0
        h = (hx, hy, hz)

        def tp(p):
            return tuple(T @ Vector(p))

        def addf(local_pts, key, cull=None):
            m = mats.get(key, mat)
            if m is None:
                return
            self.face([tp(p) for p in local_pts], m, grain=gvec, cull=cull, uvoff=uvoff)

        # main faces
        for ai in range(3):
            for s in (-1, 1):
                key = ('-' if s < 0 else '+') + 'xyz'[ai]
                if key in skip:
                    continue
                bi, ci = (ai + 1) % 3, (ai + 2) % 3
                hb, hc = h[bi] - b, h[ci] - b
                pts = []
                for sb, sc in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    p = [0.0, 0.0, 0.0]
                    p[ai] = s * h[ai]
                    p[bi] = sb * hb
                    p[ci] = sc * hc
                    pts.append(p)
                if s < 0:
                    pts.reverse()
                cull = None
                if axis_aligned and self.static:
                    c = (cx, cy, cz)
                    cull = (ai, s, c[ai] + s * h[ai], c[bi] - hb, c[bi] + hb, c[ci] - hc, c[ci] + hc)
                addf(pts, key, cull)
        if b > 0:
            # 12 edge chamfers + 8 corner triangles (take the material of the adjoining main face)
            for ai in range(3):           # edge direction
                bi, ci = (ai + 1) % 3, (ai + 2) % 3
                for sb in (-1, 1):
                    for sc in (-1, 1):
                        kb = ('-' if sb < 0 else '+') + 'xyz'[bi]
                        kc = ('-' if sc < 0 else '+') + 'xyz'[ci]
                        if kb in skip and kc in skip:
                            continue
                        key = kb if kb not in skip else kc
                        if 'z' in kc and kc not in skip:
                            key = kc
                        if 'z' in kb and kb not in skip:
                            key = kb
                        pts = []
                        for sa, onb in ((-1, True), (1, True), (1, False), (-1, False)):
                            p = [0.0, 0.0, 0.0]
                            p[ai] = sa * (h[ai] - b)
                            if onb:
                                p[bi] = sb * h[bi]
                                p[ci] = sc * (h[ci] - b)
                            else:
                                p[bi] = sb * (h[bi] - b)
                                p[ci] = sc * h[ci]
                            pts.append(p)
                        if sb * sc > 0:
                            pts.reverse()
                        addf(pts, key)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for sz in (-1, 1):
                        keys = [('-' if sx < 0 else '+') + 'x', ('-' if sy < 0 else '+') + 'y', ('-' if sz < 0 else '+') + 'z']
                        if all(k in skip for k in keys):
                            continue
                        key = next(k for k in reversed(keys) if k not in skip)
                        pts = [[sx * hx, sy * (hy - b), sz * (hz - b)],
                               [sx * (hx - b), sy * hy, sz * (hz - b)],
                               [sx * (hx - b), sy * (hy - b), sz * hz]]
                        if sx * sy * sz < 0:
                            pts.reverse()
                        addf(pts, key)
        if occ is None:
            occ = (self.static and axis_aligned and not skip and MATDEFS[mat].get('opaque', True)
                   and all(v is not None and MATDEFS[v].get('opaque', True) for v in mats.values()))
        if occ and axis_aligned:
            Builder.occluders.append((x0 + b, y0 + b, z0 + b, x1 - b, y1 - b, z1 - b))

    def obox(self, p0, p1, w, h, mat, roll=0.0, **kw):
        """Beam from p0 to p1 (centre line) with section w (horizontal) x h; grain along the beam."""
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        L = d.length
        zax = d.normalized()
        ref = Vector((0, 0, 1)) if abs(zax.z) < 0.999 else Vector((1, 0, 0))
        xax = ref.cross(zax)
        xax.normalize()
        yax = zax.cross(xax)
        R = Matrix((xax, yax, zax)).transposed().to_4x4()
        if roll:
            R = R @ Matrix.Rotation(math.radians(roll), 4, 'Z')
        M = Matrix.Translation((p0 + p1) / 2) @ R
        self.box(-w / 2, -h / 2, -L / 2, w / 2, h / 2, L / 2, mat, M=M, grain='z', **kw)

    def prism(self, poly, axis, c0, c1, mat, mats=None, skip=(), grain=None, side_grain=None):
        """Extrudes a convex 2D polygon (counter-clockwise in its plane) along an axis.
        axis 'x': poly is (y, z); 'y': poly is (x, z); 'z': poly is (x, y).
        mats keys: side index (int) or 'cap0' / 'cap1'."""
        mats = mats or {}
        if c1 < c0:
            c0, c1 = c1, c0

        def P(a, b, c):
            if axis == 'x':
                return (c, a, b)
            if axis == 'y':
                return (a, c, b)
            return (a, b, c)
        # orientation: for axis x (y,z) ccw -> normal +x ; axis y (x,z) ccw -> normal -y ; axis z -> +z
        flip = (axis == 'y')
        n = len(poly)
        gv = None
        if grain:
            gv = {'x': (1, 0, 0), 'y': (0, 1, 0), 'z': (0, 0, 1)}[grain] if isinstance(grain, str) else grain
        if 'cap1' not in skip:
            pts = [P(a, b, c1) for a, b in poly]
            if flip:
                pts.reverse()
            m = mats.get('cap1', mat)
            if m:
                self.face(pts, m, grain=gv)
        if 'cap0' not in skip:
            pts = [P(a, b, c0) for a, b in poly]
            if not flip:
                pts.reverse()
            m = mats.get('cap0', mat)
            if m:
                self.face(pts, m, grain=gv)
        axv = {'x': (1, 0, 0), 'y': (0, 1, 0), 'z': (0, 0, 1)}[axis]
        for i in range(n):
            if i in skip:
                continue
            a0, b0 = poly[i]
            a1, b1 = poly[(i + 1) % n]
            pts = [P(a0, b0, c0), P(a1, b1, c0), P(a1, b1, c1), P(a0, b0, c1)]
            if flip:
                pts.reverse()
            m = mats.get(i, mat)
            if m:
                sg = side_grain if side_grain is not None else (gv if gv is not None else None)
                self.face(pts, m, grain=sg)

    def cyl(self, p0, p1, r, mat, n=12, caps=(True, True), r1=None, cap_mat=None, smooth=True, grain_len=True):
        """Cylinder / cone frustum between two points (r at p0, r1 at p1)."""
        p0, p1 = Vector(p0), Vector(p1)
        if r1 is None:
            r1 = r
        d = p1 - p0
        L = d.length
        zax = d.normalized()
        ref = Vector((0, 0, 1)) if abs(zax.z) < 0.999 else Vector((1, 0, 0))
        xax = ref.cross(zax).normalized()
        yax = zax.cross(xax)
        base = len(self.verts)
        ring0, ring1 = [], []
        for i in range(n):
            a = 2 * math.pi * i / n
            dirv = xax * math.cos(a) + yax * math.sin(a)
            self.verts.append(tuple(p0 + dirv * r))
            self.verts.append(tuple(p1 + dirv * r1))
            ring0.append(base + 2 * i)
            ring1.append(base + 2 * i + 1)
        dsz = MATDEFS[mat].get('size', 1.0)
        if isinstance(dsz, (int, float)):
            dsz = (dsz, dsz)
        chart = self.new_chart()
        circ = 2 * math.pi * max(r, r1)
        gv = MATDEFS[mat].get('g', 'v')
        for i in range(n):
            j = (i + 1) % n
            u0, u1 = circ * i / n, circ * (i + 1) / n
            luv = [(u0, 0.0), (u1, 0.0), (u1, L), (u0, L)]
            if gv == 'v' or not grain_len:
                uv = [(a / dsz[0], b / dsz[1]) for a, b in luv]
            else:
                uv = [(b / dsz[0], a / dsz[1]) for a, b in luv]
            self.face(None, mat, smooth=smooth, chart=chart, luv=luv, uv=uv,
                      vidx=(ring0[i], ring0[j], ring1[j], ring1[i]))
        cm = cap_mat or mat
        csz = MATDEFS[cm].get('size', 1.0)
        if isinstance(csz, (int, float)):
            csz = (csz, csz)
        for ci, (ring, rr, flip) in enumerate(((ring0, r, True), (ring1, r1, False))):
            if not caps[ci] or rr <= 1e-6:
                continue
            luv = [(rr + rr * math.cos(2 * math.pi * i / n), rr + rr * math.sin(2 * math.pi * i / n)) for i in range(n)]
            uv = [(a / csz[0], b / csz[1]) for a, b in luv]
            idx = list(ring)
            if flip:
                idx.reverse()
                luv = list(reversed(luv))
                uv = list(reversed(uv))
            if MATDEFS[cm].get('capfit'):
                uv = [(a / (2 * rr), b / (2 * rr)) for a, b in luv]
            self.face(None, cm, chart=self.new_chart(), luv=luv, uv=uv, vidx=tuple(idx))

    def sphere(self, c, r, mat, nu=10, nv=6, sz=1.0):
        c = Vector(c)
        base = len(self.verts)
        for j in range(nv + 1):
            ph = math.pi * j / nv
            for i in range(nu):
                th = 2 * math.pi * i / nu
                self.verts.append((c.x + r * math.sin(ph) * math.cos(th), c.y + r * math.sin(ph) * math.sin(th),
                                   c.z + r * sz * math.cos(ph)))
        chart = self.new_chart()
        for j in range(nv):
            for i in range(nu):
                i2 = (i + 1) % nu
                a = base + j * nu + i
                b = base + j * nu + i2
                cc = base + (j + 1) * nu + i2
                dd = base + (j + 1) * nu + i
                k = r * 0.6
                la, ld, lc, lb = (i * k, j * k), (i * k, (j + 1) * k), ((i + 1) * k, (j + 1) * k), ((i + 1) * k, j * k)
                if j == 0:
                    self.face(None, mat, smooth=True, chart=chart, luv=[la, ld, lc], uv=[la, ld, lc], vidx=(a, dd, cc))
                elif j == nv - 1:
                    self.face(None, mat, smooth=True, chart=chart, luv=[la, ld, lb], uv=[la, ld, lb], vidx=(a, dd, b))
                else:
                    self.face(None, mat, smooth=True, chart=chart, luv=[la, ld, lc, lb], uv=[la, ld, lc, lb], vidx=(a, dd, cc, b))

    def quad(self, p0, p1, p2, p3, mat, uvfit=False, grain=None):
        """Quad (ccw). uvfit: map the image 0..1 onto p0(0,0) p1(1,0) p2(1,1) p3(0,1)."""
        uv = [(0, 0), (1, 0), (1, 1), (0, 1)] if uvfit else None
        self.face([p0, p1, p2, p3], mat, uv=uv, grain=grain)

    def inner_box(self, x0, y0, z0, x1, y1, z1, mat, top=False):
        """Inward-facing open-topped box (sink bowl, drawer, firebox)."""
        c = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        fs = [(0, 1, 2, 3), (4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3)]
        if top:
            fs.append((7, 6, 5, 4))
        for f in fs:
            self.face([c[i] for i in f], mat)

    # -- finishing ---------------------------------------------------------------------------
    def cull_hidden(self):
        if not self.static or not Builder.occluders:
            return 0
        occ = np.array(Builder.occluders, dtype=np.float64)
        keep = np.ones(len(self.faces), dtype=bool)
        idx = [i for i, c in enumerate(self.fcull) if c is not None]
        eps = 0.002
        for i in idx:
            ai, s, c, a0, a1, b0, b1 = self.fcull[i]
            bi, ci = (ai + 1) % 3, (ai + 2) % 3
            cc = c + s * 0.001
            m = (occ[:, ai] <= cc) & (occ[:, ai + 3] >= cc) & \
                (occ[:, bi] <= a0 + eps) & (occ[:, bi + 3] >= a1 - eps) & \
                (occ[:, ci] <= b0 + eps) & (occ[:, ci + 3] >= b1 - eps)
            if m.any():
                keep[i] = False
        n = int((~keep).sum())
        if n:
            for name in ('faces', 'fmat', 'fsmooth', 'fuv', 'fchart', 'fluv', 'fcull'):
                arr = getattr(self, name)
                setattr(self, name, [v for v, k in zip(arr, keep) if k])
        return n

    def pack_lightmap(self, size=1024):
        """Shelf-packs one rectangle per chart; returns per-face uv lists and the density (px/m)."""
        nch = self.nchart
        mn = np.full((nch, 2), 1e9)
        mx = np.full((nch, 2), -1e9)
        used = np.zeros(nch, dtype=bool)
        for ch, luv in zip(self.fchart, self.fluv):
            a = np.array(luv)
            mn[ch] = np.minimum(mn[ch], a.min(axis=0))
            mx[ch] = np.maximum(mx[ch], a.max(axis=0))
            used[ch] = True
        ext = np.where(used[:, None], mx - mn, 0.0)
        rot = ext[:, 1] > ext[:, 0]          # lay long side horizontally
        w = np.where(rot, ext[:, 1], ext[:, 0])
        h = np.where(rot, ext[:, 0], ext[:, 1])
        ids = [i for i in range(nch) if used[i]]

        def try_pack(rho):
            W = np.maximum(2, np.ceil(w * rho)).astype(int)
            H = np.maximum(2, np.ceil(h * rho)).astype(int)
            W = np.minimum(W, size - 6)
            pad = np.where(np.maximum(W, H) > 12, 2, 1)
            order = sorted(ids, key=lambda i: -(H[i] + 2 * pad[i]))
            x = y = 0
            rowh = 0
            pos = {}
            for i in order:
                bw, bh = W[i] + 2 * pad[i], H[i] + 2 * pad[i]
                if x + bw > size:
                    x = 0
                    y += rowh
                    rowh = 0
                if y + bh > size:
                    return None
                pos[i] = (x + pad[i], y + pad[i], W[i], H[i])
                x += bw
                rowh = max(rowh, bh)
            return pos
        lo, hi = 1.0, 400.0
        best = None
        for _ in range(22):
            mid = (lo + hi) / 2
            p = try_pack(mid)
            if p is not None:
                best, lo = (p, mid), mid
            else:
                hi = mid
        pos, rho = best
        out = []
        for ch, luv in zip(self.fchart, self.fluv):
            px, py, W, H = pos[ch]
            e0 = max(ext[ch][1] if rot[ch] else ext[ch][0], 1e-6)
            e1 = max(ext[ch][0] if rot[ch] else ext[ch][1], 1e-6)
            uvs = []
            for a, b in luv:
                a -= mn[ch][0]
                b -= mn[ch][1]
                if rot[ch]:
                    a, b = b, a
                # keep samples half a texel inside the rectangle
                u = px + 0.5 + (a / e0) * (W - 1)
                v = py + 0.5 + (b / e1) * (H - 1)
                uvs.append((u / size, v / size))
            out.append(uvs)
        return out, rho

    def finish(self, origin=None):
        culled = self.cull_hidden()
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.verts, [], self.faces)
        mesh.polygons.foreach_set('material_index', self.fmat)
        mesh.polygons.foreach_set('use_smooth', self.fsmooth)
        uvl = mesh.uv_layers.new(name='UVMap')
        flat = [c for f in self.fuv for uv in f for c in uv]
        uvl.data.foreach_set('uv', flat)
        rho = None
        if self.lm:
            luvs, rho = self.pack_lightmap()
            l2 = mesh.uv_layers.new(name='lm')
            l2.data.foreach_set('uv', [c for f in luvs for uv in f for c in uv])
            mesh.uv_layers.active = uvl
            uvl.active_render = True
        for m in self.mats:
            mesh.materials.append(get_mat(m, self.lm))
        mesh.update()
        mesh.validate(verbose=False)
        obj = bpy.data.objects.new(self.name, mesh)
        link(obj, self.coll)
        if origin is not None:
            o = Vector(origin)
            mesh.transform(Matrix.Translation(-o))
            obj.location = o
        self.obj = obj
        self.rho = rho
        self.culled = culled
        return obj

    def tri_count(self):
        return sum(len(f) - 2 for f in self.faces)


# --------------------------------------------------------------------------------------------
# game helper objects
# --------------------------------------------------------------------------------------------
_unit_cube = None


def unit_cube():
    global _unit_cube
    if _unit_cube is None:
        me = bpy.data.meshes.new('collision_cube')
        v = [(-.5, -.5, -.5), (.5, -.5, -.5), (.5, .5, -.5), (-.5, .5, -.5), (-.5, -.5, .5), (.5, -.5, .5), (.5, .5, .5), (-.5, .5, .5)]
        f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        me.from_pydata(v, [], f)
        me.materials.append(get_mat('collision'))
        me.update()
        _unit_cube = me
    return _unit_cube


def cube_node(name, x0, y0, z0, x1, y1, z1, rotz=0.0, props=None, coll='collision'):
    """Scaled unit cube (-0.5..0.5) node; rotation about the vertical axis only."""
    obj = bpy.data.objects.new(name, unit_cube())
    obj.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    obj.scale = (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
    if rotz:
        obj.rotation_euler = (0, 0, math.radians(rotz))
    for k, v in (props or {}).items():
        obj[k] = v
    link(obj, coll)
    return obj


def ramp_node(name, lo, hi, width, thick=0.12, props=None, coll='collision'):
    """Inclined cube whose top face runs from the low edge centre 'lo' to the high edge centre 'hi'."""
    lo, hi = Vector(lo), Vector(hi)
    d = hi - lo
    L = d.length
    obj = bpy.data.objects.new(name, unit_cube())
    xax = d.normalized()
    yax = Vector((0, 0, 1)).cross(xax).normalized()
    zax = xax.cross(yax)
    R = Matrix((xax, yax, zax)).transposed()
    c = (lo + hi) / 2 - zax * (thick / 2)
    obj.matrix_world = Matrix.Translation(c) @ R.to_4x4() @ Matrix.Diagonal((L, width, thick, 1.0))
    for k, v in (props or {}).items():
        obj[k] = v
    link(obj, coll)
    return obj


def empty(name, loc, rot=(0, 0, 0), props=None, coll='markers', size=0.15, display='PLAIN_AXES'):
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = display
    obj.empty_display_size = size
    obj.location = loc
    obj.rotation_euler = [math.radians(a) for a in rot]
    for k, v in (props or {}).items():
        obj[k] = v
    link(obj, coll)
    return obj


def facing_rot(direction):
    """Euler Z (degrees) so that the empty's local -Y points along 'direction' (x, y)."""
    dx, dy = direction[0], direction[1]
    return math.degrees(math.atan2(dx, -dy))


def to_game(p):
    """Blender (x east, y north, z up) -> game (x east, y up, z south)."""
    return [round(p[0], 3), round(p[2], 3), round(-p[1], 3)]
