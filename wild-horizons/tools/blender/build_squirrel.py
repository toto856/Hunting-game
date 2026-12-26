"""Wild Horizons - red squirrel (Sciurus vulgaris).

    python3 -I tools/blender/build_squirrel.py [--fast] [--mesh] [--noprev]

The anatomy is derived from the fox layout (same topology and skeleton), rescaled to 0.22 m head + body, with a
rounder head, tufted ears, plump trunk and an upright bushy tail. Exports assets/models/animals/squirrel.glb.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from animal_common_small import *  # noqa: E402,F401
import build_fox as F  # noqa: E402

NAME = 'squirrel'
K = 0.30            # fox -> squirrel length scale
ZS = 0.60           # legs much shorter than a fox's: the belly rides close to the ground
HC = .456           # fox head centre height
NZ = .296           # fox neck base height


def hy(y):
    """Fox sagittal position -> squirrel: short neck, full skull, short muzzle."""
    if y >= -.160:
        return y * K
    if y >= -.290:
        return (-.160 + (y + .160) * 0.55) * K
    b = -.160 - .130 * 0.55
    if y >= -.345:
        return (b + (y + .290) * 1.1) * K
    return (b - .055 * 1.1 + (y + .345) * 0.6) * K


def bz(z):
    return z * K * ZS


def nz(z):
    """Height of a neck / head station: the head is carried low, close to the shoulders."""
    return (NZ + (z - NZ) * 0.5) * K * ZS


HZC = nz(HC)


def fz(z):
    """Height of a head feature (ear, eye, jaw) relative to the enlarged head."""
    return HZC + (z - HC) * K * 1.45


def station(d, wide=1.0, tall=1.0, z=None):
    o = dict(d)
    o['y'] = hy(d['y'])
    o['z'] = bz(d['z']) if z is None else z
    for f, m in (('hw', wide), ('ht', tall), ('hb', tall)):
        if f in d:
            o[f] = d[f] * K * m
    if 'cap' in d:
        o['cap'] = d['cap'] * K
    return o


BODY_W = [1.30, 1.36, 1.30, 1.24, 1.20, 1.16, 1.14, 1.16]        # rump ... chest : wide haunches
ARCH = [.002, .008, .012, .012, .009, .005, .001, -.001]          # arched back
NECK_W = [1.30, 1.42, 1.52]
HEAD_W = [1.60, 1.62, 1.62, 1.66, 1.60, 1.50, 1.30]
TAIL = [
    # big bushy tail rising behind the rump and curling forward at the top (tip first)
    dict(y=.070, z=.190, hw=.012, ht=.011, cap=.012),
    dict(y=.098, z=.200, hw=.028, ht=.024),
    dict(y=.130, z=.186, hw=.036, ht=.028),
    dict(y=.150, z=.152, hw=.038, ht=.029),
    dict(y=.150, z=.115, hw=.034, ht=.027),
    dict(y=.132, z=.084, hw=.024, ht=.021),
    dict(y=.110, z=.068, hw=.014, ht=.013),
    dict(y=.0936, z=.0608, hw=.0085, ht=.008, hb=.0095),
]
fox_body = F.SPINE[7:]
SPINE = TAIL + [station(d, w, 1.08, bz(d['z']) + dz) for d, w, dz in zip(fox_body[:8], BODY_W, ARCH)] \
    + [station(d, w, 1.15, nz(d['z'])) for d, w in zip(fox_body[8:11], NECK_W)] \
    + [station(d, w, w * 0.98, nz(d['z'])) for d, w in zip(fox_body[11:], HEAD_W)]


def leg(st, fat=1.3):
    out = []
    for s in st:
        t = (s[0] * K * 1.12, s[1] * K, bz(s[2]), s[3] * K * fat, s[4] * K * fat)
        out.append(t + tuple(s[5:]))
    return out


FRONT_LEG, HIND_LEG = leg(F.FRONT_LEG, 1.2), leg(F.HIND_LEG, 1.45)
FRONT_TIP = (F.FRONT_TIP[0] * K * 1.12, F.FRONT_TIP[1] * K, 0.0)
HIND_TIP = (F.HIND_TIP[0] * K * 1.12, F.HIND_TIP[1] * K, 0.0)
JAW = [station(d, 1.4, 1.2, z) for d, z in zip(F.JAW, (.0545, .0560, .0580, .0598))]      # tucked under the muzzle

EZ = .480           # fox ear base height


def ear_pt(p):
    return (p[0] * K * 1.5, hy(p[1]), fz(EZ) + (p[2] - EZ) * K * 0.85)


EAR_MID = [ear_pt(p) for p in F.EAR_MID]
EAR_W = [w * K * 1.05 for w in F.EAR_W]
EYE = dict(hint=(.025 * K * 1.6, hy(-.346), fz(.472)), look=(.8, -.5, .2), r=.0046, iris='#160d07', pupil='round',
           iris_r=.92, pupil_r=.62, embed=.5)


def jb(p, i=None):          # trunk and leg joints
    return (p[0] * K * (1.12 if p[0] else 1.0), p[1] * K, bz(p[2]) + (ARCH[i] if i is not None else 0.0))


def jn(p):                  # neck and head joints
    return (0.0, hy(p[1]), nz(p[2]))


def jf(p):                  # jaw joints
    return (0.0, hy(p[1]), .0565 if p[1] > -.37 else .0595)


FJ = F.J
J = dict(
    hips=jb(FJ['hips'], 1), spine_1=jb(FJ['spine_1'], 3), spine_2=jb(FJ['spine_2'], 4), chest=jb(FJ['chest'], 5),
    neck_1=jn(FJ['neck_1']), neck_2=jn(FJ['neck_2']), head=jn(FJ['head']), head_tip=jn(FJ['head_tip']),
    jaw=jf(FJ['jaw']), jaw_tip=jf(FJ['jaw_tip']),
    tail=[(0, .0900, .0608), (0, .1180, .0740), (0, .1440, .1000), (0, .1510, .1400), (0, .1380, .1800), (0, .0640, .1890)],
    ear=ear_pt(FJ['ear']), ear_tip=ear_pt(FJ['ear_tip']),
    shoulder=jb(FJ['shoulder']), elbow=jb(FJ['elbow']), wrist=jb(FJ['wrist']), fpaw=jb(FJ['fpaw']), ftoe=jb(FJ['ftoe']),
    hip=jb(FJ['hip']), stifle=jb(FJ['stifle']), hock=jb(FJ['hock']), hpaw=jb(FJ['hpaw']), htoe=jb(FJ['htoe']),
)
HZ, HW = J['hips'][2], .075 * K * 1.2


def build_mesh():
    cg = Cage()
    sp = cg.add_sagittal(SPINE, 'spine', n=16)
    for side, s in ((1, 'l'), (-1, 'r')):
        cg.add_leg(sp, 'rib', 5, FRONT_LEG, FRONT_TIP, 'legf', 'legf_' + s, side)
        cg.add_leg(sp, 'rump', 4, HIND_LEG, HIND_TIP, 'legh', 'legh_' + s, side, ni=3, nk=3)
        mids = [(side * p[0], p[1], p[2]) for p in EAR_MID]
        cg.add_leaf(mids, EAR_W, (side * .85, .5, 0), .0024, 'ear', 'ear_' + s, curl=.5, dens=1.6, flip=side > 0,
                    tip_len=.005)
    cg.add_sagittal(JAW, 'jaw', n=8, vkind='limb')
    axes = cg.axes
    body = cg.to_object(NAME + '_body')
    groups = read_groups(body)
    sc = Sculpt(body, groups)
    so = ('spine',)
    sc.bulge((.024, .062, .052), (.016, .024, .022), .004, parts=so)       # haunch
    sc.bulge(EYE['hint'], .006, -.0012, parts=so)                          # eye socket
    sc.bulge((.018, hy(-.325), HZC - .007), (.008, .01, .009), .0022, parts=so)   # cheek pouch
    return body, axes, groups


def paint(g, eye_c):
    P, N, m = g.P, g.N, g.m
    spine, legf, legh, ear, jaw = m['p_spine'], m['p_legf'], m['p_legh'], m['p_ear'], m['p_jaw']
    a = m['a']
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    rust, dark, pale = srgb('#a5501f'), srgb('#6e3214'), srgb('#c98646')
    white, black = srgb('#f2ece2'), srgb('#140e0b')
    blot = fbm3(P, 70.0, 3, 2)
    fine = fbm3(P, 420.0, 2, 8)
    rag = fbm3(P, 190.0, 3, 5) - 0.5
    tail = spine * np.clip(nstep(.094, .102, y) + nstep(.120, .132, z), 0, 1)
    st = strands(g.fu, g.fv, width=.0026, length=.045, seed=4)
    st_t = strands(g.fu, g.fv, width=.0036, length=.11, seed=9)
    st = st * (1 - tail) + st_t * tail
    col = np.broadcast_to(rust, P.shape).copy()
    col = mixc(col, dark, np.clip(spine * nstep(.28, .0, a) * 0.5 + (blot - .5) * .5, 0, 1) * 0.7)
    col = mixc(col, pale, np.clip(spine * nstep(.40, .62, a) * 0.5 + (.5 - blot) * .3, 0, 1) * 0.6)
    # white underside: chin, throat, chest, belly
    aa = a + rag * 0.14
    under = spine * nstep(.68, .80, aa) * nstep(.088, .070, y)
    col = mixc(col, white, np.clip(under, 0, 1) * (1 - tail))
    col = mixc(col, white, jaw)
    # tail: darker, long guard hairs
    col = mixc(col, dark * 0.8, tail * np.clip(0.3 + 0.9 * (st_t - 0.45) + (blot - .5), 0, 1) * 0.75)
    # feet a little darker, ear tufts dark
    lz = z + rag * .01
    col = mixc(col, dark, np.clip(legf + legh, 0, 1) * nstep(.014, .006, lz) * 0.6)
    ez = fz(EZ)
    col = mixc(col, dark * 0.7, ear * nstep(ez + .012, ez + .021, z))
    col = mixc(col, srgb('#e3c9a8'), ear * nstep(.55, .40, a) * nstep(ez + .020, ez + .010, z) * 0.7)
    col *= (0.78 + 0.40 * st + 0.10 * (fine - .5))[..., None]
    rough = 0.84 - 0.10 * st
    height = st.copy()
    # nose, eye rim, mouth
    ny = hy(-.4215)
    nzc = nz(.434)
    nose = spine * nstep(ny + .0012, ny - .0004, y) * nstep(nzc - .004, nzc - .001, z)
    col = mixc(col, srgb('#2a1a16'), nose)
    rough = rough * (1 - nose) + .4 * nose
    rim = np.zeros_like(a)
    for c in eye_c:
        d = np.linalg.norm(P - np.array(c, dtype=np.float32), axis=2)
        rim = np.maximum(rim, nstep(EYE['r'] * 1.9, EYE['r'] * 1.2, d))
    col = mixc(col, srgb('#e6d2b4'), rim * spine * 0.75)                 # pale eye ring
    col = mixc(col, srgb('#1c1210'), jaw * nstep(.0, .5, N[..., 2]) * .8)
    leg = np.clip(legf + legh, 0, 1)
    pad = leg * nstep(-.55, -.85, N[..., 2]) * nstep(.006, .0025, z)
    col = mixc(col, srgb('#2a1c18'), pad)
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
        sk.envelope('leg_front_upper_' + s, .030 * K, .085 * K, wmax=.85, side=sx, zmax=(bz(.30), bz(.36)))
        sk.envelope('leg_hind_upper_' + s, .042 * K, .100 * K, wmax=.9, side=sx, zmax=(bz(.30), bz(.36)))
    sk.smooth(3, 0.5)
    return sk, sk.write(4)


# ----------------------------------------------------------------------------------------------
# clips
# ----------------------------------------------------------------------------------------------
CFG = quad_cfg(5, 2, glide=.02 * K)
BR = dict(dz=.0005)
LEN_KEYS = ('stride', 'stride_h', 'lift', 'lift_h', 'bob', 'sway', 'dz')
GAIT_K = dict(stride=.72, stride_h=.72, lift=ZS, lift_h=ZS, bob=ZS)


def gait(g, **over):
    o = dict(g)
    for k in LEN_KEYS:
        if k in o:
            o[k] = o[k] * K * GAIT_K.get(k, 1.0)
    o['bias'] = {k: v * K for k, v in g.get('bias', {}).items()}
    o.update(over)
    return o


WALK = gait(F.WALK, tail_sway=3.0, tail_lift=0.0, neck0=4, head0=-2)
RUN = gait(F.RUN, tail_lift=-10.0, tail_bob=5.0, neck0=-6.0, head0=6.0, flex=24.0)

SIT = stand(hips=(0, .004, -.016, 44, 0, 0), spine=(-12, 0, 0), neck=(-16, 0, 0), head=(-16, 0, 0), tail=(-6, 0, 0),
            tail_1=(-40, 0, 0),            # the tail stays upright along the back when the animal sits up
            fl=L(dy=.018, dz=.046, foot=-70, paw=-30, bw=1), fr=L(dy=.018, dz=.046, foot=-70, paw=-30, bw=1),
            hl=L(dy=-.03 * K), hr=L(dy=-.03 * K))


def clips():
    C = []
    w2 = 2 * math.pi

    def idle(u):
        tw = max(0.0, math.sin(w2 * 2 * u + 1.0)) ** 10
        fl = max(0.0, math.sin(w2 * 3 * u)) ** 6
        p = stand(tail=(3 * fl, 4 * math.sin(w2 * u), 0), head=(3 * math.sin(w2 * 2 * u + .8), 14 * math.sin(w2 * u), 0),
                  neck=(2 * math.sin(w2 * 2 * u), 6 * math.sin(w2 * u + .4), 0), ear_l=(0, -14 * tw, 0), ear_r=(0, 10 * tw, 0))
        return pose_add(p, breathe(u, 4, 1.0, **BR))
    C.append(('idle', idle, 4.0, True, None))
    C.append(('walk', lambda u: quad_gait(u, WALK), 10 / 30, True, gait_speed(WALK, 10 / 30)))
    C.append(('run', lambda u: quad_gait(u, RUN), 8 / 30, True, gait_speed(RUN, 8 / 30)))

    def eat(u):
        # sitting up on the haunches, nibbling something held in the forepaws
        nib = max(0.0, math.sin(w2 * 8 * u))
        return pose_add(SIT, {'jaw': (-3 - 12 * nib, 0, 0), 'head': (2 * math.sin(w2 * 8 * u + 1), 5 * math.sin(w2 * u), 0),
                              'tail': (2 * math.sin(w2 * 2 * u), 0, 0)})
    C.append(('eat', eat, 3.0, True, None))

    def alert(u):
        k = keyed(u, [(0, 0.0), (.30, 1.08), (.42, 1.0), (1, 1.0)])
        sw = sstep(.45, .8, u)
        fl = max(0.0, math.sin(w2 * 5 * u)) ** 4
        return pose_add(pose_mix(stand(), SIT, k), {'head': (0, 16 * sw, 0), 'tail': (8 * fl * k, 0, 0)})
    C.append(('alert', alert, 1.2, False, None))
    C.append(('death', lambda u: quad_death(u, HZ, HW, 1, {'tail': (40, 0, 0)}), 1.2, False, None))
    return C


D = dict(
    name=NAME, species='Red squirrel (Sciurus vulgaris), adult', build_mesh=build_mesh, eye=EYE, paint=paint,
    bones=lambda: quad_bones(J, 5), skin=skin, cfg=CFG, clips=clips, head=((0, hy(-.335), HZC), .045),
    tex=512, tex_out=512, sheen=0.5, sheen_tint=(1.0, 0.84, 0.62), ao_dist=0.05, nstrength=1.4,
    anim_shots=[('idle', 0.0, 60, 10), ('walk', 0.25, 90, 5), ('run', 0.0, 90, 5), ('eat', 0.1, 70, 8), ('alert', 1.0, 60, 8),
                ('death', 1.0, 60, 24)],
    spec=dict(dimensions=dict(shoulder_height=0.085, head_body_length=0.22, tail_length=0.18),
              notes=['eat: sitting up on the haunches, forepaws raised; alert ends sitting up (held)',
                     'death ends lying on the right flank (held)']),
)

if __name__ == '__main__':
    build_animal(D)
