"""Wild Horizons - red fox (Vulpes vulpes).

    python3 -I tools/blender/build_fox.py [--fast] [--mesh] [--noprev]

Rebuilds mesh, UVs, baked textures, armature, skin weights and all clips, exports the raw GLB to
tools/.cache/animals/fox_raw.glb, then optimises it to assets/models/animals/fox.glb and writes the spec.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from animal_common_small import *  # noqa: E402,F401

NAME = 'fox'

# ----------------------------------------------------------------------------------------------
# anatomy (metres; x left, y back, z up): 0.38 m at the withers, head + body 0.72 m, brush 0.41 m
# ----------------------------------------------------------------------------------------------
SPINE = [
    # brush: thin root, very bushy, white tip, carried low and straight
    dict(y=.705, z=.212, hw=.017, ht=.017, cap=.022),
    dict(y=.660, z=.224, hw=.038, ht=.038),
    dict(y=.590, z=.245, hw=.053, ht=.053),
    dict(y=.500, z=.270, hw=.057, ht=.057),
    dict(y=.410, z=.300, hw=.048, ht=.048),
    dict(y=.345, z=.325, hw=.033, ht=.033),
    dict(y=.312, z=.338, hw=.025, ht=.023, hb=.027),
    # rump
    dict(y=.292, z=.305, hw=.052, ht=.052, hb=.064, tilt=0, tag='rump'),
    dict(y=.255, z=.290, hw=.068, ht=.071, hb=.077, tilt=0),
    dict(y=.195, z=.285, hw=.073, ht=.079, hb=.074, tilt=0),
    dict(y=.120, z=.288, hw=.067, ht=.079, hb=.068, tilt=0),
    dict(y=.040, z=.290, hw=.073, ht=.081, hb=.080, tilt=0),
    dict(y=-.030, z=.290, hw=.077, ht=.085, hb=.092, tilt=0, tag='rib'),
    dict(y=-.100, z=.290, hw=.075, ht=.091, hb=.098, tilt=0, eb=1.9),
    dict(y=-.160, z=.296, hw=.067, ht=.085, hb=.088, tilt=6),
    # neck
    dict(y=-.200, z=.328, hw=.055, ht=.067, hb=.070),
    dict(y=-.235, z=.378, hw=.047, ht=.053, hb=.057),
    dict(y=-.265, z=.422, hw=.043, ht=.046, hb=.050),
    # head: flat wedge skull with cheek ruff, long narrow muzzle
    dict(y=-.290, z=.446, hw=.047, ht=.040, hb=.045, dens=1.6),
    dict(y=-.315, z=.456, hw=.052, ht=.038, hb=.045, et=2.2, dens=1.8),
    dict(y=-.340, z=.453, hw=.043, ht=.033, hb=.039, et=2.2, dens=1.9),
    dict(y=-.358, z=.445, hw=.029, ht=.023, hb=.029, et=2.4, dens=1.9),
    dict(y=-.385, z=.438, hw=.020, ht=.017, hb=.021, et=2.4, dens=1.9),
    dict(y=-.410, z=.433, hw=.016, ht=.014, hb=.017, et=2.4, dens=1.9),
    dict(y=-.423, z=.434, hw=.011, ht=.0105, hb=.012, dens=1.9, cap=.005),
]

FRONT_LEG = [
    (.048, -.098, .185, .035, .025),
    (.048, -.100, .150, .023, .018),
    (.048, -.105, .105, .016, .014),
    (.048, -.110, .066, .015, .0135),
    (.048, -.112, .042, .014, .013),
    (.048, -.122, .024, .025, .019, 'h'),
    (.048, -.126, .009, .028, .021, 'h'),
]
FRONT_TIP = (.048, -.125, .0)
HIND_LEG = [
    (.050, .215, .205, .062, .031),
    (.052, .225, .170, .044, .025),
    (.053, .250, .140, .030, .020),
    (.053, .270, .118, .023, .017),
    (.053, .282, .100, .020, .016),
    (.053, .283, .070, .015, .014),
    (.053, .280, .043, .014, .013),
    (.053, .268, .024, .025, .019, 'h'),
    (.053, .264, .009, .028, .021, 'h'),
]
HIND_TIP = (.053, .265, .0)

JAW = [
    dict(y=-.325, z=.413, hw=.023, ht=.006, hb=.010, et=2.4),
    dict(y=-.360, z=.414, hw=.017, ht=.006, hb=.009),
    dict(y=-.395, z=.416, hw=.012, ht=.005, hb=.008),
    dict(y=-.414, z=.419, hw=.008, ht=.004, hb=.006, cap=.004),
]

EAR_MID = [(.028, -.302, .480), (.034, -.300, .510), (.040, -.297, .545), (.045, -.294, .574)]
EAR_W = [.027, .029, .021, .009]

EYE = dict(hint=(.025, -.346, .470), look=(.6, -.72, .28), r=.0082, iris='#b8791c', pupil='slit', iris_r=.80,
           pupil_r=.42, embed=.5)

J = dict(
    hips=(0, .210, .315), spine_1=(0, .130, .325), spine_2=(0, .040, .330), chest=(0, -.050, .330),
    neck_1=(0, -.165, .335), neck_2=(0, -.225, .385), head=(0, -.275, .435), head_tip=(0, -.400, .440),
    jaw=(0, -.325, .423), jaw_tip=(0, -.418, .416),
    tail=[(0, .300, .338), (0, .380, .312), (0, .460, .284), (0, .540, .260), (0, .620, .237), (0, .722, .208)],
    ear=(.031, -.300, .486), ear_tip=(.046, -.293, .584),
    shoulder=(.045, -.150, .270), elbow=(.048, -.085, .195), wrist=(.048, -.108, .066), fpaw=(.048, -.114, .024),
    ftoe=(.048, -.152, .008),
    hip=(.048, .220, .300), stifle=(.052, .165, .205), hock=(.053, .285, .105), hpaw=(.053, .276, .024),
    htoe=(.053, .238, .008),
)
HZ, HW = J['hips'][2], .075


def build_mesh():
    cg = Cage()
    sp = cg.add_sagittal(SPINE, 'spine', n=16)
    for side, s in ((1, 'l'), (-1, 'r')):
        cg.add_leg(sp, 'rib', 5, FRONT_LEG, FRONT_TIP, 'legf', 'legf_' + s, side)
        cg.add_leg(sp, 'rump', 4, HIND_LEG, HIND_TIP, 'legh', 'legh_' + s, side, ni=3, nk=3)
        mids = [(side * p[0], p[1], p[2]) for p in EAR_MID]
        cg.add_leaf(mids, EAR_W, (side * .85, .5, 0), .007, 'ear', 'ear_' + s, curl=.55, dens=1.6, flip=side > 0,
                    tip_len=.012)
    cg.add_sagittal(JAW, 'jaw', n=8, vkind='limb')
    axes = cg.axes
    body = cg.to_object(NAME + '_body')
    groups = read_groups(body)
    sc = Sculpt(body, groups)
    so = ('spine',)
    sc.bulge((.060, -.150, .290), (.04, .05, .06), .006, parts=so)        # shoulder
    sc.bulge((.066, .215, .270), (.045, .06, .07), .005, parts=so)        # thigh
    sc.bulge((0, -.192, .262), .035, .006, parts=so)                       # chest front
    sc.bulge((.048, -.062, .198), .018, .005, dir=(0, 1, 0))               # elbow
    sc.bulge((.053, .297, .108), .013, .005, dir=(0, .9, .4))              # hock
    sc.bulge(EYE['hint'], .015, -.004, parts=so)                           # eye socket
    sc.bulge((.022, -.338, .487), .014, .0025, parts=so)                   # brow
    sc.bulge((.046, -.312, .440), (.02, .025, .025), .006, parts=so)       # cheek ruff
    return body, axes, groups


def paint(g, eye_c):
    P, N, m = g.P, g.N, g.m
    spine, legf, legh, ear, jaw = m['p_spine'], m['p_legf'], m['p_legh'], m['p_ear'], m['p_jaw']
    a = m['a']
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    rust, dark, pale = srgb('#c0662a'), srgb('#8b4420'), srgb('#d99a55')
    white, grey, black = srgb('#f1ebe0'), srgb('#cfc7b8'), srgb('#15100e')
    blot = fbm3(P, 22.0, 3, 2)
    fine = fbm3(P, 140.0, 2, 8)
    rag = fbm3(P, 60.0, 3, 5) - 0.5          # ragged pattern borders
    tail = spine * nstep(.300, .330, y)
    st = strands(g.fu, g.fv, width=.0026, length=.045, seed=4)
    st_t = strands(g.fu, g.fv, width=.0034, length=.09, seed=9)
    st = st * (1 - tail) + st_t * tail
    col = np.broadcast_to(rust, P.shape).copy()
    col = mixc(col, dark, np.clip(spine * nstep(.30, .0, a) * 0.6 + (blot - .5) * .5, 0, 1) * 0.8)      # darker saddle
    col = mixc(col, pale, np.clip(spine * nstep(.38, .62, a) * 0.55 + (.5 - blot) * .3, 0, 1) * 0.7)     # paler flanks
    # white underside: chin, throat, bib, belly
    aa = a + rag * 0.16
    belly = spine * nstep(.70, .82, aa) * nstep(.30, .22, y) * nstep(-.17, -.13, y)
    bib = spine * nstep(.50, .62, aa) * nstep(-.125, -.165, y) * nstep(-.30, -.28, y)
    cheek = spine * nstep(.50, .58, aa) * nstep(-.285, -.300, y)
    lipw = spine * nstep(-.352, -.366, y) * nstep(.40, .50, aa)
    col = mixc(col, grey, belly * 0.9)
    col = mixc(col, white, np.clip(bib + cheek + lipw, 0, 1))
    col = mixc(col, white, jaw)
    # brush: dark-tipped guard hairs, white tip
    col = mixc(col, dark * 0.75, tail * np.clip(0.25 + 0.9 * (st_t - 0.45) + (blot - .5), 0, 1) * 0.8)
    tip = spine * nstep(.640, .668, y + rag * .05)
    col = mixc(col, white, tip)
    # black stockings and ear backs
    lz = z + rag * .035
    stock_f = legf * nstep(.150, .085, lz) * (0.45 + 0.55 * nstep(.75, .35, a))
    stock_h = legh * nstep(.112, .060, lz) * (0.45 + 0.55 * nstep(.75, .35, a))
    col = mixc(col, black, np.clip(stock_f + stock_h, 0, 1) * 0.95)
    col = mixc(col, rust * 0.9, np.clip(legf + legh, 0, 1) * nstep(.02, .0, np.abs(x) - .03) * 0.0)
    earback = ear * nstep(.45, .60, a) * nstep(.50, .525, z + rag * .02)
    earfront = ear * nstep(.55, .40, a)
    col = mixc(col, srgb('#e9dcc4'), earfront * 0.85)
    col = mixc(col, black, earback)
    col = mixc(col, black, ear * nstep(.565, .580, z) * 0.7)
    # face marks: dark tear line from eye to whisker pad, nose
    tear = spine * nstep(.0065, .0025, gdist_seg(g, (.019, -.352, .456), (.014, -.400, .428))) * 0.55
    col = mixc(col, dark * 0.45, tear)
    col *= (0.78 + 0.40 * st + 0.10 * (fine - .5))[..., None]
    rough = 0.82 - 0.10 * st
    height = st.copy()
    nose = spine * nstep(-.4215, -.4245, y) * nstep(.426, .431, z)
    nose = np.maximum(nose, spine * nstep(.0085, .0055, gdist(g, (0, -.4285, .437), False)))
    col = mixc(col, srgb('#120e0d'), nose)
    nostril = nstep(.0032, .0018, gdist(g, (.0036, -.4295, .436)))
    col = mixc(col, srgb('#030303'), nostril * nose)
    rough = rough * (1 - nose) + .36 * nose
    height = height * (1 - nose) + nose * .5 - nostril * nose
    rim = np.zeros_like(a)
    for c in eye_c:
        rim = np.maximum(rim, nstep(EYE['r'] * 1.6, EYE['r'] * 1.15, np.linalg.norm(P - np.array(c, dtype=np.float32), axis=2)))
    col = mixc(col, srgb('#150f0c'), rim * spine)
    height = height * (1 - .7 * rim)
    # lips and mouth
    lip_z = .4165 + (-.38 - y) * 0.03
    lip = spine * nstep(-.335, -.352, y) * nstep(.006, .0, np.abs(z - lip_z)) * nstep(-.1, -.5, N[..., 2] - .3 * np.abs(N[..., 0]))
    col = mixc(col, srgb('#17100e'), np.clip(lip, 0, 1))
    roof = spine * nstep(-.33, -.345, y) * nstep(-.6, -.9, N[..., 2]) * nstep(.003, -.003, np.abs(x) - (.010 + (y + .43) * .08))
    col = mixc(col, srgb('#6e3434'), roof)
    jtop = jaw * nstep(.3, .7, N[..., 2])
    col = mixc(col, srgb('#1c1210'), jaw * nstep(.0, .5, N[..., 2]) * .9)
    col = mixc(col, srgb('#8a4646'), jtop * nstep(.0, -.004, np.abs(x) - (.009 + (y + .43) * .07)))
    # pads and toes
    leg = np.clip(legf + legh, 0, 1)
    pad = leg * nstep(-.55, -.85, N[..., 2]) * nstep(.02, .008, z)
    col = mixc(col, srgb('#1d1614'), pad)
    for cx, cy in ((.048, -.125), (.053, .265)):
        for sx in (1, -1):
            for off in (-.011, 0.0, .011):
                d = np.abs(x - sx * (cx + off))
                front = nstep(cy - .006, cy - .016, y) * nstep(.03, .016, z) * leg * (sx * x > 0)
                gl = nstep(.0026, .0009, d) * front
                height = height - gl * .9
    return col, rough, height


def skin(body, arm, axes, groups):
    sk = Skinner(body, arm, axes, groups)
    sk.chain('spine', 'v_spine', 'spine',
             ['tail_5', 'tail_4', 'tail_3', 'tail_2', 'tail_1', 'hips', 'spine_1', 'spine_2', 'chest', 'neck_1', 'neck_2', 'head'])
    for s, sx in (('l', 1), ('r', -1)):
        sk.chain('legf', 'v_limb', 'legf_' + s, ['leg_front_upper_' + s, 'leg_front_lower_' + s, 'leg_front_foot_' + s,
                                                 'leg_front_paw_' + s], side=sx, bw=0.35)
        sk.chain('legh', 'v_limb', 'legh_' + s, ['leg_hind_upper_' + s, 'leg_hind_lower_' + s, 'leg_hind_foot_' + s,
                                                 'leg_hind_paw_' + s], side=sx, bw=0.35)
        sk.chain('ear', 'v_limb', 'ear_' + s, ['head', 'ear_' + s], side=sx, joints=[0.14], bw_abs=0.10)
    sk.rigid('jaw', 'jaw')
    for s, sx in (('l', 1), ('r', -1)):
        sk.envelope('leg_front_upper_' + s, .030, .085, wmax=.85, side=sx, zmax=(.30, .36))
        sk.envelope('leg_hind_upper_' + s, .042, .100, wmax=.9, side=sx, zmax=(.30, .36))
    sk.smooth(3, 0.5)
    return sk, sk.write(4)


# ----------------------------------------------------------------------------------------------
# clips
# ----------------------------------------------------------------------------------------------
CFG = quad_cfg(5, 2, glide=.02)
BR = dict(dz=.0012)

WALK = dict(phase={'hl': 0.0, 'fl': 0.25, 'hr': 0.5, 'fr': 0.75}, duty=0.62, stride=0.22, lift=0.032, lift_h=0.026,
            bob=0.0035, pitch=0.8, roll=1.6, yaw=2.4, yaw_ph=0.6, sway=0.004, head=2.0, head_ph=1.2, neck0=-6, head0=2,
            tail_sway=6.0, tail_lift=-4.0, toe_off=22, fold=36, fold_h=24, bias={'fl': -.03, 'fr': -.03, 'hl': -.02, 'hr': -.02})
TROT = dict(phase={'hl': 0.0, 'fr': 0.0, 'hr': 0.5, 'fl': 0.5}, duty=0.40, stride=0.24, lift=0.045, lift_h=0.036,
            bob=0.006, bob_ph=0.6, pitch=0.7, roll=0.9, yaw=1.4, head=1.2, neck0=-8, head0=3, tail_sway=4.0, tail_lift=2.0,
            toe_off=26, fold=50, fold_h=32, dz=-.004, bias={'fl': -.035, 'fr': -.035, 'hl': -.02, 'hr': -.02})
RUN = dict(phase={'hl': 0.0, 'hr': 0.08, 'fr': 0.46, 'fl': 0.55}, duty=0.20, stride=0.30, stride_h=0.32, lift=0.085,
           lift_h=0.075, bob=0.018, bob_n=1, bob_ph=2.2, pitch=5.0, pitch_ph=0.3, flex=20.0, flex_ph=2.75, neck0=-16.0,
           head0=8.0, tail_lift=16.0, tail_bob=7.0, toe_off=30, fold=75, fold_h=48, curl=40, dz=-.014,
           bias={'fl': -.055, 'fr': -.055, 'hl': -.045, 'hr': -.045})

LIE = stand(hips=(0, .01, -.225, 2, 4, 0), spine=(6, -10, 0), neck=(-34, 22, 0), head=(-10, 14, 6),
            tail=(8, 150, 0), ear_l=(-4, 0, 0), ear_r=(-4, 0, 0),
            fl=L(dx=.006, dy=-.165, dz=-.006, foot=88), fr=L(dx=-.006, dy=-.165, dz=-.006, foot=88),
            hl=L(dx=.050, dy=-.085, foot=88, ko=2.6), hr=L(dx=-.050, dy=-.085, foot=88, ko=2.6))
BOW = stand(hips=(0, -.012, -.07, -17, 0, 0), spine=(8, 0, 0), neck=(14, 0, 0), head=(2, 0, 0), tail=(-10, 0, 0),
            fl=L(dx=.006, dy=-.13, dz=-.003, foot=70), fr=L(dx=-.006, dy=-.13, dz=-.003, foot=70),
            hl=L(dy=-.012), hr=L(dy=-.012))
EAT = stand(hips=(0, -.006, -.02, -8, 0, 0), spine=(-5, 0, 0), neck=(-52, 0, 0), head=(-12, 0, 0),
            fl=L(dx=.012, dy=-.012), fr=L(dx=-.012, dy=-.012), tail=(6, 0, 0))
ALERT = stand(hips=(0, .006, .004, 2, 0, 0), spine=(2, 0, 0), neck=(20, 0, 0), head=(-10, 0, 0), tail=(-14, 0, 0),
              ear_l=(8, -8, 0), ear_r=(8, 8, 0), fl=L(dy=-.012, dz=.035, foot=-45, paw=-25))


def clips():
    C = []
    w2 = 2 * math.pi

    def idle(u):
        tw = max(0.0, math.sin(w2 * 2 * u + 1.0)) ** 10
        p = stand(tail=(2, 5 * math.sin(w2 * u), 0), head=(2 * math.sin(w2 * u + .8), 9 * math.sin(w2 * u), 0),
                  neck=(1.5 * math.sin(w2 * 2 * u), 5 * math.sin(w2 * u + .4), 0),
                  ear_l=(0, -14 * tw, 0), ear_r=(0, 10 * max(0.0, math.sin(w2 * 3 * u)) ** 12, 0))
        return pose_add(p, breathe(u, 3, 1.0, **BR))
    C.append(('idle', idle, 5.0, True, None))
    C.append(('walk', lambda u: quad_gait(u, WALK), 14 / 30, True, gait_speed(WALK, 14 / 30)))
    C.append(('trot', lambda u: quad_gait(u, TROT), 9 / 30, True, gait_speed(TROT, 9 / 30)))

    def run(u):
        return pose_add(quad_gait(u, RUN), {'ear_l': (-22, 0, 0), 'ear_r': (-22, 0, 0), 'jaw': (-5, 0, 0)})
    C.append(('run', run, 10 / 30, True, gait_speed(RUN, 10 / 30)))

    def eat(u):
        ch = max(0.0, math.sin(w2 * 6 * u))
        tug = max(0.0, math.sin(w2 * u)) ** 4
        return pose_add(EAT, {'jaw': (-3 - 14 * ch, 0, 0), 'head': (2.5 * math.sin(w2 * 6 * u + 1) + 10 * tug, 3 * math.sin(w2 * u), 0),
                              'neck': (6 * tug, 0, 0), 'tail': (0, 5 * math.sin(w2 * u), 0)})
    C.append(('eat', eat, 3.0, True, None))

    def lie(u):
        w = math.sin(w2 * u)
        tw = max(0.0, math.sin(w2 * 2 * u + 2.0)) ** 12
        return pose_add(LIE, {'spine': (1.5 * w, 0, 0), 'hips': (0, 0, .002 * w, 0, 0, 0), 'neck': (-1.0 * w, 0, 0),
                              'ear_l': (0, -16 * tw, 0), 'tail': (0, 3 * w, 0)})
    C.append(('lie', lie, 4.0, True, None))

    def alert(u):
        k = keyed(u, [(0, 0.0), (.30, 1.08), (.42, 1.0), (1, 1.0)])
        sw = sstep(.45, .8, u)
        p = pose_mix(stand(), ALERT, k)
        return pose_add(p, {'head': (0, 14 * sw, 0), 'ear_l': (0, 6 * math.sin(w2 * 3 * u) * (1 - sw), 0)})
    C.append(('alert', alert, 1.4, False, None))

    def pounce(u):
        crouch = stand(hips=(0, .02, -.06, -4, 0, 0), spine=(8, 0, 0), neck=(-6, 0, 0), head=(-18, 0, 0), tail=(4, 0, 0),
                       ear_l=(10, -6, 0), ear_r=(10, 6, 0), hl=L(dy=-.02), hr=L(dy=-.02))
        launch = {'hips': (0, -.02, .10, 46, 0, 0), 'spine': (-10, 0, 0), 'neck': (-18, 0, 0), 'head': (-22, 0, 0), 'tail': (26, 0, 0),
                  'fl': L(dy=-.03, dz=.05, foot=-60, paw=-30, bw=1), 'fr': L(dy=-.04, dz=.06, foot=-60, paw=-30, bw=1),
                  'hl': L(dy=.07, dz=.0, foot=-28, paw=-30, bw=1), 'hr': L(dy=.06, dz=.0, foot=-28, paw=-30, bw=1)}
        apex = {'hips': (0, 0, .30, 2, 0, 0), 'spine': (20, 0, 0), 'neck': (-26, 0, 0), 'head': (-30, 0, 0), 'tail': (-22, 0, 0),
                'fl': L(dy=-.02, dz=.04, foot=-50, paw=-20, bw=1), 'fr': L(dy=-.03, dz=.04, foot=-50, paw=-20, bw=1),
                'hl': L(dy=-.07, dz=.08, foot=-10, bw=1), 'hr': L(dy=-.06, dz=.08, foot=-10, bw=1)}
        dive = {'hips': (0, .02, .14, -50, 0, 0), 'spine': (10, 0, 0), 'neck': (-4, 0, 0), 'head': (-14, 0, 0), 'tail': (-46, 0, 0),
                'fl': L(dy=-.05, dz=.0, foot=20, bw=1), 'fr': L(dy=-.06, dz=.0, foot=20, bw=1),
                'hl': L(dy=.06, dz=.05, foot=-25, paw=-25, bw=1), 'hr': L(dy=.05, dz=.05, foot=-25, paw=-25, bw=1)}
        pin = stand(hips=(0, -.01, -.03, -20, 0, 0), spine=(10, 0, 0), neck=(-20, 0, 0), head=(-22, 0, 0), tail=(-30, 0, 0),
                    fl=L(dx=-.012, dy=-.05, foot=20), fr=L(dx=.012, dy=-.05, foot=20), hl=L(dy=.01), hr=L(dy=.01))
        return pose_seq(u, [(0, stand()), (.20, crouch), (.30, crouch), (.40, launch), (.55, apex), (.68, dive), (.76, pin),
                            (.88, pin), (1, stand())])
    C.append(('pounce', pounce, 1.5, False, None))

    def lie_down(u):
        if u < 0.5:
            return transition(stand(), BOW, u / 0.5, steps={'fl': (.05, .6, .02), 'fr': (.35, .9, .02)})
        return transition(BOW, LIE, (u - 0.5) / 0.5, steps={'hl': (.0, .6, .02), 'hr': (.3, .9, .02), 'fl': (.3, .8, 0), 'fr': (.3, .8, 0)})
    C.append(('lie_down', lie_down, 1.4, False, None))

    def get_up(u):
        if u < 0.5:
            return transition(LIE, BOW, u / 0.5, steps={'hl': (.1, .7, .02), 'hr': (.35, .95, .02)})
        return transition(BOW, stand(), (u - 0.5) / 0.5, steps={'fl': (.1, .6, .02), 'fr': (.4, .9, .02)})
    C.append(('get_up', get_up, 1.2, False, None))
    C.append(('death', lambda u: quad_death(u, HZ, HW, 1, {'tail': (0, -20, 0)}), 1.6, False, None))
    return C


D = dict(
    name=NAME, species='Red fox (Vulpes vulpes), adult', build_mesh=build_mesh, eye=EYE, paint=paint,
    bones=lambda: quad_bones(J, 5), skin=skin, cfg=CFG, clips=clips, head=((0, -.335, .465), .12),
    sheen=0.45, sheen_tint=(1.0, 0.86, 0.66), ao_dist=0.15, nstrength=1.5,
    anim_shots=[('idle', 0.0, 60, 10), ('walk', 0.25, 90, 5), ('trot', 0.0, 90, 5), ('run', 0.0, 90, 5), ('run', 0.5, 90, 5),
                ('eat', 0.1, 70, 8), ('lie', 0.0, 50, 20), ('pounce', 0.55, 90, 5), ('pounce', 0.70, 90, 5),
                ('alert', 1.0, 60, 8), ('death', 0.5, 70, 14), ('death', 1.0, 60, 24)],
    spec=dict(dimensions=dict(shoulder_height=0.38, head_body_length=0.72, tail_length=0.41),
              notes=['pounce (mousing jump): the vertical arc is on the hips bone; airborne from 40 % to 72 % of the clip, '
                     'the game may move the node forward about 0.9 m meanwhile',
                     'alert ends in the alert stance (held); death ends lying on the right flank (held)',
                     'lie_down / get_up connect the standing pose with the lie loop']),
)

if __name__ == '__main__':
    build_animal(D)
