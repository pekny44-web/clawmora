"""Audio: the user's voice (unedited, only shifted for silent cards), an original synthesized music bed,
SFX placed from shot events, a level-locked mix and loudness to -14 LUFS."""
import json, os, re, subprocess
import numpy as np, soundfile as sf
from scipy.signal import butter, lfilter, sosfilt, sosfiltfilt

SR = 48000
rng = np.random.default_rng(5)


def lp(x, fc, o=2): b, a = butter(o, fc / (SR / 2), 'low'); return lfilter(b, a, x)
def hp(x, fc, o=2): b, a = butter(o, fc / (SR / 2), 'high'); return lfilter(b, a, x)
def bp(x, f1, f2): b, a = butter(2, [f1 / (SR / 2), f2 / (SR / 2)], 'band'); return lfilter(b, a, x)
def hz(n): return 440 * 2 ** ((n - 69) / 12)


def place(buf, x, t, gain=1.0, pan=0.0):
    i = int(t * SR)
    if i < 0: x = x[-i:]; i = 0
    if x.ndim == 1:
        l, r = np.cos((pan + 1) * np.pi / 4) * 1.414, np.sin((pan + 1) * np.pi / 4) * 1.414; x = np.stack([x * l, x * r], 1)
    j = min(i + len(x), len(buf))
    if i < len(buf): buf[i:j] += x[:j - i] * gain


# ---------------------------------------------------------------- instruments
def pluck(f, dur=0.34, amp=0.5, decay=10):
    n = int(dur * SR); t = np.arange(n) / SR; env = np.exp(-t * decay) * (1 - np.exp(-t * 500))
    return amp * env * (np.sin(2 * np.pi * f * t) + .5 * np.sin(4 * np.pi * f * t) + .22 * np.sin(6 * np.pi * f * t) + .1 * np.sin(8 * np.pi * f * t))
def bass(f, dur=0.42, amp=0.6):
    n = int(dur * SR); t = np.arange(n) / SR; env = np.exp(-t * 6) * (1 - np.exp(-t * 300))
    return amp * env * lp(np.sin(2 * np.pi * f * t) + .6 * np.sin(4 * np.pi * f * t) + .25 * np.sin(6 * np.pi * f * t), 900)
def vibes(f, dur=0.9, amp=0.2):
    n = int(dur * SR); t = np.arange(n) / SR; env = np.exp(-t * 4.5) * (1 - np.exp(-t * 900))
    return amp * env * (np.sin(2 * np.pi * f * t) + .3 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t * 14)) * (1 + .25 * np.sin(2 * np.pi * 5.5 * t))
def pad(freqs, dur, amp=0.05, lo=300, hi=3200, buzz=0.5):
    n = int(dur * SR); t = np.arange(n) / SR; out = np.zeros(n)
    for f in freqs:
        for d in (-1.8, 0, 2.1):
            ph = ((f + d) * t) % 1; out += (2 * ph - 1) + buzz * np.sign(np.sin(2 * np.pi * (f + d) * t))
    out = bp(out, lo, hi); env = np.minimum(1, t / .12) * np.minimum(1, (dur - t) / .2) * (1 + .12 * np.sin(2 * np.pi * 5 * t))
    return amp * out * env / len(freqs)
def brush(amp=0.06, dur=0.07):
    n = int(dur * SR); return amp * hp(rng.standard_normal(n), 5500) * np.exp(-np.arange(n) / SR * 55)
def kick(amp=0.4):
    n = int(.22 * SR); t = np.arange(n) / SR; return amp * np.sin(2 * np.pi * (48 + 70 * np.exp(-t * 34)) * t) * np.exp(-t * 15)
def snap(amp=.12):
    n = int(.12 * SR); t = np.arange(n) / SR; return amp * bp(rng.standard_normal(n), 1200, 6000) * np.exp(-t * 40)


# ---------------------------------------------------------------- moods (original progressions)
MOODS = {
    # bpm, chords [(root midi, [chord midi])], bass walk offsets, motifs, pad (lo, hi, buzz), drums
    "mystery": dict(bpm=104, prog=[(45, [57, 60, 64]), (41, [53, 57, 60]), (38, [50, 53, 57]), (40, [52, 56, 59])],
                    walk=[[0, 3, 7, 3], [0, 4, 7, 4], [0, 3, 7, 10], [0, 4, 7, 11]],
                    motifs=[[76, None, 75, 76, None, 72, None, None], [None, 69, None, 72, 71, None, 69, None], [77, None, 76, 74, None, 72, None, 74], [None, 71, 72, None, 76, None, 80, None]],
                    pad=(300, 3200, .5), drums="swing"),
    "upbeat": dict(bpm=112, prog=[(48, [60, 64, 67]), (43, [55, 59, 62]), (45, [57, 60, 64]), (41, [53, 57, 60])],
                   walk=[[0, 7, 12, 7], [0, 7, 12, 7], [0, 7, 12, 7], [0, 7, 12, 7]],
                   motifs=[[72, None, 76, None, 79, None, 76, None], [74, None, 79, None, 83, None, 79, 77], [76, None, 72, None, 69, None, 72, None], [77, 76, 74, None, 72, None, None, None]],
                   pad=(400, 4000, .2), drums="pop"),
    "dramatic": dict(bpm=84, prog=[(38, [50, 53, 57]), (46, [58, 62, 65]), (41, [53, 57, 60]), (45, [57, 61, 64])],
                     walk=[[0, 0, 12, 0], [0, 0, 12, 0], [0, 0, 12, 0], [0, 0, 12, 7]],
                     motifs=[[74, None, None, 72, None, None, 69, None], [None, None, 74, None, 77, None, None, None], [72, None, None, 69, None, None, 65, None], [None, None, 73, None, 76, None, 73, None]],
                     pad=(200, 2200, .2), drums="heavy"),
    "calm": dict(bpm=76, prog=[(41, [53, 57, 60, 64]), (43, [55, 59, 62, 65]), (45, [57, 60, 64, 67]), (38, [50, 53, 57, 60])],
                 walk=[[0, 7, 12, 7], [0, 7, 12, 7], [0, 7, 12, 7], [0, 7, 12, 7]],
                 motifs=[[72, None, 76, None, 79, None, 76, None], [74, None, 77, None, 81, None, 77, None], [76, None, 79, None, 83, None, 79, None], [72, None, 77, None, 81, None, 77, None]],
                 pad=(250, 2400, .1), drums="none"),
    "tense": dict(bpm=96, prog=[(40, [52, 55, 59]), (40, [52, 55, 60]), (41, [53, 56, 60]), (39, [51, 55, 58])],
                  walk=[[0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]],
                  motifs=[[None, 76, None, None, 75, None, None, None], [None, None, 79, None, None, 78, None, None], [None, 77, None, None, 76, None, None, None], [None, None, 75, None, 74, None, 71, None]],
                  pad=(180, 1800, .3), drums="pulse"),
}


def music_bed(L, mood, mutes):
    M = MOODS.get(mood, MOODS["mystery"]); beat = 60 / M["bpm"]; e8 = beat / 2; bar = 4 * beat
    out = np.zeros((int((L + 3) * SR), 2)); t = 0.0; bi = 0
    while t < L:
        sec = (bi // 8) % 6  # arrangement: every 8 bars change texture
        root, ch = M["prog"][bi % 4]; muted = any(a - bar * .5 < t < b - .1 for a, b in mutes)
        if not muted:
            lo, hi, bz = M["pad"]
            place(out, pad([hz(n) for n in ch], bar * .98, 0.05 if sec != 3 else .035, lo, hi, bz), t, 1.0, -0.2)
            if sec != 3:
                for i, off in enumerate(M["walk"][bi % 4]): place(out, bass(hz(root + off), beat * .95, .55), t + i * beat)
            if M["drums"] != "none" and sec not in (0, 3):
                for i in (1, 3): place(out, sum(pluck(hz(n + 12), .2, .16) for n in ch[:3]), t + i * beat, 1.0, 0.25)
            if (bi % 2 == 0 and sec in (1, 2, 4)) or sec == 5:
                mot = M["motifs"][(bi + sec) % 4]
                for i, n in enumerate(mot):
                    if n: place(out, vibes(hz(n), .8, .14), t + i * e8, 1.0, -0.3 + .08 * i)
            d = M["drums"]
            if d != "none" and sec not in (0, 3):
                for i in range(8): place(out, brush(.06 if i % 2 == 0 else .035), t + i * e8 + (0.03 if (i % 2 and d == "swing") else 0), 1.0, 0.3)
                for i in ((0, 2) if d in ("swing", "pop") else (0,) if d == "heavy" else (0, 1, 2, 3)): place(out, kick(.32 if d != "pulse" else .2), t + i * beat)
                if d == "pop":
                    for i in (1, 3): place(out, snap(.1), t + i * beat, 1.0, .1)
        t += bar; bi += 1
    return out


# ---------------------------------------------------------------- SFX
def whoosh(dur=0.5):
    n = int(dur * SR); x = rng.standard_normal(n); out = np.zeros(n); seg = 600
    for i in range(0, n, seg):
        u = i / n; fc = 350 + 5200 * np.sin(np.pi * u) ** 1.3; y = bp(x[i:i + seg], max(fc * .55, 120), min(fc * 1.6, 16000)); out[i:i + len(y)] = y
    return out * np.sin(np.pi * np.arange(n) / n) ** 2 * 1.3
def popfx(f0=340): n = int(.13 * SR); t = np.arange(n) / SR; return np.sin(2 * np.pi * (f0 + 900 * np.exp(-t * 42)) * t) * np.exp(-t * 34) * .6
def thud(big=True):
    n = int(.7 * SR); t = np.arange(n) / SR
    out = np.sin(2 * np.pi * (42 + 95 * np.exp(-t * 26)) * t) * np.exp(-t * 8) + lp(rng.standard_normal(n), 2800) * np.exp(-t * 38) * .7
    if big: out += hp(rng.standard_normal(n), 3500) * np.exp(-t * 7) * .22
    return out * .9
def tick(): n = int(.016 * SR); return hp(rng.standard_normal(n), 2800) * np.exp(-np.arange(n) / SR * 280) * .5
_STEP_CACHE = {}


def _single_steps(P, name, dur=.2):
    """Cut a recorded walking loop (e.g. step_wood, 20 s of footsteps) into single footsteps: onsets from the envelope,
    each slice dur s long with a 5 ms fade-in and a 60 ms fade-out. Returns a list of stereo clips (cached)."""
    if name in _STEP_CACHE: return _STEP_CACHE[name]
    c = sfx_clip(P, name); out = []
    if c is not None and len(c) > SR // 2:
        m = np.abs(c).mean(1); env = lp(m, 30, 1); thr = max(np.percentile(env, 90) * .5, env.max() * .3); n = int(dur * SR); gap = int(.35 * SR); i = 0
        while i < len(env) - n and len(out) < 24:
            if env[i] > thr and env[i] >= env[max(0, i - 200):i + 1].max():
                a_ = max(0, i - int(.01 * SR)); cl = c[a_:a_ + n].copy(); f1 = int(.005 * SR); f2 = int(.06 * SR)
                cl[:f1] *= np.linspace(0, 1, f1)[:, None]; cl[-f2:] *= np.linspace(1, 0, f2)[:, None]; out.append(cl); i += gap
            else: i += 64
    clean = []
    for cl in out:  # keep slices with exactly one hit (no second step / second walker inside)
        e_ = lp(np.abs(cl).mean(1), 30, 1); pk = e_.max() + 1e-9
        if int(((e_[1:] > pk * .5) & (e_[:-1] <= pk * .5)).sum()) == 1: clean.append(cl)
    out = clean or out[:1]
    _STEP_CACHE[name] = out; return out


def step(): n = int(.09 * SR); t = np.arange(n) / SR; return lp(rng.standard_normal(n), 1400) * np.exp(-t * 60) * .8 + np.sin(2 * np.pi * 150 * t) * np.exp(-t * 50) * .5
def shutter():
    out = np.zeros(int(.45 * SR)); a = tick() * 2.2; out[:len(a)] += a; k = int(.07 * SR); out[k:k + len(a)] += a
    t = np.arange(len(out)) / SR; out += hp(rng.standard_normal(len(out)), 6000) * np.exp(-t * 12) * .12; return out
def scribble(dur=.42): n = int(dur * SR); t = np.arange(n) / SR; return bp(rng.standard_normal(n), 1400, 5200) * (0.5 + 0.5 * np.sin(2 * np.pi * 13 * t)) * .26
def boom(): n = int(1.6 * SR); t = np.arange(n) / SR; return np.sin(2 * np.pi * 36 * t) * np.exp(-t * 2.4) * .8 + lp(rng.standard_normal(n), 180) * np.exp(-t * 3) * .4
def ding(): n = int(.9 * SR); t = np.arange(n) / SR; return (np.sin(2 * np.pi * 2637 * t) + .5 * np.sin(2 * np.pi * 3951 * t)) * np.exp(-t * 7) * .25
def paper(): n = int(.35 * SR); t = np.arange(n) / SR; return bp(rng.standard_normal(n), 900, 7000) * np.sin(np.pi * t / .35) ** 2 * .35
def sting():
    out = np.zeros(int(1.8 * SR))
    for n, g in ((45, .3), (57, .25), (64, .22), (68, .18), (72, .15)): out += np.pad(vibes(hz(n), 1.6, g) + pluck(hz(n), 1.6, .2, 4), (0, int(.2 * SR)))[:len(out)]
    return out
def dog_far():
    """Two soft barks far away in a park (synth stand-in; a recorded dog_far in the library wins)."""
    out = np.zeros(int(1.1 * SR))
    for k, t0 in enumerate((0.0, 0.34)):
        n = int(.16 * SR); t = np.arange(n) / SR; f = 520 - 260 * t / .16 + rng.uniform(-30, 30)
        ph = 2 * np.pi * np.cumsum(f) / SR; x = sum(np.sin(ph * h) / h for h in range(1, 9)) + .4 * rng.standard_normal(n)
        env = np.minimum(1, t / .008) * np.exp(-t * 18); y = bp(x * env, 380, 2200)
        a = int(t0 * SR); out[a:a + n] += y * (.8 if k == 0 else .6)
    out = lp(out, 1600) + .25 * np.concatenate([np.zeros(int(.09 * SR)), lp(out, 900)[:-int(.09 * SR)]])  # distance + a little park echo
    return out / (np.abs(out).max() + 1e-9) * .12


def _blast(kind="out"):
    """9. 12.: layered explosion (research: transient + low body + tail; the tail says where it happened).
    kind: out (open air, short dry tail), in (room / cellar: longer, denser), far (no crack, delayed rumble), near (through earth: muffled thump, grit)."""
    g = np.random.default_rng({"out": 11, "in": 12, "far": 13, "near": 14}[kind])
    d = {"out": 3.2, "in": 4.0, "far": 4.5, "near": 3.5}[kind]; n = int(d * SR); t = np.arange(n) / SR; w = g.standard_normal(n)
    crack = hp(w, 1500) * np.exp(-t * 45) * 1.1 + np.where(t < .004, 1.0, 0.0) * np.sign(w) * .6
    body = np.sin(2 * np.pi * np.cumsum(38 + 60 * np.exp(-t * 9)) / SR) * np.exp(-t * 2.6) + lp(w, 260) * np.exp(-t * 2.2) * 1.6
    mid = bp(w, 300, 2200) * np.exp(-t * 5) * .55
    tail = lp(g.standard_normal(n), 700) * np.exp(-t * (1.1 if kind != "in" else .8)) * np.minimum(1, t / .08) * .5
    if kind == "out": x = crack + body + mid + tail
    elif kind == "in":
        x = crack * .8 + body * 1.1 + mid + tail
        for k_, (dl, gn) in enumerate(((.023, .5), (.041, .38), (.067, .3), (.097, .22))):  # early reflections of a closed space
            j = int(dl * SR); x[j:] += lp(x[:-j], 2500 - 400 * k_) * gn
    elif kind == "far": x = lp(body * .9 + mid * .4 + tail * 1.4, 320); x *= np.minimum(1, t / .05)
    else:
        x = lp(body * 1.3 + tail * .6, 180) + np.where(t < .01, 1.0, 0.0) * lp(w, 400) * .5
        for _ in range(140):  # grit trickling down
            i = int(g.uniform(.25, 2.6) * SR); k = int(.01 * SR)
            if i + k < n: x[i:i + k] += hp(g.standard_normal(k), 2200) * np.exp(-np.arange(k) / SR * 400) * g.uniform(.03, .14)
    return x / (np.abs(x).max() + 1e-9) * (.95 if kind != "far" else .6)
def debris_fall():
    """Chunks landing and rattling (0.0-1.6 s), thinning out."""
    g = np.random.default_rng(15); n = int(1.8 * SR); x = np.zeros(n)
    for k in range(26):
        i = int(1.5 * (k / 26) ** 1.6 * SR + g.uniform(0, .05) * SR); m = int(.05 * SR)
        if i + m < n: x[i:i + m] += bp(g.standard_normal(m), 700, 5000) * np.exp(-np.arange(m) / SR * 90) * g.uniform(.2, .7) * (1 - k / 30)
    return x / (np.abs(x).max() + 1e-9) * .45


BLAST_SFX = ("blast", "blast_in", "blast_far", "blast_near", "debris")
BLAST_PEAK = 1.0
SFX = dict(dog_far=dog_far, pop=lambda: popfx(rng.uniform(320, 440)), thud=thud, whoosh=lambda: whoosh(.45), tick=tick, shutter=shutter, scribble=scribble,
           boom=boom, ding=ding, paper=paper, step=step, sting=sting,
           blast=lambda: _blast("out"), blast_in=lambda: _blast("in"), blast_far=lambda: _blast("far"), blast_near=lambda: _blast("near"), debris=debris_fall)


# ---------------------------------------------------------------- ambience (room tone, rain, clock, kettle, birds, crickets, wind, traffic)
def _pink(n):
    w = rng.standard_normal(n); return lp(w, 3000) + .5 * lp(w, 600) + .25 * lp(w, 150)
def amb_room(d): n = int(d * SR); return lp(rng.standard_normal(n), 120) * .25 + lp(rng.standard_normal(n), 400) * .02
def amb_rain(d, indoor=True):
    n = int(d * SR); x = bp(_pink(n), 400, 7000) * .12; t = np.arange(n) / SR
    for _ in range(int(d * (14 if indoor else 40))):  # individual drops
        i = rng.integers(0, max(1, n - 2000)); k = int(.012 * SR); x[i:i + k] += hp(rng.standard_normal(k), 2500) * np.exp(-np.arange(k) / SR * 300) * rng.uniform(.1, .35)
    x *= 1 + .15 * np.sin(2 * np.pi * .07 * t + rng.uniform(0, 6))
    return lp(x, 2200) * 1.6 if indoor else x
def amb_clock(d, period=1.0):
    n = int(d * SR); x = np.zeros(n); k = int(.02 * SR)
    for j, i in enumerate(range(int(rng.uniform(0, period) * SR), n - k, int(period * SR))):
        x[i:i + k] += bp(rng.standard_normal(k), 2500 if j % 2 else 1900, 6500) * np.exp(-np.arange(k) / SR * 260) * .35
    return x
def amb_kettle(d):
    n = int(d * SR); t = np.arange(n) / SR; ramp = np.clip(t / max(d, 1), 0, 1)
    x = lp(rng.standard_normal(n), 180) * .08 + bp(rng.standard_normal(n), 2500, 8000) * .05 * ramp
    for _ in range(int(d * 18)):
        i = rng.integers(0, max(1, n - 3000)); f = rng.uniform(300, 900); k = int(.03 * SR); tt = np.arange(k) / SR
        x[i:i + k] += np.sin(2 * np.pi * f * (1 + 3 * tt) * tt) * np.exp(-tt * 90) * .06
    return x
def amb_birds(d, density=1.0):
    n = int(d * SR); x = np.zeros(n)
    for _ in range(int(d * .8 * density)):
        i = rng.integers(0, max(1, n - SR)); f0 = rng.uniform(2200, 4200)
        for j in range(rng.integers(2, 5)):
            k = int(rng.uniform(.06, .14) * SR); tt = np.arange(k) / SR; f = f0 * (1 + rng.uniform(-.25, .35) * tt / tt[-1])
            seg = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / tt[-1]) ** 2 * .09; a = i + j * int(.16 * SR)
            if a + k < n: x[a:a + k] += seg
    return x
def amb_crickets(d):
    n = int(d * SR); t = np.arange(n) / SR; x = np.zeros(n)
    for f, per, ph in ((4600, .9, 0), (5100, 1.13, .4)):
        gate = ((t + ph) % per < .32) * (np.sin(2 * np.pi * 28 * t) > 0)
        x += np.sin(2 * np.pi * f * t) * lp(gate.astype(float), 400) * .035
    return x
def amb_wind(d):
    n = int(d * SR); t = np.arange(n) / SR; return bp(_pink(n), 150, 1200) * .1 * (.6 + .4 * np.sin(2 * np.pi * .09 * t + rng.uniform(0, 6)))
def amb_traffic(d):
    n = int(d * SR); t = np.arange(n) / SR; return lp(_pink(n), 500) * .12 * (.7 + .3 * np.sin(2 * np.pi * .05 * t))
AMB = dict(room=amb_room, rain=lambda d: amb_rain(d, True), rain_out=lambda d: amb_rain(d, False), clock=amb_clock, kettle=amb_kettle,
           birds=amb_birds, crickets=amb_crickets, wind=amb_wind, traffic=amb_traffic)
WORLD_K = ("wide", "dialogue", "walk", "closeup", "crowd", "skyline", "art")
from . import sound_sub62 as _S62  # 14. 12. (b59 window 6): submarine sounds for the sub62 sets (references/sub62.md "Sound")
SFX.update(_S62.SFX); AMB.update(_S62.AMB)
from . import sound_t78 as _T78  # 16. 12. (tempelhof78 window 6): jet cabin, cockpit, pistol (references/t78.md "Sound")
SFX.update(_T78.SFX); AMB.update(_T78.AMB)


def amb_layers(sp):
    """Ambience for a world shot from its set, time and weather: [(name, gain)]."""
    if "ambience" in sp: return [(a, 1.0) for a in (sp["ambience"] or [])]
    if sp.get("kind") == "art": return []  # P11: an art shot names its place sound itself (no default room tone for an unknown plate)
    s62_ = _S62.amb_default(sp, lambda n: _user_sound(None, n) is not None)  # 14. 12.: sub62 sets (new names, nothing old changes)
    if s62_ is not None: return s62_
    t78_ = _T78.amb_default(sp, lambda n: _user_sound(None, n) is not None)  # 16. 12.: t78 sets (RM_T78SND_OLD=1 = old rules)
    if t78_ is not None: return t78_
    st = sp.get("set", {"walk": "street", "skyline": "skyline"}.get(sp.get("kind", "wide"), "office")); tm = sp.get("time", "night")
    wx = set((sp.get("weather") or "").replace(",", "+").split("+")); out_door = st in ("park", "street", "skyline")
    has = lambda n: _user_sound(None, n) is not None
    L = [] if out_door else [("office" if st == "office" and has("office") else "room", 1.0)]
    if st in ("bedroom", "home") and tm == "night": L.append(("clock", .7))
    if st in ("bedroom", "home", "kitchen") and tm in ("morning", "dawn", "day") and not out_door: L.append(("birds_morning" if has("birds_morning") else "birds", .3))
    if st == "office": L.append(("clock", .45))
    if st == "kitchen" and sp.get("kettle", True): L.append(("kettle", .8))
    if st == "park":
        if tm == "night": L.append(("crickets", 1.0))
        elif tm == "dusk" and has("birds_evening"): L.append(("birds_evening", .9))
        elif tm in ("morning", "dawn") and has("birds_morning"): L.append(("birds_morning", 1.0))
        else: L.append(("birds", 1.0 if tm == "day" else .5))
        if has("stream"): L.append(("stream", .35))
    if st == "street" and has("cafe"): L.append(("cafe", .7))
    if st in ("street", "skyline"): L.append(("traffic", .5 if st == "street" else .5))
    if st == "bus": L.append(("traffic", .45 if sp.get("moving", True) else .3))  # 27. 11. 2026: city rumble under the bus
    if out_door or wx & {"fog", "leaves", "snow"}:
        L.append(("winter_wind" if "snow" in wx and has("winter_wind") else "wind", .8 if out_door else .35))
    if "rain" in wx: L.append(("rain_out" if out_door else "rain", 1.0))
    return L


def _load(path, n=None):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).copy()


def _loop(x, n, xf=3.0):
    """Loop a stereo clip to n samples with crossfades."""
    k = int(xf * SR); out = np.zeros((n, 2), np.float32); pos = 0
    if len(x) < 2 * k: k = len(x) // 4
    fade = np.linspace(0, 1, k, dtype=np.float32)[:, None]
    while pos < n:
        seg = x.copy()
        if pos > 0: seg[:k] *= fade
        seg[-k:] *= 1 - fade; j = min(n, pos + len(seg)); out[pos:j] += seg[:j - pos]; pos += len(seg) - k
    return out



# ---------------------------------------------------------------- upgrade 26. 11. 2026: voice polish, music playlist, dynamics, stereo ambience
def _sos(kind, fc, o=2): return butter(o, fc if np.isscalar(fc) else list(fc), kind, fs=SR, output='sos')


def voice_fx(m):
    """Gentle broadcast polish on the mono voice: rumble cut, warmth, presence, de-esser, 3:1 compressor."""
    m = sosfilt(_sos('high', 75), m)
    m = m + .16 * sosfiltfilt(_sos('low', 260), m) + .18 * sosfiltfilt(_sos('band', (1800, 3800)), m)
    sib = sosfiltfilt(_sos('band', (5000, 9500), 3), m)
    lev = lambda x, f: np.sqrt(np.maximum(sosfilt(_sos('low', f, 1), x * x), 1e-12))
    es, ef = lev(sib, 60), lev(m, 30); act = ef > np.percentile(ef, 60) * .3
    if act.any():
        ratio = es / ef; thr = np.percentile(ratio[act], 55)
        g = np.clip(thr / np.maximum(ratio, 1e-9), .45, 1); g = sosfilt(_sos('low', 40, 1), g)
        m = m - sib + sib * g
    e = lev(m, 12); db = 20 * np.log10(e)
    if act.any():
        thr = np.percentile(db[act], 45); over = np.maximum(db - thr, 0)
        gr = sosfilt(_sos('low', 18, 1), -over * (1 - 1 / 3.0)); m = m * 10 ** (gr / 20)
    return m


def _seamless(x, xf=2.0):
    """Make a clip loop without a seam (its end blended into its start); then any offset/tiling is clean."""
    k = min(int(xf * SR), len(x) // 4)
    if k < 10: return x
    f = np.linspace(0, 1, k, dtype=np.float32); f = f[:, None] if x.ndim == 2 else f
    y = x[:-k].copy(); y[:k] = x[:k] * f + x[-k:] * (1 - f); return y


def _tile(y, n, off):
    i = (np.arange(n) + off) % len(y); return y[i]


def _load_mono(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def _stereo_amb(y, n, width=.75):
    """Wide stereo from a mono loop: left and right read different parts of the recording."""
    o = int(rng.integers(0, len(y))); a = _tile(y, n, o); b = _tile(y, n, o + len(y) // 2)
    w = (1 - width) / 2; return np.stack([a * (1 - w) + b * w, b * (1 - w) + a * w], 1)


def _chain(files, start, n, xf=3.0):
    """n samples of music: whole tracks one after another (no looping of one track), 3 s crossfades, level-matched."""
    out = np.zeros((n, 2), np.float32); pos = 0; i = start; k = int(xf * SR); used = []
    fade = np.linspace(0, 1, k, dtype=np.float32)[:, None]
    while pos < n:
        f = files[i % len(files)]; x = _load(f); i += 1; used.append(os.path.basename(f))
        a = np.abs(x).mean(1); act = x[a > a.max() * .05] if a.max() > 0 else x
        x *= .1 / (np.sqrt((act ** 2).mean()) + 1e-9)
        nz = np.nonzero(a > a.max() * .01)[0]
        if len(nz): x = x[nz[0]:nz[-1] + 1]
        if len(x) < 2 * k: continue
        if pos > 0: x[:k] *= fade
        x[-k:] *= 1 - fade; j = min(n, pos + len(x)); out[pos:j] += x[:j - pos]; pos += len(x) - k
        if len(used) > 40: break
    return out, i, used


def music_dynamics(tl, N, shots_built):
    """Per-shot music moves: "music": "drop" (down to 15 %), "stop" (silence), "swell" (+3 dB); cue with "music_at"."""
    g = np.ones(N, np.float32); t = np.arange(N, dtype=np.float32) / SR
    for s, (pol_t,) in zip(tl.shots, shots_built):
        mv = s["spec"].get("music"); a = s.get("_mt", s["t0"]); b = s["t1"]
        if pol_t is not None:  # polaroid ending: lift the music for the payoff
            w = np.clip((t - pol_t) / 1.5, 0, 1); g *= 1 + .41 * w
        if mv not in ("drop", "stop", "swell"): continue
        lvl = {"drop": .15, "stop": 0.0, "swell": 1.41}[mv]
        w = np.clip(np.minimum((t - a) / .4, (b + 1.5 - t) / 1.5), 0, 1); g *= 1 + (lvl - 1) * w
    return g


LIB = os.environ.get("MT_LIB", os.path.expanduser("~/mt-lib"))  # channel sound library: amb/, sfx/, music/<mood>/
AUD = (".wav", ".mp3", ".ogg", ".m4a", ".flac")
# extra ambience names that only exist as recordings (skipped when the library is missing)
AMB_FILE_ONLY = ("office", "cafe", "fireplace", "candle_fire", "stream", "ocean", "birds_morning", "birds_evening", "night_field", "meadow", "rain_fading")


_UNLICENSED = set()


def licensed(P, path):
    """9. 12. (Fable §6 item 6): a recorded sound or track enters the mix only if P/credits.md has a line naming its file
    and a licence (licen…, CC0, CC BY, public domain). Engine-synthesised sounds need nothing. RM_LICENCE_OLD=1 = no check."""
    if os.environ.get("RM_LICENCE_OLD") == "1" or not P: return True
    cp = os.path.join(P, "credits.md"); b = os.path.basename(path).lower()
    lines = open(cp, encoding="utf-8").read().lower().splitlines() if os.path.exists(cp) else []
    neg = r"not verified|unverified|not checked|unknown|pending|todo|\?\?"  # 9. 12. (audit): "licence not verified" passed because it contains "licen"
    ok = any(b in l and re.search(r"licen|cc0|cc[ -]by|public domain", l) and (os.environ.get("RM_LICENCENEG_OLD") == "1" or not re.search(neg, l)) for l in lines)
    if not ok and path not in _UNLICENSED:
        _UNLICENSED.add(path); print(f"SKIPPED (no licence line in credits.md): {os.path.basename(path)}")
    return ok


def _user_sound(P, name, kind="amb"):
    # sonniss-doplnek (26. 11. 2026): Sonniss add-on unzipped into the library, searched for both kinds
    for d in ([os.path.join(P, "sounds")] if P else []) + [os.path.expanduser("~/mt-sounds"), os.path.join(LIB, kind), os.path.join(LIB, "sonniss-doplnek")]:
        if os.path.isdir(d):
            for f in sorted(os.listdir(d)):
                if os.path.splitext(f)[0].lower() == name and f.lower().endswith(AUD) and licensed(P, os.path.join(d, f)): return os.path.join(d, f)
    return None


_PAPERV = {}
def paper_variant(P, k):
    """18 Dec 2026 (his tempelhof78 note 17 Dec 01:57: "u každé mapy šustění ... aspoň 3 verze ... nebo klidně kratší, to je třeba 4s"):
    the k-th paper rustle, 0.45-0.9 s. Recordings named paper, paper2 ... paper9 or page_turn (P/sounds, ~/mt-sounds, the library)
    rotate; a recording is cut at a different place each time (start, length, level) with short fades. No recording: three synth
    rustles of different length and colour. RM_PAPERVAR_OLD=1 = the old single, whole clip."""
    if P not in _PAPERV:
        recs = [f for f in (_user_sound(P, n, "sfx") for n in ["paper"] + [f"paper{i}" for i in range(2, 10)] + ["page_turn"]) if f]
        _PAPERV[P] = [sfx_clip(P, os.path.splitext(os.path.basename(f))[0]) for f in dict.fromkeys(recs)]
    vs = _PAPERV[P]; r = np.random.default_rng(1000 + k)
    if vs:
        x = vs[k % len(vs)]; n = int(r.uniform(.45, .9) * SR)
        st = int(r.uniform(0, max(0, len(x) - n))) if len(x) > n else 0; c = x[st:st + n].copy()
    else:
        d, f1, f2 = ((.45, 900, 7000), (.6, 1500, 9000), (.8, 600, 5000))[k % 3]; n = int(d * SR); t = np.arange(n) / SR
        c = bp(r.standard_normal(n), f1, f2) * np.sin(np.pi * t / d) ** 2 * (.5 + .5 * np.abs(np.sin(2 * np.pi * r.uniform(5, 9) * t))) * .35
    fi, fo = min(int(.02 * SR), len(c) // 4), min(int(.18 * SR), len(c) // 2); env = np.ones(len(c))
    env[:fi] = np.linspace(0, 1, fi); env[-fo:] = np.linspace(1, 0, fo)
    return (c * (env[:, None] if c.ndim > 1 else env)) * r.uniform(.8, 1.0)


_SFXC = {}
def sfx_clip(P, name):
    """A recorded effect from P/sounds, ~/mt-sounds or the library (sfx/), level-matched to the synth set; else the synth."""
    uf = _user_sound(P, name, "sfx")
    if uf:
        if uf not in _SFXC:
            x = _load(uf); a = np.abs(x).max(1); act = x[a > a.max() * .1] if a.max() > 0 else x
            r = np.sqrt((act ** 2).mean()) + 1e-9; x = x * min(.15 / r, .9 / (a.max() + 1e-9)) * SFX_TRIM.get(name, 1.0)
            _SFXC[uf] = x
        return _SFXC[uf]
    if name in SFX:
        m = SFX[name](); return m
    if name in SFX_ALIAS: return sfx_clip(P, SFX_ALIAS[name])  # a close stand-in instead of silence when the library lacks it
    return None


# stand-ins for effects that only exist as recordings (library missing or older library)
SFX_ALIAS = {"bubble_pop": "pop", "soft_hit": "thud", "riser": "whoosh", "rewind": "whoosh", "breath_in": "soft_whoosh", "breath_out": "soft_whoosh",
             "soft_whoosh": "whoosh", "whoosh_air": "whoosh", "ui_pop": "pop", "light_switch": "lamp_click", "chime": "ding", "sparkle": "ding",
             # sonniss-doplnek2 (27. 11. 2026, YouTube Audio Library): stand-ins when the add-on is missing
             "pen_write": "scribble", "pen_strike": "scribble", "page_turn": "paper", "pen_click": "tape_click", "drawer_open": "paper",
             "paper_rip": "paper", "blinds": "window_open"}
# recorded effects that should sit lower than the level-matched set (distant / textures)
SFX_TRIM = {"dog_far": .4, "pen_write": .7, "blinds": .75, "drawer_open": .8,
            "crowd_laugh": .7, "crowd_laugh2": .7, "crowd_laugh3": .6, "applause_far": .55}  # 1. 12.: crowds sit under the voice


def ambience_track(P, tl, story, N):
    """Per-shot ambience with 0.6 s crossfades; graphics shots keep the last place's ambience at half level."""
    out = np.zeros((N, 2))
    if story.get("ambience") is False: return out
    cache = {}; last = []
    for s in tl.shots:
        sp = s["spec"]; kind = sp.get("kind", "wide")
        if kind == "title": continue
        layers = amb_layers(sp) if kind in WORLD_K else [(a, g * .5) for a, g in last]
        if kind in WORLD_K: last = layers
        jj = min(3.0, max(0.0, float(sp.get("j", 0) or 0))); ll = min(3.0, max(0.0, float(sp.get("l", 0) or 0)))  # 3. 12. (P2): J / L cut of the place sound
        a, b = s["t0"] - .3 - jj, s["t1"] + .3 + ll; d = b - a
        if d <= 0: continue
        n = int(d * SR); i_ = np.arange(n); fi = max(.6, jj) * SR; fo = max(.6, ll) * SR  # J: the place fades in over j s and is full at the cut; L: it fades out over l s into the next shot
        env = np.minimum(1, np.minimum(i_ / fi, (n - i_) / fo))[:, None]
        for name, g in layers:
            uf = _user_sound(P, name)
            if uf:
                if uf not in cache: cache[uf] = _seamless(_load_mono(uf))
                seg = _stereo_amb(cache[uf], n)
            elif name not in AMB: continue
            else:
                m = AMB[name](d); pan = rng.uniform(-.35, .35); seg = np.stack([m * (1 - pan) , m * (1 + pan)], 1)
            place(out, seg * env * g, max(0, a))
    return out


def file_bed(P, story, mood, L, mutes):
    """Music from the user's own tracks: story "music_files": {"calm": "music/x.mp3"} or files in P/music (or ~/mt-music)."""
    mf = story.get("music_files") or {}; path = mf.get(mood) or story.get("music")
    if path and not os.path.isabs(path): path = os.path.join(P, path)
    if path and os.path.exists(path) and not licensed(P, path): path = None
    if not path or not os.path.exists(path):
        for d in (os.path.join(P, "music"), os.path.expanduser("~/mt-music")):
            if os.path.isdir(d):
                fs = [os.path.join(d, f) for f in sorted(os.listdir(d)) if f.lower().endswith((".wav", ".mp3", ".ogg", ".m4a", ".flac")) and licensed(P, os.path.join(d, f))]
                if fs: path = fs[(sum(map(ord, mood)) % len(fs))] if len(fs) > 1 else fs[0]; break
    if not path or not os.path.exists(path):
        alias = {"mystery": "dreamy", "upbeat": "calm", "dramatic": "tense"}
        for m in (mood, alias.get(mood)):
            d = os.path.join(LIB, "music", m or "")
            if m and os.path.isdir(d):
                fs = sorted(os.path.join(d, f) for f in os.listdir(d) if f.lower().endswith(AUD) and licensed(P, os.path.join(d, f)))
                if fs:
                    seed = sum(map(ord, str(story.get("title") or P)))
                    if story.get("music_playlist", True) and len(fs) > 1: return _playlist(fs, seed, L, mutes, mood)
                    path = fs[seed % len(fs)]; break
    if not path or not os.path.exists(path): return None
    n = int((L + 3) * SR); x = _loop(_load(path), n); t = (np.arange(n) / SR).astype(np.float32); g = np.ones(n, np.float32)
    for (a, b) in mutes: g *= 1 - np.clip(np.minimum((t - a + .4) / .4, (b + .4 - t) / .4), 0, 1)
    print(f"music ({mood}): {os.path.basename(path)}"); x *= g[:, None]; del t, g; return x


def _playlist(fs, seed, L, mutes, mood):
    """Library music: a new track after every chapter card, tracks chained (never one track looped)."""
    n = int((L + 3) * SR); out = np.zeros((n, 2), np.float32); cuts = [0.0] + [b for (_, b) in mutes] + [L + 3]
    i = seed % len(fs); names = []
    for a, b in zip(cuts, cuts[1:]):
        i0, i1 = int(max(0, a - .4) * SR), min(n, int((b + .4) * SR))
        if i1 - i0 < SR: continue
        x, i, used = _chain(fs, i, i1 - i0); names += used
        k = min(int(1.5 * SR), len(x) // 3); x[:k] *= np.linspace(0, 1, k, dtype=np.float32)[:, None]
        out[i0:i1] += x
    t = (np.arange(n) / SR).astype(np.float32); g = np.ones(n, np.float32)
    for (a, b) in mutes: g *= 1 - np.clip(np.minimum((t - a + .4) / .4, (b + .4 - t) / .4), 0, 1)
    print(f"music ({mood}): " + ", ".join(dict.fromkeys(names))); out *= g[:, None]; return out


def build(P, mood=None, music_db=-17.0, sfx_db=-9.0, amb_db=-23.0):
    from .render import setup, _G, whip_flags
    from .shots import build as build_shot
    setup(P); tl = _G["tl"]; story = _G["story"]; mood = mood or story.get("mood", "mystery")
    from .render import voice_path
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", voice_path(P), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    vx = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).astype(np.float64)
    L = tl.duration; N = int(L * SR) + SR; voice = np.zeros((N, 2))
    for (a, b, o) in tl.voice_segments(): place(voice, vx[int(a * SR):int(b * SR)], o)
    if story.get("voice_fx", True):
        vm_ = voice_fx(voice.mean(1)); voice[:, 0] = vm_; voice[:, 1] = vm_; del vm_; print("voice: polish on (EQ, de-ess, 3:1 compression)")
    mutes = [(s["t0"], s["t1"]) for s in tl.shots if s["silent"] and s["spec"].get("kind") == "title" and not s["spec"].get("lines")]  # 29. 11.: a closing fact card ("lines") keeps its music
    def bed(m):
        fb = file_bed(P, story, m, L, mutes); return fb if fb is not None else music_bed(L, m, mutes)
    music = bed(mood)[:N].astype(np.float32); sfx = np.zeros((N, 2)); whips = whip_flags(tl)
    bsfx = np.zeros((N, 2))  # 9. 12.: blasts on their own bus - a long loud blast must not lower every other effect through the level lock
    secs = story.get("mood_sections")  # [[first_shot_index, mood], ...] -> crossfaded beds (2 s)
    if secs:
        bounds = [(tl.shots[k]["t0"], m) for k, m in secs] + [(L + 5, None)]
        tt_ = (np.arange(N) / SR).astype(np.float32); w = {}
        for (a0, m), (a1, _) in zip(bounds, bounds[1:]):
            g = np.clip((tt_ - a0 + 1) / 2, 0, 1) * np.clip((a1 + 1 - tt_) / 2, 0, 1)
            w[m] = np.maximum(w[m], g) if m in w else g
        del tt_; tot = sum(w.values()) + 1e-6
        out_ = np.zeros((N, 2), np.float32)
        for m in w:
            bd = music.astype(np.float32) if m == mood else bed(m)[:N].astype(np.float32)
            out_ += bd * (w[m] / tot)[:, None]; del bd
        del w, tot; music = out_.astype(np.float64); del out_
    for (a, b) in mutes:
        place(sfx, sfx_clip(P, "boom"), a, .6)
        tw = _user_sound(P, "typewriter", "sfx")
        if tw: place(sfx, sfx_clip(P, "typewriter")[:int(min(b - a - .3, 1.6) * SR)], a + .25, .45)
    pols = []; stepc = {}; paper_last = [-9.0, 0]  # 18. 12.: last paper rustle time, variant counter
    for i, s in enumerate(tl.shots):
        if whips[i]: place(sfx, sfx_clip(P, "whoosh"), s["t1"] - .3, .45, rng.uniform(-.3, .3))
        if s["spec"].get("kind") == "title" and not s["silent"]: place(sfx, sfx_clip(P, "boom"), s["t0"], .4)
        shot = build_shot(s, tl, _G["cast"], _G["env"]) if True else None
        evs_ = list(shot.sfx_events())
        for d_ in tl.inserts_of(i):  # 3. 12. (P2): the cutaways' own sounds (stamp, labels, sfx) - not their steps
            s_ = build_shot(d_, tl, _G["cast"], _G["env"]); evs_ += [e_ for e_ in s_.sfx_events() if not str(e_[0]).startswith("step")]; del s_
        for name, t in evs_:
            if name == "steps":
                walk_d = (s["t1"] - s["t0"]) if any(a.walk for a in shot.actors) else 1.1
                st_ = s["spec"].get("set", "street" if s["spec"].get("kind") == "walk" else "home")
                nm_ = {"park": "step_gravel", "street": "step_street", "skyline": "step_street"}.get(st_, "step_wood")
                uf_ = _user_sound(P, nm_, "sfx")
                if uf_:
                    if uf_ not in stepc: stepc[uf_] = _seamless(sfx_clip(P, nm_), .3)
                    n_ = int(walk_d * SR); seg_ = _tile(stepc[uf_], n_, int(rng.integers(0, len(stepc[uf_]))))
                    k_ = min(int(.25 * SR), n_ // 3); env_ = np.ones(n_); env_[:k_] = np.linspace(0, 1, k_); env_[-k_:] = np.linspace(1, 0, k_)
                    place(sfx, seg_ * env_[:, None], t + .1, .3)
                else:
                    one = _user_sound(P, "step", "sfx")  # one recorded step, repeated with small level changes
                    for k in range(int(walk_d / .285)):
                        c_ = sfx_clip(P, "step") * rng.uniform(.75, 1.0) if one else step()
                        place(sfx, c_, t + .1 + k * .285, .35, -.4 + .03 * k)
            elif name == "steps_n":  # a few steps while a character walks over to another one
                tm, d_ = t
                for k in range(max(2, int(d_ / .3))): place(sfx, step(), tm + .05 + k * .3, .3, rng.uniform(-.2, .2))
            elif name == "tick":
                for k in range(18): place(sfx, tick(), t + .05 + k * .07, .35, .2)
            elif name.startswith("step_"):  # 29. 11. (user: steps sounded like several people and ran past the cut): ONE footstep per contact
                one_ = _single_steps(P, name)
                if one_: place(sfx, one_[int(rng.integers(0, len(one_)))] * rng.uniform(.8, 1.0), t, .55, rng.uniform(-.15, .15))
            elif name == "paper" and os.environ.get("RM_PAPERVAR_OLD") != "1":  # 18. 12.: short, varied; labels within 0.5 s rustle once
                if t - paper_last[0] >= .5: place(sfx, paper_variant(P, paper_last[1]), t, .8, rng.uniform(-.3, .3)); paper_last[:] = [t, paper_last[1] + 1]
            elif name in BLAST_SFX:
                c = sfx_clip(P, name)
                if c is not None: place(bsfx, c, t, 1.0, 0.0)
            else:
                c = sfx_clip(P, name)
                if c is not None and os.environ.get("RM_SFXCUT_OLD") != "1":  # 10. 12. (his note: the 30 s car ran over three scenes): a clip ends with its shot + 0.5 s fade
                    n_ = int(max(.3, s["t1"] - t + .5) * SR)
                    if len(c) > n_: c = c[:n_].copy(); k_ = min(int(.5 * SR), n_ // 2); c[-k_:] *= np.linspace(1, 0, k_)[:, None] if c.ndim > 1 else np.linspace(1, 0, k_)
                if c is not None: place(sfx, c, t, .8 if name != "thud" else 1.0, rng.uniform(-.3, .3))
        if shot.pol: place(sfx, sfx_clip(P, "sting"), shot.pol["t"], .5)
        pols.append((shot.pol["t"] if shot.pol else None,)); mv_ = s["spec"].get("music")
        if mv_ in ("drop", "stop", "swell"):
            s["_mt"] = shot.cue(s["spec"].get("music_at")) if s["spec"].get("music_at") else s["t0"]
            if mv_ == "stop" and s["spec"].get("riser", story.get("riser", True)) is not False and _user_sound(P, "riser", "sfx"):
                rc = sfx_clip(P, "riser"); place(sfx, rc, max(0, s["_mt"] - len(rc) / SR), .55)  # tension builds into the silence before the payoff
        del shot; import gc; gc.collect()
    sfx += (lp(rng.standard_normal(N), 400) * 0.003)[:, None]
    # ---- level lock (gated RMS of the voice is the reference; the voice itself is untouched)
    vm = np.abs(voice).mean(1); env = lp(vm, 6, 1); gate = env > np.percentile(env[env > 0], 40) * .5 if (env > 0).any() else env > 0
    vref = np.sqrt(np.mean(voice[gate] ** 2)) if gate.any() else .1
    mref = np.sqrt(np.mean(music[np.abs(music).mean(1) > 1e-5] ** 2)) + 1e-9
    music *= vref * 10 ** (music_db / 20) / mref
    speech = np.clip(env / (np.percentile(env[gate], 50) + 1e-9), 0, 1) if gate.any() else np.zeros(N)
    duck = 1 - .45 * lp(speech, 3, 1).clip(0, 1); music *= duck[:, None]
    if story.get("music_dynamics", True): music *= music_dynamics(tl, N, pols)[:, None]
    tt = np.arange(N) / SR; music *= np.minimum(1, tt / .4)[:, None] * np.clip((L - .2 - tt) / 1.2, 0, 1)[:, None]
    srms = np.sqrt(np.mean(sfx[np.abs(sfx).mean(1) > 1e-3] ** 2)) + 1e-9 if (np.abs(sfx).mean(1) > 1e-3).any() else 1.0
    sfx *= vref * 10 ** (sfx_db / 20) / srms; vpk = np.abs(voice).max() + 1e-9; spk = np.abs(sfx).max()
    if spk > .7 * vpk: sfx *= .7 * vpk / spk
    bpk = np.abs(bsfx).max()
    if bpk > 0: sfx = sfx + bsfx * (BLAST_PEAK * vpk / bpk)  # loudest blast peak = BLAST_PEAK x the voice peak; final's limiter keeps true peak
    amb = ambience_track(P, tl, story, N)
    if np.abs(amb).max() > 0:
        arms = np.sqrt(np.mean(amb[np.abs(amb).mean(1) > 1e-6] ** 2)) + 1e-9; amb *= vref * 10 ** (amb_db / 20) / arms
        amb *= (1 - .25 * lp(speech, 3, 1).clip(0, 1))[:, None]
    if os.environ.get("RM_TAILFADE_OLD") != "1":  # 9. 12. (Fable §6 item 12): ambience and effects fade with the music (they ran to the last sample, a cut tail)
        tl_ = np.clip((L - .2 - tt) / 1.2, 0, 1)[:, None]; amb = amb * tl_; sfx = sfx * tl_
    mix = voice + music + sfx + amb
    os.makedirs(os.path.join(P, "work"), exist_ok=True); rawp = os.path.join(P, "work", "mix_raw.wav"); sf.write(rawp, mix[:int(L * SR)].astype(np.float32), SR)
    for nm, x in (("voice", voice), ("music", music), ("sfx", sfx), ("ambience", amb)): sf.write(os.path.join(P, "work", f"stem_{nm}.wav"), x[:int(L * SR)].astype(np.float32), SR)
    db = lambda x: 20 * np.log10(np.sqrt(np.mean(x[gate] ** 2)) + 1e-12)
    print(f"levels in speech: voice {db(voice):.1f} dBFS, music {db(music) - db(voice):+.1f} dB, sfx peak {20 * np.log10(np.abs(sfx).max() / vpk + 1e-9):+.1f} dB vs voice peak")
    return rawp


def loudness(src, dst, target=-14.0):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", src, "-af", f"loudnorm=I={target}:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True)
    m = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr)
    if not m: raise SystemExit("loudness measurement failed:\n" + r.stderr[-800:])
    js = json.loads(m[-1]); gain = target - float(js["input_i"])
    # 1. 12. 2026 (v8): true-peak limiter - the limiter runs 4x oversampled (192 kHz), so the peaks BETWEEN samples are caught too,
    # and sits at -1.9 dBFS to leave room for the AAC encoder's overshoot (ep. 3 measured +0.4 dB TP with the old sample limiter).
    # RM_LIMIT_OLD=1 = the old 0.84 sample-peak limiter.
    af = (f"volume={gain:.2f}dB,alimiter=limit=0.84:level=false" if os.environ.get("RM_LIMIT_OLD") == "1" else
          f"volume={gain:.2f}dB,aresample=192000,alimiter=limit=0.8:attack=1:release=60:level=false,aresample={SR}")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", af, "-ar", str(SR), dst], check=True)
    print(f"loudness: input {js['input_i']} LUFS -> gain {gain:+.1f} dB"); return dst


def mux_srt(P, out):
    from .render import setup, _G
    from .captions import srt
    setup(P); return srt(_G["tl"], out[:-4] + ".srt")


def mux(P, title="final"):
    v = os.path.join(P, "work", "video.mp4"); a = os.path.join(P, "work", "mix.wav")
    safe = re.sub(r"[^A-Za-z0-9_-]+", "_", title).strip("_") or "final"; os.makedirs(os.path.join(P, "out"), exist_ok=True)
    if os.environ.get("RM_RES", "1080") != "1080": safe += f"_{os.environ['RM_RES']}p"
    out = os.path.join(P, "out", f"{safe}.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", v, "-i", a, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", out], check=True)
    tp_fix(out)  # 1. 12. (v8): measure the true peak of the ENCODED audio and pull it under -1 dB if the codec pushed it over
    mb = os.path.getsize(out) / 1e6; lim = float(os.environ.get("RM_MAX_MB", "360"))
    if mb > lim: fit_size(out, lim)  # 29. 11.: the user can upload at most ~370 MB - encode to a target size instead of hoping
    print("final ->", out); mux_srt(P, out); return out


def true_peak(f):
    """-> (integrated LUFS, true peak dBTP) of a file's audio, measured like YouTube / check (ebur128, peak=true)."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", f, "-map", "0:a:0", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    I = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr); TP = re.findall(r"Peak:\s+(-?[\d.inf]+) dBFS", r.stderr)
    return (float(I[-1]) if I else None), (float(TP[-1]) if TP and TP[-1] not in ("-inf", "inf") else None)


def tp_fix(f, ceiling=-1.0, tries=3):
    """1. 12. 2026 (v8): after the AAC encode the true peak can sit above the limiter (ep. 3: +0.4 dB). Re-limit only the audio,
    4x oversampled, video copied (no re-encode of the picture), until the encoded file measures <= ceiling dBTP."""
    li, tp = true_peak(f)
    if tp is None or tp <= ceiling: print(f"  true peak {tp} dB, loudness {li} LUFS: ok"); return tp
    lim = .82
    for k in range(tries):
        if k: lim *= 10 ** ((ceiling - .3 - tp) / 20)  # first pass at -1.7 dBFS (oversampled), then down by the measured overshoot
        tmp = f[:-4] + "_tp.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-map", "0", "-c:v", "copy", "-af",
                        f"aresample=192000,alimiter=limit={lim:.3f}:attack=1:release=60:level=false,aresample=48000", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", tmp], check=True)
        os.replace(tmp, f); li, tp = true_peak(f)
        print(f"  true peak fix {k + 1}: limit {lim:.3f} -> {tp} dBTP, {li} LUFS")
        if tp is not None and tp <= ceiling: break
    return tp


def fit_size(f, max_mb=360.0):
    """29. 11.: re-encode f in place to at most max_mb (two-pass H.264 at the bitrate that fits, BT.709, audio copied).
    Two passes put the bits where the picture needs them, so the whole budget is used and no part starves."""
    import json as _j
    j = _j.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,size:stream=codec_type,bit_rate", "-of", "json", f],
                                capture_output=True, text=True, check=True).stdout)
    dur = float(j["format"]["duration"]); mb0 = int(j["format"]["size"]) / 1e6
    ab = next((int(s.get("bit_rate") or 256000) for s in j["streams"] if s["codec_type"] == "audio"), 256000)
    vb = int(max_mb * 8e6 * .97 / dur - ab)  # 3 % for the container
    big = f[:-4] + "_big.mp4"; os.replace(f, big); log = f[:-4] + "_2pass"
    tag = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
    base = ["ffmpeg", "-v", "error", "-y", "-i", big, "-c:v", "libx264", "-preset", "medium", "-b:v", str(vb), "-maxrate", str(int(vb * 2)),
            "-bufsize", str(int(vb * 4)), "-pix_fmt", "yuv420p", *tag, "-passlogfile", log]
    subprocess.run(base + ["-pass", "1", "-an", "-f", "mp4", os.devnull], check=True)
    subprocess.run(base + ["-pass", "2", "-c:a", "copy", "-movflags", "+faststart", f], check=True)
    for x in os.listdir(os.path.dirname(f) or "."):
        if x.startswith(os.path.basename(log)): os.remove(os.path.join(os.path.dirname(f) or ".", x))
    os.remove(big); mb = os.path.getsize(f) / 1e6
    print(f"  encoded to target size: {mb0:.0f} -> {mb:.0f} MB (limit {max_mb:.0f}, video {vb / 1e6:.1f} Mbit/s)"); return mb
