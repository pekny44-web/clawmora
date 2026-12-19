"""29. 11. 2026: performance layer for the adult rig - the figure THINKS, listens and has a status, it doesn't just move.

Built from the notes of animation schools (Animation Mentor, AnimSchool, Ed Hooks' Acting for Animators, School of Motion):
- a thought comes before a change of emotion (eyes away -> blink -> breath in -> the new emotion)
- the face changes in stages: brows lead, lids follow, the mouth comes last; brows and lids move as one 'eye mask'
- no mirror-perfect face (one brow higher, one corner of the mouth higher)
- blinks have kinds (quick = nervous, half = no interest, long = tired / relieved)
- the direction of a look is acting (down = shame / grief, away = avoiding, up = remembering)
- acting is reacting: whoever isn't 'playing' listens (looks at the other one, nods, reacts a moment later)
- subtext: a 'mask' for the others, the real feeling when nobody is looking
- status: whoever has the upper hand moves little and slowly and holds a look; the lower one shrinks and looks away
- texture in the timing: quick changes for shock and anger, slow ones for grief and tiredness; stillness is a choice

Everything here is pure data + small functions; engine/shots.py (Actor) calls perform() once per figure and frame.
"""
import math
from .motion import smooth

# ---- tables --------------------------------------------------------------------------------------------------------
# how far from mirror-symmetric a face is for an emotion (0 = symmetric)
ASYM = dict(smug=.6, thinking=.55, greedy=.5, confident=.32, embarrassed=.3, worried=.25, nervous=.2, sad=.15, angry=.15, tired=.2, calm=.1)
# where the eyes rest: (x: + toward the other person / - away from them, y: + down / - up)
GAZE = dict(sad=(-.3, .85), embarrassed=(-.8, .7), tired=(0, .55), sleepy=(0, .7), thinking=(-.8, -.65), worried=(.6, .2), nervous=(.3, .1),
            smug=(.9, -.1), confident=(.9, 0), angry=(1.0, 0), relieved=(0, .3))
# blinks: (rate x, duration x, share of half blinks)
BLINK = dict(nervous=(1.9, .8, 0), worried=(1.4, .9, 0), shocked=(.3, .8, 0), tired=(.8, 2.2, .35), sleepy=(.7, 2.8, .45), sad=(.8, 1.8, .2),
             relieved=(.7, 2.0, 0), angry=(.6, .8, 0), confident=(.7, 1.0, 0), smug=(.6, 1.3, .35), thinking=(.8, 1.0, .1), embarrassed=(1.5, .9, .1))
# duration of a change INTO this emotion (x): shock is instant, grief sinks in
TEMPO = dict(shocked=.45, angry=.6, nervous=.7, excited=.7, worried=.85, sad=1.6, tired=1.8, sleepy=2.0, relieved=1.5, calm=1.25, smug=1.2)
TEMPO_KEY = dict(snap=.36, quick=.65, normal=1.0, slow=2.2)
# status between two people: life (amount of small motion), head drop, shoulders up, blink rate x, tempo x (durations)
STATUS = dict(high=dict(life=.5, hd=-3.0, su=-2.0, blink=.7, tempo=1.25, glance=0.0), low=dict(life=1.3, hd=5.0, su=5.0, blink=1.4, tempo=.85, glance=1.0))
# seated in profile: (trunk lean deg, + = forward; curve of the back deg, + = hunched; near foot forward px)
SIT_MOOD = dict(tired=(-5, 9, 14), sad=(2, 8, 0), sleepy=(-7, 8, 18), nervous=(7, 2, -10), worried=(5, 3, -6), smug=(-8, -2, 26), confident=(-6, -3, 20),
                relieved=(-4, 2, 10), angry=(6, -2, 0), calm=(-2, 1, 6), embarrassed=(3, 6, -6), shocked=(-4, -2, 0), happy=(1, -1, 4))
# standing: curve of the back deg (line of action): grief folds a body, pride arches it
STAND_CURVE = dict(sad=6, tired=7, sleepy=7, embarrassed=5, worried=3, nervous=3, confident=-3, smug=-3, happy=-2, excited=-2, angry=-1, relieved=1)
# walking: stride x, bob x, arm swing x, extra forward lean deg, speed x
GAIT = dict(old=dict(stride=.78, bob=.7, swing=.55, lean=3.0, speed=.78), heavy=dict(stride=.9, bob=1.3, swing=.8, lean=2.0, speed=.88),
            light=dict(stride=1.06, bob=.9, swing=1.15, speed=1.06), child=dict(stride=.8, bob=1.2, swing=1.3, lean=0.0, speed=1.1))
EMO_GAIT = dict(sad=dict(stride=.84, swing=.5, lean=2.0), tired=dict(stride=.8, swing=.45, lean=3.0, bob=1.15), sleepy=dict(stride=.8, swing=.4, lean=3.0),
                happy=dict(stride=1.06, swing=1.25), excited=dict(stride=1.08, swing=1.3), nervous=dict(stride=.9, swing=.75, lean=2.0),
                worried=dict(stride=.92, swing=.8, lean=2.0), confident=dict(stride=1.05, swing=1.15), smug=dict(stride=1.03, swing=1.1),
                angry=dict(stride=1.05, swing=.9, lean=3.0))
# things carried: weight 0..1 (shorter, slower, heavier steps; the carrying arm doesn't swing)
HEAVY = dict(coal_bucket=.6, suitcase=.75, moving_box=.8, box=.8, crate=.9, bag=.35, shopping_bag=.4, briefcase=.3, bucket=.5)


def gait(look, emotion=None, hold=None, weight=None):
    """stride / bob / swing / lean / speed of one figure: who it is (cast "gait": "old" | {...}), how it feels, what it carries."""
    g = dict(stride=1.0, bob=1.0, swing=1.0, lean=0.0, speed=1.0, carry=0.0)
    lg = look.get("gait") if look else None
    if isinstance(lg, str): lg = GAIT.get(lg)
    for src in (lg, EMO_GAIT.get(emotion)):
        for k_, v_ in (src or {}).items():
            if k_ == "lean": g[k_] += v_
            else: g[k_] *= v_
    w = float(weight) if weight is not None else HEAVY.get(hold, 0.0) if hold else 0.0
    if w > 0: g["stride"] *= 1 - .25 * w; g["speed"] *= 1 - .3 * w; g["bob"] *= 1 + .45 * w; g["lean"] += 1.5 * w; g["carry"] = w
    return g


def blink_open(t, ph, rate=1.0, dur=1.0, half=0.0):
    """lid opening 0..1 over time: closes fast, opens slower (a real blink is not symmetric); sometimes a double or a half blink."""
    per = 4.0 / max(.2, rate); u = t + ph * 7.3; i = int(u // per); o = u - i * per; h = (i * 2654435761 + int(ph * 1000)) % 997
    b = .4 + (h % 100) / 100 * (per - 1.0); D = .2 * dur; lo = .45 if (h % 100) / 100.0 < half else 0.0
    def one(x):
        if x < 0 or x > D: return 1.0
        v = x / D
        return lerp_(1.0, lo, smooth(v / .32)) if v < .32 else lo if v < .45 else lerp_(lo, 1.0, smooth((v - .45) / .55))
    k = one(o - b)
    if h % 6 == 0: k = min(k, one(o - b - D - .12))
    return k


def lerp_(a, b, k): return a + (b - a) * k


def blink_base(look):
    """Blink-rate factor from the cast: "blink_rate" (blinks / min) wins; else women (skirt / lashes / dress) ~19 / min, men ~11 / min."""
    if not look: return 1.0
    if look.get("blink_rate"): return float(look["blink_rate"]) / 15.0
    fem = bool(look.get("skirt") or look.get("lashes") or look.get("outfit") == "dress")
    return 19 / 15.0 if fem else 11 / 15.0


def _hash(n, ph): return (int(n) * 7919 + int(ph * 100)) % 97 / 97.0


class Track:
    """value of one beat key over a shot as change points [(t, value, tempo)] -> (now, prev, t of the change, next change)."""
    def __init__(self, pts): self.pts = sorted(pts, key=lambda p: p[0])

    def at(self, t):
        cur = self.pts[0]; prev = self.pts[0]; nxt = None
        for p in self.pts[1:]:
            if p[0] <= t: prev = cur; cur = p
            else: nxt = p; break
        return cur, prev, nxt


def facing(a, t):
    """-1 / 0 / +1: screen direction a figure looks at time t (0 = at the camera or away from it)."""
    A = a.act_state(t) if getattr(a, "acts", None) else None; st = a.state(t)[0]
    v = (A or {}).get("view") or st.get("view", "front"); f = (A or {}).get("face"); f = st["face"] if f is None else f
    if a.walk: f = 1.0 if a.walk[1] > a.walk[0] else -1.0
    if v == "back": return 0
    return 1 if f > .25 else -1 if f < -.25 else 0


def watched(a, t):
    """is somebody in the shot looking toward this figure?"""
    for o in a.sh.actors:
        if o is a: continue
        f = facing(o, t)
        if f and f * (a.x - o.x) > 0: return True
    return False


def emo_track(a):
    """emotion over the shot incl. the mask: with "mask": "<emotion>" the figure shows the mask while somebody looks at it
    and its real emotion when nobody does (the smile drops ~half a second after the other one turns away)."""
    tr = getattr(a, "_emo_tr", None)
    if tr is not None: return tr
    t0, t1 = a.sh.t0, a.sh.t1; pts = [(t0 - 9.0, a.base["emotion"], None)]; mk = [(t0 - 9.0, a.d.get("mask"))]; wt = [(t0 - 9.0, a.d.get("watched"))]
    for b in a.beats:
        if "emotion" in b: pts.append((b["t"], b["emotion"], b.get("tempo")))
        if "mask" in b: mk.append((b["t"], b["mask"]))
        if "watched" in b: wt.append((b["t"], b["watched"]))
    if any(m for _, m in mk):
        def val(lst, t):
            v = lst[0][1]
            for (tt, vv) in lst:
                if tt <= t: v = vv
            return v
        raw = Track(pts); out = []; last = None; n = max(2, int((t1 - t0) / .1) + 2); seen_t = None
        for i in range(-1, n + 1):
            t = t0 + i * .1; real = raw.at(t)[0]; m = val(mk, t); w = val(wt, t)
            if w is None: w = watched(a, t) if len(a.sh.actors) > 1 else True
            if w: seen_t = t
            show = m if (m and (w or (seen_t is not None and t - seen_t < .5))) else real[1]
            if show != last: out.append((t if i >= 0 else t0 - 9.0, show, real[2] if show == real[1] else ("quick" if show == m else None))); last = show
        pts = out
    tr = Track(pts); a._emo_tr = tr; return tr


def key_track(a, key, default=None):
    c_ = a.__dict__.setdefault("_ktr", {})
    if key not in c_:
        pts = [(a.sh.t0 - 9.0, a.d.get(key, default), None)] + [(b["t"], b[key], b.get("tempo")) for b in a.beats if key in b]
        c_[key] = Track(pts)
    return c_[key]


def tempo_of(emo, key=None, status=None):
    k = TEMPO_KEY.get(key, None) if isinstance(key, str) else (float(key) if key else None)
    if k is None: k = TEMPO.get(emo, 1.0)
    return k * STATUS.get(status, {}).get("tempo", 1.0)


def perform(a, t, faces, posture, walking=False, seated=False, talking=False, profile=False):
    """One figure, one frame -> dict:
    emotion / prev / t_e (effective emotion with the mask), face (for kit._FACE), posture (hd, su, breath depth, rate),
    gaze_x (or None), tilt / hd / su / lean / curve / footx (added), life (x), still, tk (tempo x of pose changes)."""
    tr = emo_track(a); (te, emo, tkey), (tp, pemo, _), nxt = tr.at(t)
    status = key_track(a, "status").at(t)[0][1]; S = STATUS.get(status, {})
    still = bool(key_track(a, "still", False).at(t)[0][1])
    tk = tempo_of(emo, tkey, status); P = dict(emotion=emo, prev=pemo, t_e=te, tk=tk, still=still, status=status)
    oth = [o for o in a.sh.actors if o is not a]; near = min(oth, key=lambda o: abs(o.x - a.x)) if oth else None
    dirn = (1 if near.x > a.x else -1) if near is not None else (1 if a.ph % 2 > 1 else -1)

    # ---- the face in stages: brows lead, lids follow (~2 frames), the mouth comes last (~4 frames) ----------------
    fa, fb = faces.get(pemo, faces["neutral"]), faces.get(emo, faces["neutral"]); D = .26 * tk
    kb = smooth((t - te) / D); kl = smooth((t - te - .07 * tk) / D); km = (t - te) >= .15 * tk
    from .kit import EYE_OPEN
    brow = lerp_(fa[2], fb[2], kb) + .18 * (fb[2] - fa[2]) * math.sin(math.pi * kb) * (1 - kb)  # a touch past, then settle
    tiltb = lerp_(fa[3], fb[3], kb)
    op = lerp_(EYE_OPEN.get(fa[0], 1.0), EYE_OPEN.get(fb[0], 1.0), kl)
    if fb[0] != 'closed' and fa[0] != 'closed': op += .1 * (brow - .2) - .07 * max(0.0, tiltb)  # one eye mask: brows up open the lids, a frown narrows them
    asym = lerp_(ASYM.get(pemo, .08), ASYM.get(emo, .08), kb)
    ga, gb = GAZE.get(pemo, (None, 0.0)), GAZE.get(emo, (None, 0.0)); py = lerp_(ga[1], gb[1], kl)
    gx = gb[0] if kl > .5 else ga[0]; gaze_x = None if gx is None else gx * dirn * .9
    hd_add = su_add = tilt_add = lean_add = 0.0; closed = False

    # ---- a thought before the change: eyes away -> blink -> breath in -> (the change) ----------------------------
    if nxt is not None and nxt[1] != emo and tempo_of(nxt[1], nxt[2], status) > .5:
        u = (t - (nxt[0] - .5)) / .5
        if 0 < u < 1:
            away = -dirn * (1 if _hash(nxt[0] * 10, a.ph) > .35 else -1)
            if u > .12: gaze_x = away * .95 * min(1.0, (u - .12) / .08); py = max(py, .35)
            if .62 < u < .8: closed = True
            su_add += 3.2 * smooth((u - .3) / .7)  # breath in
    if t - te < 1.2 and t >= te and te > a.sh.t0: su_add += 3.2 * (1 - smooth((t - te) / (.9 * tk)))  # ...and out with the new feeling

    # ---- beats: "gaze": "down" | "away" | "up" | "at" | "hold" - eyes first (a dart), the head follows -----------
    (tg, gz, _), _, _ = key_track(a, "gaze").at(t)
    if gz:
        kd = min(1.0, max(0.0, (t - tg) / .08)); kh = smooth((t - tg - .12) / .5)
        if gz == "down": py = lerp_(py, .95, kd); hd_add += 5 * kh
        elif gz == "up": py = lerp_(py, -.9, kd); hd_add -= 4 * kh
        elif gz == "away": gaze_x = lerp_(gaze_x or 0.0, -dirn * 1.0, kd); tilt_add += -dirn * 3 * kh
        elif gz in ("at", "hold"): gaze_x = lerp_(gaze_x or 0.0, dirn * .9, kd); tilt_add += dirn * 1.5 * kh  # the head tips toward what it looks at
        if tg > a.sh.t0 and .0 <= t - tg < .09: closed = True  # a look moves on a blink

    # ---- flinch: a hand pulled back, the body with it ------------------------------------------------------------
    (tf, fl, _), _, _ = key_track(a, "flinch").at(t)
    if fl and 0 <= t - tf < .9:
        e_ = math.exp(-(t - tf) * 4.5); su_add += 9 * e_ * smooth((t - tf) / .12); lean_add -= 6 * e_ * smooth((t - tf) / .16); hd_add -= 2 * e_; op += .35 * e_

    # ---- "lean": degrees forward (+) / back (-) from the hips (profile); eases over ~0.7 s --------------------------
    (tl_, ln, lkey), (_, pln, _), _ = key_track(a, "lean", 0.0).at(t)
    lean_add += lerp_(float(pln or 0.0), float(ln or 0.0), smooth((t - tl_) / (.7 * tempo_of(None, lkey, status))))

    # ---- acting is reacting: listen ------------------------------------------------------------------------------
    for o in oth:
        if getattr(a, "_no_react", False) or still: break
        sp = [(ta, tb) for (ta, tb) in o.talk if ta - .05 <= t <= tb + .6]
        if sp and not talking:
            gaze_x = dirn * .8 if gaze_x is None else gaze_x
            for (ta, tb) in sp:
                if tb - ta > 1.2 and t > tb - .15: hd_add += 3.5 * math.sin(math.pi * min(1.0, (t - (tb - .15)) / .55)) ** 2  # a small nod at the end of a phrase
            tilt_add += dirn * 1.5
        otr = emo_track(o); (oe, oemo, _), (_, opemo, _), _ = otr.at(t)
        dt = t - oe - .35  # reacts a moment later
        if oe > a.sh.t0 and oemo != opemo and 0 <= dt < .9 and abs(t - te) > 1.0:
            brow += .22 * math.sin(math.pi * min(1.0, dt / .9)); gaze_x = dirn * .9
            if dt < .1: closed = True
        for b in o.beats:  # the other one does something: a glance toward it
            if "pose" in b and 0 <= t - b["t"] - .2 < .6 and abs(t - te) > .6: gaze_x = dirn * .9

    for b in a.beats:  # anticipation of a gesture: the shoulders sink a touch just before the arm goes
        if "pose" in b and 0 < b["t"] - t < .24: su_add -= 2.6 * math.sin(math.pi * (1 - (b["t"] - t) / .24))
    # ---- eyes lead an action: a look at the thing before the hand goes there ------------------------------------
    for b in a.beats:
        if "pose" in b and b["pose"] in ("cup", "table", "pat", "hand_out", "hold", "reach_r", "reach_l", "hand_r", "hand_l"):
            dt = t - (b["t"] - .35)
            if 0 <= dt < .75: py = max(py, .8 * min(1.0, dt / .08) * (1 - smooth((dt - .5) / .25))); hd_add += 2.5 * math.sin(math.pi * dt / .75)
    for g in (getattr(a, "acts", None) or ()):
        if g["do"] == "walk":
            dt = t - (g["t0"] - .4)
            if 0 <= dt < .4 + g.get("tw", 0.0) * .3: gaze_x = (1 if g["x1"] > g["x0"] else -1) * .95 * min(1.0, dt / .08)

    # ---- status: the lower one looks down and away now and then, the higher one holds the look -------------------
    if status == "low" and not still:
        seg = math.floor((t + a.ph * 2) / 2.7); us = (t + a.ph * 2) / 2.7 - seg
        if _hash(seg, a.ph) > .3 and us < .26:
            kq = min(1.0, us * 2.7 / .08, (.26 - us) * 2.7 / .1); py = max(py, .9 * kq); gaze_x = lerp_(gaze_x or 0.0, -dirn * .6, kq)
            if us < .03: closed = True
    if status == "high" and gaze_x is None and near is not None: gaze_x = dirn * .9

    # ---- blinks by kind -------------------------------------------------------------------------------------------
    br, bd, bh = BLINK.get(emo, (1.0, 1.0, .08)); br *= S.get("blink", 1.0)
    br *= blink_base(getattr(a, "look", None))  # 29. 11.: women ~19 / min, men ~11 / min (PubMed 18565090); base 15 / min
    if still: br *= .5
    op *= blink_open(t, a.ph, br, bd, bh)
    if closed: op = 0.0
    xa, xb = (fa[4] if len(fa) > 4 else {}), (fb[4] if len(fb) > 4 else {})  # 1. 12.: face extras (cheek, lines, forehead...) blend with the lids
    xf = {k_: lerp_(float(xa.get(k_, 0.0)), float(xb.get(k_, 0.0)), kl) for k_ in set(xa) | set(xb)}
    if xf.get('cheek', 0.0) > .55: op = min(max(op, .3), .3)  # a laugh does not blink shut - it stays a crescent
    P["face"] = dict(brow=brow, tilt=tiltb, open=max(0.0, op), asym=asym, side=1 if int(a.ph * 10) % 2 else -1, py=py,
                     mouth=(fb[1] if km else fa[1]), masym=asym * .8, x=xf, e_from=pemo, e_to=emo, kb=kb, kl=kl, km=km)  # 18. 12.: + the stages for charfmt expressions

    sw = float(seated)  # 0..1: how seated (sitting down / standing up blend - nothing snaps when the hips leave the chair)
    if sw > 0:  # forearms on the table carry some weight: a little forward, shoulders up (blends when the pose changes - no jump)
        TB = ("table", "cup", "hands_folded", "pat", "hand_out"); (tq, pn, _), (_, pp, _), _ = key_track(a, "pose", "idle").at(t)
        kq = lerp_(1.0 if pp in TB else 0.0, 1.0 if pn in TB else 0.0, smooth((t - tq) / .6)); lean_add += 2.5 * kq * sw; su_add += 2.0 * kq * sw
    # ---- posture in the same tempo --------------------------------------------------------------------------------
    pa_, pb_ = posture.get(pemo, (0, 0, 1, 1)), posture.get(emo, (0, 0, 1, 1)); kk = smooth((t - te) / (.75 * tk))
    hd, su, bdep, brate = (lerp_(pa_[i], pb_[i], kk) for i in range(4))
    P["posture"] = (hd + S.get("hd", 0.0) + hd_add, su + S.get("su", 0.0) + su_add, bdep, brate)
    # line of action + the way of sitting
    sa, sb = SIT_MOOD.get(pemo, (0, 0, 0)), SIT_MOOD.get(emo, (0, 0, 0)); k2 = smooth((t - te) / (1.1 * tk))
    if sw > 0: lean_add = lean_add * (1 - sw) + sw * max(-8.0, min(10.0, lean_add + lerp_(sa[0], sb[0], k2) * .6))
    P["curve"] = sw * lerp_(sa[1], sb[1], k2) + (1 - sw) * lerp_(STAND_CURVE.get(pemo, 0.0), STAND_CURVE.get(emo, 0.0), kk)
    P["footx"] = sw * lerp_(sa[2], sb[2], k2)
    DROP = ("smug", "sad", "tired", "sleepy"); tilt_add += lerp_(-4.0 if pemo in DROP else 0.0, -4.0 if emo in DROP else 0.0, kk)  # (was a snap in shots.py)
    P.update(gaze_x=gaze_x, tilt=tilt_add, lean=lean_add, life=0.0 if still else S.get("life", 1.0), glance=S.get("glance", 1.0) if not still else 0.0)
    return P
