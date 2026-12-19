"""What's inside a space station? A fictional modular station in low orbit, modules cut open on the camera side (z > 0.35)."""
from common import *
import sound as sfx

SLUG = '05_space_station'
TITLE = "What's inside a space station?"
DURATION = 24.0
T_OPEN, T_CLOSE = 3.0, 20.6
ZC = 0.35
R = 2.2
MODS = [(-33, -25, 'airlock'), (-24, -14, 'gym'), (-13, -3, 'quarters'), (-2.5, 2.5, 'node'), (3, 17, 'lab'), (17.5, 24, 'dock')]
WHITE = (0.8, 0.8, 0.78)

def floater(B, x, y, z, ax, ay, az, shirt):
    with B.xf(translate(x, y, z) @ rot_x(ax) @ rot_y(ay) @ rot_z(az) @ translate(0, -0.9, 0)):
        person(B, 0, 0, 0, shirt=shirt)

def build():
    rng = np.random.default_rng(21)
    G = {k: Builder() for k in ('fixed', 'interior', 'shellL', 'shellR', 'arrays')}
    F, I = G['fixed'], G['interior']
    lights = []
    # modules: lathe each with rounded end caps
    for (x0, x1, kind) in MODS:
        r = R if kind != 'airlock' else 1.8
        def rf(x, x0=x0, x1=x1, r=r):
            e = min(x - x0, x1 - x, 1.0)
            return r * (0.55 + 0.45 * math.sqrt(max(min(e, 1.0), 0.0)))
        xs = np.concatenate([np.linspace(x0, x0 + 1, 6), np.linspace(x0 + 1, x1 - 1, 8)[1:-1], np.linspace(x1 - 1, x1, 6)])
        lathe(G, xs, rf, lambda x: 0.0, ZC, -40, 40,
              lambda c: WHITE if int((c[0] + 50) * 1.2) % 4 else (0.78, 0.78, 0.76), mat=FABRIC, spec=0.2, seg=36)
        F.boxmm((x0 + 0.5, -r * 0.93, ZC - 0.05), (x1 - 0.5, -r * 0.93 + 0.08, ZC + 0.03), (0.06, 0.06, 0.07))
        F.boxmm((x0 + 0.5, r * 0.93 - 0.08, ZC - 0.05), (x1 - 0.5, r * 0.93, ZC + 0.03), (0.06, 0.06, 0.07))
        # inner racks lining (back wall + floor/ceiling panels)
        I.boxmm((x0 + 0.8, -1.2, -1.75), (x1 - 0.8, 1.2, -1.45), (0.82, 0.82, 0.8))
        I.boxmm((x0 + 0.8, -1.75, -1.4), (x1 - 0.8, -1.45, ZC - 0.05), (0.75, 0.76, 0.75))
        I.boxmm((x0 + 0.8, 1.45, -1.4), (x1 - 0.8, 1.75, ZC - 0.05), (0.75, 0.76, 0.75))
        I.boxmm((x0 + 0.8, 1.4, -0.5), (x1 - 0.8, 1.45, -0.1), (0.95, 0.97, 1.0), EMIT, em=2.5)
        lights.append((((x0 + x1) / 2, 0.8, 1.0), max(5.0, (x1 - x0) * 0.6), (0.85, 0.9, 0.95)))
        # cables & handrails
        for k in range(int((x1 - x0) / 1.5)):
            I.box((x0 + 1 + k * 1.5, -1.0, -1.42), (0.05, 0.05, 0.05), (0.9, 0.75, 0.2))
        pipe_run(I, (x0 + 0.8, 1.2, -1.35), (x1 - 0.8, 1.2, -1.35), 0.04, (0.9, 0.75, 0.2))
    # hatches between modules
    for (x0, x1, kind) in MODS:
        F.cyl((x0, 0, 0), 0.9, 0.6, (0.7, 0.7, 0.72), axis='x', seg=24, mat=METAL)
    # cupola below the node
    C = G['cupola'] = Builder()
    C.cyl((0, -2.6, 0), 1.4, 1.2, WHITE, seg=14, mat=FABRIC, caps=False)
    C.cyl((0, -3.4, 0), 1.25, 0.5, (0.75, 0.75, 0.77), seg=7, mat=METAL, r2=1.4, caps=False)
    C.cyl((0, -3.68, 0), 1.25, 0.06, (0.05, 0.07, 0.1), seg=7, mat=GLASS)
    floater(I, 0.3, -2.6, -0.2, 0.0, 0.5, 0.15, (0.1, 0.2, 0.45))
    # lab: racks of experiments
    x0, x1 = 3, 17
    for k in range(7):
        x = x0 + 1.4 + k * 1.95
        I.boxmm((x - 0.85, -1.15, -1.44), (x + 0.85, 1.15, -1.2), (0.85, 0.86, 0.88), METAL)
        for j in range(3):
            I.box((x, -0.6 + j * 0.6, -1.18), (1.3, 0.35, 0.04), [(0.2, 0.6, 0.85), (0.25, 0.7, 0.35), (0.9, 0.55, 0.15)][(k + j) % 3], SCREEN, em=1.5)
        I.boxmm((x - 0.6, -1.44, -0.9), (x + 0.6, -1.3, -0.3), (0.3, 0.3, 0.32), METAL)
    floater(I, 7.5, 0.2, -0.3, 0.2, 1.4, 1.2, (0.15, 0.3, 0.55))
    floater(I, 12.5, 0.0, -0.2, -0.3, -1.2, 1.5, (0.55, 0.15, 0.15))
    G['laptop'] = Builder()
    G['laptop'].box((0, 0, 0), (0.35, 0.02, 0.25), (0.2, 0.2, 0.22), METAL)
    G['laptop'].box((0, 0.12, -0.12), (0.35, 0.24, 0.02), (0.3, 0.6, 0.85), SCREEN, em=1.4)
    # crew quarters: sleeping bags on the wall
    x0, x1 = -13, -3
    for k in range(4):
        x = x0 + 1.5 + k * 2.3
        I.boxmm((x - 1.0, -1.2, -1.44), (x + 1.0, 1.2, -1.0), (0.7, 0.7, 0.72), METAL)
        I.boxmm((x - 0.95, -1.15, -1.0), (x - 0.92, 1.15, 0.1), (0.75, 0.75, 0.77))
        I.boxmm((x - 0.35, -0.9, -0.98), (x + 0.35, 1.0, -0.7), [(0.2, 0.35, 0.6), (0.6, 0.25, 0.2), (0.25, 0.5, 0.3), (0.55, 0.45, 0.2)][k], FABRIC)
        I.box((x + 0.6, 0.6, -0.97), (0.3, 0.2, 0.02), (0.3, 0.6, 0.85), SCREEN, em=1.2)
        if k in (1, 2):
            I.sphere((x, 0.82, -0.75), 0.12, (0.9, 0.75, 0.62))
    lights.append(((-8, 0.5, 0.6), 5, (1.0, 0.85, 0.65)))
    # gym + galley
    x0, x1 = -24, -14
    I.boxmm((-22.5, -1.44, -1.2), (-20.5, -1.25, 0.0), (0.2, 0.2, 0.22), METAL)  # treadmill
    floater(I, -21.5, -0.35, -0.55, 0.0, 0.0, 0.0, (0.75, 0.75, 0.75))
    for side in (-1, 1):
        pipe_run(I, (-21.5 + side * 0.25, -0.3, -0.55), (-21.5 + side * 0.25, 1.44, -0.55), 0.02, (0.2, 0.2, 0.2))
    I.boxmm((-19, -1.44, -0.9), (-18.4, -0.8, -0.3), (0.25, 0.25, 0.27), METAL)  # bike
    I.cyl((-18.7, -0.8, -0.6), 0.35, 0.08, (0.4, 0.4, 0.42), axis='z', seg=16, mat=METAL)
    I.boxmm((-16.8, -0.4, -1.44), (-14.8, 0.4, -1.0), (0.8, 0.8, 0.82), METAL)  # galley
    for k in range(6):
        I.box((-16.5 + k * 0.33, 0.0, -0.98), (0.2, 0.25, 0.08), tuple(rng.uniform(0.3, 0.95, 3)), GLOSS)
    I.boxmm((-16.6, -1.0, -0.8), (-15.0, -0.95, -0.1), (0.75, 0.6, 0.4), WOOD)
    floater(I, -15.8, -0.2, 0.0, 0.0, 2.6, -0.4, (0.15, 0.3, 0.55))
    # airlock with suits
    for k in range(2):
        x = -30.5 + k * 2.3
        with I.xf(translate(x, -0.7, -0.6)):
            I.box((0, 0.45, 0), (0.6, 0.75, 0.45), (0.95, 0.95, 0.93), FABRIC)
            I.box((0, -0.15, 0), (0.45, 0.6, 0.4), (0.95, 0.95, 0.93), FABRIC)
            I.sphere((0, 1.05, 0), 0.25, (0.95, 0.95, 0.95), seg=14)
            I.sphere((0, 1.05, 0.1), 0.17, (0.75, 0.6, 0.2), mat=METAL, seg=12)
            I.box((0, 0.45, -0.3), (0.5, 0.6, 0.2), (0.9, 0.9, 0.88))
    F.cyl((-33.6, 0, 0), 0.75, 0.3, (0.55, 0.55, 0.57), axis='x', seg=20, mat=METAL)
    # docked capsule
    K = G['capsule'] = Builder()
    K.cyl((26.2, 0, 0), 1.1, 1.0, (0.6, 0.6, 0.62), axis='x', seg=24, mat=METAL, caps=False)
    K.cyl((29.0, 0, 0), 1.3, 4.6, (0.92, 0.92, 0.9), axis='x', seg=28, mat=GLOSS, r2=2.0, caps=False)
    K.cyl((31.6, 0, 0), 2.0, 0.6, (0.15, 0.15, 0.17), axis='x', seg=28, mat=METAL)
    for k in range(3):
        with I.xf(translate(30.2, -0.6, -0.9 + k * 0.75)):
            I.box((0, 0, 0), (0.3, 0.12, 0.6), (0.2, 0.2, 0.22), FABRIC)
            I.box((0.45, 0.5, 0), (0.12, 1.0, 0.6), (0.2, 0.2, 0.22), FABRIC)
    I.boxmm((27.2, 0.6, -1.1), (27.4, 1.2, 0.3), (0.2, 0.45, 0.7), SCREEN, em=1.5)
    lights.append(((29, 0.5, 0.8), 4, (0.9, 0.9, 1.0)))
    for side in (-1, 1):
        F.boxmm((27, -0.03, side * 2.0), (31, 0.03, side * 6.5), (0.06, 0.12, 0.3), GLASS)
    floater(I, 21, 0.1, -0.1, 0.1, 0.2, 1.57, (0.1, 0.2, 0.45))
    # truss + arrays + radiators
    F.boxmm((-38, 3.6, -0.6), (38, 4.8, 0.6), (0.7, 0.7, 0.72), METAL)
    for x in np.arange(-38, 38, 1.2):
        F.box((x, 4.2, 0.62), (0.08, 1.2, 0.04), (0.45, 0.45, 0.47), METAL)
    for x in (-9, 9):
        F.box((x, 2.9, 0), (0.6, 1.4, 0.6), (0.6, 0.6, 0.62), METAL)
    A = G['arrays']
    for side in (-1, 1):
        cx = side * 32
        for zs in (-1, 1):
            z0, z1 = sorted([zs * 1.5, zs * 32])
            A.boxmm((cx - 5.5, -0.04, z0), (cx - 0.5, 0.04, z1), (0.06, 0.12, 0.3), GLASS)
            A.boxmm((cx + 0.5, -0.04, z0), (cx + 5.5, 0.04, z1), (0.06, 0.12, 0.3), GLASS)
            for zz in np.arange(z0, z1, 2.0):
                A.box((cx - 3, 0.05, zz), (5, 0.02, 0.06), (0.7, 0.6, 0.3), METAL)
                A.box((cx + 3, 0.05, zz), (5, 0.02, 0.06), (0.7, 0.6, 0.3), METAL)
            A.box((cx, 0, (z0 + z1) / 2), (0.3, 0.3, z1 - z0), (0.7, 0.7, 0.72), METAL)
    for x in (-18, 18):
        F.boxmm((x - 3, 4.8, -0.05), (x + 3, 14, 0.05), (0.95, 0.95, 0.95), GLOSS)
    return G, lights

UPX = (1, 0.0, 0.25)
camera = CamPath([
    (0.0, (-60, 28, 62), (0, 0, 0), 42, (0.6, 1, 0)),
    (3.0, (-30, 22, 52), (0, 0, 0), 44, (0.4, 1, 0)),
    (5.8, (-2, 12, 46), (-3, 0, 0), 50, (1, 0.1, 0)),
    (7.4, (2, 12, 44), (-2, 0, 0), 50, (1, 0.1, 0)),
    (9.0, (1.8, -2.0, 5.5), (0.0, -2.8, -0.2), 64),
    (10.6, (10, 0.2, 6.5), (10, -0.1, -1.0), 66),
    (12.2, (-8, 0.2, 6.5), (-8, 0.0, -1.0), 66),
    (13.8, (-19, 0.2, 6.5), (-19, -0.2, -1.0), 66),
    (15.4, (-28.8, 0.5, 6.5), (-29.4, -0.1, -0.6), 64),
    (17.0, (27.5, 1.2, 7.5), (28.5, -0.2, -0.3), 62),
    (18.8, (30, 9, 26), (32, 1, 0), 55, (0.2, 1, 0)),
    (20.6, (0, 13, 46), (-2, 0, 0), 50, (1, 0.1, 0)),
    (24.0, (58, 26, 58), (0, 0, 0), 42, (-0.6, 1, 0)),
])

def env(t):
    return dict(sky=1, sun=(0.35, 0.55, 0.75), sunCol=(2.5, 2.42, 2.3), zenith=(0, 0, 0), horizon=(0.1, 0.15, 0.25),
                fogCol=(0, 0, 0), fogDen=0.0, ambient=0.35, shadow_center=(0, 0, 0), shadow_radius=42,
                exposure=0.95, sat=1.1, far=5000, near=0.1)

def xforms(t):
    L, R_, o = shell_halves(t, T_OPEN, T_CLOSE, -34, 24.2, pull=2.0)
    a = 0.15 * math.sin(t * 0.25)
    wipe = (BIG,) * 3
    cz = 0.35 + (1 - o) * 4.0
    return {'shellL': L, 'shellR': R_,
            'cupola': (np.eye(4), (-BIG, -BIG, -BIG), (BIG, BIG, cz)),
            'capsule': (np.eye(4), (-BIG, -BIG, -BIG), (BIG, BIG, cz)),
            'arrays': (translate(0, 4.2, 0) @ rot_x(a), *NOCLIP),
            'laptop': (translate(9.8, 0.3 + 0.08 * math.sin(t * 1.3), 0.1) @ rot_y(t * 0.4) @ rot_x(0.3), *NOCLIP)}

def lights(t, L):
    return L

captions = [
    (0.2, 2.9, "What's inside\\Na space station?"),
    (3.1, 7.8, "A home the size of a football pitch,\\N400 km above the Earth.", "28,000 km/h"),
    (8.0, 9.8, "The cupola: seven windows\\Nand the best view in the universe.", "Cupola"),
    (9.8, 11.4, "Labs run experiments that\\Nonly work in zero gravity.", "Science lab"),
    (11.4, 13.0, "Crew sleep standing up,\\Nzipped into bags on the wall.", "Crew quarters"),
    (13.0, 14.6, "Two hours of exercise a day\\Nstop bones and muscles wasting away.", "Gym & galley"),
    (14.6, 16.2, "Spacesuits wait in the airlock\\Nfor the next spacewalk.", "Airlock"),
    (16.2, 17.9, "A docked capsule doubles\\Nas the crew's lifeboat.", "Docking port"),
    (17.9, 20.0, "Solar wings the size of tennis courts\\Npower everything.", "Solar arrays"),
    (20.6, 23.8, "Sixteen sunrises a day…\\Nand no way to open a window."),
]

def sound(sr):
    m = sfx.Mix(DURATION, sr, seed=15)
    m.space(1.0)
    m.pad(65.4, 1.2, chord=(1, 1.5, 2, 2.67))
    m.mech(T_OPEN, T_OPEN + 2.6, 0.6, f=40); m.mech(T_CLOSE, T_CLOSE + 2.4, 0.5, f=40)
    for tc in (9.0, 10.6, 12.2, 13.8, 15.4, 17.0, 18.8, 20.6):
        m.whoosh(tc - 0.5, 1.1, 0.25)
    m.tone(8.0, 18.0, 'hum', 0.6); m.tone(9.8, 11.4, 'beep', 0.6)
    return m.out()
