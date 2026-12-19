"""What's inside an oil rig? A fictional offshore production platform; its south cladding opens."""
from common import *
import sound as sfx

SLUG = '06_oil_rig'
TITLE = "What's inside an oil rig?"
DURATION = 24.0
T_OPEN, T_CLOSE = 3.0, 20.6
X0, X1, Z0, ZF = -32.0, 32.0, -18.0, 18.0
DK = [22.0, 29.0, 36.0]
YEL = (0.95, 0.72, 0.1)
WARM = (1.0, 0.86, 0.68)

def lattice(B, x, y0, z, w0, w1, h, col):
    """tapered lattice tower (derrick)."""
    n = 10
    for i in range(n):
        ya, yb = y0 + h * i / n, y0 + h * (i + 1) / n
        wa, wb = w0 + (w1 - w0) * i / n, w0 + (w1 - w0) * (i + 1) / n
        for sx in (-1, 1):
            for sz in (-1, 1):
                a = v3(x + sx * wa / 2, ya, z + sz * wa / 2); b = v3(x + sx * wb / 2, yb, z + sz * wb / 2)
                d = b - a; L = np.linalg.norm(d)
                with B.xf(translate(*((a + b) / 2)) @ rot_z(-math.atan2(d[0], d[1])) @ rot_x(math.atan2(d[2], d[1]))):
                    B.box((0, 0, 0), (0.35, L, 0.35), col, METAL)
        B.box((x, yb, z), (wb, 0.25, 0.25), col, METAL); B.box((x, yb, z + wb / 2), (wb, 0.2, 0.2), col, METAL)
        B.box((x, yb, z - wb / 2), (wb, 0.2, 0.2), col, METAL)
        B.box((x + wb / 2, yb, z), (0.2, 0.2, wb), col, METAL); B.box((x - wb / 2, yb, z), (0.2, 0.2, wb), col, METAL)
        with B.xf(translate(x, (ya + yb) / 2, z + (wa + wb) / 4) @ rot_z(math.atan2(wa, yb - ya))):
            B.box((0, 0, 0), (0.18, math.hypot(wa, yb - ya), 0.18), col, METAL)

def build():
    rng = np.random.default_rng(31)
    G = {k: Builder() for k in ('fixed', 'interior', 'shellL', 'shellR', 'sea', 'heli')}
    F, I = G['fixed'], G['interior']
    lights = []
    G['sea'].boxmm((-6000, -0.5, -6000), (6000, 0.0, 6000), (0, 0, 0), WATER)
    # legs and bracing
    for sx in (-1, 1):
        for sz in (-1, 1):
            F.cyl((sx * 22, 3.2, sz * 12), 4.2, 36.4, YEL, seg=28, mat=GLOSS, spec=0.4)
            F.cyl((sx * 22, 0.5, sz * 12), 4.35, 1.5, (0.2, 0.2, 0.2), seg=28)  # waterline band
    F.boxmm((-22, 14, -13), (22, 16, -11), YEL, GLOSS)
    F.boxmm((-22, 14, 11), (22, 16, 13), YEL, GLOSS)
    F.boxmm((-23, 14, -12), (-21, 16, 12), YEL, GLOSS); F.boxmm((21, 14, -12), (23, 16, 12), YEL, GLOSS)
    # deck slabs + edges
    for y in DK + [43.0]:
        xa = X0 if y < 43 else -32.0
        xb = X1 if y < 43 else -12.0
        F.boxmm((xa, y - 0.6, Z0), (xb, y, ZF - 0.05), (0.42, 0.44, 0.45), METAL)
        slab_edge(F, xa, xb, y, ZF)
        F.box(((xa + xb) / 2, y + 0.55, ZF - 0.2), (xb - xa, 0.08, 0.08), YEL, METAL)  # handrail
    # back and side cladding
    F.boxmm((X0, DK[0], Z0 - 0.3), (X1, 43, Z0), (0.78, 0.8, 0.8), FACADE, spec=3.5)
    F.boxmm((X0 - 0.3, DK[0], Z0), (X0, 50.4, ZF), (0.92, 0.92, 0.9), FACADE, spec=3.5)
    F.boxmm((X1, DK[0], Z0), (X1 + 0.3, 43, ZF), (0.78, 0.8, 0.8), FACADE, spec=3.5)
    # living quarters block x -32..-12, floors 29, 32.5, 36, 39.5, 43, 46.5
    for y in (32.5, 39.5, 46.5):
        F.boxmm((-32, y - 0.4, Z0), (-12, y, ZF - 0.05), (0.75, 0.75, 0.73), CONCRETE)
        slab_edge(F, -32, -12, y, ZF)
    F.boxmm((-12.3, 29, Z0), (-12, 50.4, ZF - 0.05), (0.92, 0.92, 0.9))
    F.boxmm((-32, 50, Z0), (-12, 50.4, ZF), (0.88, 0.88, 0.86))
    F.boxmm((-32.3, 29, Z0 - 0.3), (-12, 50.4, Z0), (0.92, 0.92, 0.9), FACADE, spec=3.5)
    # cabins 29 & 32.5
    for y in (29.0, 32.5):
        I.box((-22, y + 0.02, 0), (19.6, 0.02, 35), (0.35, 0.4, 0.5), FABRIC)
        for k in range(5):
            x = -30 + k * 4
            I.boxmm((x + 1.9, y, -4), (x + 2.0, y + 3.0, ZF - 0.3), (0.85, 0.85, 0.82))
            bunks(I, x, y, 10, rot=0, levels=2, sheet=[(0.3, 0.4, 0.65), (0.6, 0.3, 0.25)][k % 2])
            I.box((x - 1.0, y + 0.5, 15), (0.8, 1.0, 0.6), (0.4, 0.3, 0.2), WOOD)
            if k % 2:
                person(I, x + 0.6, y, 14, shirt=(0.95, 0.5, 0.1), rot=0.5)
        lights.append(((-22, y + 2.6, 12), 14, WARM))
    # mess + gym at 36
    y = 36.0
    I.box((-22, y + 0.02, 0), (19.6, 0.02, 35), (0.6, 0.55, 0.5), TILE)
    for k in range(4):
        table_chairs(I, -28 + k * 4.5, y, 10, n=4, r=0.6, round_=False, top=(0.75, 0.75, 0.73))
        person(I, -28 + k * 4.5 + 0.6, y, 11, shirt=(0.95, 0.5, 0.1), sit=True, rot=np.pi)
    I.boxmm((-16, y, 4), (-12.5, y + 1.0, 6), (0.75, 0.76, 0.78), METAL)
    lights.append(((-22, y + 2.6, 12), 14, WARM))
    # control room at 39.5
    y = 39.5
    I.box((-22, y + 0.02, 0), (19.6, 0.02, 35), (0.3, 0.32, 0.35), FABRIC)
    for k in range(4):
        console(I, -28 + k * 4.4, y, 9.5, w=3.2, scr=[(0.2, 0.6, 0.85), (0.2, 0.75, 0.35)][k % 2])
        person(I, -28 + k * 4.4, y, 10.9, shirt=(0.95, 0.5, 0.1), sit=True, rot=np.pi)
    I.boxmm((-31, y + 1.0, 4.5), (-13, y + 2.8, 4.6), (0.15, 0.3, 0.45), SCREEN, em=1.0)
    lights.append(((-22, y + 2.6, 12), 14, (0.7, 0.8, 0.9)))
    # gym at 43
    y = 43.0
    for k in range(3):
        I.boxmm((-30 + k * 4, y, 9), (-28.3 + k * 4, y + 0.3, 11.5), (0.2, 0.2, 0.22), METAL)
        person(I, -29.2 + k * 4, y + 0.3, 10, shirt=(0.2, 0.2, 0.25), rot=np.pi / 2)
    I.boxmm((-18, y, 8), (-14, y + 1.8, 8.4), (0.3, 0.3, 0.32), METAL)
    lights.append(((-22, y + 2.6, 12), 14, WARM))
    # helideck on top
    F.cyl((-22, 51.2, -2), 12, 0.6, (0.28, 0.32, 0.3), seg=8)
    F.cyl((-22, 51.52, -2), 9.5, 0.06, (0.95, 0.95, 0.95), seg=40)
    F.cyl((-22, 51.54, -2), 9.0, 0.06, (0.28, 0.32, 0.3), seg=40)
    F.cyl((-22, 51.56, -2), 5.0, 0.06, YEL, seg=40)
    F.cyl((-22, 51.58, -2), 4.5, 0.06, (0.28, 0.32, 0.3), seg=40)
    for (cx, cz, sx, sz) in ((-23.2, -2, 0.5, 3.5), (-20.8, -2, 0.5, 3.5), (-22, -2, 2.4, 0.5)):
        F.box((cx, 51.6, cz), (sx, 0.04, sz), (0.95, 0.95, 0.95))
    H = G['heli']
    H.sphere((0, 1.6, 0), 1.6, (0.9, 0.35, 0.1), seg=18, sy=0.9, mat=GLOSS)
    H.box((-4, 1.8, 0), (6, 0.6, 0.5), (0.9, 0.35, 0.1), GLOSS)
    H.box((-6.8, 2.6, 0), (1.2, 1.6, 0.15), (0.9, 0.35, 0.1), GLOSS)
    H.box((1.0, 1.9, 0), (1.6, 1.0, 2.6), (0.08, 0.1, 0.12), GLASS)
    H.box((0, 0.25, 1.1), (4, 0.1, 0.1), (0.2, 0.2, 0.2)); H.box((0, 0.25, -1.1), (4, 0.1, 0.1), (0.2, 0.2, 0.2))
    G['rotor'] = Builder()
    G['rotor'].box((0, 0, 0), (14, 0.08, 0.4), (0.15, 0.15, 0.17))
    G['rotor'].box((0, 0, 0), (0.4, 0.08, 14), (0.15, 0.15, 0.17))
    # drill floor + derrick (x -8..10)
    I.boxmm((-6, 36, -6), (8, 36.8, 6), (0.45, 0.45, 0.47), METAL)
    lattice(F, 1, 36.8, 0, 11, 3.5, 44, (0.92, 0.75, 0.15))
    I.cyl((1, 60, 0), 0.25, 47, (0.5, 0.5, 0.52), mat=METAL, seg=10)  # drill string
    I.boxmm((-0.5, 70, -1.5), (2.5, 73, 1.5), (0.9, 0.35, 0.1), METAL)  # top drive
    for k in range(40):  # pipe rack
        I.cyl((-5.5 + (k % 10) * 0.32, 37.5 + (k // 10) * 0.32, 0), 0.15, 9, (0.6, 0.35, 0.2) if k % 3 else (0.55, 0.55, 0.57), axis='z', seg=8, mat=METAL)
    for k in range(3):
        person(I, 2.5 + k * 1.3, 36.8, 3.5, shirt=(0.95, 0.5, 0.1), rot=2.5)
    I.cyl((1, 18, 0), 0.6, 36, (0.3, 0.3, 0.32), mat=METAL, seg=14)  # riser into the sea
    I.boxmm((-2, 22, -2), (4, 28.5, 2), (0.2, 0.2, 0.22), METAL)  # blowout preventer (surface)
    I.boxmm((-1.5, 22.2, -1.5), (3.5, 24.5, 1.5), (0.85, 0.15, 0.1), METAL)
    lights += [((1, 39, 8), 16, (0.9, 0.9, 0.85)), ((1, 25.5, 8), 14, (0.8, 0.8, 0.75))]
    # process deck (x 12..32) at 29: separators; 22: turbines
    for k in range(2):
        z = 6 - k * 9
        I.cyl((21, 32.0, z), 2.4, 15, (0.75, 0.75, 0.73), axis='x', mat=METAL, seg=24)
        I.boxmm((14, 29, z - 1.5), (28, 29.6, z + 1.5), (0.35, 0.35, 0.37), METAL)
    for k in range(5):
        pipe_run(I, (12, 30.5 + k * 0.7, 11.5 + k * 0.6), (31.5, 30.5 + k * 0.7, 11.5 + k * 0.6), 0.25, [(0.2, 0.5, 0.25), (0.7, 0.2, 0.15), (0.2, 0.45, 0.7)][k % 3])
    I.boxmm((12, 22, 4), (20, 26, 12), (0.25, 0.4, 0.55), METAL)  # gas turbine package
    I.boxmm((22, 22, 4), (30, 26, 12), (0.25, 0.4, 0.55), METAL)
    I.cyl((16, 28, 8), 0.8, 4, (0.6, 0.6, 0.62), mat=METAL, seg=12)
    I.cyl((26, 28, 8), 0.8, 4, (0.6, 0.6, 0.62), mat=METAL, seg=12)
    person(I, 21, 22, 15, shirt=(0.95, 0.5, 0.1), rot=0.3)
    person(I, 20, 29, 13.5, shirt=(0.95, 0.5, 0.1), rot=-0.3)
    lights += [((21, 33.5, 12), 16, (0.85, 0.85, 0.8)), ((21, 26.5, 15), 14, (0.8, 0.85, 0.9))]
    # cellar deck under quarters: pumps & tanks
    for k in range(4):
        I.cyl((-28 + k * 4.5, 24.5, 6), 1.6, 5, (0.3, 0.45, 0.35), mat=METAL, seg=18)
    pipe_run(I, (-31, 27.8, 12), (-12, 27.8, 12), 0.3, (0.75, 0.25, 0.15))
    lights.append(((-22, 26.5, 12), 14, (0.8, 0.8, 0.75)))
    # crane + flare boom
    F.cyl((28, 40, -13), 1.4, 8, YEL, mat=GLOSS, seg=16)
    with F.xf(translate(28, 44, -13) @ rot_y(0.9) @ rot_z(0.5)):
        F.box((14, 0, 0), (28, 1.2, 1.2), YEL, METAL)
    with F.xf(translate(32, 38, -6) @ rot_z(0.55)):
        F.box((18, 0, 0), (36, 0.8, 0.8), (0.75, 0.75, 0.75), METAL)
    G['flame'] = Builder()
    G['flame'].sphere((0, 0, 0), 2.4, (1.0, 0.5, 0.12), em=6, seg=14, sy=1.6)
    G['flame'].sphere((0, 1.2, 0), 1.6, (1.0, 0.8, 0.3), em=8, seg=12, sy=1.5)
    # shell: south cladding over the whole topsides
    for side, B in (('L', G['shellL']), ('R', G['shellR'])):
        xa, xb = (X0, 0.0) if side == 'L' else (0.0, X1)
        B.boxmm((xa, DK[0] - 0.6, ZF - 0.3), (xb, 43, ZF), (0.92, 0.92, 0.9), FACADE, spec=3.5)
        if side == 'L':
            B.boxmm((X0, 43, ZF - 0.3), (-12, 50.4, ZF), (0.92, 0.92, 0.9), FACADE, spec=3.5)
        for y in DK:
            B.box(((xa + xb) / 2, y + 1.5, ZF + 0.1), (xb - xa, 0.4, 0.2), YEL, GLOSS)
    return G, lights

camera = CamPath([
    (0.0, (110, 95, 120), (0, 30, 0), 40),
    (3.0, (60, 75, 135), (0, 32, 0), 42),
    (5.8, (8, 45, 128), (0, 36, 0), 44),
    (7.4, (2, 46, 125), (-2, 36, 0), 44),
    (9.0, (-22, 31.5, 34), (-22, 30.5, 8), 62),
    (10.6, (-22, 41.5, 34), (-22, 40.6, 8), 62),
    (12.2, (-16, 57, 30), (-22, 51, 0), 62),
    (13.8, (2, 42, 36), (1, 41, 0), 62),
    (15.4, (2, 27, 36), (1, 25, 0), 62),
    (17.0, (20, 33, 36), (21, 31, 4), 62),
    (18.6, (22, 25, 36), (22, 24, 6), 62),
    (20.4, (-8, 48, 130), (0, 36, 0), 44),
    (24.0, (-110, 90, 120), (0, 30, 0), 40),
])

def env(t):
    return dict(sky=0, sun=(-0.4, 0.55, 0.72), sunCol=(3.0, 2.6, 2.1), zenith=(0.18, 0.36, 0.7), horizon=(0.7, 0.74, 0.8),
                fogCol=(0.66, 0.72, 0.8), fogDen=0.0009, ambient=0.6, shadow_center=(0, 30, 0), shadow_radius=70,
                exposure=0.92, sat=1.12, far=6000, waterDeep=(0.0, 0.06, 0.12), waterShallow=(0.02, 0.2, 0.26))

def xforms(t):
    L, R, o = shell_halves(t, T_OPEN, T_CLOSE, X0, X1, pull=2.6)
    return {'shellL': L, 'shellR': R,
            'heli': (translate(-22, 51.6, -2) @ rot_y(0.6), *NOCLIP),
            'rotor': (translate(-22, 51.6 + 3.4, -2) @ rot_y(t * 2.5), *NOCLIP),
            'flame': (translate(32 + 36 * math.cos(0.55) * 0.97, 38 + 36 * math.sin(0.55) + 2.0, -6) @ scale(1 + 0.08 * math.sin(t * 9), 1 + 0.12 * math.sin(t * 7.3), 1), *NOCLIP)}

def lights(t, L):
    return L

captions = [
    (0.2, 2.9, "What's inside\\Nan oil rig?"),
    (3.1, 7.8, "A steel town on stilts,\\Nhundreds of kilometres from the coast.", "Offshore platform"),
    (8.0, 9.8, "Up to 150 workers live on board —\\Ntwo weeks on, two weeks off.", "Living quarters"),
    (9.8, 11.4, "The control room watches\\Nthousands of sensors, day and night.", "Control room"),
    (11.4, 13.0, "The only way in or out:\\Nby helicopter.", "Helideck"),
    (13.0, 14.6, "The derrick feeds drill pipe\\Nkilometres down into the seabed.", "Drill floor"),
    (14.6, 16.2, "A blowout preventer guards the well\\Nwhere the riser meets the rig.", "Well bay"),
    (16.2, 17.8, "Separators split the flow\\Ninto oil, gas and water.", "Process deck"),
    (17.8, 20.0, "Gas turbines make all\\Nthe rig's own electricity.", "Power generation"),
    (20.4, 23.8, "Sealed up again,\\Nworking 24 hours a day."),
]

def sound(sr):
    m = sfx.Mix(DURATION, sr, seed=16)
    m.ocean(0.9); m.wind(0.6, 700)
    m.drone(55, 0.5, 0.2)
    m.pad(82.4, 0.8, chord=(1, 1.19, 1.5, 2))
    m.mech(T_OPEN, T_OPEN + 2.6, 0.9); m.mech(T_CLOSE, T_CLOSE + 2.4, 0.8)
    for tc in (9.0, 10.6, 12.2, 13.8, 15.4, 17.0, 18.6, 20.4):
        m.whoosh(tc - 0.5, 1.1, 0.35)
    m.tone(8.0, 9.8, 'murmur', 0.5); m.tone(9.8, 11.4, 'beep', 0.6)
    chop = np.sin(2 * np.pi * 18 * m.t) > 0.6
    m.add(sfx._lowp(m.noise(), sr, 300) * chop * m.env(11.4, 13.2, 0.4, 0.5) * 0.8, 1.0)
    m.tone(13.0, 16.2, 'machine', 0.8); m.tone(16.2, 20.0, 'machine', 0.9)
    return m.out()
