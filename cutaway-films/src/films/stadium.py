"""What's inside a stadium? A fictional 60,000-seat football stadium; the main stand's facade and the plaza in front open."""
from common import *
import sound as sfx

SLUG = '04_stadium'
TITLE = "What's inside a stadium?"
DURATION = 24.0
T_OPEN, T_CLOSE = 3.0, 20.6
SX = 60.0          # main stand half length
ZF = 73.0          # main stand facade
WARM = (1.0, 0.85, 0.65)

def tiers(B, rng, length, crowd=True, team=((0.75, 0.1, 0.12), (0.95, 0.95, 0.95))):
    """Stand profile in local coords: x along the pitch side, +z away from the pitch, y up. Pitch edge at z=0."""
    rows = []
    for k in range(22):   # lower tier
        rows.append((2 + k * 0.85, 0.6 + k * 0.48, 0.85))
    for k in range(20):   # upper tier
        rows.append((19.5 + k * 0.82, 15.5 + k * 0.64, 0.82))
    for i, (z, y, d) in enumerate(rows):
        if i < 22:
            B.box((0, y / 2, z + d / 2), (length, y, d), (0.62, 0.62, 0.6), CONCRETE)
        else:
            B.box((0, y - 0.45, z + d / 2), (length, 0.9, d), (0.62, 0.62, 0.6), CONCRETE)
        B.box((0, y + 0.2, z + d * 0.7), (length, 0.4, 0.12), team[0] if int(z) % 9 < 6 else team[1])
    # front walls and VIP glass band between tiers
    B.box((0, 0.6, 1.8), (length, 1.2, 0.2), (0.15, 0.15, 0.16))
    B.box((0, 14.2, 19.2), (length, 2.6, 0.2), (0.12, 0.17, 0.22), GLASS)
    if crowd:
        P = []
        for (z, y, d) in rows:
            n = int(length / 0.62)
            xs = -length / 2 + (np.arange(n) + 0.5) * 0.62
            keep = rng.random(n) < 0.82
            for x in xs[keep]:
                c = team[0] if rng.random() < 0.6 else tuple(rng.uniform(0.1, 0.95, 3))
                B.box((x, y + 0.75, z + d * 0.55), (0.44, 0.75, 0.32), c)
    return rows

def build():
    rng = np.random.default_rng(9)
    G = {k: Builder() for k in ('fixed', 'stands', 'interior', 'shellL', 'shellR', 'site', 'players')}
    F, I, S, ST = G['fixed'], G['interior'], G['site'], G['stands']
    lights = []
    # ---- pitch
    S.boxmm((-62, -0.1, -42), (62, 0.0, 42), (0.2, 0.45, 0.16), GRASS)
    for k in range(12):
        S.boxmm((-52.5 + k * 8.75, 0.0, -34), (-52.5 + k * 8.75 + 4.37, 0.005, 34), (0.24, 0.52, 0.18), GRASS)
    lw = (0.95, 0.95, 0.95)
    for z in (-34, 34):
        S.boxmm((-52.5, 0.01, z - 0.06), (52.5, 0.02, z + 0.06), lw)
    for x in (-52.5, 0, 52.5):
        S.boxmm((x - 0.06, 0.01, -34), (x + 0.06, 0.02, 34), lw)
    ang = np.linspace(0, 2 * np.pi, 40)
    for i in range(39):
        a0, a1 = ang[i], ang[i + 1]
        S.box((9.15 * math.cos((a0 + a1) / 2), 0.015, 9.15 * math.sin((a0 + a1) / 2)), (0.12, 0.01, 1.46), lw)
    for sx in (-1, 1):
        x = sx * 52.5
        S.boxmm((x - sx * 16.5 - 0.06, 0.01, -20.2), (x - sx * 16.5 + 0.06, 0.02, 20.2), lw)
        for z in (-20.2, 20.2):
            S.boxmm((min(x, x - sx * 16.5), 0.01, z - 0.06), (max(x, x - sx * 16.5), 0.02, z + 0.06), lw)
        S.box((x + sx * 1.0, 1.22, -3.66), (0.12, 2.44, 0.12), lw); S.box((x + sx * 1.0, 1.22, 3.66), (0.12, 2.44, 0.12), lw)
        S.box((x + sx * 1.0, 2.44, 0), (0.12, 0.12, 7.44), lw)
        S.box((x + sx * 2.0, 1.2, 0), (0.05, 2.4, 7.3), (0.85, 0.85, 0.85), FABRIC)
    P = G['players']
    for k in range(22):
        team = k < 11
        person(P, rng.uniform(-45, 45), 0, rng.uniform(-28, 28), shirt=(0.75, 0.1, 0.12) if team else (0.1, 0.25, 0.65), rot=rng.uniform(0, 6))
    P.sphere((3, 0.11, 2), 0.11, (1, 1, 1))
    # ---- stands
    tiers_main = None
    with ST.xf(translate(0, 0, 36)):
        tiers_main = tiers(ST, rng, 2 * SX)
    with ST.xf(translate(0, 0, -36) @ rot_y(np.pi)):
        tiers(ST, rng, 2 * SX)
    with ST.xf(translate(55, 0, 0) @ rot_y(np.pi / 2)):
        tiers(ST, rng, 72, crowd=False)
    with ST.xf(translate(-55, 0, 0) @ rot_y(-np.pi / 2)):
        tiers(ST, rng, 72, crowd=False)
    # crowd texture on the end stands: coloured strips
    for sgn in (-1, 1):
        with ST.xf(translate(sgn * 55, 0, 0) @ rot_y(sgn * np.pi / 2)):
            for (z, y, d) in tiers_main:
                for k in range(12):
                    ST.box((-36 + k * 6 + 3, y + 0.7, z + d * 0.55), (5.6, 0.6, 0.3), tuple(rng.uniform(0.2, 0.9, 3)) if rng.random() < 0.5 else (0.75, 0.1, 0.12), FABRIC)
    # corners
    for (cx, cz) in ((-SX - 14, 54), (SX + 14, 54), (-SX - 14, -54), (SX + 14, -54)):
        F.box((cx, 19, cz), (28, 38, 37), (0.55, 0.6, 0.66), FACADE, spec=4.5)
    # roofs (cantilevered) for far and end stands; main stand roof belongs to the shell
    F.boxmm((-SX - 28, 38, -ZF - 1), (SX + 28, 39.2, -42), (0.92, 0.92, 0.93), GLOSS)
    for sx in (-1, 1):
        F.boxmm((min(sx * 50, sx * 92), 38, -ZF), (max(sx * 50, sx * 92), 39.2, ZF), (0.92, 0.92, 0.93), GLOSS)
    F.boxmm((-SX - 28, 0, -ZF - 1), (SX + 28, 38, -ZF), (0.55, 0.6, 0.66), FACADE, spec=4.5)
    for sx in (-1, 1):
        F.boxmm((min(sx * 91, sx * 92), 0, -ZF), (max(sx * 91, sx * 92), 38, ZF), (0.55, 0.6, 0.66), FACADE, spec=4.5)
    # floodlight strips under roofs
    for z in (-43, 43):
        F.box((0, 37.8, z), (110, 0.3, 0.6), (1, 1, 0.95), EMIT, em=3)
    # ---- main stand interior (under the tiers), local z: 36 + profile z
    # floors
    for (y, z0) in ((0.0, 58), (6.0, 58), (11.0, 58)):
        F.boxmm((-SX, y - 0.35, 36 + 20 if y > 0 else 38), (SX, y, ZF - 0.05), (0.75, 0.75, 0.73), CONCRETE)
        slab_edge(F, -SX, SX, y, ZF)
    F.boxmm((-SX, -11.5, 36), (SX, -10.2, ZF), (0.55, 0.55, 0.53), CONCRETE)  # raft
    F.boxmm((-SX, -5.35, 36), (SX, -5.0, ZF - 0.05), (0.7, 0.7, 0.68), CONCRETE)
    slab_edge(F, -SX, SX, -5.0, ZF); slab_edge(F, -SX, SX, 0.0, ZF)
    F.boxmm((-SX, -10.2, 35.5), (SX, 0, 36.0), (0.6, 0.6, 0.58), CONCRETE)  # retaining wall under the pitch edge
    for sx in (-1, 1):
        F.boxmm((sx * SX - 0.3, -10.2, 36), (sx * SX + 0.3, 36, ZF), (0.78, 0.78, 0.78), CONCRETE)
    for x in np.linspace(-SX + 10, SX - 10, 6):
        F.boxmm((x - 0.4, -10.2, ZF - 1.2), (x + 0.4, 36, ZF - 0.4), (0.7, 0.7, 0.68), CONCRETE)
    # ground concourse (y 0..6): food kiosks and fans
    I.box((0, 0.02, 66), (2 * SX - 1, 0.02, 13), (0.5, 0.5, 0.52), TILE)
    for k in range(8):
        x = -SX + 8 + k * 15
        I.boxmm((x - 3, 0, 59), (x + 3, 1.1, 60.5), (0.75, 0.15, 0.12), GLOSS)
        I.boxmm((x - 3, 2.3, 58.6), (x + 3, 3.1, 59), (0.15, 0.15, 0.18), SCREEN, em=1.4)
        I.box((x, 3.5, 58.8), (5.6, 0.6, 0.15), (1, 0.85, 0.3), EMIT, em=2.5)
    for k in range(70):
        person(I, rng.uniform(-SX + 2, SX - 2), 0, rng.uniform(61, 71), shirt=(0.75, 0.1, 0.12) if rng.random() < 0.6 else tuple(rng.uniform(0.1, 0.9, 3)), rot=rng.uniform(0, 6))
    for x in np.linspace(-SX + 8, SX - 8, 6):
        lights.append(((x, 4.5, 68), 14, WARM))
    # VIP boxes (y 6..11)
    I.box((0, 6.02, 66), (2 * SX - 1, 0.02, 13), (0.35, 0.22, 0.2), FABRIC)
    for k in range(16):
        x = -SX + 3.75 + k * 7.5
        I.boxmm((x + 3.6, 6, 58.5), (x + 3.75, 10.6, ZF - 2), (0.85, 0.83, 0.8))
        table_chairs(I, x, 6, 66, n=6, r=0.8, top=(0.95, 0.95, 0.95), cloth=(0.95, 0.95, 0.95))
        I.boxmm((x - 2.5, 6, 70.2), (x + 2.5, 7.0, 71), (0.3, 0.2, 0.15), WOOD)
        I.box((x, 8.6, 58.6), (2.2, 1.2, 0.08), (0.2, 0.55, 0.3), SCREEN, em=1.6)
        for j in range(3):
            person(I, x + rng.uniform(-2, 2), 6, rng.uniform(62, 69), shirt=(0.1, 0.1, 0.12), rot=rng.uniform(0, 6))
    for x in np.linspace(-SX + 8, SX - 8, 6):
        lights.append(((x, 9.8, 68), 12, WARM))
    # upper concourse (y 11..) : bars
    I.box((0, 11.02, 66), (2 * SX - 1, 0.02, 13), (0.45, 0.45, 0.47), TILE)
    for k in range(6):
        x = -SX + 10 + k * 20
        I.boxmm((x - 4, 11, 63), (x + 4, 12.1, 64.2), (0.2, 0.2, 0.22), GLOSS)
        I.boxmm((x - 4, 12.8, 59.2), (x + 4, 14.4, 59.6), (0.3, 0.22, 0.15), WOOD)
    for k in range(40):
        person(I, rng.uniform(-SX + 2, SX - 2), 11, rng.uniform(65, 71), shirt=(0.75, 0.1, 0.12) if rng.random() < 0.6 else tuple(rng.uniform(0.1, 0.9, 3)), rot=rng.uniform(0, 6))
    for x in np.linspace(-SX + 8, SX - 8, 5):
        lights.append(((x, 14.5, 68), 12, WARM))
    # B1 (-5..0): locker room, physio, players' tunnel
    I.box((0, -4.98, 55), (2 * SX - 1, 0.02, 36), (0.75, 0.75, 0.78), TILE)
    for side, col in ((-1, (0.75, 0.1, 0.12)), (1, (0.1, 0.25, 0.65))):
        cx = side * 22
        for k in range(12):
            x = cx - 11 + k * 2
            I.boxmm((x - 0.9, -5, 64), (x + 0.9, -2.6, 64.6), col, GLOSS)
            I.boxmm((x - 0.6, -3.6, 64.65), (x + 0.6, -2.9, 64.7), (0.95, 0.95, 0.95), FABRIC)
            I.box((x, -4.55, 63.4), (1.8, 0.08, 0.5), (0.4, 0.3, 0.2), WOOD)
        I.boxmm((cx - 4, -5, 60), (cx + 4, -4.4, 62), (0.5, 0.35, 0.25), WOOD)
        I.box((cx, -2.6, 58.4), (3.5, 1.8, 0.08), (0.1, 0.1, 0.12), SCREEN, em=0.8)
        for k in range(5):
            person(I, cx - 6 + k * 3, -5, 62.7, shirt=col, sit=True, rot=np.pi)
        lights.append(((cx, -2.2, 66), 14, (0.9, 0.9, 0.85)))
    # tunnel from B1 up to the pitch
    I.boxmm((-2.5, -5, 36), (2.5, -4.95, 72), (0.3, 0.3, 0.32), CONCRETE)
    with I.xf(translate(0, -2.5, 46) @ rot_x(0.42)):
        I.box((0, 0, 0), (4.6, 0.3, 12), (0.4, 0.4, 0.42), CONCRETE)
    for k in range(6):
        person(I, -1 + (k % 2) * 1.6, -5, 50 + k * 1.2, shirt=(0.75, 0.1, 0.12) if k % 2 else (0.1, 0.25, 0.65), rot=np.pi)
    lights.append(((0, -2, 52), 10, (0.9, 0.9, 1.0)))
    # B2 (-10..-5): team buses, parking
    I.box((0, -10.18, 55), (2 * SX - 1, 0.02, 36), (0.4, 0.4, 0.42), CONCRETE)
    for k, x in enumerate((-30, -14)):
        with I.xf(translate(x, -10.2, 62)):
            I.boxmm((-6, 0.4, -1.3), (6, 3.5, 1.3), (0.75, 0.1, 0.12) if k == 0 else (0.1, 0.25, 0.65), GLOSS)
            I.boxmm((-5.8, 1.9, 1.3), (5.8, 3.0, 1.32), (0.08, 0.1, 0.12), GLASS)
            for wx in (-4, 4):
                I.cyl((wx, 0.5, 1.2), 0.5, 0.3, (0.05, 0.05, 0.05), axis='z', seg=12)
    for k in range(14):
        car(I, 4 + k * 3.8, -10.2, 64, col=tuple(rng.uniform(0.1, 0.9, 3)))
    for x in (-30, 0, 30):
        lights.append(((x, -6.5, 64), 16, (0.6, 0.62, 0.65)))
    # ---- site around
    gr = (0.3, 0.31, 0.32)
    S.boxmm((-700, -0.3, ZF + 35), (700, 0.0, 700), gr, CONCRETE)
    S.boxmm((-700, -0.3, -700), (700, 0.0, -ZF), gr, CONCRETE)
    S.boxmm((-700, -0.3, -ZF), (-92, 0.0, ZF + 35), gr, CONCRETE)
    S.boxmm((92, -0.3, -ZF), (700, 0.0, ZF + 35), gr, CONCRETE)
    S.boxmm((-92, -0.3, ZF), (-SX, 0.0, ZF + 35), (0.42, 0.4, 0.38), TILE)
    S.boxmm((SX, -0.3, ZF), (92, 0.0, ZF + 35), (0.42, 0.4, 0.38), TILE)
    soil = (0.45, 0.33, 0.22)
    S.boxmm((-92, -14, ZF), (-SX - 0.3, -0.3, ZF + 35), soil, SAND)
    S.boxmm((SX + 0.3, -14, ZF), (92, -0.3, ZF + 35), soil, SAND)
    S.boxmm((-SX, -14, ZF + 30), (SX, -0.3, ZF + 35), soil, SAND)
    S.boxmm((-92, -16, 30), (92, -14, ZF + 35), (0.38, 0.3, 0.24), ROCK)
    city_blocks(S, rng, (-100, 100, -90, 110), hmax=40, front_clear=110, palette=[(0.55, 0.5, 0.45), (0.45, 0.5, 0.55), (0.7, 0.62, 0.5), (0.6, 0.6, 0.62), (0.5, 0.42, 0.38)])
    for k in range(40):
        tree(S, rng.uniform(-200, 200), 0, rng.uniform(ZF + 45, 260), h=rng.uniform(6, 9))
    for k in range(40):
        car(S, rng.uniform(-300, 300), 0, rng.choice([ZF + 40, ZF + 44]), rot=np.pi / 2, col=tuple(rng.uniform(0.1, 0.9, 3)))
    # ---- shell: main-stand facade, roof and plaza
    for side, B in (('L', G['shellL']), ('R', G['shellR'])):
        xa, xb = (-SX, 0.0) if side == 'L' else (0.0, SX)
        B.boxmm((xa, 0, ZF - 0.4), (xb, 38, ZF), (0.55, 0.6, 0.66), FACADE, spec=4.5)
        for k in range(10):
            B.box(((xa + xb) / 2, 2 + k * 3.8, ZF + 0.25), (xb - xa, 0.3, 0.5), (0.75, 0.1, 0.12) if k % 3 == 0 else (0.92, 0.92, 0.93), GLOSS)
        B.boxmm((xa, 38, 42), (xb, 39.2, ZF + 1), (0.92, 0.92, 0.93), GLOSS)
        B.boxmm((xa, -0.3, ZF), (xb, 0.0, ZF + 30), (0.42, 0.4, 0.38), TILE)
        B.boxmm((xa, -14, ZF - 0.4), (xb, -0.3, ZF + 30), soil, SAND)
    for x in np.linspace(-SX + 6, SX - 6, 9):
        G['shellL' if x < 0 else 'shellR'].box((x, 37.8, 43), (8, 0.3, 0.6), (1, 1, 0.95), EMIT, em=3)
    return G, lights

camera = CamPath([
    (0.0, (150, 175, 230), (0, 5, 10), 40),
    (3.0, (80, 140, 250), (0, 8, 20), 40),
    (5.8, (15, 45, 205), (0, 8, 45), 42),
    (7.4, (5, 42, 200), (0, 7, 45), 42),
    (9.0, (0, 33, 95), (0, 22, 50), 60),
    (10.6, (8, 10.5, 88), (10, 7.5, 64), 60),
    (12.2, (-14, 4.5, 89), (-12, 1.5, 64), 60),
    (13.8, (-22, -1.0, 86), (-22, -3.5, 62), 60),
    (15.4, (4, -1.5, 84), (0, -3.6, 50), 60),
    (17.0, (-18, -5.5, 87), (-20, -8.5, 62), 60),
    (19.4, (-20, 50, 215), (0, 6, 45), 42),
    (24.0, (-160, 170, 225), (0, 5, 10), 40),
])

def env(t):
    return dict(sky=0, sun=(-0.55, 0.5, 0.67), sunCol=(3.2, 2.7, 2.1), zenith=(0.2, 0.4, 0.78), horizon=(0.75, 0.78, 0.82),
                fogCol=(0.7, 0.74, 0.8), fogDen=0.0009, ambient=0.55, shadow_center=(0, 10, 20), shadow_radius=120,
                exposure=0.85, sat=1.18, far=3000)

def xforms(t):
    L, R, o = shell_halves(t, T_OPEN, T_CLOSE, -SX, SX, pull=3.0)
    X = {'shellL': L, 'shellR': R}
    X['players'] = (translate(math.sin(t * 0.4) * 3, 0, math.cos(t * 0.3) * 2), *NOCLIP)
    return X

def lights(t, L):
    return L

captions = [
    (0.2, 2.9, "What's inside\\Na stadium?"),
    (3.1, 7.6, "Behind the facade of the main stand\\Nhides a building as big as a mall.", "60,000 seats"),
    (7.8, 9.8, "Each tier is a giant concrete staircase\\Nfor tens of thousands of fans.", "Upper tier"),
    (9.8, 11.4, "Under the seats: glass-fronted\\Nhospitality boxes.", "VIP boxes"),
    (11.4, 13.0, "The concourse can sell\\N20,000 drinks at half-time.", "Concourse"),
    (13.0, 14.6, "Below the pitch, each team\\Nhas its own dressing room.", "Locker rooms"),
    (14.6, 16.2, "The players' tunnel climbs\\Nstraight up to the grass.", "Players' tunnel"),
    (16.2, 18.6, "And under everything:\\Nteam buses and parking.", "Underground parking"),
    (19.4, 23.8, "Close it up…\\Nand it's just another match day."),
]

def sound(sr):
    m = sfx.Mix(DURATION, sr, seed=14)
    m.city(0.5)
    m.tone(0, DURATION, 'crowd', 1.1)
    m.pad(98.0, 0.8, chord=(1, 1.25, 1.5, 2))
    m.mech(T_OPEN, T_OPEN + 2.6, 0.9); m.mech(T_CLOSE, T_CLOSE + 2.4, 0.8)
    for tc in (9.0, 10.6, 12.2, 13.8, 15.4, 17.0, 19.4):
        m.whoosh(tc - 0.5, 1.1, 0.35)
    m.tone(11.4, 13.2, 'murmur', 0.8); m.tone(13.0, 16.2, 'echo', 0.6); m.tone(16.2, 18.8, 'echo', 0.6)
    return m.out()
