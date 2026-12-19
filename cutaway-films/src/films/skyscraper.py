"""What's inside a skyscraper? A fictional 30-storey tower, 32 x 24 m, cut along its south facade."""
from common import *
import sound as sfx

SLUG = '01_skyscraper'
TITLE = "What's inside a skyscraper?"
DURATION = 25.0
X0, X1, Z0, ZF = -16.0, 16.0, -12.0, 12.0
FH = 4.0
T_OPEN, T_CLOSE = 3.0, 22.0

WARM = (1.0, 0.86, 0.68)
COOL = (0.75, 0.85, 1.0)

def office_floor(B, y, rng, lights):
    B.box((0, y + 0.01, 0), (31, 0.02, 23), (0.42, 0.44, 0.47), FABRIC)  # carpet
    for row in range(4):
        z = 7.5 - row * 3.6
        for col in range(5):
            x = -12 + col * 5.2
            if -6.5 < x < 6.5 and z < -3: continue
            if -2 < x < 4 and z < 5: continue
            desk(B, x - 0.85, y, z, w=1.5, top=(0.9, 0.9, 0.88))
            desk(B, x + 0.85, y, z, w=1.5, top=(0.9, 0.9, 0.88))
            if rng.random() < 0.55:
                person(B, x + rng.choice([-0.85, 0.85]), y, z + 0.75, shirt=tuple(rng.uniform(0.15, 0.85, 3)), sit=True, rot=np.pi)
    # meeting room with glass partitions
    B.box((12.5, y + 0.74, -8), (4.2, 0.05, 1.6), (0.3, 0.2, 0.14), WOOD)
    B.box((10.2, y + 1.6, -8), (0.05, 3.2, 7.5), (0.55, 0.7, 0.75), GLASS)
    for k in range(3):
        plant(B, -14.5, y, 9 - k * 7, h=1.1)
    B.box((0, y + FH - 0.38, 0), (31, 0.04, 23), (0.92, 0.92, 0.9))  # ceiling
    for lx in (-10, 0, 10):
        for lz in (-6, 2, 9):
            B.box((lx, y + FH - 0.41, lz), (3.0, 0.03, 0.6), (1, 0.97, 0.9), EMIT, em=3.0)
    lights.append(((0, y + 3.0, 6), 16, (0.55, 0.52, 0.48)))

def build():
    rng = np.random.default_rng(7)
    G = {k: Builder() for k in ('fixed', 'interior', 'shellL', 'shellR', 'lift0', 'lift1', 'lift2', 'site')}
    F, I, S = G['fixed'], G['interior'], G['site']
    lights = []
    # ---------------- site & city
    S.boxmm((-600, -0.3, -600), (600, 0.0, -40), (0.3, 0.31, 0.32), CONCRETE)
    S.boxmm((-600, -0.3, -40), (-60, 0.0, 12), (0.3, 0.31, 0.32), CONCRETE)
    S.boxmm((60, -0.3, -40), (600, 0.0, 12), (0.3, 0.31, 0.32), CONCRETE)
    # streets & plaza around (keep the trench rectangle x[-60,60] z[12,30] open)
    S.boxmm((-600, -0.3, 55), (600, 0.0, 600), (0.3, 0.31, 0.32), CONCRETE)
    S.boxmm((-600, -0.3, 12), (-60, 0.0, 55), (0.3, 0.31, 0.32), CONCRETE)
    S.boxmm((60, -0.3, 12), (600, 0.0, 55), (0.3, 0.31, 0.32), CONCRETE)
    S.boxmm((-60, -0.3, 12), (-16, 0.0, 55), (0.5, 0.49, 0.47), TILE)
    S.boxmm((16, -0.3, 12), (60, 0.0, 55), (0.5, 0.49, 0.47), TILE)
    S.boxmm((-16, -0.3, 45), (16, 0.0, 55), (0.5, 0.49, 0.47), TILE)
    S.boxmm((-60, -0.3, -40), (60, 0.0, 12), (0.5, 0.49, 0.47), TILE)
    soil = (0.45, 0.33, 0.22)
    S.boxmm((-60, -30, 12), (-16, -0.3, 55), soil, SAND)
    S.boxmm((16, -30, 12), (60, -0.3, 55), soil, SAND)
    S.boxmm((-60, -30, 45), (60, -0.3, 55), soil, SAND)
    S.boxmm((-60, -32, -40), (60, -28, 55), (0.38, 0.3, 0.24), ROCK)
    S.boxmm((-16, -28, -12), (16, -13.5, 11.0), soil, SAND)
    for px in np.linspace(-13, 13, 6):
        S.cyl((px, -20.75, 10.6), 0.7, 14.5, (0.62, 0.62, 0.6), mat=CONCRETE)
    city_blocks(S, rng, (-40, 40, -40, 40), front_clear=70)
    S.boxmm((-60, 0.0, 60), (60, 0.25, 300), (0.32, 0.5, 0.22), GRASS)
    for k in range(40):
        tree(S, rng.uniform(-55, 55), 0.25, rng.uniform(70, 290), h=rng.uniform(6, 10))
    for k in range(14):
        car(S, rng.uniform(-200, 200), 0, rng.choice([58.0, 62.0]), rot=np.pi / 2, col=tuple(rng.uniform(0.1, 0.9, 3)))
        car(S, rng.choice([-22.0, 22.0]) + rng.choice([-30.0, 30.0]), 0, rng.uniform(-200, -40), col=tuple(rng.uniform(0.1, 0.9, 3)))
    for k in range(10):
        tree(S, -55 + k * 11, 0, 50, h=7)
    # ---------------- structure
    fac = (0.82, 0.84, 0.86)
    F.boxmm((X0 - 0.4, 0, Z0), (X0, 120, ZF), fac, FACADE, spec=FH)
    F.boxmm((X1, 0, Z0), (X1 + 0.4, 120, ZF), fac, FACADE, spec=FH)
    F.boxmm((X0, 0, Z0 - 0.4), (X1, 120, Z0), fac, FACADE, spec=FH)
    for x in (X0 - 0.2, X1 + 0.2):  # corner fins
        F.box((x, 63, ZF - 0.2), (0.9, 126, 0.9), (0.9, 0.9, 0.92), GLOSS)
    # crown and mast
    F.boxmm((X0 + 3, 120, Z0 + 3), (X1 - 3, 128, ZF - 3), (0.9, 0.9, 0.92), GLOSS)
    F.cyl((0, 140, -2), 0.5, 24, (0.8, 0.8, 0.82), mat=METAL, r2=0.15)
    F.sphere((0, 152.2, -2), 0.35, (1, 0.2, 0.1), em=4)
    # basement walls
    F.boxmm((X0 - 0.5, -13.5, Z0 - 0.5), (X0, 0, ZF), (0.6, 0.6, 0.58), CONCRETE)
    F.boxmm((X1, -13.5, Z0 - 0.5), (X1 + 0.5, 0, ZF), (0.6, 0.6, 0.58), CONCRETE)
    F.boxmm((X0, -13.5, Z0 - 0.5), (X1, 0, Z0), (0.6, 0.6, 0.58), CONCRETE)
    F.boxmm((X0 - 0.5, -13.5, Z0 - 0.5), (X1 + 0.5, -12, ZF), (0.55, 0.55, 0.53), CONCRETE)  # raft
    # slabs
    levels = [-8, -4, 0] + [8 + 4 * i for i in range(28) if 8 + 4 * i not in (84, 104, 112, 116)] + [120]
    for y in levels:
        F.boxmm((X0, y - 0.35, Z0), (X1, y, ZF - 0.05), (0.78, 0.78, 0.76), CONCRETE)
        slab_edge(F, X0, X1, y, ZF)
    F.boxmm((X0, -12, Z0), (X1, -11.9, ZF), (0.5, 0.5, 0.5), CONCRETE)
    # columns line at the cut
    for x in np.linspace(X0 + 0.4, X1 - 0.4, 5):
        F.boxmm((x - 0.3, -12, ZF - 0.7), (x + 0.3, 120, ZF - 0.1), (0.7, 0.7, 0.68), CONCRETE)
    # core: shafts open to the section at z=-5
    for x in (-6.2, -2.1, 2.1, 6.2):
        F.boxmm((x - 0.25, -12, Z0), (x + 0.25, 120, -5.0), (0.66, 0.66, 0.64), CONCRETE)
    for k, x in enumerate((-4.15, 0, 4.15)):
        for y in range(-12, 120, 4):
            F.box((x, y + 0.1, -5.2), (3.9, 0.2, 0.15), (0.3, 0.3, 0.32), METAL)  # shaft rails / doors line
        F.box((x - 1.4, 54, -11.4), (0.12, 132, 0.12), (0.4, 0.4, 0.42), METAL)
        F.box((x + 1.4, 54, -11.4), (0.12, 132, 0.12), (0.4, 0.4, 0.42), METAL)
    for k in range(3):
        L = G[f'lift{k}']
        L.box((0, 1.4, -8.5), (3.3, 2.8, 5.0), (0.85, 0.75, 0.55), METAL)
        L.box((0, 1.4, -5.9), (3.0, 2.5, 0.1), (1.0, 0.9, 0.7), EMIT, em=1.6)
        L.cyl((0, 20, -8.5), 0.05, 34, (0.2, 0.2, 0.2), seg=6)
        person(L, -0.6, 0, -7.0, shirt=(0.7, 0.2, 0.2)); person(L, 0.7, 0, -7.3, shirt=(0.2, 0.4, 0.7))
    # ---------------- interiors
    # B3 plant: pumps and tanks
    for k, x in enumerate((-12, -8.5)):
        I.cyl((x, -10.0, 4), 1.6, 3.6, (0.3, 0.45, 0.6), mat=METAL)
    I.boxmm((8, -12, 2), (14.5, -9.5, 9), (0.25, 0.4, 0.25), METAL)  # generator
    I.boxmm((8.5, -9.5, 3), (14, -9.2, 8), (0.18, 0.18, 0.2), METAL)
    pipe_run(I, (-15, -8.9, 8), (15, -8.9, 8), 0.25, (0.7, 0.2, 0.15))
    pipe_run(I, (-15, -9.3, 6), (15, -9.3, 6), 0.18, (0.2, 0.5, 0.7))
    lights.append(((0, -9.5, 6), 16, (0.5, 0.55, 0.6)))
    # B1/B2 parking
    for y in (-8, -4):
        I.box((0, y + 0.01, 0), (31, 0.02, 23), (0.4, 0.4, 0.42), CONCRETE)
        for i in range(6):
            I.box((-13 + i * 3, y + 0.02, 6.5), (0.12, 0.01, 5), (0.95, 0.95, 0.9))
            if rng.random() < 0.8:
                car(I, -11.5 + i * 3, y, 6.5, col=tuple(rng.uniform(0.1, 0.9, 3)))
        for i in range(4):
            car(I, 9 + (i % 2) * 3, y, 0 - (i // 2) * 5, col=tuple(rng.uniform(0.1, 0.9, 3)))
        for k in range(4):
            I.box((-12 + k * 8, y + 3.55, 3), (2.5, 0.05, 0.3), (1, 1, 0.95), EMIT, em=3)
        lights.append(((0, y + 3, 5), 14, (0.45, 0.48, 0.5)))
    # lobby (double height 0-8)
    I.box((0, 0.01, 1), (31, 0.02, 21.5), (0.86, 0.84, 0.8), TILE)
    I.boxmm((-5, 0, 2), (5, 1.1, 3.2), (0.22, 0.18, 0.15), WOOD)  # reception
    I.boxmm((-5, 1.1, 2), (5, 1.16, 3.4), (0.9, 0.88, 0.85), GLOSS)
    I.boxmm((-7, 0, -4.8), (7, 7.6, -4.6), (0.75, 0.6, 0.42), WOOD)  # feature wall
    for k, x in enumerate((-12, 12)):
        plant(I, x, 0, 9, h=2.2); plant(I, x, 0, 4, h=1.6)
    for k in range(9):
        person(I, rng.uniform(-14, 14), 0, rng.uniform(4, 10.5), shirt=tuple(rng.uniform(0.1, 0.9, 3)), rot=rng.uniform(0, 6))
    # mezzanine + escalator
    I.boxmm((-15.8, 3.7, -4.5), (-7, 4.0, 10), (0.8, 0.8, 0.78), CONCRETE)
    I.boxmm((-7, 4.0, -4.5), (-6.9, 5.0, 10), (0.6, 0.75, 0.8), GLASS)
    with I.xf(translate(-3.5, 0, 6) @ rot_z(0.62)):
        I.box((0, 0, 0), (7.5, 0.4, 1.3), (0.5, 0.5, 0.55), METAL)
        I.box((0, 0.55, 0.65), (7.5, 0.7, 0.08), (0.6, 0.75, 0.8), GLASS)
    sofa(I, -12, 4.0, 6, w=2.4, col=(0.25, 0.3, 0.38))
    I.box((0, 7.55, 1), (31, 0.05, 21.5), (0.95, 0.95, 0.93))
    for lx in range(-12, 13, 6):
        I.cyl((lx, 6.6, 5), 0.6, 0.15, (1, 0.9, 0.7), em=4, seg=14)
        I.cyl((lx, 7.1, 5), 0.02, 0.9, (0.2, 0.2, 0.2), seg=4)
    lights += [((-6, 5, 6), 18, WARM), ((6, 5, 6), 18, WARM)]
    # office floors
    for y in [8 + 4 * i for i in range(8)] + [48 + 4 * i for i in range(8)]:
        office_floor(I, y, rng, lights)
    # mechanical floor 40-48 (slab at 44 kept): chillers + ducts
    for y in (40, 44):
        I.box((0, y + 0.01, 0), (31, 0.02, 23), (0.45, 0.5, 0.48), CONCRETE)
        for k in range(4):
            x = -12 + k * 8
            I.boxmm((x - 3, y, 1), (x + 3, y + 2.2, 7), (0.2, 0.45, 0.62) if y == 40 else (0.78, 0.78, 0.8), METAL)
            I.cyl((x, y + 2.6, 4), 0.9, 0.8, (0.3, 0.3, 0.32), mat=METAL)
            pipe_run(I, (x - 2, y + 0.5, 7.5), (x - 2, y + 3.4, 7.5), 0.2, (0.15, 0.55, 0.3))
        pipe_run(I, (-15.5, y + 3.3, 9.5), (15.5, y + 3.3, 9.5), 0.35, (0.7, 0.7, 0.72))
        pipe_run(I, (-15.5, y + 3.0, 8.2), (15.5, y + 3.0, 8.2), 0.22, (0.75, 0.3, 0.15))
        I.boxmm((-15.5, y + 3.0, -2), (15.5, y + 3.6, 0.2), (0.7, 0.7, 0.72), METAL)
        lights.append(((0, y + 3, 6), 16, (0.55, 0.65, 0.7)))
    # sky garden 80-88
    I.box((0, 80.15, 1), (31, 0.3, 21.5), (0.3, 0.5, 0.2), GRASS)
    for k in range(7):
        tree(I, -13 + k * 4.4, 80.3, rng.uniform(-1, 8), h=rng.uniform(4.5, 6.5))
    I.box((0, 80.35, 9.5), (14, 0.15, 1.6), (0.15, 0.3, 0.35), WATER)
    I.boxmm((-7.2, 80.1, 8.6), (7.2, 80.5, 8.7), (0.7, 0.7, 0.68), CONCRETE)
    for k in range(4):
        I.box((-10 + k * 7, 80.75, 6), (2, 0.1, 0.6), (0.5, 0.35, 0.2), WOOD)
        person(I, -10 + k * 7 + 0.4, 80.3, 6.3, shirt=tuple(rng.uniform(0.2, 0.9, 3)), sit=True, rot=np.pi)
    lights += [((0, 86, 6), 18, (0.6, 0.6, 0.55))]
    # hotel floors 88-100
    for y in (88, 92, 96):
        I.box((0, y + 0.01, 0), (31, 0.02, 23), (0.55, 0.42, 0.32), FABRIC)
        for k in range(4):
            x = -12 + k * 8
            I.boxmm((x + 3.9, y, -4), (x + 4.1, y + 3.6, ZF - 0.2), (0.85, 0.82, 0.76))
            bed(I, x, y, 3.0, rot=0, w=1.8, l=2.1)
            I.box((x - 2.5, y + 0.4, 7), (0.6, 0.8, 0.6), (0.3, 0.22, 0.15), WOOD)
            I.box((x + 2, y + 1.8, -3.5), (1.4, 0.8, 0.05), (0.1, 0.1, 0.1), SCREEN, em=0.6)
            I.cyl((x - 2.5, y + 1.1, 7), 0.18, 0.4, (1, 0.85, 0.6), em=3, seg=10)
        I.box((0, y + 3.62, 0), (31, 0.04, 23), (0.95, 0.93, 0.9))
        lights.append(((0, y + 2.5, 6), 16, WARM))
    # penthouse 100-108 with indoor pool
    I.box((0, 100.01, 1), (31, 0.02, 21.5), (0.9, 0.88, 0.84), TILE)
    I.boxmm((-15.6, 100, -4), (-3, 100.5, 10), (0.85, 0.85, 0.82), TILE)
    I.boxmm((-15, 100.0, -3.4), (-3.6, 100.45, 9.4), (0.05, 0.45, 0.55), WATER)
    sofa(I, 5, 100, 6, w=3.0, col=(0.9, 0.88, 0.82)); sofa(I, 9.2, 100, 3.8, rot=-np.pi / 2, w=2.2, col=(0.9, 0.88, 0.82))
    I.box((6.5, 100.25, 3.5), (1.6, 0.5, 1.2), (0.2, 0.15, 0.12), WOOD)
    table_chairs(I, 11, 100, -2.5, n=6, r=0.9, top=(0.25, 0.17, 0.12))
    I.boxmm((-1.5, 103.8, -4), (15.6, 104.1, 0.5), (0.85, 0.85, 0.82), CONCRETE)  # upper gallery
    bed(I, 6, 104.1, -2.2, rot=np.pi / 2, w=2.0, l=2.2)
    for x in (0, 14):
        I.cyl((x, 106.5, 2), 0.02, 3, (0.3, 0.3, 0.3), seg=4)
        I.sphere((x, 105, 2), 0.5, (1, 0.9, 0.7), em=3)
    person(I, 4, 100, 3.5, shirt=(0.9, 0.9, 0.9)); person(I, -6, 100.4, 9.9, shirt=(0.2, 0.2, 0.25))
    lights += [((4, 105, 5), 18, WARM), ((-9, 104, 5), 14, (0.7, 0.8, 0.85))]
    # tuned mass damper 108-120
    I.box((0, 108.01, 0), (31, 0.02, 23), (0.5, 0.5, 0.5), CONCRETE)
    for (dx, dz) in ((-3, -3), (3, -3), (-3, 3), (3, 3)):
        I.cyl((dx, 116, dz + 2), 0.12, 7.5, (0.2, 0.2, 0.22), seg=6, mat=METAL)
    I.boxmm((-5, 119.4, -3), (5, 119.8, 7), (0.6, 0.15, 0.1), METAL)
    I.boxmm((-14, 108, 0), (-9, 113, 7), (0.6, 0.6, 0.62), METAL)
    I.boxmm((9, 108, 0), (14, 113, 7), (0.6, 0.6, 0.62), METAL)
    G['damper'] = Builder()
    G['damper'].sphere((0, 112.5, 2), 3.4, (0.9, 0.68, 0.18), seg=36, mat=METAL, spec=0.9)
    G['damper'].cyl((0, 112.5, 2), 3.55, 0.25, (0.25, 0.25, 0.27), seg=36, mat=METAL)
    for k in range(8):
        a = k * np.pi / 4
        G['damper'].cyl((4.3 * np.cos(a), 111.6, 2 + 4.3 * np.sin(a)), 0.22, 1.6, (0.85, 0.85, 0.2), seg=10, mat=METAL)
    lights += [((0, 117, 8), 18, (0.8, 0.75, 0.65))]
    # roof helipad
    F.cyl((0, 128.05, -2), 7, 0.1, (0.25, 0.27, 0.28), seg=40)
    F.cyl((0, 128.12, -2), 6.2, 0.05, (0.95, 0.95, 0.95), seg=40)
    F.cyl((0, 128.14, -2), 5.6, 0.05, (0.25, 0.27, 0.28), seg=40)
    for (cx, cz, sx, sz) in ((-1.4, -2, 0.5, 4), (1.4, -2, 0.5, 4), (0, -2, 2.4, 0.5)):
        F.box((cx, 128.17, cz), (sx, 0.04, sz), (0.95, 0.95, 0.95))
    # ---------------- shell: front facade + street/soil section in front of the basement
    for side, B in (('L', G['shellL']), ('R', G['shellR'])):
        xa, xb = (X0, 0.0) if side == 'L' else (0.0, X1)
        B.boxmm((xa, 0, ZF - 0.4), (xb, 120, ZF), fac, FACADE, spec=FH)
        B.boxmm((xa, 0, ZF - 0.45), (xb, 8, ZF), (0.55, 0.65, 0.7), GLASS)  # lobby glazing
        B.boxmm((xa, -0.3, ZF), (xb, 0.0, 45), (0.5, 0.49, 0.47), TILE)
        B.boxmm((xa, -28, ZF - 0.4), (xb, -0.3, 45), soil, SAND)
        for k in range(30):  # spandrel bands
            B.box(((xa + xb) / 2, 8 + k * 4 + 0.15, ZF + 0.05), (xb - xa, 0.5, 0.1), (0.88, 0.88, 0.9), GLOSS)
    return G, lights

camera = CamPath([
    (0.0, (110, 165, 150), (0, 62, 0), 40),
    (3.0, (70, 120, 175), (0, 60, 0), 41),
    (6.0, (12, 62, 225), (0, 52, 0), 42),
    (7.6, (2, 62, 222), (0, 50, 0), 42),
    (9.2, (9, 117, 33), (0, 113.5, 2), 58),
    (10.8, (-5, 104, 29), (-1, 102.5, 2), 60),
    (12.3, (5, 85, 30), (0, 83, 2), 60),
    (13.8, (-4, 74, 31), (0, 71, 0), 60),
    (15.4, (0.3, 59.5, 24), (0, 58.5, -8), 58),
    (17.0, (7, 45, 27), (2, 43.5, 2), 60),
    (18.7, (-6, 6.5, 30), (0, 3.5, 2), 60),
    (20.4, (3, -4, 36), (0, -8, 3), 62),
    (22.6, (-35, 55, 240), (0, 52, 0), 42),
    (25.0, (-110, 160, 150), (0, 62, 0), 40),
])

def env(t):
    return dict(sky=0, sun=(-0.45, 0.62, 0.62), sunCol=(3.3, 2.95, 2.5), zenith=(0.16, 0.36, 0.78), horizon=(0.62, 0.74, 0.88),
                fogCol=(0.62, 0.72, 0.84), fogDen=0.0008, ambient=0.55, shadow_center=(0, 55, 0), shadow_radius=110,
                exposure=0.9, sat=1.2, far=3000)

def xforms(t):
    L, R, o = shell_halves(t, T_OPEN, T_CLOSE, X0, X1, pull=2.6)
    X = {'shellL': L, 'shellR': R}
    for k, (ph, sp) in enumerate(((0.0, 1.0), (2.0, 0.8), (4.3, 1.2))):
        y = -12 + (np.sin(t * 0.22 * sp + ph) * 0.5 + 0.5) * 128
        if k == 1:
            y = -12 + (56 + 12 + (t - 15.4) * 8) % 128
        X[f'lift{k}'] = (translate((-4.15, 0, 4.15)[k], y, 0), *NOCLIP)
    sw = 0.25 * np.sin(t * 1.3)
    X['damper'] = (translate(sw, 0, 0), *NOCLIP)
    return X

def lights(t, L):
    return L

captions = [
    (0.2, 2.9, "What's inside\\Na skyscraper?"),
    (3.1, 6.6, "The glass skin is only 30 cm thick.\\NBehind it: a whole vertical city.", "30 floors · 128 m"),
    (7.6, 10.1, "At the top, a 600-tonne steel pendulum\\Nswings against the wind to stop the sway.", "Tuned mass damper"),
    (10.1, 11.7, "Penthouse: two floors and a private pool,\\N100 m above the street.", "Penthouse"),
    (11.7, 13.2, "Sky gardens bring real trees\\Nhalfway up the tower.", "Sky garden"),
    (13.2, 14.8, "Most floors are open-plan offices,\\Naround 150 desks each.", "Offices"),
    (14.8, 16.4, "Down the middle, lifts race up\\Nthe concrete core at 10 m per second.", "Elevator core"),
    (16.4, 18.0, "A hidden plant floor keeps\\Nthe whole tower cool.", "Mechanical floor"),
    (18.0, 19.6, "The lobby: one entrance\\Nfor 5,000 people a day.", "Lobby"),
    (19.6, 21.9, "Underground: parking, pumps, generators,\\Nand piles driven deep into rock.", "Foundations"),
    (22.2, 24.8, "Close the facade…\\Nand it's just another tower."),
]

def sound(sr):
    m = sfx.Mix(DURATION, sr, seed=11)
    m.city(0.8)
    m.pad(98.0, 1.0)
    m.mech(T_OPEN, T_OPEN + 2.6, 0.9)
    m.mech(T_CLOSE, T_CLOSE + 2.4, 0.8)
    for tc in (9.2, 10.8, 12.3, 13.8, 15.4, 17.0, 18.7, 20.4, 22.6):
        m.whoosh(tc - 0.5, 1.1, 0.35)
    m.tone(7.8, 10.2, 'hum', 0.4); m.tone(10.2, 12.0, 'water', 0.6); m.tone(13.0, 15.0, 'murmur', 0.5)
    m.tone(16.2, 18.2, 'machine', 0.7); m.tone(18.0, 19.8, 'murmur', 0.8); m.tone(19.6, 22.0, 'echo', 0.6)
    return m.out()
