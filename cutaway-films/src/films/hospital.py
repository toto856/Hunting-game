"""What's inside a hospital? A fictional 8-storey city hospital; its south facade and the ground in front open."""
from common import *
import sound as sfx

SLUG = '08_hospital'
TITLE = "What's inside a hospital?"
DURATION = 24.0
T_OPEN, T_CLOSE = 3.0, 20.6
X0, X1, Z0, ZF = -30.0, 30.0, -12.0, 12.0
FH = 4.2
COOL = (0.85, 0.92, 1.0)
WARM = (1.0, 0.88, 0.72)

def hbed(B, x, y, z, rot=0.0, patient=True, rng=None):
    with B.xf(translate(x, y, z) @ rot_y(rot)):
        B.box((0, 0.55, 0), (1.0, 0.12, 2.1), (0.85, 0.86, 0.88), METAL)
        B.box((0, 0.66, 0.05), (0.95, 0.12, 1.95), (0.95, 0.96, 0.98), FABRIC)
        B.box((0, 0.28, 0), (0.08, 0.5, 1.8), (0.6, 0.6, 0.62), METAL)
        with B.xf(translate(0, 0.85, -0.75) @ rot_x(0.5)):
            B.box((0, 0, 0), (0.9, 0.08, 0.7), (0.95, 0.96, 0.98), FABRIC)
        if patient:
            B.box((0, 0.8, 0.2), (0.6, 0.16, 1.3), (0.55, 0.7, 0.85), FABRIC)
            B.sphere((0, 1.02, -0.65), 0.13, (0.9, 0.75, 0.62), seg=10)
        B.box((0.75, 1.5, -0.9), (0.4, 0.3, 0.06), (0.1, 0.8, 0.4), SCREEN, em=1.8)
        B.cyl((0.75, 0.75, -0.9), 0.03, 1.5, (0.6, 0.6, 0.62), seg=6)

def build():
    rng = np.random.default_rng(51)
    G = {k: Builder() for k in ('fixed', 'interior', 'shellL', 'shellR', 'site', 'heli', 'rotor', 'amb')}
    F, I, S = G['fixed'], G['interior'], G['site']
    lights = []
    fac = (0.9, 0.9, 0.88)
    top = 8 * FH
    # ---- site
    S.boxmm((-600, -0.3, 60), (600, 0.0, 600), (0.32, 0.33, 0.34), CONCRETE)
    S.boxmm((-600, -0.3, -600), (600, 0.0, -40), (0.32, 0.33, 0.34), CONCRETE)
    S.boxmm((-600, -0.3, -40), (-50, 0.0, 60), (0.32, 0.33, 0.34), CONCRETE)
    S.boxmm((50, -0.3, -40), (600, 0.0, 60), (0.32, 0.33, 0.34), CONCRETE)
    S.boxmm((-50, -0.3, -40), (50, 0.0, 12), (0.45, 0.44, 0.42), TILE)
    S.boxmm((-50, -0.3, 12), (X0, 0.0, 60), (0.45, 0.44, 0.42), TILE)
    S.boxmm((X1, -0.3, 12), (50, 0.0, 60), (0.45, 0.44, 0.42), TILE)
    S.boxmm((X0, -0.3, 45), (X1, 0.0, 60), (0.45, 0.44, 0.42), TILE)
    soil = (0.45, 0.33, 0.22)
    S.boxmm((-50, -12, 12), (X0, -0.3, 60), soil, SAND); S.boxmm((X1, -12, 12), (50, -0.3, 60), soil, SAND)
    S.boxmm((X0, -12, 45), (X1, -0.3, 60), soil, SAND)
    S.boxmm((-50, -14, -40), (50, -12, 60), (0.38, 0.3, 0.24), ROCK)
    city_blocks(S, rng, (-60, 60, -50, 60), hmax=45, front_clear=80,
                palette=[(0.75, 0.68, 0.58), (0.6, 0.62, 0.66), (0.82, 0.78, 0.7), (0.55, 0.5, 0.46)])
    S.boxmm((-60, 0.0, 70), (60, 0.2, 250), (0.3, 0.48, 0.2), GRASS)
    for k in range(30):
        tree(S, rng.uniform(-55, 55), 0.2, rng.uniform(80, 240), h=rng.uniform(6, 10))
    A = G['amb']  # ambulance
    A.boxmm((-1.1, 0.4, -3), (1.1, 2.9, 3), (0.97, 0.97, 0.95), GLOSS)
    A.boxmm((-1.12, 1.2, -3), (1.12, 1.5, 3), (0.9, 0.15, 0.1), GLOSS)
    A.boxmm((-1.0, 1.8, 2.2), (1.0, 2.5, 3.02), (0.08, 0.1, 0.12), GLASS)
    A.box((0, 3.0, 2.0), (1.2, 0.15, 0.3), (0.2, 0.4, 1.0), EMIT, em=4)
    for sx in (-1, 1):
        for sz in (-1.8, 1.8):
            A.cyl((sx * 1.0, 0.4, sz), 0.4, 0.3, (0.05, 0.05, 0.05), axis='x', seg=10)
    # ---- structure
    F.boxmm((X0 - 0.4, -8.4, Z0), (X0, top, ZF), fac, FACADE, spec=FH)
    F.boxmm((X1, -8.4, Z0), (X1 + 0.4, top, ZF), fac, FACADE, spec=FH)
    F.boxmm((X0, -8.4, Z0 - 0.4), (X1, top, Z0), fac, FACADE, spec=FH)
    F.boxmm((X0 - 0.5, -9.0, Z0 - 0.5), (X1 + 0.5, -8.4, ZF), (0.55, 0.55, 0.53), CONCRETE)
    for i in range(-1, 9):
        y = i * FH
        F.boxmm((X0, y - 0.35, Z0), (X1, y, ZF - 0.05), (0.8, 0.8, 0.78), CONCRETE)
        slab_edge(F, X0, X1, y, ZF, strip=(0.8, 0.9, 1.0))
    for x in np.linspace(X0 + 0.4, X1 - 0.4, 7):
        F.boxmm((x - 0.3, -8.4, ZF - 0.7), (x + 0.3, top, ZF - 0.1), (0.85, 0.85, 0.83), CONCRETE)
    # floor finishes + ceilings with light panels
    for i in range(-2, 8):
        y = i * FH
        I.box((0, y + 0.02, 0), (59.5, 0.02, 23.5), (0.78, 0.82, 0.8) if i >= 0 else (0.6, 0.6, 0.58), TILE if i >= 0 else CONCRETE)
        I.box((0, y + FH - 0.4, 0), (59.5, 0.04, 23.5), (0.95, 0.95, 0.95))
        for lx in range(-24, 25, 8):
            I.box((lx, y + FH - 0.43, 5), (2.6, 0.03, 0.6), (1, 1, 1), EMIT, em=3)
        # corridor wall at z = -2 with doors
        I.boxmm((X0, y, -2.2), (X1, y + FH - 0.4, -2.0), (0.92, 0.94, 0.95))
        for lx in (-18, 0, 18):
            lights.append(((lx, y + 3.0, 7), 14, COOL if i != 0 else WARM))
    # ---- B2: plant (-8.4)
    y = -2 * FH
    for k in range(3):
        I.boxmm((-26 + k * 8, y, 2), (-20 + k * 8, y + 2.6, 8), (0.25, 0.4, 0.25), METAL)
        I.cyl((-23 + k * 8, y + 3.0, 5), 0.3, 0.8, (0.3, 0.3, 0.3), mat=METAL, seg=8)
    for k in range(4):
        I.cyl((6 + k * 3, y + 1.8, 6), 1.0, 3.6, (0.9, 0.9, 0.92), mat=METAL, seg=18)
        I.cyl((6 + k * 3, y + 3.7, 6), 0.4, 0.3, (0.2, 0.5, 0.9), mat=METAL, seg=12)
    for k in range(4):
        I.boxmm((20 + k * 2.2, y, 3), (21.8 + k * 2.2, y + 1.8, 5), (0.85, 0.85, 0.87), METAL)  # laundry
        I.cyl((20.9 + k * 2.2, y + 1.0, 5.02), 0.5, 0.05, (0.15, 0.2, 0.25), axis='z', seg=16, mat=GLASS)
    pipe_run(I, (X0, y + 3.3, 9), (X1, y + 3.3, 9), 0.25, (0.75, 0.25, 0.15))
    # ---- B1: pharmacy + kitchen (-4.2)
    y = -FH
    for k in range(6):
        shelf(I, -27 + k * 2.6, y, 4.0, w=2.4, h=2.4, d=0.5, col=(0.9, 0.9, 0.92), seed=k)
    I.boxmm((-26, y, 8), (-12, y + 1.0, 9), (0.85, 0.85, 0.87), METAL)
    person(I, -20, y, 9.8, shirt=(0.95, 0.95, 0.97), rot=np.pi)
    for k in range(4):
        I.boxmm((4 + k * 5, y, 3), (8 + k * 5, y + 0.95, 5), (0.78, 0.79, 0.8), METAL)
        I.boxmm((4 + k * 5, y + 1.8, 3), (8 + k * 5, y + 2.6, 3.6), (0.75, 0.76, 0.78), METAL)
        person(I, 6 + k * 5, y, 6, shirt=(0.97, 0.97, 0.97), rot=np.pi)
    # ---- 0: emergency
    y = 0
    I.boxmm((-8, y, 2), (8, y + 1.1, 3.2), (0.2, 0.4, 0.6), GLOSS)
    for k in range(6):
        hbed(I, -26 + k * 3.2, y, 7, patient=k % 3 != 2)
        I.boxmm((-27.6 + k * 3.2, y, 5.2), (-27.5 + k * 3.2, y + 2.4, 10), (0.35, 0.65, 0.7), FABRIC)
    for k in range(5):
        person(I, 12 + k * 3, y, 7 + (k % 2), shirt=(0.2, 0.45, 0.75) if k % 2 else (0.25, 0.6, 0.55), rot=rng.uniform(0, 6))
    for k in range(6):
        I.box((14 + k * 2.4, y + 0.45, 3), (2, 0.08, 0.6), (0.3, 0.4, 0.55))
        person(I, 14 + k * 2.4, y, 3.2, shirt=tuple(rng.uniform(0.2, 0.9, 3)), sit=True, rot=np.pi)
    # ---- 1: maternity / paediatrics
    y = FH
    for k in range(5):
        x = -26 + k * 6
        I.boxmm((x + 2.9, y, -2), (x + 3.0, y + 3.4, ZF - 0.3), (0.98, 0.85, 0.75))
        hbed(I, x, y, 5, patient=True)
        I.box((x + 1.4, y + 0.7, 7.5), (0.6, 0.4, 0.8), (0.95, 0.95, 0.98), GLOSS)  # cot
        I.sphere((x - 1.6, y + 0.5, 9), 0.25, [(0.9, 0.3, 0.3), (0.3, 0.6, 0.9), (0.95, 0.8, 0.2)][k % 3])
    for k in range(4):
        I.box((8 + k * 5, y + 0.35, 7), (2.5, 0.7, 1.2), [(0.95, 0.5, 0.2), (0.3, 0.7, 0.4), (0.3, 0.5, 0.9), (0.9, 0.3, 0.5)][k], GLOSS)
        person(I, 8 + k * 5, y, 9, shirt=(0.9, 0.6, 0.2), h=1.1)
    # ---- 2: laboratories
    y = 2 * FH
    for k in range(4):
        I.boxmm((-27 + k * 7, y, 3), (-21 + k * 7, y + 0.92, 4.2), (0.95, 0.95, 0.97), GLOSS)
        I.boxmm((-27 + k * 7, y + 1.7, 2.2), (-21 + k * 7, y + 2.6, 2.8), (0.9, 0.9, 0.92), METAL)
        for j in range(5):
            I.cyl((-26.4 + k * 7 + j * 1.2, y + 1.05, 3.5), 0.08, 0.25, [(0.3, 0.6, 0.9), (0.9, 0.4, 0.3), (0.4, 0.8, 0.4)][j % 3], seg=8, mat=GLASS)
        person(I, -24 + k * 7, y, 5.2, shirt=(0.97, 0.97, 0.98), rot=np.pi)
    for k in range(3):
        I.boxmm((6 + k * 7, y, 2.5), (10 + k * 7, y + 1.8, 4), (0.8, 0.82, 0.85), METAL)
        I.box((8 + k * 7, y + 1.3, 4.02), (2.6, 0.5, 0.04), (0.2, 0.55, 0.8), SCREEN, em=1.5)
    # ---- 3: imaging (MRI, CT)
    y = 3 * FH
    for k, x in enumerate((-18, 2)):
        I.cyl((x, y + 1.3, 5), 1.6, 2.2, (0.96, 0.96, 0.97), axis='x', seg=32, mat=GLOSS)
        I.cyl((x - 1.12, y + 1.3, 5), 0.7, 0.05, (0.15, 0.15, 0.17), axis='x', seg=24)
        I.cyl((x + 1.12, y + 1.3, 5), 0.7, 0.05, (0.15, 0.15, 0.17), axis='x', seg=24)
        I.box((x + 2.4, y + 0.75, 5), (3.2, 0.2, 0.6), (0.95, 0.95, 0.97), GLOSS)
        I.box((x + 2.4, y + 0.4, 5), (2.4, 0.6, 0.4), (0.85, 0.85, 0.87), GLOSS)
        I.box((x + 2.4, y + 0.95, 5), (1.6, 0.18, 0.45), (0.55, 0.7, 0.85), FABRIC)
        I.boxmm((x + 5.5, y, -2), (x + 5.6, y + 3.4, ZF - 0.3), (0.55, 0.5, 0.2), METAL)
        console(I, x + 8, y, 3.5, w=2.2)
        person(I, x + 8, y, 4.8, shirt=(0.25, 0.6, 0.55), sit=True, rot=np.pi)
    # ---- 4,5: wards
    for i in (4, 5):
        y = i * FH
        for k in range(10):
            x = -27 + k * 6
            hbed(I, x - 1.2, y, 6.0, patient=rng.random() < 0.8)
            hbed(I, x + 1.2, y, 6.0, patient=rng.random() < 0.8)
            if k % 2:
                I.boxmm((x + 2.9, y, -2), (x + 3.0, y + 3.4, ZF - 0.3), (0.85, 0.9, 0.95))
            if rng.random() < 0.5:
                person(I, x, y, 8.6, shirt=tuple(rng.uniform(0.2, 0.9, 3)), rot=np.pi)
        I.boxmm((-2, y, 0.5), (2, y + 1.1, 1.6), (0.6, 0.75, 0.85), GLOSS)  # nurses' station
        person(I, 0, y, 2.2, shirt=(0.2, 0.45, 0.75), rot=np.pi)
    # ---- 6: operating theatres
    y = 6 * FH
    I.box((0, y + 0.03, 0), (59.5, 0.02, 23.5), (0.55, 0.75, 0.72), TILE)
    for k in range(3):
        x = -20 + k * 20
        I.boxmm((x + 8, y, -2), (x + 8.15, y + 3.6, ZF - 0.3), (0.6, 0.78, 0.76))
        I.box((x, y + 0.5, 5), (0.7, 1.0, 0.7), (0.5, 0.52, 0.55), METAL)
        I.box((x, y + 1.05, 5), (0.7, 0.12, 2.1), (0.25, 0.45, 0.5), FABRIC)
        I.box((x, y + 1.2, 5.2), (0.5, 0.15, 1.4), (0.3, 0.55, 0.45), FABRIC)
        for dz in (-0.6, 0.8):
            I.cyl((x + 0.3, y + 3.0, 5 + dz), 0.45, 0.15, (0.9, 0.9, 0.92), seg=16, mat=METAL)
            I.cyl((x + 0.3, y + 2.92, 5 + dz), 0.35, 0.02, (1, 1, 0.95), em=5, seg=16)
        for (px, pz, r) in ((-0.9, 4.5, 1.57), (0.9, 5.5, -1.57), (0.0, 6.6, np.pi)):
            person(I, x + px, y, pz, shirt=(0.3, 0.6, 0.5), rot=r)
        I.box((x + 2.8, y + 1.6, 3.5), (1.2, 0.8, 0.08), (0.1, 0.8, 0.4), SCREEN, em=1.8)
        I.boxmm((x + 2.5, y, 3.3), (x + 3.1, y + 1.2, 3.8), (0.4, 0.42, 0.45), METAL)
        lights.append(((x, y + 2.6, 7), 9, (1.0, 1.0, 0.98)))
    # ---- 7: ICU
    y = 7 * FH
    for k in range(8):
        x = -26 + k * 7.4
        hbed(I, x, y, 5.5, patient=True)
        I.boxmm((x + 3.6, y, 0), (x + 3.7, y + 2.6, ZF - 1), (0.6, 0.75, 0.8), GLASS)
        I.boxmm((x - 2.0, y, 3.8), (x - 1.4, y + 1.6, 4.4), (0.85, 0.86, 0.9), METAL)
        I.box((x - 1.7, y + 1.8, 4.1), (0.5, 0.4, 0.06), (0.1, 0.8, 0.4), SCREEN, em=2)
    # ---- roof: helipad + plant
    F.cyl((10, top + 0.7, 0), 9, 0.6, (0.25, 0.28, 0.27), seg=8)
    F.cyl((10, top + 1.02, 0), 7.5, 0.04, (0.95, 0.95, 0.95), seg=40)
    F.cyl((10, top + 1.04, 0), 7.0, 0.04, (0.25, 0.28, 0.27), seg=40)
    for (cx, cz, sx, sz) in ((10, -1.2, 3.5, 0.5), (10, 1.2, 3.5, 0.5), (10, 0, 0.5, 2.4)):
        F.box((cx, top + 1.06, cz), (sx, 0.04, sz), (0.95, 0.95, 0.95))
    F.boxmm((-26, top, -8), (-10, top + 3, 4), (0.7, 0.72, 0.74), METAL)
    for k in range(4):
        F.cyl((-23 + k * 4, top + 3.4, -2), 1.3, 0.8, (0.3, 0.3, 0.32), mat=METAL, seg=14)
    H = G['heli']
    H.sphere((0, 1.6, 0), 1.6, (0.9, 0.15, 0.12), seg=18, sy=0.9, mat=GLOSS)
    H.box((-4, 1.8, 0), (6, 0.6, 0.5), (0.95, 0.95, 0.95), GLOSS)
    H.box((-6.8, 2.6, 0), (1.2, 1.6, 0.15), (0.9, 0.15, 0.12), GLOSS)
    H.box((1.0, 1.9, 0), (1.6, 1.0, 2.6), (0.08, 0.1, 0.12), GLASS)
    H.box((0, 0.25, 1.1), (4, 0.1, 0.1), (0.2, 0.2, 0.2)); H.box((0, 0.25, -1.1), (4, 0.1, 0.1), (0.2, 0.2, 0.2))
    G['rotor'].box((0, 0, 0), (12, 0.08, 0.4), (0.15, 0.15, 0.17))
    G['rotor'].box((0, 0, 0), (0.4, 0.08, 12), (0.15, 0.15, 0.17))
    # sign
    F.box((0, top + 2.4, ZF - 1), (4.0, 3.0, 0.3), (0.1, 0.3, 0.75), GLOSS)
    F.box((-0.7, top + 2.4, ZF - 0.84), (0.4, 2.2, 0.02), (1, 1, 1), EMIT, em=2)
    F.box((0.7, top + 2.4, ZF - 0.84), (0.4, 2.2, 0.02), (1, 1, 1), EMIT, em=2)
    F.box((0, top + 2.4, ZF - 0.84), (1.4, 0.35, 0.02), (1, 1, 1), EMIT, em=2)
    # ---- shell
    for side, B in (('L', G['shellL']), ('R', G['shellR'])):
        xa, xb = (X0, 0.0) if side == 'L' else (0.0, X1)
        B.boxmm((xa, FH, ZF - 0.4), (xb, top, ZF), fac, FACADE, spec=FH)
        B.boxmm((xa, 0, ZF - 0.45), (xb, FH, ZF), (0.5, 0.62, 0.68), GLASS)
        for k in range(8):
            B.box(((xa + xb) / 2, k * FH + 0.2, ZF + 0.06), (xb - xa, 0.4, 0.12), (0.2, 0.45, 0.75) if k == 1 else (0.95, 0.95, 0.95), GLOSS)
        B.boxmm((xa, -0.3, ZF), (xb, 0.0, 45), (0.45, 0.44, 0.42), TILE)
        B.boxmm((xa, -12, ZF - 0.4), (xb, -0.3, 45), soil, SAND)
    G['shellR'].boxmm((8, 0, ZF), (22, 4.0, 20), (0.92, 0.92, 0.9), GLOSS)  # entrance canopy
    return G, lights

camera = CamPath([
    (0.0, (95, 95, 115), (0, 14, 0), 42),
    (3.0, (60, 72, 125), (0, 14, 0), 44),
    (5.8, (30, 30, 120), (0, 12, 0), 46),
    (7.4, (25, 28, 118), (-2, 12, 0), 46),
    (9.0, (14, 38, 30), (10, 34.5, 0), 60),
    (10.6, (-8, 31.7, 32), (-6, 30.2, 2), 60),
    (12.2, (-2, 27.5, 32), (0, 26, 2), 60),
    (13.8, (-10, 15.2, 31), (-8, 13.6, 2), 60),
    (15.4, (-14, 10.8, 31), (-12, 9.4, 2), 60),
    (17.0, (-12, 2.6, 32), (-8, 1.2, 2), 60),
    (18.6, (-6, -1.8, 34), (-5, -4.2, 2), 62),
    (20.4, (-28, 30, 122), (0, 12, 0), 46),
    (24.0, (-95, 95, 115), (0, 14, 0), 42),
])

def env(t):
    return dict(sky=0, sun=(-0.4, 0.62, 0.68), sunCol=(3.1, 2.85, 2.5), zenith=(0.18, 0.4, 0.8), horizon=(0.7, 0.78, 0.88),
                fogCol=(0.68, 0.75, 0.85), fogDen=0.0011, ambient=0.6, shadow_center=(0, 14, 0), shadow_radius=70,
                exposure=0.86, sat=1.15, far=3000)

def xforms(t):
    L, R, o = shell_halves(t, T_OPEN, T_CLOSE, X0, X1, pull=2.6)
    u = ramp(t, 0.0, 6.0)
    return {'shellL': L, 'shellR': R,
            'heli': (translate(10, 8 * FH + 1.06, 0) @ rot_y(0.8), *NOCLIP),
            'rotor': (translate(10, 8 * FH + 1.06 + 3.4, 0) @ rot_y(t * 1.2), *NOCLIP),
            'amb': (translate(15, 0, 30 - 10 * u) @ rot_y(np.pi), *NOCLIP)}

def lights(t, L):
    return L

captions = [
    (0.2, 2.9, "What's inside\\Na hospital?"),
    (3.1, 7.8, "Eight floors, one goal:\\Nkeeping 400 patients alive.", "City hospital"),
    (8.0, 9.8, "Critical patients arrive by air,\\Nright on the roof.", "Helipad"),
    (9.8, 11.4, "Intensive care: every bed watched\\Nby monitors, 24/7.", "ICU"),
    (11.4, 13.0, "Operating theatres, placed close\\Nto intensive care on purpose.", "Surgery"),
    (13.0, 14.6, "MRI magnets are thousands of times\\Nstronger than the Earth's field.", "Imaging"),
    (14.6, 16.2, "Labs test thousands\\Nof samples a day.", "Laboratories"),
    (16.2, 17.8, "The emergency department\\Nnever closes.", "Emergency"),
    (17.8, 20.2, "Below ground: pharmacy, kitchens,\\Nlaundry and backup power.", "Basement"),
    (20.4, 23.8, "From outside,\\Nyou'd never guess."),
]

def sound(sr):
    m = sfx.Mix(DURATION, sr, seed=18)
    m.city(0.7)
    m.pad(103.8, 0.9, chord=(1, 1.26, 1.5, 1.89))
    m.mech(T_OPEN, T_OPEN + 2.6, 0.9); m.mech(T_CLOSE, T_CLOSE + 2.4, 0.8)
    for tc in (9.0, 10.6, 12.2, 13.8, 15.4, 17.0, 18.6, 20.4):
        m.whoosh(tc - 0.5, 1.1, 0.35)
    chop = np.sin(2 * np.pi * 16 * m.t) > 0.6
    m.add(sfx._lowp(m.noise(), sr, 300) * chop * m.env(7.8, 10.0, 0.4, 0.5) * 0.7, 1.0)
    m.tone(9.8, 13.0, 'beep', 0.9); m.tone(13.0, 14.6, 'machine', 0.4); m.tone(14.6, 16.2, 'hum', 0.5)
    m.tone(16.2, 17.9, 'murmur', 0.7); m.tone(17.8, 20.3, 'machine', 0.6)
    return m.out()
