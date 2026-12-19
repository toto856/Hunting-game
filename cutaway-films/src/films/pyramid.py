"""What's inside a pyramid? A fictional ancient pyramid (inspired by the classic Egyptian layout), cut on its central N-S plane."""
from common import *
import sound as sfx

SLUG = '10_pyramid'
TITLE = "What's inside a pyramid?"
DURATION = 24.0
T_OPEN, T_CLOSE = 3.0, 20.6
B = 70.0    # half base
H = 90.0    # height
LIME = (0.78, 0.66, 0.47)
GRANITE = (0.55, 0.32, 0.28)
TORCH = (1.0, 0.7, 0.4)

def seg_hole(a, b, w):
    """oriented rectangle from point a to b (xy) with half-height w/2 -> (cx, cy, hx, hy, ang)."""
    a, b = np.array(a, float), np.array(b, float)
    c = (a + b) / 2; d = b - a
    return (c[0], c[1], np.linalg.norm(d) / 2, w / 2, math.atan2(d[1], d[0]))

def cavity(Bd, hole, depth, col, mat=ROCK, floor_col=None):
    cx, cy, hx, hy, ang = hole
    with Bd.xf(translate(cx, cy, 0) @ rot_z(ang)):
        Bd.box((0, 0, -depth / 2), (2 * hx, 2 * hy, depth), col, mat, faces=('-z', '+y', '-y', '+x', '-x'))
        if floor_col:
            Bd.box((0, -hy + 0.02, -depth / 2), (2 * hx, 0.04, depth), floor_col, mat)

E = (-55.0, 17.0); S = (0.5, -28.0); J = (-41.6, 6.0)
A = (-12.0, 20.4); G = (12.0, 32.1)

HOLES = [
    seg_hole(E, S, 2.2),                                   # descending passage
    seg_hole(J, A, 2.2),                                   # ascending passage
    seg_hole((A[0], A[1] + 1.1), (-2.0, A[1] + 1.1), 2.2), # passage to queen's chamber
    (1.0, 23.2, 4.0, 2.8, 0.0),                            # queen's chamber
    seg_hole((A[0] + 0.5, A[1] + 3.4), (G[0] + 0.5, G[1] + 3.4), 8.6),  # grand gallery
    (17.0, 35.25, 5.0, 3.25, 0.0),                         # king's chamber
    (17.0, 43.0, 4.5, 4.25, 0.0),                          # relieving chambers
    seg_hole((21.5, 37.0), (33.5, 48.5), 0.6),             # south shaft
    seg_hole((12.5, 37.0), (-22.0, 60.5), 0.6),            # north shaft
    (7.0, -28.5, 7.0, 2.5, 0.0),                           # subterranean chamber
]

def build():
    rng = np.random.default_rng(71)
    Gs = {k: Builder() for k in ('fixed', 'face', 'interior', 'shellL', 'shellR', 'site')}
    F, FA, I, SI = Gs['fixed'], Gs['face'], Gs['interior'], Gs['site']
    lights = []
    ap = (0, H, 0)
    # back half (fixed)
    F.tris([[(-B, 0, -B), (B, 0, -B), ap], [(-B, 0, -B), (-B, 0, 0), ap], [(B, 0, 0), (B, 0, -B), ap]], LIME, ROCK, 0.1)
    # section face (with holes) + bedrock section
    FA.tris([[(-B, 0, 0), (B, 0, 0), ap]], (0.8, 0.7, 0.52), ROCK, 0.1)
    FA.quad((-B - 40, -45, 0), (B + 40, -45, 0), (B + 40, 0, 0), (-B - 40, 0, 0), (0.62, 0.5, 0.38), mat=ROCK, spec=0.1)
    # cavities behind the face
    widths = [1.1, 1.1, 1.1, 5.2, 2.1, 5.2, 5.2, 0.25, 0.25, 8.0]
    DK = (0.5, 0.4, 0.29)
    cols = [DK, DK, DK, DK, (0.45, 0.36, 0.26), GRANITE, GRANITE, DK, DK, (0.42, 0.34, 0.26)]
    for h, w, c in zip(HOLES, widths, cols):
        cavity(I, h, w, c, floor_col=None)
    # relieving chambers: granite beams
    for k in range(5):
        I.box((17.0, 39.6 + k * 1.65, -2.6), (9, 0.7, 5.2), GRANITE, ROCK)
    # king's chamber: sarcophagus
    I.boxmm((18.5, 32.1, -3.6), (20.8, 33.1, -2.4), (0.45, 0.25, 0.22), ROCK)
    I.boxmm((18.7, 32.6, -3.4), (20.6, 33.12, -2.6), (0.15, 0.1, 0.08))
    # gallery: corbel steps along the walls
    cx, cy, hx, hy, ang = HOLES[4]
    with I.xf(translate(cx, cy, 0) @ rot_z(ang)):
        for k in range(7):
            I.box((0, -hy + 0.8 + k * 1.15, -2.1 + 0.08 * k), (2 * hx, 1.1, 0.25 + 0.2 * k), (0.8, 0.68, 0.5), ROCK)
    # explorers with lamps
    for (x, y, rot) in ((16.0, 32.0, 1.2), (2.0, 20.4, -0.6), (4.0, 29.0, 0.4), (8.0, -31.0, 0.3)):
        person(I, x, y, -1.0, shirt=(0.85, 0.75, 0.55), rot=rot)
    person(I, -25, 14.4, -0.6, shirt=(0.85, 0.75, 0.55), rot=-1.0)
    for (x, y) in ((17.0, 37.0), (1.0, 24.5), (3.0, 30.5), (-10.0, 21.5), (-27.0, 14.5), (-48.0, 12.5), (7.0, -27.0), (-22, -8.5), (-3.0, 27.0), (8.0, 32.5), (-34.0, 10.0), (-38.0, 2.5)):
        I.sphere((x, y, -0.4), 0.12, (1, 0.8, 0.5), em=6, seg=8)
        lights.append(((x, y, 1.0), 9, TORCH))
    # ---- site: desert, dunes, small pyramids
    SI.boxmm((-3000, -45, -3000), (3000, 0.0, -B - 2), (0.82, 0.66, 0.45), SAND)
    SI.boxmm((-3000, -45, -B - 2), (-B - 40, 0.0, 3000), (0.82, 0.66, 0.45), SAND)
    SI.boxmm((B + 40, -45, -B - 2), (3000, 0.0, 3000), (0.82, 0.66, 0.45), SAND)
    SI.boxmm((-B - 40, -45, B + 40), (B + 40, 0.0, 3000), (0.82, 0.66, 0.45), SAND)
    SI.boxmm((-B - 40, -0.3, -B - 2), (-B, 0.0, 0.0), (0.82, 0.66, 0.45), SAND)
    SI.boxmm((B, -0.3, -B - 2), (B + 40, 0.0, 0.0), (0.82, 0.66, 0.45), SAND)
    for k in range(40):
        SI.sphere((rng.uniform(-900, 900), 0, rng.uniform(-900, -150)), rng.uniform(30, 90), (0.85, 0.68, 0.46), seg=14, sy=0.12, mat=SAND)
    for (x, z, s) in ((-210, -170, 0.55), (-330, -260, 0.38), (260, -320, 0.45)):
        SI.tris([[(x - B * s, 0, z + B * s), (x + B * s, 0, z + B * s), (x, H * s, z)],
                 [(x + B * s, 0, z + B * s), (x + B * s, 0, z - B * s), (x, H * s, z)],
                 [(x - B * s, 0, z - B * s), (x - B * s, 0, z + B * s), (x, H * s, z)]], LIME, ROCK, 0.1)
    for k in range(4):
        palm(SI, 140 + k * 9, 0, 160 + (k % 2) * 7, h=8)
    # camels & people near the entrance side
    for k in range(3):
        with SI.xf(translate(-120 + k * 6, 0, 95) @ rot_y(0.4)):
            SI.box((0, 1.6, 0), (2.4, 0.9, 0.8), (0.65, 0.48, 0.3), FABRIC)
            SI.sphere((0.1, 2.15, 0), 0.45, (0.65, 0.48, 0.3), seg=10)
            SI.box((1.5, 2.2, 0), (0.3, 1.0, 0.3), (0.65, 0.48, 0.3))
            SI.box((1.75, 2.7, 0), (0.6, 0.3, 0.3), (0.65, 0.48, 0.3))
            for (lx, lz) in ((-0.9, -0.3), (-0.9, 0.3), (0.9, -0.3), (0.9, 0.3)):
                SI.box((lx, 0.6, lz), (0.15, 1.2, 0.15), (0.6, 0.45, 0.28))
    # ---- shell: front half (two halves) + sand/bedrock block in front of the section
    for side, Bd in (('L', Gs['shellL']), ('R', Gs['shellR'])):
        sx = -1 if side == 'L' else 1
        Bd.tris([[(0, 0, B), (sx * B, 0, B), ap], [(sx * B, 0, B), (sx * B, 0, 0), ap]], LIME, ROCK, 0.1)
        xa, xb = (-B - 40, 0.0) if side == 'L' else (0.0, B + 40)
        Bd.boxmm((xa, -45, 0.05), (xb, 0.0, B + 40), (0.82, 0.66, 0.45), SAND)
    return Gs, lights

camera = CamPath([
    (0.0, (170, 120, 230), (0, 30, 0), 42),
    (3.0, (90, 80, 240), (0, 25, 0), 44),
    (5.8, (15, 30, 205), (0, 18, 0), 46),
    (7.4, (5, 28, 195), (-2, 15, 0), 46),
    (9.0, (-36, 0, 34), (-31, -2, 0), 60),
    (10.6, (6, -25, 17), (6, -28, 0), 60),
    (12.2, (-28, 13, 22), (-26, 12, 0), 60),
    (13.8, (-1, 23, 15), (-1, 22.5, 0), 60),
    (15.4, (1, 29, 21), (0, 27.5, 0), 60),
    (17.0, (16, 36, 15), (16.5, 35, 0), 60),
    (18.6, (19, 43, 17), (17, 40.5, 0), 60),
    (20.4, (-10, 32, 205), (0, 18, 0), 46),
    (24.0, (-170, 120, 230), (0, 30, 0), 42),
])

def env(t):
    return dict(sky=0, sun=(-0.35, 0.58, 0.74), sunCol=(2.7, 2.3, 1.8), zenith=(0.2, 0.42, 0.75), horizon=(0.86, 0.8, 0.7),
                fogCol=(0.86, 0.78, 0.66), fogDen=0.0003, ambient=0.5, shadow_center=(0, 20, 0), shadow_radius=110,
                exposure=0.78, sat=1.1, far=5000)

def xforms(t):
    L, R, o = shell_halves(t, T_OPEN, T_CLOSE, -B - 40, B + 40, pull=4.0)
    return {'shellL': L, 'shellR': R, 'face': (np.eye(4), *NOCLIP, HOLES)}

def lights(t, L):
    return L

captions = [
    (0.2, 2.9, "What's inside\\Na pyramid?"),
    (3.1, 7.8, "Millions of stone blocks…\\Nand just a few hidden rooms.", "4,500 years old"),
    (8.0, 9.8, "The entrance leads down\\Na narrow, steep passage.", "Descending passage"),
    (9.8, 11.4, "Deep in the bedrock:\\Na chamber that was never finished.", "Underground chamber"),
    (11.4, 13.0, "Another passage climbs\\Ninto the heart of the pyramid.", "Ascending passage"),
    (13.0, 14.6, "The 'Queen's Chamber' was named\\Nby explorers, not by its builders.", "Queen's Chamber"),
    (14.6, 16.2, "The Grand Gallery: a sloping hall\\Nnearly 9 metres high.", "Grand Gallery"),
    (16.2, 17.8, "The King's Chamber, lined with granite,\\Nholds an empty stone coffin.", "King's Chamber"),
    (17.8, 20.2, "Above it, stacked granite beams\\Nspread the crushing weight.", "Relieving chambers"),
    (20.4, 23.8, "Sealed again…\\Nstill keeping its secrets."),
]

def sound(sr):
    m = sfx.Mix(DURATION, sr, seed=20)
    m.desert(1.0)
    m.pad(73.4, 1.1, chord=(1, 1.2, 1.5, 1.8))
    m.mech(T_OPEN, T_OPEN + 2.6, 1.0, f=35); m.mech(T_CLOSE, T_CLOSE + 2.4, 0.9, f=35)
    for tc in (9.0, 10.6, 12.2, 13.8, 15.4, 17.0, 18.6, 20.4):
        m.whoosh(tc - 0.5, 1.1, 0.35)
    m.tone(8.0, 20.2, 'echo', 0.9)
    return m.out()
