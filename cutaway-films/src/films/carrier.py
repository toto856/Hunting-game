"""What's inside an aircraft carrier? A fictional carrier, cut along its starboard side (z > hull)."""
from common import *
import sound as sfx

SLUG = '07_aircraft_carrier'
TITLE = "What's inside an aircraft carrier?"
DURATION = 24.0
T_OPEN, T_CLOSE = 3.0, 20.6
XA, XB = -150.0, 150.0
HW = 17.0
FD = 22.0   # flight deck
GREY = (0.48, 0.5, 0.52)
WARM = (1.0, 0.86, 0.68)

def halfw(x):
    if x > 70: return HW * max(1 - ((x - 70) / (XB - 70)) ** 1.6, 0.05)
    if x < -135: return HW * (0.8 + 0.2 * (x - XA) / 15)
    return HW

def jet(B, x, y, z, rot=0.0, col=(0.55, 0.58, 0.6), s=1.0, folded=False):
    with B.xf(translate(x, y, z) @ rot_y(rot) @ scale(s, s, s)):
        B.box((0, 1.6, 0), (15, 1.6, 1.8), col, GLOSS)
        B.box((5.2, 2.2, 0), (3.5, 0.8, 1.0), (0.1, 0.12, 0.15), GLASS)
        B.cyl((8.0, 1.6, 0), 0.8, 2.0, col, axis='x', seg=10, r2=0.1)
        span = 4.0 if folded else 6.5
        for sz in (-1, 1):
            B.tris([[(2.5, 1.5, 0.8 * sz), (-4.0, 1.5, span * sz), (-6.0, 1.5, span * sz)],
                    [(2.5, 1.5, 0.8 * sz), (-6.0, 1.5, span * sz), (-4.5, 1.5, 0.8 * sz)]], col, GLOSS)
            B.tris([[(2.5, 1.5, 0.8 * sz), (-6.0, 1.5, span * sz), (-4.0, 1.5, span * sz)],
                    [(2.5, 1.5, 0.8 * sz), (-4.5, 1.5, 0.8 * sz), (-6.0, 1.5, span * sz)]], col, GLOSS)
            with B.xf(translate(-6.2, 3.2, 1.0 * sz) @ rot_x(0.35 * sz)):
                B.box((0, 0, 0), (2.4, 2.8, 0.15), col, GLOSS)
            B.box((-6.4, 1.6, 2.4 * sz), (2.0, 0.12, 2.6), col, GLOSS)
        B.box((-7.6, 1.6, 0), (0.5, 1.1, 1.4), (0.15, 0.15, 0.15), METAL)
        for (gx, gz) in ((4.5, 0), (-1.5, 1.4), (-1.5, -1.4)):
            B.cyl((gx, 0.35, gz), 0.35, 0.2, (0.05, 0.05, 0.05), axis='z', seg=10)
            B.box((gx, 0.8, gz), (0.15, 0.9, 0.15), (0.3, 0.3, 0.3))

def build():
    rng = np.random.default_rng(41)
    G = {k: Builder() for k in ('fixed', 'interior', 'shellL', 'shellR', 'sea', 'launch')}
    F, I = G['fixed'], G['interior']
    lights = []
    G['sea'].boxmm((-6000, -0.5, -6000), (6000, 0.0, 6000), (0, 0, 0), WATER)
    # hull sides from stations
    xs = np.linspace(XA, XB, 60)
    for i in range(len(xs) - 1):
        xa, xb = xs[i], xs[i + 1]
        wa, wb = halfw(xa), halfw(xb)
        for side in (-1, 1):
            B = F if side < 0 else (G['shellL'] if (xa + xb) / 2 < 0 else G['shellR'])
            za, zb = side * wa, side * wb
            B.quad((xa, -10, za * 0.86), (xb, -10, zb * 0.86), (xb, 0.5, zb * 0.95), (xa, 0.5, za * 0.95), (0.42, 0.12, 0.1))
            B.quad((xa, 0.5, za * 0.95), (xb, 0.5, zb * 0.95), (xb, FD - 0.6, zb), (xa, FD - 0.6, za), GREY, mat=GLOSS, spec=0.25)
    # flight deck (angled) + markings
    plan = [(XB - 2, 0), (70, HW + 1), (-60, HW + 6), (XA, HW + 2), (XA, -HW - 2), (40, -HW - 10), (95, -HW - 4)]
    F.extrude(plan[::-1], FD - 0.6, FD, (0.24, 0.25, 0.26), CONCRETE)
    for k in range(30):
        F.box((XA + 10 + k * 9, FD + 0.02, 1.5), (4, 0.02, 0.4), (0.95, 0.95, 0.9))
    with F.xf(translate(-20, FD + 0.02, -6) @ rot_y(0.16)):
        F.box((0, 0, 0), (250, 0.02, 0.5), (0.95, 0.85, 0.2))
        for k in range(24):
            F.box((-110 + k * 10, 0.0, 12), (5, 0.02, 0.35), (0.95, 0.95, 0.9))
    for z in (-6, 6):
        F.box((110, FD + 0.03, z), (60, 0.03, 0.3), (0.6, 0.6, 0.6), METAL)  # catapult tracks
    # island
    F.boxmm((10, FD, -HW - 8), (32, FD + 12, -HW - 1), (0.55, 0.57, 0.6), GLOSS, spec=0.25)
    F.boxmm((13, FD + 12, -HW - 7.5), (30, FD + 18, -HW - 1.5), (0.55, 0.57, 0.6), GLOSS, spec=0.25)
    F.boxmm((12.5, FD + 15, -HW - 1.4), (30.5, FD + 17.5, -HW - 1.3), (0.08, 0.1, 0.12), GLASS)
    F.boxmm((18, FD + 18, -HW - 6), (25, FD + 26, -HW - 3), (0.5, 0.52, 0.55), METAL)
    F.cyl((21.5, FD + 30, -HW - 4.5), 0.4, 10, (0.6, 0.6, 0.62), mat=METAL, seg=8)
    F.box((21.5, FD + 27, -HW - 4.5), (7, 0.3, 0.3), (0.6, 0.6, 0.62), METAL)
    I.boxmm((13.5, FD + 12, -HW - 7), (29.5, FD + 12.05, -HW - 2), (0.3, 0.3, 0.32), FABRIC)
    for k in range(4):
        console(I, 16 + k * 3.8, FD + 12, -HW - 3.2, w=2.6, scr=(0.25, 0.75, 0.4))
    lights.append(((21, FD + 15, -HW + 2), 12, (0.7, 0.8, 0.9)))
    # jets on deck
    deck = [(-100, -8, 0.2), (-85, -10, 0.2), (-70, -12, 0.15), (-55, 6, 0.1), (-40, 10, 0.1), (40, -18, 3.4), (55, -19, 3.5),
            (120, 6, 0.0), (95, -12, 0.3), (-125, -6, 0.0), (0, -20, 3.3), (70, 12, -0.3)]
    for (x, z, r) in deck:
        jet(F, x, FD, z, rot=r, folded=rng.random() < 0.5)
    for k in range(8):
        person(F, rng.uniform(-90, 100), FD, rng.uniform(-15, 12), shirt=[(0.9, 0.8, 0.1), (0.2, 0.5, 0.9), (0.85, 0.15, 0.1), (0.3, 0.7, 0.3)][k % 4])
    jet(G['launch'], 0, 0, 0, rot=0.0, col=(0.5, 0.53, 0.56))
    # internal decks
    decks = [(2.0, 'machinery'), (7.5, 'hangar'), (16.0, 'mess'), (19.0, 'berthing')]
    for (y, k) in decks:
        F.boxmm((-135, y - 0.4, -HW + 0.5), (68, y, HW - 0.3), (0.55, 0.57, 0.58), METAL)
        slab_edge(F, -135, 68, y, HW - 0.3, th=0.4)
    for x in (-135, -95, -40, 15, 68):
        F.boxmm((x - 0.2, 2, -HW + 0.5), (x + 0.2, FD - 0.6, HW - 0.4), (0.6, 0.62, 0.62), METAL)
    # hangar 7.5..16: jets + elevator door opening
    I.box((-33, 7.52, 0), (200, 0.02, 33), (0.35, 0.36, 0.37), CONCRETE)
    for k in range(7):
        jet(I, -120 + k * 26, 7.5, -4 + (k % 2) * 5, rot=0.1 * (k % 3), folded=True)
    for k in range(10):
        person(I, rng.uniform(-125, 60), 7.5, rng.uniform(-10, 12), shirt=[(0.9, 0.8, 0.1), (0.2, 0.5, 0.9), (0.4, 0.3, 0.6)][k % 3])
    for x in range(-125, 65, 20):
        lights.append(((x, 13.5, 6), 22, (0.9, 0.9, 0.85)))
        I.box((x, 15.4, 0), (8, 0.1, 0.6), (1, 1, 0.95), EMIT, em=3)
    G['lift'] = Builder()
    G['lift'].boxmm((-12, -0.3, 0), (12, 0.0, 16), (0.3, 0.31, 0.32), CONCRETE)
    jet(G['lift'], 0, 0, 7, rot=0.0, folded=True)
    # mess 16..19
    I.box((-33, 16.02, 0), (200, 0.02, 33), (0.55, 0.55, 0.52), TILE)
    for k in range(14):
        x = -40 + k * 7
        table_chairs(I, x, 16, 4, n=4, r=0.7, round_=False, top=(0.75, 0.75, 0.73))
        if rng.random() < 0.8:
            person(I, x + 0.5, 16, 5.2, shirt=(0.25, 0.3, 0.45), sit=True, rot=np.pi)
    I.boxmm((-46, 16, -10), (-40, 17.1, -4), (0.75, 0.76, 0.78), METAL)
    for x in (-30, -5, 20, 45):
        lights.append(((x, 18.3, 8), 14, WARM))
    for x in range(-130, -45, 6):
        I.boxmm((x - 2.4, 16, -12), (x + 2.4, 17.5, -10), (0.3, 0.35, 0.45), METAL)  # stores
    # berthing 19..22 (racks)
    for k in range(26):
        x = -125 + k * 7.5
        bunks(I, x, 19, 6, levels=2, sheet=(0.25, 0.32, 0.5))
        bunks(I, x + 3.5, 19, 6, levels=2, sheet=(0.25, 0.32, 0.5))
    for x in (-110, -60, -10, 40):
        lights.append(((x, 21, 10), 14, (0.85, 0.75, 0.65)))
    # machinery 2..7.5: two reactors + turbines + shafts
    for k, x in enumerate((-70, -20)):
        I.cyl((x, 4.6, -2), 3.4, 5.0, (0.75, 0.75, 0.72), mat=METAL, seg=28)
        I.cyl((x, 4.6, -2), 3.45, 0.4, (0.95, 0.75, 0.1), mat=METAL, seg=28)
        I.cyl((x, 4.6, -2), 1.4, 5.1, (0.2, 0.55, 1.0), em=2.5, seg=20)
        for sz in (-1, 1):
            I.cyl((x + 9, 4.0, sz * 6), 1.6, 8, (0.45, 0.55, 0.45), axis='x', mat=METAL, seg=20)
        pipe_run(I, (x - 6, 6.8, 6), (x + 14, 6.8, 6), 0.35, (0.75, 0.25, 0.15))
        lights.append(((x, 6.5, 10), 16, (0.45, 0.7, 1.0)))
    for z in (-8, -3, 3, 8):
        I.cyl((-110, 3.0, z), 0.4, 50, (0.6, 0.6, 0.62), axis='x', mat=METAL, seg=12)
    for k in range(6):
        console(I, 20 + k * 5, 2, -6, w=3.2, scr=(0.25, 0.8, 0.4))
    lights.append(((35, 5.5, 8), 18, (0.8, 0.85, 0.85)))
    G['props'] = Builder()
    for k in range(5):
        with G['props'].xf(rot_x(k * 2 * np.pi / 5)):
            G['props'].box((0, 1.4, 0), (0.4, 2.6, 1.0), (0.62, 0.5, 0.28), METAL)
    return G, lights

camera = CamPath([
    (0.0, (260, 170, 230), (10, 8, 0), 38),
    (3.0, (150, 140, 270), (0, 10, 0), 40),
    (5.8, (135, 58, 100), (-30, 8, 0), 46),
    (7.4, (125, 54, 104), (-40, 8, 0), 46),
    (9.0, (110, 33, 60), (118, 22, 0), 58),
    (10.6, (25, 40, 30), (21, 36, -20), 60),
    (12.2, (-30, 13, 58), (-35, 11, 0), 60),
    (13.8, (-58, 14, 58), (-62, 11, 0), 60),
    (15.4, (-10, 19, 46), (-12, 17.5, 0), 60),
    (17.0, (-75, 21.5, 44), (-78, 20, 0), 60),
    (18.6, (-45, 7, 52), (-45, 4.5, 0), 62),
    (20.4, (115, 60, 110), (-30, 8, 0), 46),
    (24.0, (-120, 140, 250), (60, 10, 0), 40),
])

def env(t):
    return dict(sky=0, sun=(-0.3, 0.6, 0.74), sunCol=(3.1, 2.85, 2.5), zenith=(0.16, 0.36, 0.75), horizon=(0.68, 0.75, 0.85),
                fogCol=(0.64, 0.72, 0.82), fogDen=0.0006, ambient=0.6, shadow_center=(0, 10, 0), shadow_radius=170,
                exposure=0.92, sat=1.12, far=8000, wake=(150.0, 17.0), waterDeep=(0.0, 0.1, 0.17), waterShallow=(0.02, 0.28, 0.35))

def xforms(t):
    L, R, o = shell_halves(t, T_OPEN, T_CLOSE, XA, XB, pull=4.0)
    # hangar lift: rises to flight deck and back
    u = ramp(t, 11.0, 15.0) * (1 - ramp(t, 15.5, 19.5))
    ly = 7.5 + u * (FD - 7.5)
    # launch: catapult run 21..23
    s = ramp(t, 21.0, 22.6)
    lx = 85 + 70 * s ** 2
    lyy = FD + max(0, (lx - 150)) * 0.25
    X = {'shellL': L, 'shellR': R,
         'lift': (translate(-15, ly, HW - 16), (-BIG, -BIG, -BIG), (BIG, BIG, BIG)),
         'launch': (translate(lx, lyy, 6) , *NOCLIP),
         'props': (translate(-146, -6, 0) @ rot_x(t * 3), *NOCLIP)}
    return X

def lights(t, L):
    return L

captions = [
    (0.2, 2.9, "What's inside an\\Naircraft carrier?"),
    (3.1, 7.8, "A floating airbase: 330 metres long,\\N5,000 people on board.", "Aircraft carrier"),
    (8.0, 9.8, "Catapults fling jets from zero\\Nto 250 km/h in two seconds.", "Flight deck"),
    (9.8, 11.4, "The island runs the ship\\Nand all air traffic around it.", "Island & bridge"),
    (11.4, 13.0, "Below deck: a hangar\\Nas tall as a three-storey house.", "Hangar bay"),
    (13.0, 14.6, "Giant lifts carry jets\\Nup to the flight deck.", "Aircraft elevator"),
    (14.6, 16.2, "The galleys serve around\\N15,000 meals a day.", "Mess deck"),
    (16.2, 17.8, "Sailors sleep in racks,\\Ndozens to a compartment.", "Berthing"),
    (17.8, 20.2, "Two nuclear reactors let it sail\\Nfor 20 years without refuelling.", "Reactors"),
    (20.4, 23.8, "Close it up…\\Nand the next jet launches."),
]

def sound(sr):
    m = sfx.Mix(DURATION, sr, seed=17)
    m.ocean(1.0); m.wind(0.7, 800)
    m.pad(87.3, 0.8, chord=(1, 1.26, 1.5, 2))
    m.mech(T_OPEN, T_OPEN + 2.6, 0.9); m.mech(T_CLOSE, T_CLOSE + 2.4, 0.8)
    m.mech(11.0, 15.0, 0.5, f=45)
    for tc in (9.0, 10.6, 12.2, 13.8, 15.4, 17.0, 18.6, 20.4):
        m.whoosh(tc - 0.5, 1.1, 0.35)
    m.tone(14.6, 16.4, 'murmur', 0.6); m.tone(17.8, 20.4, 'machine', 0.8); m.tone(9.8, 11.4, 'beep', 0.6)
    jete = m.env(20.8, 24.0, 0.3, 0.4)
    roar = sfx._lowp(m.noise(), sr, 900) + sfx._bp(m.noise(), sr, 1500, 5000) * 0.4
    m.add(roar * jete * 1.4, 1.0, 0.3)
    m.whoosh(22.4, 1.5, 0.9, -0.6, 0.9)
    return m.out()
