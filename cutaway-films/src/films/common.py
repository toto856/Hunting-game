"""Shared helpers for the films: sliding-section transforms, slab edges, city context."""
import numpy as np
from engine import *

BIG = 1e9
NOCLIP = ((-BIG,) * 3, (BIG,) * 3)

def ident():
    return (np.eye(4), *NOCLIP)

def shell_halves(t, t_open, t_close, x0, x1, pull=2.5, axis='z', open_dur=2.6, close_dur=2.4, clip_y=(-BIG, BIG), clip_z=(-BIG, BIG)):
    """Two facade halves pull out along +axis then slide toward the ends (along x), masked at x0/x1.
    returns (xf_left, xf_right, openness 0..1)."""
    o = ramp(t, t_open, t_open + open_dur) * (1 - ramp(t, t_close, t_close + close_dur))
    a = min(o / 0.35, 1.0)  # pull-out phase
    b = max((o - 0.35) / 0.65, 0.0)  # slide phase
    out = smoother(a) * pull
    half = (x1 - x0) / 2
    slide = smoother(b) * (half + 1.0)
    off = (0, 0, out) if axis == 'z' else (0, out, 0)
    cmin = (x0 - 0.01, clip_y[0], clip_z[0]); cmax = (x1 + 0.01, clip_y[1], clip_z[1])
    L = translate(off[0] - slide, off[1], off[2])
    R = translate(off[0] + slide, off[1], off[2])
    return (L, cmin, cmax), (R, cmin, cmax), o

def split_shell(build_fn, xmid):
    """Build shell geometry twice: left half (x<xmid) and right half clipped later; we simply build full and clip."""
    pass

def slab_edge(B, x0, x1, y, zf, th=0.35, rim=(0.06, 0.06, 0.07), strip=(1.0, 0.85, 0.6)):
    """Finished cut edge: dark rim on the slab front + thin light strip under it."""
    B.box(((x0 + x1) / 2, y - th / 2, zf - 0.03), (x1 - x0, th, 0.06), rim)
    B.box(((x0 + x1) / 2, y - th - 0.04, zf - 0.08), (x1 - x0, 0.05, 0.05), strip, EMIT, em=2.2)

def city_blocks(B, rng, exclude, extent=420, step=46, hmin=12, hmax=90, ground_y=0.0, palette=None, front_clear=0):
    """Grid of fictional city blocks with streets; exclude = (x0,x1,z0,z1)."""
    palette = palette or [(0.78, 0.78, 0.76), (0.62, 0.66, 0.7), (0.84, 0.8, 0.72), (0.55, 0.58, 0.6), (0.9, 0.9, 0.88)]
    for gx in np.arange(-extent, extent, step):
        for gz in np.arange(-extent, extent, step):
            cx, cz = gx + step / 2, gz + step / 2
            if exclude[0] - step < cx < exclude[1] + step and exclude[2] - step < cz < exclude[3] + step:
                continue
            if front_clear and cz > 0 and abs(cx) < front_clear + cz * 0.35:
                continue
            d = np.hypot(cx, cz)
            for k in range(rng.integers(1, 3)):
                w = rng.uniform(14, step - 14); dd = rng.uniform(14, step - 14)
                h = rng.uniform(hmin, hmax) * (1.4 if d < 160 else 1.0)
                ox = rng.uniform(-(step - 12 - w) / 2, (step - 12 - w) / 2); oz = rng.uniform(-(step - 12 - dd) / 2, (step - 12 - dd) / 2)
                col = palette[rng.integers(len(palette))]
                B.box((cx + ox, ground_y + h / 2, cz + oz), (w, h, dd), col, FACADE, spec=rng.choice([3.4, 3.8, 4.2]))
                B.box((cx + ox, ground_y + h + 0.6, cz + oz), (w * 0.4, 1.2, dd * 0.4), (0.5, 0.5, 0.52))

def window_row(B, x0, x1, y, z, h=1.6, every=1.5, col=(0.15, 0.2, 0.25)):
    n = int((x1 - x0) / every)
    for i in range(n):
        B.box((x0 + (i + 0.5) * every, y, z), (every * 0.7, h, 0.05), col, GLASS)

def lathe(G, xs, rfun, yfun, zcut, sx0, sx1, colfun, mat=GLOSS, spec=0.5, seg=48, xmid=0.0, fixed='fixed'):
    """Surface of revolution around the x axis; triangles with centroid z > zcut and x in [sx0,sx1]
    go to shellL/shellR (split at xmid), the rest to `fixed`."""
    ang = np.linspace(0, 2 * np.pi, seg + 1)
    T, N = [], []
    for i in range(len(xs) - 1):
        for j in range(seg):
            pts, nrm = [], []
            for (xi, aj) in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                x = xs[xi]; r = rfun(x); a = ang[aj]
                pts.append((x, yfun(x) + r * math.cos(a), r * math.sin(a)))
                nrm.append((0.0, math.cos(a), math.sin(a)))
            a0, b0, c0, d0 = pts; na, nb, nc, nd = nrm
            T += [[a0, c0, b0], [a0, d0, c0]]; N += [[na, nc, nb], [na, nd, nc]]
    T = np.array(T); N = np.array(N)
    cen = T.mean(axis=1)
    col = np.array([colfun(c) for c in cen])
    shell = (cen[:, 2] > zcut + 0.02) & (cen[:, 0] > sx0) & (cen[:, 0] < sx1)
    for name, m in ((fixed, ~shell), ('shellL', shell & (cen[:, 0] < xmid)), ('shellR', shell & (cen[:, 0] >= xmid))):
        cc = np.repeat(col[m][:, None, :], 3, axis=1).reshape(-1, 3)
        G[name]._emit(T[m].reshape(-1, 3), N[m].reshape(-1, 3), cc, mat, spec, 0.0)

def bunks(B, x, y, z, rot=0.0, levels=3, col=(0.35, 0.4, 0.45), sheet=(0.75, 0.78, 0.8)):
    with B.xf(translate(x, y, z) @ rot_y(rot)):
        for k in range(levels):
            yy = 0.25 + k * 0.75
            B.box((0, yy, 0), (2.0, 0.08, 0.8), col, METAL)
            B.box((0, yy + 0.1, 0), (1.9, 0.12, 0.75), sheet, FABRIC)
        B.box((-1.0, levels * 0.38, 0.38), (0.05, levels * 0.75 + 0.2, 0.05), col, METAL)
        B.box((1.0, levels * 0.38, 0.38), (0.05, levels * 0.75 + 0.2, 0.05), col, METAL)

def console(B, x, y, z, rot=0.0, w=1.2, scr=(0.2, 0.6, 0.8)):
    with B.xf(translate(x, y, z) @ rot_y(rot)):
        B.box((0, 0.45, 0), (w, 0.9, 0.7), (0.25, 0.27, 0.3), METAL)
        with B.xf(translate(0, 1.15, -0.2) @ rot_x(-0.35)):
            B.box((0, 0, 0), (w, 0.6, 0.12), (0.2, 0.22, 0.25), METAL)
            B.box((0, 0, 0.065), (w * 0.85, 0.48, 0.01), scr, SCREEN, em=1.8)
