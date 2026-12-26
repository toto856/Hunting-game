# -*- coding: utf-8 -*-
"""Wild Horizons — original signage / label / decal textures drawn with PIL (fictional names only).

build_station_atlases() / build_struct_atlases() return {name: (png path, {rect: (u0, v0, u1, v1)})}.
"""
import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

_FONT_DIRS = ['/usr/share/fonts', '/usr/local/share/fonts', os.path.expanduser('~/.fonts')]
_FONT_FILES = {}
_WANT = {
    'black': ['Inter-Black.otf', 'Inter-ExtraBold.otf', 'DejaVuSans-Bold.ttf', 'LiberationSans-Bold.ttf'],
    'bold': ['Inter-Bold.otf', 'LiberationSans-Bold.ttf', 'DejaVuSans-Bold.ttf'],
    'reg': ['Inter-Medium.otf', 'LiberationSans-Regular.ttf', 'DejaVuSans.ttf'],
    'serif': ['Caladea-Bold.ttf', 'LiberationSerif-Bold.ttf', 'DejaVuSerif-Bold.ttf'],
    'serif_i': ['Caladea-BoldItalic.ttf', 'LiberationSerif-BoldItalic.ttf', 'DejaVuSerif-Bold.ttf'],
    'mono': ['JetBrainsMono-ExtraBold.ttf', 'JetBrainsMono-Bold.ttf', 'DejaVuSansMono-Bold.ttf', 'LiberationMono-Bold.ttf'],
    'hand': ['Carlito-BoldItalic.ttf', 'LiberationSans-Italic.ttf', 'DejaVuSans.ttf'],
}


def _scan():
    if _FONT_FILES:
        return
    for d in _FONT_DIRS:
        for root, _, files in os.walk(d):
            for f in files:
                _FONT_FILES.setdefault(f, os.path.join(root, f))
    _FONT_FILES.setdefault('', '')


def font(kind, size):
    _scan()
    for f in _WANT[kind]:
        if f in _FONT_FILES:
            return ImageFont.truetype(_FONT_FILES[f], int(size))
    return ImageFont.load_default()


def fit(d, box, text, kind='bold', fill=(255, 255, 255), maxs=400, align='c', stroke=0, stroke_fill=None):
    """Draw text scaled to fit box (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = box
    s = int(min(maxs, (y1 - y0) * 1.25))
    while s > 5:
        f = font(kind, s)
        bb = d.textbbox((0, 0), text, font=f, stroke_width=stroke)
        if bb[2] - bb[0] <= x1 - x0 and bb[3] - bb[1] <= y1 - y0:
            break
        s -= 1
    f = font(kind, s)
    bb = d.textbbox((0, 0), text, font=f, stroke_width=stroke)
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    x = {'c': (x0 + x1 - w) / 2, 'l': x0, 'r': x1 - w}[align] - bb[0]
    y = (y0 + y1 - h) / 2 - bb[1]
    d.text((x, y), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)


def fbm(w, h, octaves=4, seed=0, base=4):
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32); amp = 1.0; tot = 0.0
    for o in range(octaves):
        n = base * 2 ** o
        g = rng.random((n + 1, n + 1)).astype(np.float32)
        g[:, -1] = g[:, 0]
        im = Image.fromarray((g * 255).astype('uint8')).resize((w, h), Image.BICUBIC)
        out += np.asarray(im, np.float32) / 255.0 * amp; tot += amp; amp *= 0.5
    return out / tot


def weather(img, seed=0, amount=0.12, streaks=True):
    """Subtle dirt / fading so signs do not look freshly printed."""
    w, h = img.size
    a = np.asarray(img.convert('RGB'), np.float32)
    n = fbm(w, h, 4, seed)[..., None]
    a = a * (1 - amount * 1.2 * (n - 0.35)) - amount * 40 * np.clip(n - 0.55, 0, 1)
    if streaks:
        col = fbm(w, 1, 3, seed + 5, base=8)[0]
        ys = np.linspace(1, 0.3, h)[:, None]
        s = np.clip(col[None, :] - 0.55, 0, 1) * ys * amount * 260
        a -= s[..., None] * np.array([1.0, 1.1, 1.25])
    return Image.fromarray(np.clip(a, 0, 255).astype('uint8'))


class Atlas:
    def __init__(self, size, mode='RGB', bg=(120, 120, 120), pad=3):
        self.size = size; self.mode = mode; self.bg = bg; self.pad = pad; self.items = []

    def add(self, name, w, h, fn):
        im = Image.new(self.mode, (w, h), self.bg if self.mode == 'RGB' else (0, 0, 0, 0))
        r = fn(ImageDraw.Draw(im), im)
        if isinstance(r, Image.Image):
            im = r.convert(self.mode)
        self.items.append((name, im))

    def pack(self, path):
        """MaxRects (best short side fit) packing with a bled gutter."""
        S = self.size; p = self.pad
        sheet = Image.new(self.mode, (S, S), self.bg if self.mode == 'RGB' else (0, 0, 0, 0))
        rects = {}
        free = [(0, 0, S, S)]
        for name, im in sorted(self.items, key=lambda t: (-max(t[1].size), -t[1].size[0] * t[1].size[1])):
            w, h = im.size[0] + 2 * p, im.size[1] + 2 * p
            best = None
            for (fx, fy, fw, fh) in free:
                if w <= fw and h <= fh:
                    sc = (min(fw - w, fh - h), fy, fx)
                    if best is None or sc < best[0]:
                        best = (sc, fx, fy)
            if best is None:
                raise RuntimeError(f'atlas overflow at {name} ({os.path.basename(path)})')
            x, y = best[1], best[2]
            nf = []
            for (fx, fy, fw, fh) in free:
                if x >= fx + fw or x + w <= fx or y >= fy + fh or y + h <= fy:
                    nf.append((fx, fy, fw, fh)); continue
                if x > fx: nf.append((fx, fy, x - fx, fh))
                if x + w < fx + fw: nf.append((x + w, fy, fx + fw - x - w, fh))
                if y > fy: nf.append((fx, fy, fw, y - fy))
                if y + h < fy + fh: nf.append((fx, y + h, fw, fy + fh - y - h))
            free = [r for i, r in enumerate(nf) if not any(j != i and o[0] <= r[0] and o[1] <= r[1] and o[0] + o[2] >= r[0] + r[2] and o[1] + o[3] >= r[1] + r[3] and (o != r or j < i) for j, o in enumerate(nf))]
            w0, h0 = im.size
            if self.mode == 'RGB':   # bleed the border into the gutter
                sheet.paste(im.resize((w, h), Image.NEAREST), (x, y))
            sheet.paste(im, (x + p, y + p))
            rects[name] = ((x + p + 0.5) / S, 1 - (y + p + h0 - 0.5) / S, (x + p + w0 - 0.5) / S, 1 - (y + p + 0.5) / S)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        sheet.save(path)
        return path, rects


GREEN = (31, 90, 60); CREAM = (236, 228, 204); AMBER = (227, 160, 33); RED = (181, 50, 31); INK = (28, 30, 30)


def logo(d, cx, cy, r, ring=CREAM, bgc=GREEN, tree=CREAM):
    """Original roundel: pine tree over a wavy creek."""
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=ring)
    r2 = r * 0.88
    d.ellipse((cx - r2, cy - r2, cx + r2, cy + r2), fill=bgc)
    for k, (yy, ww) in enumerate(((-0.62, 0.22), (-0.38, 0.34), (-0.1, 0.46))):
        d.polygon([(cx, cy + r * (yy - 0.18)), (cx - r * ww, cy + r * (yy + 0.26)), (cx + r * ww, cy + r * (yy + 0.26))], fill=tree)
    d.rectangle((cx - r * 0.06, cy + r * 0.14, cx + r * 0.06, cy + r * 0.34), fill=tree)
    pts = [(cx - r * 0.62 + i * r * 0.031, cy + r * 0.5 + math.sin(i * 0.55) * r * 0.06) for i in range(41)]
    d.line(pts, fill=AMBER, width=max(2, int(r * 0.09)))
    pts = [(cx - r * 0.45 + i * r * 0.03, cy + r * 0.66 + math.sin(i * 0.55 + 1.5) * r * 0.05) for i in range(31)]
    d.line(pts, fill=AMBER, width=max(1, int(r * 0.06)))


def _panel(bg, border=None, bw=4):
    def f(d, im):
        w, h = im.size
        d.rectangle((0, 0, w, h), fill=bg)
        if border:
            d.rectangle((bw, bw, w - bw - 1, h - bw - 1), outline=border, width=bw)
    return f


def _sign(lines, bg, fg, kinds=None, border=None, weather_amt=0.1, seed=0, pad=0.1, logo_left=False, split=None):
    """Generic multi-line text sign. split: list of relative heights."""
    def f(d, im):
        w, h = im.size
        d.rectangle((0, 0, w, h), fill=bg)
        if border:
            b = max(2, int(min(w, h) * 0.035))
            d.rectangle((b, b, w - b - 1, h - b - 1), outline=border, width=b)
        x0 = w * pad * 0.5; x1 = w - x0
        if logo_left:
            r = h * 0.4
            logo(d, x0 + r, h / 2, r)
            x0 += 2 * r + h * 0.12
        n = len(lines)
        sp = split or [1.0 / n] * n
        y = h * pad
        H = h * (1 - 2 * pad)
        for i, t in enumerate(lines):
            hh = H * sp[i]
            col = fg[i] if isinstance(fg, list) else fg
            fit(d, (x0, y + hh * 0.06, x1, y + hh * 0.94), t, (kinds or ['bold'] * n)[i], col)
            y += hh
        return weather(im, seed, weather_amt) if weather_amt else im
    return f


def _swatch(c):
    return lambda d, im: d.rectangle((0, 0, im.size[0], im.size[1]), fill=c)


# ----------------------------------------------------------------------------- signs atlas
def _signs(A):
    A.add('shop_sign', 1000, 150, _sign(['PINE CREEK GENERAL STORE', 'OUTFITTERS  ·  BAIT & TACKLE  ·  HOT COFFEE  ·  MAPS  ·  ICE'],
                                         CREAM, [GREEN, RED], ['serif', 'bold'], border=GREEN, split=[0.68, 0.32], weather_amt=0.07, seed=1))
    A.add('canopy_brand', 560, 104, _sign(['PINE CREEK FUEL'], CREAM, GREEN, ['black'], logo_left=True, weather_amt=0.06, seed=2, pad=0.12))

    def roundel(d, im):
        w, h = im.size
        d.rectangle((0, 0, w, h), fill=CREAM); logo(d, w / 2, h / 2, h * 0.44)
    A.add('canopy_logo', 104, 104, roundel)

    def pylon(d, im):
        w, h = im.size
        d.rectangle((0, 0, w, h), fill=GREEN)
        logo(d, w / 2, h * 0.36, h * 0.3)
        fit(d, (w * 0.06, h * 0.7, w * 0.94, h * 0.84), 'PINE CREEK', 'black', CREAM)
        fit(d, (w * 0.2, h * 0.84, w * 0.8, h * 0.96), 'FUEL', 'black', AMBER)
        return weather(im, 3, 0.06)
    A.add('pylon_head', 352, 256, pylon)
    A.add('pylon_tab_1', 352, 80, _sign(['DIESEL  ·  PROPANE  ·  ICE'], CREAM, GREEN, ['black'], weather_amt=0.07, seed=4))
    A.add('pylon_tab_2', 352, 80, _sign(['GENERAL STORE  ·  AUTO REPAIR'], RED, CREAM, ['black'], weather_amt=0.07, seed=5))
    A.add('garage_sign', 760, 118, _sign(['JUNCTION AUTO REPAIR', 'TIRES  ·  LUBE  ·  BRAKES  ·  WELDING  ·  TOWING'],
                                          (214, 207, 188), [(120, 28, 22), INK], ['black', 'bold'], split=[0.66, 0.34], weather_amt=0.22, seed=6))

    def open_sign(d, im):
        w, h = im.size
        d.rectangle((0, 0, w, h), fill=(14, 14, 20))
        d.rounded_rectangle((4, 4, w - 5, h - 5), radius=10, outline=(60, 120, 255), width=4)
        fit(d, (14, 12, w - 14, h - 12), 'OPEN', 'black', (255, 60, 50))
        return im.filter(ImageFilter.GaussianBlur(0.6))
    A.add('open_sign', 128, 64, open_sign)
    for i in (1, 2):
        A.add(f'bay_{i}', 56, 56, _sign([str(i)], (214, 207, 188), (120, 28, 22), ['black'], border=(120, 28, 22), weather_amt=0.2, seed=10 + i))
    A.add('air_sign', 128, 128, _sign(['AIR', 'WATER', 'FREE FOR CUSTOMERS'], (36, 81, 124), [CREAM, CREAM, AMBER], ['black', 'black', 'bold'],
                                      split=[0.4, 0.4, 0.2], border=CREAM, seed=13))
    A.add('propane_sign', 192, 96, _sign(['PROPANE', 'EXCHANGE · REFILL'], (225, 222, 212), [(170, 30, 25), INK], ['black', 'bold'],
                                         split=[0.62, 0.38], border=(170, 30, 25), seed=14))

    def ice(d, im):
        w, h = im.size
        for y in range(h):
            t = y / h
            d.line((0, y, w, y), fill=(int(20 + 60 * t), int(90 + 90 * t), int(170 + 70 * t)))
        fit(d, (w * 0.08, h * 0.08, w * 0.92, h * 0.72), 'ICE', 'black', (245, 250, 255), stroke=3, stroke_fill=(20, 60, 130))
        for k in range(26):
            x = random.Random(k).random() * w
            d.polygon([(x, 0), (x + 7, 0), (x + 3.5, 8 + random.Random(k + 99).random() * 18)], fill=(240, 248, 255))
        fit(d, (w * 0.1, h * 0.76, w * 0.9, h * 0.94), 'CUBED · BLOCK', 'bold', (235, 245, 255))
        return weather(im, 15, 0.08)
    A.add('ice_sign', 256, 150, ice)
    A.add('no_smoking', 96, 128, _sign(['NO', 'SMOKING', 'STOP', 'ENGINE'], (226, 222, 210), [(170, 30, 25), (170, 30, 25), INK, INK],
                                       ['black'] * 4, border=(170, 30, 25), seed=16))
    A.add('self_serve', 192, 56, _sign(['SELF SERVE  ·  PAY INSIDE'], GREEN, CREAM, ['black'], seed=17))
    for i in range(1, 5):
        A.add(f'pump_num_{i}', 48, 48, _sign([str(i)], GREEN, CREAM, ['black'], border=CREAM, weather_amt=0.05, seed=20 + i))

    def pump_face(d, im):
        w, h = im.size
        d.rectangle((0, 0, w, h), fill=(222, 218, 206))
        d.rectangle((0, 0, w, h * 0.1), fill=GREEN)
        fit(d, (w * 0.05, h * 0.015, w * 0.95, h * 0.085), 'PINE CREEK FUEL', 'black', CREAM)
        d.rounded_rectangle((w * 0.08, h * 0.13, w * 0.92, h * 0.5), radius=6, fill=(30, 32, 34))
        d.rounded_rectangle((w * 0.12, h * 0.16, w * 0.88, h * 0.47), radius=3, fill=(12, 14, 16))
        fit(d, (w * 0.1, h * 0.52, w * 0.9, h * 0.57), 'SELECT GRADE', 'bold', INK)
        for k, (nm, oc, c) in enumerate((('REGULAR', '87', (230, 230, 225)), ('PLUS', '89', (60, 110, 190)), ('PREMIUM', '91', (200, 50, 40)), ('DIESEL', '', (40, 130, 70)))):
            x0 = w * (0.07 + k * 0.22); x1 = x0 + w * 0.2
            d.rounded_rectangle((x0, h * 0.59, x1, h * 0.76), radius=5, fill=c, outline=INK, width=2)
            fit(d, (x0 + 3, h * 0.6, x1 - 3, h * 0.66), nm, 'bold', INK if k == 0 else CREAM)
            if oc:
                fit(d, (x0 + 4, h * 0.66, x1 - 4, h * 0.75), oc, 'black', INK if k == 0 else CREAM)
        d.rectangle((w * 0.08, h * 0.8, w * 0.92, h * 0.97), outline=INK, width=2)
        for k, t in enumerate(('1  LIFT NOZZLE', '2  SELECT GRADE', '3  PUMP FUEL', '4  PAY INSIDE')):
            fit(d, (w * 0.12, h * (0.815 + k * 0.038), w * 0.88, h * (0.85 + k * 0.038)), t, 'bold', INK, align='l')
        return weather(im, 30, 0.12)
    A.add('pump_face', 192, 256, pump_face)

    def pump_back(d, im):
        w, h = im.size
        d.rectangle((0, 0, w, h), fill=(222, 218, 206))
        d.rectangle((0, 0, w, h * 0.1), fill=GREEN)
        logo(d, w / 2, h * 0.36, w * 0.3)
        fit(d, (w * 0.08, h * 0.6, w * 0.92, h * 0.7), 'QUALITY FUELS', 'black', GREEN)
        fit(d, (w * 0.08, h * 0.7, w * 0.92, h * 0.77), 'SINCE 1958', 'bold', RED)
        d.rectangle((w * 0.08, h * 0.82, w * 0.92, h * 0.96), fill=(170, 30, 25))
        fit(d, (w * 0.1, h * 0.83, w * 0.9, h * 0.95), 'NO SMOKING', 'black', CREAM)
        return weather(im, 31, 0.14)
    A.add('pump_back', 192, 256, pump_back)
    A.add('phone_sign', 96, 48, _sign(['PHONE'], (36, 81, 124), CREAM, ['black'], border=CREAM, seed=33))
    A.add('parking_sign', 96, 128, _sign(['CUSTOMER', 'PARKING', 'ONLY'], (225, 222, 212), [GREEN, GREEN, RED], ['black'] * 3, border=GREEN, seed=34))
    A.add('office_sign', 192, 48, _sign(['OFFICE'], (214, 207, 188), (120, 28, 22), ['black'], weather_amt=0.18, seed=35))
    A.add('hours', 128, 160, _sign(['HOURS', 'MON – SAT', '6 AM – 9 PM', 'SUNDAY', '7 AM – 7 PM'], (240, 238, 230),
                                   [RED, INK, INK, INK, INK], ['black', 'bold', 'bold', 'bold', 'bold'], border=INK, weather_amt=0.04, seed=36))
    A.add('push', 56, 24, _sign(['PUSH'], (30, 30, 30), CREAM, ['black'], weather_amt=0, seed=37))
    A.add('employees', 160, 44, _sign(['EMPLOYEES ONLY'], (225, 222, 212), RED, ['black'], border=RED, weather_amt=0.05, seed=38))
    A.add('fridge_header', 512, 44, _sign(['ICE COLD DRINKS  ·  DAIRY  ·  JUICE  ·  WATER'], (24, 70, 130), (235, 245, 255), ['black'], weather_amt=0, seed=39))
    A.add('coffee_sign', 192, 96, _sign(['FRESH COFFEE', 'ALWAYS HOT · 99¢'], (60, 34, 20), [CREAM, AMBER], ['serif', 'bold'], split=[0.6, 0.4], weather_amt=0.04, seed=40))
    A.add('gear_sign', 400, 60, _sign(['OUTFITTERS — HUNTING · FISHING · CAMPING'], GREEN, CREAM, ['black'], weather_amt=0.04, seed=41))

    def newsbox(d, im):
        w, h = im.size
        d.rectangle((0, 0, w, h), fill=(36, 81, 124))
        fit(d, (w * 0.06, h * 0.03, w * 0.94, h * 0.17), 'VALLEY COURIER', 'serif', CREAM)
        d.rectangle((w * 0.1, h * 0.2, w * 0.9, h * 0.72), fill=(18, 22, 26))
        d.rectangle((w * 0.14, h * 0.23, w * 0.86, h * 0.69), fill=(226, 222, 210))
        fit(d, (w * 0.16, h * 0.24, w * 0.84, h * 0.31), 'Valley Courier', 'serif', INK)
        fit(d, (w * 0.16, h * 0.32, w * 0.84, h * 0.4), 'ELK HERD RETURNS', 'black', INK)
        d.rectangle((w * 0.18, h * 0.42, w * 0.52, h * 0.58), fill=(120, 130, 120))
        for k in range(8):
            d.line((w * 0.56, h * (0.43 + k * 0.02), w * 0.82, h * (0.43 + k * 0.02)), fill=(90, 90, 90), width=1)
        for k in range(4):
            d.line((w * 0.18, h * (0.61 + k * 0.02), w * 0.82, h * (0.61 + k * 0.02)), fill=(90, 90, 90), width=1)
        fit(d, (w * 0.1, h * 0.76, w * 0.9, h * 0.86), 'DAILY 75¢', 'black', AMBER)
        fit(d, (w * 0.1, h * 0.87, w * 0.9, h * 0.95), 'PULL TO OPEN', 'bold', CREAM)
        return weather(im, 42, 0.15)
    A.add('news_box', 128, 192, newsbox)
    A.add('diesel_tag', 96, 40, _sign(['DIESEL'], (40, 130, 70), CREAM, ['black'], weather_amt=0.05, seed=43))
    A.add('exit_sign', 96, 44, _sign(['EXIT'], (20, 20, 20), (60, 230, 90), ['black'], weather_amt=0, seed=44))
    A.add('clearance', 320, 40, _sign(['CLEARANCE 14 FT 6 IN'], (226, 193, 20), INK, ['black'], weather_amt=0.08, seed=45))
    for n, c in (('sw_white', (255, 255, 255)), ('sw_warm', (255, 232, 190)), ('sw_cool', (225, 240, 255)), ('sw_red', (255, 50, 40)),
                 ('sw_amber', (255, 170, 40)), ('sw_green', (70, 255, 110)), ('sw_led', (255, 246, 225))):
        A.add(n, 16, 16, _swatch(c))


# ----------------------------------------------------------------------------- labels atlas
def valley_map(d, im, here=True):
    w, h = im.size
    rnd = random.Random(7)
    d.rectangle((0, 0, w, h), fill=(226, 216, 186))
    n = fbm(w, h, 5, 11, base=3)
    a = np.asarray(im, np.float32).copy()
    # hypsometric tint + contours from the noise field
    lv = (n * 14).astype(int)
    edge = (np.roll(lv, 1, 0) != lv) | (np.roll(lv, 1, 1) != lv)
    tint = np.stack([196 + n * 40, 204 + n * 20, 150 + n * 30], -1)
    a = a * 0.35 + tint * 0.65
    a[edge] = a[edge] * 0.55 + np.array([120, 90, 50]) * 0.45
    im.paste(Image.fromarray(np.clip(a, 0, 255).astype('uint8')))
    d = ImageDraw.Draw(im)
    # lake + creek
    lake = [(w * (0.2 + 0.11 * math.cos(t) * (1 + 0.25 * math.sin(3 * t))), h * (0.33 + 0.08 * math.sin(t) * (1 + 0.2 * math.cos(2 * t)))) for t in np.linspace(0, 2 * math.pi, 40)]
    d.polygon(lake, fill=(120, 165, 196), outline=(60, 100, 140))
    creek = [(w * (0.28 + 0.62 * t + 0.03 * math.sin(t * 14)), h * (0.36 + 0.42 * t + 0.035 * math.sin(t * 9 + 1))) for t in np.linspace(0, 1, 50)]
    d.line(creek, fill=(70, 120, 170), width=max(2, w // 130))
    road = [(w * t, h * (0.62 + 0.05 * math.sin(t * 5 + 0.5))) for t in np.linspace(0, 1, 40)]
    d.line(road, fill=(110, 40, 30), width=max(3, w // 110)); d.line(road, fill=(235, 220, 180), width=1)
    trail = [(w * (0.5 + 0.02 * math.sin(t * 20)), h * (0.63 - 0.45 * t)) for t in np.linspace(0, 1, 30)]
    for i in range(0, len(trail) - 1, 2):
        d.line((trail[i], trail[i + 1]), fill=(60, 40, 20), width=2)
    # forest symbols
    for k in range(70):
        x, y = rnd.random() * w, rnd.random() * h
        if abs(y - h * 0.62) < h * 0.04:
            continue
        s = w / 110
        d.polygon([(x, y - s * 1.6), (x - s, y + s), (x + s, y + s)], fill=(60, 105, 70))
    f1 = max(9, w // 30)

    def mark(x, y, t, c=(150, 30, 25), dx=8, dy=-6, star=False):
        r = w / 75
        if star:
            pts = []
            for i in range(10):
                rr = r * (2.0 if i % 2 == 0 else 0.9); an = -math.pi / 2 + i * math.pi / 5
                pts.append((x + rr * math.cos(an), y + rr * math.sin(an)))
            d.polygon(pts, fill=c, outline=INK)
        else:
            d.ellipse((x - r, y - r, x + r, y + r), fill=c, outline=INK)
        d.text((x + dx, y + dy), t, font=font('bold', f1), fill=INK, stroke_width=2, stroke_fill=(236, 228, 204))
    mark(w * 0.5, h * 0.635, 'Pine Creek Junction', star=True, dx=12, dy=6)
    mark(w * 0.5, h * 0.2, 'Observation Tower', dx=10, dy=-8)
    mark(w * 0.3, h * 0.36, 'Lake Pier', dx=10, dy=4)
    mark(w * 0.8, h * 0.685, 'Creek Bridge', dx=-36, dy=14)
    d.text((w * 0.07, h * 0.24), 'Black Pine Lake', font=font('serif_i', f1), fill=(40, 70, 120))
    d.text((w * 0.6, h * 0.12), 'NORTH RIDGE', font=font('bold', f1), fill=(90, 70, 40))
    d.text((w * 0.08, h * 0.82), 'ELK MEADOWS', font=font('bold', f1), fill=(90, 70, 40))
    d.rectangle((0, 0, w - 1, h * 0.085), fill=GREEN)
    fit(d, (w * 0.03, h * 0.012, w * 0.97, h * 0.075), 'BLACK PINE VALLEY — VISITOR MAP', 'black', CREAM)
    # north arrow + scale
    ax, ay = w * 0.9, h * 0.84
    d.polygon([(ax, ay - h * 0.07), (ax - w * 0.02, ay), (ax + w * 0.02, ay)], fill=INK)
    d.text((ax - f1 * 0.35, ay + 2), 'N', font=font('black', f1), fill=INK)
    d.rectangle((w * 0.62, h * 0.93, w * 0.82, h * 0.94), fill=INK)
    d.text((w * 0.62, h * 0.945), '0        1 km', font=font('reg', max(8, f1 - 3)), fill=INK)
    if here:
        d.text((w * 0.27, h * 0.685), 'YOU ARE HERE', font=font('black', f1), fill=(170, 30, 25), stroke_width=2, stroke_fill=CREAM)
    d.rectangle((0, 0, w - 1, h - 1), outline=INK, width=3)
    return im


def deer(d, x, y, s, c=INK, antlers=True):
    """Simple stag silhouette, facing right; (x, y) = ground under body centre, s = body length."""
    d.ellipse((x - s * 0.5, y - s * 0.9, x + s * 0.5, y - s * 0.5), fill=c)
    for lx in (-0.4, -0.28, 0.28, 0.4):
        d.polygon([(x + s * lx - s * 0.035, y - s * 0.6), (x + s * lx + s * 0.035, y - s * 0.6), (x + s * lx + s * 0.02, y), (x + s * lx - s * 0.02, y)], fill=c)
    d.polygon([(x + s * 0.3, y - s * 0.85), (x + s * 0.5, y - s * 0.7), (x + s * 0.68, y - s * 1.2), (x + s * 0.56, y - s * 1.28)], fill=c)
    d.ellipse((x + s * 0.52, y - s * 1.38, x + s * 0.86, y - s * 1.16), fill=c)
    d.polygon([(x - s * 0.5, y - s * 0.82), (x - s * 0.6, y - s * 0.7), (x - s * 0.5, y - s * 0.7)], fill=c)
    if antlers:
        wdt = max(1, int(s * 0.035))
        for sgn in (-1, 1):
            bx, by = x + s * 0.62, y - s * 1.36
            tip = (bx + sgn * s * 0.16 - s * 0.05, by - s * 0.42)
            d.line((bx, by, bx + sgn * s * 0.1, by - s * 0.2, *tip), fill=c, width=wdt)
            d.line((bx + sgn * s * 0.1, by - s * 0.2, bx + sgn * s * 0.24, by - s * 0.3), fill=c, width=wdt)
            d.line((bx + sgn * s * 0.05, by - s * 0.1, bx + sgn * s * 0.18, by - s * 0.12), fill=c, width=wdt)


def bird(d, x, y, s, c=INK):
    d.line((x - s, y - s * 0.3, x - s * 0.35, y - s * 0.55, x, y, x + s * 0.35, y - s * 0.55, x + s, y - s * 0.3), fill=c, width=max(2, int(s * 0.14)))


def landscape(d, im, seed=0, sky=((150, 190, 225), (236, 214, 180)), deer_on=False):
    w, h = im.size
    rnd = random.Random(seed)
    for y in range(h):
        t = y / h
        d.line((0, y, w, y), fill=tuple(int(sky[0][i] * (1 - t) + sky[1][i] * t) for i in range(3)))
    for layer, (c, base, amp) in enumerate((((120, 140, 160), 0.5, 0.2), ((70, 100, 95), 0.62, 0.12), ((38, 66, 52), 0.76, 0.07))):
        pts = [(0, h)]
        ph = rnd.random() * 9
        for i in range(0, w + 8, 8):
            pts.append((i, h * (base - amp * abs(math.sin(i / w * (3 + layer * 2.3) + ph)) - amp * 0.3 * math.sin(i / w * 17 + ph))))
        pts.append((w, h))
        d.polygon(pts, fill=c)
    d.rectangle((0, h * 0.86, w, h), fill=(60, 105, 135))
    if deer_on:
        deer(d, w * 0.6, h * 0.86, h * 0.2, (20, 30, 25))
    bird(d, w * 0.25, h * 0.2, h * 0.05); bird(d, w * 0.36, h * 0.27, h * 0.035)


def _product(name, bg, fg, band=None, sub='', kind='black', pic=None):
    def f(d, im):
        w, h = im.size
        d.rectangle((0, 0, w, h), fill=bg)
        if band:
            d.rectangle((0, h * 0.62, w, h * 0.8), fill=band)
        if pic == 'circle':
            d.ellipse((w * 0.25, h * 0.36, w * 0.75, h * 0.36 + w * 0.5), fill=band or fg)
        if pic == 'deer':
            deer(d, w * 0.5, h * 0.62, w * 0.42, fg)
        fit(d, (w * 0.06, h * 0.06, w * 0.94, h * 0.32), name, kind, fg)
        if sub:
            fit(d, (w * 0.08, h * 0.82, w * 0.92, h * 0.95), sub, 'bold', fg)
        d.rectangle((0, 0, w - 1, h - 1), outline=tuple(int(c * 0.7) for c in bg), width=1)
    return f


def _labels(A):
    A.add('valley_map', 400, 400, lambda d, im: valley_map(d, im))

    def flyer(title, lines, bg, seed):
        def f(d, im):
            w, h = im.size
            d.rectangle((0, 0, w, h), fill=bg)
            fit(d, (w * 0.06, h * 0.04, w * 0.94, h * 0.26), title, 'black', INK)
            for i, t in enumerate(lines):
                fit(d, (w * 0.08, h * (0.3 + i * 0.13), w * 0.92, h * (0.41 + i * 0.13)), t, 'bold', (50, 50, 50))
            for i in range(7):
                d.line((w * (0.08 + i * 0.125), h * 0.86, w * (0.08 + i * 0.125), h), fill=(120, 120, 120), width=1)
            d.ellipse((w * 0.46, 2, w * 0.54, 2 + w * 0.08), fill=(180, 30, 30))
        return f
    A.add('flyer_1', 80, 104, flyer('LOST DOG', ['"BISCUIT" brown lab', 'last seen near', 'the creek bridge', 'reward — ask inside'], (240, 236, 220), 1))
    A.add('flyer_2', 80, 104, flyer('FIREWOOD', ['split & seasoned', 'half cord delivered', 'call the garage', 'ask for Walt'], (236, 226, 160), 2))
    A.add('flyer_3', 80, 104, flyer('HUNTER SAFETY', ['course starts', 'first Saturday', 'at the fire hall', 'sign up here'], (255, 190, 120), 3))
    A.add('flyer_4', 80, 104, flyer('FISHING DERBY', ['Black Pine Lake', 'biggest trout wins', 'kids fish free', 'weigh-in at the pier'], (170, 215, 235), 4))

    def poster_elk(d, im):
        w, h = im.size
        landscape(d, im, 5, deer_on=True)
        d.rectangle((0, 0, w, h * 0.14), fill=GREEN); fit(d, (6, 2, w - 6, h * 0.13), 'BLACK PINE VALLEY', 'black', CREAM)
        d.rectangle((0, h * 0.9, w, h), fill=CREAM); fit(d, (6, h * 0.91, w - 6, h * 0.99), 'WILD COUNTRY · EST. 1958', 'bold', GREEN)
    A.add('poster_elk', 160, 208, poster_elk)

    def poster_season(d, im):
        w, h = im.size
        d.rectangle((0, 0, w, h), fill=(240, 236, 222)); d.rectangle((0, 0, w, h * 0.13), fill=(170, 60, 25))
        fit(d, (6, 3, w - 6, h * 0.12), 'SEASON DATES', 'black', CREAM)
        rows = (('WHITETAIL — ARCHERY', 'SEP 15 – OCT 20'), ('WHITETAIL — RIFLE', 'NOV 1 – NOV 24'), ('ELK — DRAW ONLY', 'OCT 5 – OCT 19'),
                ('BLACK BEAR', 'SEP 1 – OCT 31'), ('WILD TURKEY', 'APR 12 – MAY 18'), ('WATERFOWL', 'OCT 10 – DEC 30'), ('TROUT (LAKE)', 'OPEN ALL YEAR'))
        for i, (a, b) in enumerate(rows):
            y = h * (0.16 + i * 0.105)
            if i % 2 == 0:
                d.rectangle((4, y, w - 4, y + h * 0.1), fill=(226, 220, 200))
            fit(d, (8, y + 2, w * 0.62, y + h * 0.05), a, 'bold', INK, align='l')
            fit(d, (8, y + h * 0.05, w * 0.9, y + h * 0.097), b, 'reg', (150, 40, 25), align='l')
        fit(d, (8, h * 0.91, w - 8, h * 0.98), 'LICENSES & TAGS SOLD HERE', 'black', GREEN)
    A.add('poster_season', 160, 208, poster_season)

    def poster_tyre(d, im):
        w, h = im.size
        d.rectangle((0, 0, w, h), fill=(232, 228, 214)); d.rectangle((0, 0, w, h * 0.2), fill=(30, 40, 70))
        fit(d, (6, 2, w - 6, h * 0.19), 'LUBRICATION CHART', 'black', CREAM)
        for i in range(6):
            y = h * (0.26 + i * 0.12)
            d.ellipse((10, y, 10 + h * 0.08, y + h * 0.08), outline=INK, width=2)
            for k in range(3):
                d.line((20 + h * 0.08, y + 3 + k * h * 0.03, w - 12 - (k * 23) % 40, y + 3 + k * h * 0.03), fill=(70, 70, 70), width=1)
    A.add('poster_lube', 128, 160, poster_tyre)
    cans = (('CHILI', (150, 40, 30), CREAM, AMBER), ('BEANS', (40, 80, 130), CREAM, (200, 90, 40)), ('SOUP', (200, 40, 40), CREAM, (240, 240, 240)),
            ('CORN', (230, 190, 50), INK, (60, 120, 60)), ('PEACHES', (240, 150, 70), INK, CREAM), ('STEW', (90, 60, 40), CREAM, (200, 150, 60)))
    for i, (n, bg, fg, bd) in enumerate(cans):
        A.add(f'can_{i + 1}', 72, 56, _product(n, bg, fg, band=bd, pic='circle'))
    boxes = (('OAT RINGS', (230, 180, 50), (120, 40, 30), (255, 240, 200)), ('TRAIL MIX', (90, 120, 70), CREAM, (200, 160, 90)), ('CRACKERS', (200, 60, 40), CREAM, (250, 220, 150)),
             ('PANCAKE MIX', (70, 110, 170), CREAM, (240, 210, 140)), ('INSTANT RICE', (240, 235, 220), (30, 90, 60), (220, 120, 40)), ('MAC & CHEESE', (40, 70, 150), (250, 200, 60), (250, 200, 60)),
             ('COCOA', (90, 50, 30), CREAM, (200, 60, 50)), ('GRANOLA', (190, 150, 90), INK, (110, 70, 40)))
    for i, (n, bg, fg, bd) in enumerate(boxes):
        A.add(f'box_{i + 1}', 60, 84, _product(n, bg, fg, band=bd, pic='circle'))
    bags = (('CHIPS', (220, 50, 40), (255, 235, 120), (255, 200, 60)), ('JERKY', (40, 40, 40), (230, 120, 40), (150, 40, 30)), ('PRETZELS', (50, 90, 160), CREAM, (220, 170, 90)), ('NUTS', (60, 120, 80), CREAM, (220, 190, 120)))
    for i, (n, bg, fg, bd) in enumerate(bags):
        A.add(f'bag_{i + 1}', 60, 76, _product(n, bg, fg, band=bd, pic='circle'))
    drinks = (('COLA', (140, 25, 25), CREAM), ('SPRING', (60, 140, 200), CREAM), ('ROOT BEER', (80, 45, 25), (240, 200, 120)), ('LEMON', (235, 215, 60), (40, 110, 60)),
              ('ORANGE', (240, 140, 30), CREAM), ('MILK', (240, 240, 235), (40, 80, 160)))
    for i, (n, bg, fg) in enumerate(drinks):
        A.add(f'drink_{i + 1}', 40, 72, _product(n, bg, fg, kind='black'))
    ammo = (('12 GA FIELD LOAD', '25 SHELLS · #6 SHOT', (40, 90, 55), (240, 220, 120)), ('.308 SOFT POINT', '20 CARTRIDGES · 150 GR', (150, 35, 30), CREAM),
            ('.22 LONG RIFLE', '50 ROUNDS', (230, 185, 45), INK), ('20 GA GAME LOAD', '25 SHELLS · #7½', (40, 60, 110), CREAM), ('.30-30 HUNTER', '20 CARTRIDGES', (60, 60, 60), (230, 150, 50)))
    for i, (n, s, bg, fg) in enumerate(ammo):
        A.add(f'ammo_{i + 1}', 104, 60, _product(n, bg, fg, sub=s, pic='deer' if i in (1, 4) else None))
    A.add('bino_box', 96, 96, _product('8×42', (25, 30, 35), (230, 160, 50), sub='FIELD BINOCULARS', pic='circle', band=(60, 70, 80)))
    A.add('boot_box', 128, 64, _product('RIDGELINE', (120, 85, 50), CREAM, sub='TRAIL BOOT · WATERPROOF'))
    A.add('lure_card', 44, 88, _product('LURE', (240, 235, 215), (200, 40, 40), band=(60, 140, 200), pic='circle'))
    A.add('knife_card', 44, 88, _product('KNIFE', (40, 50, 45), (230, 200, 120), band=(120, 120, 120)))

    def cover(title, c, seed, dr=False):
        def f(d, im):
            w, h = im.size
            landscape(d, im, seed, deer_on=dr)
            d.rectangle((0, 0, w, h * 0.3), fill=c)
            fit(d, (3, 2, w - 3, h * 0.16), title[0], 'black', CREAM); fit(d, (3, h * 0.16, w - 3, h * 0.29), title[1], 'bold', CREAM)
        return f
    A.add('map_cover_1', 64, 112, cover(('TRAIL MAP', 'BLACK PINE VALLEY'), GREEN, 1))
    A.add('map_cover_2', 64, 112, cover(('LAKES', '& STREAMS'), (36, 81, 124), 2))
    A.add('map_cover_3', 64, 112, cover(('ROAD ATLAS', 'NORTH COUNTY'), (150, 40, 30), 3))
    A.add('map_cover_4', 64, 112, cover(('FIELD GUIDE', 'TRACKS & SIGN'), (90, 70, 40), 4, True))
    for i in range(4):
        A.add(f'postcard_{i + 1}', 84, 56, (lambda s: (lambda d, im: landscape(d, im, 20 + s, sky=[((150, 190, 225), (236, 214, 180)), ((240, 150, 90), (250, 220, 150)), ((90, 110, 160), (220, 170, 150)), ((180, 205, 225), (240, 240, 235))][s], deer_on=s % 2 == 0)))(i))
    for i, (t, c) in enumerate((('OUTDOOR LIFE', (150, 40, 30)), ('ANGLER', (36, 81, 124)), ('TRUCK & TRAIL', (40, 40, 40)))):
        A.add(f'magazine_{i + 1}', 64, 86, cover((t, 'MONTHLY'), c, 30 + i, i == 0))

    def till(d, im):
        w, h = im.size
        d.rectangle((0, 0, w, h), fill=(12, 30, 40))
        fit(d, (6, 4, w - 6, h * 0.3), 'PINE CREEK STORE', 'bold', (120, 220, 200))
        fit(d, (6, h * 0.34, w - 6, h * 0.7), 'TOTAL  0.00', 'mono', (230, 255, 240))
        fit(d, (6, h * 0.74, w - 6, h * 0.95), 'READY', 'mono', (120, 220, 200))
    A.add('till_screen', 96, 64, till)

    def keypad(d, im):
        w, h = im.size
        d.rectangle((0, 0, w, h), fill=(40, 42, 46)); d.rectangle((5, 5, w - 6, h * 0.28), fill=(140, 170, 150))
        fit(d, (7, 7, w - 8, h * 0.26), 'INSERT CARD', 'mono', (20, 40, 30))
        for r in range(4):
            for c in range(3):
                x0 = 6 + c * (w - 12) / 3; y0 = h * 0.34 + r * h * 0.16
                col = (200, 200, 200) if r < 3 else ((200, 60, 50), (200, 200, 200), (60, 170, 80))[c]
                d.rounded_rectangle((x0 + 1, y0 + 1, x0 + (w - 12) / 3 - 2, y0 + h * 0.14), radius=2, fill=col)
    A.add('card_reader', 48, 80, keypad)

    def clock(d, im):
        w, h = im.size
        d.rectangle((0, 0, w, h), fill=(30, 30, 30)); d.ellipse((2, 2, w - 3, h - 3), fill=(240, 238, 228), outline=(20, 20, 20), width=4)
        for i in range(12):
            a = i * math.pi / 6
            d.line((w / 2 + math.sin(a) * w * 0.36, h / 2 - math.cos(a) * h * 0.36, w / 2 + math.sin(a) * w * 0.42, h / 2 - math.cos(a) * h * 0.42), fill=INK, width=2)
        d.line((w / 2, h / 2, w / 2 + w * 0.2, h / 2 - h * 0.12), fill=INK, width=4); d.line((w / 2, h / 2, w / 2 - w * 0.08, h / 2 - h * 0.32), fill=INK, width=3)
        d.ellipse((w / 2 - 3, h / 2 - 3, w / 2 + 3, h / 2 + 3), fill=(170, 30, 25))
    A.add('clock', 88, 88, clock)

    def calendar(d, im):
        w, h = im.size
        landscape(d, im, 44, deer_on=True); d.rectangle((0, h * 0.5, w, h), fill=(245, 243, 236))
        fit(d, (4, h * 0.51, w - 4, h * 0.62), 'OCTOBER', 'black', (170, 30, 25))
        for r in range(5):
            for c in range(7):
                n = r * 7 + c - 1
                if 1 <= n <= 31:
                    d.text((5 + c * (w - 10) / 7, h * 0.64 + r * h * 0.07), str(n), font=font('reg', 8), fill=INK)
    A.add('calendar', 80, 106, calendar)

    def pegboard(d, im):
        w, h = im.size
        d.rectangle((0, 0, w, h), fill=(176, 142, 96))
        for y in range(6, h, 10):
            for x in range(6, w, 10):
                d.point((x, y), fill=(90, 70, 45)); d.point((x + 1, y), fill=(90, 70, 45))
        c = (48, 50, 54); rd = (160, 35, 28)
        x = 14
        for k in range(7):          # combination wrenches
            L = h * (0.75 - k * 0.07)
            d.line((x, 14, x, 14 + L), fill=(150, 152, 155), width=5)
            d.ellipse((x - 6, 8, x + 6, 20), outline=(150, 152, 155), width=3); d.ellipse((x - 5, 8 + L, x + 5, 20 + L), outline=(150, 152, 155), width=3)
            x += 17
        x += 8
        for k in range(5):          # screwdrivers
            d.rectangle((x - 4, 14, x + 4, 50), fill=rd if k % 2 else (220, 170, 40)); d.line((x, 50, x, 50 + 60 - k * 6), fill=(150, 152, 155), width=3)
            x += 15
        x += 12
        d.rectangle((x, 16, x + 9, 110), fill=(120, 80, 45)); d.rectangle((x - 16, 10, x + 26, 34), fill=c); x += 50      # hammer
        d.line((x, 14, x + 2, 120), fill=c, width=6); d.line((x + 18, 14, x + 16, 120), fill=c, width=6)
        d.polygon([(x - 6, 120), (x + 8, 120), (x + 14, 160), (x + 2, 160)], fill=rd); d.polygon([(x + 12, 120), (x + 26, 120), (x + 20, 160), (x + 8, 160)], fill=rd); x += 46   # pliers
        d.arc((x, 14, x + 70, 84), 180, 360, fill=c, width=7); d.line((x, 49, x, 130), fill=c, width=7); d.line((x, 130, x + 70, 130), fill=(150, 152, 155), width=3)
        d.rectangle((x - 6, 126, x + 6, 172), fill=rd); x += 92     # hacksaw
        d.rectangle((x, 20, x + 14, 150), fill=(215, 185, 40)); d.rectangle((x + 3, 60, x + 11, 110), fill=(120, 220, 160)); x += 30  # level
        for k in range(3):
            d.ellipse((x, 20 + k * 52, x + 40, 60 + k * 52), outline=(210, 120, 30), width=6)       # hose / cord coils
    A.add('pegboard', 384, 184, pegboard)
    for i, (n, bg, fg) in enumerate((('10W-30', (30, 30, 30), (240, 200, 60)), ('ATF', (160, 30, 25), CREAM), ('COOLANT', (40, 130, 80), CREAM), ('GEAR OIL', (36, 81, 124), CREAM))):
        A.add(f'oil_{i + 1}', 48, 72, _product(n, bg, fg, band=fg, sub='1 QT'))
    for i, (n, bg, fg) in enumerate((('OIL FILTER', (230, 120, 30), INK), ('BRAKE PADS', (30, 60, 120), CREAM), ('SPARK PLUGS', (225, 222, 212), (170, 30, 25)), ('V-BELT', (40, 40, 40), (240, 200, 60)))):
        A.add(f'parts_{i + 1}', 80, 52, _product(n, bg, fg, sub='PART NO. ' + str(4127 + i * 311)))

    def rates(d, im):
        w, h = im.size
        d.rectangle((0, 0, w, h), fill=(24, 40, 30)); d.rectangle((3, 3, w - 4, h - 4), outline=(190, 150, 90), width=4)
        fit(d, (10, 8, w - 10, h * 0.2), 'SHOP RATES', 'hand', (240, 240, 230))
        for i, t in enumerate(('OIL & FILTER ....... 29', 'TIRE REPAIR ........ 15', 'BRAKES / AXLE ...... 90', 'DIAGNOSTIC ......... 45', 'LABOR / HOUR ....... 60')):
            fit(d, (12, h * (0.24 + i * 0.145), w - 12, h * (0.36 + i * 0.145)), t, 'hand', (235, 235, 225), align='l')
    A.add('rates', 144, 108, rates)

    def monitor(d, im):
        w, h = im.size
        d.rectangle((0, 0, w, h), fill=(20, 40, 70)); d.rectangle((0, 0, w, h * 0.14), fill=(40, 80, 140))
        fit(d, (4, 1, w * 0.7, h * 0.13), 'WORK ORDERS', 'bold', (235, 240, 250), align='l')
        for i in range(6):
            d.rectangle((5, h * (0.2 + i * 0.13), w - 6, h * (0.3 + i * 0.13)), fill=(230, 234, 240) if i % 2 else (205, 212, 224))
            d.line((9, h * (0.25 + i * 0.13), w * (0.4 + 0.07 * ((i * 5) % 4)), h * (0.25 + i * 0.13)), fill=(40, 50, 70), width=2)
    A.add('monitor', 112, 84, monitor)

    def keyboard(d, im):
        w, h = im.size
        d.rectangle((0, 0, w, h), fill=(52, 54, 58))
        for r in range(4):
            for c in range(14):
                d.rectangle((3 + c * (w - 6) / 14, 3 + r * (h - 6) / 4, 3 + (c + 1) * (w - 6) / 14 - 2, 3 + (r + 1) * (h - 6) / 4 - 2), fill=(26, 27, 30))
    A.add('keyboard', 112, 40, keyboard)

    def chest(d, im):
        w, h = im.size
        d.rectangle((0, 0, w, h), fill=(168, 38, 27))
        ys = [0.02, 0.1, 0.18, 0.28, 0.4, 0.54, 0.7, 0.86]
        for a, b in zip(ys, ys[1:] + [0.99]):
            d.rectangle((4, h * a + 2, w - 5, h * b - 2), outline=(90, 18, 14), width=2)
            d.rectangle((w * 0.12, h * a + 4, w * 0.88, h * a + 8), fill=(205, 208, 210))
    A.add('chest_front', 96, 120, chest)
    for i in range(4):          # fridge shelf rows: bottles / cans seen through the glass
        def frow(d, im, i=i):
            w, h = im.size
            d.rectangle((0, 0, w, h), fill=(226, 232, 236))
            rnd = random.Random(60 + i)
            pal = [(140, 25, 25), (60, 140, 200), (80, 45, 25), (235, 215, 60), (240, 140, 30), (240, 240, 235), (40, 130, 70), (90, 50, 130)]
            x = 3
            while x < w - 10:
                bw = 14 if i % 2 == 0 else 16
                c = pal[(int(x) // 48 + i * 3) % len(pal)]
                if i % 2 == 0:      # bottles
                    d.rounded_rectangle((x, h * 0.3, x + bw - 2, h - 2), radius=3, fill=c)
                    d.rectangle((x + bw * 0.3, h * 0.08, x + bw * 0.7 - 2, h * 0.32), fill=c); d.rectangle((x + bw * 0.25, h * 0.04, x + bw * 0.75 - 2, h * 0.1), fill=(230, 230, 230))
                    d.rectangle((x, h * 0.5, x + bw - 2, h * 0.74), fill=tuple(min(255, v + 70) for v in c))
                else:               # cans
                    d.rounded_rectangle((x, h * 0.28, x + bw - 2, h - 2), radius=2, fill=c); d.rectangle((x, h * 0.28, x + bw - 2, h * 0.34), fill=(200, 203, 205))
                    d.rectangle((x, h * 0.52, x + bw - 2, h * 0.7), fill=tuple(min(255, v + 80) for v in c))
                x += bw
            d.rectangle((0, h - 3, w, h), fill=(240, 240, 240))
        A.add(f'fridge_row_{i + 1}', 160, 44, frow)
    A.add('price_tags', 256, 14, lambda d, im: [d.rectangle((0, 0, 256, 14), fill=(235, 232, 220))] + [d.rectangle((4 + k * 21, 2, 20 + k * 21, 11), fill=(250, 250, 245) if k % 3 else (250, 220, 90), outline=(90, 90, 90)) for k in range(12)] and None)
    A.add('bait_sign', 128, 60, _sign(['LIVE BAIT', 'WORMS · MINNOWS'], (240, 236, 220), [(170, 30, 25), INK], ['black', 'bold'], split=[0.62, 0.38], weather_amt=0.03, seed=70))
    A.add('firewood_sign', 128, 60, _sign(['FIREWOOD', 'BUNDLE 6.00'], (90, 60, 35), [CREAM, AMBER], ['black', 'bold'], split=[0.6, 0.4], weather_amt=0.05, seed=71))
    A.add('license_sign', 160, 60, _sign(['LICENSES · TAGS', 'ASK AT COUNTER'], (226, 193, 20), [INK, INK], ['black', 'bold'], split=[0.58, 0.42], weather_amt=0.03, seed=72))

    def whiteboard(d, im):
        w, h = im.size
        d.rectangle((0, 0, w, h), fill=(238, 240, 238)); d.rectangle((0, 0, w - 1, h - 1), outline=(150, 150, 150), width=4)
        for i, (t, c) in enumerate((('F-150  brakes  THU', (30, 60, 150)), ('Ranger  clutch  WAIT PARTS', (170, 30, 25)), ('Tractor tire  FRI AM', (30, 60, 150)), ('Call Dale re: axle', (30, 110, 60)))):
            fit(d, (12, 10 + i * h * 0.22, w - 12, 10 + (i + 0.8) * h * 0.22), t, 'hand', c, align='l')
    A.add('whiteboard', 192, 94, whiteboard)

    def coffee_panel(d, im):
        w, h = im.size
        d.rectangle((0, 0, w, h), fill=(34, 34, 36))
        for k, t in enumerate(('REGULAR', 'DECAF', 'HOT WATER')):
            d.rounded_rectangle((4 + k * w / 3, h * 0.2, (k + 1) * w / 3 - 4, h * 0.8), radius=4, fill=(60, 34, 20) if k < 2 else (36, 81, 124))
            fit(d, (8 + k * w / 3, h * 0.35, (k + 1) * w / 3 - 8, h * 0.65), t, 'bold', CREAM)
    A.add('coffee_panel', 132, 40, coffee_panel)


# ----------------------------------------------------------------------------- decals atlas (RGBA)
def _rgba(rgb, alpha):
    h, w = alpha.shape
    a = np.zeros((h, w, 4), np.uint8)
    if isinstance(rgb, tuple):
        a[..., :3] = rgb
    else:
        a[..., :3] = np.clip(rgb, 0, 255)
    a[..., 3] = np.clip(alpha * 255, 0, 255)
    return Image.fromarray(a, 'RGBA')


def _edge(w, h, m=0.12):
    x = np.minimum(np.arange(w), np.arange(w)[::-1]) / (w * m)
    y = np.minimum(np.arange(h), np.arange(h)[::-1]) / (h * m)
    return np.clip(x, 0, 1)[None, :] * np.clip(y, 0, 1)[:, None]


def _decals(A, s=1.0):
    S = lambda v: max(8, int(v * s))

    def oil(seed, dark=0.85):
        def f(d, im):
            w, h = im.size
            yy, xx = np.mgrid[0:h, 0:w]
            n = fbm(w, h, 5, seed, base=3); n2 = fbm(w, h, 4, seed + 50, base=6)
            r = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2)) * (0.75 + 0.9 * n)
            a = np.clip((0.95 - r) * 3.0, 0, 1) * (0.45 + 0.55 * n2) * dark
            a += np.clip((0.45 - r) * 4, 0, 1) * 0.25
            rgb = np.stack([22 + 30 * n2, 18 + 22 * n2, 14 + 14 * n2], -1)
            return _rgba(rgb, np.clip(a, 0, 0.92) * _edge(w, h))
        return f
    for i in range(4):
        A.add(f'oil_{i + 1}', S(188), S(188), oil(100 + i, 0.9 - i * 0.1))
    A.add('stain_big', S(250), S(250), oil(110, 0.5))

    def streak(seed, rgb, strength=0.8, power=1.4):
        def f(d, im):
            w, h = im.size
            col = fbm(w, 1, 4, seed, base=4)[0]
            col = np.clip((col - 0.38) * 3.2, 0, 1) * np.clip(np.minimum(np.arange(w), np.arange(w)[::-1]) / (w * 0.2), 0, 1)
            ln = 0.45 + 0.55 * fbm(w, 1, 3, seed + 9, base=4)[0]
            yy = (np.arange(h) / h)[:, None]
            a = col[None, :] * np.clip(1 - yy / ln[None, :], 0, 1) ** power * (0.6 + 0.4 * fbm(w, h, 4, seed + 3, base=8)) * strength
            a *= np.clip(np.arange(h) / (h * 0.04), 0, 1)[:, None]
            n = fbm(w, h, 3, seed + 7)[..., None]
            return _rgba(np.array(rgb)[None, None, :] * (0.75 + 0.5 * n), a)
        return f
    for i in range(4):
        A.add(f'rust_{i + 1}', S(60), S(250), streak(200 + i, (132, 66, 26), 0.85))
    for i in range(2):
        A.add(f'leak_{i + 1}', S(90), S(250), streak(210 + i, (30, 27, 24), 0.7, 1.1))
    A.add('white_stain', S(120), S(250), streak(220, (222, 216, 204), 0.6, 1.0))

    def grime(seed, rgb, up=False):
        def f(d, im):
            w, h = im.size
            n = fbm(w, h, 5, seed, base=4)
            yy = (np.arange(h) / h)[:, None]
            t = yy if not up else 1 - yy
            a = np.clip(t ** 1.8 * (0.5 + 1.2 * n) - 0.05, 0, 1) * 0.72
            a *= np.clip((1 - t) / 0.03, 0, 1) if up else 1.0
            return _rgba(np.array(rgb)[None, None, :] * (0.8 + 0.4 * n[..., None]), a)
        return f
    A.add('grime_band', S(506), S(120), grime(230, (46, 40, 32)))
    A.add('moss_band', S(250), S(90), grime(231, (58, 74, 36)))
    A.add('splash_band', S(250), S(70), grime(232, (96, 82, 62)))

    def tyre(d, im):
        w, h = im.size
        a = np.zeros((h, w), np.float32)
        n = fbm(w, h, 4, 240, base=6)
        for cx in (0.27, 0.73):
            band = np.clip(1 - np.abs(np.arange(w) / w - cx) / 0.15, 0, 1)
            tread = 0.6 + 0.4 * np.sin(np.arange(w) / w * 90)
            a += (band * tread)[None, :] * (0.3 + 0.9 * n)
        return _rgba((24, 22, 20), np.clip(a, 0, 1) * 0.5 * _edge(w, h, 0.25))
    A.add('tyre_marks', S(120), S(500), tyre)

    def crack(seed):
        def f(d, im):
            w, h = im.size
            m = Image.new('L', (w, h), 0); dd = ImageDraw.Draw(m); rnd = random.Random(seed)
            for k in range(3):
                x, y = 4, h * (0.25 + 0.25 * k)
                pts = [(x, y)]
                while x < w - 6:
                    x += rnd.uniform(4, 14) * s + 2; y += rnd.uniform(-7, 7) * s
                    pts.append((x, min(h - 3, max(3, y))))
                    if rnd.random() < 0.18:
                        dd.line((x, y, x + rnd.uniform(-10, 10) * s, y + rnd.uniform(8, 26) * s * rnd.choice((-1, 1))), fill=150, width=1)
                dd.line(pts, fill=235, width=2 if k == 1 else 1)
            a = np.asarray(m.filter(ImageFilter.GaussianBlur(0.5)), np.float32) / 255 * _edge(w, h, 0.06)
            return _rgba((22, 20, 18), a * 0.9)
        return f
    A.add('crack_1', S(250), S(120), crack(250)); A.add('crack_2', S(250), S(120), crack(251))

    def paint(rgb, seed, wear=0.42):
        def f(d, im):
            w, h = im.size
            n = fbm(w, h, 5, seed, base=8)
            a = np.clip((n - wear + 0.3) * 4, 0.12, 1) * 0.95
            return _rgba(np.array(rgb)[None, None, :] * (0.85 + 0.25 * fbm(w, h, 3, seed + 1)[..., None]), a)
        return f
    A.add('line_white', S(28), S(250), paint((226, 224, 214), 260))
    A.add('line_yellow', S(28), S(250), paint((214, 172, 30), 261))
    def dbl(d, im):
        w, h = im.size
        n = fbm(w, h, 5, 262, base=8)
        xx = np.arange(w) / w
        m = ((xx < 0.36) | (xx > 0.64))[None, :]
        return _rgba((214, 172, 30), m * np.clip((n - 0.12) * 4, 0.12, 1) * 0.95)
    A.add('line_yellow2', S(60), S(250), dbl)

    def hatch(d, im):
        w, h = im.size
        yy, xx = np.mgrid[0:h, 0:w]
        st = (((xx + yy) / (w / 5.0)) % 1.0) < 0.42
        border = (xx < w * 0.05) | (xx > w * 0.95)
        n = fbm(w, h, 5, 270, base=8)
        a = (st | border) * np.clip((n - 0.15) * 4, 0.1, 1) * 0.92
        return _rgba((214, 172, 30), a)
    A.add('hatch', S(160), S(250), hatch)

    def stencil(text, seed, rgb=(226, 224, 214)):
        def f(d, im):
            w, h = im.size
            m = Image.new('L', (w, h), 0); fit(ImageDraw.Draw(m), (2, 2, w - 2, h - 2), text, 'black', 255)
            n = fbm(w, h, 5, seed, base=8)
            a = np.asarray(m, np.float32) / 255 * np.clip((n - 0.2) * 4, 0.15, 1) * 0.92
            return _rgba(rgb, a)
        return f
    A.add('stencil_nopark', S(250), S(56), stencil('NO PARKING', 280))
    A.add('stencil_stop', S(160), S(64), stencil('STOP', 281))

    def arrow(d, im):
        w, h = im.size
        m = Image.new('L', (w, h), 0)
        ImageDraw.Draw(m).polygon([(w * 0.5, h * 0.02), (w * 0.95, h * 0.4), (w * 0.66, h * 0.4), (w * 0.66, h * 0.98), (w * 0.34, h * 0.98), (w * 0.34, h * 0.4), (w * 0.05, h * 0.4)], fill=255)
        n = fbm(w, h, 5, 290, base=8)
        return _rgba((226, 224, 214), np.asarray(m, np.float32) / 255 * np.clip((n - 0.2) * 4, 0.15, 1) * 0.9)
    A.add('arrow', S(90), S(180), arrow)


# ----------------------------------------------------------------------------- screens (game overwrites these)
def _screen_prices(path):
    im = Image.new('RGB', (512, 512), (10, 10, 12)); d = ImageDraw.Draw(im)
    rows = (('REGULAR', '3.49', (255, 70, 50)), ('PLUS', '3.79', (255, 70, 50)), ('DIESEL', '3.99', (80, 255, 110)))
    for i, (n, p, c) in enumerate(rows):
        y = 10 + i * 168
        d.rectangle((8, y, 503, y + 156), outline=(60, 60, 60), width=3)
        fit(d, (22, y + 8, 300, y + 52), n, 'black', (236, 228, 204), align='l')
        fit(d, (40, y + 52, 430, y + 150), p, 'mono', c)
        fit(d, (432, y + 56, 496, y + 100), '9', 'mono', c); fit(d, (432, y + 100, 496, y + 136), '/10', 'bold', c)
    im.save(path)
    return path


def _screen_pump(path):
    im = Image.new('RGB', (256, 128), (118, 132, 112)); d = ImageDraw.Draw(im)
    fit(d, (8, 4, 60, 28), 'SALE $', 'bold', (26, 34, 26), align='l'); fit(d, (64, 2, 248, 58), '0.00', 'mono', (20, 28, 20), align='r')
    d.line((6, 62, 250, 62), fill=(70, 84, 68), width=2)
    fit(d, (8, 68, 60, 90), 'GALLONS', 'bold', (26, 34, 26), align='l'); fit(d, (64, 64, 248, 122), '0.000', 'mono', (20, 28, 20), align='r')
    im.save(path)
    return path


def build_station_atlases(outdir):
    os.makedirs(outdir, exist_ok=True)
    out = {}
    a = Atlas(1024); _signs(a); out['signs'] = a.pack(os.path.join(outdir, 'station_signs.png'))
    a = Atlas(1024); _labels(a); out['labels'] = a.pack(os.path.join(outdir, 'station_labels.png'))
    a = Atlas(1024, 'RGBA'); _decals(a); out['decals'] = a.pack(os.path.join(outdir, 'station_decals.png'))
    out['screen_prices'] = _screen_prices(os.path.join(outdir, 'screen_prices.png'))
    out['screen_pump'] = _screen_pump(os.path.join(outdir, 'screen_pump.png'))
    return out


def _info(A):
    def board(d, im):
        w, h = im.size
        d.rectangle((0, 0, w, h), fill=(232, 224, 198)); d.rectangle((0, 0, w, h * 0.12), fill=GREEN)
        fit(d, (10, 3, w - 10, h * 0.11), 'BLACK PINE VALLEY — WILDLIFE WATCH', 'black', CREAM)
        mp = Image.new('RGB', (int(h * 0.62), int(h * 0.62))); valley_map(ImageDraw.Draw(mp), mp, here=False)
        im.paste(mp, (int(w * 0.02), int(h * 0.16)))
        x0 = w * 0.02 + h * 0.62 + w * 0.02
        items = (('ELK', 'dawn & dusk, north meadows'), ('WHITE-TAILED DEER', 'forest edge, all day'), ('BLACK BEAR', 'berry slopes, late summer'),
                 ('BALD EAGLE', 'over the lake, mornings'), ('RED FOX', 'creek banks at dusk'))
        for i, (a, b) in enumerate(items):
            y = h * (0.17 + i * 0.125)
            if i < 2:
                deer(d, x0 + h * 0.05, y + h * 0.095, h * 0.07, (60, 45, 30), antlers=i == 0)
            elif i == 3:
                bird(d, x0 + h * 0.05, y + h * 0.06, h * 0.04, (60, 45, 30))
            else:
                d.ellipse((x0 + h * 0.01, y + h * 0.03, x0 + h * 0.09, y + h * 0.085), fill=(60, 45, 30)); d.ellipse((x0 + h * 0.07, y + h * 0.015, x0 + h * 0.105, y + h * 0.05), fill=(60, 45, 30))
            fit(d, (x0 + h * 0.13, y, w - 8, y + h * 0.055), a, 'black', (120, 40, 25), align='l')
            fit(d, (x0 + h * 0.13, y + h * 0.055, w - 8, y + h * 0.1), b, 'reg', INK, align='l')
        fit(d, (w * 0.03, h * 0.82, w * 0.97, h * 0.89), 'Stay quiet · Keep your distance · Pack out what you pack in', 'bold', INK)
        fit(d, (w * 0.03, h * 0.9, w * 0.97, h * 0.97), 'Platform height 9 m — max. 6 persons — hold the handrail', 'bold', (150, 40, 25))
        return weather(im, 300, 0.1)
    A.add('tower_board', 500, 300, board)
    A.add('pier_sign', 200, 110, _sign(['BLACK PINE LAKE', 'PUBLIC DOCK', 'NO DIVING · SHALLOW WATER'], (232, 224, 198), [GREEN, GREEN, (170, 30, 25)],
                                       ['black', 'black', 'bold'], split=[0.36, 0.34, 0.3], border=GREEN, weather_amt=0.16, seed=301))
    A.add('bridge_plaque', 130, 80, _sign(['PINE CREEK', 'BRIDGE', 'COUNTY ROAD 9 · 1961'], (88, 80, 62), [(214, 196, 150)] * 3, ['serif', 'serif', 'bold'],
                                         split=[0.36, 0.36, 0.28], border=(150, 135, 100), weather_amt=0.2, seed=302))
    A.add('bridge_limit', 100, 130, _sign(['WEIGHT', 'LIMIT', '12', 'TONS'], (236, 234, 226), [INK] * 4, ['black'] * 4, split=[0.2, 0.2, 0.38, 0.22],
                                          border=INK, weather_amt=0.14, seed=303))

    def marker(d, im):
        w, h = im.size
        d.rectangle((0, 0, w, h), fill=(226, 193, 20))
        for k in range(-4, 12):
            d.polygon([(0, k * h / 6), (w, k * h / 6 - w), (w, k * h / 6 - w + h / 12), (0, k * h / 6 + h / 12)], fill=INK)
        return weather(im, 304, 0.15)
    A.add('bridge_marker', 48, 140, marker)
    A.add('boat_name', 160, 36, _sign(['LADY PINE'], (226, 222, 208), (30, 70, 50), ['serif_i'], weather_amt=0.2, seed=305))
    A.add('boat_reg', 120, 28, _sign(['BP 4127'], (226, 222, 208), INK, ['black'], weather_amt=0.2, seed=306))


def build_struct_atlases(outdir):
    os.makedirs(outdir, exist_ok=True)
    out = {}
    a = Atlas(512); _info(a); out['info'] = a.pack(os.path.join(outdir, 'struct_info.png'))
    a = Atlas(512, 'RGBA'); _decals(a, 0.5); out['decals'] = a.pack(os.path.join(outdir, 'struct_decals.png'))
    return out


if __name__ == '__main__':
    import sys
    o = build_station_atlases(sys.argv[1]); print({k: (v[0] if isinstance(v, tuple) else v) for k, v in o.items()})
    o = build_struct_atlases(sys.argv[1]); print({k: v[0] for k, v in o.items()})
