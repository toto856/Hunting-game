"""What's inside an airliner? A fictional long-haul twinjet, ~62 m, cut along its right side (z > 0.6)."""
from common import *
import sound as sfx

SLUG = '02_airliner'
TITLE = "What's inside an airliner?"
DURATION = 24.0
T_OPEN, T_CLOSE = 3.0, 20.6
ZC = 0.6          # cut plane
XT, XN = -31.0, 31.5
R = 3.0
FLOOR = -0.9      # main deck
CARGO = -2.45     # cargo floor
WARM = (1.0, 0.88, 0.72)

def radius(x):
    if x > 24:   # nose
        u = (x - 24) / (XN - 24); return R * math.sqrt(max(1 - u ** 2.2, 0)) * (1 - 0.08 * u)
    if x < -18:  # tail cone
        u = (-18 - x) / (-18 - XT); return R * (1 - u) + 0.45 * u
    return R

def yoff(x):
    if x > 24: return -0.35 * ((x - 24) / (XN - 24)) ** 2
    if x < -18: return 1.9 * ((-18 - x) / (-18 - XT)) ** 1.5
    return 0.0

def fuselage(G):
    xs = np.concatenate([np.linspace(XT, -18, 12), np.linspace(-18, 24, 22)[1:], np.linspace(24, XN, 16)[1:]])
    seg = 48
    ang = np.linspace(0, 2 * np.pi, seg + 1)
    T, N, C = [], [], []
    for i in range(len(xs) - 1):
        for j in range(seg):
            pts, nrm = [], []
            for (xi, aj) in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                x = xs[xi]; r = radius(x); a = ang[aj]
                pts.append((x, yoff(x) + r * math.cos(a), r * math.sin(a)))
                nrm.append((0.0, math.cos(a), math.sin(a)))
            a0, b0, c0, d0 = pts; na, nb, nc, nd = nrm
            T += [[a0, c0, b0], [a0, d0, c0]]; N += [[na, nc, nb], [na, nd, nc]]
    T = np.array(T); N = np.array(N)
    cen = T.mean(axis=1)
    # livery: white top, blue cheatline, grey belly
    rel = cen[:, 1] - np.array([yoff(x) for x in cen[:, 0]])
    col = np.where(rel[:, None] > -0.6, np.array([0.95, 0.96, 0.97]), np.array([0.72, 0.75, 0.8]))
    col[(rel > -0.9) & (rel < -0.55)] = (0.08, 0.2, 0.5)
    shell = (cen[:, 2] > ZC + 0.02) & (cen[:, 0] > XT + 1.5) & (cen[:, 0] < XN - 0.5)
    for name, m in (('fixed', ~shell), ('shellL', shell & (cen[:, 0] < 0)), ('shellR', shell & (cen[:, 0] >= 0))):
        cc = np.repeat(col[m][:, None, :], 3, axis=1).reshape(-1, 3)
        G[name]._emit(T[m].reshape(-1, 3), N[m].reshape(-1, 3), cc, GLOSS, 0.6, 0.0)
    # window rows on both sides
    for x in np.arange(-17, 23, 0.55):
        for side in (-1, 1):
            z = side * math.sqrt(R ** 2 - 0.9 ** 2) * 1.004
            B = G['fixed'] if side < 0 else (G['shellL'] if x < 0 else G['shellR'])
            with B.xf(translate(x, 0.9, z) @ rot_x(side * -0.31)):
                B.box((0, 0, 0), (0.24, 0.36, 0.04), (0.05, 0.07, 0.1), GLASS)
    for side in (-1, 1):  # cockpit windows
        B = G['fixed'] if side < 0 else G['shellR']
        for k in range(3):
            x = 27.6 + k * 0.6
            r = radius(x)
            with B.xf(translate(x, yoff(x) + r * 0.45, side * r * 0.86) @ rot_x(side * -0.5)):
                B.box((0, 0, 0), (0.5, 0.45, 0.05), (0.04, 0.05, 0.08), GLASS)

def build():
    rng = np.random.default_rng(3)
    G = {k: Builder() for k in ('fixed', 'interior', 'shellL', 'shellR', 'sky')}
    F, I = G['fixed'], G['interior']
    lights = []
    fuselage(G)
    # cloud sea far below
    G['sky'].boxmm((-12000, -1200, -12000), (12000, -1199, 12000), (1, 1, 1), CLOUD)
    # wings
    for side in (-1, 1):
        poly = [(7, 2.2 * side), (-5, 2.2 * side), (-17, 30 * side), (-13, 30 * side)]
        if side < 0: poly = poly[::-1]
        with F.xf(translate(0, -1.9, 0) @ rot_x(side * -0.08)):
            F.extrude(poly, -0.3, 0.3, (0.88, 0.9, 0.92), GLOSS, spec=0.5)
            F.box((-15.5, 0.9, 30 * side), (3.2, 1.6, 0.15), (0.08, 0.2, 0.5), GLOSS)  # winglet
            F.cyl((-0.5, -1.6, 10.5 * side), 1.55, 6.0, (0.9, 0.9, 0.92), axis='x', seg=28, mat=GLOSS, spec=0.6, r2=1.35)
            F.cyl((2.55, -1.6, 10.5 * side), 1.4, 0.1, (0.07, 0.07, 0.08), axis='x', seg=28, mat=METAL)
            F.cyl((2.6, -1.6, 10.5 * side), 0.35, 0.3, (0.5, 0.5, 0.52), axis='x', seg=16, mat=METAL)
            F.box((0.5, -0.6, 10.5 * side), (3.5, 0.8, 0.3), (0.85, 0.86, 0.88))
    # tail
    with F.xf(translate(0, 0, 0)):
        F.tris([[(-22, 2.2, 0), (-31.5, 2.6, 0), (-31, 12, 0)], [(-22, 2.2, 0), (-31, 12, 0), (-27.5, 12, 0)]], (0.08, 0.2, 0.5), GLOSS, 0.5)
        F.tris([[(-22, 2.2, 0), (-31, 12, 0), (-31.5, 2.6, 0)], [(-22, 2.2, 0), (-27.5, 12, 0), (-31, 12, 0)]], (0.08, 0.2, 0.5), GLOSS, 0.5)
        for side in (-1, 1):
            poly = [(-24, 0.4 * side), (-29.5, 0.4 * side), (-32, 9 * side), (-29.5, 9 * side)]
            if side < 0: poly = poly[::-1]
            F.extrude(poly, 0.85, 1.05, (0.88, 0.9, 0.92), GLOSS)
    # cut-edge rims along the section
    for y in (math.sqrt(R ** 2 - ZC ** 2), -math.sqrt(R ** 2 - ZC ** 2)):
        F.boxmm((-18, y - 0.06, ZC - 0.05), (24, y + 0.06, ZC + 0.02), (0.06, 0.06, 0.07))
    # ---- decks
    zmin = -2.75
    for y, x0, x1 in ((FLOOR, -21, 29.5), (CARGO, -16, 22.5)):
        w = math.sqrt(R ** 2 - y ** 2)
        F.boxmm((x0, y - 0.25, -w + 0.05), (x1, y, ZC), (0.6, 0.6, 0.62), CONCRETE)
        slab_edge(F, x0, x1, y, ZC + 0.03, th=0.25)
    # ceiling and bins
    F.boxmm((-20, 2.15, -1.9), (25, 2.22, ZC), (0.92, 0.92, 0.9))
    F.boxmm((-20, 2.1, -0.2), (25, 2.14, 0.2), (1, 0.95, 0.85), EMIT, em=2.4)
    F.boxmm((-18, 1.45, -2.65), (23, 2.15, -1.9), (0.9, 0.9, 0.88), GLOSS)
    F.boxmm((-18, 1.42, -1.95), (23, 1.47, -1.85), (0.6, 0.62, 0.65))
    I.boxmm((-21, FLOOR, -2.8), (29, FLOOR + 0.02, ZC), (0.28, 0.32, 0.45), FABRIC)  # carpet
    # cockpit
    cx = 27.2
    for z in (-1.15, 0.0):
        with I.xf(translate(cx, FLOOR, z)):
            I.box((0, 0.35, 0), (0.6, 0.12, 0.55), (0.15, 0.15, 0.17), FABRIC)
            I.box((-0.28, 0.8, 0), (0.12, 0.9, 0.55), (0.15, 0.15, 0.17), FABRIC)
            person(I, 0.05, 0, 0, shirt=(0.95, 0.95, 0.97), sit=True, rot=-np.pi / 2)
    I.boxmm((28.3, FLOOR + 0.6, -1.9), (29.0, FLOOR + 1.25, ZC), (0.12, 0.12, 0.14), METAL)
    for k, z in enumerate(np.linspace(-1.6, 0.3, 5)):
        I.box((28.28, FLOOR + 1.0, z), (0.03, 0.28, 0.32), (0.2, 0.55, 0.75) if k % 2 else (0.25, 0.6, 0.3), SCREEN, em=1.8)
    I.boxmm((27.5, FLOOR + 0.6, -0.75), (28.3, FLOOR + 0.85, -0.45), (0.15, 0.15, 0.17), METAL)
    I.boxmm((25.5, FLOOR, -2.6), (25.6, 2.1, ZC), (0.8, 0.8, 0.78))  # cockpit door wall
    lights.append(((27.6, 0.8, 0.3), 3.5, (0.4, 0.5, 0.6)))
    # forward galley
    I.boxmm((23.0, FLOOR, -2.4), (25.4, FLOOR + 1.0, -1.4), (0.75, 0.76, 0.78), METAL)
    I.boxmm((23.0, FLOOR + 1.0, -2.3), (25.4, FLOOR + 2.0, -1.8), (0.7, 0.72, 0.74), METAL)
    person(I, 24.0, FLOOR, -0.6, shirt=(0.08, 0.2, 0.5), rot=0.5)
    # first class suites
    for k in range(3):
        x = 21 - k * 2.6
        with I.xf(translate(x, FLOOR, -1.4)):
            I.boxmm((-1.2, 0, -1.2), (1.2, 1.15, -1.1), (0.45, 0.32, 0.22), WOOD)
            I.boxmm((-1.2, 0, -1.1), (-1.1, 1.15, 1.0), (0.45, 0.32, 0.22), WOOD)
            I.boxmm((-1.1, 0, 0.9), (0.4, 1.15, 1.0), (0.45, 0.32, 0.22), WOOD)
            I.boxmm((-0.9, 0.3, -0.9), (0.9, 0.5, -0.2), (0.88, 0.86, 0.82), FABRIC)  # lie-flat seat
            I.boxmm((0.4, 0.3, -0.9), (0.95, 1.0, -0.2), (0.88, 0.86, 0.82), FABRIC)
            I.box((-1.05, 0.85, -0.55), (0.04, 0.4, 0.6), (0.1, 0.3, 0.5), SCREEN, em=1.5)
            I.box((0.7, 0.55, 0.4), (0.6, 0.05, 0.6), (0.3, 0.2, 0.14), WOOD)
            person(I, 0.0, 0.25, -0.55, shirt=tuple(rng.uniform(0.2, 0.9, 3)), sit=True, rot=-np.pi / 2)
            I.cyl((0.7, 0.85, 0.55), 0.08, 0.3, (1, 0.85, 0.6), em=3, seg=8)
        lights.append(((x, 1.2, -0.5), 3.5, WARM))
    # business + economy rows
    def seat(x, z, col, w=0.5, body=True):
        I.boxmm((x - 0.25, FLOOR + 0.35, z - w / 2), (x + 0.25, FLOOR + 0.5, z + w / 2), col, FABRIC)
        I.boxmm((x - 0.35, FLOOR + 0.35, z - w / 2), (x - 0.25, FLOOR + 1.2, z + w / 2), col, FABRIC)
        I.boxmm((x - 0.02, FLOOR, z - 0.03), (x + 0.02, FLOOR + 0.35, z + 0.03), (0.3, 0.3, 0.3))
        I.box((x - 0.36, FLOOR + 0.95, z), (0.02, 0.15, 0.22), (0.15, 0.3, 0.45), SCREEN, em=1.0)
        if body and rng.random() < 0.82:
            person(I, x + 0.05, FLOOR + 0.12, z, shirt=tuple(rng.uniform(0.1, 0.95, 3)), sit=True, rot=-np.pi / 2)
    for k in range(5):
        x = 13.5 - k * 1.5
        for z in (-2.05, -1.25):
            seat(x, z, (0.25, 0.3, 0.42), w=0.7)
    I.boxmm((5.4, FLOOR, -2.6), (5.5, 1.4, -0.4), (0.85, 0.85, 0.83))
    for k in range(27):
        x = 4.6 - k * 0.82
        for z in (-2.25, -1.7, -1.15):
            seat(x, z, (0.12, 0.25, 0.5))
        if k % 6 == 0:
            lights.append(((x, 1.4, -0.5), 4.5, WARM))
        if k == 8:
            person(I, x - 0.4, FLOOR, -0.25, shirt=(0.08, 0.2, 0.5), rot=-0.3)
            I.boxmm((x - 0.2, FLOOR, -0.05), (x + 0.4, FLOOR + 1.0, 0.4), (0.7, 0.72, 0.75), METAL)  # trolley
    # rear galley + lavatory
    I.boxmm((-21, FLOOR, -2.4), (-19, FLOOR + 1.0, -1.2), (0.75, 0.76, 0.78), METAL)
    I.boxmm((-21, FLOOR + 1.3, -2.3), (-19, FLOOR + 2.0, -1.6), (0.7, 0.72, 0.74), METAL)
    I.boxmm((-18.9, FLOOR, -2.4), (-18.8, 2.1, -0.3), (0.85, 0.85, 0.83))
    lights.append(((-20, 1.2, -0.5), 3.5, WARM))
    # ---- lower deck
    # avionics bay
    for k in range(4):
        x = 24.5 - k * 0.7
        I.boxmm((x - 0.3, -2.4, -2.0), (x + 0.3, -1.25, -1.2), (0.2, 0.2, 0.22), METAL)
        for j in range(5):
            I.box((x + 0.31, -2.2 + j * 0.2, -1.6), (0.02, 0.03, 0.3), (0.2, 1.0, 0.3) if (j + k) % 3 else (1, 0.3, 0.1), EMIT, em=3)
    lights.append(((23.5, -1.6, 0.0), 3.0, (0.4, 0.6, 0.5)))
    # forward cargo: containers
    cols = [(0.7, 0.72, 0.74), (0.55, 0.6, 0.65), (0.75, 0.55, 0.3)]
    for k in range(8):
        x = 20.8 - k * 1.65
        I.boxmm((x - 0.75, CARGO, -1.55), (x + 0.75, CARGO + 1.6, 0.45), cols[k % 3], METAL)
        I.boxmm((x - 0.76, CARGO + 0.1, 0.44), (x + 0.76, CARGO + 1.5, 0.47), (0.2, 0.2, 0.22))
    for k in range(3):
        lights.append(((20 - k * 5, -1.3, 0.3), 3.5, (0.7, 0.72, 0.75)))
    # center wing box: fuel tank + main gear
    I.boxmm((-5, -2.75, -2.0), (6.5, -1.2, 0.5), (0.35, 0.42, 0.5), METAL)
    for x in np.linspace(-4.5, 6, 8):
        I.box((x, -1.95, 0.52), (0.08, 1.5, 0.04), (0.2, 0.25, 0.3))
    G['fuel'] = Builder()
    G['fuel'].boxmm((-4.8, -2.7, -1.9), (6.3, -2.0, 0.53), (0.85, 0.6, 0.15), GLOSS, em=0.3)
    for side in (-1, 1):
        for dx in (-7.4, -6.2):
            F.cyl((dx, -2.9, 0.35 * side - 0.05), 0.55, 0.4, (0.05, 0.05, 0.05), axis='z', seg=16)
        F.boxmm((-7.0, -2.9, -0.1 + 0.3 * side), (-6.6, -1.2, 0.1 + 0.3 * side), (0.7, 0.7, 0.72), METAL)
    # aft cargo: bulk luggage
    for k in range(90):
        x = rng.uniform(-15.5, -8.5); z = rng.uniform(-1.5, 0.3)
        hh = rng.uniform(0.25, 0.6)
        lay = int(rng.integers(0, 3))
        I.box((x, CARGO + 0.15 + lay * 0.4 + hh / 2 * 0.3, z), (rng.uniform(0.35, 0.75), hh * 0.6, rng.uniform(0.35, 0.5)),
              tuple(rng.uniform(0.1, 0.9, 3)), GLOSS)
    I.boxmm((-16, CARGO, -1.6), (-8, CARGO + 0.05, 0.5), (0.3, 0.3, 0.3), METAL)
    lights += [((-12, -1.3, 0.3), 4.5, (0.75, 0.72, 0.65))]
    # APU in the tail
    I.cyl((-28.3, 1.75, -0.1), 0.42, 1.6, (0.62, 0.6, 0.58), axis='x', seg=20, mat=METAL)
    I.cyl((-27.4, 1.75, -0.1), 0.48, 0.2, (0.35, 0.35, 0.37), axis='x', seg=20, mat=METAL)
    I.boxmm((-27.2, 1.15, -0.5), (-25.8, 1.4, 0.4), (0.3, 0.3, 0.32), METAL)
    pipe_run(I, (-29.1, 1.75, -0.1), (-31.2, 1.75, -0.1), 0.18, (0.3, 0.3, 0.3))
    I.boxmm((-26, 1.1, -0.9), (-22, 1.15, 0.55), (0.5, 0.5, 0.52), METAL)
    lights.append(((-27.5, 2.6, 0.6), 4, (0.9, 0.7, 0.5)))
    return G, lights

UPX = (1, 0.15, 0)
camera = CamPath([
    (0.0, (-75, 40, 62), (6, -2, 0), 38, UPX),
    (3.0, (-42, 50, 52), (3, -1, 0), 40, UPX),
    (5.8, (-6, 42, 34), (3, -1, -0.5), 50, (1, 0, 0)),
    (7.2, (-2, 40, 33), (5, -1, -0.5), 50, (1, 0, 0)),
    (8.6, (23.3, 1.0, 5.5), (28.3, 0.2, -0.6), 64),
    (10.0, (18.5, 1.1, 6.0), (19.3, 0.0, -1.4), 62),
    (11.6, (2.5, 1.9, 6.4), (-4.5, -0.1, -1.6), 62),
    (13.4, (16.5, -0.3, 8.6), (15.5, -1.4, -0.5), 60),
    (15.4, (-10.5, -0.5, 8.5), (-12.5, -1.7, -0.5), 60),
    (17.6, (-24.0, 4.6, 5.2), (-28.0, 1.8, -0.1), 56),
    (20.2, (-6, 62, 44), (0, -1, -0.5), 42, (1, 0, 0)),
    (24.0, (50, 38, 70), (-4, -2, 0), 38, (1, 0.15, 0)),
])

def env(t):
    return dict(sky=0, sun=(0.25, 0.75, 0.6), sunCol=(2.7, 2.55, 2.35), zenith=(0.05, 0.17, 0.52), horizon=(0.5, 0.65, 0.85),
                fogCol=(0.45, 0.58, 0.78), fogDen=0.00008, ambient=0.5, shadow_center=(0, 0, 0), shadow_radius=36,
                exposure=0.88, sat=1.15, far=20000, scroll=(-220.0, 0.0), near=0.1)

def xforms(t):
    L, Rr, o = shell_halves(t, T_OPEN, T_CLOSE, XT + 1.5, XN, pull=2.2)
    pulse = 0.5 + 0.5 * math.sin(t * 4)
    return {'shellL': L, 'shellR': Rr, 'sky': (translate(0, 0, 0), *NOCLIP),
            'fuel': (translate(0, 0, 0), *NOCLIP)}

def lights(t, L):
    return L

captions = [
    (0.2, 2.9, "What's inside\\Nan airliner?"),
    (3.1, 7.6, "Strip away the aluminium skin\\Nof a 62-metre long-haul jet…", "Long-haul twinjet"),
    (7.8, 9.3, "Two pilots, wall-to-wall screens —\\Nand an autopilot that flies most of the trip.", "Flight deck"),
    (9.3, 10.8, "First class: lie-flat suites\\Nwith their own doors.", "First class"),
    (10.8, 12.4, "Behind them, row after row:\\Nup to 300 passengers in economy.", "Economy"),
    (12.4, 14.4, "Right under your feet:\\Ncontainers full of cargo and mail.", "Forward cargo hold"),
    (14.4, 16.6, "Your suitcase rides back here,\\Nloaded by hand in the bulk hold.", "Bulk cargo"),
    (16.6, 19.2, "In the tail: a small jet engine\\Nthat powers the plane on the ground.", "APU"),
    (19.6, 23.8, "All of it, sealed up again…\\Ncruising at 900 km/h."),
]

def sound(sr):
    m = sfx.Mix(DURATION, sr, seed=12)
    m.wind(1.0, 900); m.cabin(0.6)
    m.pad(110.0, 0.9, chord=(1, 1.26, 1.5, 2))
    m.mech(T_OPEN, T_OPEN + 2.6, 0.8); m.mech(T_CLOSE, T_CLOSE + 2.4, 0.7)
    for tc in (8.6, 10.0, 11.6, 13.4, 15.4, 17.6, 20.2):
        m.whoosh(tc - 0.5, 1.1, 0.35)
    m.tone(8.0, 9.5, 'beep', 0.6); m.tone(10.6, 12.5, 'murmur', 0.6); m.tone(12.4, 17.2, 'machine', 0.35)
    m.tone(17.2, 19.4, 'machine', 0.6)
    return m.out()
