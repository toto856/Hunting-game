"""What's inside a submarine? A fictional 110 m attack submarine, cut along its starboard side (z > 1.2)."""
from common import *
import sound as sfx

SLUG = '03_submarine'
TITLE = "What's inside a submarine?"
DURATION = 24.0
T_OPEN, T_CLOSE = 3.0, 20.6
ZC = 1.2
XS, XB = -58.0, 54.0
R = 6.2
DECKS = (2.2, -0.9, -3.9)

def radius(x):
    if x > 42:
        u = (x - 42) / (XB - 42); return R * math.sqrt(max(1 - u ** 2.4, 0.0))
    if x < -30:
        u = (-30 - x) / (-30 - XS); return R * (1 - u) ** 0.85 + 0.6 * u
    return R

def build():
    rng = np.random.default_rng(5)
    G = {k: Builder() for k in ('fixed', 'interior', 'shellL', 'shellR', 'sea', 'prop')}
    F, I, S = G['fixed'], G['interior'], G['sea']
    lights = []
    hull = (0.11, 0.12, 0.13)
    xs = np.concatenate([np.linspace(XS, -30, 14), np.linspace(-30, 42, 30)[1:], np.linspace(42, XB, 14)[1:]])
    lathe(G, xs, radius, lambda x: 0.0, ZC, XS + 4, XB - 0.6,
          lambda c: (0.5, 0.12, 0.1) if c[1] < -4.6 else hull, mat=GLOSS, spec=0.3)
    # inner pressure-hull lining (visible inside the cut)
    def lin_col(c): return (0.62, 0.64, 0.62)
    G['lining'] = Builder()
    xs2 = np.linspace(-36, 46, 40)
    lathe({'fixed': G['lining'], 'shellL': Builder(), 'shellR': Builder()}, xs2, lambda x: min(radius(x), R) - 0.35, lambda x: 0.0,
          ZC, -1e9, 1e9, lin_col, mat=MATTE, spec=0.1, fixed='fixed')
    # cut rims
    for y in (math.sqrt(R ** 2 - ZC ** 2) - 0.2, -math.sqrt(R ** 2 - ZC ** 2) + 0.2):
        F.boxmm((-34, y - 0.2, ZC - 0.05), (44, y + 0.2, ZC + 0.04), (0.05, 0.05, 0.06))
    # sail and planes
    F.extrude([(22, -1.3), (8, -1.3), (6, 0), (8, 1.3), (22, 1.3), (24, 0)], 5.6, 13.5, hull, GLOSS, spec=0.3)
    for side in (-1, 1):
        F.box((16, 10.5, side * 3.6), (4.5, 0.35, 4.6), hull, GLOSS)
        F.box((-52, 0, side * 3.4), (4.0, 0.3, 4.4), hull, GLOSS)
    F.box((-52, 2.6, 0), (4.0, 4.6, 0.3), hull, GLOSS); F.box((-52, -2.6, 0), (4.0, 4.6, 0.3), hull, GLOSS)
    F.cyl((14, 15.5, 0), 0.18, 4, (0.2, 0.2, 0.22), seg=8); F.cyl((17, 15, 0), 0.25, 3, (0.2, 0.2, 0.22), seg=8)
    P = G['prop']
    P.cyl((0, 0, 0), 0.7, 2.0, (0.55, 0.45, 0.25), axis='x', seg=16, mat=METAL)
    for k in range(7):
        with P.xf(rot_x(k * 2 * np.pi / 7) @ rot_y(0.35)):
            P.box((0, 1.6, 0), (0.25, 2.6, 0.9), (0.62, 0.5, 0.28), METAL)
    # seabed + rocks
    S.boxmm((-2000, -71, -2000), (2000, -70, 2000), (0.42, 0.4, 0.32), SAND)
    for k in range(60):
        S.sphere((rng.uniform(-300, 300), -70, rng.uniform(-300, 80)), rng.uniform(2, 9), (0.3, 0.32, 0.3), seg=10, sy=0.5, mat=ROCK)
    # decks with finished edges
    for y in DECKS:
        w = math.sqrt((R - 0.35) ** 2 - y ** 2)
        F.boxmm((-34, y - 0.3, -w), (44, y, ZC), (0.5, 0.52, 0.52), METAL)
        slab_edge(F, -34, 44, y, ZC + 0.03, th=0.3, strip=(0.6, 0.85, 1.0))
    # bulkheads
    for x in (-30, -9, 9, 27, 34):
        F.boxmm((x - 0.15, -5.6, -5.4), (x + 0.15, 5.6, ZC - 0.02), (0.58, 0.6, 0.58), METAL)
    # ---- bow: sonar sphere + ballast
    I.sphere((47.0, 0, -1.0), 3.6, (0.25, 0.4, 0.35), seg=28, mat=METAL)
    for k in range(80):
        a = rng.uniform(0, 2 * np.pi); b = rng.uniform(-1.2, 1.2)
        I.box((47 + 3.62 * math.cos(b) * math.cos(a), 3.62 * math.sin(b), -1 + 3.62 * math.cos(b) * math.sin(a)), (0.25, 0.25, 0.25), (0.75, 0.7, 0.3), METAL)
    lights.append(((46, 1.5, 3), 8, (0.4, 0.8, 0.7)))
    # torpedo room (34..42) lower & middle decks
    for k in range(4):
        z = -3.2 + k * 1.1
        I.cyl((41, -2.4, z), 0.32, 6.0, (0.7, 0.7, 0.66), axis='x', seg=16, mat=METAL)
        I.cyl((44.0, -2.4, z), 0.36, 0.25, (0.3, 0.3, 0.32), axis='x', seg=16, mat=METAL)
    for k in range(3):
        for j in range(3):
            I.cyl((38.5, -3.2 + k * 0.7, -3.6 + j * 1.2), 0.27, 5.8, (0.45, 0.52, 0.4), axis='x', seg=14, mat=METAL)
            I.sphere((41.4, -3.2 + k * 0.7, -3.6 + j * 1.2), 0.27, (0.45, 0.52, 0.4), seg=10)
    person(I, 37, -3.9, 0.5, shirt=(0.15, 0.2, 0.35), rot=0.4)
    I.boxmm((34.3, -0.9, -4.5), (42, -0.6, -2.5), (0.4, 0.42, 0.4), METAL)
    for k in range(4):
        bunks(I, 35.5 + k * 1.9, -0.9, -3.6, rot=0, levels=2)
    lights += [((38, -2.0, 0.5), 7, (0.6, 0.7, 0.75)), ((38, 1.0, 0.5), 6, (0.75, 0.75, 0.7))]
    # crew bunks (27..34) all decks
    for y in DECKS[:2]:
        for k in range(3):
            bunks(I, 28.3 + k * 2.15, y, -3.5, levels=3, sheet=(0.25, 0.4, 0.75))
        lights.append(((30.5, y + 1.8, 0.5), 7, (1.1, 0.95, 0.75)))
        for k in range(3):
            I.cyl((28.3 + k * 2.15, y + 2.6, -2.6), 0.12, 0.1, (1, 0.9, 0.7), em=4, seg=8)
    person(I, 31.5, -0.9, 0.2, shirt=(0.2, 0.25, 0.4), rot=1.2)
    # control room (9..27) upper deck
    y = DECKS[0]
    for k in range(5):
        console(I, 11.5 + k * 3.0, y, -3.6, w=2.2, scr=[(0.2, 0.6, 0.8), (0.2, 0.75, 0.35), (0.9, 0.55, 0.15)][k % 3])
        person(I, 11.5 + k * 3.0, y, -2.4, shirt=(0.18, 0.22, 0.35), sit=True, rot=np.pi)
    I.cyl((17, y + 1.5, -0.4), 0.22, 3.0, (0.3, 0.3, 0.32), mat=METAL, seg=12)
    I.cyl((19.5, y + 1.5, -0.6), 0.18, 3.0, (0.3, 0.3, 0.32), mat=METAL, seg=12)
    I.boxmm((16.6, y + 1.2, -0.25), (17.4, y + 1.5, 0.45), (0.25, 0.25, 0.27), METAL)
    person(I, 17.0, y, 0.6, shirt=(0.9, 0.9, 0.92), rot=np.pi)
    I.boxmm((22.5, y, -1.5), (25.5, y + 0.95, 0.0), (0.3, 0.32, 0.35), METAL)  # plot table
    I.boxmm((22.6, y + 0.95, -1.4), (25.4, y + 0.98, -0.1), (0.2, 0.5, 0.65), SCREEN, em=1.5)
    for (px, pz) in ((22.8, 0.5), (25.0, 0.6)):
        person(I, px, y, pz, shirt=(0.18, 0.22, 0.35), rot=np.pi)
    for k in range(6):
        I.box((10.5 + k * 2.8, y + 2.55, -1.5), (1.6, 0.05, 0.3), (0.9, 0.25, 0.2), EMIT, em=2.5)
    lights += [((14, y + 2.2, 0.5), 8, (0.9, 0.45, 0.35)), ((22, y + 2.2, 0.5), 8, (0.9, 0.45, 0.35))]
    # mess deck (9..27) middle deck
    y = DECKS[1]
    for k in range(5):
        table_chairs(I, 11.5 + k * 3.0, y, -2.4, n=4, r=0.5, round_=False, top=(0.7, 0.7, 0.68))
        for j in range(2):
            if rng.random() < 0.8:
                person(I, 11.0 + k * 3.0 + j, y, -1.4, shirt=tuple(rng.uniform(0.1, 0.5, 3)), sit=True, rot=np.pi)
    I.boxmm((24, y, -4.2), (26.8, y + 1.0, -2.6), (0.75, 0.76, 0.78), METAL)  # galley line
    I.boxmm((24, y + 1.6, -4.2), (26.8, y + 2.4, -3.4), (0.7, 0.72, 0.74), METAL)
    person(I, 25.2, y, -1.9, shirt=(0.95, 0.95, 0.95), rot=0.3)
    lights += [((14, y + 2.2, 0.5), 8, (1.0, 0.86, 0.68)), ((22, y + 2.2, 0.5), 8, (1.0, 0.86, 0.68))]
    # storage lower deck 9..27
    y = DECKS[2]
    for k in range(10):
        I.boxmm((10 + k * 1.7, y, -3.2), (11.4 + k * 1.7, y + 1.2, -1.6), (0.55, 0.45, 0.3) if k % 2 else (0.4, 0.45, 0.38))
    for k in range(4):
        I.cyl((12 + k * 4, y + 0.9, 0.0), 0.8, 1.8, (0.3, 0.5, 0.65), mat=METAL, seg=16)
    lights.append(((18, y + 1.8, 0.5), 9, (0.6, 0.7, 0.8)))
    # reactor compartment (-9..9), full height
    I.cyl((0, -0.5, -1.6), 2.6, 8.5, (0.75, 0.75, 0.72), mat=METAL, seg=32)
    I.cyl((0, 3.9, -1.6), 2.0, 0.6, (0.6, 0.6, 0.58), mat=METAL, seg=32)
    I.cyl((0, -0.5, -1.6), 2.65, 0.4, (0.95, 0.75, 0.1), mat=METAL, seg=32)
    I.cyl((0, 2.5, -1.6), 2.65, 0.4, (0.95, 0.75, 0.1), mat=METAL, seg=32)
    for side in (-1, 1):
        I.cyl((side * 5.4, -0.5, -2.2), 1.1, 6.5, (0.7, 0.7, 0.68), mat=METAL, seg=20)
        pipe_run(I, (side * 2.4, 1.5, -1.2), (side * 4.6, 1.5, -1.2), 0.35, (0.8, 0.8, 0.78))
    G['glow'] = Builder()
    G['glow'].cyl((0, -0.5, -1.6), 1.2, 6.0, (0.2, 0.55, 1.0), em=3.5, seg=24, caps=False)
    for x in (-8.6, 8.6):
        I.boxmm((x - 0.1, -5, -5), (x + 0.1, 5, ZC - 0.05), (0.9, 0.85, 0.2))
    I.boxmm((-9, 2.2, 0.0), (9, 2.25, ZC), (0.3, 0.3, 0.32), METAL)  # catwalk
    lights += [((0, 2.6, 2), 10, (0.4, 0.7, 1.0)), ((0, -3, 2), 10, (0.35, 0.6, 0.9))]
    # engine room (-30..-9)
    for k, x in enumerate((-15, -24)):
        I.cyl((x, -2.4, -2.0), 1.8, 6.0, (0.45, 0.55, 0.45), axis='x', mat=METAL, seg=24)
        I.cyl((x, 0.0, -2.0), 1.0, 5.0, (0.7, 0.7, 0.72), axis='x', mat=METAL, seg=20)
        I.boxmm((x - 2, -0.9, -4.6), (x + 2, 0.9, -3.2), (0.35, 0.4, 0.45), METAL)
    pipe_run(I, (-30, -3.0, -0.2), (-9, -3.0, -0.2), 0.3, (0.75, 0.25, 0.15))
    pipe_run(I, (-30, 1.8, -1.0), (-9, 1.8, -1.0), 0.25, (0.2, 0.45, 0.7))
    pipe_run(I, (-30, 4.0, -2.0), (-9, 4.0, -2.0), 0.35, (0.75, 0.75, 0.72))
    I.cyl((-38, -0.2, 0), 0.55, 16, (0.6, 0.6, 0.62), axis='x', mat=METAL, seg=16)  # shaft
    for k in range(4):
        console(I, -27 + k * 4.5, DECKS[0], -3.6, w=2.0, scr=(0.25, 0.8, 0.4))
    person(I, -20, DECKS[0], -2.2, shirt=(0.3, 0.3, 0.35), rot=np.pi)
    person(I, -16, -3.9, 0.3, shirt=(0.3, 0.3, 0.35), rot=0.9)
    lights += [((-14, 0.5, 1.0), 10, (0.85, 0.85, 0.75)), ((-25, 0.5, 1.0), 10, (0.85, 0.85, 0.75))]
    # aft ballast / bow ballast tanks shown as water
    for (x0, x1) in ((-35, -30.3), (42, 43.6)):
        I.boxmm((x0, -5.0, -4.0), (x1, -2.0, ZC - 0.05), (0.05, 0.3, 0.4), WATER)
    # fish
    G['fish'] = Builder()
    for k in range(140):
        c = v3(rng.uniform(-60, 60), rng.uniform(-30, 25), rng.uniform(12, 50))
        G['fish'].box(tuple(c), (0.5, 0.18, 0.06), (0.7, 0.75, 0.8), METAL)
    return G, lights

UPX = (1, 0.25, 0)
camera = CamPath([
    (0.0, (-80, 32, 70), (0, 0, 0), 40, UPX),
    (3.0, (-45, 30, 66), (2, -1, 0), 42, UPX),
    (5.8, (-4, 40, 58), (4, -1, 0), 50, (1, 0, 0)),
    (7.4, (2, 38, 57), (6, -1, 0), 50, (1, 0, 0)),
    (9.0, (41, 2.0, 15), (45, 0, -1.0), 62),
    (10.6, (37, -0.5, 14), (38.5, -1.8, -2.0), 62),
    (12.2, (30.5, 1.6, 12.5), (30.5, 0.5, -2.5), 62),
    (13.8, (18, 4.8, 13.5), (17.5, 3.5, -2.0), 62),
    (15.4, (18.5, 1.4, 13), (18.0, 0.2, -2.0), 62),
    (17.0, (1, 1.5, 17), (0, 0.0, -1.6), 64),
    (18.6, (-18, 1.5, 16), (-19, -0.5, -1.5), 64),
    (20.6, (-6, 44, 60), (4, -1, 0), 48, (1, 0, 0)),
    (24.0, (70, 26, 80), (-4, 0, 0), 40, (1, 0.25, 0)),
])

def env(t):
    return dict(sky=3, sun=(0.15, 0.95, 0.25), sunCol=(1.2, 1.7, 1.8), zenith=(0.08, 0.38, 0.5), horizon=(0.03, 0.2, 0.28),
                fogCol=(0.03, 0.2, 0.27), fogDen=0.0065, ambient=0.9, shadow_center=(0, 0, 0), shadow_radius=60,
                exposure=1.05, sat=1.05, far=1500, near=0.1)

def xforms(t):
    L, Rr, o = shell_halves(t, T_OPEN, T_CLOSE, XS + 4, XB - 0.6, pull=3.0)
    return {'shellL': L, 'shellR': Rr,
            'prop': (translate(-55.5, 0, 0) @ rot_x(t * 2.2), *NOCLIP),
            'fish': (translate(-t * 1.2, math.sin(t * 0.7) * 0.5, 0), *NOCLIP),
            'glow': (translate(0, 0, 0), *NOCLIP)}

def lights(t, L):
    return L

captions = [
    (0.2, 2.9, "What's inside\\Na submarine?"),
    (3.1, 7.8, "A 110-metre steel tube,\\Nhundreds of metres below the surface.", "Attack submarine"),
    (8.0, 9.8, "In the nose: a giant sonar sphere\\Nthat hears ships from miles away.", "Sonar"),
    (9.8, 11.4, "Torpedoes wait on racks,\\Nready to slide into the tubes.", "Torpedo room"),
    (11.4, 13.0, "Bunks stacked three high —\\Nsome sailors share them in shifts.", "Crew quarters"),
    (13.0, 14.6, "The control room steers and dives\\Nwithout a single window.", "Control room"),
    (14.6, 16.2, "Below it, the mess feeds\\N130 crew, four meals a day.", "Mess deck"),
    (16.2, 17.8, "A nuclear reactor makes power,\\Nair and fresh water for months.", "Reactor"),
    (17.8, 20.2, "Steam turbines turn one huge\\Npropeller at the stern.", "Engine room"),
    (20.6, 23.8, "Then it disappears again…\\Nfor up to 90 days."),
]

def sound(sr):
    m = sfx.Mix(DURATION, sr, seed=13)
    m.underwater(1.0)
    m.pad(73.4, 1.0, chord=(1, 1.19, 1.5, 1.78))
    m.mech(T_OPEN, T_OPEN + 2.6, 0.9, f=50); m.mech(T_CLOSE, T_CLOSE + 2.4, 0.8, f=50)
    for tc in (9.0, 10.6, 12.2, 13.8, 15.4, 17.0, 18.6, 20.6):
        m.whoosh(tc - 0.5, 1.1, 0.3)
    for k in range(5):  # sonar pings
        tc = 1.0 + k * 4.6
        e = np.exp(-np.maximum(m.t - tc, 0) * 2.5) * (m.t >= tc)
        m.add(np.sin(2 * np.pi * 1350 * m.t) * e * 0.25, 1.0, 0.2)
    m.tone(13.0, 14.8, 'beep', 0.7); m.tone(14.6, 16.2, 'murmur', 0.6); m.tone(16.2, 17.9, 'hum', 0.8)
    m.tone(17.8, 20.4, 'machine', 0.8)
    return m.out()
