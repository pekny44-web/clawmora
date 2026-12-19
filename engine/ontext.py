"""13. 12. 2026 (his "Kompletně to dodělej" 19:06): text over a drawn scene, from the shot list's `text` column.

Why: a fact (number, name, place) had only one way out of a SCENE - full-screen paper (Hranice: 41 % paper). The reference
documentary (docs/rozbory/antarktida/) keeps the scene and lays the fact over it: a callout with the number and its status
(51 x), a name card, a place tag, a short verdict bar. Each appears on its word and leaves after 5 s (14 Dec, his "texty ve videu nech zůstanou dýl"; before: 4 s); one cut short by the cut goes on into the next shot (carry()).

Shot-list cell `text` (optional column after `recipe`), items separated by `;`, the status / role line after " / " (a "|" would split the table):
    place Berlin 1961                     place + year, top right, from the shot start (or @"word")
    name Pavel / courier, composite       name + role, bottom left, first appearance (default: shot start)
    num 592 m / water rose @"592"         callout: big number + status line, on the empty side; cue word required
    line THE ICE SPLIT @"split"           verdict bar <= 5 words, bottom left; cue word required
    -                                     no text
build writes them to the shot as "ontext": [{"kind", "text", "sub", "at"}]; Shot.screen draws them (engine/shots.py).
RM_TEXT_OLD=1 = the column is ignored (no text, as before 13 Dec).
Fonts: Oswald (names, numbers, places), Special Elite (status / role line) - INSTRUKCE Visual system "Text".
"""
import os
import re

import skia

from .kit import W, H, GOLD, CREAM, fp, ease_out

OFF = os.environ.get("RM_TEXT_OLD") == "1"
KINDS = ("place", "name", "num", "line")
NEEDS_CUE = ("num", "line")
MAX_WORDS = {"place": 4, "name": 4, "num": 3, "line": 5}  # the big text; the status / role line: SUB_MAX
SUB_MAX = 6
HOLD = 4.0  # INSTRUKCE "Text": scene text 2-4 s; it leaves after HOLD s or with the cut, whichever comes first
CARRY_OLD = os.environ.get("RM_TEXTCARRY_OLD") == "1"
if not CARRY_OLD: HOLD = 5.0  # 14. 12. (b59, his 15:29 "texty ve videu nech zůstanou dýl"): 5 s, and a text cut short by the cut carries into the next shot (carry())
CARRY_MAX = 3.0  # at most this long into the next shot
CARRY_INTO = ("wide", "pov", "ots", "walk")  # not over a face close-up, a paper or a card
LEAD = 0.2  # on a cue word the text appears this much before the word (reference: median 0.26 s before)
_CUE = re.compile(r'@"([^"]+)"|@(\S+)')


def parse(cell):
    """-> ([items], [problems]); item = {"kind", "text", "sub", "at"}"""
    cell = (cell or "").strip(); out, bad = [], []
    if cell in ("", "-", "—"): return out, bad
    for part in [p.strip() for p in cell.split(";") if p.strip()]:
        m = _CUE.search(part); at = (m.group(1) or m.group(2)) if m else None
        body = _CUE.sub("", part).strip()
        kind, _, rest = body.partition(" ")
        kind = kind.lower()
        if kind not in KINDS: bad.append(("ERROR", f"text '{part}': kind must be one of {', '.join(KINDS)}")); continue
        big, _, sub = rest.partition(" / "); big, sub = big.strip(), sub.strip()
        if not big: bad.append(("ERROR", f"text '{part}': nothing to show")); continue
        if kind in NEEDS_CUE and not at: bad.append(("ERROR", f"text '{part}': {kind} needs its cue word (@\"word\") - it appears on the word"))
        if len(big.split()) > MAX_WORDS[kind]: bad.append(("WARN", f"text '{part}': {len(big.split())} words, at most {MAX_WORDS[kind]} for {kind}"))
        if sub and len(sub.split()) > SUB_MAX: bad.append(("WARN", f"text '{part}': status line {len(sub.split())} words, at most {SUB_MAX}"))
        out.append({"kind": kind, "text": big, "sub": sub, "at": at})
    kinds = [i["kind"] for i in out]
    if len(out) > 2: bad.append(("ERROR", f"text: {len(out)} items, at most 2 per shot"))
    if kinds.count("num") > 1: bad.append(("ERROR", "text: one number callout per shot (two numbers = two shots or one status line)"))
    if "name" in kinds and "line" in kinds: bad.append(("ERROR", "text: name and line share the bottom left - one per shot"))
    return out, bad


# ---------------------------------------------------------------- drawing
_TF = {}


def _tf(name):
    if name not in _TF:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", name)
        _TF[name] = skia.Typeface.MakeFromFile(p)
        if _TF[name] is None: raise SystemExit(f"font missing: {p}")
    return _TF[name]


def _font(kind, size): return skia.Font(_tf("Oswald-var.ttf" if kind == "big" else "SpecialElite-Regular.ttf"), size)


def _fit(text, kind, size, max_w):
    f = _font(kind, size)
    while f.measureText(text) > max_w and size > 24: size *= .92; f = _font(kind, size)
    return f


def _alpha(t, t_on, t_end):
    """fade in 0.25 s from the cue, out over the last 0.3 s of the shot (it leaves with the cut)"""
    if t < t_on: return 0.0
    a = ease_out(min((t - t_on) / .25, 1.0))
    return a * max(0.0, min(1.0, (t_end - t) / .3))


def _box(c, x0, y0, x1, y1, a, bar=None):
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x0, y0, x1, y1), 12, 12), fp((14, 16, 30), 215 * a))
    if bar == "left": c.drawRect(skia.Rect(x0, y0 + 8, x0 + 9, y1 - 8), fp(GOLD, 255 * a))
    elif bar == "top": c.drawRect(skia.Rect(x0 + 10, y0, x1 - 10, y0 + 7), fp(GOLD, 255 * a))


def carry(tl):
    """14. 12.: a text that would leave with the cut before HOLD s goes on into the next shot (up to CARRY_MAX s, same place
    on screen), unless the next shot is a close-up / paper / card or shows a text of the same kind. Writes "ontext_in" (from
    the shot before) and "carry_out" into the specs in memory, so the segment hashes see it. Called by render.setup."""
    if CARRY_OLD or OFF: return
    for sh in tl.shots: sh["spec"].pop("carry_out", None); sh["spec"].pop("ontext_in", None)
    for i, sh in enumerate(tl.shots[:-1]):
        nx = tl.shots[i + 1]; sp, np_ = sh["spec"], nx["spec"]
        if not sp.get("ontext") or np_.get("kind") not in CARRY_INTO: continue
        if os.environ.get("RM_CARRYSET_OLD") != "1" and sp.get("set") != np_.get("set"):
            # 16. 12. (tempelhof78, his 10:06 "nebudeme pouštět něco, co víme že umíme líp"): STAY OR GO? ran on over the next
            # place (a Gdańsk street five days earlier), NO ANSWER over the sky - a text carried into another set reads as being
            # about that place. Now a text carries only into a shot on the same set. RM_CARRYSET_OLD=1 = any set, as on 14. 12.
            continue
        kinds_n = {x["kind"] for x in np_.get("ontext") or []}
        if kinds_n & {"name", "line"}: kinds_n |= {"name", "line"}  # name and line share the bottom-left slot
        cin = []
        for j, it in enumerate(sp["ontext"]):
            if it["kind"] == "num" or it["kind"] in kinds_n: continue  # a number box sits on the shot's own empty side
            d = {"place": .2, "name": .15}.get(it["kind"], .3)
            t_on = tl.cue(sh, it["at"], 0.0) - LEAD if it.get("at") else tl.cue(sh, None, d)
            t_end = min(t_on + HOLD, sh["t1"] + CARRY_MAX)
            if t_end > sh["t1"] + .5:
                cin.append(dict(it, t_on=round(t_on, 3), t_end=round(t_end, 3))); sp.setdefault("carry_out", []).append(j)
        if cin: np_["ontext_in"] = cin


def draw_in(c, items, t, side_x):
    """the texts carried in from the shot before (absolute times): no fade-in, they fade out at their end."""
    for it in items:
        a = max(0.0, min(1.0, (it["t_end"] - t) / .3)) * (1.0 if t >= it["t_on"] else 0.0)
        if a > 0: _one(c, it, a, 0.0, side_x)


def draw(c, items, t, t1, cue, side_x, carried=()):
    """items from the shot's "ontext"; cue(at, default) -> seconds; side_x = the empty side's centre (Shot.label_x);
    carried = indexes of items that go on into the next shot (no fade at the cut)."""
    for j_, it in enumerate(items):
        k = it["kind"]
        d = {"place": .2, "name": .15}.get(k, .3)  # seconds after the cut when there is no cue word
        t_on = cue(it["at"], 0.0) - LEAD if it.get("at") else cue(None, d)
        a = _alpha(t, t_on, (t_on + HOLD + 9) if j_ in carried else min(t1, t_on + HOLD))
        if a <= 0: continue
        _one(c, it, a, 26 * (1 - a) if t - t_on < .5 else 0.0, side_x)


def _one(c, it, a, slide, side_x):
    if True:
        k = it["kind"]
        if k == "place":
            f = _fit(it["text"].upper(), "big", 52, 760); w = f.measureText(it["text"].upper())
            x1 = W - 60; x0 = x1 - w - 56; y0 = 52
            c.save(); c.translate(slide, 0); _box(c, x0, y0, x1, y0 + 80, a, "top")
            c.drawString(it["text"].upper(), x0 + 28, y0 + 62, f, fp(CREAM, 255 * a)); c.restore()
        elif k in ("name", "line"):
            big = it["text"].upper(); f = _fit(big, "big", 74 if k == "name" else 66, 1000)
            fs = _fit(it["sub"], "sub", 40, 1000) if it.get("sub") else None
            w = max(f.measureText(big), fs.measureText(it["sub"]) if fs else 0)
            x0 = 80; y1 = H - 80; y0 = y1 - (146 if fs else 100)
            c.save(); c.translate(-slide, 0); _box(c, x0, y0, x0 + w + 70, y1, a, "left")
            c.drawString(big, x0 + 36, y0 + 78, f, fp(CREAM, 255 * a))
            if fs: c.drawString(it["sub"], x0 + 38, y0 + 126, fs, fp(GOLD, 255 * a))
            c.restore()
        elif k == "num":
            big = it["text"].upper(); f = _fit(big, "big", 96, 640)
            fs = _fit(it["sub"], "sub", 40, 640) if it.get("sub") else None
            w = max(f.measureText(big), fs.measureText(it["sub"]) if fs else 0, 260)
            cx = min(max(side_x, w / 2 + 110), W - w / 2 - 110); x0 = cx - w / 2 - 36; y0 = 170
            y1 = y0 + (180 if fs else 128)
            c.save(); c.translate(0, -slide); _box(c, x0, y0, x0 + w + 72, y1, a, "top")
            c.drawString(big, x0 + 36, y0 + 108, f, fp(GOLD, 255 * a))
            if fs: c.drawString(it["sub"], x0 + 38, y0 + 158, fs, fp(CREAM, 255 * a))
            c.restore()
