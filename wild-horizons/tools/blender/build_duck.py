"""Wild Horizons - mallard (Anas platyrhynchos), drake + hen plumage.

    python3 -I tools/blender/build_duck.py [--fast] [--mesh] [--noprev]

The bird is modelled floating: z = 0 is the waterline (about a third of the hull is under water). The wings are
modelled spread; every clip except "fly" shrinks them into the shoulders (bone scale), the folded wing being part of
the painted flank. Exports assets/models/animals/duck.glb with a second material "duck_hen" for the female.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from animal_common_small import *  # noqa: E402,F401

NAME = 'duck'
S = 1.15            # overall size: 0.54 m from bill to tail


def st(**d):
    o = dict(d)
    for f in ('y', 'z', 'hw', 'ht', 'hb', 'cap'):
        if f in o:
            o[f] = o[f] * S
    return o


def P3(x, y, z):
    return (x * S, y * S, z * S)


SPINE = [
    # tail (slightly cocked) ... hull ... breast
    st(y=.205, z=.066, hw=.011, ht=.005, cap=.012),
    st(y=.172, z=.057, hw=.032, ht=.013),
    st(y=.132, z=.046, hw=.058, ht=.034, hb=.040),
    st(y=.080, z=.036, hw=.078, ht=.052, hb=.062, tag='rump'),
    st(y=.020, z=.032, hw=.086, ht=.060, hb=.070),
    st(y=-.040, z=.032, hw=.084, ht=.060, hb=.070, tag='rib'),
    st(y=-.090, z=.040, hw=.072, ht=.056, hb=.064),
    st(y=-.122, z=.056, hw=.054, ht=.046, hb=.052),
    # neck: leans forward, S curve
    st(y=-.142, z=.090, hw=.031, ht=.030),
    st(y=-.150, z=.126, hw=.022, ht=.022),
    st(y=-.158, z=.158, hw=.022, ht=.022),
    # head
    st(y=-.170, z=.184, hw=.027, ht=.026, dens=1.5),
    st(y=-.190, z=.196, hw=.030, ht=.028, dens=1.7),
    st(y=-.212, z=.192, hw=.026, ht=.023, dens=1.7),
    # bill
    st(y=-.228, z=.184, hw=.017, ht=.012, hb=.011, dens=1.6),
    st(y=-.250, z=.178, hw=.0165, ht=.008, hb=.007, dens=1.6),
    st(y=-.272, z=.174, hw=.0155, ht=.006, hb=.005, cap=.006, dens=1.6),
]
WING_MID = [P3(.030, -.045, .086), P3(.140, -.050, .092), P3(.260, -.040, .094), P3(.360, -.012, .092), P3(.435, .028, .088)]
WING_W = [w * S for w in (.074, .086, .076, .055, .020)]
EYE = dict(hint=P3(.024, -.196, .204), look=(.95, -.25, .15), r=.0048 * S, iris='#2a1608', pupil='round', iris_r=.9,
           pupil_r=.55, embed=.5)

J = dict(
    hips=P3(0, .090, .040), chest=P3(0, -.030, .040), neck_1=P3(0, -.126, .062), neck_2=P3(0, -.148, .116),
    head=P3(0, -.160, .170), head_tip=P3(0, -.265, .178), tail=P3(0, .110, .046), tail_tip=P3(0, .205, .066),
    wing_1=P3(.046, -.046, .086), wing_2=P3(.240, -.044, .093), wing_tip=P3(.435, .028, .088),
)


def build_mesh():
    cg = Cage()
    cg.add_sagittal(SPINE, 'spine', n=16)
    for side, s in ((1, 'l'), (-1, 'r')):
        mids = [(side * p[0], p[1], p[2]) for p in WING_MID]
        cg.add_leaf(mids, WING_W, (0, 1, 0), .0045 * S, 'wing', 'wing_' + s, curl=.12, dens=1.3, flip=side > 0,
                    tip_len=.03 * S)
    axes = cg.axes
    body = cg.to_object(NAME + '_body')
    groups = read_groups(body)
    sc = Sculpt(body, groups)
    so = ('spine',)
    sc.bulge(P3(.070, .030, .070), (.03 * S, .09 * S, .04 * S), .008 * S, parts=so)       # folded wing on the flank
    sc.bulge(P3(.026, -.186, .196), .012 * S, .0025 * S, parts=so)                        # cheek
    sc.bulge(EYE['hint'], .008 * S, -.0012 * S, parts=so)                                 # eye socket
    return body, axes, groups


def bones():
    B = [dict(name='root', head=(0, 0, 0), tail=(0, -.05, 0), parent=None, deform=False)]

    def add(name, h, t, parent):
        B.append(dict(name=name, head=h, tail=t, parent=parent))
    add('hips', J['hips'], J['chest'], 'root')
    add('chest', J['chest'], J['neck_1'], 'hips')
    add('neck_1', J['neck_1'], J['neck_2'], 'chest')
    add('neck_2', J['neck_2'], J['head'], 'neck_1')
    add('head', J['head'], J['head_tip'], 'neck_2')
    add('tail_1', J['tail'], J['tail_tip'], 'hips')
    add('wing_1_l', J['wing_1'], J['wing_2'], 'chest')
    add('wing_2_l', J['wing_2'], J['wing_tip'], 'wing_1_l')
    return mirror_bones(B)


def skin(body, arm, axes, groups):
    sk = Skinner(body, arm, axes, groups)
    sk.chain('spine', 'v_spine', 'spine', ['tail_1', 'hips', 'chest', 'neck_1', 'neck_2', 'head'])
    for s, sx in (('l', 1), ('r', -1)):
        sk.chain('wing', 'v_limb', 'wing_' + s, ['wing_1_' + s, 'wing_2_' + s], side=sx, bw=0.3)
    sk.smooth(2, 0.5)
    return sk, sk.write(4)


# ----------------------------------------------------------------------------------------------
# plumage
# ----------------------------------------------------------------------------------------------
def paint(g, eye_c):
    P, N, m = g.P, g.N, g.m
    spine, wing = m['p_spine'], m['p_wing']
    a = m['a']
    x, y, z = P[..., 0] / S, P[..., 1] / S, P[..., 2] / S
    ax = np.abs(x)
    blot = fbm3(P, 60.0, 3, 2)
    fine = fbm3(P, 900.0, 2, 8)
    verm = fbm3(P * np.array([1.0, 6.0, 1.0], dtype=np.float32), 520.0, 2, 4)      # fine vermiculation across the body
    feath = strands(g.fu, g.fv, width=.006, length=.035, seed=3)
    rag = fbm3(P, 150.0, 3, 5) - 0.5

    # regions of the body loft (rest pose)
    bill = spine * nstep(-.219, -.224, y)
    nail = bill * nstep(-.266, -.270, y)
    head = spine * nstep(.128, .136, z + rag * .006) * (1 - bill)
    ring = spine * nstep(.114, .120, z) * nstep(.134, .128, z) * nstep(-.120, -.132, y)
    breast = spine * nstep(-.078, -.094, y + rag * .012) * nstep(.122, .112, z) * (1 - bill)
    stern = spine * nstep(.098, .112, y + rag * .01)
    tailw = spine * nstep(.168, .182, y)
    back = spine * nstep(.30, .12, a) * nstep(-.090, -.070, y) * (1 - stern)
    belly = spine * nstep(.72, .88, a)
    ys, as_ = y + rag * .010, a + rag * .03
    spec = spine * nstep(.040, .052, ys) * nstep(.094, .080, ys) * nstep(.27, .31, as_) * nstep(.40, .36, as_)
    spec_edge = spine * nstep(.030, .040, ys) * nstep(.104, .094, ys) * nstep(.27, .31, as_) * nstep(.40, .36, as_) * (1 - spec)
    top = np.clip(N[..., 2] * 3, 0, 1)                      # wing upper side
    w_spec = wing * nstep(.10, .14, ax) * nstep(.29, .25, ax) * nstep(-.012, .004, y)
    w_bar = wing * nstep(.09, .13, ax) * nstep(.30, .26, ax) * nstep(-.030, -.016, y) * (1 - w_spec)
    w_tip = wing * nstep(.27, .34, ax)

    def finish(col, sheen_head=0.0):
        col = col * (0.84 + 0.26 * feath + 0.10 * (fine - .5))[..., None]
        rough = 0.72 - 0.10 * feath - 0.30 * bill - 0.22 * sheen_head
        return col, np.clip(rough, 0.2, 1.0), feath * (1 - bill) * 0.8

    # ---- drake ----
    grey = srgb('#b9b4a8')
    col = np.broadcast_to(grey, P.shape).copy()
    col = col * (0.90 + 0.22 * (verm - .5))[..., None]
    col = mixc(col, srgb('#6e675c'), back * 0.85)
    col = mixc(col, srgb('#d9d5cb'), belly * 0.8)
    col = mixc(col, srgb('#5a2c1c'), breast)
    col = mixc(col, srgb('#17100e'), stern)
    col = mixc(col, srgb('#e9e6de'), tailw * nstep(.55, .25, a) * 0.0 + tailw * np.clip(ax * 30, 0, 1) * 0.9)
    col = mixc(col, srgb('#f1efe8'), spec_edge)
    col = mixc(col, srgb('#1d3f96'), spec)
    green = srgb('#0e3a26') * (0.75 + 0.7 * np.clip(N[..., 2], 0, 1))[..., None]
    col = mixc(col, green, head)
    col = mixc(col, srgb('#f3f1ea'), ring * (1 - head))
    col = mixc(col, srgb('#c8a416'), bill)
    col = mixc(col, srgb('#1c1a14'), nail)
    wcol = mixc(np.broadcast_to(srgb('#d9d6ce'), P.shape).copy(), srgb('#6a6258'), top)
    wcol = mixc(wcol, srgb('#3c3832'), w_tip * top)
    wcol = mixc(wcol, srgb('#f1efe8'), w_bar * top)
    wcol = mixc(wcol, srgb('#1d3f96'), w_spec * top)
    col = mixc(col, wcol, wing)
    drake = finish(col, head)

    # ---- hen ----
    buff = srgb('#9a7a52')
    col = np.broadcast_to(buff, P.shape).copy()
    streak = np.clip((fbm3(P * np.array([1.0, 2.4, 1.0], dtype=np.float32), 240.0, 3, 11) - .47) * 5, 0, 1)
    col = mixc(col, srgb('#3d2a1a'), spine * streak * (1 - bill) * 0.85)
    col = mixc(col, srgb('#c4a777'), belly * 0.6)
    col = mixc(col, srgb('#c7ab80'), head * 0.75)
    crown = head * nstep(.205, .214, z)
    eyeline = np.zeros_like(a)
    for c in eye_c:
        d = np.abs(P[..., 2] - c[2])
        eyeline = np.maximum(eyeline, nstep(.004 * S, .0015 * S, d) * nstep(-.165, -.175, y) * nstep(-.226, -.214, y))
    col = mixc(col, srgb('#3a2818'), np.clip(crown + eyeline * head, 0, 1) * 0.9)
    col = mixc(col, srgb('#f1efe8'), spec_edge)
    col = mixc(col, srgb('#1d3f96'), spec)
    col = mixc(col, srgb('#b8641c'), bill)
    col = mixc(col, srgb('#3b2a1c'), bill * nstep(.45, .15, a) * nstep(-.262, -.240, y) * 0.8)
    col = mixc(col, srgb('#1c1a14'), nail)
    wcol = mixc(np.broadcast_to(srgb('#cdbb9c'), P.shape).copy(), srgb('#6b5236'), top)
    wcol = mixc(wcol, srgb('#3d2c1c'), w_tip * top)
    wcol = mixc(wcol, srgb('#f1efe8'), w_bar * top)
    wcol = mixc(wcol, srgb('#1d3f96'), w_spec * top)
    col = mixc(col, wcol, wing)
    hen = finish(col)
    return {'': drake, 'hen': hen}


# ----------------------------------------------------------------------------------------------
# clips
# ----------------------------------------------------------------------------------------------
CFG = dict(legs={}, groups={'neck': ['neck_1', 'neck_2']}, each={})
W2 = 2 * math.pi
FOLD = {'scale:wing_1_l': (.02, .02, .02), 'scale:wing_1_r': (.02, .02, .02)}


def base(**kw):
    p = {'hips': (0, 0, 0, 0, 0, 0)}
    p.update(FOLD)
    p.update(kw)
    return p


def clips():
    C = []

    def idle(u):
        bob = math.sin(W2 * u)
        look = math.sin(W2 * u + 0.6)
        wag = max(0.0, math.sin(W2 * 3 * u)) ** 8
        return base(hips=(0, 0, .003 * bob, 1.2 * math.sin(W2 * u + 1), 0, 1.5 * math.sin(W2 * u + 2)),
                    neck=(2 * bob, 10 * look, 0), head=(-2 * bob, 16 * look, 0), tail_1=(0, 14 * wag * math.sin(W2 * 12 * u), 0))
    C.append(('idle', idle, 4.0, True, None))

    def swim(u):
        k = math.sin(W2 * 2 * u)
        return base(hips=(0, 0, .002 * k, 1.0 * k, 2.2 * math.sin(W2 * u), 1.6 * math.sin(W2 * u + 1)),
                    neck=(-5 * k, -2.0 * math.sin(W2 * u), 0), head=(5 * k, 0, 0), tail_1=(0, 5 * math.sin(W2 * u + 2), 0))
    C.append(('swim', swim, 1.0, True, 0.4))

    def eat(u):
        # dabbling: the bill sweeps the surface, then the head goes under
        d = keyed(u, [(0, 0.0), (.14, 1.0), (.58, 1.0), (.74, 0.0), (1, 0.0)])
        sw = math.sin(W2 * 6 * u) * d
        return base(hips=(0, 0, -.004 * d, -16 * d, 0, 0), neck=(-78 * d, 7 * sw, 0), head=(-24 * d, 0, 0),
                    tail_1=(8 * d, 6 * sw, 0))
    C.append(('eat', eat, 3.2, True, None))

    def alert(u):
        k = keyed(u, [(0, 0.0), (.35, 1.06), (.5, 1.0), (1, 1.0)])
        sw = sstep(.5, .85, u)
        return base(hips=(0, 0, .002 * k, 2 * k, 0, 0), neck=(14 * k, 0, 0), head=(-10 * k, 22 * sw, 0))
    C.append(('alert', alert, 1.2, False, None))

    def fly(u):
        f = math.sin(W2 * u)
        f2 = math.sin(W2 * u - 0.9)
        return {'hips': (0, 0, .006 * f, 4 + 2 * f, 0, 0), 'neck': (-52, 0, 0), 'head': (44, 0, 0), 'tail_1': (-6, 0, 0),
                'wing_1_l': (0, 0, 6 + 34 * f), 'wing_1_r': (0, 0, -6 - 34 * f),
                'wing_2_l': (0, 0, 20 * f2), 'wing_2_r': (0, 0, -20 * f2)}
    C.append(('fly', fly, 0.2, True, 14.0))

    def death(u):
        k = keyed(u, [(0, 0.0), (.5, 1.0), (.62, .94), (.75, 1.0), (1, 1.0)])
        return base(hips=(.02 * S * k, 0, -.006 * k, -4 * k, 0, 78 * k), neck=(-46 * k, -24 * k, 0), head=(-18 * k, -20 * k, 0),
                    tail_1=(10 * k, 0, 0))
    C.append(('death', death, 1.2, False, None))
    return C


D = dict(
    name=NAME, species='Mallard (Anas platyrhynchos), adult drake; hen as a material variant', build_mesh=build_mesh, eye=EYE,
    paint=paint, bones=bones, skin=skin, cfg=CFG, clips=clips, head=(P3(0, -.20, .186), .08),
    loc_bones=('hips',), scale_bones=('wing_1_l', 'wing_1_r'), tex=1024, tex_out=512, sheen=0.3, sheen_tint=(0.9, 0.95, 1.0), ao_dist=0.08,
    nstrength=1.2,
    anim_shots=[('idle', 0.0, 60, 12), ('swim', 0.25, 60, 12), ('eat', 0.4, 70, 12), ('alert', 1.0, 60, 12), ('fly', 0.25, 50, 20),
                ('death', 1.0, 60, 24)],
    spec=dict(dimensions=dict(length=0.54, wingspan=1.0, waterline='z = 0'),
              notes=['z = 0 is the waterline: the game places the node at the water level',
                     'wings are spread only in "fly"; the other clips shrink them into the shoulders (bone scale)',
                     'material "duck_hen": female plumage, carried by a hidden triangle',
                     'death ends floating on the flank (held)']),
)

if __name__ == '__main__':
    build_animal(D)
