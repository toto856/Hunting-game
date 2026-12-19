"""Original stereo sound design synthesised with numpy (no samples, no music)."""
import wave
import numpy as np

def write_wav(path, x, sr):
    x = np.asarray(x, np.float64)
    peak = np.max(np.abs(x)) + 1e-9
    x = x / peak * 0.7  # about -3 dBFS peak
    pcm = (np.clip(x, -1, 1) * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(pcm.tobytes())

def _lp(x, a):
    """one-pole low-pass, a in (0,1): larger = brighter (vectorised via IIR approx)."""
    from scipy.signal import lfilter
    return lfilter([a], [1, a - 1], x)

def _bp(x, sr, lo, hi):
    from scipy.signal import butter, sosfilt
    sos = butter(2, [lo, hi], btype='band', fs=sr, output='sos')
    return sosfilt(sos, x)

def _lowp(x, sr, f):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(2, f, fs=sr, output='sos'), x)

class Mix:
    def __init__(self, dur, sr=48000, seed=1):
        self.sr = sr; self.n = int(dur * sr); self.t = np.arange(self.n) / sr
        self.L = np.zeros(self.n); self.R = np.zeros(self.n)
        self.rng = np.random.default_rng(seed)

    def noise(self):
        return self.rng.standard_normal(self.n)

    def add(self, sig, gain=1.0, pan=0.0):
        l = np.cos((pan + 1) * np.pi / 4); r = np.sin((pan + 1) * np.pi / 4)
        self.L += sig * gain * l * 1.414; self.R += sig * gain * r * 1.414

    def env(self, t0, t1, att=0.3, rel=0.5):
        t = self.t
        return np.clip((t - t0) / max(att, 1e-3), 0, 1) * np.clip((t1 - t) / max(rel, 1e-3), 0, 1)

    # ambiences ---------------------------------------------------
    def ocean(self, g=1.0):
        for ch in (-0.6, 0.6):
            n = _lowp(self.noise(), self.sr, 900)
            swell = 0.6 + 0.4 * np.sin(2 * np.pi * self.t * 0.13 + ch * 3) * np.sin(2 * np.pi * self.t * 0.07 + 1)
            self.add(n * swell * 0.5, g, ch)
            hiss = _bp(self.noise(), self.sr, 2500, 7000) * (0.5 + 0.5 * swell)
            self.add(hiss * 0.08, g, ch)

    def wind(self, g=1.0, bright=600):
        for ch in (-0.5, 0.5):
            n = _lowp(self.noise(), self.sr, bright)
            gust = 0.5 + 0.5 * np.sin(2 * np.pi * self.t * 0.09 + ch * 2) ** 2
            self.add(n * gust * 0.6, g, ch)

    def city(self, g=1.0):
        self.wind(g * 0.5, 400)
        hum = _lowp(self.noise(), self.sr, 220)
        self.add(hum * 0.8, g)
        for k in range(int(self.n / self.sr / 2)):  # distant car passes
            c = self.rng.uniform(0, self.n / self.sr); d = self.rng.uniform(2, 4)
            e = np.exp(-((self.t - c) / (d / 2.5)) ** 2)
            self.add(_bp(self.noise(), self.sr, 300, 1500) * e * 0.25, g, self.rng.uniform(-0.8, 0.8))

    def drone(self, f=55.0, g=1.0, det=0.3):
        s = np.zeros(self.n)
        for k, a in ((1, 1), (2, 0.4), (3, 0.18), (4, 0.08)):
            s += a * np.sin(2 * np.pi * f * k * self.t + 0.3 * np.sin(2 * np.pi * det * self.t * k))
        self.add(s * 0.15, g)

    def cabin(self, g=1.0):
        n = _lowp(self.noise(), self.sr, 350)
        self.add(n * 1.2, g)
        self.drone(110, g * 0.4, 0.1)

    def underwater(self, g=1.0):
        n = _lowp(self.noise(), self.sr, 180)
        self.add(n * 1.4, g)
        for k in range(int(self.n / self.sr * 1.5)):  # bubbles
            c = self.rng.uniform(0, self.n / self.sr); f0 = self.rng.uniform(300, 900)
            e = np.exp(-np.maximum(self.t - c, 0) * 18) * (self.t > c)
            ph = 2 * np.pi * np.cumsum(f0 * (1 + 2 * np.maximum(self.t - c, 0))) / self.sr
            self.add(np.sin(ph) * e * 0.08, g, self.rng.uniform(-0.7, 0.7))
        self.drone(40, g * 0.6, 0.05)

    def space(self, g=1.0):
        self.drone(48, g * 0.7, 0.04)
        n = _bp(self.noise(), self.sr, 80, 400)
        self.add(n * 0.25, g)

    def desert(self, g=1.0):
        self.wind(g * 1.2, 700)
        hiss = _bp(self.noise(), self.sr, 3000, 9000)
        self.add(hiss * 0.04 * (0.5 + 0.5 * np.sin(self.t * 0.6)), g)

    # cues --------------------------------------------------------
    def whoosh(self, tc, dur=1.2, g=1.0, pan_from=-0.7, pan_to=0.7):
        t = self.t
        e = np.exp(-((t - tc) / (dur / 3)) ** 2)
        n = self.noise()
        sweep = np.clip((t - (tc - dur / 2)) / dur, 0, 1)
        s = _bp(n, self.sr, 250, 2500) * e
        pan = pan_from + (pan_to - pan_from) * sweep
        l = np.cos((pan + 1) * np.pi / 4); r = np.sin((pan + 1) * np.pi / 4)
        self.L += s * l * g * 0.7; self.R += s * r * g * 0.7

    def mech(self, t0, t1, g=1.0, f=70):
        """soft mechanical slide: filtered rumble + gentle servo tone."""
        e = self.env(t0, t1, 0.4, 0.6)
        rum = _lowp(self.noise(), self.sr, 160) * 1.2
        servo = np.sin(2 * np.pi * np.cumsum(f * (1 + 0.5 * np.clip((self.t - t0) / (t1 - t0), 0, 1))) / self.sr)
        self.add((rum + servo * 0.25) * e, g)
        # clunks at start and end
        for tc in (t0, t1):
            k = np.exp(-np.maximum(self.t - tc, 0) * 25) * (self.t >= tc)
            self.add(np.sin(2 * np.pi * 60 * self.t) * k * 0.8 + _lowp(self.noise(), self.sr, 400) * k * 0.5, g)

    def tone(self, t0, t1, kind, g=1.0):
        """room tones for interior segments."""
        e = self.env(t0, t1, 0.5, 0.6)
        if kind == 'murmur':  # crowd / people
            s = _bp(self.noise(), self.sr, 200, 1200) * (0.6 + 0.4 * np.sin(self.t * 7.1) * np.sin(self.t * 3.3))
            self.add(s * 0.5 * e, g)
        elif kind == 'hum':  # electrical
            s = np.sin(2 * np.pi * 100 * self.t) * 0.3 + np.sin(2 * np.pi * 200 * self.t) * 0.12
            self.add(s * 0.5 * e, g)
        elif kind == 'machine':
            s = _lowp(self.noise(), self.sr, 300) * (0.7 + 0.3 * np.sign(np.sin(2 * np.pi * 9 * self.t)))
            s += np.sin(2 * np.pi * 47 * self.t) * 0.4
            self.add(s * 0.7 * e, g)
        elif kind == 'water':
            s = _bp(self.noise(), self.sr, 500, 4000) * (0.6 + 0.4 * np.sin(self.t * 2.1))
            self.add(s * 0.35 * e, g)
        elif kind == 'beep':
            s = np.sin(2 * np.pi * 1000 * self.t) * (np.mod(self.t, 1.0) < 0.08)
            self.add(s * 0.08 * e, g, 0.3)
            self.add(_bp(self.noise(), self.sr, 100, 400) * 0.3 * e, g)
        elif kind == 'crowd':
            s = _bp(self.noise(), self.sr, 300, 2500) * (0.7 + 0.3 * np.sin(self.t * 0.8))
            self.add(s * 0.9 * e, g)
        elif kind == 'echo':
            drip = np.zeros(self.n)
            for k in range(int((t1 - t0) * 1.2)):
                c = self.rng.uniform(t0, t1)
                drip += np.sin(2 * np.pi * 1400 * self.t) * np.exp(-np.maximum(self.t - c, 0) * 30) * (self.t >= c)
            self.add(drip * 0.15 + _lowp(self.noise(), self.sr, 120) * 0.4 * e, g)
        elif kind == 'train':
            s = _lowp(self.noise(), self.sr, 500) * (0.8 + 0.2 * np.sign(np.sin(2 * np.pi * 2.2 * self.t)))
            self.add(s * e, g)

    def pad(self, root=110.0, g=1.0, chord=(1, 1.5, 2, 2.52)):
        """very soft evolving harmonic bed (original, not music) to glue the edit."""
        s = np.zeros(self.n)
        for k, r in enumerate(chord):
            s += np.sin(2 * np.pi * root * r * self.t + 0.5 * np.sin(self.t * 0.2 + k)) * (0.5 + 0.5 * np.sin(self.t * 0.15 + k * 1.3))
        s = _lowp(s, self.sr, 1200)
        fade = np.clip(self.t / 2.0, 0, 1) * np.clip((self.t[-1] - self.t) / 2.0, 0, 1)
        self.add(s * 0.07 * fade, g)

    def out(self):
        fade = np.clip(self.t / 0.15, 0, 1) * np.clip((self.t[-1] - self.t) / 0.6, 0, 1)
        return np.stack([self.L * fade, self.R * fade], axis=1)
