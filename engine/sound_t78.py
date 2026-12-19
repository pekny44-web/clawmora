"""16 Dec 2026 (tempelhof78 window 6): synthesised sounds for the t78 sets (references/t78.md "Sound").

The channel library has no jet-cabin, cockpit or pistol recordings, and the episode's sound signature is "jet hum under the
cabin, a single clack of the pistol on hard surfaces" (tempelhof78 shotlist header). Engine-made sounds need no licence
line (audio.licensed). A recorded file of the same name in the library still wins (audio.sfx_clip / _user_sound).

Effects (audio.SFX): pistol_clack (a small steel pistol set down / dropped on a hard surface: click, knock, short ring),
pistol_cock (a hammer pulled back: two clicks), seatbelt (a 1970s buckle opened).
Ambience (audio.AMB): jet_cabin (Tu-134 cabin in cruise: broadband roar, low drone, slow swell), jet_cockpit (closer,
brighter, an instrument hum), jet_outside (the plane in the sky: distant whine and rumble under wind).
amb_default(spec, has) = the place sound of a t78 set when the row names none (RM_T78SND_OLD=1 = the generic rules, as before).
"""
import os

import numpy as np

from .audio import SR, lp, hp, bp


def _g(seed): return np.random.default_rng(seed)


def _norm(x, peak): return x / (np.abs(x).max() + 1e-9) * peak


def _ring(n, f, decay, g):
    t = np.arange(n) / SR
    return sum(np.sin(2 * np.pi * f * k * (1 + g.uniform(-.01, .01)) * t) / k for k in (1, 2.76, 5.4)) * np.exp(-t * decay)


def pistol_clack():
    """A pistol laid or dropped on a hard surface: a sharp click, a wooden-metal knock, a short steel ring (0.6 s)."""
    g = _g(41); n = int(.6 * SR); t = np.arange(n) / SR; x = np.zeros(n)
    k = int(.012 * SR); x[:k] += hp(g.standard_normal(k), 2500) * np.exp(-np.arange(k) / SR * 400) * 1.2
    x += np.sin(2 * np.pi * np.cumsum(180 + 260 * np.exp(-t * 60)) / SR) * np.exp(-t * 45) * .9
    x += lp(g.standard_normal(n), 1800) * np.exp(-t * 70) * .6
    x += _ring(n, 2350, 16, g) * .18
    j = int(.07 * SR); x[j:] += x[:n - j] * .25  # a small bounce
    return _norm(x, .8)


def pistol_cock():
    """A hammer pulled back: two dry clicks 0.12 s apart."""
    g = _g(42); n = int(.4 * SR); x = np.zeros(n)
    for a, lv in ((.0, .8), (.12, 1.0)):
        i = int(a * SR); k = int(.03 * SR); tt = np.arange(k) / SR
        x[i:i + k] += (hp(g.standard_normal(k), 2000) * np.exp(-tt * 220) + np.sin(2 * np.pi * 3100 * tt) * np.exp(-tt * 160) * .4) * lv
    return _norm(x, .6)


def seatbelt():
    """A 1970s lap belt opened: a metal snap and a short strap slide."""
    g = _g(43); n = int(.5 * SR); t = np.arange(n) / SR
    x = hp(g.standard_normal(n), 1500) * np.exp(-t * 120) * .9 + bp(g.standard_normal(n), 400, 2500) * np.exp(-((t - .25) / .08) ** 2) * .3
    return _norm(x, .5)


SFX = dict(pistol_clack=pistol_clack, pistol_cock=pistol_cock, seatbelt=seatbelt)


# ---------------------------------------------------------------- ambience
def jet_cabin(d):
    """A Tu-134 cabin in cruise (rear engines): broadband roar, a low drone near 85 Hz, a slow swell."""
    g = _g(51); n = int(d * SR); t = np.arange(n) / SR; w = g.standard_normal(n)
    roar = lp(w, 700) * .28 * (1 + .08 * np.sin(2 * np.pi * .11 * t)) + bp(w, 700, 3500) * .035
    drone = np.sin(2 * np.pi * 85 * t + .3 * np.sin(2 * np.pi * .7 * t)) * .03 + np.sin(2 * np.pi * 170 * t) * .012
    return roar + drone + lp(g.standard_normal(n), 90) * .25


def jet_cockpit(d):
    """The flight deck: the same roar, brighter (air at the windscreen), an instrument hum at 400 Hz."""
    g = _g(52); n = int(d * SR); t = np.arange(n) / SR; w = g.standard_normal(n)
    return lp(w, 1100) * .24 + bp(w, 1500, 6000) * .05 * (1 + .1 * np.sin(2 * np.pi * .17 * t)) + np.sin(2 * np.pi * 400 * t) * .006 + lp(g.standard_normal(n), 100) * .2


def jet_outside(d):
    """The plane seen from the sky: a far turbine whine and rumble under wind."""
    g = _g(53); n = int(d * SR); t = np.arange(n) / SR; w = g.standard_normal(n)
    whine = np.sin(2 * np.pi * np.cumsum(1450 + 30 * np.sin(2 * np.pi * .09 * t)) / SR) * .01
    return lp(w, 400) * .22 * (1 + .25 * np.sin(2 * np.pi * .05 * t)) + bp(w, 800, 4000) * .02 + whine


AMB = dict(jet_cabin=jet_cabin, jet_cockpit=jet_cockpit, jet_outside=jet_outside)


def amb_default(sp, has):
    """The place sound of a t78 set when the row names none; None = not a t78 set (old rules apply)."""
    if os.environ.get("RM_T78SND_OLD") == "1": return None
    st = sp.get("set")
    if st == "cabin78": return [("jet_cabin", 1.0)]
    if st == "cockpit78": return [("jet_cockpit", 1.0)]
    if st == "sky78": return [("jet_outside", 1.0)] + ([("wind", .4)] if has("wind") else [])
    if st == "hall78": return [("room", .8)] + ([("crowd_hall", .35)] if has("crowd_hall") else [])
    if st == "airport78": return [("room", .8)] + ([("crowd_hall", .3)] if has("crowd_hall") else [])
    if st == "cafe78": return [("cafe", .7)] if has("cafe") else [("room", 1.0)]
    if st == "market78": return [("market", .8)] if has("market") else [("room", 1.0)]
    if st == "cell78": return [("room", .7)] + ([("fluorescent", .4)] if has("fluorescent") else [])
    return None
