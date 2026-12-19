"""14. 12. 2026 (his "A" 07:18, b59 window 6): synthesised submarine sounds for the sub62 sets (references/sub62.md "Sound").

The channel library has no sonar, hull or submarine recordings, and the episode's sound signature is "sonar ping + Dima's
pencil tapping a dot; hull groan under every blast" (b59 shotlist header). Engine-made sounds need no licence line
(audio.licensed). A recorded file of the same name in the library still wins (audio.sfx_clip / _user_sound).

Effects (audio.SFX): sonar_ping (an active ping through the hull, long tail), hull_groan (steel under pressure),
charge_near / charge_far (a depth charge heard from inside: thump, hull ring, rattle), pencil_tap, lamp_shutter (one
clack of a signal lamp; a burst of flashes = several), dive_klaxon (two dive-alarm blasts), jet_low (a plane low overhead),
cannon_burst (an aircraft cannon burst over water, 14 Dec).
Ambience (audio.AMB): sub_hum (motors, ventilation, a drip now and then), sub_silent (silent running: low hum, ticks,
drips), underwater (deep rumble, the destroyers' screws churning far above), ship_hum (a destroyer's bridge: engine
throb through the deck).
amb_default(spec) = the place sound of a sub62 set when the row names none (RM_SUB62SND_OLD=1 = the generic room tone, as before).
"""
import os

import numpy as np

from .audio import SR, lp, hp, bp


def _g(seed): return np.random.default_rng(seed)


def _norm(x, peak): return x / (np.abs(x).max() + 1e-9) * peak


def _echo(x, taps):
    y = x.copy()
    for dl, gn, fc in taps:
        j = int(dl * SR)
        if j < len(x): y[j:] += lp(x[:-j], fc) * gn
    return y


def sonar_ping():
    """A destroyer's active ping heard through the hull: a 0.35 s tone near 3.1 kHz, a soft attack, a long watery tail."""
    g = _g(21); d = 3.2; n = int(d * SR); t = np.arange(n) / SR
    f = 3100 + 40 * np.sin(2 * np.pi * 1.3 * t)
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, t / .015) * np.where(t < .35, 1.0, np.exp(-(t - .35) * 9))
    x = tone + .15 * bp(g.standard_normal(n), 2600, 3600) * np.exp(-t * 4)
    x = _echo(x, [(.21, .45, 2400), (.47, .3, 1800), (.83, .2, 1300), (1.3, .12, 1000)])
    return _norm(x * np.exp(-t * .9), .5)


def hull_groan():
    """Steel under pressure: a slow, uneven creak sliding between 70 and 240 Hz, 2.6 s."""
    g = _g(22); d = 2.6; n = int(d * SR); t = np.arange(n) / SR
    f = 90 + 120 * (.5 - .5 * np.cos(np.pi * t / d)) + 18 * np.sin(2 * np.pi * .9 * t) + 6 * g.standard_normal(n).cumsum() / np.sqrt(n)
    ph = 2 * np.pi * np.cumsum(f) / SR
    saw = sum(np.sin(ph * h) / h for h in range(1, 7))
    stick = (np.sin(2 * np.pi * 11 * t) > .2).astype(float) * .5 + .5  # stick-slip: the creak catches and lets go
    x = lp(saw * stick, 900) + .3 * bp(g.standard_normal(n), 150, 700)
    env = np.sin(np.pi * t / d) ** .7
    return _norm(x * env, .55)


def _charge(near=True):
    g = _g(23 if near else 24); d = 4.2 if near else 3.6; n = int(d * SR); t = np.arange(n) / SR; w = g.standard_normal(n)
    thump = np.sin(2 * np.pi * np.cumsum(28 + 50 * np.exp(-t * 7)) / SR) * np.exp(-t * (2.0 if near else 2.8))
    body = lp(w, 160) * np.exp(-t * 2.2) * 1.4
    ring = sum(np.sin(2 * np.pi * fr * t + k) * np.exp(-t * dc) * gn for k, (fr, dc, gn) in enumerate(((182, 1.6, .35), (417, 2.3, .22), (733, 3.4, .12))))
    x = thump * 1.3 + body + (ring if near else ring * .35)
    if near:
        for _ in range(90):  # bolts, cups and dust rattling after the hit
            i = int(g.uniform(.15, 1.8) * SR); k = int(.012 * SR)
            if i + k < n: x[i:i + k] += hp(g.standard_normal(k), 1800) * np.exp(-np.arange(k) / SR * 350) * g.uniform(.04, .16)
    else: x = lp(x, 260) * np.minimum(1, t / .06)
    return _norm(x, .95 if near else .6)


def charge_near(): return _charge(True)
def charge_far(): return _charge(False)


def pencil_tap():
    """One pencil point on paper over a table: a short dry tick."""
    g = _g(25); n = int(.08 * SR); t = np.arange(n) / SR
    x = bp(g.standard_normal(n), 1500, 6000) * np.exp(-t * 140) + np.sin(2 * np.pi * 900 * t) * np.exp(-t * 120) * .3
    return _norm(x, .3)


def lamp_shutter():
    """One open-and-close of a signal lamp's shutter: two metal clacks 0.12 s apart."""
    g = _g(26); n = int(.3 * SR); x = np.zeros(n)
    for a, gn in ((0.0, 1.0), (.12, .8)):
        k = int(.03 * SR); i = int(a * SR); tt = np.arange(k) / SR
        x[i:i + k] += (bp(g.standard_normal(k), 1200, 5200) + np.sin(2 * np.pi * 2300 * tt) * .4) * np.exp(-tt * 160) * gn
    return _norm(x, .32)


def dive_klaxon():
    """Two blasts of the dive alarm (a harsh square buzz near 330 Hz), 1.9 s."""
    n = int(1.9 * SR); t = np.arange(n) / SR; x = np.zeros(n)
    for a in (0.0, 1.0):
        on = (t >= a) & (t < a + .7); tt = t - a
        sq = np.sign(np.sin(2 * np.pi * (330 + 25 * np.minimum(1, tt / .15)) * t))
        x += np.where(on, sq, 0.0) * np.minimum(1, np.maximum(0, tt) / .02)
    x = bp(x, 250, 3000); x = _echo(x, [(.031, .4, 2000), (.057, .3, 1500)])
    return _norm(x, .4)


def jet_low():
    """A plane low overhead: noise rising and falling over 3.5 s, a whine on the way in, a rumble after."""
    g = _g(27); d = 3.5; n = int(d * SR); t = np.arange(n) / SR; w = g.standard_normal(n)
    env = np.exp(-((t - 1.4) / .7) ** 2)
    whine = np.sin(2 * np.pi * np.cumsum(1900 - 700 * np.tanh((t - 1.4) * 3)) / SR) * env * .15
    x = bp(w, 300, 5000) * env + lp(w, 200) * np.exp(-((t - 1.8) / 1.0) ** 2) * 1.2 + whine
    return _norm(x, .8)


def cannon_burst():
    """14. 12. (b59, his 15:29 "přelet stíhaček zvukový efekt střelby"): an aircraft cannon burst heard over water - 9 rounds at
    ~11 per second (sharp crack + low thump each), a slap of echo off the sea, 1.6 s. Starts on the cue word."""
    g = _g(28); d = 1.6; n = int(d * SR); x = np.zeros(n)
    for r in range(9):
        i = int((r / 11.0 + g.uniform(-.006, .006)) * SR); k = int(.11 * SR)
        if i + k >= n: break
        tt = np.arange(k) / SR; w = g.standard_normal(k)
        crack = hp(w, 1200) * np.exp(-tt * 90) * 1.1
        thump = np.sin(2 * np.pi * np.cumsum(70 + 90 * np.exp(-tt * 40)) / SR) * np.exp(-tt * 28) * 1.3
        x[i:i + k] += (crack + thump + lp(w, 700) * np.exp(-tt * 35) * .6) * g.uniform(.85, 1.0)
    x = _echo(x, [(.09, .35, 2500), (.21, .18, 1500)])
    return _norm(x, .85)


SFX = dict(cannon_burst=cannon_burst, sonar_ping=sonar_ping, hull_groan=hull_groan, charge_near=charge_near, charge_far=charge_far,
           pencil_tap=pencil_tap, lamp_shutter=lamp_shutter, dive_klaxon=dive_klaxon, jet_low=jet_low)


# ---------------------------------------------------------------- ambience
def _drips(x, g, per_s, lvl):
    n = len(x)
    for _ in range(int(n / SR * per_s)):
        i = int(g.uniform(0, max(1, n - SR))); k = int(.05 * SR); tt = np.arange(k) / SR
        x[i:i + k] += np.sin(2 * np.pi * g.uniform(900, 1600) * tt * (1 + 2 * tt)) * np.exp(-tt * 70) * lvl
    return x


def sub_hum(d):
    g = _g(31); n = int(d * SR); t = np.arange(n) / SR
    hum = np.sin(2 * np.pi * 50 * t) * .05 + np.sin(2 * np.pi * 100 * t) * .03 + np.sin(2 * np.pi * 150 * t) * .012
    vent = lp(g.standard_normal(n), 900) * .05 * (1 + .15 * np.sin(2 * np.pi * .23 * t))
    return _drips(hum + vent + lp(g.standard_normal(n), 120) * .2, g, .15, .04)


def sub_silent(d):
    g = _g(32); n = int(d * SR); t = np.arange(n) / SR
    hum = np.sin(2 * np.pi * 50 * t) * .025 + lp(g.standard_normal(n), 110) * .16
    x = _drips(hum, g, .35, .05)
    for _ in range(int(d * .5)):  # the hull ticking as it cools
        i = int(g.uniform(0, max(1, n - SR))); k = int(.02 * SR)
        x[i:i + k] += hp(g.standard_normal(k), 1500) * np.exp(-np.arange(k) / SR * 260) * .05
    return x


def underwater(d):
    g = _g(33); n = int(d * SR); t = np.arange(n) / SR
    rumble = lp(g.standard_normal(n), 90) * .35
    screws = bp(g.standard_normal(n), 200, 1100) * (.5 + .5 * np.sin(2 * np.pi * 3.6 * t)) ** 3 * .06 * (1 + .5 * np.sin(2 * np.pi * .05 * t))
    return rumble + screws


def ship_hum(d):
    g = _g(34); n = int(d * SR); t = np.arange(n) / SR
    throb = lp(g.standard_normal(n), 140) * .22 * (1 + .3 * np.sin(2 * np.pi * 2.1 * t)) + np.sin(2 * np.pi * 60 * t) * .03
    return throb + lp(g.standard_normal(n), 2500) * .015


AMB = dict(sub_hum=sub_hum, sub_silent=sub_silent, underwater=underwater, ship_hum=ship_hum)
INSIDE = ("sonar62", "control62", "radio62", "diesel62", "crew62", "torpedo62", "shaft62")


def amb_default(sp, has):
    """The place sound of a sub62 set when the row names none; None = not a sub62 set (old rules apply)."""
    if os.environ.get("RM_SUB62SND_OLD") == "1": return None  # old: a sub62 set got the generic room tone
    st = sp.get("set")
    if st in INSIDE:
        L = [("sub_silent", 1.0)] if st in ("sonar62", "crew62", "torpedo62") else [("sub_hum", 1.0)]
        if st == "shaft62": L.append(("ocean", .35) if has("ocean") else ("wind", .3))
        return L
    if st == "sea62":
        if sp.get("mode", "deep") == "deep": return [("underwater", 1.0)]
        return [(a, g) for a, g in (("ocean", 1.0), ("wind", .5)) if has(a) or a == "wind"]
    if st == "tower62": return [(a, g) for a, g in (("ocean", .9), ("wind", .7)) if has(a) or a == "wind"]
    if st == "usbridge62": return [("ship_hum", 1.0)] + ([("ocean", .4)] if has("ocean") else [])
    if st == "office62": return [("room", 1.0)] + ([("clock", .45)] if has("clock") else [])
    return None
