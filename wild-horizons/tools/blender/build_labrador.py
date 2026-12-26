"""Wild Horizons - yellow Labrador retriever (the player's companion dog).

    python3 -I tools/blender/build_labrador.py [--fast] [--mesh] [--noprev]

Rebuilds mesh, UVs, baked textures, armature, skin weights and all clips, exports the raw GLB to
tools/.cache/animals/labrador_raw.glb, optimises it to assets/models/animals/labrador.glb and writes
the spec sheet. --mesh stops after clay previews of the mesh, --fast uses small bakes.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from animal_common_small import *  # noqa: E402,F401
import animal_common_small as ac  # noqa: E402

NAME = 'labrador'
N_RING = 16

# ----------------------------------------------------------------------------------------------
# anatomy (metres, Blender coords: x left, y back, z up) -- adult yellow Labrador, 0.57 m at withers
# ----------------------------------------------------------------------------------------------
SPINE = [
    # otter tail: thick and round at the base, tapering, reaching the hock, carried level
    dict(y=.615, z=.462, hw=.014, ht=.014, cap=.014),
    dict(y=.550, z=.468, hw=.024, ht=.024),
    dict(y=.470, z=.479, hw=.032, ht=.032),
    dict(y=.390, z=.490, hw=.038, ht=.037),
    dict(y=.322, z=.496, hw=.045, ht=.040, hb=.050),
    # rump / croup
    dict(y=.295, z=.455, hw=.092, ht=.082, hb=.114, tilt=0, tag='rump'),
    dict(y=.245, z=.430, hw=.118, ht=.111, hb=.130, tilt=0),
    dict(y=.170, z=.425, hw=.134, ht=.119, hb=.122, tag='hip', tilt=0),
    dict(y=.075, z=.430, hw=.130, ht=.117, hb=.128, tilt=0),
    dict(y=-.020, z=.430, hw=.145, ht=.120, hb=.146, tilt=0),
    dict(y=-.105, z=.430, hw=.152, ht=.125, hb=.156, tilt=0, tag='rib'),
    dict(y=-.185, z=.430, hw=.146, ht=.139, hb=.160, tag='elbow', tilt=0, eb=1.9),
    dict(y=-.260, z=.440, hw=.130, ht=.130, hb=.138, tilt=6),
    # neck (thick, muscular, strong crest)
    dict(y=-.308, z=.492, hw=.106, ht=.108, hb=.122),
    dict(y=-.347, z=.557, hw=.087, ht=.090, hb=.100),
    dict(y=-.385, z=.618, hw=.077, ht=.077, hb=.087),
    # head: broad skull, pronounced stop, deep blunt muzzle
    dict(y=-.420, z=.668, hw=.076, ht=.067, hb=.078, dens=1.5),
    dict(y=-.462, z=.690, hw=.083, ht=.064, hb=.079, et=2.4, dens=1.6),
    dict(y=-.502, z=.690, hw=.075, ht=.060, hb=.074, et=2.4, dens=1.7),
    dict(y=-.526, z=.683, hw=.061, ht=.049, hb=.066, et=2.5, eb=2.3, dens=1.7),
    dict(y=-.549, z=.670, hw=.048, ht=.036, hb=.054, et=2.8, eb=2.6, dens=1.7),
    dict(y=-.596, z=.663, hw=.044, ht=.034, hb=.049, et=3.0, eb=2.8, dens=1.7),
    dict(y=-.638, z=.658, hw=.041, ht=.032, hb=.045, et=3.0, eb=2.8, dens=1.7),
    dict(y=-.659, z=.662, hw=.029, ht=.024, hb=.032, et=2.4, dens=1.7, cap=.009),
]

FRONT_LEG = [
    (.094, -.180, .280, .070, .050),
    (.094, -.186, .232, .050, .039),
    (.094, -.196, .165, .038, .033),
    (.094, -.204, .100, .033, .031),
    (.094, -.208, .062, .031, .030),
    (.094, -.224, .036, .050, .041, 'h'),
    (.094, -.232, .014, .056, .044, 'h'),
]
FRONT_TIP = (.094, -.230, .0)
HIND_LEG = [
    (.100, .185, .305, .104, .056),
    (.102, .195, .258, .076, .046),
    (.103, .228, .216, .055, .038),
    (.104, .262, .186, .042, .033),
    (.104, .285, .160, .036, .030),
    (.104, .288, .110, .029, .028),
    (.104, .284, .065, .029, .028),
    (.104, .262, .036, .049, .040, 'h'),
    (.104, .254, .014, .055, .043, 'h'),
]
HIND_TIP = (.104, .256, .0)

JAW = [
    dict(y=-.470, z=.620, hw=.040, ht=.010, hb=.018, et=2.5),
    dict(y=-.520, z=.619, hw=.031, ht=.010, hb=.018),
    dict(y=-.580, z=.618, hw=.027, ht=.010, hb=.017),
    dict(y=-.622, z=.618, hw=.024, ht=.009, hb=.015),
    dict(y=-.642, z=.620, hw=.017, ht=.007, hb=.011, cap=.006),
]

EAR_MID = [(.052, -.440, .722), (.074, -.444, .722), (.089, -.453, .692), (.089, -.463, .652), (.084, -.470, .620), (.079, -.474, .598)]
EAR_W = [.030, .044, .047, .039, .027, .013]

EYE = dict(hint=(.040, -.516, .708), look=(.5, -.8, .2), r=.0115)


TONGUE = [
    dict(y=-.500, z=.6315, hw=.016, ht=.003, hb=.004),
    dict(y=-.560, z=.6310, hw=.017, ht=.003, hb=.004),
    dict(y=-.610, z=.6300, hw=.015, ht=.003, hb=.004),
    dict(y=-.632, z=.6290, hw=.010, ht=.0025, hb=.003, cap=.006),
]

# joints (left side)
J = dict(
    hips=(0, .215, .475), spine_1=(0, .100, .485), spine_2=(0, -.015, .490), chest=(0, -.125, .485),
    neck_1=(0, -.265, .505), neck_2=(0, -.335, .580), head=(0, -.400, .655), head_tip=(0, -.560, .668),
    jaw=(0, -.468, .634), jaw_tip=(0, -.640, .616), tongue=(0, -.520, .630), tongue_tip=(0, -.632, .628),
    tail=[(0, .305, .497), (0, .385, .490), (0, .460, .480), (0, .535, .470), (0, .615, .462)],
    ear=(.056, -.442, .728), ear_tip=(.082, -.470, .610),
    shoulder=(.090, -.275, .405), elbow=(.094, -.165, .295), wrist=(.094, -.204, .100), fpaw=(.094, -.212, .036),
    ftoe=(.094, -.278, .012),
    hip=(.095, .205, .435), stifle=(.102, .125, .295), hock=(.104, .292, .165), hpaw=(.104, .280, .036),
    htoe=(.104, .212, .012),
)


def build_mesh():
    cg = Cage()
    sp = cg.add_sagittal(SPINE, 'spine', n=N_RING)
    for side, s in ((1, 'l'), (-1, 'r')):
        cg.add_leg(sp, 'rib', 5, FRONT_LEG, FRONT_TIP, 'legf', 'legf_' + s, side)
        cg.add_leg(sp, 'rump', 4, HIND_LEG, HIND_TIP, 'legh', 'legh_' + s, side, ni=3, nk=3)
        mids = [(side * p[0], p[1], p[2]) for p in EAR_MID]
        cg.add_leaf(mids, EAR_W, (0, -1, .1), .010, 'ear', 'ear_' + s, dens=1.3, flip=side < 0)
    cg.add_sagittal(JAW, 'jaw', n=8, vkind='limb')
    cg.add_sagittal(TONGUE, 'tongue', n=8, vkind='limb')
    axes = cg.axes
    body = cg.to_object(NAME + '_body')
    groups = read_groups(body)
    sc = Sculpt(body, groups)
    sp_only = ('spine',)
    sc.bulge((.112, -.250, .43), (.07, .085, .11), .012, parts=sp_only)      # shoulder mass
    sc.bulge((.125, .19, .40), (.08, .11, .12), .008, parts=sp_only)         # thigh mass
    sc.bulge((0, -.322, .400), .055, .010, parts=sp_only)                     # prosternum
    sc.bulge((0, -.215, .575), (.05, .07, .04), .006, dir=(0, 0, 1))          # withers
    sc.bulge((.094, -.128, .300), .032, .008, dir=(0, 1, 0))                  # point of elbow
    sc.bulge((.104, .31, .172), .024, .008, dir=(0, .9, .4))                  # point of hock
    sc.bulge((.102, .095, .30), .035, .006, dir=(0, -1, 0))                   # stifle
    sc.bulge(EYE['hint'], .022, -.006, parts=sp_only)                          # eye socket
    sc.bulge((.034, -.506, .735), .022, .004, parts=sp_only)                  # brow
    sc.bulge((0, -.540, .710), .02, -.004, parts=sp_only)                     # stop
    sc.bulge((.060, -.478, .652), .035, .005, parts=sp_only)                  # cheek
    sc.bulge((.036, -.598, .628), (.02, .04, .02), .004, parts=sp_only)       # flews
    return body, axes, groups


# ----------------------------------------------------------------------------------------------
# textures
# ----------------------------------------------------------------------------------------------
def paint(g, eye_c):
    P, N, m = g.P, g.N, g.m
    spine, legf, legh, ear, jaw, tongue = (m['p_spine'], m['p_legf'], m['p_legh'], m['p_ear'], m['p_jaw'],
                                           m.get('p_tongue', 0 * m['a']))
    leg = np.clip(legf + legh, 0, 1)
    a = m['a']
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    c_mid, c_dark, c_light = srgb('#d6b06c'), srgb('#bd8d49'), srgb('#f0dfb6')
    blot = fbm3(P, 14.0, 3, 2)
    fine = fbm3(P, 90.0, 2, 8)
    st = strands(g.fu, g.fv, width=.0032, length=.03, seed=4)
    # countershading: creamy underside, richer golden back and ears
    under = np.clip(nstep(.50, .95, a) * spine + nstep(-.1, -.8, N[..., 2]) * 0.6, 0, 1)
    under = np.maximum(under, nstep(.02, .0, np.abs(x) - .055) * leg * 0.6)        # inside of the legs
    back = spine * nstep(.42, .05, a) * nstep(-.42, -.30, y)
    col = np.broadcast_to(c_mid, P.shape).copy()
    col = mixc(col, c_dark, np.clip(back * 0.55 + (blot - 0.5) * 0.5, 0, 1) * 0.8)
    col = mixc(col, c_light, np.clip(under * 0.8 + (0.5 - blot) * 0.25, 0, 1))
    col = mixc(col, c_dark, ear * (0.55 + 0.3 * blot))
    muzzle = spine * nstep(-.545, -.60, y)
    col = mixc(col, c_light, muzzle * 0.45)
    col = mixc(col, c_light, leg * nstep(.16, .03, z) * 0.35)                       # lighter feet
    col *= (0.80 + 0.36 * st + 0.10 * (fine - 0.5))[..., None]
    rough = 0.80 - 0.10 * st
    height = st.copy()
    # nose pad
    nose = spine * nstep(-.6565, -.6605, y) * nstep(.632, .640, z)
    nose = np.maximum(nose, spine * nstep(.016, .011, gdist(g, (0, -.668, .668), False)))
    nostril = nstep(.0075, .0045, gdist(g, (.0085, -.668, .664)))
    c_nose = srgb('#1c1512')
    col = mixc(col, c_nose * (0.8 + 0.5 * fine)[..., None], nose)
    col = mixc(col, srgb('#050404'), nostril * nose)
    rough = rough * (1 - nose) + 0.38 * nose
    height = height * (1 - nose) + nose * (0.5 + 0.25 * fbm3(P, 400.0, 2, 3)) - nostril * nose * 1.5
    # eye rims
    rim = np.zeros_like(a)
    for c in eye_c:
        rim = np.maximum(rim, nstep(EYE['r'] * 1.55, EYE['r'] * 1.12, np.linalg.norm(P - np.array(c, dtype=np.float32), axis=2)))
    col = mixc(col, srgb('#24170f'), rim * spine)
    height = height * (1 - 0.7 * rim)
    rough = rough * (1 - rim) + 0.5 * rim
    # lips: dark edge of the flews, mouth interior
    lip_z = .6195 + (-.55 - y) * 0.04
    lip = spine * nstep(-.50, -.53, y) * nstep(.012, .0, np.abs(z - lip_z)) * nstep(-.15, -.5, N[..., 2] - 0.3 * np.abs(N[..., 0]))
    roof = spine * nstep(-.49, -.51, y) * nstep(-.6, -.9, N[..., 2]) * nstep(.004, -.004, np.abs(x) - (.022 + (y + .66) * 0.06))
    col = mixc(col, srgb('#1d1310'), np.clip(lip, 0, 1))
    col = mixc(col, srgb('#7c3a3a'), roof)
    jtop = jaw * nstep(.2, .6, N[..., 2])
    col = mixc(col, srgb('#e9d6ac'), jaw * 0.5)
    col = mixc(col, srgb('#231512'), jaw * nstep(.0, .5, N[..., 2]) * 0.9)
    col = mixc(col, srgb('#8a4444'), jtop * nstep(.0, -.006, np.abs(x) - (.020 + (y + .66) * 0.05)))
    teeth = jtop * nstep(.004, .001, np.abs(np.abs(x) - (.0215 + (y + .66) * 0.05))) * nstep(-.52, -.56, y)
    col = mixc(col, srgb('#e8e0cc'), teeth * (0.5 + 0.5 * (np.sin(y * 900.0) > -0.2)))
    col = mixc(col, srgb('#c9697a') * (0.85 + 0.3 * fine)[..., None], tongue)
    rough = rough * (1 - np.clip(tongue + roof + jtop, 0, 1)) + 0.35 * np.clip(tongue + roof + jtop, 0, 1)
    height = height * (1 - np.clip(tongue + roof, 0, 1) * 0.8)
    # paw pads and toe lines
    pad = leg * nstep(-.55, -.85, N[..., 2]) * nstep(.03, .012, z)
    col = mixc(col, srgb('#2a1f1b'), pad)
    for cx, cy in ((.094, -.230), (.104, .256)):
        for sx in (1, -1):
            for off in (-.021, 0.0, .021):
                d = np.abs(x - sx * (cx + off * 0.9))
                front = nstep(cy - .012, cy - .03, y) * nstep(.052, .03, z) * leg * (sx * x > 0)
                gl = nstep(.0045, .0015, d) * front
                col = mixc(col, col * 0.55, gl * 0.8)
                height = height - gl * 0.9
            claws = leg * nstep(.022, .008, z) * nstep(cy - .046, cy - .056, y) * (sx * x > 0) * nstep(.0, .3, -N[..., 1])
            col = mixc(col, srgb('#2b2019'), claws * (np.abs(np.sin((x - sx * cx) * 150.0)) > 0.55) * 0.9)
    return col, rough, height


# ----------------------------------------------------------------------------------------------
# rig
# ----------------------------------------------------------------------------------------------
def bone_list():
    B = [dict(name='root', head=(0, 0, 0), tail=(0, -.15, 0), parent=None, deform=False)]

    def add(name, h, t, parent, **kw):
        B.append(dict(name=name, head=h, tail=t, parent=parent, **kw))
    add('hips', J['hips'], J['spine_1'], 'root')
    add('spine_1', J['spine_1'], J['spine_2'], 'hips')
    add('spine_2', J['spine_2'], J['chest'], 'spine_1')
    add('chest', J['chest'], J['neck_1'], 'spine_2')
    add('neck_1', J['neck_1'], J['neck_2'], 'chest')
    add('neck_2', J['neck_2'], J['head'], 'neck_1')
    add('head', J['head'], J['head_tip'], 'neck_2')
    add('jaw', J['jaw'], J['jaw_tip'], 'head')
    add('tongue', J['tongue'], J['tongue_tip'], 'jaw')
    add('ear_l', J['ear'], J['ear_tip'], 'head')
    par = 'hips'
    for i in range(4):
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


CFG = dict(
    legs={
        'fl': dict(bones=('leg_front_upper_l', 'leg_front_lower_l', 'leg_front_foot_l', 'leg_front_paw_l'), pole=1),
        'fr': dict(bones=('leg_front_upper_r', 'leg_front_lower_r', 'leg_front_foot_r', 'leg_front_paw_r'), pole=1),
        'hl': dict(bones=('leg_hind_upper_l', 'leg_hind_lower_l', 'leg_hind_foot_l', 'leg_hind_paw_l'), pole=-1),
        'hr': dict(bones=('leg_hind_upper_r', 'leg_hind_lower_r', 'leg_hind_foot_r', 'leg_hind_paw_r'), pole=-1),
    },
    groups={'spine': ['spine_1', 'spine_2', 'chest'], 'neck': ['neck_1', 'neck_2'],
            'tail': ['tail_1', 'tail_2', 'tail_3', 'tail_4']},
    each={'ears': ['ear_l', 'ear_r']},
)


def skin(body, arm, axes, groups):
    sk = Skinner(body, arm, axes, groups)
    sk.chain('spine', 'v_spine', 'spine',
             ['tail_4', 'tail_3', 'tail_2', 'tail_1', 'hips', 'spine_1', 'spine_2', 'chest', 'neck_1', 'neck_2', 'head'])
    for s, sx in (('l', 1), ('r', -1)):
        sk.chain('legf', 'v_limb', 'legf_' + s, ['leg_front_upper_' + s, 'leg_front_lower_' + s, 'leg_front_foot_' + s,
                                                 'leg_front_paw_' + s], side=sx, bw=0.35)
        sk.chain('legh', 'v_limb', 'legh_' + s, ['leg_hind_upper_' + s, 'leg_hind_lower_' + s, 'leg_hind_foot_' + s,
                                                 'leg_hind_paw_' + s], side=sx, bw=0.35)
        sk.chain('ear', 'v_limb', 'ear_' + s, ['head', 'ear_' + s], side=sx, joints=[0.16], bw_abs=0.12)
    sk.rigid('jaw', 'jaw')
    sk.rigid('tongue', 'tongue')
    for s, sx in (('l', 1), ('r', -1)):
        sk.envelope('leg_front_upper_' + s, .055, .15, wmax=.85, side=sx, zmax=(.44, .54))
        sk.envelope('leg_hind_upper_' + s, .075, .17, wmax=.9, side=sx, zmax=(.45, .54))
    sk.smooth(3, 0.5)
    W = sk.write(4)
    return sk, W


# ----------------------------------------------------------------------------------------------
# animation
# ----------------------------------------------------------------------------------------------
def stand(**kw):
    p = {'hips': (0, 0, 0, 0, 0, 0), 'fl': L(), 'fr': L(), 'hl': L(), 'hr': L()}
    p.update(kw)
    return p


SIT = stand(hips=(0, -.02, -.305, 43, 0, 0), spine=(-10, 0, 0), neck=(-16, 0, 0), head=(-24, 0, 0),
            tail=(-52, 0, 0), fl=L(dy=.02), fr=L(dy=.02),
            hl=L(dx=.035, dy=-.215, foot=86, ko=.9), hr=L(dx=-.035, dy=-.215, foot=86, ko=.9))
LIE = stand(hips=(0, .02, -.345, 3, 0, 0), spine=(4, 0, 0), neck=(6, 0, 0), head=(-6, 0, 0), tail=(-6, 14, 0),
            fl=L(dx=.01, dy=-.30, dz=-.008, foot=88), fr=L(dx=-.01, dy=-.30, dz=-.008, foot=88),
            hl=L(dx=.085, dy=-.15, foot=88, ko=2.6), hr=L(dx=-.085, dy=-.15, foot=88, ko=2.6))
SLEEP = pose_add(LIE, {'hips': (0, 0, -.01, 0, 0, 0), 'neck': (-52, 10, 0), 'head': (-8, 6, 8), 'tail': (0, 40, 0),
                       'each_dummy': (0, 0, 0)})
SLEEP.pop('each_dummy')
EAT = stand(hips=(0, -.01, -.03, -8, 0, 0), spine=(-5, 0, 0), neck=(-44, 0, 0), head=(-12, 0, 0),
            fl=L(dx=.02, dy=-.02), fr=L(dx=-.02, dy=-.02), tail=(10, 0, 0))
SNIFF = stand(hips=(0, 0, -.02, -6, 0, 0), spine=(-5, 0, 0), neck=(-50, 0, 0), head=(-8, 0, 0), tail=(-8, 0, 0))
POINT = stand(hips=(0, -.035, -.012, -2, 0, 0), spine=(2, 0, 0), neck=(-30, 0, 0), head=(12, 0, 0),
              tail=(-10, 0, 0), fl=L(dy=-.05, dz=.15, foot=-75, paw=-35), hr=L(dy=.07), hl=L(dy=.02),
              ears=(6, 0, 0))

WALK = dict(phase={'hl': 0.0, 'fl': 0.25, 'hr': 0.5, 'fr': 0.75}, duty=0.62, stride=0.40, lift=0.05, lift_h=0.04,
            bob=0.006, bob_n=2, pitch=0.8, roll=1.6, yaw=2.2, yaw_ph=0.6, sway=0.008, head=2.0, head_ph=1.2,
            tail_sway=10.0, toe_off=22, fold=34, fold_h=22, bias={'fl': -.055, 'fr': -.055, 'hl': -.03, 'hr': -.03})
TROT = dict(phase={'hl': 0.0, 'fr': 0.0, 'hr': 0.5, 'fl': 0.5}, duty=0.42, stride=0.44, lift=0.075, lift_h=0.06,
            bob=0.012, bob_n=2, bob_ph=0.6, pitch=0.8, roll=1.0, yaw=1.5, head=1.5, tail_sway=7.0, tail_lift=6.0,
            toe_off=26, fold=48, fold_h=30, dz=-.006, bias={'fl': -.06, 'fr': -.06, 'hl': -.035, 'hr': -.035})
RUN = dict(phase={'hl': 0.0, 'hr': 0.09, 'fr': 0.46, 'fl': 0.56}, duty=0.24, stride=0.50, stride_h=0.52, lift=0.13,
           lift_h=0.11, bob=0.028, bob_n=1, bob_ph=2.2, pitch=5.0, pitch_ph=0.3, flex=17.0, flex_ph=2.75,
           head=0.0, neck0=-14.0, head0=6.0, tail_lift=14.0, tail_bob=6.0, toe_off=30, fold=70, fold_h=45, curl=40,
           dz=-.02, bias={'fl': -.10, 'fr': -.10, 'hl': -.07, 'hr': -.07})


def gait_speed(g, T):
    return round(g['stride'] / (g['duty'] * T), 2)


def pant(u, n, amp=3.0, base=9.0):
    w = math.sin(2 * math.pi * n * u)
    return {'jaw': (-(base + amp * w), 0, 0), 'loc:tongue': (0, -.010 - .004 * w, -.002), 'tongue': (-6 - 3 * w, 0, 0)}


def breathe(u, n=1, amp=1.0):
    w = math.sin(2 * math.pi * n * u)
    return {'spine': (0.6 * amp * w, 0, 0), 'neck': (-0.5 * amp * w, 0, 0), 'hips': (0, 0, .002 * amp * w, 0, 0, 0)}


def clips():
    C = []
    w2 = 2 * math.pi

    def idle(u):
        p = stand(tail=(-4, 14 * math.sin(w2 * 2 * u), 0), head=(1.5 * math.sin(w2 * u), 5 * math.sin(w2 * u + 1), 0),
                  neck=(0, 3 * math.sin(w2 * u + 0.5), 0), ear_l=(0, 0, 3 * max(0, math.sin(w2 * 3 * u)) ** 6),
                  hips=(.004 * math.sin(w2 * u), 0, 0, 0, 0, 0))
        return pose_add(pose_add(p, breathe(u, 2)), pant(u, 16, 2.5, 8.0))
    C.append(('idle', idle, 4.0, True, None))

    def walk(u):
        return quad_gait(u, WALK)
    C.append(('walk', walk, 16 / 30, True, gait_speed(WALK, 16 / 30)))

    def trot(u):
        return pose_add(quad_gait(u, TROT), {'jaw': (-7, 0, 0)})
    C.append(('trot', trot, 12 / 30, True, gait_speed(TROT, 12 / 30)))

    def run(u):
        p = quad_gait(u, RUN)
        p['each_ears'] = (0, 0, 0)
        p.pop('each_ears')
        fl = 14 * math.sin(w2 * u + 1.0)
        return pose_add(p, {'jaw': (-12, 0, 0), 'ear_l': (10 + fl, 0, -12), 'ear_r': (10 + fl, 0, 12)})
    C.append(('run', run, 12 / 30, True, gait_speed(RUN, 12 / 30)))

    def sit(u):
        p = pose_add(SIT, breathe(u, 1, 1.2))
        return pose_add(p, {'tail': (0, 10 * math.sin(w2 * 2 * u), 0), 'head': (2 * math.sin(w2 * u), 6 * math.sin(w2 * u + 1), 0)})
    C.append(('sit', sit, 4.0, True, None))

    def lie(u):
        p = pose_add(LIE, breathe(u, 1, 1.2))
        return pose_add(p, {'head': (2 * math.sin(w2 * u + 2), 8 * math.sin(w2 * u), 0),
                            'ear_r': (0, 0, -4 * max(0, math.sin(w2 * 2 * u)) ** 8)})
    C.append(('lie', lie, 5.0, True, None))

    def sleep(u):
        w = math.sin(w2 * u)
        return pose_add(SLEEP, {'spine': (1.6 * w, 0, 0), 'hips': (0, 0, .004 * w, 0, 0, 0), 'neck': (-1.2 * w, 0, 0)})
    C.append(('sleep', sleep, 4.0, True, None))

    def sniff(u):
        g = dict(WALK)
        g.update(stride=0.30, lift=0.04, lift_h=0.03, tail_sway=16.0, head=0.0)
        p = pose_add(quad_gait(u, g), SNIFF)
        return pose_add(p, {'head': (3 * math.sin(w2 * 3 * u), 10 * math.sin(w2 * u), 0), 'neck': (0, 8 * math.sin(w2 * u + .5), 0)})
    C.append(('sniff', sniff, 20 / 30, True, round(0.30 / (0.62 * 20 / 30), 2)))

    def point(u):
        w = math.sin(w2 * u)
        return pose_add(POINT, {'spine': (0.5 * w, 0, 0), 'tail': (0, 0.8 * math.sin(w2 * 6 * u), 0),
                                'hips': (0, 0, .0015 * w, 0, 0, 0)})
    C.append(('point', point, 3.0, True, None))

    def wag(u):
        s = math.sin(w2 * 3 * u)
        c = math.cos(w2 * 3 * u)
        p = stand(hips=(.012 * s, 0, -.004 + .004 * abs(c), 0, -5 * s, 2 * s), spine=(0, 10 * s, 0), neck=(4, -4 * s, 0),
                  head=(4, -3 * s, 4 * s), tail=(-22, 62 * math.sin(w2 * 3 * u - 0.7), 0),
                  ear_l=(4, 0, 0), ear_r=(4, 0, 0))
        return pose_add(p, pant(u, 6, 3.0, 12.0))
    C.append(('wag', wag, 1.0, True, None))

    def swim(u):
        p = {'hips': (0, 0, 0, 7, 2 * math.sin(w2 * u), 0), 'spine': (-2, -3 * math.sin(w2 * u), 0),
             'neck': (4, 0, 0), 'head': (10, 0, 0), 'tail': (-12, 8 * math.sin(w2 * u + 1), 0), 'jaw': (-4, 0, 0)}
        for leg, ph in (('fl', 0.0), ('fr', 0.5), ('hl', 0.5), ('hr', 0.0)):
            a = w2 * (u + ph)
            hind = leg[0] == 'h'
            dy = (-.06 if not hind else -.05) + (.12 if not hind else .13) * math.cos(a)
            dz = (.13 if not hind else .12) + .06 * math.sin(a)
            p[leg] = L(dy=dy, dz=dz, foot=-25 - 30 * max(0, math.sin(a)), paw=-20 * max(0, math.sin(a)), bw=1.0)
        return p
    C.append(('swim', swim, 24 / 30, True, 0.9))

    def eat(u):
        ch = max(0.0, math.sin(w2 * 5 * u))
        return pose_add(EAT, {'jaw': (-3 - 13 * ch, 0, 0), 'head': (2.5 * math.sin(w2 * 5 * u + 1), 2 * math.sin(w2 * u), 0),
                              'neck': (1.5 * math.sin(w2 * 5 * u), 0, 0), 'tail': (0, 9 * math.sin(w2 * u), 0)})
    C.append(('eat', eat, 2.0, True, None))

    # ---- one-shots ----
    def sit_down(u):
        return transition(stand(), SIT, u, body=(0.0, 0.85), steps={'hl': (.10, .50, .035), 'hr': (.32, .72, .035),
                                                                    'fl': (.55, .80, .02), 'fr': (.68, .93, .02)})
    C.append(('sit_down', sit_down, 0.9, False, None))

    def stand_up(u):
        return transition(SIT, stand(), u, body=(0.05, 0.9), steps={'fl': (.0, .25, .02), 'fr': (.12, .37, .02),
                                                                    'hl': (.45, .80, .03), 'hr': (.60, .95, .03)},
                          mid={'neck': (-10, 0, 0), 'hips': (0, -.02, 0, 0, 0, 0)})
    C.append(('stand_up', stand_up, 0.9, False, None))

    BOW = stand(hips=(0, -.02, -.10, -17, 0, 0), spine=(8, 0, 0), neck=(14, 0, 0), head=(2, 0, 0), tail=(-14, 0, 0),
                fl=L(dx=.01, dy=-.24, dz=-.004, foot=70), fr=L(dx=-.01, dy=-.24, dz=-.004, foot=70),
                hl=L(dy=-.02), hr=L(dy=-.02))

    def lie_down(u):
        if u < 0.5:
            return transition(stand(), BOW, u / 0.5, steps={'fl': (.05, .6, .03), 'fr': (.35, .9, .03)})
        return transition(BOW, LIE, (u - 0.5) / 0.5, steps={'hl': (.0, .6, .03), 'hr': (.3, .9, .03),
                                                            'fl': (.3, .8, .0), 'fr': (.3, .8, .0)})
    C.append(('lie_down', lie_down, 1.4, False, None))

    def get_up(u):
        if u < 0.5:
            return transition(LIE, BOW, u / 0.5, steps={'hl': (.1, .7, .03), 'hr': (.35, .95, .03)})
        return transition(BOW, stand(), (u - 0.5) / 0.5, steps={'fl': (.1, .6, .03), 'fr': (.4, .9, .03)})
    C.append(('get_up', get_up, 1.3, False, None))

    def bark(u):
        k = keyed(u, [(0, 0.0), (.18, -.25), (.34, 1.0), (.52, 0.25), (.66, 0.9), (.82, 0.1), (1, 0.0)])
        return stand(hips=(0, .01 * k, -.006 * k, 2.5 * k, 0, 0), spine=(2 * k, 0, 0), neck=(9 * k, 0, 0), head=(13 * k, 0, 0),
                     jaw=(-30 * max(0.0, k), 0, 0), tail=(-18 * abs(k), 0, 0), ear_l=(8 * k, 0, 0), ear_r=(8 * k, 0, 0),
                     **{'loc:tongue': (0, 0, -.003 * max(0, k))})
    C.append(('bark', bark, 0.8, False, None))

    def shake(u):
        env = math.sin(math.pi * u) ** 0.7
        n = 8.0

        def osc(ph):
            return env * math.sin(w2 * n * u - ph)
        return stand(hips=(0, 0, -.012 * env, 0, 0, 11 * osc(2.2)), spine=(0, 0, 10 * osc(1.4) - 11 * osc(2.2)),
                     neck=(-8 * env, 0, 18 * osc(0.6) - 10 * osc(1.4)), head=(-4 * env, 0, 30 * osc(0.0) - 18 * osc(0.6)),
                     ear_l=(0, 0, -38 * osc(-0.9) - 20 * env), ear_r=(0, 0, -38 * osc(-0.9) + 20 * env),
                     tail=(0, 50 * osc(3.2), 0), jaw=(-3 * env, 0, 0),
                     fl=L(dx=.015 * env), fr=L(dx=-.015 * env), hl=L(dx=.015 * env), hr=L(dx=-.015 * env))
    C.append(('shake', shake, 1.6, False, None))

    def jump_in(u):
        crouch = stand(hips=(0, .03, -.11, -7, 0, 0), spine=(6, 0, 0), neck=(10, 0, 0), head=(6, 0, 0), tail=(8, 0, 0),
                       hl=L(dy=-.03), hr=L(dy=-.03))
        launch = {'hips': (0, -.06, .05, 34, 0, 0), 'spine': (-6, 0, 0), 'neck': (-10, 0, 0), 'head': (-12, 0, 0),
                  'tail': (20, 0, 0), 'fl': L(dy=-.06, dz=.10, foot=-70, paw=-30, bw=1), 'fr': L(dy=-.10, dz=.13, foot=-70, paw=-30, bw=1),
                  'hl': L(dy=.10, dz=.02, foot=-30, paw=-35, bw=1), 'hr': L(dy=.07, dz=.02, foot=-30, paw=-35, bw=1)}
        fly = {'hips': (0, -.02, .09, 4, 0, 0), 'spine': (14, 0, 0), 'neck': (-4, 0, 0), 'head': (-6, 0, 0), 'tail': (-10, 0, 0),
               'fl': L(dy=-.12, dz=.07, foot=10, bw=1), 'fr': L(dy=-.15, dz=.06, foot=10, bw=1),
               'hl': L(dy=-.16, dz=.16, foot=-20, paw=-20, bw=1), 'hr': L(dy=-.13, dz=.15, foot=-20, paw=-20, bw=1)}
        land = stand(hips=(0, -.02, -.06, -8, 0, 0), spine=(4, 0, 0), neck=(8, 0, 0), hl=L(dy=-.05), hr=L(dy=-.05), tail=(-10, 0, 0))
        return pose_seq(u, [(0, stand()), (.22, crouch), (.42, launch), (.66, fly), (.84, land), (1, stand())])
    C.append(('jump_in', jump_in, 0.8, False, None))

    def pet(u):
        k = keyed(u, [(0, 0), (.2, 1), (.8, 1), (1, 0)])
        wg = math.sin(w2 * 7 * u)
        p = stand(hips=(.022 * k + .006 * k * wg, 0, -.008 * k, 2 * k, -4 * k * wg, 3 * k), spine=(0, (6 * wg + 5) * k, -3 * k),
                  neck=(8 * k, 10 * k, -4 * k), head=(12 * k, 8 * k, -12 * k + 2 * k * math.sin(w2 * 2 * u)),
                  tail=(-24 * k, 55 * k * math.sin(w2 * 7 * u - .7), 0), ear_l=(-6 * k, 0, 6 * k), ear_r=(-6 * k, 0, -6 * k))
        return pose_add(p, pant(u, 10, 2.5 * k, 9.0 * k))
    C.append(('pet', pet, 2.0, False, None))
    return C


def main():
    reset_scene()
    res = 512 if FAST else 1024
    body, axes, groups = build_mesh()
    log('mesh: %d verts, %d tris' % (len(body.data.vertices), tri_count(body)))
    lo, hi = bbox([body])
    log('bbox', [round(v, 3) for v in lo], [round(v, 3) for v in hi])
    eye_tex = make_eye_texture(os.path.join(CACHE, NAME + '_eye.png'), iris='#5b3413', pupil='round', iris_r=0.70, pupil_r=0.34)
    eye_mat = make_simple_material('eye', (1, 1, 1), rough=0.06, coat=1.0, tex=eye_tex)
    eyes, eye_c = add_eyes(body, EYE['hint'], EYE['r'], EYE['look'], eye_mat, embed=0.5)
    if '--mesh' in ARGS:
        body.data.materials.append(make_simple_material('clay', (0.62, 0.55, 0.42), rough=0.7))
        model_previews(NAME, [body, eyes], Vector((0, -.50, .665)), .17, tag='_clay', res=(800, 500), samples=16, nviews=4, cols=2)
        return
    # ---- textures ----
    pack_uvs(body)
    g = bake_gbuffer(body, res, groups, ao_samples=8 if FAST else 32, ao_dist=0.25)
    col, rough, height = paint(g, eye_c)
    paths = write_textures(NAME, g, col, rough, height, nstrength=1.4)
    mat = make_pbr_material(NAME + '_body', paths, sheen=0.35, sheen_rough=0.45, sheen_tint=(1.0, 0.93, 0.78))
    body.data.materials.clear()
    body.data.materials.append(mat)
    body.data.uv_layers.remove(body.data.uv_layers['flow'])
    log('textures done')
    # ---- rig ----
    arm = build_armature(NAME, bone_list())
    sk, W = skin(body, arm, axes, groups)
    skin_rigid(eyes, 'head')
    collar = make_collar(body, (0, -.352, .565), (0, -.62, .78), width=.026, thick=.005)
    skin_from_nearest(collar, body, W, sk.bones)
    activate(body)
    eyes.select_set(True)
    bpy.ops.object.join()
    for ob in (body, collar):
        bind(ob, arm)
    nbones = len(arm.data.bones)
    log('rig: %d bones' % nbones)
    # ---- clips ----
    P = Poser(arm)
    info = []
    for name, fn, dur, loop, speed in clips():
        act = bake_clip(arm, P, CFG, name, fn, dur, loop, loc_bones=('hips', 'tongue'))
        info.append(dict(name=name, duration=round(act.frame_range[1] / 30.0, 4), loop=loop, **({'speed': speed} if speed else {})))
    log('clips: %d' % len(info))
    if '--noprev' not in ARGS:
        model_previews(NAME, [body, collar], Vector((0, -.50, .665)), .17, res=(800, 500), samples=24)
        anim_previews(NAME, arm, [body, collar],
                      [('sit', 0.0, 60, 10), ('run', 0.0, 90, 5), ('run', 0.5, 90, 5), ('lie', 0.0, 50, 14),
                       ('walk', 0.25, 90, 5), ('trot', 0.0, 90, 5), ('point', 0.0, 80, 8), ('sleep', 0.0, 50, 20),
                       ('eat', 0.1, 70, 8)], res=(640, 400), samples=16)
    # ---- export ----
    push_nla(arm)
    arm['species'] = 'Labrador retriever (yellow)'
    raw = export_glb(os.path.join(CACHE, NAME + '_raw.glb'), [arm, body, collar])
    rep = optimize_glb(raw, NAME, tex=1024)
    if rep is None:
        log('optimise step failed: raw GLB kept at', raw, '- no spec sheet written')
        return
    spec = dict(
        name=NAME, species='Labrador retriever, adult, yellow (companion dog)', file=NAME + '.glb', units='metres',
        forward='+Z (glTF)', up='+Y', origin='ground, under the centre of the trunk',
        dimensions=dict(shoulder_height=0.57, length_nose_to_rump=round(hi.y - 0.0 - (lo.y), 3) - round(hi.y - .295, 3),
                        length_chest_to_rump=0.62, tail_length=0.32, bbox=rep['size'] if rep else None),
        nodes=dict(armature=NAME, body_mesh=NAME + '_body', collar='collar', root_bone='root'),
        materials=[NAME + '_body', 'eye', 'collar', 'collar_tag'],
        collar=dict(node='collar', note='separate skinned mesh; toggle .visible, recolour material "collar" (base colour factor, no texture); "collar_tag" is the brass tag'),
        bones=[b.name for b in arm.data.bones], bone_count=nbones,
        textures=dict(resolution=res, maps=['baseColor', 'normal', 'occlusionRoughnessMetallic'], sheen='KHR_materials_sheen'),
        animations=info, fps=30,
        notes=['all clips are in place (no root translation): the game moves the node; "speed" is the natural ground speed in m/s at playback rate 1',
               'jump_in: body attitude and legs only, the game moves the node along the jump arc (start and end in the standing pose)',
               'one-shots sit_down/stand_up/lie_down/get_up connect the standing pose with the sit / lie loops'],
        budget=dict(triangles=rep['triangles'] if rep else None, kB=rep['ko'] if rep else None),
    )
    write_spec(NAME, spec)
    log('done')


if __name__ == '__main__':
    main()
