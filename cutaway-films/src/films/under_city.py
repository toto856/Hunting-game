"""What's under a city street? A fictional street; the ground on the camera side opens down to 36 m."""
from common import *
import sound as sfx

SLUG = '09_under_the_street'
TITLE = "What's under a city street?"
DURATION = 24.0
T_OPEN, T_CLOSE = 3.0, 20.6
XL = 60.0
ZS = 6.0  # section plane
SOIL = (0.46, 0.34, 0.23)
SOIL2 = (0.4, 0.3, 0.22)
CLAY = (0.55, 0.42, 0.3)
WARM = (1.0, 0.86, 0.68)

def soil(B, y0, y1, x0=-XL, x1=XL, col=SOIL, z0=-16):
    B.boxmm((x0, y0, z0), (x1, y1, ZS), col, SAND)

def build():
    rng = np.random.default_rng(61)
    G = {k: Builder() for k in ('fixed', 'interior', 'shellL', 'shellR', 'site', 'train', 'cars', 'tunnels')}
    F, I, S, TN = G['fixed'], G['interior'], G['site'], G['tunnels']
    lights = []
    # ---- street level
    S.boxmm((-XL, -0.3, -4), (XL, 0.0, ZS), (0.22, 0.22, 0.24), CONCRETE)  # road (far half)
    S.boxmm((-XL, -0.3, -10), (XL, 0.15, -4), (0.6, 0.6, 0.58), TILE)        # far sidewalk
    for k in range(12):
        S.box((-XL + 5 + k * 10, 0.01, 1.0), (4, 0.02, 0.2), (0.95, 0.95, 0.9))
    for k in range(8):
        tree(S, -52 + k * 15, 0.15, -7, h=7)
        S.cyl((-45 + k * 15, 3.0, -5), 0.08, 6, (0.25, 0.25, 0.27), seg=6)
        S.box((-45 + k * 15, 6.0, -4.3), (0.3, 0.15, 1.5), (0.3, 0.3, 0.32))
    # far-side buildings (shopfronts + facades)
    x = -XL - 30
    while x < XL + 30:
        w = rng.uniform(12, 22); h = rng.uniform(18, 60)
        col = [(0.72, 0.62, 0.5), (0.6, 0.6, 0.62), (0.78, 0.74, 0.66), (0.5, 0.45, 0.42), (0.82, 0.8, 0.76)][rng.integers(5)]
        S.boxmm((x, 0, -40), (x + w - 0.5, h, -10), col, FACADE, spec=3.4)
        S.boxmm((x + 0.5, 0.15, -10.05), (x + w - 1, 3.6, -10.0), (0.15, 0.2, 0.25), GLASS)
        S.boxmm((x + 0.5, 3.6, -9.8), (x + w - 1, 4.2, -9.2), tuple(rng.uniform(0.2, 0.9, 3)), GLOSS)
        x += w
    # near side beyond the opening: plaza + buildings
    S.boxmm((-400, -0.3, 72), (400, 0.0, 400), (0.32, 0.33, 0.34), CONCRETE)
    S.boxmm((-400, -0.3, -400), (400, 0.0, -40), (0.32, 0.33, 0.34), CONCRETE)
    S.boxmm((-400, -0.3, -40), (-XL, 0.0, 72), (0.32, 0.33, 0.34), CONCRETE)
    S.boxmm((XL, -0.3, -40), (400, 0.0, 72), (0.32, 0.33, 0.34), CONCRETE)
    city_blocks(S, rng, (-90, 90, -60, 90), hmax=70, front_clear=100,
                palette=[(0.72, 0.62, 0.5), (0.6, 0.6, 0.62), (0.78, 0.74, 0.66), (0.5, 0.45, 0.42)])
    S.boxmm((-XL - 30, -38, ZS), (-XL, -0.3, 72), SOIL, SAND); S.boxmm((XL, -38, ZS), (XL + 30, -0.3, 72), SOIL, SAND)
    S.boxmm((-XL, -38, 70), (XL, -0.3, 72), SOIL, SAND)
    S.boxmm((-XL - 30, -40, -16), (XL + 30, -38, 72), (0.35, 0.33, 0.32), ROCK)
    C = G['cars']
    for k in range(10):
        car(C, -XL + 6 + k * 12 + rng.uniform(-2, 2), 0, -1.8, rot=np.pi / 2, col=tuple(rng.uniform(0.1, 0.9, 3)))
    G['bus'] = Builder()
    G['bus'].boxmm((-6, 0.4, -1.3), (6, 3.3, 1.3), (0.85, 0.2, 0.15), GLOSS)
    G['bus'].boxmm((-5.8, 1.6, 1.3), (5.8, 2.7, 1.32), (0.08, 0.1, 0.12), GLASS)
    for k in range(10):
        person(S, rng.uniform(-XL, XL), 0.15, rng.uniform(-9.5, -4.5), shirt=tuple(rng.uniform(0.1, 0.9, 3)), rot=rng.uniform(0, 6))
    # ---- underground: back walls and soil bands (section face at z = ZS)
    F.boxmm((-XL, -38, -16.5), (XL, 0, -16), SOIL2, SAND)
    soil(F, -0.9, -0.3, col=(0.5, 0.48, 0.45))  # road base
    soil(F, -4.6, -0.9)
    # utilities embedded in the section (half cut by the plane)
    utils = [(-1.4, 0.35, (0.15, 0.4, 0.85), 'water'), (-1.2, 0.2, (0.95, 0.8, 0.15), 'gas'), (-2.2, 0.15, (0.95, 0.45, 0.1), 'fibre'),
             (-2.0, 0.22, (0.8, 0.15, 0.12), 'power'), (-3.4, 0.5, (0.2, 0.45, 0.85), 'main'), (-2.6, 0.12, (0.2, 0.7, 0.3), 'tel')]
    for i, (y, r, col, k) in enumerate(utils):
        TN.cyl((0, y, ZS + 0.02), r, 2 * XL, col, axis='x', seg=16, mat=GLOSS)
    # manhole shafts
    for mx in (-35, 25):
        F.boxmm((mx - 0.6, -4.6, ZS - 1.6), (mx + 0.6, 0.0, ZS - 0.4), (0.55, 0.55, 0.52), CONCRETE)
        S.cyl((mx, 0.02, ZS - 1.0), 0.6, 0.04, (0.15, 0.15, 0.15), seg=16, mat=METAL)
    # sewer band -4.6 .. -8.2
    F.boxmm((-XL, -8.2, -16), (XL, -4.6, ZS - 1.75), SOIL, SAND)  # recessed band behind the sewer
    TN.cyl((0, -6.4, ZS - 0.02), 1.7, 2 * XL, (0.55, 0.5, 0.45), axis='x', seg=28, mat=CONCRETE)
    G['sewer_in'] = Builder()
    G['sewer_in'].cyl((0, -6.4, ZS + 0.01), 1.45, 2 * XL - 0.2, (0.35, 0.32, 0.28), axis='x', seg=28, mat=CONCRETE)
    G['sewer_in'].boxmm((-XL, -7.6, ZS - 0.9), (XL, -7.3, ZS + 0.02), (0.18, 0.22, 0.16), WATER)
    # ticket hall band -8.2 .. -12.5 (room x -32..32)
    soil(F, -12.5, -8.2, x0=-XL, x1=-32); soil(F, -12.5, -8.2, x0=32, x1=XL)
    F.boxmm((-32, -8.6, -16), (32, -8.2, ZS), (0.75, 0.75, 0.73), CONCRETE)
    F.boxmm((-32, -12.9, -16), (32, -12.5, ZS), (0.75, 0.75, 0.73), CONCRETE)
    slab_edge(F, -32, 32, -8.2, ZS); slab_edge(F, -32, 32, -12.5, ZS)
    I.box((0, -12.48, -5), (63.5, 0.02, 21.9), (0.75, 0.73, 0.7), TILE)
    I.boxmm((-31.9, -12.5, -15.9), (31.9, -8.6, -15.6), (0.9, 0.88, 0.82), TILE)
    for k in range(8):
        I.box((-10 + k * 2.8, -11.95, -2), (0.25, 1.1, 1.2), (0.6, 0.6, 0.62), METAL)
        I.box((-10 + k * 2.8 + 1.4, -11.4, -2), (1.0, 0.05, 0.08), (0.9, 0.2, 0.15), GLOSS)
    I.boxmm((14, -12.5, -12), (22, -11.4, -10.5), (0.2, 0.4, 0.75), GLOSS)
    I.boxmm((14, -10.8, -15.5), (22, -9.4, -15.4), (0.15, 0.2, 0.3), SCREEN, em=1.3)
    for k in range(18):
        person(I, rng.uniform(-30, 30), -12.5, rng.uniform(-12, 4), shirt=tuple(rng.uniform(0.1, 0.9, 3)), rot=rng.uniform(0, 6))
    for x in (-24, -8, 8, 24):
        I.box((x, -8.75, -4), (6, 0.06, 0.5), (1, 0.97, 0.9), EMIT, em=3)
        lights.append(((x, -9.6, 0), 14, WARM))
    # stairs from the street
    with I.xf(translate(-40, -6.0, -2) @ rot_z(0.6)):
        I.box((0, 0, 0), (13, 0.4, 3), (0.55, 0.55, 0.57), METAL)
    # station band -12.9 .. -21.5 (platform hall x -56..56)
    soil(F, -21.5, -12.9, x0=-XL, x1=-56, col=CLAY); soil(F, -21.5, -12.9, x0=56, x1=XL, col=CLAY)
    soil(F, -12.9, -12.5, x0=-XL, x1=-32, col=CLAY); soil(F, -12.9, -12.5, x0=32, x1=XL, col=CLAY)
    F.boxmm((-56, -22, -16), (56, -21.5, ZS), (0.6, 0.6, 0.58), CONCRETE)
    slab_edge(F, -56, 56, -21.5, ZS)
    F.boxmm((-56, -21.5, -16), (56, -12.9, -15.4), (0.92, 0.9, 0.84), TILE)
    for k in range(10):
        F.boxmm((-50 + k * 11, -17.5, -15.38), (-46 + k * 11, -15.5, -15.3), tuple(rng.uniform(0.2, 0.9, 3)), GLOSS)
    I.boxmm((-56, -21.5, -15.3), (56, -20.4, -9.8), (0.7, 0.68, 0.64), TILE)  # far platform
    I.boxmm((-56, -21.5, -2.2), (56, -20.4, ZS - 0.05), (0.7, 0.68, 0.64), TILE)  # near platform
    I.boxmm((-56, -20.42, -9.9), (56, -20.38, -9.7), (0.95, 0.85, 0.15))
    I.boxmm((-56, -20.42, -2.3), (56, -20.38, -2.1), (0.95, 0.85, 0.15))
    for z in (-7.8, -4.2):
        I.boxmm((-56, -21.45, z - 0.05), (56, -21.3, z + 0.05), (0.5, 0.5, 0.52), METAL)
    for k in range(26):
        z = rng.uniform(-15, -10.5) if k % 2 else rng.uniform(-1.5, 4.5)
        person(I, rng.uniform(-50, 50), -20.4, z, shirt=tuple(rng.uniform(0.1, 0.9, 3)), rot=rng.uniform(0, 6))
    for k in range(6):
        I.cyl((-45 + k * 18, -15.8, -6), 0.35, 1.0, (0.25, 0.25, 0.27), seg=12, mat=METAL)
        I.box((-45 + k * 18, -16.4, -6), (2.4, 0.5, 0.15), (0.15, 0.15, 0.2), SCREEN, em=1.2)
    for x in range(-48, 49, 12):
        I.box((x, -13.2, -6), (8, 0.08, 0.6), (1, 0.97, 0.9), EMIT, em=3)
        lights.append(((x, -15, 0), 14, (0.95, 0.9, 0.82)))
    # escalators ticket hall -> platform
    with I.xf(translate(27, -16.5, -12.5) @ rot_z(-0.62)):
        I.box((0, 0, 0), (12.5, 0.5, 2.2), (0.55, 0.55, 0.57), METAL)
        I.box((0, 0.6, 1.1), (12.5, 0.9, 0.08), (0.6, 0.75, 0.8), GLASS)
    T = G['train']
    for k in range(4):
        x0 = -36 + k * 18.5
        T.boxmm((x0, -21.2, -7.4), (x0 + 18, -17.6, -4.6), (0.85, 0.86, 0.88), GLOSS)
        T.boxmm((x0, -20.0, -4.62), (x0 + 18, -18.6, -4.58), (0.12, 0.15, 0.2), GLASS)
        T.boxmm((x0, -19.2, -4.6), (x0 + 18, -19.0, -4.55), (0.2, 0.5, 0.85), GLOSS)
        for dx in (3, 9, 15):
            T.boxmm((x0 + dx - 0.7, -21.2, -4.6), (x0 + dx + 0.7, -18.2, -4.57), (0.6, 0.6, 0.62), METAL)
        T.box((x0 + 9, -19.2, -6.0), (17, 0.05, 2.6), (1, 0.95, 0.85), EMIT, em=1.5)
    # deep tunnel band -21.5 .. -36 with TBM
    soil(F, -26, -22, col=CLAY)
    soil(F, -38, -34, col=(0.35, 0.33, 0.32))
    F.boxmm((-XL, -34, -16), (XL, -26, -4), (0.36, 0.33, 0.3), ROCK)  # rock behind the tunnel
    F.boxmm((-XL, -34, -4), (XL, -33.6, ZS), (0.36, 0.33, 0.3), ROCK)
    F.boxmm((-XL, -26.4, -4), (XL, -26, ZS), (0.36, 0.33, 0.3), ROCK)
    TN.cyl((-14, -30, ZS - 0.02), 3.9, 92, (0.62, 0.62, 0.6), axis='x', seg=36, mat=CONCRETE)
    for k in range(46):
        TN.cyl((-58 + k * 2, -30, ZS - 0.02), 3.92, 0.12, (0.45, 0.45, 0.43), axis='x', seg=36, mat=CONCRETE)
    I.boxmm((-60, -33.4, 3), (32, -33.2, ZS - 0.05), (0.5, 0.5, 0.48), CONCRETE)
    for z in (4.0, 5.6):
        I.boxmm((-60, -33.2, z - 0.05), (32, -33.05, z + 0.05), (0.5, 0.5, 0.52), METAL)
    # TBM at the tunnel face (x 32..46)
    TB = G['tbm'] = Builder()
    TB.cyl((44.5, -30, ZS - 0.02), 4.1, 1.2, (0.85, 0.55, 0.12), axis='x', seg=36, mat=METAL)
    TB.cyl((38.5, -30, ZS - 0.02), 3.7, 11, (0.75, 0.75, 0.72), axis='x', seg=36, mat=METAL)
    TB.cyl((38.5, -30, ZS - 0.02), 3.3, 10.8, (0.3, 0.3, 0.32), axis='x', seg=36, mat=METAL)
    G['cutter'] = Builder()
    for k in range(6):
        with G['cutter'].xf(rot_x(k * np.pi / 6)):
            G['cutter'].box((0, 0, 0), (0.4, 7.6, 0.5), (0.35, 0.35, 0.37), METAL)
    G['cutter'].cyl((0, 0, 0), 0.8, 0.6, (0.35, 0.35, 0.37), axis='x', seg=16, mat=METAL)
    for k in range(5):
        I.boxmm((20 + k * 2.4, -33.2, 2.4), (22 + k * 2.4, -31.6, 4.2), (0.85, 0.55, 0.12), METAL)
    person(I, 26, -33.2, 4.9, shirt=(0.95, 0.5, 0.1), rot=1.5)
    person(I, 30, -33.2, 5.0, shirt=(0.95, 0.5, 0.1), rot=-1.0)
    person(I, 0, -33.2, 4.6, shirt=(0.95, 0.5, 0.1), rot=1.5)
    lights += [((30, -28, 5), 14, (1.0, 0.85, 0.6)), ((0, -28, 5), 14, (0.9, 0.85, 0.75)), ((-30, -28, 5), 14, (0.9, 0.85, 0.75))]
    # ---- shell: ground in front of the section
    for side, B in (('L', G['shellL']), ('R', G['shellR'])):
        xa, xb = (-XL, 0.0) if side == 'L' else (0.0, XL)
        B.boxmm((xa, -0.3, ZS), (xb, 0.0, 15), (0.22, 0.22, 0.24), CONCRETE)
        B.boxmm((xa, -0.3, 15), (xb, 0.15, 70), (0.6, 0.6, 0.58), TILE)
        B.boxmm((xa, -36, ZS + 0.02), (xb, -0.3, 70), SOIL, SAND)
        for k in range(6):
            B.box(((xa + xb) / 2 - 25 + k * 10 if side == 'L' else (xa + xb) / 2 - 25 + k * 10, 0.01, 10.5), (4, 0.02, 0.2), (0.95, 0.95, 0.9))
    return G, lights

camera = CamPath([
    (0.0, (70, 60, 95), (0, 0, -6), 44),
    (3.0, (40, 30, 92), (0, -6, 0), 46),
    (5.8, (10, 5, 60), (0, -15, 0), 60),
    (7.4, (4, -7, 47), (0, -17, 0), 60),
    (9.0, (-4, -1.6, 18), (-5, -2.6, 4), 58),
    (10.6, (6, -5.2, 18), (4, -6.6, 2), 58),
    (12.2, (-6, -9.0, 24), (-4, -10.8, -4), 60),
    (13.8, (20, -13.0, 26), (24, -16.0, -8), 60),
    (15.4, (-10, -16.5, 26), (-8, -18.5, -6), 62),
    (17.0, (14, -27.5, 24), (18, -30.5, 3), 60),
    (18.6, (34, -28.0, 22), (40, -30.5, 3), 60),
    (20.4, (-6, 4, 62), (0, -15, 0), 60),
    (24.0, (-70, 60, 95), (0, 0, -6), 44),
])

def env(t):
    return dict(sky=0, sun=(-0.35, 0.65, 0.68), sunCol=(3.0, 2.75, 2.4), zenith=(0.18, 0.38, 0.78), horizon=(0.7, 0.76, 0.86),
                fogCol=(0.66, 0.72, 0.82), fogDen=0.0012, ambient=0.75, shadow_center=(0, -10, 0), shadow_radius=80,
                exposure=0.95, sat=1.12, far=3000)

def xforms(t):
    L, R, o = shell_halves(t, T_OPEN, T_CLOSE, -XL, XL, pull=2.0)
    clipT = ((-XL, -BIG, -BIG), (XL, BIG, ZS + 0.6))
    tr = -80 + 80 * smoother(min(max((t - 5.5) / 7.0, 0), 1))
    if t > 15.5:
        tr = 120 * smoother(min((t - 15.5) / 6.0, 1))
    bus = -XL - 20 + t * 7
    return {'shellL': L, 'shellR': R,
            'tunnels': (np.eye(4), *clipT),
            'sewer_in': (np.eye(4), (-XL, -BIG, -BIG), (XL, BIG, ZS - 0.05)),
            'train': (translate(tr, 0, 0), (-56, -BIG, -BIG), (56, BIG, BIG)),
            'cars': (translate((t * 6.0) % 20 - 10, 0, 0), (-XL - 40, -BIG, -BIG), (XL + 40, BIG, BIG)),
            'bus': (translate(bus, 0, 2.5), *NOCLIP),
            'tbm': (np.eye(4), (-BIG, -BIG, -BIG), (BIG, BIG, ZS)),
            'cutter': (translate(45.3, -30, ZS - 0.02) @ rot_x(t * 0.8), (-BIG, -BIG, -BIG), (BIG, BIG, ZS))}

def lights(t, L):
    return L

captions = [
    (0.2, 2.9, "What's under\\Na city street?"),
    (3.1, 7.8, "Peel back the asphalt…\\Nand the street keeps going down.", "36 metres deep"),
    (8.0, 9.8, "The first metres: water, gas,\\Npower and fibre, packed side by side.", "Utilities"),
    (9.8, 11.4, "Below them, the sewer quietly\\Ncarries everything away.", "Sewer"),
    (11.4, 13.0, "A whole station hides\\N10 metres under the traffic.", "Ticket hall"),
    (13.0, 14.6, "Escalators drop you\\Ninto the platform hall.", "Escalators"),
    (14.6, 16.4, "At rush hour, a train\\Ncan arrive every two minutes.", "Metro platform"),
    (16.4, 18.0, "Deeper still: a new tunnel\\Nfor express trains…", "Deep tunnel"),
    (18.0, 20.2, "…dug by a boring machine that eats\\Nthrough rock 24 hours a day.", "Tunnel boring machine"),
    (20.4, 23.8, "All of this,\\Nunder every step you take."),
]

def sound(sr):
    m = sfx.Mix(DURATION, sr, seed=19)
    m.city(1.0)
    m.pad(92.5, 0.8, chord=(1, 1.19, 1.5, 1.78))
    m.mech(T_OPEN, T_OPEN + 2.6, 1.0, f=40); m.mech(T_CLOSE, T_CLOSE + 2.4, 0.9, f=40)
    for tc in (9.0, 10.6, 12.2, 13.8, 15.4, 17.0, 18.6, 20.4):
        m.whoosh(tc - 0.5, 1.1, 0.35)
    m.tone(9.6, 11.6, 'water', 1.0); m.tone(11.4, 14.6, 'murmur', 0.8); m.tone(5.5, 16.5, 'train', 0.7)
    m.tone(16.4, 20.4, 'machine', 1.0)
    return m.out()
