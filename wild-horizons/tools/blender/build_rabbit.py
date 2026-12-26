"""Wild Horizons - European rabbit (Oryctolagus cuniculus).

    python3 -I tools/blender/build_rabbit.py [--fast] [--mesh] [--noprev]

Rebuilds mesh, UVs, baked textures, armature, skin weights and all clips, exports the raw GLB to
tools/.cache/animals/rabbit_raw.glb, then optimises it to assets/models/animals/rabbit.glb and writes the spec.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from animal_common_small import *  # noqa: E402,F401

NAME = 'rabbit'

# ----------------------------------------------------------------------------------------------
# anatomy (metres; x left, y back, z up): 0.42 m nose to rump, crouched resting stance
# ----------------------------------------------------------------------------------------------
SPINE = [
    # scut
    dict(y=.246, z=.128, hw=.014, ht=.014, cap=.012),
    dict(y=.226, z=.116, hw=.024, ht=.024),
    dict(y=.206, z=.106, hw=.027, ht=.025, hb=.027),
    # rounded rump, arched back
    dict(y=.185, z=.096, hw=.053, ht=.056, hb=.061, tilt=0, tag='rump'),
    dict(y=.140, z=.100, hw=.067, ht=.073, hb=.073, tilt=0),
    dict(y=.085, z=.105, hw=.071, ht=.077, hb=.075, tilt=0),
    dict(y=.030, z=.105, hw=.067, ht=.073, hb=.071, tilt=0),
    dict(y=-.020, z=.102, hw=.061, ht=.065, hb=.065, tilt=0, tag='rib'),
    dict(y=-.065, z=.100, hw=.055, ht=.057, hb=.059, tilt=0),
    dict(y=-.105, z=.102, hw=.047, ht=.049, hb=.051),
    dict(y=-.130, z=.115, hw=.039, ht=.041, hb=.043),
    # head: deep, blunt, eyes high on the sides
    dict(y=-.150, z=.128, hw=.033, ht=.035, hb=.035, dens=1.6),
    dict(y=-.170, z=.134, hw=.031, ht=.032, hb=.033, dens=1.8),
    dict(y=-.190, z=.130, hw=.025, ht=.025, hb=.028, dens=1.8),
    dict(y=-.205, z=.124, hw=.018, ht=.018, hb=.021, dens=1.8),
    dict(y=-.214, z=.121, hw=.012, ht=.012, hb=.013, dens=1.8, cap=.005),
]
FRONT_LEG = [
    (.030, -.070, .050, .017, .014),
    (.030, -.075, .030, .013, .012),
    (.030, -.085, .014, .021, .014, 'h'),
    (.030, -.090, .006, .023, .015, 'h'),
]
FRONT_TIP = (.030, -.088, .0)
HIND_LEG = [
    (.048, .150, .058, .042, .023),
    (.050, .170, .036, .026, .018),
    (.050, .142, .017, .013, .015, 90),
    (.050, .105, .013, .011, .014, 90),
    (.050, .080, .011, .009, .013, 90),
]
HIND_TIP = (.050, .066, .009)
JAW = [
    dict(y=-.165, z=.099, hw=.016, ht=.005, hb=.008),
    dict(y=-.195, z=.101, hw=.012, ht=.005, hb=.007),
    dict(y=-.207, z=.105, hw=.008, ht=.004, hb=.005, cap=.003),
]
EAR_MID = [(.013, -.152, .156), (.017, -.147, .182), (.021, -.141, .208), (.023, -.136, .226)]
EAR_W = [.012, .016, .014, .007]
EYE = dict(hint=(.029, -.172, .142), look=(.95, -.25, .18), r=.0078, iris='#2a180c', pupil='round', iris_r=.86,
           pupil_r=.52, embed=.5)

J = dict(
    hips=(0, .135, .125), spine_1=(0, .075, .135), spine_2=(0, .020, .130), chest=(0, -.040, .118),
    neck_1=(0, -.105, .118), head=(0, -.145, .132), head_tip=(0, -.200, .126), nose=(0, -.200, .126), nose_tip=(0, -.218, .120),
    jaw=(0, -.165, .107), jaw_tip=(0, -.208, .104),
    tail=[(0, .195, .108), (0, .250, .130)],
    ear=(.014, -.150, .158), ear_tip=(.023, -.135, .228),
    shoulder=(.028, -.080, .085), elbow=(.030, -.055, .055), wrist=(.030, -.078, .022), fpaw=(.030, -.082, .010),
    ftoe=(.030, -.108, .005),
    hip=(.040, .150, .095), stifle=(.048, .095, .060), hock=(.050, .172, .030), hpaw=(.050, .085, .014),
    htoe=(.050, .062, .008),
)
HZ, HW = J['hips'][2], .068


def build_mesh():
    cg = Cage()
    sp = cg.add_sagittal(SPINE, 'spine', n=12)
    for side, s in ((1, 'l'), (-1, 'r')):
        cg.add_leg(sp, 'rib', 3, FRONT_LEG, FRONT_TIP, 'legf', 'legf_' + s, side)
        cg.add_leg(sp, 'rump', 3, HIND_LEG, HIND_TIP, 'legh', 'legh_' + s, side)
        mids = [(side * p[0], p[1], p[2]) for p in EAR_MID]
        cg.add_leaf(mids, EAR_W, (side * .9, .45, 0), .0045, 'ear', 'ear_' + s, curl=.6, dens=1.6, flip=side > 0, tip_len=.008)
    cg.add_sagittal(JAW, 'jaw', n=8, vkind='limb')
    axes = cg.axes
    body = cg.to_object(NAME + '_body')
    groups = read_groups(body)
    sc = Sculpt(body, groups)
    so = ('spine',)
    sc.bulge((.060, .145, .085), (.04, .06, .06), .008, parts=so)          # big thigh
    sc.bulge((.045, -.075, .095), (.03, .04, .04), .003, parts=so)         # shoulder
    sc.bulge(EYE['hint'], .013, -.003, parts=so)                           # eye socket
    sc.bulge((.026, -.186, .112), (.012, .016, .012), .004, parts=so)      # cheeks / whisker pads
    sc.bulge((0, -.196, .145), .014, -.002, parts=so)                      # nose bridge
    return body, axes, groups


def paint(g, eye_c):
    P, N, m = g.P, g.N, g.m
    spine, legf, legh, ear, jaw = m['p_spine'], m['p_legf'], m['p_legh'], m['p_ear'], m['p_jaw']
    a = m['a']
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    agouti, dark, rufous = srgb('#8b7a63'), srgb('#4f4336'), srgb('#a7764a')
    white, buff = srgb('#f0ece3'), srgb('#c9b594')
    blot = fbm3(P, 30.0, 3, 2)
    tick = fbm3(P, 420.0, 2, 8)                 # agouti ticking (banded hairs)
    rag = fbm3(P, 90.0, 3, 5) - 0.5
    st = strands(g.fu, g.fv, width=.0020, length=.022, seed=4)
    col = np.broadcast_to(agouti, P.shape).copy()
    col = mixc(col, dark, np.clip(spine * nstep(.35, .0, a) * .45 + (blot - .5) * .5, 0, 1) * .8)
    col = mixc(col, rufous, spine * nstep(.03, .008, np.abs(y + .118)) * nstep(.45, .1, a) * .7)        # rufous nape
    col = mixc(col, buff, np.clip(spine * nstep(.42, .66, a) * .7, 0, 1))                                 # paler flanks
    aa = a + rag * .14
    belly = spine * nstep(.72, .84, aa) * nstep(.20, .17, y)
    chin = spine * nstep(.62, .74, aa) * nstep(-.125, -.150, y)
    col = mixc(col, white, np.clip(belly + chin, 0, 1))
    col = mixc(col, white, jaw)
    # scut: white below and behind, dark above
    scut = spine * nstep(.196, .208, y)
    col = mixc(col, white, scut * nstep(.30, .45, aa))
    col = mixc(col, dark * .7, scut * nstep(.30, .15, aa))
    # feet buff, pale eye ring
    leg = np.clip(legf + legh, 0, 1)
    col = mixc(col, buff, leg * .75)
    col = mixc(col, white, leg * nstep(.6, .9, a) * .5)
    ring = np.zeros_like(a)
    rim = np.zeros_like(a)
    for c in eye_c:
        d = np.linalg.norm(P - np.array(c, dtype=np.float32), axis=2)
        ring = np.maximum(ring, nstep(EYE['r'] * 2.3, EYE['r'] * 1.5, d))
        rim = np.maximum(rim, nstep(EYE['r'] * 1.45, EYE['r'] * 1.12, d))
    col = mixc(col, buff * 1.1, ring * spine * .8)
    # ears: grey-brown outside, pinkish buff inside, dark rim at the tip
    col = mixc(col, srgb('#d3a995'), ear * nstep(.55, .40, a) * .9)
    col = mixc(col, dark * .6, ear * nstep(.212, .228, z))
    col *= (0.74 + 0.36 * st + 0.34 * (tick - .5) * (1 - np.clip(belly + chin + jaw, 0, 1) * .7))[..., None]
    col = mixc(col, srgb('#1a1310'), rim * spine)
    rough = 0.84 - 0.10 * st
    height = st.copy() * (1 - .7 * rim)
    nose = spine * nstep(.0075, .0045, gdist(g, (0, -.2185, .123), False))
    col = mixc(col, srgb('#8d5f55'), nose)
    split = spine * nstep(.0016, .0006, np.abs(x)) * nstep(-.205, -.214, y) * nstep(.123, .112, z)
    col = mixc(col, srgb('#2a1a17'), split * .8)
    rough = rough * (1 - nose) + .45 * nose
    lip = spine * nstep(-.172, -.186, y) * nstep(.004, .0, np.abs(z - .1045)) * nstep(-.1, -.5, N[..., 2])
    col = mixc(col, srgb('#2a1c18'), np.clip(lip, 0, 1) * .7)
    pad = leg * nstep(-.6, -.9, N[..., 2]) * nstep(.012, .004, z)
    col = mixc(col, buff * .6, pad)
    return col, rough, height


def bones():
    B = quad_bones(J, 1)
    B.append(dict(name='nose', head=J['nose'], tail=J['nose_tip'], parent='head'))
    return B


def skin(body, arm, axes, groups):
    sk = Skinner(body, arm, axes, groups)
    sk.chain('spine', 'v_spine', 'spine', ['tail_1', 'hips', 'spine_1', 'spine_2', 'chest', 'neck_1', 'head', 'nose'])
    for s, sx in (('l', 1), ('r', -1)):
        sk.chain('legf', 'v_limb', 'legf_' + s, ['leg_front_upper_' + s, 'leg_front_lower_' + s, 'leg_front_foot_' + s,
                                                 'leg_front_paw_' + s], side=sx, bw=0.35)
        sk.chain('legh', 'v_limb', 'legh_' + s, ['leg_hind_upper_' + s, 'leg_hind_lower_' + s, 'leg_hind_foot_' + s,
                                                 'leg_hind_paw_' + s], side=sx, bw=0.35)
        sk.chain('ear', 'v_limb', 'ear_' + s, ['head', 'ear_' + s], side=sx, joints=[0.14], bw_abs=0.10)
    sk.rigid('jaw', 'jaw')
    for s, sx in (('l', 1), ('r', -1)):
        sk.envelope('leg_front_upper_' + s, .018, .045, wmax=.8, side=sx, zmax=(.105, .135))
        sk.envelope('leg_hind_upper_' + s, .032, .075, wmax=.9, side=sx, zmax=(.125, .16))
    sk.smooth(3, 0.5)
    return sk, sk.write(4)


# ----------------------------------------------------------------------------------------------
# clips
# ----------------------------------------------------------------------------------------------
CFG = quad_cfg(1, 1, glide=.008)
HOP = dict(phase={'fl': 0.0, 'fr': 0.07, 'hl': 0.52, 'hr': 0.52}, duty=0.42, stride=0.085, stride_h=0.11, lift=0.025,
           lift_h=0.035, bob=0.012, bob_n=1, bob_ph=2.4, pitch=7.0, pitch_ph=0.5, flex=14.0, flex_ph=2.9, neck0=2.0,
           toe_off=10, fold=30, fold_h=8, curl=20, bias={'fl': -.015, 'fr': -.015, 'hl': -.03, 'hr': -.03}, tail_bob=6)
RUN = dict(phase={'fl': 0.0, 'fr': 0.06, 'hl': 0.50, 'hr': 0.54}, duty=0.16, stride=0.15, stride_h=0.17, lift=0.05,
           lift_h=0.06, bob=0.022, bob_n=1, bob_ph=2.3, pitch=11.0, pitch_ph=0.4, flex=30.0, flex_ph=2.85, neck0=6.0, head0=6.0,
           toe_off=14, fold=55, fold_h=14, curl=30, dz=.012, bias={'fl': -.03, 'fr': -.03, 'hl': -.06, 'hr': -.06}, tail_bob=8)
EAT = stand(hips=(0, 0, -.004, -6, 0, 0), spine=(-4, 0, 0), neck=(-22, 0, 0), head=(-20, 0, 0), ear_l=(-28, 0, 0), ear_r=(-28, 0, 0))
ALERT = {'hips': (0, .035, .03, 62, 0, 0), 'spine': (-12, 0, 0), 'neck': (-22, 0, 0), 'head': (-24, 0, 0),
         'tail': (30, 0, 0), 'ear_l': (10, 0, 0), 'ear_r': (10, 0, 0),
         'fl': L(dx=-.006, dy=.012, dz=.012, foot=-50, paw=-30, bw=1), 'fr': L(dx=.006, dy=.012, dz=.012, foot=-50, paw=-30, bw=1),
         'hl': L(dy=.01), 'hr': L(dy=.01)}


def clips():
    C = []
    w2 = 2 * math.pi

    def twitch(u, n=24, amp=1.0):
        s = math.sin(w2 * n * u)
        return {'nose': (7 * amp * s, 0, 0), 'jaw': (-1.5 * amp * max(0, s), 0, 0)}

    def idle(u):
        tw = max(0.0, math.sin(w2 * u + 1.0)) ** 14
        p = stand(head=(1.5 * math.sin(w2 * u), 4 * math.sin(w2 * u + .7), 0), ear_l=(0, -18 * tw, 0),
                  ear_r=(0, 14 * max(0.0, math.sin(w2 * 2 * u + 3)) ** 16, 0))
        return pose_add(pose_add(p, breathe(u, 4, 1.2, dz=.0012)), twitch(u, 30))
    C.append(('idle', idle, 4.0, True, None))

    def hop(u):
        return pose_add(quad_gait(u, HOP), {'ear_l': (-10, 0, 0), 'ear_r': (-10, 0, 0)})
    C.append(('hop', hop, 15 / 30, True, gait_speed(HOP, 15 / 30)))

    def run(u):
        return pose_add(quad_gait(u, RUN), {'ear_l': (-48, 0, 0), 'ear_r': (-48, 0, 0)})
    C.append(('run', run, 7 / 30, True, gait_speed(RUN, 7 / 30)))

    def eat(u):
        ch = math.sin(w2 * 10 * u)
        return pose_add(EAT, {'jaw': (-3 - 4 * ch, 0, 0), 'nose': (4 * ch, 0, 0), 'head': (1.2 * ch, 2 * math.sin(w2 * u), 0),
                              'ear_l': (4 * math.sin(w2 * u), 0, 0)})
    C.append(('eat', eat, 2.0, True, None))

    def alert(u):
        k = keyed(u, [(0, 0.0), (.34, 1.06), (.46, 1.0), (1, 1.0)])
        p = pose_mix(stand(), ALERT, k)
        sw = sstep(.5, .8, u) - sstep(.85, 1.0, u) * 0
        return pose_add(pose_add(p, twitch(u, 18, k)), {'head': (0, 16 * sw, 0), 'ear_l': (0, -10 * sw, 0)})
    C.append(('alert', alert, 1.5, False, None))
    C.append(('death', lambda u: quad_death(u, HZ, HW, 1, {'ear_l': (-30, 0, 0), 'ear_r': (-30, 0, 0)}), 1.3, False, None))
    return C


D = dict(
    name=NAME, species='European rabbit (Oryctolagus cuniculus), adult', build_mesh=build_mesh, eye=EYE, paint=paint,
    bones=bones, skin=skin, cfg=CFG, clips=clips, head=((0, -.165, .15), .075),
    sheen=0.4, sheen_tint=(1.0, 0.95, 0.88), ao_dist=0.08, nstrength=1.3,
    anim_shots=[('idle', 0.0, 60, 10), ('hop', 0.0, 90, 5), ('hop', 0.5, 90, 5), ('run', 0.0, 90, 5), ('run', 0.5, 90, 5),
                ('eat', 0.1, 60, 10), ('alert', 1.0, 60, 8), ('alert', 1.0, 90, 5), ('death', 1.0, 60, 24)],
    spec=dict(dimensions=dict(length_nose_to_rump=0.42, ear_length=0.075, back_height=0.18),
              notes=['idle carries the nose twitch on the "nose" bone; alert ends sitting up on the hind legs (held)',
                     'death ends lying on the right flank (held)']),
)

if __name__ == '__main__':
    build_animal(D)
