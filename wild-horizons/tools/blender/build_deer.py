"""Wild Horizons - red deer stag (Cervus elaphus), autumn coat, 12-point antlers as a separate node.

    python3 -I tools/blender/build_deer.py [--stage shape|full] [--no-previews]

Rebuilds mesh, UVs, textures, armature, weights and clips, then writes tools/.cache/animals/deer_raw.glb.
The hind is the same model with the `antlers` node hidden, scaled 0.88 by the game.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import numpy as np  # noqa: E402
import animal_common as ac  # noqa: E402
from animal_common import S  # noqa: E402

NAME = 'deer'
ARGS = sys.argv[1:]
STAGE = ARGS[ARGS.index('--stage') + 1] if '--stage' in ARGS else 'full'

# ------------------------------------------------------------------------------------------------
# silhouette (side view, metres): f forward, z up. Withers 1.25 m, nose-to-rump along the spine ~2.05 m
# ------------------------------------------------------------------------------------------------
HS = 1.07                                           # head scale
NOSE = np.array([1.1739, 1.3697])
TILT = math.radians(30.0)
HD = np.array([-math.cos(TILT), math.sin(TILT)])   # from the nose toward the poll
HN = np.array([math.sin(TILT), math.cos(TILT)])    # toward the forehead


def HP(h, v):
    p = NOSE + HD * (h * HS) + HN * (v * HS)
    return float(p[0]), float(p[1])


def H(h, vt, vb, w, **kw):
    a, b = HP(h, vt), HP(h, vb)
    return S(a[0], a[1], b[0], b[1], w * HS, **kw)


BODY = [
    # head, nose -> poll
    H(0.010, -0.006, -0.070, 0.031, pa=2.4, pb=2.4),
    H(0.035, 0.002, -0.084, 0.037, pa=2.3, pb=2.2),
    H(0.075, 0.008, -0.090, 0.039, sub=1, pa=2.2),
    H(0.135, 0.017, -0.100, 0.043, sub=1, bias=0.55, pa=2.2),
    H(0.195, 0.029, -0.120, 0.056, sub=1, bias=0.64, pa=2.2, pb=1.8),
    H(0.250, 0.046, -0.145, 0.084, sub=1, bias=0.72, pa=2.3, pb=1.7),
    H(0.300, 0.058, -0.160, 0.091, sub=1, bias=0.70, pa=2.3, pb=1.7),
    H(0.350, 0.060, -0.150, 0.087, bias=0.66, pb=1.8, tag='ear'),
    H(0.400, 0.050, -0.130, 0.080, bias=0.60, tag='headcut'),
    # neck (thick rutting neck with mane), poll -> withers
    S(0.790, 1.628, 0.742, 1.412, 0.094),
    S(0.742, 1.590, 0.756, 1.330, 0.106),
    S(0.694, 1.538, 0.772, 1.225, 0.120),
    S(0.648, 1.482, 0.772, 1.105, 0.136),
    S(0.604, 1.424, 0.742, 0.985, 0.152),
    S(0.562, 1.370, 0.680, 0.870, 0.168),
    S(0.518, 1.320, 0.600, 0.765, 0.180, pa=1.8),
    # trunk
    S(0.468, 1.290, 0.515, 0.690, 0.190, pa=1.7, bias=0.45),
    S(0.400, 1.272, 0.430, 0.665, 0.196, pa=1.7, bias=0.45, tag='front'),
    S(0.330, 1.255, 0.345, 0.658, 0.204, pa=1.8, bias=0.45),
    S(0.200, 1.228, 0.215, 0.660, 0.228, pa=1.9, bias=0.45),
    S(0.030, 1.208, 0.045, 0.682, 0.245, bias=0.47),
    S(-0.140, 1.204, -0.125, 0.725, 0.240, bias=0.5),
    S(-0.260, 1.218, -0.240, 0.790, 0.222, bias=0.52),
    S(-0.345, 1.232, -0.330, 0.830, 0.210, pa=2.2, bias=0.55),
    S(-0.480, 1.246, -0.480, 0.850, 0.205, pa=2.3, bias=0.55, tag='hind'),
    S(-0.610, 1.230, -0.615, 0.872, 0.185, pa=2.3, bias=0.55),
    S(-0.672, 1.188, -0.668, 0.960, 0.135, pa=2.2),
    S(-0.712, 1.130, -0.694, 1.055, 0.062),
    # tail
    S(-0.728, 1.090, -0.698, 1.078, 0.030, tag='tail'),
    S(-0.732, 1.030, -0.698, 1.028, 0.030),
    S(-0.725, 0.975, -0.698, 0.975, 0.020),
]
NOSE_TIP = HP(-0.004, -0.038)
TAIL_TIP = (-0.712, 0.950)

FRONT_LEG = [
    S(0.520, 0.640, 0.338, 0.630, 0.050, x0=0.122),
    S(0.500, 0.575, 0.366, 0.575, 0.042, x0=0.118),
    S(0.468, 0.490, 0.400, 0.490, 0.029, x0=0.112),
    S(0.472, 0.418, 0.400, 0.406, 0.032, x0=0.108),      # carpus
    S(0.455, 0.355, 0.408, 0.355, 0.023, x0=0.106),
    S(0.452, 0.205, 0.410, 0.205, 0.021, x0=0.101),
    S(0.460, 0.138, 0.398, 0.126, 0.028, x0=0.099),      # fetlock
    S(0.470, 0.088, 0.418, 0.082, 0.025, x0=0.098),
    S(0.489, 0.054, 0.428, 0.046, 0.030, x0=0.097, tag='coronet'),
    S(0.512, 0.016, 0.430, 0.014, 0.033, x0=0.097),
    S(0.516, 0.003, 0.431, 0.003, 0.032, x0=0.097),
]
HIND_LEG = [
    S(-0.250, 0.820, -0.722, 0.860, 0.070, x0=0.132),
    S(-0.245, 0.750, -0.716, 0.790, 0.066, x0=0.130),    # stifle level
    S(-0.365, 0.650, -0.676, 0.680, 0.048, x0=0.124),
    S(-0.490, 0.560, -0.637, 0.575, 0.033, x0=0.118),
    S(-0.540, 0.495, -0.640, 0.515, 0.032, x0=0.114),    # hock
    S(-0.555, 0.430, -0.614, 0.435, 0.025, x0=0.112),
    S(-0.558, 0.280, -0.603, 0.280, 0.021, x0=0.107),
    S(-0.545, 0.142, -0.609, 0.130, 0.028, x0=0.104),    # fetlock
    S(-0.535, 0.090, -0.589, 0.084, 0.025, x0=0.103),
    S(-0.517, 0.054, -0.579, 0.046, 0.030, x0=0.102, tag='coronet'),
    S(-0.493, 0.016, -0.574, 0.014, 0.033, x0=0.102),
    S(-0.489, 0.003, -0.573, 0.003, 0.032, x0=0.102),
]

SPEC = dict(
    body=BODY, nose_tip=NOSE_TIP, tail_tip=TAIL_TIP,
    front_leg=FRONT_LEG, hind_leg=HIND_LEG,
    ear=dict(axis=(0.80, -0.42, 0.52), open=(0.45, 0.85, -0.15), length=0.20, width=0.105, depth=0.032, thick=0.008, base_r=0.027),
)

EYE = dict(h=0.250, v=0.012, x=0.070, r=0.0165)


def HX(x, h, v):
    f, z = HP(h, v)
    return (x, f, z)


def sculpt(ob):
    sc = ac.Sculpt(ob)
    # shoulder blade + muscle, point of shoulder, elbow
    sc.bump((0.21, 0.50, 0.98), (0.10, 0.14, 0.22), 0.028)
    sc.bump((0.15, 0.61, 0.93), 0.07, 0.012)
    sc.bump((0.125, 0.35, 0.69), 0.045, 0.012, direction=(0.2, -1.0, 0.0))
    # haunch / ham, hip bone, hock point
    sc.bump((0.22, -0.52, 0.96), (0.10, 0.18, 0.20), 0.045)
    sc.bump((0.15, -0.36, 1.17), 0.05, 0.008)
    sc.bump((0.114, -0.645, 0.53), 0.03, 0.012, direction=(0.0, -1.0, 0.4))
    # head: eye socket, brow, cheek
    sc.bump(HX(EYE['x'] + 0.01, EYE['h'], EYE['v']), 0.024, -0.007)
    sc.bump(HX(0.074, 0.255, 0.034), (0.02, 0.026, 0.012), 0.009)   # brow / upper lid
    sc.bump(HX(0.078, 0.245, -0.010), (0.02, 0.024, 0.010), 0.005)  # lower lid
    sc.bump(HX(0.072, 0.300, -0.075), 0.04, 0.006)
    sc.bump(HX(0.047, 0.335, 0.062), 0.024, 0.012)          # antler pedicles
    sc.bump(HX(0.050, 0.190, 0.020), (0.02, 0.05, 0.03), -0.004)  # hollow in front of the eye
    sc.bump(HX(0.017, 0.006, -0.024), 0.009, -0.006)             # nostrils
    # cloven hooves: groove on the front and sole of each hoof, toes slightly spread
    hoof = ac.get_group(ob, 'm_hoof')
    x, f = sc.P[:, 0], sc.P[:, 1]
    for kind, x0 in (('front', 0.097), ('hind', 0.102)):
        lo, hi = (0.2, 0.8) if kind == 'front' else (-0.8, -0.2)
        for sx in (1, -1):
            m = hoof * ((f > lo) & (f < hi)) * (x * sx > 0)
            g = m * np.exp(-((x - sx * x0) / 0.008) ** 2) * ac.sstep(-0.2, 0.5, sc.N[:, 1])
            sc.P[:, 1] -= 0.020 * g
            sc.P[:, 2] += 0.006 * g * (sc.P[:, 2] > 0.004)
            sc.P[:, 0] += sx * 0 + np.sign(x - sx * x0) * 0.003 * m * ac.sstep(0.0, 0.6, sc.N[:, 1])
    sc.P[:, 2] = np.where((hoof > 0.5) & (sc.P[:, 2] < 0.006), 0.0, sc.P[:, 2])
    sc.commit()
    return sc


def jaw_w(x, f, z):
    p = np.array([f, z]) - NOSE
    h = float(np.dot(p, HD)) / HS
    v = float(np.dot(p, HN)) / HS
    if h < 0.125:
        vm = -0.050 - 0.13 * h
        return float(ac.smoothstep((vm - v) / 0.02 + 0.5))
    vm = -0.066 - (h - 0.125) * 0.25
    return float(ac.smoothstep((vm - v) / 0.03 + 0.2) * (1.0 - ac.smoothstep((h - 0.125) / 0.20)))


def make_bones(ctx):
    B = [
        ('root', (0, 0, 0), (0, 0.30, 0), None),
        ('hips', (0, -0.50, 1.07), (0, -0.30, 1.09), 'root'),
        ('spine_1', (0, -0.30, 1.09), (0, -0.09, 1.06), 'hips'),
        ('spine_2', (0, -0.09, 1.06), (0, 0.13, 1.04), 'spine_1'),
        ('spine_3', (0, 0.13, 1.04), (0, 0.33, 1.04), 'spine_2'),
        ('chest', (0, 0.33, 1.04), (0, 0.52, 1.02), 'spine_3'),
        ('neck_1', (0, 0.52, 1.02), (0, 0.655, 1.31), 'chest'),
        ('neck_2', (0, 0.655, 1.31), (0, 0.745, 1.515), 'neck_1'),
        ('head', (0, 0.745, 1.515), HX(0, 0.08, -0.035), 'neck_2'),
        ('jaw', HX(0, 0.345, -0.085), HX(0, 0.03, -0.075), 'head'),
        ('tail_1', (0, -0.715, 1.115), (0, -0.718, 1.035), 'hips'),
        ('tail_2', (0, -0.718, 1.035), (0, -0.712, 0.955), 'tail_1'),
    ]
    for sd, sx in (('l', 1), ('r', -1)):
        E = ctx['ears']['ear_' + sd]
        base = np.array(E['base'])
        tip = np.array(E['tip'])
        B.append(('ear_' + sd, tuple(base), tuple(base + (tip - base) * 0.6), 'head'))
        B += [
            ('front_upper_' + sd, (sx * 0.135, 0.605, 0.93), (sx * 0.125, 0.385, 0.69), 'chest'),
            ('front_lower_' + sd, (sx * 0.125, 0.385, 0.69), (sx * 0.108, 0.436, 0.412), 'front_upper_' + sd),
            ('front_cannon_' + sd, (sx * 0.108, 0.436, 0.412), (sx * 0.099, 0.429, 0.132), 'front_lower_' + sd),
            ('front_hoof_' + sd, (sx * 0.099, 0.429, 0.132), (sx * 0.097, 0.505, 0.0), 'front_cannon_' + sd),
            ('hind_upper_' + sd, (sx * 0.115, -0.50, 1.03), (sx * 0.130, -0.315, 0.77), 'hips'),
            ('hind_lower_' + sd, (sx * 0.130, -0.315, 0.77), (sx * 0.114, -0.595, 0.505), 'hind_upper_' + sd),
            ('hind_cannon_' + sd, (sx * 0.114, -0.595, 0.505), (sx * 0.104, -0.577, 0.136), 'hind_lower_' + sd),
            ('hind_hoof_' + sd, (sx * 0.104, -0.577, 0.136), (sx * 0.102, -0.502, 0.0), 'hind_cannon_' + sd),
        ]
    return B


SKIN = dict(
    chain=['head', 'neck_2', 'neck_1', 'chest', 'spine_3', 'spine_2', 'spine_1', 'hips', 'tail_1', 'tail_2'],
    blend={'head': 0.05, 'neck_2': 0.10, 'neck_1': 0.15, 'chest': 0.10, 'spine_3': 0.10, 'spine_2': 0.10, 'spine_1': 0.11,
           'tail_1': 0.035, 'tail_2': 0.03},
    jaw=jaw_w,
    leg=dict(front=dict(R=0.26, wmax=0.55, hole=0.5, blend=(0.06, 0.035, 0.03), mix=[0.3, 0.08], parent='chest'),
             hind=dict(R=0.30, wmax=0.65, hole=0.6, blend=(0.08, 0.045, 0.03), mix=[0.35, 0.15, 0.03], parent='hips')),
)


def build_model(mats):
    cage, ctx = ac.build_animal_cage(SPEC)
    bones = make_bones(ctx)
    ac.assign_skin(cage, ctx, bones, SKIN)
    ob = cage.to_object('body', mats)
    ac.subdivide(ob, 1)
    sculpt(ob)
    eyes = []
    for side in (1, -1):
        f, z = HP(EYE['h'], EYE['v'])
        v, fc = ac.uv_sphere(ac.bl(side * EYE['x'], f, z), EYE['r'])
        e = ac.mesh_object('eye', v, fc, mats)
        e.data.polygons.foreach_set('material_index', [2] * len(e.data.polygons))
        e.vertex_groups.new(name='head').add(list(range(len(v))), 1.0, 'REPLACE')
        eyes.append(e)
    ob = ac.join_objects([ob] + eyes, 'body')
    arm = ac.build_armature(NAME, bones)
    deform, masks, bad = ac.finalize_weights(ob, [b[0] for b in bones])
    ac.log('unweighted verts:', bad)
    ac.bind(ob, arm)
    rig = ac.Rig(arm)
    return ob, arm, rig, ctx, masks


# ------------------------------------------------------------------------------------------------
# antlers: 12-point autumn rack (6 points a side), separate skinned node `antlers`
# ------------------------------------------------------------------------------------------------
def build_antlers(mats, region):
    fp, zp = HP(0.335, 0.066)
    B0 = np.array([0.050, fp, zp])
    beam_c = [B0 + np.array(d) * 0.84 for d in ((0, 0.005, -0.02), (0.012, -0.012, 0.03), (0.075, -0.11, 0.17), (0.18, -0.25, 0.33),
                                                 (0.28, -0.33, 0.52), (0.335, -0.325, 0.70), (0.33, -0.255, 0.86), (0.295, -0.17, 0.97))]
    beam = ac.spline_path(beam_c, 17)
    br = [0.034, 0.045, 0.033, 0.032, 0.031, 0.030, 0.029, 0.028, 0.027, 0.026, 0.025, 0.024, 0.022, 0.020, 0.016, 0.011, 0.005]

    def tine(i0, offs, r0, n=8):
        st = beam[i0]
        pts = ac.spline_path([st] + [st + np.array(o) * 0.9 for o in offs], n)
        rr = [r0 * (1.0 - 0.80 * (k / (n - 1.0)) ** 1.3) for k in range(n)]
        return pts, rr

    T = ac.TubeSet()
    T.add([ac.bl(*p) for p in beam], br, sides=8)
    tines = [
        tine(1, ((0.012, 0.09, 0.005), (0.030, 0.19, 0.035), (0.040, 0.255, 0.105), (0.040, 0.275, 0.175)), 0.017),   # brow
        tine(3, ((0.030, 0.08, 0.02), (0.065, 0.16, 0.07), (0.080, 0.20, 0.15)), 0.015),                               # bez
        tine(8, ((0.035, 0.09, 0.04), (0.065, 0.165, 0.12), (0.070, 0.195, 0.22)), 0.016),                             # trez
        tine(13, ((-0.01, 0.07, 0.06), (-0.025, 0.115, 0.15), (-0.03, 0.125, 0.23)), 0.014),                           # crown, forward
        tine(13, ((-0.055, -0.02, 0.06), (-0.105, -0.045, 0.14), (-0.125, -0.05, 0.22)), 0.014),                       # crown, inner
    ]
    for pts, rr in tines:
        T.add([ac.bl(*p) for p in pts], rr, sides=6)
    T.mirrored()
    ob, vinfo = T.build('antlers', mats, region, rows=3)
    return ob


# ------------------------------------------------------------------------------------------------
# textures: autumn coat
# ------------------------------------------------------------------------------------------------
def mix(a, b, t):
    t = np.clip(t, 0, 1)[..., None]
    return a * (1 - t) + np.asarray(b, dtype=float) * t


def paint(A, ao):
    S = A.size
    P, N, F, M = A.P, A.N, A.F, A.mask
    x, f, z = P[..., 0], P[..., 1], P[..., 2]
    ax = np.abs(x)
    up = N[..., 2]
    leg, hoof, ear, inear, tail = F['m_leg'], F['m_hoof'], F['m_ear'], F['m_inear'], F['m_tail']
    head, neck, ant = F['w_head'], F['w_neck'], F['m_antler']
    trunk = np.clip(1 - leg - head - neck - ear - tail - ant, 0, 1)
    hh = ((f - NOSE[0]) * HD[0] + (z - NOSE[1]) * HD[1]) / HS
    hv = ((f - NOSE[0]) * HN[0] + (z - NOSE[1]) * HN[1]) / HS
    n1 = ac.fbm3(P, 7.0, 4, 3)
    n2 = ac.fbm3(P, 26.0, 3, 9)
    rng = np.random.default_rng(11)
    wn = rng.random((S, S)).astype(np.float32)
    lsc = np.clip(0.55 + 0.45 * neck - 0.15 * head - 0.2 * leg, 0.3, 1.0)
    fine = ac.norm01(A.lic(wn, 14, lsc), M)
    coarse = ac.norm01(A.lic(ac.blur(rng.random((S, S)).astype(np.float32), 1), 22, lsc), M)
    strand = ac.norm01(0.6 * fine + 0.4 * coarse, M)
    pebble = ac.norm01(ac.blur(rng.random((S, S)).astype(np.float32), 1), M)
    edge = (n2 - 0.5) * 0.5 + (strand - 0.5) * 0.35            # hairy edges for the pattern boundaries

    body = np.array([0.440, 0.320, 0.215])
    col = np.broadcast_to(body, P.shape).copy()
    # countershading on the trunk
    col = mix(col, (0.335, 0.245, 0.170), ac.sstep(0.30, 0.95, up + edge * 0.3) * (trunk + neck * 0.5))
    col = mix(col, (0.520, 0.415, 0.300), ac.sstep(0.05, -0.45, up + edge * 0.3) * trunk)
    belly = ac.sstep(-0.50, -0.92, up + edge * 0.25) * trunk * ac.sstep(1.02, 0.86, z)
    col = mix(col, (0.640, 0.555, 0.440), belly)
    col = mix(col, (0.215, 0.150, 0.105), ac.sstep(0.045, 0.012, ax + edge * 0.02) * ac.sstep(0.6, 0.9, up) * (trunk + neck) * 0.75)   # dorsal stripe
    # neck and mane (dark, shaggy)
    mane = neck * ac.sstep(0.35, 0.95, 1 - head)
    col = mix(col, (0.245, 0.170, 0.115), mane * 0.95)
    col = mix(col, (0.180, 0.125, 0.090), mane * ac.sstep(0.2, -0.6, up + edge * 0.4))
    # rump patch + tail
    rd = np.sqrt(((f + 0.71) / 0.25) ** 2 + ((z - 1.04) / 0.24) ** 2 + (x / 0.21) ** 2) + edge * 0.35
    rump = ac.sstep(1.0, 0.82, rd) * (1 - leg * ac.sstep(0.95, 0.80, z))
    border = ac.sstep(1.25, 1.02, rd) * (1 - rump) * ac.sstep(0.95, 1.15, z) * (1 - leg)
    col = mix(col, (0.200, 0.140, 0.100), border * 0.8)
    col = mix(col, (0.860, 0.770, 0.590), rump)
    col = mix(col, (0.620, 0.430, 0.270), tail * ac.sstep(-0.2, 0.3, -N[..., 1] + edge * 0.3))
    # legs
    legc = mix(np.broadcast_to(np.array([0.360, 0.265, 0.185]), P.shape), (0.225, 0.165, 0.120), ac.sstep(0.0, 0.8, N[..., 1] + edge * 0.4))
    inner = ac.sstep(0.15, 0.7, -N[..., 0] * np.sign(x) + edge * 0.3)
    legc = mix(legc, (0.610, 0.525, 0.415), inner * ac.sstep(0.25, 0.60, z))
    legc = mix(legc, (0.300, 0.230, 0.175), ac.sstep(0.45, 0.20, z) * 0.6)
    col = mix(col, legc, leg * ac.sstep(0.90, 0.72, z + edge * 0.05))
    col = mix(col, (0.600, 0.515, 0.400), leg * inner * ac.sstep(0.70, 0.90, z) * 0.8)
    # head
    hc = np.broadcast_to(np.array([0.470, 0.375, 0.285]), P.shape).copy()
    hc = mix(hc, (0.330, 0.250, 0.185), ac.sstep(0.2, 0.9, up) * ac.sstep(0.10, 0.22, hh) * 0.8)        # forehead / nose bridge
    hc = mix(hc, (0.640, 0.575, 0.480), ac.sstep(0.115, 0.07, hh + edge * 0.02))                          # pale muzzle
    vm = -0.050 - 0.13 * hh
    hc = mix(hc, (0.790, 0.745, 0.660), ac.sstep(0.004, 0.02, vm - hv) * ac.sstep(0.17, 0.10, hh))        # chin
    hc = mix(hc, (0.600, 0.530, 0.430), ac.sstep(-0.02, -0.07, up) * ac.sstep(0.14, 0.24, hh) * 0.7)      # jaw / throat
    mouth = np.exp(-((hv - vm) / 0.0035) ** 2) * (hh < 0.128) * (hh > 0.004)
    hc = mix(hc, (0.090, 0.070, 0.060), mouth * 0.9)
    nose = ac.sstep(0.030, 0.020, hh + (pebble - 0.5) * 0.004) * ac.sstep(-0.062, -0.050, hv)
    nose = np.maximum(nose, np.exp(-(((ax - 0.017) / 0.010) ** 2 + ((hh - 0.008) / 0.012) ** 2 + ((hv + 0.024) / 0.010) ** 2)))
    hc = mix(hc, (0.060, 0.052, 0.050), nose)
    fe, ze = HP(EYE['h'], EYE['v'])
    de = np.sqrt((ax - EYE['x']) ** 2 + (f - fe) ** 2 + (z - ze) ** 2)
    hc = mix(hc, (0.640, 0.570, 0.470), ac.sstep(0.050, 0.030, de) * 0.55)
    hc = mix(hc, (0.100, 0.075, 0.060), ac.sstep(0.027, 0.020, de))
    tear = np.exp(-((hv - (EYE['v'] - 0.012 - (EYE['h'] - hh) * 0.35)) / 0.004) ** 2) * ac.sstep(0.185, 0.205, hh) * ac.sstep(0.238, 0.225, hh) * (ax > 0.03)
    hc = mix(hc, (0.110, 0.085, 0.070), tear * 0.85)
    col = mix(col, hc, head * (1 - ear))
    # ears
    ec = mix(np.broadcast_to(np.array([0.400, 0.310, 0.230]), P.shape), (0.800, 0.730, 0.610), inear * ac.sstep(0.25, 0.6, F['eart']))
    ec = mix(ec, (0.200, 0.150, 0.110), ac.sstep(0.80, 1.0, F['eart']) * 0.7)
    col = mix(col, ec, ear)
    # fur strands and mottling
    col = col * (0.83 + 0.34 * strand)[..., None] * (0.88 + 0.24 * n1)[..., None]
    # hooves and antlers
    hf = np.broadcast_to(np.array([0.085, 0.075, 0.070]), P.shape) * (0.8 + 0.5 * coarse)[..., None]
    col = mix(col, hf, ac.sstep(0.45, 0.75, hoof))
    groove = ac.norm01(A.lic(ac.blur(rng.random((S, S)).astype(np.float32), 1), 30), M)
    tip = ac.sstep(0.70, 0.86, F['flow']) * ant
    ac_ = mix(np.broadcast_to(np.array([0.330, 0.215, 0.125]), P.shape) * (0.55 + 0.75 * groove)[..., None], (0.870, 0.810, 0.680), tip)
    col = mix(col, ac_, ant)
    aosoft = np.clip(ao, 0, 1)
    col = col * (0.62 + 0.38 * aosoft)[..., None]

    # height -> normal
    hgt = strand.copy()
    hgt = hgt * (1 - nose) + pebble * nose * 0.8
    hgt -= mouth * 1.2
    hgt = np.where(hoof > 0.6, coarse * 0.5, hgt)
    hgt = np.where(ant > 0.5, groove * (1 - 0.7 * tip) + pebble * 0.35 * (1 - tip), hgt)
    stren = 1.7 + 1.3 * mane + 1.2 * ant - 0.6 * head * (1 - mane)
    nrm = ac.height_to_normal(hgt, stren)

    rough = 0.86 + 0.08 * (strand - 0.5)
    rough = np.where(nose > 0.5, 0.42, rough)
    rough = np.where(hoof > 0.6, 0.50 + 0.2 * coarse, rough)
    rough = np.where(ant > 0.5, 0.72 - 0.30 * tip, rough)
    orm = np.stack([aosoft, np.clip(rough, 0, 1), np.zeros_like(rough)], axis=2)
    return A.dilate(col.astype(np.float32)), A.dilate((nrm * 0.5 + 0.5).astype(np.float32)), A.dilate(orm.astype(np.float32))


TEX = 1024
BAND = 0.135          # bottom band of the atlas reserved for the antlers


def build_full():
    ac.reset_scene()
    tmp = [bpy.data.materials.new(n) for n in ('coat_tmp', 'hoof_tmp', 'eye_tmp')]
    ob, arm, rig, ctx, masks = build_model(tmp)
    antlers = build_antlers([tmp[0]], (0.004, 0.004, 0.996, BAND - 0.004))
    G = ac.all_groups(ob)
    w_head = G['head'] + G['jaw']
    w_neck = G['neck_1'] + G['neck_2']
    me = ob.data
    fv = [list(p.vertices) for p in me.polygons]

    def island_scale(faces):
        vs = np.unique(np.concatenate([fv[i] for i in faces]))
        if masks['m_ear'][vs].mean() > 0.5:
            return 1.25
        if w_head[vs].mean() > 0.6:
            return 1.7
        return 1.0

    ac.unwrap_and_pack(ob, island_scale, region=(0.0, BAND + 0.004, 1.0, 1.0), skip_mat=2)
    ac.log('unwrapped')
    A = ac.Atlas(TEX)
    attrs = dict(masks)
    attrs.update(w_head=w_head, w_neck=w_neck, m_antler=np.zeros(len(me.vertices)))
    A.add_object(ob, attrs)
    na = len(antlers.data.vertices)
    A.add_object(antlers, dict(flow=ac.get_group(antlers, 'flow'), m_antler=np.ones(na)))
    down = np.concatenate([np.clip(1 - masks['m_leg'] - w_head - masks['m_ear'] - masks['m_tail'], 0, 1) * 0.55 + w_neck * 0.5, np.zeros(na)])
    A.rasterize(down=down)
    ac.log('rasterised, coverage %.1f%%' % (100.0 * A.mask.mean()))
    ac.remove_groups(antlers, ['flow'])
    ao = ac.bake_ao([ob, antlers], TEX, samples=24)
    ac.log('AO baked')
    col, nrm, orm = paint(A, ao)
    paths = [ac.save_png(os.path.join(ac.CACHE, '%s_%s.png' % (NAME, n)), a) for n, a in (('basecolor', col), ('normal', nrm), ('orm', orm))]
    ib, inn, io = ac.load_image(paths[0], True), ac.load_image(paths[1], False), ac.load_image(paths[2], False)
    coat = ac.pbr_material('coat', ib, inn, io, sheen=0.55, sheen_tint=(0.85, 0.74, 0.60), sheen_rough=0.55)
    hoofm = ac.pbr_material('hoof', ib, inn, io)
    antm = ac.pbr_material('antler', ib, inn, io)
    eyem = ac.eye_material('eye')
    for i, m in enumerate((coat, hoofm, eyem)):
        ob.material_slots[i].material = m
    antlers.material_slots[0].material = antm
    for m in tmp:
        bpy.data.materials.remove(m)
    ac.rigid_bind(antlers, arm, 'head')
    ac.log('textures + materials done')
    return ob, antlers, arm, rig, ctx


def test_poses(rig):
    """A few stress poses to judge the skinning."""
    out = {}
    P = ac.Pose()
    W, B = ac.fk(rig, P)
    out['rest'] = B
    # walk-like split with planted feet
    P = ac.Pose().o('hips', z=-0.02)
    W, _ = ac.fk(rig, P)
    st = {}
    for leg, df, lift, al, ga in (('front_l', 0.30, 0, 0, 0), ('front_r', -0.30, 0.0, 0.5, 0.0), ('hind_l', -0.32, 0, 0.5, 0), ('hind_r', 0.30, 0.0, 0, 0)):
        toe = rig.legs[leg]['toe'] + np.array([0, df, lift])
        ac.solve_leg(rig, P, W, leg, toe, alpha=al, gamma=ga, scap=SCAP, stats=st)
    ac.log('split over-reach', st)
    out['split'] = ac.fk(rig, P)[1]
    # swing: lifted and flexed legs
    P = ac.Pose()
    W, _ = ac.fk(rig, P)
    for leg, df, lift, al, ga in (('front_l', 0.05, 0.16, 1.0, 1.2), ('front_r', 0.0, 0.0, 0, 0.0), ('hind_l', 0.0, 0, 0.0, 0), ('hind_r', 0.05, 0.16, 0.8, 0.7)):
        toe = rig.legs[leg]['toe'] + np.array([0, df, lift])
        ac.solve_leg(rig, P, W, leg, toe, alpha=al, gamma=ga, scap=SCAP, stats=st)
    out['swing'] = ac.fk(rig, P)[1]
    # grazing
    P = ac.Pose().o('hips', z=-0.03).r('spine_3', p=-0.05).r('chest', p=-0.12).r('neck_1', p=-1.25).r('neck_2', p=-0.55).r('head', p=0.35)
    W, _ = ac.fk(rig, P)
    for leg in rig.legs:
        ac.solve_leg(rig, P, W, leg, rig.legs[leg]['toe'], scap=SCAP, stats=st)
    out['graze'] = ac.fk(rig, P)[1]
    # head turned + up
    P = ac.Pose().r('neck_1', p=0.25, y=0.5).r('neck_2', p=0.15, y=0.4).r('head', p=-0.3, y=0.3).r('ear_l', y=-0.6).r('jaw', p=-0.25).r('tail_1', p=0.8)
    out['look'] = ac.fk(rig, P)[1]
    return out


SCAP = dict(k=0.55, pivot=(-0.17, 0.20), max=0.42)
R = math.radians
AP = dict(
    size=1.0, nose=(0.0, NOSE[0], NOSE[1]), scap=SCAP,
    walk=dict(T=1.10, v=1.05, duty=dict(front=0.63, hind=0.63), f0=dict(front=0.0, hind=0.02), lift=dict(front=0.10, hind=0.075),
              flex=dict(front=0.95, hind=0.50), toe_off=0.5, swing_toe=0.85, drop=-0.012, bob=0.007, yaw=0.045, roll=0.025, nod=0.035),
    trot=dict(T=0.64, v=2.9, duty=dict(front=0.42, hind=0.42), f0=dict(front=0.02, hind=0.04), lift=dict(front=0.17, hind=0.13),
              flex=dict(front=1.35, hind=0.80), toe_off=0.6, swing_toe=1.0, drop=-0.030, bob=0.016, yaw=0.03, roll=0.012, nod=0.012,
              neck=-0.06, ears=0.15, tail=0.05, bob_ph=1.9),
    run=dict(T=0.46, v=9.0, duty=dict(front=0.20, hind=0.22), f0=dict(front=0.10, hind=0.11), lift=dict(front=0.30, hind=0.24),
             flex=dict(front=2.0, hind=1.15), toe_off=0.7, swing_toe=1.1, stance_flex=dict(front=0.0, hind=0.12),
             drop=-0.075, bob=0.045, bob_ph=0.90, spine=0.20, flex_ph=0.90, pitch=0.075, pitch_ph=0.15, neck=-0.22, ears=0.55, tail=-0.35),
    swim=dict(T=0.85, v=1.3, swim=True, duty=dict(front=0.5, hind=0.5), f0=dict(front=0.05, hind=0.0), lift=dict(front=0.16, hind=0.14),
              flex=dict(front=0.9, hind=0.6), **{'raise': 0.30}, drop=0.0, bob=0.006, yaw=0.02, roll=0.03, nod=0.01, neck=-0.30, ears=0.3),
    graze=dict(hips=0.055, drop=0.0, spine=0.04, chest=0.07, n1=0.60, n2=0.22, head=0.44, target=0.035, hi=2.8, jaw=0.10),
    alert=dict(n1=0.15, n2=0.10, head=0.14, ears=0.35, tail=0.3),
    idle=dict(look=0.12, tail=0.5),
    lie=dict(front=(R(-55), R(88), R(-76), R(-90)), hind=(R(62), R(-73), R(88), R(80)), lean_f=0.03, lean_h=0.16,
             neck=(0.10, 0.0, -0.05), hz0=-0.62),
    death=dict(T=2.0, roll=-1.50, neck=(-0.80, -0.25, 0.55), buckle=0.22, droop=0.30,
               down_f=(R(-25), R(45), R(-25), R(10)), up_f=(R(-35), R(58), R(-38), R(0)),
               down_h=(R(50), R(-55), R(5), R(40)), up_h=(R(58), R(-45), R(18), R(45))),
)
ANIM_PICKS = [('walk', 0.0, 'side'), ('walk', 0.25, 'side'), ('walk', 0.5, 'side'), ('walk', 0.75, 'front34'),
              ('trot', 0.0, 'side'), ('trot', 0.25, 'side'), ('run', 0.0, 'side'), ('run', 0.2, 'side'),
              ('run', 0.4, 'side'), ('run', 0.6, 'side'), ('run', 0.85, 'side'), ('run', 0.6, 'front34'),
              ('eat', 0.3, 'side'), ('eat', 0.3, 'front34'), ('alert', 1.0, 'side'), ('idle', 0.3, 'front34'),
              ('lie', 0.0, 'side'), ('lie', 0.0, 'front34'), ('lie_down', 0.3, 'side'), ('lie_down', 0.6, 'side'),
              ('lie_down', 0.75, 'side'), ('death', 0.35, 'front34'), ('death', 1.0, 'front34'), ('death', 1.0, 'top')]


def build_shape():
    ac.reset_scene()
    clay = ac.clay_material()
    hoof = ac.clay_material('hoofclay', (0.12, 0.10, 0.09))
    eyem = ac.clay_material('eyeclay', (0.02, 0.02, 0.02))
    cage, ctx = ac.build_animal_cage(SPEC)
    ob = cage.to_object('body', (clay, hoof, eyem))
    ac.subdivide(ob, 1)
    sculpt(ob)
    # eyes
    for side in (1, -1):
        f, z = HP(EYE['h'], EYE['v'])
        v, fc = ac.uv_sphere(ac.bl(side * EYE['x'], f, z), EYE['r'])
        e = ac.mesh_object('eye', v, fc, (clay, hoof, eyem))
        e.data.polygons.foreach_set('material_index', [2] * len(e.data.polygons))
    return ob, ctx


def main():
    if STAGE == 'shape':
        ob, ctx = build_shape()
        P = ac.get_P(ob)
        ac.log('verts', len(P), 'faces', len(ob.data.polygons), 'bbox', P.min(0).round(3), P.max(0).round(3))
        ac.setup_preview_scene(samples=16)
        ac.render_views(NAME + '_shape', ['side', 'front34', 'rear34', 'top', 'front', 'rear'], (-0.3, -0.78, 0.0), (0.3, 1.27, 1.8),
                        sheet=NAME + '_shape_sheet.png', cols=3, res=(800, 500))
        ac.render_views(NAME + '_shapehead', ['front34', 'side'], (-0.15, 0.72, 1.3), (0.15, 1.27, 1.8), res=(800, 500),
                        sheet=NAME + '_shape_head.png', cols=2)
        return
    if STAGE == 'look':
        ob, antlers, arm, rig, ctx = build_full()
        ac.setup_preview_scene(samples=32)
        ac.render_views(NAME + '_look', ['side', 'front34', 'rear34', 'top'], (-0.45, -0.80, 0.0), (0.45, 1.25, 2.55),
                        sheet=NAME + '_look_sheet.png', cols=2)
        ac.render_views(NAME + '_head', ['front34', 'side'], (-0.20, 0.70, 1.25), (0.20, 1.25, 1.80), res=(960, 540),
                        sheet=NAME + '_head_sheet.png', cols=2, samples=48)
        return
    if STAGE == 'full':
        ob, antlers, arm, rig, ctx = build_full()
        fe, ze = HP(EYE['h'], EYE['v'])
        info = dict(
            species='red deer (Cervus elaphus), stag in autumn coat',
            dimensions=dict(shoulder_height=1.25, head_body_length=2.05, antler_top=round(float(ac.get_P(antlers)[:, 2].max()), 2)),
            variants=dict(stag=dict(show=['antlers'], scale=1.0), hind=dict(hide=['antlers'], scale=0.88)),
            pivots=dict(head_bone='head', eye_l=ac.gl((EYE['x'], fe, ze)), eye_r=ac.gl((-EYE['x'], fe, ze)), muzzle=ac.gl((0, NOSE[0], NOSE[1])),
                        vitals=dict(center=ac.gl((0, 0.36, 0.90)), radius=0.14, bone='chest'),
                        head_center=ac.gl((0, 0.93, 1.47)), back_height=1.21),
            budget=dict(triangles_max=16000, file_kb_max=3072, bones_max=40),
        )
        boxes = dict(body=((-0.45, -0.80, 0.0), (0.45, 1.25, 2.50)), head=((-0.20, 0.70, 1.25), (0.20, 1.25, 1.80)),
                     anim=((-0.5, -1.15, 0.0), (0.5, 1.55, 2.45)))
        picks = [('walk', 0.12, 'side'), ('walk', 0.62, 'front34'), ('trot', 0.25, 'side'), ('run', 0.43, 'side'), ('run', 0.86, 'side'),
                 ('run', 0.6, 'front34'), ('eat', 0.3, 'side'), ('eat', 0.3, 'front34'), ('alert', 1.0, 'front34'),
                 ('lie', 0.0, 'front34'), ('lie_down', 0.45, 'side'), ('death', 1.0, 'front34')]
        ac.finish(NAME, ob, [antlers], arm, rig, AP, info, boxes, picks)
        return
    if STAGE == 'anim':
        ac.reset_scene()
        mats = (ac.clay_material(), ac.clay_material('hoofclay', (0.12, 0.10, 0.09)), ac.clay_material('eyeclay', (0.02, 0.02, 0.02)))
        ob, arm, rig, ctx, masks = build_model(mats)
        an = ac.Animator(rig, ob, [], AP)
        clips, meta = ac.standard_clips(an)
        ac.log('clips', {k: v['duration'] for k, v in meta.items()})
        ac.setup_preview_scene(samples=10)
        ac.preview_clips(rig, clips, NAME, ANIM_PICKS, (-0.5, -1.15, 0.0), (0.5, 1.55, 1.85))
        return
    if STAGE == 'rig':
        ac.reset_scene()
        mats = (ac.clay_material(), ac.clay_material('hoofclay', (0.12, 0.10, 0.09)), ac.clay_material('eyeclay', (0.02, 0.02, 0.02)))
        ob, arm, rig, ctx, masks = build_model(mats)
        ac.setup_preview_scene(samples=16)
        poses = test_poses(rig)
        paths = []
        for nm, B in poses.items():
            ac.apply_pose(rig, B)
            paths += ac.render_views(NAME + '_pose_' + nm, ['side', 'front34'], (-0.3, -0.85, 0.0), (0.3, 1.35, 1.8), res=(800, 500))
        ac.contact_sheet(paths, os.path.join(ac.PREVIEWS, NAME + '_poses.png'), cols=4)
        return


main()
