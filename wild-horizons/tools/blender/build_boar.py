"""Wild Horizons - wild boar (Sus scrofa), adult male.

    python3 -I tools/blender/build_boar.py [--fast] [--mesh] [--noprev]

Rebuilds mesh, UVs, baked textures, armature, skin weights and all clips, exports the raw GLB to
tools/.cache/animals/boar_raw.glb, then optimises it to assets/models/animals/boar.glb and writes the spec.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from animal_common_small import *  # noqa: E402,F401

NAME = 'boar'

# ----------------------------------------------------------------------------------------------
# anatomy (metres; x left, y back, z up): 0.87 m at the withers, head + body 1.60 m, tail 0.25 m.
# Heavy forequarters, back sloping to a lower rump, long wedge head carried low, short legs.
# ----------------------------------------------------------------------------------------------
SPINE = [
    # tail: thin, hanging, tufted tip
    dict(y=.734, z=.435, hw=.017, ht=.017, cap=.022),
    dict(y=.730, z=.475, hw=.021, ht=.021),
    dict(y=.724, z=.535, hw=.012, ht=.012),
    dict(y=.714, z=.600, hw=.013, ht=.013),
    dict(y=.698, z=.652, hw=.016, ht=.016),
    dict(y=.676, z=.692, hw=.024, ht=.022, hb=.028),
    # rump and trunk: deep barrel, highest at the withers
    dict(y=.650, z=.640, hw=.105, ht=.095, hb=.150, tilt=0, tag='rump'),
    dict(y=.575, z=.630, hw=.165, ht=.140, hb=.205, tilt=0),
    dict(y=.450, z=.620, hw=.196, ht=.170, hb=.245, tilt=0),
    dict(y=.290, z=.615, hw=.208, ht=.190, hb=.255, tilt=0),
    dict(y=.120, z=.615, hw=.214, ht=.210, hb=.262, tilt=0),
    dict(y=-.050, z=.615, hw=.220, ht=.235, hb=.270, tilt=0, tag='rib'),
    dict(y=-.200, z=.615, hw=.218, ht=.258, hb=.272, tilt=0, eb=1.9),
    dict(y=-.330, z=.605, hw=.190, ht=.250, hb=.240, tilt=6),
    # neck: short and very thick
    dict(y=-.430, z=.585, hw=.165, ht=.220, hb=.205),
    dict(y=-.520, z=.555, hw=.142, ht=.180, hb=.172),
    dict(y=-.590, z=.528, hw=.124, ht=.146, hb=.146),
    # head: long wedge, flat snout disc
    dict(y=-.650, z=.500, hw=.112, ht=.118, hb=.122, dens=1.6),
    dict(y=-.710, z=.472, hw=.096, ht=.092, hb=.102, et=2.2, dens=1.8),
    dict(y=-.770, z=.446, hw=.074, ht=.068, hb=.082, et=2.2, dens=1.9),
    dict(y=-.830, z=.424, hw=.058, ht=.052, hb=.062, et=2.4, dens=1.9),
    dict(y=-.885, z=.406, hw=.050, ht=.044, hb=.050, et=2.4, dens=1.9),
    dict(y=-.925, z=.394, hw=.048, ht=.043, hb=.045, et=2.6, dens=1.9),
    dict(y=-.942, z=.391, hw=.043, ht=.039, hb=.040, et=2.6, dens=1.9, cap=.006),
]

FRONT_LEG = [
    (.140, -.215, .400, .105, .075),
    (.140, -.215, .320, .082, .064),
    (.140, -.222, .240, .062, .052),
    (.140, -.232, .160, .050, .045),
    (.140, -.236, .100, .043, .040),
    (.140, -.248, .050, .048, .043, 'h'),
    (.140, -.254, .018, .052, .045, 'h'),
]
FRONT_TIP = (.140, -.253, .0)
HIND_LEG = [
    (.135, .490, .440, .170, .095),
    (.142, .505, .365, .135, .085),
    (.145, .545, .305, .096, .066),
    (.145, .575, .268, .072, .054),
    (.145, .590, .235, .060, .048),
    (.145, .590, .165, .047, .042),
    (.145, .585, .100, .042, .039),
    (.145, .572, .050, .048, .043, 'h'),
    (.145, .566, .018, .052, .045, 'h'),
]
HIND_TIP = (.145, .567, .0)

JAW = [
    dict(y=-.700, z=.372, hw=.056, ht=.012, hb=.022, et=2.4),
    dict(y=-.780, z=.366, hw=.046, ht=.011, hb=.019),
    dict(y=-.860, z=.360, hw=.037, ht=.010, hb=.016),
    dict(y=-.918, z=.354, hw=.028, ht=.008, hb=.012, cap=.008),
]

EAR_MID = [(.078, -.628, .615), (.096, -.624, .655), (.114, -.617, .700), (.126, -.610, .742)]
EAR_W = [.050, .058, .046, .018]

EYE = dict(hint=(.072, -.700, .530), look=(.75, -.55, .25), r=.012, iris='#3a2414', pupil='round', iris_r=.84,
           pupil_r=.46, embed=.55)

J = dict(
    hips=(0, .460, .690), spine_1=(0, .290, .705), spine_2=(0, .100, .720), chest=(0, -.100, .730),
    neck_1=(0, -.360, .690), neck_2=(0, -.490, .620), head=(0, -.600, .550), head_tip=(0, -.920, .405),
    jaw=(0, -.680, .400), jaw_tip=(0, -.918, .354),
    tail=[(0, .664, .695), (0, .690, .664), (0, .708, .612), (0, .720, .555), (0, .728, .495), (0, .736, .420)],
    ear=(.082, -.626, .625), ear_tip=(.128, -.608, .748),
    shoulder=(.125, -.330, .580), elbow=(.140, -.190, .400), wrist=(.140, -.232, .160), fpaw=(.140, -.243, .055),
    ftoe=(.140, -.310, .015),
    hip=(.125, .470, .640), stifle=(.142, .380, .430), hock=(.145, .600, .240), hpaw=(.145, .578, .055),
    htoe=(.145, .515, .015),
)
HZ, HW = J['hips'][2], .19


def build_mesh():
    cg = Cage()
    sp = cg.add_sagittal(SPINE, 'spine', n=16)
    for side, s in ((1, 'l'), (-1, 'r')):
        cg.add_leg(sp, 'rib', 5, FRONT_LEG, FRONT_TIP, 'legf', 'legf_' + s, side)
        cg.add_leg(sp, 'rump', 4, HIND_LEG, HIND_TIP, 'legh', 'legh_' + s, side, ni=3, nk=3)
        mids = [(side * p[0], p[1], p[2]) for p in EAR_MID]
        cg.add_leaf(mids, EAR_W, (side * .85, .5, 0), .012, 'ear', 'ear_' + s, curl=.5, dens=1.6, flip=side > 0,
                    tip_len=.022)
    cg.add_sagittal(JAW, 'jaw', n=8, vkind='limb')
    axes = cg.axes
    body = cg.to_object(NAME + '_body')
    groups = read_groups(body)
    sc = Sculpt(body, groups)
    so = ('spine',)
    sc.bulge((.170, -.250, .620), (.11, .14, .18), .016, parts=so)         # shoulder shield
    sc.bulge((.165, .480, .580), (.11, .15, .18), .016, parts=so)          # ham
    sc.bulge((0, -.220, .880), (.06, .22, .05), .020, parts=so)            # withers crest
    sc.bulge((.140, -.150, .410), .05, .010, dir=(0, 1, 0))               # elbow
    sc.bulge((.145, .612, .246), .032, .010, dir=(0, .9, .4))              # hock
    sc.bulge(EYE['hint'], .026, -.006, parts=so)                           # eye socket
    sc.bulge((.082, -.690, .420), (.04, .06, .06), .012, parts=so)        # jowl
    sc.bulge((.046, -.865, .396), (.02, .03, .02), .007, parts=so)         # tusk bulge of the upper lip
    return body, axes, groups


def paint(g, eye_c):
    P, N, m = g.P, g.N, g.m
    spine, legf, legh, ear, jaw = m['p_spine'], m['p_legf'], m['p_legh'], m['p_ear'], m['p_jaw']
    a = m['a']
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    base, dark, grizz = srgb('#3b2f26'), srgb('#1b1512'), srgb('#7d6c57')
    rusty, black, skin_c = srgb('#57402e'), srgb('#0f0c0a'), srgb('#3a2c28')
    blot = fbm3(P, 9.0, 3, 2)
    fine = fbm3(P, 90.0, 2, 8)
    rag = fbm3(P, 26.0, 3, 5) - 0.5
    st = strands(g.fu, g.fv, width=.0030, length=.075, seed=4)
    st_m = strands(g.fu, g.fv, width=.0040, length=.14, seed=9)
    mane = spine * nstep(.16, .02, a) * nstep(.52, .40, y) * nstep(-.62, -.52, y)        # crest along the back
    st = st * (1 - mane) + st_m * mane
    col = np.broadcast_to(base, P.shape).copy()
    col = mixc(col, rusty, np.clip((blot - .45) * 1.4, 0, 1) * 0.45)
    # grizzled flanks and cheeks: pale bristle tips
    flank = spine * nstep(.28, .50, a + rag * .2) * nstep(.80, .62, a) * nstep(.60, .40, y) * nstep(-.56, -.40, y)
    col = mixc(col, grizz, np.clip(flank * (0.35 + 0.9 * (st - .35)), 0, 1) * 0.75)
    cheek = spine * nstep(-.62, -.68, y) * nstep(-.80, -.74, y) * nstep(.40, .60, a)
    col = mixc(col, grizz, np.clip(cheek * (0.4 + 0.8 * (st - .4)), 0, 1) * 0.6)
    col = mixc(col, dark, mane * 0.85)
    belly = spine * nstep(.78, .92, a) * nstep(.60, .45, y) * nstep(-.40, -.25, y)
    col = mixc(col, dark, belly * 0.6)
    # legs: black below the elbow / hock, tail tuft
    lz = z + rag * .06
    stock_f = legf * nstep(.36, .20, lz)
    stock_h = legh * nstep(.38, .22, lz)
    col = mixc(col, black, np.clip(stock_f + stock_h, 0, 1) * 0.9)
    tuft = spine * nstep(.705, .715, y) * nstep(.50, .47, z)
    col = mixc(col, black, tuft)
    # ears: dark hairy backs, bare skin inside
    col = mixc(col, dark, ear * nstep(.45, .60, a) * 0.9)
    col = mixc(col, skin_c, ear * nstep(.55, .40, a) * 0.8)
    # face: darker muzzle towards the disc
    muzzle = spine * nstep(-.78, -.90, y)
    col = mixc(col, dark, muzzle * 0.7)
    col *= (0.70 + 0.52 * st + 0.12 * (fine - .5))[..., None]
    rough = 0.86 - 0.12 * st
    height = st.copy()
    # snout disc and nostrils
    disc = spine * nstep(-.936, -.9415, y)
    col = mixc(col, srgb('#2c201d'), disc)
    nostril = nstep(.0095, .005, gdist(g, (.014, -.948, .393)))
    col = mixc(col, srgb('#050404'), nostril * disc)
    rough = rough * (1 - disc) + .42 * disc
    height = height * (1 - disc) + disc * .5 - nostril * disc
    rim = np.zeros_like(a)
    for c in eye_c:
        rim = np.maximum(rim, nstep(EYE['r'] * 1.7, EYE['r'] * 1.15, np.linalg.norm(P - np.array(c, dtype=np.float32), axis=2)))
    col = mixc(col, srgb('#120d0b'), rim * spine)
    height = height * (1 - .7 * rim)
    # lips, mouth, tusk
    lip_z = .376 + (-.80 - y) * 0.09
    lip = spine * nstep(-.70, -.74, y) * nstep(.012, .0, np.abs(z - lip_z)) * nstep(-.1, -.5, N[..., 2] - .3 * np.abs(N[..., 0]))
    col = mixc(col, srgb('#17100e'), np.clip(lip, 0, 1))
    tusk = nstep(.0105, .006, gdist_seg(g, (.050, -.850, .385), (.060, -.880, .416)))
    col = mixc(col, srgb('#d9cfb4'), tusk * spine)
    rough = rough * (1 - tusk * spine) + .35 * tusk * spine
    col = mixc(col, srgb('#1c1210'), jaw * nstep(.0, .5, N[..., 2]) * .9)
    col = mixc(col, dark, jaw * 0.5)
    # hooves
    leg = np.clip(legf + legh, 0, 1)
    hoof = leg * nstep(.060, .042, z)
    col = mixc(col, srgb('#15110f'), hoof)
    rough = rough * (1 - hoof) + .48 * hoof
    height = height * (1 - hoof) + hoof * .5
    cleft = leg * nstep(.0045, .0015, np.minimum(np.abs(np.abs(x) - .140), np.abs(np.abs(x) - .145))) * nstep(.07, .03, z) * nstep(.3, -.3, N[..., 1])
    height = height - cleft * .8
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
        sk.envelope('leg_front_upper_' + s, .080, .200, wmax=.85, side=sx, zmax=(.62, .76))
        sk.envelope('leg_hind_upper_' + s, .105, .240, wmax=.9, side=sx, zmax=(.62, .76))
    sk.smooth(3, 0.5)
    return sk, sk.write(4)


# ----------------------------------------------------------------------------------------------
# clips
# ----------------------------------------------------------------------------------------------
CFG = quad_cfg(5, 2, glide=.04)
BR = dict(dz=.003)

WALK = dict(phase={'hl': 0.0, 'fl': 0.25, 'hr': 0.5, 'fr': 0.75}, duty=0.64, stride=0.50, lift=0.060, lift_h=0.050,
            bob=0.007, pitch=0.7, roll=1.2, yaw=1.6, yaw_ph=0.6, sway=0.008, head=2.6, head_ph=1.2, neck0=-4, head0=2,
            tail_sway=10.0, tail_lift=0.0, toe_off=20, fold=30, fold_h=20, bias={'fl': -.06, 'fr': -.06, 'hl': -.04, 'hr': -.04})
TROT = dict(phase={'hl': 0.0, 'fr': 0.0, 'hr': 0.5, 'fl': 0.5}, duty=0.42, stride=0.56, lift=0.085, lift_h=0.070,
            bob=0.013, bob_ph=0.6, pitch=0.8, roll=0.8, yaw=1.0, head=1.6, neck0=-5, head0=3, tail_sway=6.0, tail_lift=30.0,
            toe_off=24, fold=44, fold_h=28, dz=-.008, bias={'fl': -.075, 'fr': -.075, 'hl': -.045, 'hr': -.045})
RUN = dict(phase={'hl': 0.0, 'hr': 0.10, 'fr': 0.48, 'fl': 0.58}, duty=0.24, stride=0.74, stride_h=0.78, lift=0.15,
           lift_h=0.13, bob=0.032, bob_n=1, bob_ph=2.2, pitch=4.0, pitch_ph=0.3, flex=9.0, flex_ph=2.75, neck0=-8.0,
           head0=6.0, tail_lift=70.0, tail_bob=8.0, toe_off=28, fold=60, fold_h=40, curl=34, dz=-.025,
           bias={'fl': -.12, 'fr': -.12, 'hl': -.10, 'hr': -.10})

LIE = stand(hips=(0, .02, -.345, 2, 3, 0), spine=(4, -6, 0), neck=(-14, 12, 0), head=(-6, 8, 4),
            tail=(4, 20, 0), ear_l=(-4, 0, 0), ear_r=(-4, 0, 0),
            fl=L(dx=.012, dy=-.34, dz=-.012, foot=88), fr=L(dx=-.012, dy=-.34, dz=-.012, foot=88),
            hl=L(dx=.10, dy=-.18, foot=88, ko=2.4), hr=L(dx=-.10, dy=-.18, foot=88, ko=2.4))
BOW = stand(hips=(0, -.025, -.11, -12, 0, 0), spine=(6, 0, 0), neck=(10, 0, 0), head=(2, 0, 0), tail=(-6, 0, 0),
            fl=L(dx=.012, dy=-.27, dz=-.006, foot=70), fr=L(dx=-.012, dy=-.27, dz=-.006, foot=70),
            hl=L(dy=-.025), hr=L(dy=-.025))
EAT = stand(hips=(0, -.012, -.03, -7, 0, 0), spine=(-4, 0, 0), neck=(-30, 0, 0), head=(-16, 0, 0),
            fl=L(dx=.02, dy=-.02), fr=L(dx=-.02, dy=-.02), tail=(4, 0, 0))
ALERT = stand(hips=(0, .010, .008, 2, 0, 0), spine=(2, 0, 0), neck=(22, 0, 0), head=(-4, 0, 0), tail=(-60, 0, 0),
              ear_l=(8, -8, 0), ear_r=(8, 8, 0))


def clips():
    C = []
    w2 = 2 * math.pi

    def idle(u):
        tw = max(0.0, math.sin(w2 * 2 * u + 1.0)) ** 10
        p = stand(tail=(2, 14 * math.sin(w2 * 3 * u), 0), head=(2 * math.sin(w2 * u + .8), 6 * math.sin(w2 * u), 0),
                  neck=(1.5 * math.sin(w2 * 2 * u), 4 * math.sin(w2 * u + .4), 0),
                  ear_l=(0, -14 * tw, 0), ear_r=(0, 10 * max(0.0, math.sin(w2 * 3 * u)) ** 12, 0))
        return pose_add(p, breathe(u, 3, 1.0, **BR))
    C.append(('idle', idle, 5.0, True, None))
    C.append(('walk', lambda u: quad_gait(u, WALK), 26 / 30, True, gait_speed(WALK, 26 / 30)))
    C.append(('trot', lambda u: quad_gait(u, TROT), 15 / 30, True, gait_speed(TROT, 15 / 30)))

    def run(u):
        return pose_add(quad_gait(u, RUN), {'ear_l': (-18, 0, 0), 'ear_r': (-18, 0, 0), 'jaw': (-4, 0, 0)})
    C.append(('run', run, 12 / 30, True, gait_speed(RUN, 12 / 30)))

    def eat(u):
        # rooting: snout pushed into the ground, short thrusts
        root = max(0.0, math.sin(w2 * 3 * u)) ** 2
        return pose_add(EAT, {'jaw': (-2 - 8 * max(0.0, math.sin(w2 * 6 * u)), 0, 0),
                              'head': (-6 * root + 2 * math.sin(w2 * 6 * u + 1), 5 * math.sin(w2 * u), 0),
                              'neck': (-5 * root, 3 * math.sin(w2 * u), 0), 'tail': (0, 16 * math.sin(w2 * 4 * u), 0)})
    C.append(('eat', eat, 3.0, True, None))

    def lie(u):
        w = math.sin(w2 * u)
        tw = max(0.0, math.sin(w2 * 2 * u + 2.0)) ** 12
        return pose_add(LIE, {'spine': (1.5 * w, 0, 0), 'hips': (0, 0, .004 * w, 0, 0, 0), 'neck': (-1.0 * w, 0, 0),
                              'ear_l': (0, -16 * tw, 0), 'tail': (0, 4 * w, 0)})
    C.append(('lie', lie, 4.0, True, None))

    def alert(u):
        k = keyed(u, [(0, 0.0), (.30, 1.08), (.42, 1.0), (1, 1.0)])
        sw = sstep(.45, .8, u)
        p = pose_mix(stand(), ALERT, k)
        return pose_add(p, {'head': (0, 12 * sw, 0), 'ear_l': (0, 6 * math.sin(w2 * 3 * u) * (1 - sw), 0)})
    C.append(('alert', alert, 1.4, False, None))

    def lie_down(u):
        if u < 0.5:
            return transition(stand(), BOW, u / 0.5, steps={'fl': (.05, .6, .04), 'fr': (.35, .9, .04)})
        return transition(BOW, LIE, (u - 0.5) / 0.5, steps={'hl': (.0, .6, .04), 'hr': (.3, .9, .04), 'fl': (.3, .8, 0), 'fr': (.3, .8, 0)})
    C.append(('lie_down', lie_down, 1.8, False, None))

    def get_up(u):
        if u < 0.5:
            return transition(LIE, BOW, u / 0.5, steps={'hl': (.1, .7, .04), 'hr': (.35, .95, .04)})
        return transition(BOW, stand(), (u - 0.5) / 0.5, steps={'fl': (.1, .6, .04), 'fr': (.4, .9, .04)})
    C.append(('get_up', get_up, 1.5, False, None))
    C.append(('death', lambda u: quad_death(u, HZ, HW, 1, {'tail': (0, -10, 0)}), 1.8, False, None))
    return C


D = dict(
    name=NAME, species='Wild boar (Sus scrofa), adult male', build_mesh=build_mesh, eye=EYE, paint=paint,
    bones=lambda: quad_bones(J, 5), skin=skin, cfg=CFG, clips=clips, head=((0, -.780, .480), .27),
    sheen=0.25, sheen_tint=(0.9, 0.82, 0.7), ao_dist=0.35, nstrength=1.7,
    anim_shots=[('idle', 0.0, 60, 10), ('walk', 0.25, 90, 5), ('trot', 0.0, 90, 5), ('run', 0.0, 90, 5),
                ('eat', 0.1, 70, 8), ('lie', 0.0, 50, 20), ('alert', 1.0, 60, 8), ('death', 1.0, 60, 24)],
    spec=dict(dimensions=dict(shoulder_height=0.87, head_body_length=1.60, tail_length=0.25),
              notes=['eat is the rooting loop (snout in the ground)',
                     'alert ends in the alert stance (held); death ends lying on the right flank (held)',
                     'lie_down / get_up connect the standing pose with the lie loop']),
)

if __name__ == '__main__':
    build_animal(D)
