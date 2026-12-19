"""Cutaway film engine: procedural geometry, headless OpenGL (EGL/llvmpipe) renderer,
camera paths, ASS subtitles and FFmpeg encoding. Every frame is drawn by this code."""
import math, os, subprocess, sys, time
from contextlib import contextmanager
import numpy as np
import moderngl

FLOATS = 12  # pos3 normal3 color3 mat spec emissive

# ----------------------------------------------------------------- math helpers
def v3(*a):
    return np.array(a[0] if len(a) == 1 else a, dtype=np.float64)

def translate(x, y, z):
    m = np.eye(4); m[:3, 3] = (x, y, z); return m

def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4); m[0, 0] = c; m[0, 2] = s; m[2, 0] = -s; m[2, 2] = c; return m

def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4); m[1, 1] = c; m[1, 2] = -s; m[2, 1] = s; m[2, 2] = c; return m

def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4); m[0, 0] = c; m[0, 1] = -s; m[1, 0] = s; m[1, 1] = c; return m

def scale(x, y, z):
    return np.diag([x, y, z, 1.0])

def look_at(eye, tgt, up=(0, 1, 0)):
    eye, tgt, up = v3(eye), v3(tgt), v3(up)
    f = tgt - eye; f /= np.linalg.norm(f)
    s = np.cross(f, up); s /= np.linalg.norm(s)
    u = np.cross(s, f)
    m = np.eye(4)
    m[0, :3] = s; m[1, :3] = u; m[2, :3] = -f
    m[:3, 3] = -m[:3, :3] @ eye
    return m

def perspective(fovy_deg, aspect, near, far):
    f = 1 / math.tan(math.radians(fovy_deg) / 2)
    m = np.zeros((4, 4))
    m[0, 0] = f / aspect; m[1, 1] = f
    m[2, 2] = (far + near) / (near - far); m[2, 3] = 2 * far * near / (near - far)
    m[3, 2] = -1
    return m

def ortho(l, r, b, t, n, f):
    m = np.eye(4)
    m[0, 0] = 2 / (r - l); m[1, 1] = 2 / (t - b); m[2, 2] = -2 / (f - n)
    m[0, 3] = -(r + l) / (r - l); m[1, 3] = -(t + b) / (t - b); m[2, 3] = -(f + n) / (f - n)
    return m

def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)

def smoother(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * x * (x * (x * 6 - 15) + 10)

def ramp(t, a, b):
    return smoother((t - a) / (b - a)) if b > a else float(t >= b)

def hexcol(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

# material ids (mirrored in the shader)
MATTE, GLOSS, METAL, GLASS, WOOD, TILE, WATER, GRASS, EMIT, FACADE, CONCRETE, FABRIC, SAND, CLOUD, ROCK, SCREEN = range(16)

# ----------------------------------------------------------------- geometry
class Builder:
    def __init__(self):
        self.chunks = []
        self.stack = [np.eye(4)]

    @contextmanager
    def xf(self, m):
        self.stack.append(self.stack[-1] @ m)
        try:
            yield
        finally:
            self.stack.pop()

    def _emit(self, pos, nrm, col, mat, spec, em):
        M = self.stack[-1]
        p = pos @ M[:3, :3].T + M[:3, 3]
        N = np.linalg.inv(M[:3, :3]).T
        n = nrm @ N.T
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        k = len(p)
        a = np.empty((k, FLOATS), np.float32)
        a[:, 0:3] = p; a[:, 3:6] = n
        col = np.asarray(col, np.float32)
        a[:, 6:9] = col if col.ndim == 1 else col
        a[:, 9] = mat; a[:, 10] = spec; a[:, 11] = em
        self.chunks.append(a)

    def tris(self, P, col, mat=MATTE, spec=0.15, em=0.0, smooth_n=None):
        """P: (n,3,3) triangles (ccw). flat normals unless smooth_n (n,3,3) given."""
        P = np.asarray(P, np.float64).reshape(-1, 3, 3)
        if smooth_n is None:
            n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
            N = np.repeat(n[:, None, :], 3, axis=1)
        else:
            N = np.asarray(smooth_n, np.float64).reshape(-1, 3, 3)
        self._emit(P.reshape(-1, 3), N.reshape(-1, 3), col, mat, spec, em)

    def quad(self, a, b, c, d, col, **kw):
        self.tris([[a, b, c], [a, c, d]], col, **kw)

    def box(self, c, s, col, mat=MATTE, spec=0.15, em=0.0, faces='all'):
        cx, cy, cz = c; hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
        x0, x1, y0, y1, z0, z1 = cx - hx, cx + hx, cy - hy, cy + hy, cz - hz, cz + hz
        F = {
            '+x': [(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)],
            '-x': [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)],
            '+y': [(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)],
            '-y': [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
            '+z': [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
            '-z': [(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)],
        }
        T = []
        for k, q in F.items():
            if faces != 'all' and k not in faces:
                continue
            a, b, cc, d = q
            T += [[a, b, cc], [a, cc, d]]
        self.tris(T, col, mat, spec, em)

    def boxmm(self, mn, mx, col, mat=MATTE, spec=0.15, em=0.0, faces='all'):
        mn, mx = v3(mn), v3(mx)
        self.box((mn + mx) / 2, mx - mn, col, mat, spec, em, faces)

    def cyl(self, c, r, h, col, axis='y', seg=20, mat=MATTE, spec=0.2, em=0.0, r2=None, caps=True):
        r2 = r if r2 is None else r2
        ang = np.linspace(0, 2 * np.pi, seg + 1)
        ca, sa = np.cos(ang), np.sin(ang)
        T, N = [], []
        slope = (r - r2) / h
        for i in range(seg):
            p00 = (r * ca[i], -h / 2, r * sa[i]); p01 = (r * ca[i + 1], -h / 2, r * sa[i + 1])
            p10 = (r2 * ca[i], h / 2, r2 * sa[i]); p11 = (r2 * ca[i + 1], h / 2, r2 * sa[i + 1])
            n0 = (ca[i], slope, sa[i]); n1 = (ca[i + 1], slope, sa[i + 1])
            T += [[p00, p11, p01], [p00, p10, p11]]
            N += [[n0, n1, n1], [n0, n0, n1]]
            if caps:
                T += [[(0, h / 2, 0), p11, p10], [(0, -h / 2, 0), p00, p01]]
                N += [[(0, 1, 0)] * 3, [(0, -1, 0)] * 3]
        T = np.array(T, np.float64); N = np.array(N, np.float64)
        R = np.eye(4)
        if axis == 'x': R = rot_z(-np.pi / 2)
        if axis == 'z': R = rot_x(np.pi / 2)
        with self.xf(translate(*c) @ R):
            self.tris(T, col, mat, spec, em, smooth_n=N)

    def sphere(self, c, r, col, seg=16, mat=MATTE, spec=0.2, em=0.0, sy=1.0, hemi=False):
        th = np.linspace(0, np.pi / (2 if hemi else 1), seg // (2 if hemi else 1) + 1)
        ph = np.linspace(0, 2 * np.pi, seg + 1)
        T, N = [], []
        def P(t, p):
            return (math.sin(t) * math.cos(p), math.cos(t), math.sin(t) * math.sin(p))
        for i in range(len(th) - 1):
            for j in range(seg):
                a, b, cc, d = P(th[i], ph[j]), P(th[i], ph[j + 1]), P(th[i + 1], ph[j + 1]), P(th[i + 1], ph[j])
                T += [[a, b, cc], [a, cc, d]]; N += [[a, b, cc], [a, cc, d]]
        T = np.array(T) * r; N = np.array(N)
        with self.xf(translate(*c) @ scale(1, sy, 1)):
            self.tris(T, col, mat, spec, em, smooth_n=N)

    def extrude(self, poly, y0, y1, col, mat=MATTE, spec=0.15, em=0.0, top=True, bottom=True):
        """poly: list of (x,z) ccw seen from above. Fan-triangulated caps (convex polys)."""
        poly = list(poly); n = len(poly)
        T = []
        for i in range(n):
            (ax, az), (bx, bz) = poly[i], poly[(i + 1) % n]
            T += [[(ax, y0, az), (ax, y1, az), (bx, y1, bz)], [(ax, y0, az), (bx, y1, bz), (bx, y0, bz)]]
        for i in range(1, n - 1):
            a, b, c = poly[0], poly[i], poly[i + 1]
            if top: T.append([(a[0], y1, a[1]), (c[0], y1, c[1]), (b[0], y1, b[1])])
            if bottom: T.append([(a[0], y0, a[1]), (b[0], y0, b[1]), (c[0], y0, c[1])])
        T = np.array(T, np.float64)
        # fix winding so normals point outward (works for convex)
        cen = np.array([np.mean([p[0] for p in poly]), (y0 + y1) / 2, np.mean([p[1] for p in poly])])
        nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        out = (T.mean(axis=1) - cen)
        flip = (nrm * out).sum(1) < 0
        T[flip] = T[flip][:, ::-1]
        self.tris(T, col, mat, spec, em)

    def data(self):
        if not self.chunks:
            return np.zeros((0, FLOATS), np.float32)
        return np.concatenate(self.chunks)


# ----------------------------------------------------------------- furniture kit
def person(B, x, y, z, shirt=(0.2, 0.3, 0.6), rot=0.0, h=1.75, sit=False):
    skin = [(0.94, 0.78, 0.65), (0.78, 0.57, 0.42), (0.55, 0.38, 0.27), (0.98, 0.85, 0.74)][int(abs(x * 7 + z * 3)) % 4]
    with B.xf(translate(x, y, z) @ rot_y(rot)):
        if sit:
            B.box((0, 0.25, 0.1), (0.34, 0.45, 0.25), (0.18, 0.2, 0.25))
            B.box((0, 0.48, 0.25), (0.36, 0.18, 0.5), (0.18, 0.2, 0.25))
            B.box((0, 0.85, 0.0), (0.42, 0.6, 0.26), shirt)
            B.sphere((0, 1.3, 0.0), 0.12, skin, seg=10)
        else:
            s = h / 1.75
            B.box((0, 0.45 * s, 0), (0.32, 0.9 * s, 0.2), (0.15, 0.17, 0.22))
            B.box((0, 1.17 * s, 0), (0.44, 0.58 * s, 0.24), shirt)
            B.sphere((0, 1.6 * s, 0), 0.12 * s, skin, seg=10)

def bed(B, x, y, z, rot=0.0, w=1.6, l=2.0, sheet=(0.95, 0.95, 0.93), frame=(0.35, 0.24, 0.16)):
    with B.xf(translate(x, y, z) @ rot_y(rot)):
        B.box((0, 0.2, 0), (w, 0.4, l), frame, WOOD)
        B.box((0, 0.48, 0.05), (w - 0.08, 0.18, l - 0.15), sheet, FABRIC)
        B.box((0, 0.6, l / 2 - 0.25), (w - 0.25, 0.12, 0.35), (1, 1, 1), FABRIC)
        B.box((0, 0.58, -0.25), (w - 0.02, 0.06, l * 0.55), (sheet[0] * 0.6, sheet[1] * 0.7, sheet[2] * 0.85), FABRIC)
        B.box((0, 0.7, l / 2 + 0.04), (w + 0.1, 1.0, 0.08), frame, WOOD)

def table_chairs(B, x, y, z, n=4, r=0.55, top=(0.45, 0.3, 0.2), chair=(0.25, 0.25, 0.28), round_=True, cloth=None):
    if round_:
        B.cyl((x, y + 0.74, z), r, 0.05, cloth or top, mat=FABRIC if cloth else WOOD, seg=18)
        B.cyl((x, y + 0.37, z), 0.06, 0.74, (0.2, 0.2, 0.2), seg=8)
    else:
        B.box((x, y + 0.74, z), (r * 2, 0.05, r * 1.4), top, WOOD)
        B.box((x, y + 0.37, z), (0.1, 0.74, 0.1), (0.2, 0.2, 0.2))
    for i in range(n):
        a = 2 * np.pi * i / n + 0.4
        cx, cz = x + math.cos(a) * (r + 0.3), z + math.sin(a) * (r + 0.3)
        with B.xf(translate(cx, y, cz) @ rot_y(-a + np.pi / 2)):
            B.box((0, 0.45, 0), (0.42, 0.06, 0.42), chair)
            B.box((0, 0.22, 0), (0.06, 0.45, 0.06), (0.15, 0.15, 0.15))
            B.box((0, 0.72, -0.19), (0.42, 0.5, 0.05), chair)

def sofa(B, x, y, z, rot=0.0, w=2.0, col=(0.55, 0.5, 0.45)):
    with B.xf(translate(x, y, z) @ rot_y(rot)):
        B.box((0, 0.22, 0), (w, 0.44, 0.9), col, FABRIC)
        B.box((0, 0.6, -0.36), (w, 0.5, 0.18), col, FABRIC)
        B.box((-w / 2 + 0.1, 0.5, 0), (0.2, 0.3, 0.9), col, FABRIC)
        B.box((w / 2 - 0.1, 0.5, 0), (0.2, 0.3, 0.9), col, FABRIC)

def desk(B, x, y, z, rot=0.0, w=1.6, d=0.8, top=(0.85, 0.85, 0.82), screen=True, chair_col=(0.15, 0.15, 0.18)):
    with B.xf(translate(x, y, z) @ rot_y(rot)):
        B.box((0, 0.74, 0), (w, 0.04, d), top, GLOSS)
        B.box((-w / 2 + 0.03, 0.37, 0), (0.04, 0.74, d), (0.3, 0.3, 0.32))
        B.box((w / 2 - 0.03, 0.37, 0), (0.04, 0.74, d), (0.3, 0.3, 0.32))
        if screen:
            B.box((0, 1.05, -d / 2 + 0.12), (0.6, 0.36, 0.03), (0.1, 0.25, 0.4), SCREEN, em=1.2)
            B.box((0, 0.82, -d / 2 + 0.14), (0.06, 0.16, 0.06), (0.2, 0.2, 0.2))
        B.box((0, 0.48, d / 2 + 0.3), (0.5, 0.08, 0.5), chair_col)
        B.box((0, 0.8, d / 2 + 0.53), (0.5, 0.6, 0.06), chair_col)
        B.cyl((0, 0.24, d / 2 + 0.3), 0.04, 0.48, (0.2, 0.2, 0.2), seg=6)

def plant(B, x, y, z, h=1.2, pot=(0.85, 0.85, 0.8)):
    B.cyl((x, y + 0.2, z), 0.22, 0.4, pot, seg=12, r2=0.26)
    B.sphere((x, y + 0.4 + h * 0.45, z), h * 0.35, (0.18, 0.42, 0.18), seg=10, sy=1.3, mat=FABRIC)

def tree(B, x, y, z, h=6.0, col=(0.2, 0.42, 0.16)):
    B.cyl((x, y + h * 0.25, z), h * 0.04, h * 0.5, (0.35, 0.25, 0.17), seg=8)
    B.sphere((x, y + h * 0.62, z), h * 0.28, col, seg=12, mat=FABRIC)
    B.sphere((x + h * 0.12, y + h * 0.78, z - h * 0.05), h * 0.2, (col[0] * 1.15, col[1] * 1.15, col[2] * 1.1), seg=10, mat=FABRIC)

def palm(B, x, y, z, h=4.0):
    B.cyl((x, y + h / 2, z), 0.12, h, (0.45, 0.35, 0.25), seg=8, r2=0.09)
    for i in range(7):
        a = i * 2 * np.pi / 7
        with B.xf(translate(x, y + h, z) @ rot_y(a) @ rot_z(-0.35)):
            B.box((0.9, 0, 0), (1.8, 0.05, 0.45), (0.2, 0.5, 0.2), FABRIC)

def shelf(B, x, y, z, rot=0.0, w=1.2, h=2.0, d=0.4, col=(0.5, 0.38, 0.26), items=True, seed=0):
    rng = np.random.default_rng(seed)
    with B.xf(translate(x, y, z) @ rot_y(rot)):
        B.box((0, h / 2, -d / 2 + 0.02), (w, h, 0.04), col, WOOD)
        for k in range(5):
            B.box((0, k * h / 4 + 0.02, 0), (w, 0.04, d), col, WOOD)
            if items and k < 4:
                xx = -w / 2 + 0.08
                while xx < w / 2 - 0.1:
                    bw = rng.uniform(0.05, 0.14); bh = rng.uniform(0.2, h / 4 - 0.08)
                    c = rng.uniform(0.2, 0.85, 3)
                    B.box((xx + bw / 2, k * h / 4 + 0.04 + bh / 2, 0), (bw * 0.9, bh, d * 0.75), c)
                    xx += bw

def car(B, x, y, z, rot=0.0, col=(0.7, 0.1, 0.1)):
    with B.xf(translate(x, y, z) @ rot_y(rot)):
        B.box((0, 0.55, 0), (1.8, 0.6, 4.3), col, GLOSS, spec=0.8)
        B.box((0, 1.05, -0.2), (1.6, 0.5, 2.2), (0.08, 0.1, 0.12), GLASS)
        for sx in (-0.85, 0.85):
            for sz in (-1.35, 1.35):
                B.cyl((sx, 0.33, sz), 0.33, 0.25, (0.05, 0.05, 0.05), axis='x', seg=12)

def pipe_run(B, a, b, r, col, mat=METAL):
    a, b = v3(a), v3(b); d = b - a; L = np.linalg.norm(d)
    ax = int(np.argmax(np.abs(d)))
    B.cyl(tuple((a + b) / 2), r, L, col, axis='xyz'[ax], seg=12, mat=mat, spec=0.6)

def stairs(B, x0, y0, z, x1, y1, w=1.2, col=(0.6, 0.6, 0.6), n=None):
    n = n or max(4, int(abs(y1 - y0) / 0.18))
    for i in range(n):
        f = (i + 0.5) / n
        B.box((x0 + (x1 - x0) * f, y0 + (y1 - y0) * (i + 1) / n - 0.08, z), (abs(x1 - x0) / n + 0.02, 0.16, w), col)


# ----------------------------------------------------------------- shaders
COMMON = r"""
uniform int u_sky;            // 0 day, 1 space, 2 sunset, 3 underwater, 4 desert
uniform vec3 u_sun;           // direction TO sun
uniform vec3 u_sunCol;
uniform vec3 u_zenith;
uniform vec3 u_horizon;
uniform float u_time;
float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
float hash3(vec3 p){ return fract(sin(dot(p, vec3(127.1,311.7,74.7)))*43758.5453); }
float noise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(hash(i),hash(i+vec2(1,0)),f.x), mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x), f.y); }
float fbm(vec2 p){ float a=0.5, s=0.; for(int i=0;i<5;i++){ s+=a*noise(p); p=p*2.03+17.1; a*=0.5;} return s; }
float noise3(vec3 p){ vec3 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  float a=mix(mix(hash3(i),hash3(i+vec3(1,0,0)),f.x),mix(hash3(i+vec3(0,1,0)),hash3(i+vec3(1,1,0)),f.x),f.y);
  float b=mix(mix(hash3(i+vec3(0,0,1)),hash3(i+vec3(1,0,1)),f.x),mix(hash3(i+vec3(0,1,1)),hash3(i+vec3(1,1,1)),f.x),f.y);
  return mix(a,b,f.z); }
float fbm3(vec3 p){ float a=0.5, s=0.; for(int i=0;i<5;i++){ s+=a*noise3(p); p=p*2.03+vec3(17.1,3.7,9.2); a*=0.5;} return s; }
vec3 skyColor(vec3 d){
  d = normalize(d);
  float sd = max(dot(d, u_sun), 0.);
  if (u_sky == 1) {
    vec3 c = vec3(0.0);
    vec3 q = floor(d*420.);
    float st = hash3(q); c += vec3(1.) * step(0.9975, st) * (0.5+0.5*hash3(q+3.));
    // planet below
    vec3 C = vec3(0., -6700., 0.); float R = 6371.;
    vec3 o = vec3(0., 0., 0.);
    float b = dot(o-C, d); float cc = dot(o-C,o-C)-R*R; float h = b*b-cc;
    if (h > 0. && -b - sqrt(h) > 0.) {
      vec3 p = o + d*(-b - sqrt(h)); vec3 n = normalize(p-C);
      vec3 q3 = n*vec3(9.,9.,9.) + vec3(u_time*0.004, 0., 0.);
      float land = smoothstep(0.5,0.54,fbm3(q3*0.9));
      float cloud = smoothstep(0.48,0.78,fbm3(q3*2.2+5.));
      vec3 lc = mix(vec3(0.22,0.3,0.13), vec3(0.55,0.45,0.3), smoothstep(0.4,0.7,fbm3(q3*2.+11.)));
      vec3 base = mix(vec3(0.01,0.07,0.2), lc, land);
      base = mix(base, vec3(0.92), cloud*0.8);
      float lit = clamp(dot(n, u_sun)*1.2+0.15, 0., 1.);
      float rim = pow(1.-max(dot(n,-d),0.), 3.);
      c = base*lit*1.3 + vec3(0.3,0.55,1.)*rim*0.9*lit;
    } else {
      // atmosphere glow on limb
      float lim = smoothstep(-0.25, -0.05, d.y) * (1.-smoothstep(-0.05, 0.03, d.y));
      c += vec3(0.25,0.5,1.0)*lim*0.6;
    }
    c += u_sunCol * pow(sd, 2000.) * 30.;
    return c;
  }
  if (u_sky == 3) {
    float t = clamp(d.y*0.5+0.5, 0., 1.);
    vec3 c = mix(vec3(0.0,0.05,0.09), vec3(0.08,0.38,0.5), pow(t, 2.2));
    float rays = pow(max(d.y,0.), 3.) * (0.6+0.4*sin(d.x*40.+u_time*0.7)*sin(d.z*33.-u_time*0.5));
    return c + vec3(0.15,0.4,0.45)*rays*0.4;
  }
  float t = clamp(d.y, -0.2, 1.);
  vec3 c = mix(u_horizon, u_zenith, pow(max(t,0.), 0.55));
  if (d.y < 0.) c = mix(u_horizon, u_horizon*0.75, clamp(-d.y*4.,0.,1.));
  c += u_sunCol * (pow(sd, 900.) * 18. + pow(sd, 12.) * 0.22 + pow(sd, 3.)*0.08);
  if (u_sky != 1 && d.y > 0.) {
    vec2 uv = d.xz / (d.y + 0.08) * 1.2;
    float cl = smoothstep(0.55, 0.85, fbm(uv*0.9 + vec2(u_time*0.01,0.)));
    c = mix(c, mix(vec3(1.), u_sunCol, 0.25) * (0.85+0.15*sd), cl*0.55*smoothstep(0.0,0.25,d.y));
  }
  return c;
}
"""

SKY_VS = """#version 330
in vec2 in_pos; out vec2 v_ndc;
void main(){ v_ndc = in_pos; gl_Position = vec4(in_pos, 0.9999, 1.); }
"""
SKY_FS = "#version 330\n" + COMMON + """
uniform mat4 u_invVP; in vec2 v_ndc; out vec4 o;
void main(){
  vec4 a = u_invVP * vec4(v_ndc, -1., 1.); vec4 b = u_invVP * vec4(v_ndc, 1., 1.);
  vec3 d = normalize(b.xyz/b.w - a.xyz/a.w);
  o = vec4(skyColor(d), 1.);
}
"""

SHADOW_VS = """#version 330
in vec3 in_pos; uniform mat4 u_lightVP; uniform mat4 u_model;
uniform vec3 u_clipMin; uniform vec3 u_clipMax; out vec3 v_w;
void main(){ vec4 w = u_model*vec4(in_pos,1.); v_w = w.xyz; gl_Position = u_lightVP * w; }
"""
HOLE = """
uniform int u_nh; uniform vec4 u_h[12]; uniform float u_ha[12];
bool inHole(vec3 p){
  for (int i = 0; i < 12; i++) { if (i >= u_nh) break;
    vec2 d = p.xy - u_h[i].xy; float c = cos(u_ha[i]), s = sin(u_ha[i]);
    vec2 q = vec2(c*d.x + s*d.y, -s*d.x + c*d.y);
    if (abs(q.x) < u_h[i].z && abs(q.y) < u_h[i].w && abs(p.z) < 0.6) return true; }
  return false; }
"""
SHADOW_FS = """#version 330
in vec3 v_w; uniform vec3 u_clipMin; uniform vec3 u_clipMax;
""" + HOLE + """
void main(){ if (any(lessThan(v_w,u_clipMin)) || any(greaterThan(v_w,u_clipMax))) discard; }
"""

MAIN_VS = """#version 330
in vec3 in_pos; in vec3 in_nrm; in vec3 in_col; in vec3 in_mat;
uniform mat4 u_vp; uniform mat4 u_model;
out vec3 v_w; out vec3 v_n; out vec3 v_c; flat out vec3 v_m;
void main(){
  vec4 w = u_model*vec4(in_pos,1.);
  v_w = w.xyz; v_n = mat3(u_model)*in_nrm; v_c = in_col; v_m = in_mat;
  gl_Position = u_vp * w;
}
"""
MAIN_FS = "#version 330\n" + COMMON + """
in vec3 v_w; in vec3 v_n; in vec3 v_c; flat in vec3 v_m;
uniform vec3 u_eye; uniform mat4 u_lightVP; uniform sampler2DShadow u_shadow;
uniform vec3 u_clipMin; uniform vec3 u_clipMax;
uniform vec3 u_fogCol; uniform float u_fogDen; uniform float u_ambient;
uniform vec3 u_waterDeep; uniform vec3 u_waterShallow; uniform vec2 u_wake; uniform vec2 u_scroll; // ship length, speed
uniform int u_nl; uniform vec4 u_lp[16]; uniform vec3 u_lc[16];
uniform float u_shadowTexel;
out vec4 o;
""" + HOLE + """
float shadowAt(vec3 p, vec3 n){
  vec4 s = u_lightVP * vec4(p + n*0.05, 1.); vec3 q = s.xyz/s.w*0.5+0.5;
  if (q.x<0.||q.x>1.||q.y<0.||q.y>1.||q.z>1.) return 1.;
  float acc=0.;
  for(int i=-1;i<=1;i++) for(int j=-1;j<=1;j++) acc += texture(u_shadow, vec3(q.xy+vec2(i,j)*u_shadowTexel, q.z-0.0015));
  return acc/9.;
}
vec3 waveN(vec2 p){
  float t = u_time; vec2 g = vec2(0.);
  vec2 dirs[5] = vec2[](vec2(1.,0.2),vec2(0.7,0.7),vec2(-0.3,1.),vec2(0.9,-0.4),vec2(-0.8,0.5));
  float fr[5] = float[](0.06,0.11,0.19,0.33,0.57);
  for(int i=0;i<5;i++){ vec2 d=normalize(dirs[i]); float f=fr[i]; float a=0.35/(1.+float(i)*1.4);
    float ph = dot(d,p)*f + t*sqrt(9.8*f)*1.0; g += d*f*a*cos(ph)*6.; }
  g += (vec2(noise(p*0.8+t*0.3), noise(p*0.8-t*0.27+7.))-0.5)*0.35;
  g += (vec2(noise(p*2.5+t*0.6), noise(p*2.5-t*0.5+3.))-0.5)*0.18;
  return normalize(vec3(-g.x, 1., -g.y));
}
void main(){
  if (any(lessThan(v_w,u_clipMin)) || any(greaterThan(v_w,u_clipMax))) discard;
  if (inHole(v_w)) discard;
  int mat = int(v_m.x+0.5); float spec = v_m.y; float em = v_m.z;
  vec3 n = normalize(v_n); if(!gl_FrontFacing) n = -n;
  vec3 V = normalize(u_eye - v_w); float dist = length(u_eye - v_w);
  vec3 alb = v_c; float shin = 32.; float reflAmt = 0.;
  vec3 p = v_w;
  if (mat == 4) { // wood planks
    vec2 q = abs(n.y)>0.5 ? p.xz : (abs(n.x)>0.5 ? p.zy : p.xy);
    float plank = floor(q.y*6.); float g = noise(vec2(q.x*0.8+plank*7.3, plank)*vec2(3.,1.));
    alb *= 0.82 + 0.3*g + 0.06*hash(vec2(plank, floor(q.x*0.5+plank)));
    alb *= 1. - 0.25*smoothstep(0.92,1.,fract(q.y*6.));
  } else if (mat == 5) { // tiles
    vec2 q = abs(n.y)>0.5 ? p.xz : (abs(n.x)>0.5 ? p.zy : p.xy); q *= 1.6;
    vec2 f = fract(q); float gr = step(0.04,f.x)*step(0.04,f.y);
    alb *= mix(0.6, 1., gr) * (0.93+0.07*hash(floor(q))); shin = 60.; reflAmt = 0.08;
  } else if (mat == 6) { // water
    vec3 wn = waveN(p.xz);
    // wake & bow foam (ship along x axis at origin), parametrised by u_wake.x half length
    float foam = 0.;
    if (u_wake.x > 0.) {
      float L = u_wake.x; float behind = -(p.x + L);
      float spread = 6. + max(behind,0.)*0.18;
      float wk = exp(-pow(abs(p.z)/spread, 2.)) * smoothstep(0., 20., behind) * exp(-max(behind,0.)/650.);
      float hullEdge = exp(-pow(max(abs(p.z)-u_wake.y,0.)/2.5,2.)) * step(-L, p.x) * step(p.x, L);
      float n1 = fbm(p.xz*vec2(0.08,0.25) + vec2(u_time*0.6,0.));
      foam = clamp(wk*smoothstep(0.35,0.75,n1+0.25) + hullEdge*smoothstep(0.3,0.7,n1+0.1)*0.9, 0., 1.);
      wn = normalize(mix(wn, vec3(0,1,0), foam*0.5));
    }
    float fres = 0.02 + 0.98*pow(1.-max(dot(wn,V),0.), 5.);
    vec3 R = reflect(-V, wn); R.y = abs(R.y);
    vec3 refl = skyColor(R);
    float depthTint = clamp(0.5 + 0.5*wn.x, 0., 1.);
    vec3 body = mix(u_waterDeep, u_waterShallow, 0.35 + 0.3*depthTint);
    float sh = shadowAt(p, vec3(0,1,0));
    body *= 0.55 + 0.45*sh;
    vec3 col = mix(body, refl, fres);
    vec3 H = normalize(V + u_sun);
    col += u_sunCol * pow(max(dot(wn,H),0.), 400.) * 6. * sh;
    col = mix(col, vec3(0.92,0.95,0.97)*(0.6+0.4*sh), foam);
    float fog = 1. - exp(-u_fogDen*dist);
    o = vec4(mix(col, u_fogCol, fog), 1.); return;
  } else if (mat == 7) { // grass / terrain
    float g = fbm(p.xz*0.15) ; float g2 = noise(p.xz*2.);
    alb *= 0.75 + 0.4*g + 0.12*g2;
  } else if (mat == 9) { // facade with window grid; spec carries floor height
    vec2 q = abs(n.x)>0.5 ? vec2(p.z, p.y) : vec2(p.x, p.y);
    float fh = spec > 0.5 ? spec : 3.6; float bw = 1.5;
    vec2 cell = vec2(q.x/bw, q.y/fh); vec2 f = fract(cell);
    float win = step(0.12,f.x)*step(f.x,0.88)*step(0.28,f.y)*step(f.y,0.92);
    if (abs(n.y) > 0.5) win = 0.;
    float lit = step(0.62, hash(floor(cell)+floor(p.z*0.01)));
    vec3 glassC = vec3(0.12,0.17,0.22) + vec3(1.,0.82,0.55)*lit*0.25;
    alb = mix(alb, glassC, win); reflAmt = win*0.55; shin = mix(24.,200.,win); spec = mix(0.15, 0.9, win);
  } else if (mat == 10) { // concrete
    alb *= 0.86 + 0.2*fbm(p.xz*0.7 + p.y*0.9) ;
  } else if (mat == 11) { // fabric
    alb *= 0.92 + 0.08*noise(p.xy*40.+p.z*31.); shin = 4.; spec *= 0.3;
  } else if (mat == 12) { // sand
    alb *= 0.85 + 0.18*fbm(p.xz*0.3) + 0.06*noise(p.xz*9.);
  } else if (mat == 13) { // cloud sea
    vec2 cp = p.xz + u_scroll*u_time; float c = fbm(cp*0.004); float c2 = fbm(cp*0.013+3.);
    float cov = c*0.75+c2*0.4; vec3 sea = vec3(0.03,0.11,0.2)*(0.8+0.3*noise(cp*0.02));
    alb = mix(sea, mix(vec3(0.7,0.75,0.83), vec3(0.97), smoothstep(0.55,0.85,cov)), smoothstep(0.44,0.66,cov));
  } else if (mat == 14) { // rock / stone blocks
    vec2 q = abs(n.y)>0.5 ? p.xz : (abs(n.x)>0.5 ? p.zy : p.xy);
    vec2 bq = vec2(q.x*0.6 + floor(q.y*1.2)*0.5, q.y*1.2); vec2 f = fract(bq);
    float joint = step(0.04,f.x)*step(0.06,f.y);
    alb *= (0.75 + 0.25*hash(floor(bq))) * mix(0.65,1.,joint) * (0.9+0.15*noise(q*3.));
  } else if (mat == 15) { // screen
    float scan = 0.85 + 0.15*sin(p.y*200.);
    alb = v_c * (0.6 + 0.4*noise(p.xz*6.+p.y*5.+u_time*0.5)) * scan;
  }
  if (mat == 3) { reflAmt = 0.6; shin = 220.; spec = 1.; }
  if (mat == 2) { reflAmt = 0.25; shin = 90.; }
  if (mat == 1) { reflAmt = 0.12; shin = 80.; }

  float sh = shadowAt(p, n);
  float ndl = max(dot(n, u_sun), 0.);
  vec3 H = normalize(V + u_sun);
  float hemi = 0.5 + 0.5*n.y;
  vec3 skyAmb = mix(u_horizon*0.55, u_zenith, 0.5) ;
  vec3 amb = mix(vec3(0.35,0.32,0.3), skyAmb, hemi) * u_ambient;
  // cheap ambient occlusion from height above local floor grid (crevice darkening)
  vec3 col = alb * (u_sunCol * ndl * sh + amb);
  col += u_sunCol * spec * pow(max(dot(n,H),0.), shin) * sh * ndl * 1.5;
  // point lights (interior)
  for (int i = 0; i < 16; i++) {
    if (i >= u_nl) break;
    vec3 L = u_lp[i].xyz - p; float d = length(L); L /= d;
    float r = u_lp[i].w;
    float att = clamp(1. - d/r, 0., 1.); att *= att;
    float nl = max(dot(n, L), 0.)*0.85 + 0.15;
    col += alb * u_lc[i] * nl * att;
    col += u_lc[i] * spec * pow(max(dot(n, normalize(L+V)),0.), shin) * att * 0.5;
  }
  if (reflAmt > 0.) {
    vec3 R = reflect(-V, n);
    float fres = reflAmt * (0.25 + 0.75*pow(1.-max(dot(n,V),0.),3.));
    vec3 rc = skyColor(R);
    if (R.y < 0. && u_sky != 1) rc = u_horizon*0.45;
    col = mix(col, rc, clamp(fres,0.,1.));
  }
  col += alb * em;
  float fog = 1. - exp(-u_fogDen*dist);
  o = vec4(mix(col, u_fogCol, fog), 1.);
}
"""

POST_VS = SKY_VS
POST_FS = """#version 330
uniform sampler2D u_img; uniform float u_exposure; uniform float u_time; uniform vec2 u_res;
uniform float u_sat; uniform vec3 u_tint; uniform float u_fade;
in vec2 v_ndc; out vec4 o;
vec3 aces(vec3 x){ return clamp((x*(2.51*x+0.03))/(x*(2.43*x+0.59)+0.14), 0., 1.); }
float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)))*43758.5453); }
void main(){
  vec2 uv = v_ndc*0.5+0.5;
  vec3 c = texture(u_img, uv).rgb;
  // light bloom approximation from neighbours
  vec2 px = 1./u_res; vec3 bl = vec3(0.);
  for (int i=-2;i<=2;i++) for(int j=-2;j<=2;j++){ vec3 s = texture(u_img, uv+vec2(i,j)*px*6.).rgb; bl += max(s-1.0, 0.); }
  c += bl/25.*0.6;
  c = aces(c*u_exposure);
  float l = dot(c, vec3(0.299,0.587,0.114));
  c = mix(vec3(l), c, u_sat) * u_tint;
  vec2 d = uv-0.5; c *= 1. - dot(d*vec2(0.9,0.6), d*vec2(0.9,0.6))*0.9;
  c = pow(c, vec3(1./1.05));
  c += (h(uv*u_res + u_time*61.)-0.5)*0.012;
  c *= u_fade;
  o = vec4(c, 1.);
}
"""


# ----------------------------------------------------------------- camera
class CamPath:
    """keys: list of (t, eye, target, fov). Catmull-Rom through keys with eased time."""
    def __init__(self, keys):
        self.keys = keys

    def at(self, t):
        K = self.keys
        if t <= K[0][0]: t = K[0][0] + 1e-6
        if t >= K[-1][0]: t = K[-1][0] - 1e-6
        i = max(j for j in range(len(K) - 1) if K[j][0] <= t)
        t0, t1 = K[i][0], K[i + 1][0]
        u = (t - t0) / (t1 - t0)
        u = 0.5 * u + 0.5 * smooth(u)  # gentle ease without stopping
        def cr(idx):
            p0 = v3(K[max(i - 1, 0)][idx]); p1 = v3(K[i][idx]); p2 = v3(K[i + 1][idx]); p3 = v3(K[min(i + 2, len(K) - 1)][idx])
            return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
        f0, f1 = K[i][3], K[i + 1][3]
        up0 = v3(K[i][4]) if len(K[i]) > 4 else v3(0, 1, 0)
        up1 = v3(K[i + 1][4]) if len(K[i + 1]) > 4 else v3(0, 1, 0)
        up = up0 + (up1 - up0) * smooth(u)
        return cr(1), cr(2), f0 + (f1 - f0) * smooth(u), up / np.linalg.norm(up)


# ----------------------------------------------------------------- renderer
class Renderer:
    def __init__(self, W, H, shadow=2048, samples=4):
        self.W, self.H = W, H
        self.ctx = moderngl.create_standalone_context(backend='egl')
        ctx = self.ctx
        self.prog = ctx.program(vertex_shader=MAIN_VS, fragment_shader=MAIN_FS)
        self.sprog = ctx.program(vertex_shader=SHADOW_VS, fragment_shader=SHADOW_FS)
        self.skyprog = ctx.program(vertex_shader=SKY_VS, fragment_shader=SKY_FS)
        self.post = ctx.program(vertex_shader=POST_VS, fragment_shader=POST_FS)
        quad = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4').tobytes())
        self.skyvao = ctx.vertex_array(self.skyprog, [(quad, '2f', 'in_pos')])
        self.postvao = ctx.vertex_array(self.post, [(quad, '2f', 'in_pos')])
        self.shadow_size = shadow
        self.sdepth = ctx.depth_texture((shadow, shadow))
        self.sdepth.compare_func = '<='
        self.sdepth.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.sfbo = ctx.framebuffer(depth_attachment=self.sdepth)
        self.msfbo = ctx.framebuffer(color_attachments=[ctx.renderbuffer((W, H), 4, samples=samples, dtype='f2')],
                                     depth_attachment=ctx.depth_renderbuffer((W, H), samples=samples))
        self.rtex = ctx.texture((W, H), 4, dtype='f2'); self.rtex.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.rfbo = ctx.framebuffer(color_attachments=[self.rtex])
        self.out = ctx.framebuffer(color_attachments=[ctx.renderbuffer((W, H), 3)])
        self.groups = {}

    def set_groups(self, groups):
        for name, B in groups.items():
            d = B.data() if isinstance(B, Builder) else B
            if len(d) == 0:
                continue
            vbo = self.ctx.buffer(d.tobytes())
            vao = self.ctx.vertex_array(self.prog, [(vbo, '3f 3f 3f 3f', 'in_pos', 'in_nrm', 'in_col', 'in_mat')])
            svao = self.ctx.vertex_array(self.sprog, [(vbo, '3f 36x', 'in_pos')])
            self.groups[name] = (vao, svao, len(d))
        return sum(g[2] for g in self.groups.values()) // 3

    @staticmethod
    def _set(prog, name, val):
        if name in prog:
            if isinstance(val, np.ndarray) and val.shape == (4, 4):
                prog[name].write(val.T.astype('f4').tobytes())
            else:
                prog[name].value = val

    @staticmethod
    def _holes(prog, xf):
        hs = xf[3] if len(xf) > 3 else []
        if 'u_nh' not in prog: return
        prog['u_nh'].value = len(hs)
        if hs:
            h = np.zeros((12, 4), 'f4'); a = np.zeros(12, 'f4')
            for i, (cx, cy, hx, hy, ang) in enumerate(hs):
                h[i] = (cx, cy, hx, hy); a[i] = ang
            prog['u_h'].write(h.tobytes()); prog['u_ha'].write(a.tobytes())

    def frame(self, t, cam, env, xforms, lights):
        ctx = self.ctx
        eye, tgt, fov = cam[:3]
        up = cam[3] if len(cam) > 3 else (0, 1, 0)
        V = look_at(eye, tgt, up)
        P = perspective(fov, self.W / self.H, env.get('near', 0.3), env.get('far', 6000.0))
        VP = P @ V
        sun = v3(env['sun']); sun /= np.linalg.norm(sun)
        sc, sr = v3(env['shadow_center']), env['shadow_radius']
        LV = look_at(sc + sun * sr * 2, sc, (0, 1, 0) if abs(sun[1]) < 0.99 else (1, 0, 0))
        LP = ortho(-sr, sr, -sr, sr, 0.1, sr * 4)
        LVP = LP @ LV
        common = dict(u_sky=env.get('sky', 0), u_sun=tuple(sun), u_sunCol=env['sunCol'], u_zenith=env['zenith'],
                      u_horizon=env['horizon'], u_time=t)
        # shadow pass
        self.sfbo.use(); self.sfbo.clear(depth=1.0)
        ctx.enable(moderngl.DEPTH_TEST); ctx.disable(moderngl.CULL_FACE)
        ctx.polygon_offset = (2.0, 4.0)
        self._set(self.sprog, 'u_lightVP', LVP)
        for name, (vao, svao, n) in self.groups.items():
            if env.get('noshadow') and name in env['noshadow']:
                continue
            xf = xforms.get(name, (np.eye(4), (-1e9,) * 3, (1e9,) * 3))
            M, cmin, cmax = xf[:3]
            if M is None: continue
            self._holes(self.sprog, xf)
            self._set(self.sprog, 'u_model', M)
            self.sprog['u_clipMin'].value = tuple(cmin); self.sprog['u_clipMax'].value = tuple(cmax)
            svao.render()
        ctx.polygon_offset = (0, 0)
        # main pass
        self.msfbo.use(); self.msfbo.clear(0, 0, 0, 1, depth=1.0)
        ctx.disable(moderngl.DEPTH_TEST)
        for k, v in common.items(): self._set(self.skyprog, k, v)
        self._set(self.skyprog, 'u_invVP', np.linalg.inv(VP))
        self.skyvao.render(moderngl.TRIANGLE_STRIP)
        ctx.enable(moderngl.DEPTH_TEST)
        pr = self.prog
        for k, v in common.items(): self._set(pr, k, v)
        self._set(pr, 'u_vp', VP); self._set(pr, 'u_lightVP', LVP)
        pr['u_eye'].value = tuple(eye)
        pr['u_fogCol'].value = tuple(env.get('fogCol', env['horizon']))
        pr['u_fogDen'].value = env.get('fogDen', 0.0004)
        pr['u_ambient'].value = env.get('ambient', 0.6)
        pr['u_waterDeep'].value = env.get('waterDeep', (0.0, 0.12, 0.18))
        pr['u_waterShallow'].value = env.get('waterShallow', (0.02, 0.35, 0.4))
        pr['u_wake'].value = env.get('wake', (0.0, 0.0))
        if 'u_scroll' in pr: pr['u_scroll'].value = env.get('scroll', (0.0, 0.0))
        pr['u_shadowTexel'].value = 1.0 / self.shadow_size
        # choose 16 most relevant lights
        if lights:
            L = sorted(lights, key=lambda l: np.linalg.norm(v3(l[0]) - v3(eye)) - l[1] * 0.5)[:16]
        else:
            L = []
        pr['u_nl'].value = len(L)
        lp = np.zeros((16, 4), 'f4'); lc = np.zeros((16, 3), 'f4')
        for i, (p, r, c) in enumerate(L):
            lp[i] = (*p, r); lc[i] = c
        pr['u_lp'].write(lp.tobytes()); pr['u_lc'].write(lc.tobytes())
        self.sdepth.use(0); pr['u_shadow'].value = 0
        for name, (vao, svao, n) in self.groups.items():
            xf = xforms.get(name, (np.eye(4), (-1e9,) * 3, (1e9,) * 3))
            M, cmin, cmax = xf[:3]
            if M is None: continue
            self._holes(pr, xf)
            self._set(pr, 'u_model', M)
            pr['u_clipMin'].value = tuple(cmin); pr['u_clipMax'].value = tuple(cmax)
            vao.render()
        ctx.copy_framebuffer(self.rfbo, self.msfbo)
        # post
        self.out.use(); ctx.disable(moderngl.DEPTH_TEST)
        self.rtex.use(0)
        self.post['u_img'].value = 0
        self.post['u_exposure'].value = env.get('exposure', 1.0)
        self.post['u_time'].value = t
        self.post['u_res'].value = (self.W, self.H)
        self.post['u_sat'].value = env.get('sat', 1.08)
        self.post['u_tint'].value = env.get('tint', (1.0, 1.0, 1.0))
        self.post['u_fade'].value = env.get('fade', 1.0)
        self.postvao.render(moderngl.TRIANGLE_STRIP)
        return self.out.read(components=3)


# ----------------------------------------------------------------- subtitles
def ass_time(t):
    cs = int(round(t * 100)); h = cs // 360000; m = cs // 6000 % 60; s = cs // 100 % 60; c = cs % 100
    return f"{h}:{m:02d}:{s:02d}.{c:02d}"

def srt_time(t):
    ms = int(round(t * 1000)); return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"

def write_subs(caps, title, path_ass, path_srt, W=1080, H=1920):
    """caps: list of (t0, t1, text). First caption styled as the hook title."""
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Hook,Inter,88,&H00FFFFFF,&H00FFFFFF,&H00101010,&H78000000,1,0,0,0,100,100,0,0,1,6,3,8,80,80,250,1
Style: Cap,Inter,56,&H00FFFFFF,&H00FFFFFF,&H00141414,&H80000000,1,0,0,0,100,100,0,0,1,5,2,2,70,70,400,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [head]
    srt = []
    for i, c in enumerate(caps):
        t0, t1, text = c[:3]
        label = c[3] if len(c) > 3 else None
        style = 'Hook' if i == 0 else 'Cap'
        fx = r"{\fad(180,180)}"
        if label:
            text = r"{\fs38\c&H35D6FF&\fsp2}" + label.upper() + r"\N{\fs14} \N{\r}" + text
        lines.append(f"Dialogue: 1,{ass_time(t0)},{ass_time(t1)},{style},,0,0,0,,{fx}{text}\n")
        srt.append(f"{i + 1}\n{srt_time(t0)} --> {srt_time(t1)}\n{text.replace(chr(92) + 'N', chr(10))}\n")
    open(path_ass, 'w').write(''.join(lines))
    open(path_srt, 'w').write('\n'.join(srt))


# ----------------------------------------------------------------- film runner
def run_film(film, out_dir, width=1080, fps=30, preview=False, stride=1, stills=None):
    """film: module with build(), env(t), xforms(t), lights(t), camera (CamPath), DURATION, captions, sound(sr)"""
    os.makedirs(out_dir, exist_ok=True)
    W = width; H = int(round(W * 16 / 9 / 2) * 2)
    t_start = time.time()
    groups, lights = film.build()
    R = Renderer(W, H, shadow=2048 if W >= 720 else 1024, samples=4)
    ntri = R.set_groups(groups)
    print(f"[{film.SLUG}] {ntri} triangles, {W}x{H}", flush=True)
    t_build = time.time() - t_start
    if stills:
        from PIL import Image
        for ts in stills:
            img = R.frame(ts, film.camera.at(ts), film.env(ts), film.xforms(ts), film.lights(ts, lights))
            Image.frombytes('RGB', (W, H), img).transpose(Image.FLIP_TOP_BOTTOM).save(f"{out_dir}/{film.SLUG}_{ts:05.2f}.jpg", quality=90)
        return
    nfr = int(film.DURATION * fps)
    os.makedirs(f"{out_dir}/cache", exist_ok=True)
    silent = f"{out_dir}/cache/{film.SLUG}{'_preview' if preview else ''}_silent.mp4"
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                           '-r', str(fps / stride), '-i', '-', '-vf', 'vflip', '-c:v', 'libx264', '-preset', 'medium',
                           '-crf', '16' if not preview else '24', '-pix_fmt', 'yuv420p', silent], stdin=subprocess.PIPE)
    t0 = time.time()
    for f in range(0, nfr, stride):
        t = f / fps
        img = R.frame(t, film.camera.at(t), film.env(t), film.xforms(t), film.lights(t, lights))
        ff.stdin.write(img)
        if f % (fps * 2) == 0:
            el = time.time() - t0
            print(f"[{film.SLUG}] frame {f}/{nfr}  {el:.0f}s", flush=True)
    ff.stdin.close(); ff.wait()
    t_render = time.time() - t0
    final = finish(film, out_dir, preview)
    print(f"[{film.SLUG}] done: build {t_build:.1f}s, render {t_render:.1f}s ({t_render / max(1, nfr // stride):.2f}s/frame), total {time.time() - t_start:.1f}s -> {final}", flush=True)
    return final


def finish(film, out_dir, preview=False):
    """Sound + subtitles + mux from the cached silent render (re-runnable without re-rendering)."""
    silent = f"{out_dir}/cache/{film.SLUG}{'_preview' if preview else ''}_silent.mp4"
    wav = f"{out_dir}/cache/{film.SLUG}.wav"
    import sound
    sound.write_wav(wav, film.sound(48000), 48000)
    ass = f"{out_dir}/cache/{film.SLUG}.ass"; srt = f"{out_dir}/{film.SLUG}.srt"
    write_subs(film.captions, film.TITLE, ass, srt, W=1080, H=1920)
    final = f"{out_dir}/{film.SLUG}{'_preview' if preview else ''}.mp4"
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', silent, '-i', wav,
                    '-vf', f"scale=1080:1920,subtitles={ass}:fontsdir=/usr/share/fonts/opentype/inter",
                    '-c:v', 'libx264', '-preset', 'medium', '-crf', '18' if not preview else '24', '-pix_fmt', 'yuv420p',
                    '-c:a', 'aac', '-b:a', '192k', '-ac', '2', '-shortest', '-movflags', '+faststart', final], check=True)
    return final
