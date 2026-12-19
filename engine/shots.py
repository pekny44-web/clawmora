"""Shot library. Each shot is built from its story.json spec + timeline, and drawn per frame:
world (cached background + actors + world props) -> lighting -> overlays -> grade -> screen overlays."""
import math, random
import numpy as np, skia
from .kit import *
from . import motion as _MOT
from . import camx as _CAMX  # 3. 12. (P3): camera keys, hand-held, vertigo
import os
from .sets import SETS, block
from .props import DOCS, draw_prop, sleeve, bills, arrow
from .weather import Atmosphere
from . import look as LK
from .fx import poplabel, stamp, tag, lower_third, typed, ring, bubble, number_badge

PADX, PADY = 420, 260
LABEL_SLOTS = [(330, -5), (560, 4), (780, -3), (200, 5)]


def colr(v, d=LIME): return NAMED.get(v, v) if v else d


def mc_lead(mc):
    """14. 12.: seconds of a mocap clip that play before its cue word, so the action lands on the word (story "lead";
    recipes write it from verbs.json "hit" / act hit=). RM_MOCAPHIT_OLD=1 = the clip starts on the word as before."""
    return 0.0 if os.environ.get("RM_MOCAPHIT_OLD") == "1" else float(mc.get("lead") or 0.0)


# animation presets: the first entry is the starting state, the rest are beats at fractions of the shot
PRESETS = {
    "fall_asleep": [dict(emotion="calm", pose="idle"), dict(at=.35, emotion="sleepy"), dict(at=.75, emotion="relieved")],
    "breathe": [dict(emotion="calm", pose="breathe"), dict(at=.5, emotion="relieved"), dict(at=.85, emotion="calm")],
    "realize": [dict(emotion="thinking", pose="think"), dict(at=.45, emotion="shocked", pose="idle"), dict(at=.75, emotion="smile", pose="present")],
    "calm_down": [dict(emotion="worried", pose="stressed"), dict(at=.4, emotion="sad", pose="chest"), dict(at=.75, emotion="relieved", pose="breathe")],
    "worry_spiral": [dict(emotion="thinking", pose="think"), dict(at=.35, emotion="worried", pose="idle"), dict(at=.7, emotion="nervous", pose="head_in_hands")],
    "wake_up": [dict(emotion="sleepy", pose="idle"), dict(at=.35, emotion="sleepy", pose="yawn"), dict(at=.7, emotion="smile", pose="stretch")],
    "sigh_relief": [dict(emotion="tired", pose="idle"), dict(at=.5, emotion="relieved", pose="chest"), dict(at=.85, emotion="calm", pose="idle")],
}


SNACKS = {"ice_cream": (.23, 110.0), "sausage_roll": (.2, 10.0), "soda_glass": (.2, 60.0), "cardboard_bit": (.24, 0.0), "carnations": (.4, 20.0), "family_photo78": (.62, 14.0)}  # 16. 12.: the family photo (tempelhof78 row 90) held up at the chest  # 30. 11.: held up in the hand: (scale, icon y of the grip point)
WRAP_GRIP = {}  # 2. 12.: held things too thick for a fist (thermos): half-width in icon units -> fingers wrap the surface


def hand_world(look, arm, d, x, y, s, lean=0.0, sitting=False, bob=0.0, su=0.0, side=None):
    """28. 11.: world position of the near hand of a PROFILE adult figure (same mapping as views.draw_view), for
    things held in the hand (a briquette, a coffee pot). arm = ARM name or (a, b, k). side = the engine's arm index (11. 12.,
    W4.1: a snack kept in the far hand after a turn); None = the near hand."""
    if look.get('char'):  # 7. 12.: a charfmt figure - where its near hand was really drawn
        from . import charfmt as _CFh; p_ = _CFh.hand_at(look, near=True) if side is None else _CFh.hand_at(look, side=side)
        if p_ is not None: return p_
    from .kit import _arm, ARM_V3, SHOULDER, SH2, HIP2, ARMUP, rig_geo
    e, h, _ = _arm(arm, ARM_V3); sy0 = SHOULDER[1]; fd, fu = 2.1, ARMUP * 1.25
    hx = h[0] * .85; hy = sy0 + (h[1] - sy0) * (fd if h[1] > sy0 else fu)
    hx_ = d * (abs(hx) - 50) * .9 - d * 4; hy_ = hy - su * .6
    from . import views as _VV
    if _VV._CURVE[0]:  # 29. 11.: the upper body bends at the waist - the hand goes with it
        from .kit import BODY_BOT as _BB; a_ = math.radians(d * _VV._CURVE[0]); wy_ = _BB - 74; dx_, dy_ = hx_, hy_ - wy_
        hx_, hy_ = dx_ * math.cos(a_) - dy_ * math.sin(a_), wy_ + dx_ * math.sin(a_) + dy_ * math.cos(a_)
    ch_ = look.get('age') == 'child' and look.get('rig') == 'adult'  # 30. 11.: child scale as in views.draw_view
    LL = 0.0 if sitting else rig_geo(look)[2]; wk = float(look.get('width', (1.06 if ch_ else 1.24) if look.get('rig') == 'adult' else 1.0)); s = s * float(look.get('height', .74 if ch_ else 1.0))
    px, py = hx_ * wk, hy_ + SH2 - bob - LL
    if lean:
        hp = HIP2 - LL - 8; a = math.radians(d * lean); dx, dy = px, py - hp
        px, py = dx * math.cos(a) - dy * math.sin(a), hp + dx * math.sin(a) + dy * math.cos(a)
    return x + s * px, y + s * py


def hand_world_front(look, arm, side, x, y, s, bob=0.0, su=0.0):
    """28. 11.: world position of a hand of a FRONT / BACK view adult figure (same mapping as kit.draw_char).
    side 0 = arms[0] (screen left), 1 = arms[1] (screen right)."""
    if look.get('char'):  # 7. 12.: a charfmt figure - where that hand was really drawn
        from . import charfmt as _CFh; p_ = _CFh.hand_at(look, side=side)
        if p_ is not None: return p_
    from .kit import _arm, ARM_V3, SHOULDER, SH2, ARMUP, rig_geo
    e, h, _ = _arm(arm, ARM_V3); sy0 = SHOULDER[1]; fd, fu = 2.1, ARMUP * 1.25; m = 1 if side == 0 else -1
    hx = h[0] * .85 * m; hy = sy0 + (h[1] - sy0) * (fd if h[1] > sy0 else fu) - su * .6
    ch_ = look.get('age') == 'child' and look.get('rig') == 'adult'  # 30. 11.: a child is drawn at s * height and narrower (as kit.draw_char)
    wk = float(look.get('width', (1.06 if ch_ else 1.24) if look.get('rig') == 'adult' else 1.0)); LL = rig_geo(look)[2]; s = s * float(look.get('height', .74 if ch_ else 1.0))
    return x + s * hx * wk, y + s * (hy + SH2 - bob - LL)


def elbow_world_front(look, arm, side, x, y, s, bob=0.0, su=0.0):
    """29. 11.: world position of the elbow of a FRONT view adult figure (same mapping as hand_world_front)."""
    from .kit import _arm, ARM_V3, SHOULDER, SH2, ARMUP, rig_geo
    e, h, _ = _arm(arm, ARM_V3); sy0 = SHOULDER[1]; fd, fu = 2.1, ARMUP * 1.25; m = 1 if side == 0 else -1
    ex = e[0] * .85 * m; ey = sy0 + (e[1] - sy0) * (fd if e[1] > sy0 else fu) - su
    wk = float(look.get('width', 1.24 if look.get('rig') == 'adult' else 1.0)); LL = rig_geo(look)[2]
    return x + s * ex * wk, y + s * (ey + SH2 - bob - LL)


def arm_target_front(look, wx, wy, side, x, y, s):
    """28. 11.: inverse of hand_world_front - an ARM entry (elbow, hand, show) that puts the hand of a front / back
    figure on the world point (wx, wy)."""
    from .kit import SHOULDER, SH2, ARMUP, rig_geo
    sy0 = SHOULDER[1]; fd, fu = 2.1, ARMUP * 1.25; m = 1 if side == 0 else -1
    wk = float(look.get('width', 1.24 if look.get('rig') == 'adult' else 1.0)); LL = rig_geo(look)[2]
    hxl = (wx - x) / (s * wk); hyl = (wy - y) / s - SH2 + LL
    h0 = hxl / (.85 * m); h1 = sy0 + (hyl - sy0) / (fd if hyl > sy0 else fu)
    e0 = h0 * .62 + (-30 if m > 0 else 30) * 0; e1 = (h1 + sy0) / 2 + 26
    return ((e0 if abs(e0) > 70 else (-80 if h0 < 0 else 80)), e1), (h0, h1), True


def turn_layers(k, v0, f0, v1, f1):
    """28. 11.: a turn as a rotation angle (0 = front, 90 = profile, 180 = back). The body keeps a plausible width
    (an ellipse: side depth = 0.54 of the front width), the head's 3/4 turn leads, and the drawings swap with a short
    cross-dissolve around 60 / 120 degrees. Returns [(view, face, x-scale, alpha), ...] (1 or 2 layers) and lifts for a
    small step (the weight moves from foot to foot while turning)."""
    k = min(1.0, max(0.0, k)); d1 = 1.0 if (f1 if abs(f1) > .05 else f0) >= 0 else -1.0
    ang = {"front": 0.0, "profile": 90.0, "back": 180.0}
    a0, a1 = ang.get(v0, 0.0), ang.get(v1, 0.0)
    turn_layers.th = None
    if a0 == a1: return [(v1, lerp(f0, f1, ease(k)), 1.0, 1.0)], (0.0, 0.0)
    th = lerp(a0, a1, ease(k)); r = math.radians(th); turn_layers.th = th
    w = math.sqrt(math.cos(r) ** 2 + (.54 * math.sin(r)) ** 2)
    if os.environ.get("RM_TURN_OLD") != "1":  # 1. 12. (selftest): a profile / back drawing faces the way of ITS end of the turn - the profile
        # facing left used to flip to facing right in the first frame of a turn to the front (d1 came from the front end's head turn)
        dp = (1.0 if f0 >= 0 else -1.0) if a0 > a1 else ((1.0 if f1 >= 0 else -1.0) if a1 > a0 else d1)
        ff = f1 if a1 == 0 else (f0 if a0 == 0 else 0.0)  # the head turn the front end really has
    def lay(v):
        if os.environ.get("RM_TURN_OLD") != "1":
            if v == "front": return ("front", lerp(ff, dp * 1.3, min(1.0, th / 60.0)) if a0 == 0 or a1 == 0 else dp, w, 1.0)
            if v == "profile": return ("profile", dp, w / .54, 1.0)
            return ("back", dp * .5 * max(0.0, (180 - th) / 60.0), w / 1.02, 1.0)
        if v == "front": return ("front", d1 * min(1.3, th / 46.0) if a0 == 0 or a1 == 0 else d1, w, 1.0)  # face goes past 3/4 toward the profile
        if v == "profile": return ("profile", d1, w / .54, 1.0)
        return ("back", d1 * .5 * max(0.0, (180 - th) / 60.0), w / 1.02, 1.0)
    def vis(t_):
        return "front" if t_ < 60 else ("profile" if t_ < 120 else "back")
    out = []
    for sw in (60.0, 120.0):
        if abs(th - sw) < 18 and min(a0, a1) <= sw <= max(a0, a1):  # cross-dissolve around the swap (28. 11.: wider, ~4-5 frames - no one-frame swap)
            al = (th - (sw - 18)) / 36.0; al = al * al * (3 - 2 * al); lo, hi = vis(sw - 19), vis(sw + 19)
            A_, B_ = lay(lo), lay(hi)
            if a1 < a0: A_, B_, al = B_, A_, 1 - al  # turning back: the outgoing drawing is the higher angle
            out = [(A_[0], A_[1], A_[2], 1.0 if al < .5 else 2 * (1 - al)), (B_[0], B_[1], B_[2], min(1.0, 2 * al))]  # no see-through
            break
    if not out: out = [lay(vis(th))]
    st = math.sin(math.pi * k)  # one small step: the far foot, then the near foot
    lifts = (14 * max(0.0, math.sin(2 * math.pi * k)) * st, 14 * max(0.0, -math.sin(2 * math.pi * k)) * st)
    return out, lifts


def turn_frame(k, v0, f0, v1, f1):  # (kept for callers) dominant layer of turn_layers
    L, _ = turn_layers(k, v0, f0, v1, f1); v, f, sx, al = max(L, key=lambda q: q[3]); return v, f, sx


POSE_TRAVEL_PX_S = 500.0  # 11. 12. (B1/B2/B3/B4): hand speed of a pose blend, design px / s (see Actor._draw) - the knob if a raise reads too slow or still jumps


class Actor:
    """A cast member in a shot, with pose/emotion beats, idle motion, blinks and voice lip-sync."""
    def __init__(self, shot, d, x, y, s, face):
        self.sh = shot; self.d = d; self.look = shot.cast[d["id"]]; self.x = d.get("x", x); self.y = y; self.s = d.get("s", s)
        from .props import ICONS
        if d.get("holding") and d["holding"] not in ICONS and os.environ.get("RM_HOLDCHECK_OLD") != "1":  # 8. 12. 2026 (Muse's v10 audit): an unknown
            # icon in "holding" failed every frame of the shot (and every segment); now one warning and empty hands
            import difflib as _DL
            near_ = _DL.get_close_matches(str(d["holding"]), list(ICONS), 4, .4) or [k_ for k_ in ICONS if "bag" in k_ or "case" in k_][:4]
            shot.tl.warn.append(f"shot {shot.sh['k']}: char '{d['id']}' holding '{d['holding']}' is not an icon - drawn empty-handed (did you mean: {', '.join(near_)}?)")
            d = dict(d); d.pop("holding"); self.d = d
        self.face = d.get("face", face); self.ph = (sum(map(ord, d["id"])) % 17) / 3.0
        pre = [dict(b) for b in PRESETS.get(d.get("preset"), [])]
        if d.get("preset") and not pre: shot.tl.warn.append(f"shot {shot.sh['k']}: unknown preset '{d['preset']}' ({', '.join(PRESETS)})")
        if pre and "emotion" in pre[0] and "emotion" not in d: d = dict(d, emotion=pre[0]["emotion"], pose=pre[0].get("pose", d.get("pose", "idle"))); self.d = d
        self.beats = sorted([dict(b, t=shot.cue(b.get("at"))) for b in shot.spec.get("beats", []) if b.get("who", d["id"]) == d["id"]]
                            + [dict(b, t=shot.cue(b.get("at"))) for b in d.get("beats", [])]
                            + [dict(b, t=shot.cue(b["at"])) for b in pre[1:]], key=lambda b: b["t"])
        fr_ = d.get("from")  # 29. 11.: the shot opens in the middle of a change: "from": {"emotion": "happy", "pose": "table"} = she is just leaving that state
        if isinstance(fr_, dict):
            now_ = {k_: d.get(k_, dict(pose="idle", emotion="neutral").get(k_)) for k_ in fr_ if k_ in ("emotion", "pose", "face", "view")}
            d = dict(d, **{k_: v_ for k_, v_ in fr_.items() if k_ in now_}); self.d = d
            self.beats = sorted(self.beats + [dict(now_, t=shot.t0 - float(fr_.get("ago", .12)))], key=lambda b: b["t"])
        self.talk = shot.tl.talk_spans(shot.sh, d.get("talk", shot.spec.get("talk") if shot.spec.get("who") == d["id"] else None))
        self.base = dict(pose=d.get("pose", "idle"), emotion=d.get("emotion", "neutral"), face=self.face, view=d.get("view", "front"))
        self.walk = d.get("walk"); self.enter = d.get("enter"); self.exit = d.get("exit")
        self.head = (self.x, self.y + head_cy(self.look) * self.s); self.floor = y
        self.moves = []; self.cur_x = self.x; self.cur_y = y; self.face_now = self.face  # moves: [(t, x_to, dur)] from interactions
        from . import depthwalk as _DW  # 7. 12. night: walking into depth on an art plate (engine/depthwalk.py)
        self.gr = _DW.ground_of(shot) if _DW.wants(d) else None; self._dwp = _DW.Planner(self.gr, self.x, y, self.s, self.face) if self.gr else None
        self.d0 = dict(d); self.look0 = d["id"]; self.acts = self._build_acts(d.get("acts")) if d.get("acts") else None
        if isinstance(d.get("mocap"), list) and d["mocap"] and os.environ.get("RM_MOCAPSEQ_OLD") != "1":  # 12. 12. (Fable grammar
            # task 6): several clips one after another, each from its cue -> one chained clip (engine/bvh.motion_seq)
            from . import bvh as _BVq
            sg_ = [dict(g) for g in d["mocap"]]; cu_ = [shot.cue(g["at"]) if g.get("at") else shot.t0 for g in sg_]; ts_ = [c_ - mc_lead(g) for c_, g in zip(cu_, sg_)]
            for j_ in range(1, len(ts_)):  # 14. 12.: a clip with a lead never starts before the previous action has landed on its word
                if mc_lead(sg_[j_]) > 0: ts_[j_] = max(ts_[j_], cu_[j_ - 1] + .1)
            d["mocap"] = dict({k: v for k, v in sg_[0].items() if k not in ("clip", "from", "to", "speed", "loop")},
                              clip=_BVq.seq_register(sg_, [t - ts_[0] for t in ts_]))
        elif isinstance(d.get("mocap"), list): d["mocap"] = d["mocap"][0]  # RM_MOCAPSEQ_OLD=1: the first segment only
        if d.get("mocap") and self.look.get("char") and os.environ.get("RM_MOCAP_OLD") != "1":  # 11. 12.: a clip shorter than its
            # part of the shot leaves the figure frozen on the last frame (the "frozen figure" failure) - say so at plan time
            try:
                from . import bvh as _BVw
                mo_ = _BVw.motion_for(d["mocap"], FPS); t0_ = (shot.cue(d["mocap"]["at"]) if d["mocap"].get("at") else shot.t0) - mc_lead(d["mocap"])
                left_ = (shot.t1 - t0_) - mo_.n / FPS
                if left_ > .5: shot.tl.warn.append(f"shot {shot.sh['k']}: char '{d['id']}' mocap clip ends {left_:.1f} s before the cut - the figure freezes (longer to=, speed<1, or a shorter shot)")
                if not d["mocap"].get("along"):  # 11. 12.: the clip walks toward / away from the camera - the figure grows / shrinks
                    from . import charfmt as _CFw
                    ab_ = _CFw.engine_pose(self.face, d.get("view", "front"), "dot", 0.0, 0.0, 0.0, None)["body"]
                    # 11. 12. (W2.2): only the clip frames the shot plays (a looped clip is 60 s long; RM_DEPTHWARN_OLD=1 = the whole clip)
                    nn_ = mo_.n if os.environ.get("RM_DEPTHWARN_OLD") == "1" else max(1, min(mo_.n, int(math.ceil((shot.t1 - t0_) * FPS)) + 1))
                    js_ = list(range(0, nn_, 5)) + [nn_ - 1]
                    sc_ = [_BVw.depth_scale(mo_, j_, ab_, d["mocap"].get("depth"))[0] for j_ in js_]
                    if sc_ and (max(sc_) > 1.25 or min(sc_) < .8) and not (isinstance(d["mocap"].get("depth"), dict) and d["mocap"]["depth"].get("horizon") is not None):
                        shot.tl.warn.append(f"shot {shot.sh['k']}: char '{d['id']}' mocap clip moves toward / away from the camera - drawn {min(sc_):.2f}-{max(sc_):.2f}x its size with the feet on the floor line (\"depth\": false keeps the size; {{\"horizon\": y}} on a perspective set)")
                    if os.environ.get("RM_DEPTHWARN_OLD") != "1" and sc_ and max(sc_) > 1.0:  # 11. 12. (W2.2): does the growing head leave the frame?
                        # head top from the figure's drawn height (feet on the floor line, scaled about them; scale as bvh.draw_actor);
                        # x as bvh._draw_frame moves it (turn on: the first frame's facing) - a figure already out at the side is not a cut head
                        ht_ = fig_px(dict(self.look, rig="adult")) * self.s; cs_ = ht_ / _BVw.B.H; cut_ = None; a0_ = math.radians(abs(ab_)); sg0_ = -1.0 if ab_ < 0 else 1.0
                        for j_, sv_ in zip(js_, sc_):
                            if sv_ <= 1.0: continue
                            try: zz_, fx_, fy_, _r = shot.camera(min(1.0, max(0.0, (t0_ - shot.t0 + j_ / FPS) / max(1e-6, shot.t1 - shot.t0))))
                            except Exception: zz_, fx_, fy_ = 1.0, 960.0, 545.0
                            rf_, rr_ = mo_.root(j_); dx_ = sg0_ * (rf_ * math.sin(a0_) + _CFw.NS * rr_ * math.cos(a0_)) * cs_ * sv_
                            if not (0 <= (self.x + dx_ - fx_) * zz_ + 960.0 <= 1920): continue
                            top_ = (y - ht_ * sv_ - fy_) * zz_ + 540.0  # the top of the head on screen (px; < 0 = cut by the frame)
                            if top_ < 0 and cut_ is None: cut_ = [t0_ - shot.t0 + j_ / FPS, top_, sv_]
                            elif top_ < 0: cut_[1] = min(cut_[1], top_); cut_[2] = max(cut_[2], sv_)
                        if cut_: shot.tl.warn.append(f"shot {shot.sh['k']}: char '{d['id']}' mocap clip comes toward the camera - from {cut_[0]:.1f} s the head leaves the frame top (drawn up to {cut_[2]:.2f}x, up to {-cut_[1]:.0f} px above it; \"depth\": false keeps the size)")
            except SystemExit as e: shot.tl.warn.append(f"shot {shot.sh['k']}: char '{d['id']}' mocap: {e}")
        if self.gr is not None and self.acts:  # the walk into depth takes as long as the metres need (speed in m/s, not the shot length)
            lw_ = max((g["t1"] for g in self.acts if g.get("g0") is not None), default=None)
            if lw_ is not None and lw_ > shot.t1 + .05: shot.tl.warn.append(f"shot {shot.sh['k']}: char '{d['id']}' walks into depth until {lw_ - shot.t0:.1f} s, the shot is {shot.t1 - shot.t0:.1f} s - the cut comes mid-walk (longer shot, shorter walk or gait speed)")

    # 28. 11. 2026: a chain of actions in one shot ("acts"), each starting at a cue word or right after the previous one:
    #   {"do": "walk", "to": x} | {"do": "sit"} | {"do": "stand"} | {"do": "wait", "dur": s} |
    #   {"do": "coat_off", "rack": x, "to": cast id without the coat}  (grab the collar, slide the coat off, carry it to the
    #   rack, hang it: the rack prop {"icon": "coat_rack", "hang": "<actor id>"} shows the coat from that moment on)
    def _build_acts(self, acts):
        et_ = _MOT.EMO_TEMPO.get(self.d.get("emotion"), 1.0); out = []; ct = self.sh.t0 + .15; cx = self.x; spd = _MOT.walk_mps(self.look) * _MOT.PX_PER_M * self.s * et_ / float(getattr(getattr(self.sh, "tl", None), "story", {}).get("walk_slow", 1.0))  # 29. 11.: story "walk_slow" (user: slower walks)
        if self.look.get("rig") == "adult":
            from . import acting as _ACT; g0_ = _ACT.gait(self.look, None, self.d.get("holding"), self.d.get("carry")); spd *= g0_["speed"]; self._stride0 = g0_["stride"]
        seated = bool(self.d.get("sit")); look = self.d["id"]
        TEMPO = dict(sit=1.55, stand=1.5, coat_off=1.6, stoke=1.5, mail=1.25, pour=1.5)  # 28. 11.: actions get time to breathe
        GAP = _MOT.ACT_GAP_S  # a breath between two actions (engine/motion.py)
        prev_do = None
        sface = float(self.d.get("face", self.face)) if self.d.get("sit") else None  # 7. 12. night: the face she is sitting with
        if sface is not None and (abs(sface) >= (.9 if os.environ.get("RM_STANDTURN2_OLD") == "1" else 1.5) or not self.look.get("char")): sface = None  # only a full-body figure seated toward the room (8. 12.: up to just short of profile - face 1 = 58 deg stood up with a 31 % drawing switch)
        for ia_, a in enumerate(acts):
            do = a.get("do"); ct_ = ct + (GAP if prev_do and not (prev_do == "walk" and do == "walk") else 0.0); prev_do = do
            if a.get("gap") is not None and prev_do and os.environ.get("RM_RISE_OLD") != "1": ct_ = ct + float(a["gap"])  # 18. 12. (petrov83 row 1): a startled rise goes straight into the walk (recipe sit rise=)
            ta = max(ct_, self.sh.cue(a["at"]) if a.get("at") else ct_); kt = TEMPO.get(do, 1.0) * float(a.get("tempo", 1.0))
            gw_ = None
            if do == "walk" and getattr(self, "_dwp", None) is not None: a, gw_ = self._dwp.plan(a, cx)  # screen target -> virtual flat target
            if do == "walk":
                to = float(a["to"]); dur = max(.8, abs(to - cx) / spd) * float(a.get("slow", 1.0))
                if a.get("fill") and a is acts[-1]:  # 29. 11. (user: "slow the walk, the VO has time"): stretch the last walk to end ~0.6 s before the cut, at most 1.6x slower
                    t_end = float(getattr(self.sh, "t1", 0) or 0); room = t_end - ta - _MOT.TURN_S * 1.5 - .6
                    if room > dur: dur *= min(2.0, room / dur)
                from .motion import TURN_S; tw = 0.0 if (out and out[-1]["do"] == "walk" and ta - out[-1]["t1"] < .1 and (to - cx) * (out[-1]["x1"] - out[-1]["x0"]) > 0 and os.environ.get("RM_TURN_OLD") != "1") else TURN_S * 1.5  # 1. 12. (selftest): walking back the other way turns through the front (it used to flip in one frame)  # turn into the walking direction first (about-turn through the front ~0.9 s)
                if a.get("noturn") and out and out[-1]["do"] == "stand" and out[-1].get("face", 0) * (to - cx) > 0 and os.environ.get("RM_RISE_OLD") != "1": tw = 0.0  # 18. 12.: he stood up already facing the walk (stand turns toward the next walk): no second turn
                te_ = None
                if a.get("enter") is not None and os.environ.get("RM_WALKIN_OLD") != "1":  # 9. 12. (proof clip finding 1): a walk in from off
                    # screen. "enter" = the x of the frame edge: no turn on the spot (he arrives already walking) and the walk starts
                    # early, so he crosses the edge on the cue word (it stood off screen for the whole turn and most of the walk)
                    te_ = ta; tw = 0.0; ta = ta - abs(float(a["enter"]) - cx) / spd
                out.append(dict(do="walk", t0=ta, t1=ta + tw + dur, x0=cx, x1=to, tw=tw)); cx = to; ct = ta + tw + dur
                if te_ is not None: out[-1]["t_edge"] = te_
                if gw_ is not None: out[-1].update(gw_)
            elif do in ("sit", "stand"):
                fdir = float(a.get("face", (1.0 if out and out[-1].get("x1", cx) >= out[-1].get("x0", cx) else -1.0) if out and out[-1]["do"] == "walk" else (1.0 if self.face >= 0 else -1.0)))
                from .motion import SIT_DOWN_S, STAND_UP_S, TURN_S
                dur = (SIT_DOWN_S if do == "sit" else STAND_UP_S) * float(a.get("tempo", 1.0)) / et_  # (a sad figure sits down slower, a nervous one faster)  # 28. 11.: research-based durations
                pw = out[-1] if out and out[-1]["do"] == "walk" else None
                tt_ = .7 if (do == "sit" and pw is not None and (1.0 if pw["x1"] >= pw["x0"] else -1.0) * fdir < 0) else 0.0  # 28. 11.: turn round to the chair first
                ff_ = False
                if do == "sit" and not self.d.get("sit") and os.environ.get("RM_SITTURN_OLD") != "1" and not (out and out[-1]["do"] in ("walk", "stoke", "pour", "stand", "sit")):
                    tt_ = TURN_S; ff_ = True  # 9. 12. (proof clip finding 3): standing toward us, he snapped to profile in one frame (76 %) - turn first
                pre = 1.05 if (do == "stand" and self.d0.get("pose") == "cup") else 0.0  # 28. 11.: the mug goes onto the table first
                sf0 = None
                if do == "stand" and os.environ.get("RM_STANDTURN_OLD") != "1":  # 7. 12. night: seated toward the camera (front / 3/4)
                    # she stood up in profile from the first frame (a 65 % drawing switch) and toward the side her face happened to
                    # lean to, then turned through the front to walk the other way. Now: stand toward the next walk, and first turn
                    # on the seat from the face she sits with to that profile (~0.6 s, the weight shifts forward as the torso turns)
                    nw = next((b for b in acts[ia_ + 1:] if b.get("do") == "walk" and b.get("to") is not None), None)
                    # (only from a seat she was put on facing the room: after a "sit" act she sits in profile and stands as before)
                    if sface is not None and "face" not in a and nw is not None and abs(float(nw["to"]) - cx) > 1: fdir = 1.0 if float(nw["to"]) > cx else -1.0
                    fe2_ = fdir * (1.0 if os.environ.get("RM_STANDTURN2_OLD") == "1" else 90.0 / (35.0 / .6))  # the profile it stands up in (charfmt face 1.543)
                    sfb_ = sface
                    if sface is not None and os.environ.get("RM_STANDBEAT_OLD") != "1":  # 11. 12. (W4.1): a seated beat that turned her
                        # (beats "face") before the stand: the turn on the seat starts from that face, not the face she sat down with -
                        # she snapped back to the seat face in one frame (Tunnel-style repro r_food: face -1 -> +0.96, snack hand swapped)
                        bf_ = [b for b in getattr(self, "beats", ()) if b.get("face") is not None and b["t"] <= ta + pre]
                        if bf_: sfb_ = float(bf_[-1]["face"])
                    if sface is not None and abs(sfb_ - fe2_) > .25: sf0 = sfb_; tt_ = .6 * min(1.0, abs(sfb_ - fe2_) / 1.0)
                fr_ = float(a.get("from", 0.0))  # 28. 11.: cut on action - the shot opens with the move already this far along (0..1)
                if fr_ > 0: ta = self.sh.t0 - fr_ * dur; pre = 0.0; tt_ = 0.0
                out.append(dict(do=do, t0=ta + pre, t1=ta + pre + tt_ + dur, x=cx, face=fdir, tt=tt_, put=ta, sf0=sf0)); seated = do == "sit"; ct = ta + pre + tt_ + dur
                if ff_: out[-1]["ff"] = True
                sface = None  # 7. 12. night: after a sit act she sits in profile (stand keeps the old behaviour)
            elif do == "coat_off":
                rack = float(a.get("rack", cx + 160)); dur = 3.2 * kt
                out.append(dict(do="coat_off", t0=ta, t1=ta + dur, x=cx, rack=rack, to=a.get("to", look), frm=look, kt=kt))
                try:
                    from . import curtain_berlin as _CB; _CB.COAT_HUNG[self.d["id"]] = ta + 2.35 * kt
                except Exception: pass
                look = a.get("to", look); ct = ta + dur
            elif do == "wait":
                ct = ta + float(a.get("dur", 1.0))
            elif do == "stoke":  # brown-coal briquettes from the bucket into the tiled stove; the fire flares up
                n = int(a.get("times", 2)); dur = 2.2 * n * kt; tgt = float(a.get("stove", cx - 200))
                out.append(dict(do="stoke", t0=ta, t1=ta + dur, x=cx, n=n, face=1.0 if tgt > cx else -1.0, kt=kt))
                try:
                    from . import curtain_berlin as _CB
                    for k_ in range(n): _CB.STOVE_FLARE.append(ta + (2.2 * k_ + 1.75) * kt)
                except Exception: pass
                ct = ta + dur
            elif do == "mail":  # open the little door of the mailbox, take the letter out, close the door, look at the letter
                col_, row_ = a.get("box", (None, 1))
                if col_ is None: col_ = max(0, min(5, math.ceil((cx + 150 * self.s - 530) / 110)))  # the first box clear of her right shoulder
                cell = (480 + col_ * 110, 560 + row_ * 120)
                out.append(dict(do="mail", t0=ta, t1=ta + 4.0 * kt, x=cx, kt=kt, cell=cell)); ct = ta + 4.0 * kt
            elif do == "pour":  # pour coffee from a pot into a cup on the table (standing, profile)
                tgt = float(a.get("cup", cx + 150)); out.append(dict(do="pour", t0=ta, t1=ta + 3.0 * kt, x=cx, face=1.0 if tgt > cx else -1.0, kt=kt)); ct = ta + 3.0 * kt
        T1 = float(getattr(self.sh, "t1", 0) or 0); T0 = float(getattr(self.sh, "t0", 0) or 0)
        if out and T1 and os.environ.get("RM_ACTFIT_OLD") != "1" and (out[-1]["do"] in ("sit", "stand") or out[0].get("t_edge") is not None):
            # 9. 12. (proof clip finding 2): the cut came 45 % into sitting down - he lifted a leg and stayed standing. A chain that
            # ends in sit / stand (or walks in) is pulled earlier so it ends 0.3 s before the cut, never before the shot starts
            over = out[-1]["t1"] - (T1 - .3)
            room = (out[0]["t_edge"] if out[0].get("t_edge") is not None else out[0]["t0"]) - (T0 + .15)
            sh_ = min(over, max(0.0, room))
            if out[0].get("t_edge") is not None and out[-1]["do"] == "walk" and (sh_ < over or not 0 <= out[-1]["x1"] <= 1920): sh_ = 0.0  # a walk in
            # that cannot stop before the cut (or walks out again: across) keeps its cue word
            if sh_ > .01:
                for g in out:
                    for k_ in ("t0", "t1", "put", "t_edge"):
                        if g.get(k_) is not None: g[k_] -= sh_
                if getattr(self.sh, "tl", None) is not None: self.sh.tl.warn.append(f"shot {self.sh.sh.get('k')}: '{self.d['id']}' acts moved {sh_:.1f} s earlier so they end before the cut")
            if over - sh_ > .01 and getattr(self.sh, "tl", None) is not None and 0 <= out[-1].get("x1", out[-1].get("x", 0)) <= 1920:
                self.sh.tl.warn.append(f"shot {self.sh.sh.get('k')}: '{self.d['id']}' acts end {over - sh_ + .3:.1f} s after the cut - longer shot or earlier cue")
        return out

    def _snack_face(self, t, face):
        """11. 12. (B5): the face that picks the snack hand. From the start of a stand act until the next beat that turns the
        face: the face the figure had when the stand began (act_state / beats at that time - a pure function of the shot, never
        remembered from the previous drawn frame, so a frame drawn alone shows the same hand as in sequence). Otherwise the face
        of this frame, as before: a beat turn keeps the facing hand (a hand fixed through a seated beat turn jumped more, Muse's
        sticky hand too). Walking does not hold the snack up, so a walk after the stand changes nothing here.
        11. 12. evening (W4.1, his "A"): one hand for the whole shot - the hand facing the camera at the shot start keeps the snack
        through every turn (after a turn it is the far hand). The facing hand changed mid-turn and the snack swung 105 px through
        the front (repro r_food). RM_TURNHAND_OLD=1 = the B5 rule above."""
        if os.environ.get("RM_TURNHAND_OLD") != "1":
            if not self.acts: return self.base["face"] if self.base.get("face") is not None else face  # 16. 12.: a figure with no acts (works) crashed in act_state
            A0_ = self.act_state(self.sh.t0)
            return A0_["face"] if A0_["face"] is not None else self.base["face"]
        g = None
        for g_ in (self.acts or ()):
            if g_["do"] == "stand" and g_["t0"] <= t: g = g_
        if g is None: return face
        if any("face" in b_ and g["t1"] < b_["t"] <= t for b_ in self.beats): return face
        A_ = self.act_state(g["t0"])  # a stand turns her back to the seat face (the face she sat with), whatever beats turned her
        return A_["face"] if A_["face"] is not None else self.base["face"]

    def act_state(self, t):
        A = dict(x=self.x, walking=False, wx0=None, face=None, sit_p=1.0 if self.d0.get("sit") else None, look=self.look0, arms=None, hold=None, view=None,
                 crouch=0.0, lean=0.0, hand_item=None, gaze=0.0, turn=None)
        for g in self.acts:
            if t < g["t0"]: break
            for k_ in ("hold_al", "hold_k", "lookx"): A.pop(k_, None)
            if t >= g["t1"]:  # 8. 12. 2026: which side a charfmt figure came to the front from (draw_spec front_side) - set once the act is done (a turn through the front mid-act keeps the old side)
                if g["do"] == "walk" and g.get("x1") is not None and g["x1"] != g["x0"]: A["fside"] = 1.0 if g["x1"] > g["x0"] else -1.0
                elif g.get("face"): A["fside"] = 1.0 if g["face"] > 0 else -1.0
            u = min(1.0, (t - g["t0"]) / max(.01, g["t1"] - g["t0"]))
            if g["do"] == "walk":
                dirw = 1.0 if g["x1"] > g["x0"] else -1.0; tw = g.get("tw", 0.0); el = t - g["t0"]
                if el < tw:  # turning on the spot toward the way she is going - from the view she is really in
                    A["x"] = g["x0"]; A["face"] = None; i_ = self.acts.index(g); pg = self.acts[i_ - 1] if i_ else None
                    pv = "profile" if pg is not None and (pg["do"] in ("stoke", "pour", "sit", "stand") or (pg["do"] == "walk" and A.get("view") == "profile")) else "front"
                    pf = (pg.get("face") if pg is not None and pg.get("face") is not None else (1.0 if pg is not None and pg.get("x1", 0) > pg.get("x0", 0) else -1.0)) if pv == "profile" else A.get("face0", self.face)
                    k_ = el / tw
                    if g.get("dview"):  # 7. 12. night: turn toward a walk into depth (away = back, toward the camera = front)
                        fd_ = .2 * dirw if g["dview"] == "back" else math.copysign(.06, self.face or dirw)
                        if pv != g["dview"]: A["turn"] = (pv, pf, g["dview"], fd_, k_)
                        else: A["turn"] = None; A["view"] = pv; A["face"] = pf + (fd_ - pf) * ease(k_)  # already that way: the face just eases round
                        continue
                    if pv == "profile" and pf * dirw > 0: A["view"] = "profile"; A["face"] = dirw; A["turn"] = None  # already facing that way
                    elif pv == "profile": A["turn"] = ("profile", pf, "front", 0.0, k_ * 2) if k_ < .5 else ("front", 0.0, "profile", dirw, k_ * 2 - 1)  # about-turn through the front
                    else: A["turn"] = ("front", pf, "profile", dirw, k_)
                    continue
                uw = min(1.0, (el - tw) / max(.01, g["t1"] - g["t0"] - tw))
                from .motion import walk_frac; Dw_ = g["t1"] - g["t0"] - tw; ue = walk_frac(uw * Dw_, Dw_); A["x"] = lerp(g["x0"], g["x1"], ue); A["walking"] = uw < 1; A["wx0"] = g["x0"]; A["wx1"] = g["x1"]; A["w_t0"] = g["t0"] + tw; A["w_t1"] = g["t1"]  # 29. 11.: start / stop of the walk (settle the body over ~0.45 s)
                A["face"] = dirw; A["turn"] = None
                if os.environ.get("RM_TURN_OLD") != "1": A.pop("view", None)
                if g.get("dview") and uw < 1: A["view"] = g["dview"]; A["face"] = .2 * dirw if g["dview"] == "back" else math.copysign(.06, self.face or dirw); A["dwalk"] = True  # 7. 12. night: into depth  # 1. 12. (selftest): the previous walk's profile stuck after this one ended -> snap to profile after the turn to the room
                if uw >= 1:  # arrived: turn back toward the room unless the next action keeps the profile
                    nxt = next((h for h in self.acts if h["t0"] >= g["t1"] - .01), None)
                    keeps = nxt is not None and nxt["do"] in ("walk", "sit", "stoke", "pour") and nxt["t0"] - g["t1"] < 1.0
                    ka = (t - g["t1"]) / .5
                    A["face"] = None if not keeps else dirw
                    if not keeps and ka < 1: A["turn"] = (g.get("dview") or "profile", (.2 * dirw if g.get("dview") == "back" else math.copysign(.06, self.face or dirw)) if g.get("dview") else dirw, "front", self.face, ka)
                    elif keeps: A["view"] = "profile"
            elif g["do"] == "sit" and g.get("tt") and t - g["t0"] < g["tt"]:  # about-turn on the spot (profile -> front -> profile) before sitting
                k_ = (t - g["t0"]) / g["tt"]; A["x"] = g["x"]; A["face"] = None; A["sit_p"] = None
                A["turn"] = ("profile", -g["face"], "front", 0.0, k_ * 2) if k_ < .5 else ("front", 0.0, "profile", g["face"], k_ * 2 - 1)
                if g.get("ff"): A["turn"] = ("front", float(self.face or 0.0), "profile", g["face"], ease(k_))  # 9. 12.: from standing toward us
            elif g["do"] == "sit":
                u = min(1.0, (t - g["t0"] - g.get("tt", 0.0)) / max(.01, g["t1"] - g["t0"] - g.get("tt", 0.0)))
                A["turn"] = None; A["sit_p"] = u; A["x"] = g["x"]; A["face"] = g["face"]; A["view"] = "profile"; A["gaze"] = .35 * math.sin(math.pi * u) ** 2  # (28. 11.: sin^2 - the head starts and stops softly) sits sideways at the table, a glance at the seat
            elif g["do"] == "stand" and g.get("sf0") is not None and t - g["t0"] < g["tt"]:  # 7. 12. night: turn on the seat first
                k_ = ease((t - g["t0"]) / g["tt"]); A["sit_p"] = 1.0; A["stand_u"] = None; A["x"] = g["x"]; A["turn"] = None
                fe_ = g["face"] * (90.0 / (35.0 / .6) if self.look.get("char") else 1.0)  # charfmt: front face 1.543 = 90 deg (= the profile it stands up in)
                A["face"] = g["sf0"] + (fe_ - g["sf0"]) * k_; A.pop("view", None)
            elif g["do"] == "stand":
                if g.get("sf0") is not None: u = min(1.0, (t - g["t0"] - g["tt"]) / max(.01, g["t1"] - g["t0"] - g["tt"]))
                A["sit_p"] = 1 - u if u < 1 else None; A["stand_u"] = u if u < 1 else None; A["x"] = g["x"]; A["face"] = g["face"]; A["view"] = "profile"  # 28. 11.: stays in profile after standing (no snap to the front)
            elif g["do"] == "coat_off":
                A["turn"] = None; A["x"] = g["x"]; tt = u * (g["t1"] - g["t0"]) / g.get("kt", 1.0); side = 1.0 if g["rack"] > g["x"] else -1.0
                A["look"] = g["to"] if tt >= .6 else g["frm"]; A["hold_opts"] = dict(s=.62, coat=self.sh.cast.get(g["frm"], {}).get("color", "#6E7050"))
                A["gaze"] = .35 if tt < 1.9 else -.5 * math.sin(math.pi * min(1.0, (tt - 1.9) / 1.1))  # down at the buttons, up at the hook
                if tt < .6: A["arms"] = (("down", "collar", ease(tt / .6)),) * 2
                elif tt < 1.3: A["arms"] = (("collar", "hold", ease((tt - .6) / .7)),) * 2  # the hands pull the coat forward off the shoulders
                elif tt < 1.9: A["arms"] = ("hold", "hold"); A["hold"] = "coat_bundle"
                elif tt < 2.35:
                    fr_ = ("hold", "down", ease((tt - 1.9) / .45))  # the free hand lets go and drops (no snap)
                    A["arms"] = (fr_, ("hold", "hang_up", ease((tt - 1.9) / .45))) if side > 0 else (("hold", "hang_up", ease((tt - 1.9) / .45)), fr_)
                    A["hold"] = "coat_bundle" if tt < 2.08 else None; A["hold_al"] = 1 - ease((tt - 1.9) / .18)  # the bundle opens into the hanging coat
                    A["coat_fly"] = (ease((tt - 1.9) / .45), g["rack"], self.sh.cast.get(g["frm"], {}).get("color", "#6E7050"))  # the coat rides up with the hand
                elif tt < 3.2: A["arms"] = ("down", ("hang_up", "down", ease((tt - 2.35) / .85))) if side > 0 else (("hang_up", "down", ease((tt - 2.35) / .85)), "down")
                if .6 <= tt < 1.25: A["lookx"] = (g["frm"], ease((tt - .6) / .65))  # the coat slides down off the shoulders
                if .85 <= tt < 1.9: A["hold"] = "coat_bundle"; A["hold_al"] = ease(min(1.0, (tt - .85) / .4)); A["hold_k"] = .8 + .2 * ease(min(1.0, (tt - .85) / .6))  # ...and gathers in the hands  # brought round to the front
                A["face"] = side * (.25 + .65 * ease(min(1.0, max(0.0, (tt - .9) / 1.0))))  # the head turns toward the rack gradually
                if tt > 2.9: A["face"] = lerp(side * .9, self.face, ease(min(1.0, (tt - 2.9) / .3)))
            elif g["do"] == "stoke":
                A["x"] = g["x"]; A["face"] = g["face"]; A["view"] = "profile"; tt = u * (g["t1"] - g["t0"]) / g.get("kt", 1.0)
                if u < 1:
                    cyc = tt % 2.2; down = math.sin(math.pi * min(1.0, cyc / 2.2))  # one smooth crouch per briquette
                    A["crouch"] = .75 * down; A["lean"] = 34 * down; A["gaze"] = .9 * down
                    if cyc < .75: A["arms"] = ("down", ("down", "reach_floor", ease(cyc / .75)))
                    elif cyc < 1.75: A["arms"] = ("down", ("reach_floor", "stove_door", ease((cyc - .75) / 1.0))); A["hand_item"] = ("briquette", None)
                    else: A["arms"] = ("down", ("stove_door", "down", ease((cyc - 1.75) / .45)))
                    if g["face"] > 0: A["arms"] = tuple(reversed(A["arms"]))  # the working hand is the near one
            elif g["do"] == "mail":  # turn to the box, open its little door, take the letter, close the door, turn back
                A["x"] = g["x"]; tt = u * (g["t1"] - g["t0"]) / g.get("kt", 1.0)
                if u < 1:
                    from .kit import ARM as _ARM
                    x0_, y0_ = g["cell"]; cxm = x0_ + 50; hinge = y0_ + 110
                    def door_top(th): return (cxm, hinge - 110 * math.cos(math.radians(th)) - 8)
                    th = 0.0
                    if tt < .9: th = 0.0
                    elif tt < 1.4: th = 150 * ease((tt - .9) / .5)
                    elif tt < 2.4: th = 150
                    elif tt < 2.9: th = 150 * (1 - ease((tt - 2.4) / .5))
                    A["mb"] = dict(cell=g["cell"], th=th)
                    key = "_mb_" + self.d["id"]
                    if tt < .9: wt = door_top(0); kk = ease(max(0.0, (tt - .3) / .6)); base = "down"
                    elif tt < 1.4: wt = door_top(th); kk = 1.0; base = None
                    elif tt < 1.9: a_ = door_top(150); b_ = (cxm, y0_ + 50); k2 = ease((tt - 1.4) / .5); wt = (lerp(a_[0], b_[0], k2), lerp(a_[1], b_[1], k2)); kk = 1.0; base = None
                    elif tt < 2.4: a_ = (cxm, y0_ + 50); b_ = (cxm - 20, hinge + 50); k2 = ease((tt - 1.9) / .5); wt = (lerp(a_[0], b_[0], k2), lerp(a_[1], b_[1], k2)); kk = 1.0; base = None
                    elif tt < 2.9: wt = door_top(th); kk = 1.0; base = None
                    else: wt = door_top(0); kk = 1 - ease(min(1.0, (tt - 2.9) / .5)); base = "hold"
                    if tt >= 2.4 and tt < 2.55:  # from holding the letter low up to the door: blend in
                        a_ = (cxm - 20, hinge + 50); k2 = ease((tt - 2.4) / .15); dt_ = door_top(th); wt = (lerp(a_[0], dt_[0], k2), lerp(a_[1], dt_[1], k2))
                    _ARM[key] = arm_target_front(self.sh.cast.get(self.look0, {}), wt[0], wt[1], 1, g["x"], self.y, self.s)
                    if base is None: A["arms"] = ("down", key)
                    elif base == "down": A["arms"] = ("down", ("down", key, kk))
                    else:
                        lk_ = ("down", "hold", ease(min(1.0, (tt - 2.9) / .5)))  # the other hand comes up to the letter too
                        A["arms"] = (lk_, ("hold", key, kk)) if kk > 0 else (lk_, "hold")
                    A["face"] = .3; A["view"] = "back" if .55 <= tt < 2.95 else None
                    if tt < .55: A["turn"] = ("front", .3, "back", .3, tt / .55)
                    elif 2.95 <= tt < 3.5: A["turn"] = ("back", .3, "front", 0.0, (tt - 2.95) / .55)
                    if tt >= 1.9: A["letter"] = (min(1.0, (tt - 1.9) / .3), None)
                    if tt > 3.2: A["face"] = 0.0; A["gaze"] = .6 * min(1.0, (tt - 3.2) / .4)  # reads the envelope
                else:  # done: she keeps the letter in her hands
                    A["arms"] = ("hold", "hold"); A["letter"] = (1.0, None); A["face"] = 0.0; A["gaze"] = .6
            elif g["do"] == "pour":
                A["x"] = g["x"]; A["face"] = g["face"]; A["view"] = "profile"; tt = u * (g["t1"] - g["t0"]) / g.get("kt", 1.0)
                if u < 1:
                    A["lean"] = 10 * math.sin(math.pi * u); tl_ = 0.0; A["gaze"] = .7 * math.sin(math.pi * u)
                    if tt < .7: A["arms"] = ("down", ("down", "pour", ease(tt / .7)))
                    elif tt < 2.3: A["arms"] = ("down", "pour"); tl_ = math.sin(math.pi * min(1.0, (tt - .7) / 1.6))
                    else: A["arms"] = ("down", ("pour", "down", ease((tt - 2.3) / .7)))
                    if g["face"] > 0: A["arms"] = tuple(reversed(A["arms"]))
                    A["hand_item"] = ("coffee_pot", tl_)
        done = [g for g in self.acts if g["do"] in ("coat_off", "stoke", "pour") and 0 <= t - g["t1"] < .5]
        if done and A["arms"] is None: A["arm_in"] = ease((t - done[-1]["t1"]) / .5)  # 28. 11.: hands ease from 'down' into the pose (no snap)
        return A

    def _gait(self, emotion=None, A=None):
        from . import acting as _ACT
        hold = ((A["hold"] if A is not None and A.get("hold") else None) or self.d.get("holding"))
        g = _ACT.gait(self.look, emotion if emotion is not None else self.d.get("emotion"), hold, self.d.get("carry"))
        return g

    def _chain_body(self, t, kind=None):
        """3. 12. (engine/chain.py): the body's path as a pure function of t - metres, y down - and the facing for the
        collision (+-1 while walking in profile and 0.6 s after, else 0). Same cases as _draw (acts, walk, enter, exit,
        moves; stairs ignored). For the net bag the hand's swing with the step is added (it drives the pendulum)."""
        m_ = _MOT.PX_PER_M * self.s; x = self.x; d = 0.0; wx0 = None; amp = 0.0; t0, t1 = self.sh.t0, self.sh.t1
        from . import locomotion as _LOC
        if not _LOC.old():  # 7. 12. (audit P4): the drawn root path (walk_slow, gait speed, stairs, moves) - the chain used to follow its own copy
            sm = float(self.sh.spec.get("slowmo", 1.0) or 1.0)
            if sm != 1.0: t = self.sh.t0 + (t - self.sh.t0) * sm
            A = self.act_state(t) if self.acts else None; L_ = _LOC.at(self, t, A, _LOC.story_emotion(self, t)); x = L_["x"] + _LOC.hip_reach(self, t, A, L_["walking"])
            sm_ = lambda u: (lambda v: v * v * (3 - 2 * v))(min(1.0, max(0.0, u)))
            if L_["walking"]: wx0 = L_["wx0"]; amp = 1.0
            if A is not None:  # the collision eases in over the first 0.4 s of a walk and out over 0.8 s after it
                if A["walking"]: d = (1.0 if A.get("wx1", x) > A["wx0"] else -1.0) * max(.001, sm_((t - A.get("w_t0", t)) / .4))
                elif A.get("w_t1") is not None and 0 <= t - A["w_t1"] < .8 and A.get("wx1") is not None: d = (1.0 if A["wx1"] > A["wx0"] else -1.0) * max(.001, 1 - sm_((t - A["w_t1"]) / .8))
            elif self.walk:
                u = K(t, t0 + .1, max(.5, (t1 - t0) - .4))
                if 0 < u < 1: d = (1.0 if self.walk[1] > self.walk[0] else -1.0) * max(.001, min(1.0, u * 6, (1 - u) * 6))
            elif L_["walking"] and L_["mv_dir"] is not None: d = L_["mv_dir"]
            elif L_["walking"] and self.enter: d = 1.0 if self.x > L_["wx0"] else -1.0
            xm = x / m_
            if kind == "net_bag" and wx0 is not None and amp:  # the hanging hand swings ~5 cm with each step (feet-locked phase, as in _draw)
                ph = abs(x - wx0) * math.pi / _LOC.stride_px(self, L_); ramp = min(1.0, abs(x - wx0) / (70 * self.s))
                xm += .05 * math.sin(ph) * ramp * ramp * (3 - 2 * ramp)
            return xm, 0.0, d
        if self.acts:
            A = self.act_state(t); x = A["x"]
            sm_ = lambda u: (lambda v: v * v * (3 - 2 * v))(min(1.0, max(0.0, u)))  # the collision eases in over the first 0.4 s of a walk and out over 0.8 s after it
            if A["walking"]: d = (1.0 if A.get("wx1", x) > A["wx0"] else -1.0) * max(.001, sm_((t - A.get("w_t0", t)) / .4)); wx0 = A["wx0"]; amp = 1.0
            elif A.get("w_t1") is not None and 0 <= t - A["w_t1"] < .8 and A.get("wx1") is not None: d = (1.0 if A["wx1"] > A["wx0"] else -1.0) * max(.001, 1 - sm_((t - A["w_t1"]) / .8))
        elif self.walk:
            u = K(t, t0 + .1, max(.5, (t1 - t0) - .4)); u = lerp(u, ease(u), .4) if self.look.get('rig') == 'adult' else u
            x = lerp(self.walk[0], self.walk[1], u); wx0 = self.walk[0]
            if 0 < u < 1: d = (1.0 if self.walk[1] > self.walk[0] else -1.0) * max(.001, min(1.0, u * 6, (1 - u) * 6)); amp = 1.0
        elif self.moves:
            x, stp_ = self.pos_x(t)
            ms_ = self.move_seg(t) if stp_ else None
            if ms_ is not None: d = 1.0 if ms_[1] > ms_[0] else -1.0
        if self.enter and not self.acts and not self.walk:
            spd = _MOT.walk_mps(self.look) * m_; x0 = -260 if self.enter == "left" else W + 260
            dur = min(max(1.1, abs(self.x - x0) / spd), max(1.1, (t1 - t0) * .8)); u = K(t, t0, dur)
            x = lerp(x0, self.x, u if u < .85 else .85 + .15 * ease_out((u - .85) / .15)); wx0 = x0
            if u < .995: d = 1.0 if self.x > x0 else -1.0; amp = 1.0
        if self.exit and not self.acts:
            spd = _MOT.walk_mps(self.look) * m_; x1 = -300 if self.exit == "left" else W + 300
            dur = min(max(1.1, abs(x1 - x) / spd), max(1.1, (t1 - t0) * .8)); u = K(t, t1 - dur, dur)
            if u > 0: wx0 = x; u = lerp(u, u * u, .35); x = lerp(x, x1, u); d = 1.0 if x1 > wx0 else -1.0; amp = 1.0
        xm = x / m_
        if kind == "net_bag" and wx0 is not None and amp:  # the hanging hand swings ~5 cm with each step (feet-locked phase, as in _draw)
            ph = abs(x - wx0) * math.pi / (2 * 46 * 1.7 * self.s * getattr(self, "_stride0", 1.0)); ramp = min(1.0, abs(x - wx0) / (70 * self.s))
            xm += .05 * math.sin(ph) * ramp * ramp * (3 - 2 * ramp)
        return xm, 0.0, d

    def _walking_at(self, t):
        """7. 12. (P1): is the figure stepping at time t - the same cases and order as _draw (moves, acts, walk, enter, exit)."""
        t0, t1 = self.sh.t0, self.sh.t1; x = self.x; walking = False; A = self.act_state(t) if self.acts else None
        from . import locomotion as _LOC
        if not _LOC.old(): return _LOC.at(self, t, A, _LOC.story_emotion(self, t))["walking"], A  # 7. 12. (audit P4): the drawn root path
        if self.moves and not (self.walk or self.enter or self.exit): x, walking = self.pos_x(t)
        if A is not None: x = A["x"]; walking = A["walking"]
        adult = self.look.get('rig') == 'adult'
        if self.walk: u = K(t, t0 + .1, max(.5, (t1 - t0) - .4)); walking = 0 < u < 1; x = lerp(self.walk[0], self.walk[1], u)
        elif self.enter:
            x0 = -260 if self.enter == "left" else W + 260
            if adult:
                spd = _MOT.walk_mps(self.look) * _MOT.PX_PER_M * self.s / float(getattr(getattr(self.sh, "tl", None), "story", {}).get("walk_slow", 1.0)); G_ = self._gait(None, A)
                if G_: spd *= G_["speed"]
                dur = min(max(1.1, abs(self.x - x0) / spd), max(1.1, (t1 - t0) * .8)); u = K(t, t0, dur); walking = u < .995
            else: walking = K(t, t0, 1.1) < .97
        if self.exit:
            x1 = -300 if self.exit == "left" else W + 300
            if adult:
                spd = _MOT.walk_mps(self.look) * _MOT.PX_PER_M * self.s / float(getattr(getattr(self.sh, "tl", None), "story", {}).get("walk_slow", 1.0)); G_ = self._gait(None, A)
                if G_: spd *= G_["speed"]
                dur = min(max(1.1, abs(x1 - x) / spd), max(1.1, (t1 - t0) * .8)); walking = walking or K(t, t1 - dur, dur) > 0
            else: walking = walking or K(t, t1 - 1.1, 1.0) > 0
        return walking, A

    def root_x(self, t):
        """7. 12. (audit P1 step 5): screen x of the figure at time t (raw shot clock) - the drawn root path (locomotion.at via
        _chain_body; selftest LOCO keeps it <= 0.5 px from the drawn figure). For other figures to look at, instead of cur_x."""
        if getattr(self, "persp_ride", None) is not None or self.d.get("ride"): return self.cur_x
        x_ = self._chain_body(t)[0] * _MOT.PX_PER_M * self.s
        if getattr(self, "gr", None) is not None:  # 7. 12. night: a walk into depth - the screen point, not the flat walk's
            from . import depthwalk as _DW; x_ = _DW.map_pt(self, t, x_, self.y)[0]
        return x_

    def _mug_at_t(self, t, A):
        """7. 12. (audit P1 step 5): where the mug she put down stands at time t (None = no mug on the table). It used to be
        remembered from the last frame drawn while not walking, so a frame drawn alone after she walked off lost the mug.
        Same rule as before: a stand action from the cup pose, the mug is down once the hand has put it (put + 0.45 s).
        RM_MUG_OLD=1 = the old memory."""
        if A is None or not self.acts: return None
        st = self.state(t)[0]
        if st["pose"] != "cup": return None
        gst = next((g for g in self.acts if g["do"] == "stand" and t >= g.get("put", g["t0"])), None)
        if gst is None or (t - gst.get("put", gst["t0"])) / .45 < 1.0: return None
        sd_ = self.floor - self.sh.seat(); ys_ = self.floor - sd_ + (hip_h(self.look) - (rig_geo(self.look)[2] if is_v2(self.look) else 0) - 8) * self.s
        dd0 = 1 if gst["face"] >= 0 else -1
        if self.look.get("char") and os.environ.get("RM_CHARMUGPOS_OLD") != "1":
            # 8. 12.: a charfmt figure: hand_world reads where the hand was drawn LAST (charfmt.HANDS), so the mug stood wherever the
            # previous frame's hand was (selftest char_cup order diffs up to 7 %, and it floated beside the table after a seat turn).
            # Now: where the hand really put it - the figure drawn once, off screen, at the moment the hand lets go (cached).
            key_ = ("mug", gst["t0"], gst.get("put"))
            mc_ = self.__dict__.setdefault("_mugpos", {})
            if key_ not in mc_:
                if getattr(self, "_mug_probe", False): return None
                from . import charfmt as _CFm
                keep_ = _CFm.HANDS.get(id(self.look)); ktok_ = _CFm.HANDS_TOK.get(id(self.look)); self._mug_probe = True
                try:
                    rec_ = skia.PictureRecorder(); rc_ = rec_.beginRecording(skia.Rect(-4000, -4000, 6000, 5000))
                    self.draw(rc_, gst.get("put", gst["t0"]) + .44); rec_.finishRecordingAsPicture()
                    p_ = next((h_['pos'] for h_ in (_CFm.HANDS.get(id(self.look)) or ()) if h_['near']), None); mc_[key_] = p_[0] if p_ else None
                except Exception: mc_[key_] = None
                finally:
                    self._mug_probe = False
                    if keep_ is not None: _CFm.HANDS[id(self.look)] = keep_; _CFm.HANDS_TOK[id(self.look)] = ktok_
                    else: _CFm.HANDS.pop(id(self.look), None); _CFm.HANDS_TOK.pop(id(self.look), None)
            if mc_[key_] is not None: return mc_[key_]
        return hand_world(self.look, "table", dd0, gst["x"], ys_, self.s, sitting=True)[0]

    def _exert_at(self, t):
        """7. 12. (P1): the last time <= t the figure exerted itself (walking up stairs, or walking with a heavy load), on the frame grid,
        as a pure function of t (it used to be remembered from the previous drawn frames). None = not in the last 12 s.
        RM_EXERT_OLD=1 = the old memory."""
        if os.environ.get("RM_EXERT_OLD") == "1": return getattr(self, "_exert", None)
        if self.look.get('rig') != 'adult': return None
        cache = self.__dict__.setdefault("_exc", {}); st_i = (self.sh.info or {}).get("stairs")
        def ex(k):
            if k not in cache:
                tt = k / 120.0; w_, A_ = self._walking_at(tt); r_ = False
                if w_:
                    sit_ = (A_["sit_p"] is not None) if A_ is not None else self.d0.get("sit")
                    if st_i and not sit_ and self.d0.get("stairs", True) is not False: r_ = True
                    else:
                        G_ = self._gait(None, A_); r_ = bool(G_ and G_["carry"] > .45)
                cache[k] = r_
            return cache[k]
        k = math.floor(t * 120 + 1e-6); kmin = max(math.floor((self.sh.t0 - .5) * 120), k - 12 * 120)
        while k >= kmin:
            if ex(k): return k / 120.0
            k -= 1
        return None

    def _spring_at(self, t):
        """7. 12. (P1): the body spring (hair / hem / held item drag behind a move and overshoot a stop) as a pure function of t.
        Integrated on a fixed 1/120 s grid from the start of the shot over the body path _chain_body (same as engine/chain.py),
        so a frame drawn alone equals the same frame drawn in sequence. It used to integrate between drawn frames and reset
        after a gap > 0.07 s. RM_SPRING_OLD=1 = the old spring. Returns the sway offset."""
        DT_ = 1.0 / 120.0; t0 = self.sh.t0; g = self.__dict__.get("_sprg")
        if g is None:
            m_ = _MOT.PX_PER_M  # px per metre at s 1 (the old spring used vx / s)
            def tgt(k):
                a_ = t0 + (k - 1) * DT_; b_ = t0 + k * DT_
                vx_ = (self._chain_body(b_)[0] - self._chain_body(a_)[0]) * m_ / DT_
                return max(-3.2, min(3.2, -vx_ / 130.0))
            g = self._sprg = {"tgt": tgt, "st": [(tgt(1), 0.0)]}
        kt = max(0.0, (t - t0) / DT_); st = g["st"]
        while len(st) - 1 < math.ceil(kt):
            k = len(st); p_, v_ = st[-1]; acc_ = 90.0 * (g["tgt"](k) - p_) - 9.0 * v_; v_ += acc_ * DT_; st.append((p_ + v_ * DT_, v_))
        k0 = int(math.floor(kt)); w = kt - k0; k1 = min(k0 + 1, len(st) - 1)
        return st[k0][0] * (1 - w) + st[k1][0] * w

    def pos_x(self, t):
        """x after interaction moves at time t, and whether the actor is stepping."""
        x = self.x; stepping = False
        for (tm, x1, d) in self.moves:
            if t < tm: break
            u = K(t, tm, d); x = lerp(x, x1, ease(u)); stepping = stepping or 0 < u < 1
        return x, stepping

    def move_seg(self, t):
        """6. 12.: start and end x of the interaction move running at time t (None between moves) - for the stride phase and facing."""
        x = self.x
        for (tm, x1, d) in self.moves:
            if t < tm: break
            u = K(t, tm, d)
            if 0 < u < 1: return x, x1
            x = x1
        return None

    def state(self, t):
        st = dict(self.base); prev = dict(self.base); tb = self.sh.t0
        for b in self.beats:
            if t >= b["t"]:
                prev = dict(st); tb = b["t"]
                for k in ("pose", "emotion", "face", "view"):
                    if k in b: st[k] = b[k]
        return st, prev, tb

    def _talk_bob(self, t):
        """Smooth head/body lift while speaking: the open/mid mouth track averaged over ~0.3 s (Hann window), no frame-to-frame jumps.
        RM_TALK_BOB_OLD=1 = the old step."""
        if os.environ.get("RM_TALK_BOB_OLD") == "1": return 3 if self.mouth_at(t) == 'open' else 0
        amp = 1.6 if self.look.get('rig') == 'adult' else 3.0; acc = wsum = 0.0
        for k in range(-5, 6):
            w = .5 + .5 * math.cos(math.pi * k / 6); m_ = self.mouth_at(t + k / 30.0)
            acc += w * (1.0 if m_ == 'open' else .45 if m_ == 'mid' else 0.0); wsum += w
        return amp * acc / wsum

    def _breath_phase(self, t, brate, kx):
        """29. 11.: breathing phase that never jumps. The old phase t * 2pi / 4.2 * brate sped up to ~7 Hz whenever brate changed
        (an emotion change, or the breath calming after stairs / a load): at t = 110 s even a small change of brate moves t * brate a lot.
        That was the "trembling" in episode 2. Now: a constant rate per figure + the exact integral of the extra (out of breath) rate.
        RM_BREATH_OLD=1 = the old phase."""
        if os.environ.get("RM_BREATH_OLD") == "1": return t * 2 * math.pi / 4.2 * brate + self.ph
        b0 = POSTURE.get(self.d0.get("emotion") if hasattr(self, "d0") else self.d.get("emotion"), (0, 0, 1, 1))[3]
        if self.d.get("breath") == "hard": return t * 2 * math.pi / 4.2 * b0 * 1.9 + self.ph
        ex_t = self._exert_at(t); extra = 0.0
        if ex_t is not None and t >= ex_t: extra = .9 * b0 * 3.0 * (1 - math.exp(-min(12.0, t - ex_t) / 3.0))
        return (t * b0 + extra) * 2 * math.pi / 4.2 + self.ph

    def mouth_at(self, t):
        for a, b in self.talk:
            if a - .02 <= t <= b: return self.sh.mouth(t)
        return None

    def _throw_draw(self, c, hn, tgt, dt, face):
        """16. 12. 2026: the thrown thing in flight (mocap "throw", see the mocap branch of draw): 0.5 s from the hand at the
        release to tgt on an arc, spinning, shrinking from 1.3x to 0.75x (it goes away from the camera); then it drops for 0.6 s,
        clipped to the shot's first door, so it falls out of the opening and is gone."""
        from .props import ICONS as _ICt
        from .curtain_props import MOCAP_WEAPONS as _MWt, MOCAP_WEAPON_LEN as _MWLt
        from . import kit as _KTt
        p0 = self._thr_p; tx, ty = float(tgt[0]), float(tgt[1]); T = .5; fs = 1.0 if face >= 0 else -1.0
        H_ = _KTt.fig_px(dict(self.look, rig="adult")) * self.s
        sc0 = (_MWt[hn][0] / 1.75 * H_ / _MWLt[hn]) if hn in _MWt else .5 * self.s
        doors = (self.sh.info or {}).get("doors") or []
        if dt < T:
            u = dt / T; px = p0[0] + (tx - p0[0]) * u; py = p0[1] + (ty - p0[1]) * u - .25 * math.hypot(tx - p0[0], ty - p0[1]) * 4 * u * (1 - u)
            sc = sc0 * (1.3 - .55 * u); rot = fs * 720 * u; clip = None
        elif dt < T + .6:
            v = dt - T; px = tx + fs * 60 * v; py = ty + .5 * 2600 * v * v; sc = sc0 * .75; rot = fs * (720 + 600 * v); clip = doors[0] if doors else None
        else:
            return
        c.save()
        if clip is not None: c.clipRect(skia.Rect(*clip), doAntiAlias=True)
        c.translate(px, py); c.rotate(rot)
        if hn in _MWt:
            from .curtain_wall import pistol as _pt, rifle as _rf
            fx_, fy_ = _MWt[hn][1]; c.scale(sc, sc); c.translate(-fx_, -fy_); (_rf if hn == "rifle" else _pt)(c, 0.0, 0.0, 1.0)
        elif hn in _ICt:
            _ICt[hn](c, 0.0, 0.0, sc * 2.0)
        c.restore()

    def draw(self, c, t):
        """9. 12.: the drawing of this actor at t is the only source of its charfmt hands (charfmt.TOK): a hand_world read
        anywhere else - before the figure is drawn, by another actor, in another frame - no longer returns a stale hand.
        RM_HANDPURE_OLD=1 = the old global memory."""
        from . import charfmt as _CFt
        tk_ = _CFt.TOK[0]; _CFt.TOK[0] = (id(self), round(float(t), 6))
        try:
            pz = self.d.get("pass")
            if pz and os.environ.get("RM_PASS_OLD") != "1": return self._draw_pass(c, t, pz)
            return self._draw_dw(c, t)
        finally: _CFt.TOK[0] = tk_

    def _draw_pass(self, c, t, pz):
        """10. 12. (his note 18:08: "šachtu ber jako dveře, akorát v jiné rovině"): an actor passes through an opening.
        "pass": {"at": cue, "kind": "door" | "shaft", "dir": "in" | "out", "dur": 1.4}
        shaft in = he sinks below the floor line (cut off by the floor, like a door seen in another plane); shaft out = he
        rises out of it (hidden before the cue). door in = he goes into the dark doorway: shrinks 12 % toward the door and
        fades; door out = the reverse (hidden before the cue). Stand him at the opening first (acts walk to its x).
        RM_PASS_OLD=1 = the key is ignored."""
        tp = self.sh.cue(pz.get("at")); dur = max(.2, float(pz.get("dur", 1.4)))
        u = max(0.0, min(1.0, (t - tp) / dur)); u = u * u * (3 - 2 * u)
        p = u if pz.get("dir", "in") == "in" else 1.0 - u          # 0 = fully here, 1 = gone
        if p >= .999: return None
        fl = float(self.floor); x0 = float(self.cur_x if pz.get("x") is None else pz["x"])
        c.save()
        if pz.get("kind", "door") == "shaft":
            c.clipRect(skia.Rect(-4000, -4000, 6000, fl + 2)); c.translate(0, p * 720.0 * float(self.s) * 1.05)
            r = self._draw_dw(c, t)
        else:
            k = 1.0 - .12 * p; c.translate(x0, fl); c.scale(k, k); c.translate(-x0, -fl - 18 * p)
            c.saveLayerAlpha(None, int(255 * (1.0 - p))); r = self._draw_dw(c, t); c.restore()
        c.restore(); return r

    def _draw_dw(self, c, t):
        """7. 12. night: a walk into depth (engine/depthwalk.py) draws the flat walk through one transform per frame."""
        self._dw_xy = None
        if self.gr is None: return self._draw0(c, t)
        from . import depthwalk as _DW
        sm = float(self.sh.spec.get("slowmo", 1.0) or 1.0); ts = self.sh.t0 + (t - self.sh.t0) * sm if sm != 1.0 else t
        P_ = _DW.place(self, ts, self.act_state(ts) if self.acts else None)
        if P_ is None: return self._draw0(c, t)
        X, Y, k, xr = P_; self._dw_xy = (X, Y)
        c.save(); c.translate(X, Y); c.scale(k, k); c.translate(-xr, -self.y)
        try: r = self._draw0(c, t)
        finally: c.restore()
        self.cur_x = X + k * (self.cur_x - xr); self.cur_y = Y + k * (self.cur_y - self.y)
        return r

    def _draw0(self, c, t):  # 28. 11.: a foreground figure (over-the-shoulder) is drawn darker and soft - it frames, it doesn't compete
        if os.environ.get("RM_SILHOUETTE"):  # 28. 11.: silhouette test (stills --silhouette): every figure as a flat black shape
            c.saveLayer(None, skia.Paint(ColorFilter=skia.ColorFilters.Matrix([0, 0, 0, 0, .05, 0, 0, 0, 0, .05, 0, 0, 0, 0, .06, 0, 0, 0, 1, 0])))
            r = self._draw(c, t); c.restore(); return r
        rb = self.sh.rack_blur(self, t) if hasattr(self.sh, "rack_blur") else None
        if rb is not None:  # 28. 11.: rack focus - blur and dim follow the focus pull
            bl, dm = rb
            if bl < .3 and dm < .02: return self._draw_lit(c, t)
            k = 1.0 - dm; m = [k, 0, 0, 0, 0.02, 0, k, 0, 0, 0.02, 0, 0, k * 1.05, 0, 0.03, 0, 0, 0, 1, 0]
            p = skia.Paint(ColorFilter=skia.ColorFilters.Matrix(m), ImageFilter=skia.ImageFilters.Blur(bl, bl) if bl >= .3 else None)
            c.saveLayer(None, p); r = self._draw(c, t); c.restore(); return r
        return self._draw_lit(c, t)

    def _draw_lit(self, c, t):
        dim = getattr(self, "fg_dim", 0.0)
        st_ = self.sh.tl.story if hasattr(self.sh.tl, "story") else {}
        rim = self.sh.spec.get("rim", st_.get("rim", self.look.get("rig") == "adult")) and not dim and not self.sh.card
        if rim:  # 28. 11.: a soft light rim around the figure - separates it from a wall of similar tone
            kk_ = self.sh.key_light(*(getattr(self, "_dw_xy", None) or (self.x, getattr(self, "cur_y", self.y)))) if hasattr(self.sh, "key_light") else None  # (7. 12. night: a depth walk lights from where she really is)
            col = self.sh.spec.get("rim_color", st_.get("rim_color", (kk_ or {}).get("src", "#FFE6BE")))  # 28. 11.: rim takes the colour of the real light source
            ka_ = {"high": 80, "mid": 105, "low": 135}.get(self.sh.key_mode(), 105) if hasattr(self.sh, "key_mode") else 105
            cc = skia.Color(int(col[1:3], 16), int(col[3:5], 16), int(col[5:7], 16), ka_)
            if os.environ.get("RM_RIM_FAST", "1") == "0":
                c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.DropShadow(0, 0, 5 * self.s, 5 * self.s, cc)))
                r = self._draw(c, t); c.restore(); return r
            from . import kit as _KT  # speed (29. 11.): the rim is drawn inside the figure's own tight layer (kit.char_filter), not on a full-frame layer
            _KT._RIM[0] = (5 * self.s * abs(c.getTotalMatrix().getScaleX()), cc)
            try: return self._draw(c, t)
            finally: _KT._RIM[0] = None
        if not dim: return self._draw(c, t)
        k = 1.0 - dim; m = [k, 0, 0, 0, 0.02, 0, k, 0, 0, 0.02, 0, 0, k * 1.05, 0, 0.03, 0, 0, 0, 1, 0]
        p = skia.Paint(ColorFilter=skia.ColorFilters.Matrix(m), ImageFilter=skia.ImageFilters.Blur(5, 5))
        c.saveLayer(None, p); r = self._draw(c, t); c.restore(); return r

    def _draw(self, c, t):
        t_raw_ = t  # 7. 12. (audit P1 step 5): the clock other figures' paths are asked at (they apply slowmo themselves)
        sm = float(self.sh.spec.get("slowmo", 1.0) or 1.0)  # 28. 11.: "slowmo": 0.25 = the shot's motion runs at quarter speed
        if sm != 1.0: t = self.sh.t0 + (t - self.sh.t0) * sm
        A = self.act_state(t) if self.acts else None
        if os.environ.get("RM_MUG_OLD") != "1": self._mug_at = self._mug_at_t(t, A)  # 7. 12. (audit P1 step 5): pure function of t
        if A is not None:  # 28. 11.: actions drive the outfit, seat and position
            self.look = self.sh.cast.get(A["look"], self.look); self.d = dict(self.d0, sit=A["sit_p"] is not None, sit_down=None, stand_up=None)
        st, prev, tb = self.state(t); t0, t1 = self.sh.t0, self.sh.t1
        AD_ = self.look.get('rig') == 'adult'
        P = None  # 29. 11.: performance layer (engine/acting.py) - thought before a change, phased face, listening, mask, status
        if AD_ and self.sh.char_light() and not self.sh.card and self.d.get("acting", True) is not False and self.sh.kind not in ("crowd",):
            st_y = self.sh.tl.story if hasattr(self.sh.tl, "story") else {}
            if self.sh.spec.get("twos", st_y.get("twos")): t = math.floor(t * 12 + 1e-6) / 12.0  # figures 'on twos' (12 poses a second) under a smooth camera
            from . import acting as _ACT; from .kit import ADULT_FACES as _AF
            sw_ = (1.0 if self.d.get("sit") else 0.0) if A is None or A.get("sit_p") is None else _MOT.smooth(A["sit_p"] / .7)
            P = _ACT.perform(self, t, _AF, POSTURE, seated=sw_, talking=self.mouth_at(t) is not None)
            st = dict(st, emotion=P["emotion"]); prev = dict(prev, emotion=P["emotion"])
        tk_ = P["tk"] if P else 1.0
        eyes, mouth, brow, btilt, ex = EMOTIONS.get(st["emotion"], EMOTIONS["neutral"])
        # 11. 12. (B2/B3/B4 + B1): the pose blend runs on the POSE track, not on the last beat of any kind. state() takes tb
        # from the last beat, so a face-only beat 0.1 s after a pose beat (interact: pose at tt-0.1, face at tt) made
        # prev["pose"] == st["pose"] and the arm snapped to the finished pose in one frame (hug 136 px, hands 69 px,
        # shoulder: the arm appeared on the shoulder). And the window was fixed (0.42/0.3 s x tempo) whatever the hand
        # had to travel: a 300 design-px raise in a closeup is ~1300 screen px, i.e. steps over the 160 px track gate -
        # a teleport whatever the easing. So the window also grows with the longest hand travel, at POSE_TRAVEL_PX_S.
        pp_, cp_, tb_p = self.base["pose"], self.base["pose"], self.sh.t0
        for b_ in self.beats:
            if b_["t"] > t: break
            if "pose" in b_: pp_, cp_, tb_p = cp_, b_["pose"], b_["t"]
        pa = POSES.get(pp_, POSES["idle"]); pb = POSES.get(cp_, POSES["idle"])
        trv = 0.0
        for i_ in range(2):
            try: trv = max(trv, math.hypot(*(a_ - b_ for a_, b_ in zip(ARM[pa[i_]][1], ARM[pb[i_]][1]))))
            except Exception: pass
        if os.environ.get("RM_POSETRACK_OLD") == "1":  # old: the window starts at the last beat of any kind, fixed length
            pa = POSES.get(prev["pose"], POSES["idle"]); pb = POSES.get(st["pose"], POSES["idle"]); k = K(t, tb, (.42 if AD_ else .3) * tk_)
        else: k = K(t, tb_p, max((.42 if AD_ else .3) * tk_, trv / POSE_TRAVEL_PX_S))  # 28. 11.: adults move with more weight
        arms = tuple((pa[i], pb[i], k) if pa[i] != pb[i] and k < 1 else pb[i] for i in range(2))
        if st["pose"] in ("cup", "table", "hands_folded", "pat", "hand_out", "lap") and not self.d.get("sit"): arms = ("down", "down")  # 28. 11.: table poses only while seated (also while walking)
        kf = K(t, tb, (.5 if AD_ else .3) * tk_)
        face = lerp(prev["face"], st["face"], back(kf, 1.2) if not AD_ else ease(kf)) if prev["face"] != st["face"] else st["face"]
        turn_eyes = (1 if st["face"] > prev["face"] else -1) * .9 * math.sin(math.pi * min(1.0, K(t, tb - .12, .5))) if AD_ and tb > self.sh.t0 and prev["face"] != st["face"] else 0.0  # the eyes lead a turn
        x = self.x; legs = None; walking = False; wx0 = x; mv_dir = None; walkw_ = 0.0; bob = 1.6 + 1.6 * math.sin(t * 1.7 + self.ph); tilt = 1.1 * math.sin(t * 1.2 + self.ph)
        pa_, pb_ = POSTURE.get(prev["emotion"], (0, 0, 1, 1)), POSTURE.get(st["emotion"], (0, 0, 1, 1)); kk = ease(K(t, tb, .6))
        hd, su, bdep, brate = (lerp(pa_[i], pb_[i], kk) for i in range(4))
        if P: hd, su, bdep, brate = P["posture"]
        if AD_:  # 29. 11.: out of breath after stairs or a heavy load ("breath": "hard", or automatically) - it calms over ~6 s
            ex_t = self._exert_at(t); kx_ = 1.0 if self.d.get("breath") == "hard" else (math.exp(-(t - ex_t) / 3.0) if ex_t is not None and 0 <= t - ex_t < 12 else 0.0)
            brate *= 1 + .9 * kx_; bdep *= 1 + 1.2 * kx_
        bph_ = self._breath_phase(t, brate, kx_ if AD_ else 0.0)
        if AD_: su += 2.5 * kx_ * math.sin(bph_)
        breath = bdep * math.sin(bph_); sway = math.sin(t * 1.3 + self.ph * 2)
        self._sway0 = True
        from . import locomotion as _LOC  # 7. 12. (audit P4): one source of root motion - same code as before, now shared with chains, camera, foley
        L_ = _LOC.at(self, t, A, st["emotion"]); x, walking, wx0, mv_dir, t0 = L_["x"], L_["walking"], L_["wx0"], L_["mv_dir"], L_["t0"]
        if A is not None and A["face"] is not None and not A["walking"]: face = A["face"]
        adult = L_["adult"]; spd = L_["spd"]; G_ = L_["G"]
        if walking:
            ph = (t - t0) * 11
            if adult and (self.walk or self.enter or self.exit or A is not None or self.moves): ph = abs(x - wx0) * math.pi / (2 * 46 * 1.7 * self.s * (G_["stride"] if G_ else 1.0))  # feet don't slide
            legs = walk_legs(ph); bob = 7 * abs(math.sin(ph)); tilt = 3 * math.sin(ph); sway = math.sin(ph) * .8
            if G_: legs = tuple((a_, b_ * G_["stride"], c_ * (.75 + .25 * G_["stride"])) for (a_, b_, c_) in legs); bob *= G_["bob"]; tilt *= G_["swing"]
            if G_ and G_["carry"] > .45: self._exert = t
            if adult:  # 28. 11.: the stride opens over the first step and closes over the last (no snap into / out of a stride)
                wx1_ = A.get("wx1") if A is not None else None; d0_ = abs(x - wx0) / (70 * self.s)
                wx1w_ = wx1_ if wx1_ is not None else (self.walk[1] if self.walk else (self.x if self.enter and not self.exit else None))
                ww_ = min(1.0, d0_, abs(wx1w_ - x) / (70 * self.s) if wx1w_ is not None else 1.0); walkw_ = ww_ * ww_ * (3 - 2 * ww_)  # 7. 12. (P1): how far into a walk (0 at its first and last foot), for the arm rest pose in views.py
                d1_ = abs(wx1_ - x) / (70 * self.s) if wx1_ is not None else 9.0
                amp = min(1.0, .25 + .75 * min(1.0, d0_), d1_); amp = amp * amp * (3 - 2 * amp)
                e1_ = min(1.0, d1_); self._lean_w = e1_ * e1_ * (3 - 2 * e1_) * min(1.0, .65 + .35 * min(1.0, d0_))  # 29. 11.: the trunk leans INTO the first step (it used to stay upright while the leg already reached out - read as leaning back)
                legs = tuple((a_, b_ * amp, c_ * amp) for (a_, b_, c_) in legs); bob *= amp; tilt *= amp; sway *= amp
            face = .7 if (self.walk and self.walk[1] > self.walk[0]) or self.enter == "left" or (self.exit == "right" and K(t, t1 - 1.1, 1) > 0) else -.7
            if self.moves and not (self.walk or self.enter or self.exit): face = .7 if self.moves[-1][1] > self.x else -.7
            if mv_dir is not None: face = .7 * mv_dir  # 6. 12.: face the way the body travels (an adult exit longer than 1.1 s used to walk backwards)
            if A is not None and A["face"] is not None: face = A["face"]
            if adult and not (A is not None and A.get("dwalk")): face = 1.0 if face > 0 else -1.0  # (7. 12. night: not into depth - back / front keep their face)
        self._walk_prof = walking and adult
        if A is not None and not walking and A.get("w_t1") is not None and 0 <= t - A["w_t1"] < .45 and os.environ.get("RM_SETTLE_OLD") != "1":  # 29. 11.: the idle sway / bob fade in after a walk (they used to switch on in one frame)
            k_ = (t - A["w_t1"]) / .45; k_ = k_ * k_ * (3 - 2 * k_); bob *= k_; tilt *= k_
        so = 0.0; st_i = (self.sh.info or {}).get("stairs")  # 28. 11.: stairs in a side-on set (x0, x1, rise per px, step width)
        if st_i and not self.d.get("sit") and self.d.get("stairs", True) is not False:
            sx0, sx1, kk_ = st_i[0], st_i[1], st_i[2]; SW_ = st_i[3] if len(st_i) > 3 else 60.0; SH_ = SW_ * kk_; nmax = (sx1 - sx0) / SW_
            d_ = 1 if face >= 0 else -1; wk_ = float(self.look.get('width', 1.24 if adult else 1.0)); LK_ = 1.4
            def lvl(xw, swing):  # step level under a foot (0 = floor); a swinging foot eases up to the next step near the edge
                f_ = (xw - sx0) / SW_
                if f_ < 0: return 0.0
                i0 = math.floor(f_); fr = f_ - i0; L0 = min(nmax, i0 + 1.0)
                if swing: e_ = min(1.0, max(0.0, (fr - .7) / .3)); L0 = min(nmax, L0 + e_ * e_ * (3 - 2 * e_))
                return L0
            if walking and legs:
                legs = tuple((a_, b_ * .7, c_ * .6) for (a_, b_, c_) in legs)
                fx_w = [x + self.s * wk_ * d_ * (b_ * LK_ + 4) for (a_, b_, c_) in legs]
                lv = [lvl(fx_w[i_], legs[i_][2] > .3) for i_ in range(2)]; base = min(lv)
                if os.environ.get("RM_STAIRS_OLD") != "1":  # 29. 11.: the body rises along the stairs continuously (it used to jump a whole step in one frame when the lower foot changed)
                    ramp_ = min(float(nmax), max(0.0, (x - sx0) / SW_ - .25)); wt0_ = (A or {}).get("w_t0")
                    k_ = 1.0 if wt0_ is None else min(1.0, max(0.0, (t - wt0_) / .45)); k_ = k_ * k_ * (3 - 2 * k_)
                    base = lvl(x, False) * (1 - k_) + ramp_ * k_ if x > sx0 else ramp_ * k_; lv = [max(v_, base - .35) for v_ in lv]  # from the step she stood on into a smooth ramp
                so = SH_ * base; self._exert = t
                legs = tuple((a_, b_, c_ + SH_ * (lv[i_] - base) / (LK_ * self.s)) for i_, (a_, b_, c_) in enumerate(legs))
            elif x > sx0:
                so = SH_ * lvl(x, False)
                wt1_ = (A or {}).get("w_t1")
                if wt1_ is not None and 0 <= t - wt1_ < .45 and os.environ.get("RM_STAIRS_OLD") != "1":  # 29. 11.: after a walk the body settles from the ramp onto the step (no jump)
                    k_ = (t - wt1_) / .45; k_ = k_ * k_ * (3 - 2 * k_); ramp_ = min(float(nmax), max(0.0, (x - sx0) / SW_ - .25)); so = SH_ * (ramp_ + (lvl(x, False) - ramp_) * k_)
        m = self.mouth_at(t)
        if m: mouth = {'open': 'open', 'mid': 'mid', 'closed': mouth if mouth in ('smile', 'smirk', 'flat', 'soft') else 'flat'}[m]; bob += self._talk_bob(t)  # 29. 11.: was +3 px in the frame the mouth opened (a jolt on every syllable, read as trembling in closeups)
        if m and AD_:  # 28. 11.: mouth shapes by sound: round for o / u / w, closed for m / b / p, narrow for f / v / s
            ch_ = self.sh.letter_at(t)
            if ch_ in ("o", "u", "w") and m != "closed": mouth = "o"
            elif ch_ in ("m", "b", "p"): mouth = "flat"
            elif ch_ in ("f", "v", "s", "z", "t", "d") and m == "open": mouth = "mid"
        if m and self.sh.char_light(): brow += .3 * max(0, math.sin(t * 2.3 + self.ph)) ** 2  # brows lift now and then while talking
        if P is None and eyes != 'closed' and blink_irr(t, self.ph): eyes = 'closed'
        if AD_ and eyes != 'closed' and tb > self.sh.t0 and (st["emotion"] != prev["emotion"] or st["pose"] != prev["pose"]) and .04 <= t - tb <= .18: eyes = 'closed'  # 28. 11.: a blink on every change of thought
        life = self.sh.char_light() and self.look.get('body', 'v4') != 'classic' and self.d.get("life", True) is not False and not (P and P["still"])
        pupil_x = turn_eyes
        if life and not walking and AD_:  # 28. 11.: shoulders breathe, eyes rest on the other person, a hand drifts now and then
            su += 1.6 * math.sin(bph_)
            oth = [a for a in self.sh.actors if a is not self]
            if oth and st.get("view", "front") == "front" and not turn_eyes:
                if os.environ.get("RM_GAZE_OLD") == "1": dxo = min(oth, key=lambda a: abs(a.cur_x - x)).cur_x - x
                else: dxo = min((a.root_x(t_raw_) for a in oth), key=lambda ox: abs(ox - x)) - x  # 7. 12. (audit P1 step 5): where the other figure IS at t (cur_x was its last drawn frame - another frame, or its start x when drawn alone)
                pupil_x += .45 * (1 if dxo > 0 else -1)
                tilt += 1.2 * (1 if dxo > 0 else -1)  # 29. 11.: the head tips a little toward the person it looks at
            if st["pose"] == "idle" and not self.d.get("sit"):
                uf = ((t + self.ph * 5) % 11.0) / 11.0
                kf_ = .22 * math.sin(math.pi * min(1.0, (uf - .8) / .2)) ** 2 if uf > .8 else 0.0  # (29. 11.: sin^2 - the drift starts and ends softly)
                if self.acts:  # no drift during an action, and only a fresh drift after it (never one already half-way)
                    busy = [g for g in self.acts if g["t0"] - .5 <= t <= g["t1"] + 11.0 * .25]
                    if busy: kf_ = 0.0
                if kf_ > .001 and os.environ.get("RM_DRIFTBLEND_OLD") != "1":  # 10. 12. (audit 4a, jumps): the drift replaced arm 0
                    # while it was still coming down from a raised pose (stressed -> idle: the hand dropped from the face to the hip in one
                    # frame, 9.8 %), and a pose beat inside a drift started its move from 'down', not from the drifted hand (2.8 %).
                    # A drift runs only when no pose change touches its 2.2 s window
                    ts_ = t - (uf - .8) * 11.0
                    if isinstance(arms[0], tuple) or any("pose" in b_ and ts_ - 1.5 <= b_["t"] <= ts_ + 2.3 for b_ in self.beats): kf_ = 0.0
                if kf_ > .001:  # 29. 11.: a plain eased blend (the pose-change curve with its overshoot made this small drift start with a jerk)
                    from .kit import ARM as _ARMd; _Td = dict(_ARMd, **ARM_V3); dn_, bl_ = _Td["down"], _Td["belly"]; nm_ = "_drift%d" % (id(self) % 100000)
                    _ARMd[nm_] = ((lerp(dn_[0][0], bl_[0][0], kf_), lerp(dn_[0][1], bl_[0][1], kf_)), (lerp(dn_[1][0], bl_[1][0], kf_), lerp(dn_[1][1], bl_[1][1], kf_)), True)
                    arms = (nm_, arms[1])  # always the hand without the anti-twinning offset (no jump when the drift starts)
        if life and not walking:  # body v4: small life between poses
            lf_ = 1.0  # 28. 11.: idle life fades in after an action and out before the next one (no snap at the boundaries)
            for g_ in (self.acts or ()):
                if g_["t1"] <= t: lf_ = min(lf_, _MOT.smooth((t - g_["t1"] - (.5 if g_["do"] == "walk" and os.environ.get("RM_TURN_OLD") != "1" else 0.0)) / .9))  # 1. 12. (selftest): after a walk the body first turns back to the room (0.5 s) - the weight shift starts after it (the hips jumped 9 px at the end of the turn)
                elif g_["t0"] > t: lf_ = min(lf_, _MOT.smooth((g_["t0"] - t) / .6))
                else: lf_ = 0.0
            if P: lf_ *= P["life"]
            self._stance = min(1.0, lf_) if not (self.walk or self.enter or self.exit) else 0.0
            self._side = self._stance * math.tanh(1.9 * math.sin(2 * math.pi * t / 17.0 + self.ph * 3)) if not any(('view' in b_ or 'face' in b_) for b_ in (self.d.get('beats') or [])) else 0.0  # the weight changes legs every ~8 s, over about a second
            self._idle_lean = 1.4 * lf_ * math.sin(t * .55 + self.ph)  # slow weight shift from the hips (feet stay planted - no sliding)
            tilt += 1.6 * lf_ * math.sin(t * .37 + self.ph * 1.7)  # lazy head tilt
            seg = math.floor((t + self.ph) / 3.3); us = (t + self.ph) / 3.3 - seg; hsh = (seg * 7919 + int(self.ph * 100)) % 5
            if P and P["gaze_x"] is not None: pupil_x = turn_eyes + P["gaze_x"]
            if hsh in (1, 3) and us < .24 and not ex.get('pupil') and (P is None or (P["glance"] > 0 and P["gaze_x"] is None)): pupil_x = (1 if hsh == 1 else -1) * .9 * (min(1.0, us * 3.3 / .07, (.24 - us) * 3.3 / .07) if AD_ else math.sin(math.pi * min(1, us / .24)))  # glance away and back (28. 11.: adults - a dart of 2 frames, a hold, a dart back)
            if AD_ and hsh in (1, 3) and (us < .035 or .2 < us < .24) and (P is None or (P["glance"] > 0 and P["gaze_x"] is None)): eyes = 'closed'  # 28. 11.: the eyes blink as they dart away and back
            for (ta_, tb_) in self.talk if m else ():  # talking: one hand opens into a gesture per phrase
                if ta_ - .02 <= t <= tb_ and st["pose"] == "idle" and tb_ - ta_ > .9:
                    gd_ = .6 if self.look.get('char') and os.environ.get('RM_GESTSPEED_OLD') != '1' else .4  # 9. 12.: a real-length arm (charfmt) needs longer to rise
                    kg = ease(min(K(t, ta_, gd_), K(tb_, t, gd_) if t < tb_ else 0)); i_ = [sp[0] for sp in self.talk].index(ta_)
                    if kg > 0: arms = (arms[0], ("down", "present", kg)) if i_ % 2 == 0 else (("down", "present", kg), arms[1])
                    break
            if m is not None and st["pose"] != "idle" and prev["pose"] == "idle" and tb > self.sh.t0 and t - tb < 1.2 and os.environ.get("RM_HANDS_OLD") != "1":
                # 29. 11.: a phrase gesture that was up when the new pose began - the arm moves on from where it is (it used to drop in one frame)
                for (ta_, tb_) in self.talk:
                    if ta_ - .02 <= tb <= tb_ and tb_ - ta_ > .9:
                        gd_ = .6 if self.look.get('char') and os.environ.get('RM_GESTSPEED_OLD') != '1' else .4
                        kg0 = ease(min(K(tb, ta_, gd_), K(tb_, tb, gd_) if tb < tb_ else 0)); j_ = 1 if [sp[0] for sp in self.talk].index(ta_) % 2 == 0 else 0
                        if kg0 > .02:
                            a_ = arms[j_]; tgt = a_[1] if isinstance(a_, tuple) else a_; kk_ = a_[2] if isinstance(a_, tuple) else 1.0
                            if tgt == "present": arms = tuple(("down", "present", kg0 + (1 - kg0) * kk_) if q == j_ else arms[q] for q in range(2))
                            elif kk_ < 1: arms = tuple(("present" if kg0 > .5 else "down", tgt, kk_) if q == j_ else arms[q] for q in range(2))  # another pose: start from the raised arm
                        break
            if st["pose"] in ("cup", "table", "hands_folded", "pat", "hand_out", "lap") and not self.d.get("sit"): arms = ("down", "down")  # 28. 11.: table poses only while seated (standing up leaves the mug on the table)
            if st["pose"] == "cup" and self.d.get("sit"):  # 28. 11.: now and then a sip (the mug travels with the hand)
                u = ((t + self.ph * 3) % 6.5) / 6.5
                ks = math.sin(math.pi * min(1.0, (u - .55) / .4)) if u > .55 else 0.0
                if self.acts and os.environ.get("RM_SIPPUT_OLD") != "1":  # 7. 12. (selftest mug: the hand snapped 120 px from mid-sip to the table): a sip under way is lowered over the 0.6 s before the mug goes down
                    gp_ = next((g.get("put", g["t0"]) for g in self.acts if g["do"] == "stand" and g.get("put", g["t0"]) >= t), None)
                    if gp_ is not None: w_ = min(1.0, max(0.0, (gp_ - t) / .6)); ks *= w_ * w_ * (3 - 2 * w_)
                if ks > .01: arms = (arms[0], ("cup", "sip", ks))
            if os.environ.get("RM_MUG_OLD") == "1": self._mug_at = None
            if A is not None and st["pose"] == "cup":  # 28. 11.: standing up from the cup pose - the mug goes down onto the table first
                gst = next((g for g in self.acts if g["do"] == "stand" and t >= g.get("put", g["t0"])), None)
                if gst is not None:
                    kp = ease(min(1.0, (t - gst.get("put", gst["t0"])) / .45))
                    kp2 = ease(min(1.0, max(0.0, (t - gst.get("put", gst["t0"]) - .47) / .5)))  # 29. 11.: then both hands come back to the lap before she rises (they used to snap there in one frame)
                    arms = ("table", ("cup", "table", kp)) if kp < 1 else (("table", "thigh", kp2), ("table", "thigh", kp2)) if kp2 < 1 else ("down", "down")
                    if kp >= 1 and os.environ.get("RM_MUG_OLD") == "1":  # the mug stays where the hand put it (the seated hand position at the table; 7. 12.: now _mug_at_t)
                        sd_ = self.floor - self.sh.seat(); ys_ = self.floor - sd_ + (hip_h(self.look) - (rig_geo(self.look)[2] if is_v2(self.look) else 0) - 8) * self.s
                        dd0 = 1 if gst["face"] >= 0 else -1
                        self._mug_at = hand_world(self.look, "table" if dd0 < 0 else "table", dd0, gst["x"], ys_, self.s, sitting=True)[0]
            if st["pose"] == "pat":  # 28. 11.: a hand across the table pats the other person's hand twice after the beat
                dt = t - (tb if tb > t0 else t0)
                if dt < 2.4: arms = (arms[0], ("reach_table", "reach_table_low", .5 - .5 * math.cos(2 * math.pi * min(dt, 2.2) / 1.1)))
            if tb > t0 and t - tb < 1.6:  # hair settles after every beat (follow-through)
                sway += 2.4 * math.exp(-(t - tb) * 3.2) * math.sin((t - tb) * 9)
        sit = self.d.get("sit"); sitd = None; sit_tr = 0.0
        if sit and not walking:
            seat = self.sh.seat(); sitd = (self.floor - seat) if isinstance(sit, (bool, str)) else float(sit); bob *= .5
            sd_at, su_at = self.d.get("sit_down"), self.d.get("stand_up")  # 28. 11.: sit down / stand up at a cue word (profile)
            act_p = A["sit_p"] if A is not None else None
            if sd_at is not None or su_at is not None or (act_p is not None and act_p < 1):
                p_ = act_p if act_p is not None else K(t, self.sh.cue(sd_at), .95) if sd_at is not None else 1 - K(t, self.sh.cue(su_at), .85)
                if p_ < 1:
                    from .motion import sit_phases, stand_phases, SIT_MAX_LEAN
                    full_ = sitd; sitd = None; lean_k = 0.0; hip_k, lean_k = sit_phases(p_) if not (A is not None and A.get("stand_u") is not None) else stand_phases(A["stand_u"]); sit_tr = hip_k; x_seat0 = x; bob *= (2.0 - hip_k)  # (breathing bob halves only as the hips land - no step at the start) 28. 11.: research-based phases (lean first, hips after, settle upright)
                    Dd = max(0.0, (self.floor - full_) - (self.y - hip_h(self.look) * self.s)) * sit_tr; dd = 1 if face >= 0 else -1  # hips: standing height -> seat
                    if p_ > 0:
                        legs = ((-8, 26 * sit_tr, Dd / (1.4 * self.s)), (8, 30 * sit_tr, Dd / (1.4 * self.s)))
                        self._lean = SIT_MAX_LEAN * lean_k  # lean forward from the hips: peaks early, upright again when seated
                        x -= dd * 26 * self.s * math.sin(math.pi * sit_tr)  # hips reach back toward the seat
                        self._sit_dy = Dd
                        wb_ = min(1.0, max(0.0, (p_ - .45) / .55)); wb_ = wb_ * wb_ * (3 - 2 * wb_); self._sitb = (wb_, full_ / self.s, sit_tr)  # legs morph into the seated shape
                        from .kit import ARM as _ARM  # hands: hanging -> resting on the thighs, with a reach for balance on the way
                        ar_ = .55 * math.sin(math.pi * sit_tr)
                        def L2(a, b, k): return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
                        _T = dict(_ARM, **ARM_V3); e0 = L2(_T['down'][0], _T.get('thigh', _T['down'])[0], wb_); h0 = L2(_T['down'][1], _T.get('thigh', _T['down'])[1], wb_)  # 28. 11.: same table as the drawing (no hand jump at the end)
                        _ARM['_sit_tr'] = (L2(e0, _T['reach_low'][0], ar_), L2(h0, _T['reach_low'][1], ar_), True)
                        arms = ('_sit_tr', '_sit_tr')
                        from .kit import HIP2 as _HIP2
                        _th = (self.y - so + self._sit_dy) + self.s * (_HIP2 - rig_geo(self.look)[2] - 10)  # hip of this drawing (where the morph puts it)
                        _sh = self.floor - full_ - 18 * self.s  # hip of the seated drawing
                        self._sit_dy += (_sh - _th) * wb_  # 28. 11.: land exactly on the seated drawing (computed, not guessed)
                        _ex = (_sh - _th) * wb_; legs = tuple((a0, b0, (Dd + _ex) / (1.4 * self.s)) for (a0, b0, _c0) in legs)  # feet stay planted while the hips land
        if AD_ and tb > t0 and prev["pose"] != st["pose"]: su += 3.5 * math.sin(math.pi * K(t, tb - .06, .34))  # 28. 11.: the shoulder leads a gesture (shoulder -> elbow -> hand)
        if st["pose"] in ("facepalm",): eyes = 'closed'
        sq = .06 * math.sin(K(t, t0, .26) * math.pi) + (.06 * math.sin(K(t, tb, .26) * math.pi) if tb > t0 else 0)
        if tb > t0 and prev["pose"] != st["pose"] and self.sh.char_light(): bob -= 5 * math.sin(math.pi * K(t, tb - .02, .16))  # small dip before the move
        if tb > t0 and st["emotion"] != prev["emotion"] and self.sh.char_light() and P is None:
            u_ = K(t, tb, .5)
            if st["emotion"] in ("shocked", "excited", "nervous", "embarrassed"):  # cartoon take: stretch up, then settle with a squash
                sq = -.13 * math.sin(2 * math.pi * u_) * (1 - u_); bob += 14 * math.sin(math.pi * min(1, u_ * 2)) * (1 - u_)
            elif st["emotion"] in ("sad", "tired", "sleepy", "relieved"):  # deflate: a slow soft sink
                sq = .05 * math.sin(math.pi * u_)
        if AD_: sq *= .12  # 29. 11.: no cartoon squash on a beat for the adult rig (the whole seated body dipped ~25 px in 3 frames)
        if P and P.get("curve") and sitd is None and st.get("view", "front") == "front" and not walking:  # front view: grief shortens the figure a touch, pride lifts it
            sq += .0022 * P["curve"]; hd += .7 * P["curve"]
        sweat = (t - t0) * 1.1 if ex.get('sweat') else -1
        sparkle = (t - tb) / .3 if ex.get('sparkle') and t - tb < 1.2 else 0
        xs_, ys_, ks_ = x, 0.0, 1.0  # 12. 12.: a clip figure's floor shadows go under the clip's feet (they stayed at its start x). RM_MOCAPSHADOW_OLD=1 = at x
        if self.d.get("mocap") and self.look.get("char") and os.environ.get("RM_MOCAP_OLD") != "1" and os.environ.get("RM_MOCAPSHADOW_OLD") != "1":
            try:
                from . import bvh as _BVs
                mcs_ = self.d["mocap"]; t0s_ = (self.sh.cue(mcs_["at"]) if mcs_.get("at") else self.sh.t0) - mc_lead(mcs_)
                dxs_, dys_, ks_ = _BVs.feet_offset(self.s, self.look, mcs_, t - t0s_, FPS, face=face, view=(A.get("view") if A is not None and A.get("view") else st.get("view", "front")), y=self.y - so)  # (view as set below for the figure)
                xs_, ys_ = x + dxs_, dys_
            except SystemExit: xs_, ys_, ks_ = x, 0.0, 1.0
        ss_ = self.s * ks_
        if self.sh.dark_ok and self.sh.kind != "art":  # (P12: an art shot uses only the soft contact shadow below, no big dark oval)
            gy_ = self.y - so + ys_
            tr_ = locals().get("full_") is not None and os.environ.get("RM_SITSHADOW_OLD") != "1"  # 7. 12. (selftest strips: the long shadow popped on in the last frame of standing up): it fades with the hips
            kl = self.sh.key_light(xs_, gy_ + head_cy(self.look) * ss_) if not ((self.d.get("sit") and not tr_) or self.d.get("in_bed")) else None
            if kl and self.sh.kind in ("wide", "walk", "dialogue") and not so:  # long soft shadow cast on the floor, away from the key light
                sa = dict(night=62, dusk=56, day=40).get(self.sh.time, 50); c.save(); c.translate(xs_, gy_); c.skew(-kl['dir'] * 1.1, 0)
                if tr_: sa = int(sa * (1.0 - sit_tr))
                c.drawOval(skia.Rect(-120 * ss_, -34 * ss_, 120 * ss_, 6 * ss_), fp((20, 12, 30), sa, blur=12)); c.restore()
            c.drawOval(skia.Rect(xs_ - 110 * ss_, gy_ - 22 * ss_, xs_ + 110 * ss_, gy_ + 22 * ss_), fp((0, 0, 0), 110 if not so else 70, blur=8))
        tr_c = locals().get("full_") is not None and locals().get("x_seat0") is not None and os.environ.get("RM_SITCHAIR_OLD") != "1"  # 9. 12. (proof clip
        # finding 3): the chair was drawn only once seated, so he sat down on air and the chair popped in ~2 s later; it stands there from the first frame of sitting down
        sd_c, xc_ = (sitd, x) if sitd is not None else ((full_, x_seat0) if tr_c else (None, x))
        sg_ = next((g for g in (self.acts or ()) if g["do"] == "sit"), None) if os.environ.get("RM_SITCHAIR_OLD") != "1" else None
        if sg_ is not None and not self.d.get("sit"):  # the chair he will sit on stands there for the whole shot
            sd_c, xc_ = self.floor - self.sh.seat(), sg_["x"]
        cf_ = sg_["face"] if sg_ is not None else face
        if sd_c is None and self.d0.get("sit") and os.environ.get("RM_SITCHAIR_OLD") != "1" and os.environ.get("RM_SITCHAIR2_OLD") != "1":  # RM_SITCHAIR2_OLD=1 = only this part off  # 11. 12. (R01b finding 2): she started the shot seated - the chair she sat on stays where it was for the whole shot (it used to vanish in the frame the stand act ended and the walk began, because sd_c was only set while seated or mid stand-up); the chair keeps the direction it had while she sat, the walk must not mirror it
            sd_c, xc_ = self.floor - self.sh.seat(), self.x; cf_ = self.face
        if sd_c is not None and not self.d.get("in_bed") and self.sh.kind in ("wide", "dialogue"):  # 27. 11.: never sit on air
            from .sets import SEAT_SPANS
            want = self.d.get("chair")
            if want is None: want = not any(a_ <= xc_ <= b_ for (a_, b_) in SEAT_SPANS.get(self.sh.setname, []))
            if want:
                from .look import chair as _chair
                c.save(); c.translate(xc_, self.floor); c.scale(self.s * 1.15, self.s * 1.15); c.translate(-xc_, -self.floor)
                _chair(c, xc_, self.floor, self.d.get("chair_col", '#8A5A36'), self.floor - sd_c / (self.s * 1.15), 1 if cf_ >= 0 else -1); c.restore()
        fk_ = 1.0 if locals().get("full_") is None else (0.0 if os.environ.get("RM_SITSHADOW_OLD") == "1" else 1.0 - (locals().get("sit_tr", 0.0) or 0.0))  # 3. 12. (selftest chain: the shadow under her feet vanished in the first frame of sitting down): it fades as the hips take the weight
        if sitd is None and AD_ and (self.sh.dark_ok or self.sh.kind == "art") and not self.d.get("in_bed") and fk_ > .01 and self.sh.kind in ("wide", "art"):  # P12: rig figures on a plate stand on it too  # 28. 11.: a soft contact shadow under standing feet
            xf_ = locals().get("x_seat0", x) if locals().get("full_") is not None else xs_  # the feet stay planted while the hips reach back
            fy_ = self.y - so + ys_; c.drawOval(skia.Rect(xf_ - 70 * ss_, fy_ - 8 * ss_, xf_ + 70 * ss_, fy_ + 12 * ss_), fp((20, 10, 20), int(70 * fk_), blur=8))
            kk2 = self.sh.key_light(xf_, fy_ - 400 * ss_)
            if kk2:  # 28. 11.: a long soft cast shadow on the floor, thrown away from the main light
                ox = -kk2["dir"] * 150 * ss_; c.drawOval(skia.Rect(xf_ + ox - 150 * ss_, fy_ - 6 * ss_, xf_ + ox + 150 * ss_, fy_ + 16 * ss_), fp((40, 34, 60), int(42 * fk_), blur=14))
        sh_k = 1.0 if sitd is not None else ((locals().get("sit_tr", 0.0) or 0.0) ** 3 if locals().get("full_") is not None and AD_ else 0.0)
        if sh_k > .01 and (self.sh.dark_ok or self.sh.kind == "art") and not self.d.get("in_bed"):  # contact shadow where the hips press into the seat (fades in while sitting down)
            sy_ = self.floor - (sitd if sitd is not None else full_); c.drawOval(skia.Rect(x - 118 * self.s, sy_ - 14 * self.s, x + 118 * self.s, sy_ + 22 * self.s), fp((20, 10, 20), int(120 * sh_k), blur=10))
            for sx_ in ((-1, 1) if not AD_ else ()):  # (adult rig sits on hard wooden chairs: no cushion creases)  # the cushion dips under her: two soft creases running out from the hips
                cr = skia.Path(); cr.moveTo(x + sx_ * 70 * self.s, sy_ - 4 * self.s); cr.quadTo(x + sx_ * 130 * self.s, sy_ - 22 * self.s, x + sx_ * 190 * self.s, sy_ - 30 * self.s)
                c.drawPath(cr, ink(5 * self.s, (30, 14, 20), 70))
        y = (self.y - so + (self.__dict__.pop("_sit_dy", 0.0) if sit_tr > 0 else 0.0)) if sitd is None else self.floor - sitd + (hip_h(self.look) - (rig_geo(self.look)[2] if is_v2(self.look) else 0) - 8) * self.s  # 27. 11.: seated adults have no extra leg length (draw_char sets _LL 0)
        self.cur_x, self.cur_y = x, y; self.face_now = face
        bed = self.d.get("in_bed")
        if bed:
            y = 745 - (head_cy(self.look) + hd) * self.s; tilt += (8 if face < 0 else -8) * (3.4 if bed == "side" else 1)
            if bed == "side": y -= 10 * self.s  # lying on the side: head on the pillow, tilted toward the body
            c.save(); c.clipRect(skia.Rect(-2000, -2000, 4000, 900))
        view = st.get("view", "front"); turn = None
        if A is not None and A.get("view"): view = A["view"]
        if getattr(self, "_walk_prof", False) and not (A is not None and A.get("dwalk")): view = "profile"  # adult rig walks in true profile (not into depth)
        TD = .6 if AD_ else .28  # 28. 11.: adults turn in ~0.6 s through the 3/4 view
        tlay = None; self._hsq = 1.0  # 7. 12. (P1): the head squash of a turn used to stay on the figure after the turn
        tq_ = None
        if A is not None and A.get("turn"):
            v0_, f0_, v1_, f1_, k_ = A["turn"]; tlay, tlift = turn_layers(k_, v0_, f0_, v1_, f1_); tq_ = (v0_, f0_, v1_, f1_, k_)
        elif tb > t0 and prev.get("view", "front") != view and t - tb < TD:
            tlay, tlift = turn_layers((t - tb) / TD, prev.get("view", "front"), prev.get("face", face), view, st.get("face", face))
            tq_ = (prev.get("view", "front"), prev.get("face", face), view, st.get("face", face), (t - tb) / TD)
        self._cturn = None
        if tlay is not None and tq_ is not None and self.look.get("char") and os.environ.get("RM_CHARBODY_OFF") != "1":
            # 7. 12.: a charfmt figure turns as ONE drawing by angle (no front / profile layers): the approved fast turn
            # (charfmt.turn_at) stretched over the engine's turn time, then it ends in the target view
            from . import charfmt as _CF
            v0_, f0_, v1_, f1_, k_ = tq_
            a0_ = _CF.engine_pose(f0_, v0_)["head"]; a1_ = _CF.engine_pose(f1_, v1_)["head"]
            nf_ = (5 if abs(a1_ - a0_) <= 55 else 6 if abs(a1_ - a0_) <= 90 else 7) + 4
            self._cturn = _CF.turn_at(a0_, a1_, max(0.0, min(1.0, k_)) * nf_)
            view, face = v1_, f1_; tlay = None
        if tlay is not None:
            view, face, _sx, _al = max(tlay, key=lambda q: q[3])
            th_ = getattr(turn_layers, "th", None)
            if th_ is not None and min(abs(th_ - 60), abs(th_ - 120)) < 11: eyes = 'closed'  # people blink as the head swings past 3/4 (hides the drawing swap)
            if th_ is not None: self._hsq = 1 - .1 * math.exp(-(min(abs(th_ - 60), abs(th_ - 120)) / 12) ** 2)  # the head foreshortens through the swap
            if legs is None and sitd is None: legs = ((-24, 0, tlift[0]), (24, 0, tlift[1]))
        from . import views as _V
        if AD_ and self.__dict__.pop("_sway0", False):  # 28. 11.: hair on a spring - it drags behind when the body moves and overshoots when it stops
            sp_ = getattr(self, "_spr", None); dt_ = (t - sp_[0]) if sp_ else 0.0
            if os.environ.get("RM_SPRING_OLD") != "1": sp_ = (t, x, self._spring_at(t), 0.0)
            elif sp_ is None or not (0 < dt_ <= .07): sp_ = (t, x, 0.0, 0.0)
            else:
                vx_ = (x - sp_[1]) / dt_ / max(self.s, .01); tgt_ = max(-3.2, min(3.2, -vx_ / 130.0))
                acc_ = 90.0 * (tgt_ - sp_[2]) - 9.0 * sp_[3]; v2_ = sp_[3] + acc_ * dt_; sp_ = (t, x, sp_[2] + v2_ * dt_, v2_)
            self._spr = sp_; sway = sway * .5 + sp_[2]; _V._HEMX[0] = sp_[2] * 5.0 * (1 if True else 0)
        lean_ = self.__dict__.pop("_lean", 0.0) + (self.__dict__.pop("_idle_lean", 0.0) if AD_ else 0.0)
        if P: lean_ += P["lean"]; tilt += P["tilt"]
        if G_ and walking: lean_ += G_["lean"] * locals().get('amp', 1.0)
        if AD_ and A is not None:  # 29. 11.: the body rocks a touch past the stop after a walk and settles; knees soften just before the first step
            for g in self.acts:
                if g["do"] != "walk": continue
                dt_ = t - g["t1"]
                if 0 < dt_ < 1.3:
                    lean_ += 3.2 * math.exp(-dt_ * 3.6) * math.sin(dt_ * 7.5); bob += 2.0 * math.exp(-dt_ * 5) * math.sin(dt_ * 10)
                    from . import kit as _KA; _KA._ARMSW[0] = (1 if g["x1"] > g["x0"] else -1) * 9.0 * math.exp(-dt_ * 3.0) * math.sin(dt_ * 6.5)  # the hanging arms swing on past the stop and settle (overlap; computed, not simulated - the same in every render)
                ds_ = t - (g["t0"] + g.get("tw", 0.0))
                if -.3 < ds_ < .12: bob -= 4.0 * math.sin(math.pi * (ds_ + .3) / .42) ** 2
                if -.4 < ds_ <= 0 and not walking: lean_ += 8.0 * .65 * _MOT.smooth((ds_ + .4) / .4)  # the weight tips forward before the first step
        if walking and AD_: lean_ += (4.0 + 4.0 * max(0.0, 1 - abs(x - locals().get('wx0', x)) / (300 * self.s))) * self.__dict__.pop("_lean_w", locals().get('amp', 1.0))  # 28. 11.: a slight forward lean while walking, more on the first steps
        if A is not None and A["arms"] is not None: arms = tuple(A["arms"][i] if len(A["arms"]) > 1 else A["arms"][0] for i in range(2))
        elif A is not None and A.get("arm_in") is not None: arms = tuple(("down", a_, A["arm_in"]) if isinstance(a_, str) and a_ != "down" else a_ for a_ in arms)
        if A is not None:  # head follow-through: after a turn or a walk the head overshoots a touch and settles
            for g in self.acts:
                if g["do"] == "walk" and 0 < t - g["t1"] < 1.2: tilt += (1 if g["x1"] > g["x0"] else -1) * 4.0 * math.exp(-(t - g["t1"]) * 4) * math.sin((t - g["t1"]) * 9)
                if g["do"] == "walk" and g.get("tw") and 0 < t - (g["t0"] + g["tw"]) < 1.0: tilt += (1 if g["x1"] > g["x0"] else -1) * 3.0 * math.exp(-(t - g["t0"] - g["tw"]) * 4) * math.sin((t - g["t0"] - g["tw"]) * 9)
        if A is not None and A.get("gaze"):  # 28. 11.: look at what the hands are doing (head tips down / up toward it)
            gz = A["gaze"]; tilt += (1 if face >= 0 else -1) * 16 * gz; hd += 5 * max(0.0, gz)
        if A is not None and (A["crouch"] or A["lean"]) and sitd is None:  # 28. 11.: crouch (knees bend, hips drop) + lean from the hips
            Dc = A["crouch"] * 150 * self.s; y += Dc
            if A["crouch"]: legs = ((-8, 34 * A["crouch"], Dc / (1.4 * self.s)), (8, 4 * A["crouch"], Dc / (1.4 * self.s)))
            lean_ += A["lean"]
            if A["crouch"]: self._sitb = (0.0, 0.0, A["crouch"] * .8)  # the skirt / coat drapes over the bent thighs
        _V._LEAN[0] = lean_; _V._SITB[0] = self.__dict__.pop("_sitb", None); _V._WALKW[0] = walkw_ if walking else 0.0
        from . import kit as _KF
        _KF._HAND_DOWN[0] = {"sad": "limp", "tired": "limp", "sleepy": "limp", "angry": "fist", "nervous": "tense", "worried": "tense", "embarrassed": "tense", "shocked": "spread"}.get(st["emotion"]) if P else None
        wb_old_ = os.environ.get("RM_WRINGBLEND_OLD") == "1"
        if P and st["pose"] == "wring" and sitd is None and not walking and (wb_old_ or locals().get("k", 1.0) >= 1):  # the hands work against each other
            # 13. 12. (Hranice row 21: a 31 % outline jump): the rubbing starts only once the arms have arrived in "wring", and
            # fades in over 0.5 s - before, the blended arms were replaced at once by the rubbing pair
            rp_ = 1.0 if wb_old_ else min(1.0, max(0.0, (t - locals().get("tb_p", -99.0) - max((.42 if AD_ else .3) * locals().get("tk_", 1.0), locals().get("trv", 0.0) / POSE_TRAVEL_PX_S)) / .5))
            kw_r = rp_ * (.5 + .5 * math.sin(t * 5.2 + self.ph)); arms = (("wring", "wring2", kw_r), ("wring2", "wring", kw_r))
        _KF._FACE[0] = P["face"] if P else None; _V._CURVE[0] = (P["curve"] * (1 - (.75 if P["curve"] > 0 else 1.0) * (locals().get("amp", 1.0) if walking else 0.0)) if P and view == "profile" and not self.d.get("in_bed") else 0.0); _V._FOOTX[0] = P["footx"] if P else 0.0
        hw_ = ((A["hold"] if A is not None and A["hold"] else None) or self.d.get("holding"))
        _V._SWING[0], _V._SWING[1] = ((G_["swing"] * (1 - .85 * G_["carry"]), G_["swing"] * (1 + .25 * G_["carry"])) if G_ else (1.0, 1.0))
        _V._ARM_T[0] = t; _V._ARM_T[1] = id(self); _V._STANCE[0] = self.__dict__.pop("_stance", 0.0) if sitd is None else 0.0
        sd_ = self.__dict__.pop("_side", 0.0)
        if AD_ and sd_ and sitd is None and view == "front" and tlay is None and legs is None and not walking and not self.d.get("in_bed"):
            _V._SIDE[0] = sd_; x += 15.0 * sd_ * self.s * float(self.look.get('width', 1.24)); tilt -= 2.2 * sd_  # hips over the engaged leg; the head rights itself a little
        else: _V._SIDE[0] = 0.0
        _V._FOOT_DY[0] = ((self.y - so) - self.floor) / self.s - 6.0  # 28. 11.: seated foot point on the same line as a standing foot point (shoe sole on the floor)
        hold_b = ((A["hold"] if A is not None and A["hold"] else None) or self.d.get("holding"))
        if hold_b in ("coal_bucket", "suitcase") and AD_ and sitd is None:  # 28. 11.: a coal bucket hangs from the near hand (arm down, not at the chest)
            arms = ("down", "down")
        elif hold_b in ("moving_box", "box", "crate") and AD_ and sitd is None:  # 29. 11. (user: "she isn't carrying the box, it's stuck to her"): both arms forward under the box
            arms = ("hold", "hold"); self._boxcarry = hold_b
        elif hold_b in HANDHELD2 and AD_ and view != "profile" and not self.d.get("in_bed"):  # 29. 11. (user: "she doesn't hold the scarf, it floats in front of her"): both hands on it
            arms = ("hold2", "hold2"); self._handheld = hold_b  # 29. 11. v2: hands apart at chest height, holding the two ends
        elif hold_b and AD_ and view == "profile" and hold_b in ("west_letter", "door_note", "stasi_file"):  # paper held in both hands in front, read
            arms = ("read", "down") if face >= 0 else ("down", "read"); self._paper = hold_b
        if hold_b in SNACKS and AD_ and (sitd is None or (self.look.get("char") and os.environ.get("RM_CHARBODY_OFF") != "1")) and not walking:  # (7. 12.: a full-body charfmt figure holds it seated too)  # 30. 11. (ep. 3, user: the ice cream floated in front of her): a snack held up in the facing hand
            sf_ = face if os.environ.get("RM_SNACKHAND_OLD") == "1" else self._snack_face(t, face)  # 11. 12. (B5, Muse R01c): while
            # standing up the snack stays in the hand it had when the stand began. The facing hand flipped when the face turned
            # through 0 on the way up and the snack teleported ~105 px to the other hand in one frame. RM_SNACKHAND_OLD=1 = the
            # facing hand of every frame (and the rest of B5 off)
            ai_ = (0 if sf_ >= 0 else 1) if view == "profile" else (1 if sf_ >= 0 else 0)
            ho_ = ((A.get("hold_opts") if A is not None else None) or self.d.get("holding_opts") or {})
            sa_ = "snack_high" if ho_.get("high") else ("snack_chest" if self.look.get("char") and hold_b in ("carnations", "thermos61", "radio61", "cardboard_bit", "family_photo78") and os.environ.get("RM_CHARBODY_OFF") != "1" else "snack")  # 7. 12.: a charfmt figure holds flowers / a thermos / a radio at the chest  # 2. 12. (ep. 4): "holding_opts": {"high": true} lifts the thing above the head (Klara lifts the thermos so her mother can see it)
            if os.environ.get("RM_SNACKHAND_OLD") == "1": pass
            elif A is not None and A.get("stand_u") is not None:  # 11. 12. (B5): while standing up the snack stays in the low
                # transition hand - raised to the chest while the body leans forward it sticks out horizontally like a torch
                sa_ = arms[ai_]
            elif A is not None:  # 11. 12. (B5): once standing, the snack hand eases up to the raised pose over 0.5 s (no snap at the end of the stand)
                gst_ = next((g for g in (self.acts or ()) if g["do"] == "stand"), None)
                if gst_ is not None and 0 <= t - gst_["t1"] < .5:
                    from . import kit as _KHs
                    _e, _h, _s = _KHs.ARM["down"]; _KHs.ARM["_settle_down"] = (_e, _h, False)  # at the end of a stand '_sit_tr'
                    # IS 'down' (stand_phases(1.0) has hip 0, so the transition hand sits at the hanging hand), and 'down' - unlike
                    # '_sit_tr' - always exists, so a frame drawn on its own (stills, order checks) cannot crash on a missing entry
                    if sa_ in _KHs.ARM:  # a no-open-hand variant of the raised pose, so the hand neither appears nor vanishes
                        _e, _h, _s = _KHs.ARM[sa_]; _KHs.ARM[sa_ + "_nh"] = (_e, _h, False); sa_ = ("_settle_down", sa_ + "_nh", ease((t - gst_["t1"]) / .5))
                    else: sa_ = ("down", sa_, ease((t - gst_["t1"]) / .5))  # charfmt poses (snack_chest) live outside kit.ARM
            if isinstance(sa_, str) and os.environ.get("RM_SNACKWALK_OLD") != "1":
                # 11. 12. evening (W4.1, repro r_food 7.30 s): walking does not hold the snack up, so the raised hand dropped to the
                # side in the first walking frame (with the turn-on-the-spot's view change: outline 41 %). It now eases down over
                # the last 0.45 s of the turn on the spot and is down when the walk starts. RM_SNACKWALK_OLD=1 = the drop.
                for g_ in (self.acts or ()):
                    if g_["do"] == "walk" and g_.get("tw"):
                        ws_ = g_["t0"] + g_["tw"]; L_ = min(.45, g_["tw"])
                        if ws_ - L_ <= t < ws_: sa_ = (sa_, "down", ease((t - (ws_ - L_)) / L_))
            arms = tuple(sa_ if i_ == ai_ else a_ for i_, a_ in enumerate(arms)); self._snack = (hold_b, ai_)
        if hold_b in ("pole", "flag_stick") + tuple(SNACKS) and AD_ and sitd is None:  # 30. 11.: the drawn fist is the only hand on a stick / snack (no second open hand beside it)
            from . import kit as _KH
            def _nh(a_):
                if not isinstance(a_, str) or a_ in ("down", "hip", "pocket"): return a_
                if a_ in _KH.ARM and (os.environ.get("RM_SNACKHAND_OLD") != "1" or a_ + "_nh" not in _KH.ARM): e_, h_, _s = _KH.ARM[a_]; _KH.ARM[a_ + "_nh"] = (e_, h_, False)  # 11. 12. (B5): always refresh - '_sit_tr'
                # is rewritten every frame of a sit/stand transition, and the once-created copy went stale within the same transition
                return a_ + "_nh" if a_ + "_nh" in _KH.ARM else a_
            arms = tuple(_nh(a_) for a_ in arms)
        ca_ = self.__dict__.get("_carry_arms")  # 30. 11. (ep. 3): a child on the shoulders - the hands hold its shins (engine/carry.py)
        if ca_ is not None and sitd is None and view == "front": arms = ca_
        from . import chain as _CH  # 3. 12.: scarf end, headscarf ends, net bag on Verlet chains (engine/chain.py)
        _CH._CUR.clear(); self._chain_now = {}
        if AD_ and not _CH.OLD:
            need_ = [k_ for k_, on_ in (("scarf", self.look.get("scarf")), ("headscarf", self.look.get("hat") == "headscarf"), ("net_bag", hold_b == "net_bag")) if on_]
            if need_:
                chs_ = self.__dict__.setdefault("_chains", {})
                for k_ in need_:
                    if k_ not in chs_: chs_[k_] = _CH.Chain(k_, (lambda tt, kk=k_: self._chain_body(tt, kk)), self.sh.t0)
                    o_ = chs_[k_].at(t); self._chain_now[k_] = o_; _CH._CUR[k_] = _CH.offsets_px(o_, self.s)
                _CH._M[0] = c.getTotalMatrix()
        kw_ = dict(face=face, eyes=eyes, mouth=mouth, brow=brow, brow_tilt=btilt, arms=arms,
                   tilt=tilt + (-4 if P is None and st["emotion"] in ("smug", "sad", "tired", "sleepy") else 0), bob=bob, squash=sq, sweat=sweat,
                   light=1 if face < 0 else -1, rim='#FFE6B0' if self.sh.night else None, legs=legs, pupil=ex.get('pupil', 0) + pupil_x, sparkle=sparkle,
                   breath=breath, sway=sway, sit=sitd, head_drop=hd, shoulders_up=su, key=self.sh.key_light(x, y + head_cy(self.look) * self.s),
                   emotion=st["emotion"], sit_style=(self.d.get("sit_pose") or (sit if isinstance(sit, str) else None)) if sitd is not None else None,
                   **({"view": view} if view != "front" else {}))
        if getattr(self, "_cturn", None) is not None: kw_["char_turn"] = self._cturn
        if self.d.get("head_out"): kw_["head_out"] = float(self.d["head_out"])  # 13. 12.: a patrol looks out while it walks
        if self.look.get("char") and os.environ.get("RM_FRONTSIDE_OLD") != "1":  # 8. 12. 2026: the side the figure came to the front from (last act, else the last beat / base face)
            fs_ = A.get("fside") if A is not None else None
            if fs_ is None:
                fs_ = (1.0 if self.face > 0 else -1.0) if self.face else 1.0
                for b_ in self.beats:
                    if b_["t"] + TD > t: break  # the turn to the beat's face is over (a turn through the front keeps the old side)
                    if b_.get("face"): fs_ = 1.0 if b_["face"] > 0 else -1.0
            kw_["front_side"] = fs_
        if self.look.get("char") and sitd is None and locals().get("full_") is not None and locals().get("x_seat0") is not None and os.environ.get("RM_CHARBODY_OFF") != "1":
            from .motion import SIT_MAX_LEAN as _SML  # 7. 12.: a full-body charfmt figure sits down / stands up itself (engine/body.py sit_blend)
            kw_["char_sit"] = {"k": sit_tr, "lean": _SML * locals().get("lean_k", 0.0), "full": full_, "floor": self.floor, "x0": x_seat0}
        if self.look.get("char") and walking and adult and os.environ.get("RM_CHARBODY_OFF") != "1":  # 7. 12.: full-body charfmt legs: how far the body has walked (engine/body.py turns it into a real gait)
            wq_ = locals().get("wx1w_"); kw_["char_walk"] = {"d": abs(x - wx0), "d1": abs(wq_ - x) if wq_ is not None else 1e9, "G": G_}
        if self.look.get("char") and tb > self.sh.t0 and (prev["face"] != st["face"] or prev.get("view") != st.get("view")) and not walking:  # 7. 12.: charfmt figures turn by the approved rule (engine/charfmt.turn_at)
            from . import charfmt as _CF
            a0_ = _CF.engine_pose(prev["face"], prev.get("view", "front"))["head"]; a1_ = _CF.engine_pose(st["face"], st.get("view", "front"))["head"]
            if a0_ != a1_: kw_["char_turn"] = _CF.turn_at(a0_, a1_, (t - tb) * (30.0 if os.environ.get("RM_FPS24FIX_OLD") != "1" else FPS))  # 9. 12.: turn_at counts 30 fps frames (same duration at 24 fps)
            ct_ = kw_.get("char_turn")
            if ct_ is not None and A is not None and view == "profile" and os.environ.get("RM_BEATWALK_OLD") != "1":
                # 11. 12. evening (W4.1, repro r_food 7.30 s): a beat turn's end angle (front 3/4, -58) held the body after a stand
                # that put her in profile, and the walk dropped it for the profile (-90) in one frame (outline 41 %). During the turn
                # on the spot before the walk the body now turns from the beat's end angle to the profile. RM_BEATWALK_OLD=1 = the snap.
                gw_ = next((g_ for g_ in (self.acts or ()) if g_["do"] == "walk" and g_.get("tw") and g_["t0"] <= t < g_["t0"] + g_["tw"]), None)
                a2_ = _CF.engine_pose(face, view)["head"]
                if gw_ is not None and a2_ != ct_["to"]: kw_["char_turn"] = _CF.turn_at(ct_["to"], a2_, (t - gw_["t0"]) * (30.0 if os.environ.get("RM_FPS24FIX_OLD") != "1" else FPS))
        if A is not None and A.get("mb") and A["mb"]["th"] > 0:  # the mailbox door, hinged at the bottom, behind the figure
            x0_, y0_ = A["mb"]["cell"]; th = math.radians(A["mb"]["th"]); hinge = y0_ + 110; ty = hinge - 110 * math.cos(th); grow = 6 * math.sin(th)
            c.drawRect(skia.Rect(x0_ + 5, y0_ + 5, x0_ + 95, y0_ + 105), fp('#1E1A16'))
            dp_ = skia.Path(); dp_.moveTo(x0_, hinge); dp_.lineTo(x0_ + 100, hinge); dp_.lineTo(x0_ + 100 + grow, ty); dp_.lineTo(x0_ - grow, ty); dp_.close()
            shape(c, dp_, '#9A7A56' if math.cos(th) > 0 else '#7A5A3A', 4)
            if math.cos(th) < -.2: c.drawRect(skia.Rect(x0_ + 26, min(ty, hinge) + 14, x0_ + 74, min(ty, hinge) + 24), fp('#E8E0C4'))
        xf_ = self.__dict__.pop("_xfade", None)
        hs_ = ((A["hold"] if A is not None and A.get("hold") else None) or self.d.get("holding"))
        if hs_ == "rifle_sling" and AD_ and not self.d.get("in_bed") and os.environ.get("RM_SLING_OLD") != "1":
            # 12. 12. (his note 19:48, Muse ref hranice-hlidka/01-04): the rifle slung on the near shoulder, drawn behind the body:
            # muzzle up past the shoulder, butt behind the hip; in profile it leans back along the back, from the front it stands
            # by the shoulder. 1.1 m against the figure's height (1.75 m)
            from .curtain_border53 import rifle98 as _R98
            hp_ = fig_px(dict(self.look, rig="adult")) * self.s; L_ = hp_ * 1.1 / 1.75
            dd_ = 1 if face >= 0 else -1; pf_ = min(1.0, abs(face) / .8) if view != "back" else min(1.0, abs(face) / .8)
            ang_ = -90.0 + dd_ * (-28.0 * pf_)  # muzzle up, leaning back (away from the facing side) as the body turns to profile
            cx_ = x + (-dd_ * .07 * hp_ * pf_) + (1 - pf_) * .16 * hp_ * dd_; cy_ = y - .62 * hp_ + bob
            c.save(); c.translate(cx_, cy_); c.rotate(ang_); _R98(c, L_); c.restore()
        dg_ = self.d.get("dog")
        if dg_ and AD_ and os.environ.get("RM_PATROLDOG_OLD") != "1":
            # 13. 12. (his note 12. 12. 19:48 "chybí ... pes"; Muse ref hranice-hlidka/08): a German shepherd at the handler's
            # side on a short leash, walking with him; dog={"at": "<cue>"} = on that word he slips the leash and runs ahead out of
            # the frame (row 67 "a dog runs out on a signal"). 0.62 m at the shoulder against the figure's 1.75 m
            from .curtain_berlin2 import stray_dog as _DOG
            hp_ = fig_px(dict(self.look, rig="adult")) * self.s; ppm_ = hp_ / 1.75; dd_ = 1 if face >= 0 else -1
            dsc_ = ppm_ * .62 / 130.0; dx_ = x + dd_ * .42 * hp_; ph_ = ((t * 1.9 + self.ph) % 1.0) if walking else .25
            ta_ = self.sh.cue(dg_.get("at"), 0.0) if isinstance(dg_, dict) and dg_.get("at") else None
            free_ = ta_ is not None and t >= ta_
            if free_: dx_ += dd_ * 6.5 * ppm_ * (t - ta_) * min(1.0, (t - ta_) / .4); ph_ = ((t - ta_) * 3.2) % 1.0
            _DOG(c, dx_, y + 6, dsc_, ph_, dd_, col='#8A6234')
            if not free_:  # the leash: from his hand at the hip to the collar
                hx_, hy_ = x + dd_ * .14 * hp_, y - .47 * hp_ + bob; cx2_, cy2_ = dx_ + dd_ * 100 * dsc_, y + 6 - 140 * dsc_
                lp_ = skia.Path(); lp_.moveTo(hx_, hy_); lp_.quadTo((hx_ + cx2_) / 2, max(hy_, cy2_) + .05 * hp_, cx2_, cy2_)
                c.drawPath(lp_, skia.Paint(Color=skia.Color(58, 36, 20), StrokeWidth=max(1.5, .012 * hp_), Style=skia.Paint.kStroke_Style, AntiAlias=True))
        if tlay is not None:  # 28. 11.: a turn - one or two drawings (cross-dissolve), each at the width of the turning body
            dom = max(range(len(tlay)), key=lambda i: tlay[i][3]); chin = y + (head_cy(self.look) + 96) * self.s
            order_ = list(enumerate(tlay))
            if len(tlay) == 2 and os.environ.get("RM_TURN_OLD") != "1":  # 1. 12. (selftest strips: the dissolve showed a see-through ghost of both bodies,
                # front and profile at once, for ~5 frames): a clean switch of drawings like Moho switch layers / a hand-drawn turnaround - the
                # outgoing drawing stays solid up to the swap angle, then the incoming one, solid. Widths already match there and the eyes blink.
                ao_, ai_ = tlay[0][3], tlay[1][3]  # turn_layers: [outgoing, incoming]
                k_x = ai_ / 2.0 if ao_ >= 1.0 else 1.0 - ao_ / 2.0  # 0 = all outgoing .. 1 = all incoming
                pick_ = 1 if k_x >= .5 else 0; dom = pick_
                order_ = [(pick_, tlay[pick_][:3] + (1.0,))]
            for li, (v_, f_, sx_, al_) in order_:
                if al_ <= .01: continue
                kv = dict(kw_, face=f_, light=1 if f_ < 0 else -1); kv.pop("view", None)
                if v_ != "front": kv["view"] = v_
                if v_ == "profile" and kv.get("legs") is not None: kv["legs"] = tuple((a_, b_, c_) for (a_, b_, c_) in kv["legs"])
                c.save()
                th2_ = getattr(turn_layers, "th", None); swap_ = th2_ is not None and min(abs(th2_ - 60), abs(th2_ - 120)) < 7
                if li != dom and not swap_: c.clipRect(skia.Rect(-4000, chin, 6000, 6000))  # only ONE head at any moment (no double face in slow motion)
                # 28. 11.: right at the swap both heads dissolve (eyes are closed there - a blink), so the head no longer jumps
                c.translate(x, 0); c.scale(sx_, 1); c.translate(-x, 0)
                if al_ < .99: c.saveLayerAlpha(None, int(255 * al_))
                from . import kit as _KT
                _KT._HXC[0] = getattr(self, "_hsq", 1.0) / max(.3, sx_)  # the head turns with the body but stays round
                draw_char(c, x, y, self.s, self.look, **kv)
                _KT._HXC[0] = 1.0
                if al_ < .99: c.restore()
                c.restore()
        elif self.d.get("mocap") and self.look.get("char") and os.environ.get("RM_MOCAP_OLD") != "1":  # 11. 12.: a figure driven by a
            # library clip (engine/bvh.py): arms, legs, trunk, head and its walk from the clip; eyes, blinks, mouth from the engine
            from . import bvh as _BVH
            mc_ = self.d["mocap"]; t0_ = (self.sh.cue(mc_["at"]) if mc_.get("at") else self.sh.t0) - mc_lead(mc_)
            hn_ = self.d.get("holding")
            # 16. 12. 2026 (tempelhof78 row 83 "throws the pistol onto the tarmac": the pistol never left his hand): mocap
            # "throw": [x, y] = the held thing leaves the hand on the cue word (clip time = lead, i.e. hit=) and flies to that
            # set point, shrinking as it goes away; past it, it drops and is clipped to the set's first door (out of the
            # plane). RM_THROWREL_OLD=1 = the thing stays in the hand.
            thr_ = mc_.get("throw") if isinstance(mc_, dict) and hn_ and os.environ.get("RM_THROWREL_OLD") != "1" else None
            thr_dt_ = (t - t0_) - mc_lead(mc_) if thr_ else -1.0
            if thr_ and thr_dt_ >= 0:
                if getattr(self, "_thr_p", None) is None:  # where the hand is at the release: the clip drawn once at that time
                    from . import charfmt as _CFt
                    rq_ = skia.PictureRecorder(); cq_ = rq_.beginRecording(skia.Rect(-1e5, -1e5, 1e5, 1e5)); cq_.setMatrix(c.getTotalMatrix())
                    _BVH.draw_actor(cq_, x, y, self.s, self.look, mc_, mc_lead(mc_), FPS, face=kw_.get("face", self.face), view=kw_.get("view", "front"),
                                    eyes=kw_.get("eyes", "dot"), mouth=kw_.get("mouth"), pupil=kw_.get("pupil", 0.0), holding=hn_)
                    sd_ = _BVH.hold_side(mc_, _BVH.motion_for(mc_, FPS), hn_) or "r"
                    self._thr_p = _CFt.hand_at(self.look, near=(sd_ == "r")) or (x, y - 300 * self.s); rq_.finishRecordingAsPicture()
                thr_hn_ = hn_; hn_ = None
            else:
                thr_hn_ = None
            mws_ = mc_.get("world") if isinstance(mc_, dict) else None
            from . import mocap_world as _MWs
            c_fig_ = c; rec_s_ = None
            if mws_ in _MWs.SEAT and _MWs.on():  # 15. 12. (his "Vsechny" 00:48): the chair / car seat goes BEHIND the figure: the figure
                # is recorded first (its body angle is known only after it is drawn), the seat drawn, then the figure played on top
                rec_s_ = skia.PictureRecorder(); c_fig_ = rec_s_.beginRecording(skia.Rect(-1e5, -1e5, 1e5, 1e5))
                c_fig_.setMatrix(c.getTotalMatrix()); c_fig_.save()
            ps_m = _BVH.draw_actor(c_fig_, x, y, self.s, self.look, mc_, t - t0_, FPS, face=kw_.get("face", self.face), view=kw_.get("view", "front"),
                                   eyes=kw_.get("eyes", "dot"), mouth=kw_.get("mouth"), pupil=kw_.get("pupil", 0.0), holding=hn_)
            if rec_s_ is not None:
                c_fig_.restore(); pic_s_ = rec_s_.finishRecordingAsPicture()
                from . import kit as _KTs
                ppm_s_ = _KTs.fig_px(dict(self.look, rig="adult")) * self.s / 1.75
                _MWs.behind(mws_, c, x, y, ppm_s_, float((ps_m or {}).get("body", 90.0)))
                c.save(); c.resetMatrix(); c.drawPicture(pic_s_); c.restore()
            if thr_hn_:
                self._throw_draw(c, thr_hn_, thr_, thr_dt_, kw_.get("face", self.face)); self._mocap_held = thr_hn_  # gone from the hand: no fallback drawing
            gs_ = _BVH.hold_side(mc_, _BVH.motion_for(mc_, FPS), hn_) if hn_ and not self.sh.gives_from(self.d["id"]) else None
            if gs_ and _BVH.is_weapon(hn_):  # 14. 12. (his "Ano" 19:14): the engine's rifle / pistol drawing in the clip's hands
                from . import charfmt as _CFm, kit as _KTw
                from .curtain_props import MOCAP_WEAPONS as _MW, MOCAP_WEAPON_LEN as _MWL
                from .curtain_wall import rifle as _rifle, pistol as _pistol
                nr_ = (gs_ == "r"); p_ = _CFm.hand_at(self.look, near=nr_); q_ = _CFm.hand_at(self.look, near=not nr_)
                if p_ is not None:
                    ln_, fist_, sup_ = _MW[hn_]; H_ = _KTw.fig_px(dict(self.look, rig="adult")) * self.s
                    sc_ = ln_ / 1.75 * H_ / _MWL[hn_] * float((self.d.get("holding_opts") or {}).get("s", 1.0))
                    v_ = None
                    if sup_ is not None and q_ is not None and math.hypot(q_[0] - p_[0], q_[1] - p_[1]) > .1 * H_:
                        v_ = (q_[0] - p_[0], q_[1] - p_[1]); lx_, ly_ = sup_[0] - fist_[0], sup_[1] - fist_[1]  # rifle: through both fists
                    else:
                        d_ = _CFm.hand_dir(self.look, nr_)
                        v_ = d_ if d_ and math.hypot(*d_) > 1e-6 else (1.0 if kw_.get("face", self.face) >= 0 else -1.0, 0.0)
                        lx_, ly_ = 1.0, 0.0  # along the forearm
                    fl_ = -1.0 if v_[0] < 0 else 1.0  # pointing left: mirrored top-bottom, so the magazine / grip stay under
                    th_ = math.degrees(math.atan2(v_[1], v_[0]) - math.atan2(ly_ * fl_, lx_))
                    c.save(); c.translate(*p_); c.rotate(th_); c.scale(sc_, fl_ * sc_); c.translate(-fist_[0], -fist_[1])
                    (_rifle if hn_ == "rifle" else _pistol)(c, 0.0, 0.0, 1.0)
                    from . import muzzle as _MZ; _MZ.draw(c, hn_, _MZ.phase(mc_, t - t0_))  # 14. 12.: flash at the muzzle (RM_MUZZLE_OLD=1 = none)
                    c.restore()
                    _CFm.redraw_hand(c, *p_)
                    if hn_ == "rifle" and q_ is not None: _CFm.redraw_hand(c, *q_)
                    self._mocap_held = hn_
            elif gs_:  # 11. 12.: a bottle, cup, glass or telephone receiver sits in the clip's hand (the one that comes to the head),
                # upright in a lowered hand, tipped to the mouth / turned to the ear as the hand reaches the face; the fist over it
                from . import charfmt as _CFm
                from .curtain_props import MOCAP_HELD as _MH
                from .props import ICONS as _ICm
                p_ = _CFm.hand_at(self.look, near=(gs_ == "r"))  # (bvh.draw_actor records the actor's right hand as near)
                if p_ is not None:
                    sc_, a0_, a1_ = _MH[hn_]; bd_ = float(ps_m.get("body", 0.0)); sg_ = -1.0 if bd_ < 0 or (bd_ == 0 and math.copysign(1.0, bd_) < 0) else 1.0
                    w_ = float(ps_m.get("_face_w", {}).get(gs_, 0.0)); sa_ = abs(math.sin(math.radians(bd_)))
                    ang_ = sg_ * (a0_ + (a1_ * (.35 + .65 * sa_) - a0_) * w_)
                    ho_ = dict(self.d.get("holding_opts") or {}); ho_["held"] = True; sc_ = ho_.pop("s", sc_) * self.s
                    ty_ = 120 * w_ if hn_ == "bottle" else 0.0; o_ = p_
                    fc_ = (_CFm.FACE.get(id(self.look)) or {}) if os.environ.get("RM_BVHSIP_OLD") != "1" else {}
                    if w_ > 0 and fc_.get("mouth") is not None:  # 11. 12.: aimed at the drawn face, not at a fixed angle
                        mx_, my_ = fc_["mouth"]
                        def _blend(a, b): return a + w_ * (((b - a + 180.0) % 360.0) - 180.0)
                        if hn_ == "bottle":  # the neck at the lips, the bottom out beyond the fist
                            dx_, dy_ = mx_ - p_[0], my_ - p_[1]; dd_ = math.hypot(dx_, dy_)
                            if dd_ > 10 * self.s:
                                ang_ = _blend(ang_, math.degrees(math.atan2(dx_, -dy_)))
                                ty_ = 120 * w_ + w_ * (max(0.0, min(210.0, 268.0 - dd_ / sc_)) - 120 * w_)
                        elif hn_ == "handset":  # a receiver: the earpiece at the drawn ear nearest the hand, the mouthpiece toward the mouth
                            es_ = [fc_[k] for k in ("ear", "ear2") if fc_.get(k) is not None]
                            if es_:
                                ex_, ey_ = min(es_, key=lambda q: (q[0] - p_[0]) ** 2 + (q[1] - p_[1]) ** 2)
                                ux_, uy_ = mx_ - ex_, my_ - ey_; un_ = math.hypot(ux_, uy_) or 1.0; ux_, uy_ = ux_ / un_, uy_ / un_
                                ang_ = _blend(ang_, math.degrees(math.atan2(sg_ * uy_, sg_ * ux_)))
                                ce_ = (ex_ + ux_ * 150 * sc_, ey_ + uy_ * 150 * sc_)
                                o_ = (p_[0] + (ce_[0] - p_[0]) * w_, p_[1] + (ce_[1] - p_[1]) * w_)
                    if hn_ in ("cup", "coffee") and os.environ.get("RM_BVHMUG_OLD") != "1":
                        # 11. 12. (W1.3): an enamel mug (the one the seated figure holds), not the infographic icons (a 300-wide stress
                        # cup / steaming coffee centred on the fist put the rim over the eyes): handle in the fist, the body toward the
                        # face, tipped to the lips as the hand reaches the mouth; steam on coffee only while the hand is low
                        from . import look as _LKm
                        m_ = ho_.get("mug_s", .58) * self.s; tl_ = 48.0 * w_
                        c.save(); c.translate(*p_); c.scale(sg_, 1.0); c.rotate(-tl_)
                        _LKm.mug(c, -46 * m_, 35 * m_, ho_.get("col", "#E8E4DA"), m_)
                        c.drawOval(skia.Rect(-70 * m_, -27 * m_, -22 * m_, -21 * m_), skia.Paint(Color=skia.Color(70, 52, 40, 230), AntiAlias=True)) if hn_ == "coffee" else None
                        if hn_ == "coffee" and w_ < .5:
                            for k_ in range(2):
                                sp_ = skia.Path(); x0_ = (-58 + 22 * k_) * m_; sp_.moveTo(x0_, -32 * m_)
                                for j_ in range(3): sp_.quadTo(x0_ + (9 if j_ % 2 else -9) * m_ + 2 * m_ * math.sin(t * 3 + k_), (-44 - j_ * 14) * m_, x0_, (-56 - j_ * 14) * m_)
                                c.drawPath(sp_, skia.Paint(Color=skia.Color(255, 255, 255, int(150 * (1 - 2 * w_))), Style=skia.Paint.kStroke_Style, StrokeWidth=3.0 * m_, AntiAlias=True))
                        c.restore()
                    else:
                        c.save(); c.translate(*o_); c.rotate(ang_); c.scale(sg_ * sc_, sc_)
                        if ty_: c.translate(0, ty_)  # at the mouth the hand slides up to the shoulder of the bottle (the neck at the lips, not past the face)
                        _ICm[hn_](c, t, ho_); c.restore()
                    _CFm.redraw_hand(c, *p_)
                    self._mocap_held = hn_
            mw_ = mc_.get("world") if isinstance(mc_, dict) else None
            if mw_:  # 14. 12. (his "Jj" 20:35): a lever / chest the clip's hands work on (engine/mocap_world.py)
                from . import mocap_world as _MWd, charfmt as _CFw, kit as _KTv
                if _MWd.on() and mw_ in _MWd.SEAT:  # 15. 12.: table + typewriter / paper, or the steering wheel, in front
                    ppm_ = _KTv.fig_px(dict(self.look, rig="adult")) * self.s / 1.75
                    _MWd.front(mw_, c, x, y, ppm_, float((ps_m or {}).get("body", 90.0)),
                               (_CFw.hand_at(self.look, near=True), _CFw.hand_at(self.look, near=False)))
                elif _MWd.on() and mw_ in _MWd.WORLD:
                    ppm_ = _KTv.fig_px(dict(self.look, rig="adult")) * self.s / 1.75
                    sgw_ = 1.0 if kw_.get("face", self.face) >= 0 else -1.0
                    ax_, ay_ = _MWd.anchor(mw_, x, y, ppm_, sgw_, mc_)
                    hr_ = _CFw.hand_at(self.look, near=True); hl_ = _CFw.hand_at(self.look, near=False)
                    if mw_ == "lever":
                        gh_ = hl_ if mc_.get("world_hand") == "l" else hr_
                        _MWd.lever(c, ax_, ay_, ppm_, sgw_, gh_)
                        if gh_ is not None: _CFw.redraw_hand(c, *gh_)
                    else:
                        ct_ = float(mc_.get("from", 0.0)) + max(0.0, t - t0_) * float(mc_.get("speed", 1.0) or 1.0)
                        _MWd.chest(c, ax_, ay_, ppm_, sgw_, mc_.get("world_open"), ct_)
                        for h_ in (hr_, hl_):
                            if h_ is not None: _CFw.redraw_hand(c, *h_)
        elif xf_ is None and self.d.get("prone") and os.environ.get("RM_PRONE_OLD") != "1":
            # 12. 12. (his "Jj" 20:40: he lay folded on his legs - the crawl clip is a kneel): lying flat on the belly = the profile
            # drawing laid down rigidly about the feet, head toward the way he faces, chest on the ground; he breathes and lifts
            # the head a little on the row's cue words ("lift")
            dd_ = 1 if face >= 0 else -1; hp_ = fig_px(dict(self.look, rig="adult")) * self.s
            lf_ = 0.0
            for w_ in self.d.get("lift") or []:
                tw_ = self.sh.cue(w_, 0.0) if isinstance(w_, str) else None
                if tw_ is not None and tw_ <= t < tw_ + 2.0: lf_ = max(lf_, math.sin(math.pi * (t - tw_) / 2.0))
            kp_ = dict(kw_, view="profile", face=float(dd_), arms=("down", "down"), legs=None, bob=0.0, sway=0.0, sit=None,
                       tilt=-48.0 - 14.0 * lf_, breath=.6 * math.sin(t * 1.6 + self.ph)); kp_.pop("char_turn", None); kp_.pop("char_walk", None)
            c.save(); c.translate(x - dd_ * .5 * hp_, y - PRONE_UP * hp_); c.rotate(90.0 * dd_); c.translate(-x, -y)  # centred on x (the hips)
            draw_char(c, x, y, self.s, self.look, **kp_); c.restore()
        elif xf_ is None:
            draw_char(c, x, y, self.s, self.look, **kw_)
            lx_ = A.get("lookx") if A is not None else None
            if lx_ and lx_[1] < .99:  # 28. 11.: the old outfit fades out over the new one (opaque underneath: no see-through)
                yh_ = y + head_cy(self.look) * self.s; ycut = lerp(yh_ + 110 * self.s, yh_ + 620 * self.s, lx_[1])  # the coat slides down off the shoulders
                c.saveLayerAlpha(None, int(255 * (1 - lx_[1] ** 1.5))); draw_char(c, x, y, self.s, self.sh.cast.get(lx_[0], self.look), **kw_)
                g_ = skia.GradientShader.MakeLinear([skia.Point(x, ycut - 50 * self.s), skia.Point(x, ycut + 50 * self.s)], [skia.Color(0, 0, 0, 0), skia.Color(0, 0, 0, 255)])
                mp_ = skia.Paint(Shader=g_, BlendMode=skia.BlendMode.kDstIn); c.drawRect(skia.Rect(x - 700 * self.s, y - 1400 * self.s, x + 700 * self.s, y + 400 * self.s), mp_)
                c.restore()  # soft edge: the coat's top slips down the back
        else:  # 28. 11.: the last / first moment of sitting down / standing up blends into the seated drawing (no pop)
            w_, full_, x_seat = xf_
            draw_char(c, x, y, self.s, self.look, **kw_)  # opaque underneath, the seated drawing dissolves in on top
            _V._LEAN[0] = 0.0; _V._SITB[0] = None; _V._FOOT_DY[0] = 0.0; _V._ARM_T[1] = None; _V._STANCE[0] = 0.0; _V._HEMX[0] = 0.0; _V._SIDE[0] = 0.0; _V._CURVE[0] = 0.0; _V._FOOTX[0] = 0.0; _V._SWING[0] = _V._SWING[1] = 1.0; _V._WALKW[0] = 0.0
            ys_ = self.floor - full_ + (hip_h(self.look) - (rig_geo(self.look)[2] if is_v2(self.look) else 0) - 8) * self.s
            kw2 = dict(kw_, sit=full_, legs=None, arms=tuple('down' for _ in range(2)))
            c.saveLayerAlpha(None, int(255 * w_)); draw_char(c, x_seat, ys_, self.s, self.look, **kw2); c.restore()
        _V._LEAN[0] = 0.0; _V._SITB[0] = None; _V._FOOT_DY[0] = 0.0; _V._ARM_T[1] = None; _V._STANCE[0] = 0.0; _V._HEMX[0] = 0.0; _V._SIDE[0] = 0.0; _V._CURVE[0] = 0.0; _V._FOOTX[0] = 0.0; _V._SWING[0] = _V._SWING[1] = 1.0; _V._WALKW[0] = 0.0
        _KF._FACE[0] = None; _KF._HAND_DOWN[0] = None; _KF._ARMSW[0] = 0.0; _CH._CUR.clear(); _CH._M[0] = None
        if (self.sh.spec.get("cold") or self.d.get("cold")) and sitd is None and view != "back":  # 28. 11.: visible breath in the cold (a puff on every exhale)
            ub = ((bph_ - self.ph + self.ph * .7 * 2 * math.pi / 4.2) / (2 * math.pi)) % 1.0  # 29. 11.: the puffs follow the same breathing phase
            if ub < .45:
                kb = ub / .45; dd_ = 1 if face >= 0 else -1; hx_, hy_ = x + dd_ * (46 + 60 * kb) * self.s, y + (head_cy(self.look) + 34 - 26 * kb) * self.s
                for j_, (ox_, oy_, rr_) in enumerate(((0, 0, 20), (16, -8, 15), (-6, -12, 13))):
                    c.drawCircle(hx_ + dd_ * ox_ * self.s * (1 + kb), hy_ + oy_ * self.s * (1 + kb), rr_ * self.s * (.6 + 1.1 * kb), fp('#EEF2F6', int(70 * math.sin(math.pi * kb) * (1 - .2 * j_)), blur=7))
        if getattr(self, "_mug_at", None) is not None:  # 28. 11.: the mug she put down stays on the table
            from . import look as _LK; _LK.mug(c, self._mug_at, 822, '#E8E4DA', .5)
        if A is not None and A.get("hand_item") and view == "profile":  # something held in the near hand follows the hand
            dd_ = 1 if face >= 0 else -1; ni = 0 if dd_ > 0 else 1
            hx_w, hy_w = hand_world(self.look, arms[ni], dd_, x, y, self.s, lean=lean_, sitting=sitd is not None, bob=bob, su=su)
            from .props import draw_prop as _dp
            name_, tilt_ = A["hand_item"]; tilt_ = (tilt_ or 0.0) + (getattr(self, "_spr", None) or (0, 0, 0.0, 0))[2] * 3.0  # swings on the body spring
            _dp(c, name_, hx_w, hy_w, (.24 if name_ != "coffee_pot" else .3) * self.s, t, face=dd_, tilt=tilt_ or 0.0, held=True, pop=False)
        if A is not None and A.get("letter") and view in ("front", "back"):
            from .props import draw_prop as _dp
            kl_, _ = A["letter"]; hx_w, hy_w = hand_world_front(self.look, arms[1], 1, x, y, self.s, bob, su)
            _dp(c, "west_letter", hx_w, hy_w + 10 * self.s, .2 * self.s * (.55 + .45 * kl_), t, held=True, pop=False)
        if A is not None and A.get("coat_fly"):  # from the hands (in front of the chest) up to the hook of the rack
            kf_, rx_, col_ = A["coat_fly"]; from .curtain_berlin import hanging_coat
            top0 = (x + face * 20 * self.s, y + (head_cy(self.look) + 230) * self.s - 70 * .62 * self.s); top1 = (rx_, self.floor - 700 * self.s)
            if self.look.get("rig") == "adult" and view != "profile":  # starts from where the hands held the collar
                top0 = (top0[0], sum(hand_world_front(self.look, ("hold", "hold", 1.0)[1] if False else "hold", i, x, y, self.s, bob, su)[1] for i in (0, 1)) / 2)
            arc_ = -40 * self.s * math.sin(math.pi * kf_)
            fa_ = min(1.0, kf_ / .35)
            if fa_ < .99: c.saveLayerAlpha(None, int(255 * fa_))
            hanging_coat(c, lerp(top0[0], top1[0], kf_), lerp(top0[1], top1[1], kf_) + arc_, self.s, col_)
            if fa_ < .99: c.restore()
        if turn is not None: c.restore()  # (28. 11.: restored - an unbalanced save shifted the next frames)
        self.head = (x, y + head_cy(self.look) * self.s)
        if bed: c.restore()
        if bed:  # duvet over the body, same shape and colour as the bedroom set's
            dv = self.sh.spec.get("bed", '#C8664A'); b_ = skia.Path(); b_.moveTo(1000, 815 + breath * 3); b_.cubicTo(1200, 790 + breath * 4, 1600, 790 + breath * 4, 1800, 815)
            b_.lineTo(1812, 1000); b_.cubicTo(1600, 1018, 1200, 1018, 988, 1000); b_.close()
            if bed == "side":  # curled on the side: shoulder, hip and knee bumps under the duvet
                db = 1 if x < 1400 else -1
                for (dx_, w_, h_) in ((180, 110, 22), (330, 140, 40 + breath * 3), (500, 120, 28)):
                    bp = skia.Path(); bp.addOval(skia.Rect(x + db * dx_ - w_, 800 - h_, x + db * dx_ + w_, 850)); b_ = skia.Op(b_, bp, skia.PathOp.kUnion_PathOp) or b_
            shape(c, b_, dv)
            for k_ in range(4): fo = skia.Path(); fo.moveTo(1080 + k_ * 190, 840); fo.quadTo(1110 + k_ * 190, 920, 1090 + k_ * 190, 990); c.drawPath(fo, ink(4, shade(dv, .78)))
        hold = ((A["hold"] if A is not None and A["hold"] else None) or self.d.get("holding"))
        if hold and hold == self.__dict__.pop("_mocap_held", None): hold = None  # 11. 12.: already in the mocap hand
        if self.d.get("prone") and os.environ.get("RM_PRONE_OLD") != "1": hold = None  # 12. 12.: lying on it, out of sight
        hold_o = (A.get("hold_opts") if A is not None else None) or self.d.get("holding_opts") or {}
        pp_ = self.__dict__.pop("_paper", None)
        if pp_ and hold == pp_ and not bed:  # 28. 11.: in profile the paper sits in the near hand, tilted toward the eyes
            dd_ = 1 if face >= 0 else -1; ni_ = 0 if dd_ > 0 else 1
            hx_p, hy_p = hand_world(self.look, arms[ni_], dd_, x, y, self.s, lean=lean_, sitting=sitd is not None, bob=bob, su=su)
            hs_p = (hold_o.get("s", .24)) * self.s; c.save(); c.translate(hx_p + dd_ * 6 * self.s, hy_p - 34 * self.s); c.rotate(-dd_ * 18); c.scale(.5, 1)
            draw_prop(c, hold, 0, 0, hs_p, t, held=True, pop=False); c.restore(); hold = None
        sn_ = self.__dict__.pop("_snack", None)
        if sn_ and hold == sn_[0] and not bed:  # the snack sits in the raised hand (fingers closed round it, drawn over it)
            dd_ = 1 if face >= 0 else -1; ai_ = sn_[1]
            if view == "profile": hx_s, hy_s = hand_world(self.look, arms[ai_], dd_, x, y, self.s, lean=lean_, bob=bob, su=su, side=None if os.environ.get("RM_TURNHAND_OLD") == "1" else ai_)
            else: hx_s, hy_s = hand_world_front(self.look, arms[ai_], ai_, x, y, self.s, bob, su)
            ss_ = hold_o.get("s", SNACKS[hold][0]) * self.s; oy_ = SNACKS[hold][1]
            c.save(); c.translate(hx_s, hy_s - oy_ * ss_); c.scale(ss_, ss_); __import__("engine.props", fromlist=["ICONS"]).ICONS[hold](c, t, dict(hold_o, held=True)); c.restore()
            sk_ = self.look.get('skin', '#E8C4A0'); key_ = dict(skin_d=self.look.get('skin_d', shade(sk_, .82)))
            from . import kit as _KT
            if hold in WRAP_GRIP:  # 2. 12. (ep. 4, user: the fingers went through the thermos): a thick bottle is held round its body -
                # four finger bands lie ON the front surface across its width, the thumb on the arm side (no fist inside the outline)
                hw_ = WRAP_GRIP[hold] * ss_; fh_ = 19 * ss_; lw_g = max(1.2, 2.4 * self.s); sd_ = (1 if ai_ == 1 else -1) if view != "profile" else -dd_
                for k_ in range(4):
                    y_ = hy_s - 2 * fh_ + k_ * fh_ * 1.02; x0_ = hx_s - hw_ * 1.04; x1_ = hx_s + hw_ * 1.04
                    rr_ = skia.RRect.MakeRectXY(skia.Rect(x0_ + (k_ == 3) * hw_ * .12, y_, x1_ - (k_ == 3) * hw_ * .1, y_ + fh_), fh_ * .5, fh_ * .5)
                    c.drawRRect(rr_, fp(shade(sk_, 1.0 - .03 * k_))); c.drawRRect(rr_, ink(lw_g))
                    c.drawLine(hx_s - sd_ * hw_ * .55, y_ + fh_ * .25, hx_s - sd_ * hw_ * .55, y_ + fh_ * .75, ink(lw_g * .5, shade(sk_, .7)))  # knuckle crease
                th_ = skia.Path(); tx_ = hx_s + sd_ * hw_ * .95; th_.addOval(skia.Rect(tx_ - fh_ * .6, hy_s - 2.6 * fh_, tx_ + fh_ * .6, hy_s + .4 * fh_))
                c.drawPath(th_, fp(shade(sk_, .95))); c.drawPath(th_, ink(lw_g))
            else:
                c.save(); c.translate(hx_s, hy_s); c.scale(self.s, self.s); _KT._hand(c, 0, 0, math.radians(90 - dd_ * 20), dd_, sk_, 4.6, key_, 'fist'); c.restore()
            hold = None
        if hold == "handset" and not bed and arms is not None and len(arms) == 2 and os.environ.get("RM_PHONEPOSE_OLD") != "1":
            # 15. 12. (Tempelhof 78 row 71): pose phone / phone_l - the receiver stands upright in the hand at the ear, earpiece up,
            # mouthpiece toward the mouth (before, a handset only reached the ear in a mocap clip; posed, it floated by the chest)
            def _w(a_):
                if isinstance(a_, str): return 1.0 if a_ == "ear" else 0.0
                if isinstance(a_, tuple) and len(a_) == 3: return (1.0 - a_[2]) * (a_[0] == "ear") + a_[2] * (a_[1] == "ear")
                return 0.0
            ei_ = max((0, 1), key=lambda i_: _w(arms[i_]))
            if _w(arms[ei_]) > .5:
                dd_ = 1 if face >= 0 else -1
                try:
                    if view == "profile": hx_e, hy_e = hand_world(self.look, arms[ei_], dd_, x, y, self.s, lean=lean_, sitting=sitd is not None, bob=bob, su=su, side=ei_)
                    else: hx_e, hy_e = hand_world_front(self.look, arms[ei_], ei_, x, y, self.s, bob, su)
                    c.save(); c.translate(hx_e, hy_e); c.rotate(90 - 25 * dd_); c.scale(1, dd_)
                    draw_prop(c, hold, 0, 0, hold_o.get("s", .26) * self.s, t, held=True, pop=False); c.restore(); hold = None
                except Exception: pass
        if hold in ("pole", "flag_stick") and AD_ and not bed and sitd is None:  # 30. 11. (ep. 3): a long pole / a little flag held in the hands
            dd_ = 1 if face >= 0 else -1; ni_ = 0 if dd_ > 0 else 1
            if view == "profile":  # the raised (holding) hand - whichever arm is not hanging down
                cand_ = [hand_world(self.look, arms[i_], dd_, x, y, self.s, lean=lean_, bob=bob, su=su) for i_ in (0, 1)]
                hx_q, hy_q = min(cand_, key=lambda p: p[1])
            else:
                p0 = hand_world_front(self.look, arms[0], 0, x, y, self.s, bob, su); p1 = hand_world_front(self.look, arms[1], 1, x, y, self.s, bob, su)
                hx_q, hy_q = (p0 if dd_ < 0 else p1)
            from . import curtain_parade as _CPR
            _CPR.draw_held_stick(c, hold, hx_q, hy_q, self.s, dd_, hold_o, t + self.ph)
            sk_ = self.look.get('skin', '#E8C4A0'); key_ = dict(skin_d=self.look.get('skin_d', shade(sk_, .82)))
            from . import kit as _KT
            c.save(); c.translate(hx_q, hy_q); c.scale(self.s, self.s); _KT._hand(c, 0, 0, math.radians(90 - dd_ * 30), dd_, sk_, 4.6, key_, 'fist'); c.restore()
            hold = None
        from .curtain_berlin import CARRY as _CY
        if hold in _CY and AD_ and not bed and sitd is None:  # hanging from the near hand, swinging with the step (29. 11.: any CARRY item, e.g. net_bag)
            _cb, sc_c, grip_c, sw_c = _CY[hold]
            dd_ = 1 if face >= 0 else -1
            if view == "profile" or self.look.get("char"): hx_b, hy_b = hand_world(self.look, "down", dd_, x, y, self.s, bob=bob, su=su)  # (7. 12.: a charfmt figure carries it in the near hand in every view - it switched hands at the turn)
            else: hx_b, hy_b = hand_world_front(self.look, "down", 1, x, y, self.s, bob, su)
            sw_ = sw_c * math.sin(locals().get("ph", 0.0)) if walking else 1.5 * math.sin(t * 1.3 + self.ph)
            cb_ = getattr(self, "_chain_now", {}).get(hold) if hold == "net_bag" else None
            if cb_: sw_ = -math.degrees(math.atan2(cb_[-1][0], cb_[-1][1]))  # 3. 12.: a pendulum from the hand (engine/chain.py) - swings on after the stop and settles
            sb_ = sc_c * self.s; c.save(); c.translate(hx_b, hy_b + 6 * self.s); c.rotate(sw_); _cb(c, 0, grip_c * sb_, sb_, shadow=False); c.restore()
            hold = None
        bx_ = self.__dict__.pop("_boxcarry", None)
        if bx_ and hold == bx_ and not bed:  # 29. 11.: the box rests on both forearms - its bottom sits at the hands, centred in front of the body
            dd_ = 1 if face >= 0 else -1; sb0_ = hold_o.get("s", .5) * self.s
            if view == "profile":
                _hx0, hyb = hand_world(self.look, "hold", dd_, x, y, self.s, lean=lean_, bob=bob, su=su); cxb = x + dd_ * 62 * self.s; hxb = cxb + dd_ * 78 * sb0_  # in front of the chest, on the facing side
            else:
                p0 = hand_world_front(self.look, "hold", 0, x, y, self.s, bob, su); p1 = hand_world_front(self.look, "hold", 1, x, y, self.s, bob, su)
                hxb, hyb = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2; cxb = hxb
            sb_ = hold_o.get("s", .5) * self.s
            from .curtain_berlin import moving_box as _MB
            _MB(c, cxb, hyb + 14 * self.s, sb_, shadow=False)  # moving_box is drawn from its bottom edge (y = bottom)
            if view == "profile":  # the near hand comes round the front corner of the box
                from . import kit as _KT
                sk_ = self.look.get('skin', '#E8C4A0'); key_ = dict(skin_d=self.look.get('skin_d', shade(sk_, .82)))
                c.save(); c.translate(hxb + dd_ * 4 * self.s, hyb - 10 * self.s); c.scale(self.s, self.s)
                _KT._hand(c, 0, 0, math.radians(90 - dd_ * 20), dd_, sk_, 4.6, key_, 'fist'); c.restore()
            hold = None
        hh_ = self.__dict__.pop("_handheld", None)
        if hh_ and hold == hh_ and not bed:  # 29. 11. v2: the folded scarf lies across both palms; the hands hold its two ends, thumbs over the top
            from . import kit as _KT
            from .curtain_berlin2 import knit_scarf as _KS
            e0 = hand_world_front(self.look, arms[0], 0, x, y, self.s, bob, su); e1 = hand_world_front(self.look, arms[1], 1, x, y, self.s, bob, su)  # the rig arm ends at the elbow (upper arm hangs)
            cxm = (e0[0] + e1[0]) / 2; ey_ = (e0[1] + e1[1]) / 2
            p0 = (cxm - (cxm - e0[0]) * .62, ey_ - 62 * self.s); p1 = (cxm + (e1[0] - cxm) * .62, ey_ - 62 * self.s)  # wrists: inward and up from the elbows
            (lx, ly), (rx, ry) = sorted((p0, p1)); mx_, my_ = (lx + rx) / 2, (ly + ry) / 2
            # 29. 11. v4 (user refs ruce.zip #22, #24): forearms run diagonally from the elbows at the sides inward and are fully visible;
            # the back of each hand lies on the front of the folded scarf, four fingers pointing inward, the thumb tucked behind.
            u = self.s; sk_ = self.look.get('skin', '#E8C4A0'); skd_ = self.look.get('skin_d', shade(sk_, .82))
            k_ = ((rx - lx) / 2 - 12 * u) / 150.0; cy_ = my_ - 2 * u  # the scarf ends in the hands (behind the knuckles)
            col_ = self.look.get('color', '#7E8A6E')
            for i_, (hx_c, hy_c) in enumerate((p0, p1)):  # forearms over the body: sleeve tube from the elbow to the wrist, rib cuff at the wrist (ref #22)
                exw, eyw = (e0, e1)[i_]
                fa = skia.Path(); fa.moveTo(exw, eyw); fa.lineTo(hx_c, hy_c)
                for ww, cc in ((36 * u + 2 * 2.6 * u, INK), (36 * u, col_)):
                    pp = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeCap=skia.Paint.kRound_Cap); pp.setStrokeWidth(ww); pp.setColor(fp(cc).getColor()); c.drawPath(fa, pp)
                dx_, dy_ = hx_c - exw, hy_c - eyw; L_ = max(1.0, math.hypot(dx_, dy_)); ux, uy = dx_ / L_, dy_ / L_
                cf = skia.Path(); cf.moveTo(hx_c - ux * 12 * u, hy_c - uy * 12 * u); cf.lineTo(hx_c - ux * 1 * u, hy_c - uy * 1 * u)
                for ww, cc in ((38 * u + 2 * 2.2 * u, INK), (38 * u, shade(col_, .8))):
                    pp = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeCap=skia.Paint.kButt_Cap); pp.setStrokeWidth(ww); pp.setColor(fp(cc).getColor()); c.drawPath(cf, pp)
            # v5 (user: "hold it in the fingers", ref #22): the hand wraps the END of the scarf -
            # BACK layer: palm / back of the hand beside and behind the end; scarf; FRONT layer: four fingers curl over the front, thumb over the top edge
            HS = 1.15
            def hand_back(wx, wy, m_):
                c.save(); c.translate(wx, wy); c.rotate(-m_ * 10); c.scale(m_ * u * HS, u * HS)
                bk = skia.Path(); bk.moveTo(-3, -7.5); bk.cubicTo(4, -10, 10, -13, 16, -13); bk.quadTo(20, -12.5, 20, -8)
                bk.lineTo(20, 9); bk.quadTo(19.5, 13, 15, 13); bk.cubicTo(10, 13, 4, 10, -3, 7.5); bk.close()
                shape(c, bk, sk_, 2.0)
                sh_ = skia.Path(); sh_.moveTo(-3, 4.5); sh_.cubicTo(5, 7.5, 11, 10.5, 18, 11); sh_.lineTo(17, 13); sh_.cubicTo(10, 13, 4, 10, -3, 7.5); sh_.close(); c.drawPath(sh_, fp(skd_, 150))
                c.restore()
            def hand_front(wx, wy, m_):
                c.save(); c.translate(wx, wy); c.rotate(-m_ * 10); c.scale(m_ * u * HS, u * HS)
                for j, (fy, L) in enumerate(((-9.2, 21.0), (-3.0, 23.5), (3.0, 22.5), (8.8, 18.0))):  # fingers leave the knuckles at the end of the scarf and lie across its front, tips curling down
                    w0, w1 = 6.2 - .35 * j, 4.6 - .3 * j; x0 = 15.0; x1 = x0 + L * .55; x2 = x0 + L; dr = 2.2 + .6 * j
                    fg = skia.Path(); fg.moveTo(x0, fy - w0 / 2); fg.quadTo(x1, fy - w1 / 2 - .6, x2 - 1.5, fy - w1 / 2 + dr)
                    fg.quadTo(x2 + 1.2, fy + dr, x2 - 1.0, fy + w1 / 2 + dr); fg.quadTo(x1, fy + w1 / 2 + .4, x0, fy + w0 / 2); fg.close()
                    shape(c, fg, sk_ if j < 3 else shade(sk_, .95), 1.9)
                    c.drawLine(x1, fy - w1 * .3, x1 + .3, fy + w1 * .35, ink(.9, skd_))  # middle-joint crease
                    nl = skia.Path(); nl.addOval(skia.Rect(x2 - 4.4, fy + dr - 1.5, x2 - 1.2, fy + dr + 1.3)); c.drawPath(nl, fp(shade(sk_, 1.08)))  # nail (no outline)
                th = skia.Path(); th.moveTo(4, -9); th.cubicTo(10, -16, 18, -17.5, 24, -14.5); th.quadTo(26.5, -13, 24, -11.2); th.cubicTo(18, -12.6, 11, -11.5, 7, -6.5); th.close()
                shape(c, th, sk_, 1.9)  # thumb lies along the top edge of the scarf, pointing inward
                c.restore()
            for (wx, wy, m_) in ((lx, ly, 1), (rx, ry, -1)): hand_back(wx, wy, m_)
            _KS(c, mx_, cy_, k_)
            for (wx, wy, m_) in ((lx, ly, 1), (rx, ry, -1)): hand_front(wx, wy, m_)
            hold = None
        if hold and not bed and not self.sh.gives_from(self.d["id"]):  # a small prop held in front of the chest
            hy = y + (head_cy(self.look) + (230 if is_v2(self.look) else 170)) * self.s - su * .6 * self.s
            if hold == "coat_bundle" and A is not None and self.look.get("rig") == "adult" and view != "profile":  # 28. 11.: the collar sits in the real hands
                hy_r = sum(hand_world_front(self.look, arms[i], i, x, y, self.s, bob, su)[1] for i in (0, 1)) / 2
                hy = hy_r + 74 * hold_o.get("s", .24) * A.get("hold_k", 1.0) * self.s
            ho = dict(hold_o); ho.setdefault("since", t - self.sh.t0); ho["held"] = True; hs_ = ho.pop("s", .24) * (A.get("hold_k", 1.0) if A is not None else 1.0)
            hal_ = A.get("hold_al", 1.0) if A is not None else 1.0
            if hal_ < .99: c.saveLayerAlpha(None, int(255 * max(0.0, hal_)))
            hx_ = x + face * 20 * self.s
            if (self.look.get("char") and self.look.get("rig") == "adult" and hold != "coat_bundle" and sitd is None and arms is not None
                    and len(arms) == 2 and os.environ.get("RM_HOLDHAND_OLD") != "1" and os.environ.get("RM_CHARBODY_OFF") != "1"):
                # 11. 12. (W4.3): a full-body charfmt figure held a generic prop floating in front of the chest with both hands
                # hanging. Now it sits in the facing hand (the hand charfmt really draws, via hand_world / hand_world_front),
                # hanging from the fist, so the hand carries it through the walk. RM_HOLDHAND_OLD=1 = in front of the chest.
                try:
                    ni_ = (0 if face >= 0 else 1) if view == "profile" else (1 if face >= 0 else 0)
                    if view != "profile" and os.environ.get("RM_HELDPOSE_OLD") != "1":  # 12. 12. (Fable grammar task 4): one hand
                        # holds the thing through the whole shot - never the hand a pose takes to the face, preferably the hand that
                        # acts (the stick goes out with the reaching hand); before, the facing hand of each frame
                        hi_ = self.__dict__.get("_hold_i", "?")
                        if hi_ == "?":
                            from .kit import hold_index as _HI
                            hi_ = self._hold_i = _HI([self.base.get("pose")] + [b_["pose"] for b_ in self.beats if "pose" in b_])
                        if hi_ is not None: ni_ = hi_
                    if view == "profile": hx_, hy_h = hand_world(self.look, arms[ni_], 1 if face >= 0 else -1, x, y, self.s, lean=lean_, bob=bob, su=su)
                    else: hx_, hy_h = hand_world_front(self.look, arms[ni_], ni_, x, y, self.s, bob, su)
                    hy = hy_h + 60 * hs_ * self.s
                except Exception: hx_ = x + face * 20 * self.s
            from .curtain_border53 import HELD_END as _HE
            if hold in _HE and os.environ.get("RM_HELDPOSE_OLD") != "1" and locals().get("hy_h") is not None:  # 12. 12. (task 4): a stick /
                # cutters start in the fist and point where the figure faces (before: hung 60 px under the hand, always pointing right)
                c.save(); c.translate(hx_, hy_h); c.scale(1 if face >= 0 else -1, 1); draw_prop(c, hold, 0, 0, hs_ * self.s, t, **ho); c.restore()
            else: draw_prop(c, hold, hx_, hy, hs_ * self.s, t, **ho)
            if hold == "coat_bundle":  # 28. 11.: both hands visibly hold the collar of the coat
                from . import kit as _KT
                sk_ = self.look.get('skin', '#E8C4A0'); key_ = dict(skin_d=self.look.get('skin_d', shade(sk_, .82)))
                for sx_ in (-1, 1):  # 28. 11.: real hands - fingers curl over the collar from behind, thumbs toward the middle
                    hx_c = x + face * 20 * self.s + sx_ * 112 * hs_ * self.s; hy_c = hy - 78 * hs_ * self.s
                    hk0 = _KT._HK[0]; _KT._HK[0] = 1.25
                    c.save(); c.translate(hx_c, hy_c); c.scale(self.s, self.s)
                    _KT._hand(c, 0, 0, math.radians(90 + sx_ * 8), -sx_, sk_, 4.6, key_, 'fist')
                    c.restore(); _KT._HK[0] = hk0
            if hal_ < .99: c.restore()


HANDHELD2 = {"knit_scarf"}  # small props held in both hands in front of the body (adult, front/3-4 view)


# time words the sets don't draw directly: drawn with the nearest light, coloured by an automatic grade (unless one is set)
TIME_ALIAS = dict(morning="day", dawn="dusk", sunrise="dusk", evening="dusk", sunset="dusk", afternoon="day", noon="day", midnight="night")
TIME_GRADE = dict(morning="morning", dawn="morning", sunrise="morning", sunset="golden_hour", evening="warm_evening")


def _cam_profile(tl):
    """3. 12. 2026 (P6): the story's camera profile ("camera": {...}), {} when there is none."""
    st = getattr(tl, "story", None) or {}; cp = st.get("camera") if isinstance(st, dict) else None
    return cp if isinstance(cp, dict) else {}


class Shot:
    kind = "base"; card = False; vig = .64

    def __init__(self, sh, tl, cast, env):
        self.sh = sh; self.spec = sh["spec"]; self.tl = tl; self.cast = cast; self.env = env
        self.t0, self.t1 = sh["t0"], sh["t1"]; self.f0, self.f1 = sh["f0"], sh["f1"]
        self.time_word = self.spec.get("time", "night"); self.time = TIME_ALIAS.get(self.time_word, self.time_word)
        if self.time not in ("night", "dusk", "day"):
            tl.warn.append(f"shot {sh.get('k')}: unknown time '{self.time_word}' (night, dusk, day, morning, dawn, evening) -> night"); self.time = "night"
        self.night = self.time == "night"; self.dark_ok = True
        self.setname = self.spec.get("set"); self.info = None; self.bg = None; self.mask = None
        self.actors = []; self.cam = self.spec.get("cam", {}); self.shakes = []; self.events = []
        self.labels = []
        sk_ = self.spec.get("shake")
        if sk_ and os.environ.get("RM_SHAKEKEY_OLD") != "1":  # 14. 12. (b59, his 10:34 "sem tam nějaký pohyb"): "shake": "word,word" = the camera jolts on those cue words (a blast felt in the hull)
            for w_ in (sk_ if isinstance(sk_, (list, tuple)) else str(sk_).split(",")):
                if str(w_).strip(): self.shakes.append(self.cue(str(w_).strip(), 0))
        for i, L in enumerate(self.spec.get("labels", [])):
            y, rot = LABEL_SLOTS[i % len(LABEL_SLOTS)]
            self.labels.append(dict(L, t=self.cue(L.get("at"), .25 + .2 * i), y=L.get("y", y), rot=L.get("rot", rot)))
            self.events.append(("pop", self.labels[-1]["t"]))
        st = self.spec.get("stamp")
        if st:
            self.stamp = dict(st, t=self.cue(st.get("at"), .6)); self.events.append(("thud", self.stamp["t"]))
            if st.get("shake", _cam_profile(tl).get("stamp_shake", True)) is not False: self.shakes.append(self.stamp["t"])  # 3. 12. (P6): "shake": false = the thud stays, the camera does not jump
        else: self.stamp = None
        self.extra_sfx = [(e["name"], self.cue(e.get("at")) + float(e.get("after", 0) or 0)) for e in self.spec.get("sfx", [])]  # 14. 12.: "after" = burst offset (engine/soundcol.py)
        pol = self.spec.get("polaroid")
        self.pol = dict(pol, t=self.cue(pol.get("at"), .7)) if pol else None
        if self.pol: self.events.append(("shutter", self.pol["t"]))
        self.frozen = None
        from . import blast as _BL  # 9. 12.: explosions ("blast"), engine/blast.py; nothing changes without the key
        self.blasts = _BL.setup(self)
        st_ = tl.story if hasattr(tl, "story") else {}
        cp6_ = _cam_profile(tl); self.auto_push = cp6_.get("auto_push", True) is not False  # 3. 12. (P6): story "camera": {"auto_push": false} = no default push-in (static camera is the default)
        self.drift = self.spec.get("drift", st_.get("drift", cp6_.get("drift", True))) and self.spec.get("kind", "wide") in ("wide", "dialogue", "closeup", "walk", "skyline")
        g = st_.get("grade"); k_ = sh.get("k", 0)
        for (i0, gg) in st_.get("grade_sections", []):
            if k_ >= i0: g = gg
        self.grade = self.spec.get("grade", g) or TIME_GRADE.get(self.time_word)

    # ---- two-character interactions: "interact": [{"type": "give"|"hug"|"shoulder"|"hands"|"look"|"approach", "a": id, "b": id, "at": word, ...}]
    GAP = dict(give=330, hug=150, shoulder=250, hands=300, approach=300, gunpoint=230)  # 15. 12.: gunpoint (Tempelhof 78)

    def gives_from(self, who):
        return any(it["type"] == "give" and it["a"] == who for it in getattr(self, "inter", []))

    def setup_interactions(self):
        self.inter = []; acts = {a.d["id"]: a for a in self.actors}
        _IB = .1 if os.environ.get("RM_INTERACTBEAT_OLD") == "1" else 0.0  # 11. 12. (B3/B4): hug and shoulder pose beats land at tt with the face beat (they led it by 0.1 s); RM_INTERACTBEAT_OLD=1 = the lead
        for it in self.spec.get("interact", []):
            it = dict(it); tp = it.get("type"); a = acts.get(it.get("a") or it.get("from") or it.get("who")); b = acts.get(it.get("b") or it.get("to"))
            if tp not in self.GAP and tp != "look" or not a or not b:
                self.tl.warn.append(f"shot {self.sh.get('k')}: interaction {it} needs type ({', '.join(list(self.GAP) + ['look'])}) and two characters in the shot"); continue
            t = self.cue(it.get("at"), .15); it.update(type=tp, a=a.d["id"], b=b.d["id"], t=t)
            ax, _ = a.pos_x(t); bx, _ = b.pos_x(t); side = 1 if bx > ax else -1; s_ = (a.s + b.s) / 2
            fa = .7 * side; fb = -.7 * side; tt = t
            if tp != "look" and abs(bx - ax) > self.GAP[tp] * s_ * 1.08 or it.get("move"):  # a walks over to b
                gap = self.GAP[tp] * s_; dist = abs(bx - ax); d = max(.6, min(1.6, (dist - gap) / 520))
                if it.get("move") == "both" or tp == "hug" and it.get("move") != "a":
                    mid = (ax + bx) / 2; a.moves.append((t, mid - side * gap / 2, d)); b.moves.append((t, mid + side * gap / 2, d))
                else: a.moves.append((t, bx - side * gap, d))
                a.moves.sort(); b.moves.sort(); tt = t + d
            sfx = "_r" if side > 0 else "_l"; sfb = "_l" if side > 0 else "_r"
            gch_ = tp == "give" and a.look.get("char") and b.look.get("char") and os.environ.get("RM_GIVECHAR_OLD") != "1"
            gpf_ = tp == "gunpoint" and tt == t and os.environ.get("RM_PAIRFACE_OLD") != "1"
            # 16. 12. (tempelhof78 rows 3, 66, 76, jumps "outline changed 6.6-7.5 %" on the cue): a's face beat and the gunpoint pose
            # beat (which carries the same face) fell on one instant and the arm snapped; the pose beat now turns him alone, b keeps
            # her face beat. RM_PAIRFACE_OLD=1 = both beats, as before
            if not (gch_ and tt == t):
                if not gpf_: a.beats.append(dict(t=t, face=fa))
                b.beats.append(dict(t=t, face=fb))
            if gch_:
                # 10. 12. (audit 4a, deal recipe): rm-char figures. 'hold' is their box-on-the-forearms pose and the thing was drawn at
                # the old rig's hand points (it floated at the chest). Now it sits in a's near hand (offered forward), travels on a's
                # reach to where both hands meet, and stays in b's near hand (draw_interactions)
                pr_a, pr_b = ("present", "present_left") if side > 0 else ("present_left", "present")
                if os.environ.get("RM_GIVESTART_OLD") == "1": a.beats.append(dict(t=self.t0, pose=pr_a))  # from the shot's start (a move cut short by the reach jumped 9.9 %)
                else: a.base["pose"] = pr_a  # 16. 12. (tempelhof78 row 47, jumps "outline changed 1.8 %" at frame 3): a beat AT the cut
                # blended from idle to the offering arm in the first frames; now he holds it out from the cut (no blend). RM_GIVESTART_OLD=1 = the beat
                # the turn toward the other goes with the reach in one beat (two beats .15 s apart snapped the first one: 4.4 %)
                a.beats.append(dict(t=tt, pose="reach" + sfx, face=fa)); b.beats.append(dict(t=tt + .15, pose="reach" + sfb, face=fb))
                a.beats.append(dict(t=tt + 1.0, pose="idle")); b.beats.append(dict(t=tt + 1.0, pose=pr_b))
                it["tt"] = tt; it["char"] = True; self.events.append(("pop", tt + .55))
            elif tp == "give":
                a.beats.append(dict(t=t - .01 if tt == t else self.t0, pose="hold"))
                a.beats.append(dict(t=tt, pose="reach" + sfx)); b.beats.append(dict(t=tt + .15, pose="reach" + sfb))
                a.beats.append(dict(t=tt + 1.0, pose="idle")); b.beats.append(dict(t=tt + 1.0, pose="hold"))
                it["tt"] = tt; self.events.append(("pop", tt + .55))
            elif tp == "hug":
                for x_, s2 in ((a, sfx), (b, sfb)): x_.beats.append(dict(t=tt - _IB, pose="embrace" + s2, emotion=it.get("emotion", "relieved")))  # 11. 12. (B3): the pose beat lands at tt, with the face beat - the 0.1 s lead made the face beat cut the pose blend short (the hand teleported 133-136 px in 1 frame)
                if it.get("until"):
                    u = self.cue(it["until"]); a.beats.append(dict(t=u, pose="idle", emotion="smile")); b.beats.append(dict(t=u, pose="idle", emotion="smile"))
            elif tp == "shoulder":
                low = "_low" if (b.d.get("sit") and not a.d.get("sit")) else ""  # seated partner: hand lower, on the shoulder (not the face)
                if a.look.get("char") and os.environ.get("RM_SHOULDERCHAR_OLD") != "1": low = "_low"  # 14. 12. (b59 rows 47, 79): on an rm-char figure the high pose is a straight arm raised over the partner's head (read as a salute); the low one lands on the shoulder
                if tt == t and not _IB and os.environ.get("RM_SHOULDERCHAR_OLD") != "1":  # 14. 12. (b59 rows 47, 79): standing close, nobody walks, so the face beat and the pose beat fell on one instant and the arm jumped 6 % of the figure in one frame: one beat carries both
                    a.beats[:] = [q_ for q_ in a.beats if not (q_.get("t") == t and "pose" not in q_ and q_.get("face") == fa)]
                    a.beats.append(dict(t=tt, pose="shoulder" + low + sfx, emotion=it.get("emotion", "calm"), face=fa))
                else: a.beats.append(dict(t=tt - _IB, pose="shoulder" + low + sfx, emotion=it.get("emotion", "calm")))  # 11. 12. (B4): the pose beat lands at tt, with the face beat - the 0.1 s lead made the face beat cut the pose blend short (the arm appeared on the shoulder with no reach)
                if it.get("until"): a.beats.append(dict(t=self.cue(it["until"]), pose="idle"))
            elif tp == "gunpoint":  # 15. 12. (Tempelhof 78, sentence 2): a holds his pistol at b's head; b freezes, scared
                a.beats.append(dict(t=tt, pose="aimhead" + sfx, emotion=it.get("emotion", "angry"), face=fa))
                b.beats.append(dict(t=tt + .2, emotion="scared"))
                if it.get("until"): a.beats.append(dict(t=self.cue(it["until"]), pose="aimhead" + sfx))
            elif tp == "hands":
                a.beats.append(dict(t=tt - .1, pose="hand" + sfx)); b.beats.append(dict(t=tt - .1, pose="hand" + sfb))
                if it.get("until"):
                    u = self.cue(it["until"]); a.beats.append(dict(t=u, pose="idle")); b.beats.append(dict(t=u, pose="idle"))
            self.inter.append(it)
        for a in acts.values(): a.beats.sort(key=lambda b: b["t"])

    def hand_pt(self, a, side, low=False):
        """Screen point of an actor's reaching hand toward side (+1 right, -1 left)."""
        v2 = is_v2(a.look); hx = (188 if v2 else 222) if not low else (150 if v2 else 176)
        hy = (-276 * (1.35 if v2 else 1) + 0) if not low else -186
        if v2: hy = SHOULDER[1] + (hy - SHOULDER[1]) + SH2
        return a.cur_x + side * hx * a.s, a.cur_y + hy * a.s

    def chest_pt(self, a):
        return a.cur_x + a.face_now * 20 * a.s, a.cur_y + (head_cy(a.look) + (230 if is_v2(a.look) else 170)) * a.s

    def draw_interactions(self, c, t):
        acts = {a.d["id"]: a for a in self.actors}
        for it in getattr(self, "inter", []):
            if it["type"] != "give": continue
            a, b = acts[it["a"]], acts[it["b"]]; side = 1 if b.cur_x > a.cur_x else -1; tt = it["tt"]
            if it.get("char"):  # 10. 12.: in the drawn offering hands (charfmt.hand_at, recorded this frame); handed over while both hands
                # are out (tt + .55 .. tt + .95, a's reach peaks, b's has arrived)
                from . import charfmt as _CFg
                ia_ = 1 if side > 0 else 0  # the reaching / offering arm: reach_r, present = arms[1]; reach_l, present_left = arms[0]
                def hq_(ac_, i_):  # the hands this actor recorded when it was drawn just now (hand_at's frame token belongs to the last figure)
                    return next((h_['pos'] for h_ in (_CFg.HANDS.get(id(ac_.look)) or []) if h_.get('idx') == i_), None)
                qa_ = hq_(a, ia_); qb_ = hq_(b, 1 - ia_)
                if qa_ is None or qb_ is None: qa_, qb_ = self.chest_pt(a), self.chest_pt(b)
                w_ = ease(K(t, tt + .55, .4)); p = tuple(lerp(qa_[i], qb_[i], w_) for i in (0, 1))
                draw_prop(c, it.get("prop", "tea"), p[0], p[1] + 40 * (a.s + b.s) / 2, .24 * (a.s + b.s) / 2, t, held=True); continue
            pa = self.chest_pt(a); pb = self.chest_pt(b); ha = self.hand_pt(a, side); hb = self.hand_pt(b, -side)
            meet = ((ha[0] + hb[0]) / 2, (ha[1] + hb[1]) / 2)
            if t < tt: p = pa
            elif t < tt + .45: p = tuple(lerp(pa[i], ha[i], ease(K(t, tt, .45))) for i in (0, 1))
            elif t < tt + .8: p = tuple(lerp(ha[i], meet[i], ease(K(t, tt + .45, .35))) for i in (0, 1))
            elif t < tt + 1.0: p = meet
            else: p = tuple(lerp(meet[i], pb[i], ease(K(t, tt + 1.0, .45))) for i in (0, 1))
            draw_prop(c, it.get("prop", "tea"), p[0], p[1], .24 * (a.s + b.s) / 2, t)

    MAX_EMPTY = 1.5  # Mental Tips rule: a graphics shot never shows an empty screen longer than this

    def early(self, t, what):
        if t - self.t0 > self.MAX_EMPTY:
            self.tl.warn.append(f"shot {self.sh.get('k')}: {what} at +{t - self.t0:.1f}s -> moved to +1.0s (empty screen max {self.MAX_EMPTY}s)")
            return self.t0 + 1.0
        return t

    def cue(self, at, default=0.0):
        return self.tl.cue(self.sh, at, default * (self.t1 - self.t0) if default <= 1 else default)

    def mouth(self, t): return self.env.mouth(t)

    def letter_at(self, t):
        """28. 11.: the letter being spoken at output time t (from the word timing) - for mouth shapes by sound."""
        W_ = getattr(self, "_words", None)
        if W_ is None:
            W_ = []
            try:
                for i in (self.sh.get("sents") or []):
                    for w in self.tl.S[i]["words"]: W_.append((self.tl.out(w["t"]), w.get("n") or w["w"].lower()))
            except Exception: W_ = []
            W_.sort(); self._words = W_
        for j, (tw, n) in enumerate(W_):
            te = min(W_[j + 1][0] if j + 1 < len(W_) else tw + .5, tw + .09 * max(2, len(n)) + .1)
            if tw <= t < te and n:
                return n[min(len(n) - 1, int((t - tw) / max(.01, te - tw) * len(n)))]
        return None

    # --- background + light caching
    def set_opts(self, **kw):
        """Options for a set function: the shot spec + time + story-level grain (+ graphics theme for backdrops)."""
        o = dict(self.spec); o["time"] = self.time; o["time_word"] = self.time_word; o.setdefault("grain", self.tl.story.get("grain", True)); o["shot_t0"] = getattr(self, "t0", 0.0); o.update(kw); return o

    def gfx_opts(self, floor):
        """Backdrop options for graphics shots: a theme (LK.THEMES) unless the shot sets its own plain \"color\"."""
        if self.spec.get("color"): return dict(color=self.spec["color"], floor=floor, grain=self.tl.story.get("grain", True))
        self.th = LK.theme(self); return dict(theme=LK.theme_name(self), floor=floor, grain=self.tl.story.get("grain", True))

    th = None

    def thm(self): return self.th or LK.THEMES["paper"]

    def build_bg(self, c):  # override for non-set shots
        self.info = self._call_set(self.setname or "void", c, self.set_opts())

    def _call_set(self, name, c, o):
        """15. 12. 2026 (his 22:09): story "set_soft" (px radius, true = 16; shot "set_soft" overrides, 0 = off) draws the
        set with rounded corners on every kit fill and stroke (kit.SOFT). Not for void / black. RM_SOFTSET_OLD=1 = off."""
        r = self.spec.get("set_soft", self.tl.story.get("set_soft", 0))
        r = 16.0 if r is True else float(r or 0)
        if name in ("void", "black") or os.environ.get("RM_SOFTSET_OLD") == "1": r = 0.0
        SOFT[0] = r
        if r > 0 and os.environ.get("RM_SOFTFILL_OLD") != "1":  # 15. 12.: keep even-odd holes (windows) under set_soft
            from .softline import SoftCanvas
            c = SoftCanvas(c)
        # 15. 12. (his 22:36 "jenom tu tloušťku trochu měnit"): story / shot "set_line_var" (share, true = .22) = the set's
        # kit.ink lines change thickness a little along their length (engine/softline.py). RM_LINEVAR_OLD=1 = off.
        lv = self.spec.get("set_line_var", self.tl.story.get("set_line_var", 0)); lv = .22 if lv is True else float(lv or 0)
        if name in ("void", "black") or os.environ.get("RM_LINEVAR_OLD") == "1": lv = 0.0
        if lv > 0:
            from .softline import LineCanvas
            INKS[0] = {}; c = LineCanvas(c, lv, INKS[0])
        try: return SETS[name](c, o)
        finally: SOFT[0] = 0.0; INKS[0] = None

    def prepare(self):
        """Cache the static background, the light map (multiply) and the glow map (add) for the whole shot."""
        PW, PH = W + 2 * PADX, H + 2 * PADY
        a, surf = np_surface(PW, PH); c = surf.getCanvas(); c.clear(C((0, 0, 0))); c.save(); c.translate(PADX, PADY); self.build_bg(c); c.restore()
        self.depth_bg(a)
        self.bg = np_image(a); info = self.info or {}; self.glow = None
        if info.get("ambient") and info.get("lights") is not None and self.light_on():
            m, ms = np_surface(PW, PH); mc = ms.getCanvas(); mc.clear(C((255, 255, 255))); mc.save(); mc.translate(PADX, PADY)
            night(mc, info["lights"] + self.extra_lights(), info["ambient"]); mc.restore(); self.mask = np_image(m)
            if HOOKS.get("bg_lit"): HOOKS["bg_lit"](self, a, m); self.bg = np_image(a)
        self.atmo = Atmosphere(self.spec, info)
        bulbs = list(info.get("bulbs", [])) + self.extra_glow()
        if bulbs:
            g, gs = np_surface(PW, PH); gc = gs.getCanvas(); gc.clear(C((0, 0, 0))); gc.save(); gc.translate(PADX, PADY)
            for b in bulbs: add_light(gc, *b)
            gc.restore(); self.glow = np_image(g)
        # bake the lighting into the background once (the per-frame path then lights only the character layer)
        self.lit = None; self.mask_a = m if self.mask is not None else None; self.glow_a = g if self.glow is not None else None
        if (self.mask is not None or self.glow is not None) and type(self).world is Shot.world:
            x = a[..., :3].astype(np.uint16)
            if self.mask is not None: x *= m[..., :3]; x += 127; x //= 255
            if self.glow is not None: x += g[..., :3]; np.minimum(x, 255, out=x)
            la = a.copy(); la[..., :3] = x; del x; self.lit = np_image(la)
        self.prepare_far(a if self.lit is None else la)

    far = None  # 3. 12. (P5): (k, far image, far alpha) of a multiplane set

    def prepare_far(self, plate):
        """3. 12. 2026 (P5): find the far plane of the set (engine/multiplane.py) and bake its extended image."""
        from . import multiplane as MP
        k = MP.k_of(self) if type(self).world is Shot.world and self.setname and self.setname not in ("void", "black", "map") else None
        if k is None: return
        PW, PH = W + 2 * PADX, H + 2 * PADY
        saved = dict(self.__dict__)
        try:
            ka, ks = np_surface(PW, PH); kc = MP.KeyCanvas(ks.getCanvas(), (PW, PH)); kc.clear(C((0, 0, 0)))
            kc.save(); kc.translate(PADX, PADY); self.build_bg(kc); kc.restore()
        except Exception as e:  # a set that does not survive the proxy: no far plane, never a crash
            print(f"multiplane: set {self.setname} skipped ({type(e).__name__}: {e})"); return
        finally:
            self.__dict__.clear(); self.__dict__.update(saved)
        if not kc.hits: return
        al = MP.alpha_of(ka[..., :3]); del ka
        if al.max() < .5: return
        import cv2
        core = cv2.erode((al > .98).astype(np.uint8), np.ones((7, 7), np.uint8)).astype(np.float32)  # colour only from well inside (no ink of the frame / lamp edge)
        al = cv2.GaussianBlur(al, (0, 0), 1.2)
        rgb = MP.fill(plate[..., :3].astype(np.float32), core if core.any() else al)
        fa = np.empty((PH, PW, 4), np.uint8); fa[..., :3] = np.clip(rgb + .5, 0, 255).astype(np.uint8); fa[..., 3] = 255
        self.far = (k, fa, (al * 255 + .5).astype(np.uint8))
        if self.lit is None and self.mask is None and self.glow is None: self.lit = np_image(plate)  # the fast path composites the far plane

    OUTDOOR = ("park", "forest", "street", "skyline", "balcony")

    def depth_bg(self, a):
        """Depth for world shots (story/shot "depth": true by default, number = strength, false = off): the set behind
        the characters is very slightly softened and desaturated (shallow depth of field, characters stay crisp), and
        outdoor sets get aerial haze: the higher (= farther) part of the picture fades toward the sky colour."""
        if self.kind not in ("wide", "walk", "dialogue"): return
        v = self.spec.get("depth", self.tl.story.get("depth", True))
        if v is False or v is None: return
        k = 1.0 if v is True else float(v)
        from scipy.ndimage import gaussian_filter
        info = self.info or {}; x = a[..., :3].astype(np.float32)
        mx_ = x.max(2); w_ = np.clip((70 - mx_) / 70, 0, 1)[..., None] * .42  # line hierarchy: set outlines a warmer, lighter brown than the characters' ink
        warm = np.array([44, 52, 74] if BGR else [74, 52, 44], np.float32); x += (warm - x) * w_; del mx_, w_
        if k > 0: x = gaussian_filter(x, (1.15 * k, 1.15 * k, 0))
        g = x @ (LUM / LUM.sum()); x += (g[..., None] - x) * (.1 * k)  # -10 % saturation
        if info.get("outdoor") or self.setname in self.OUTDOOR:
            H_ = a.shape[0]; fl = (info.get("floor") or 1030) + PADY; hz = fl - 330
            sky = x[PADY + 20:PADY + 220, PADX + 200:PADX + 1720].reshape(-1, 3).mean(0)
            yy = np.arange(H_, dtype=np.float32); w = np.clip(1 - np.abs(yy - (hz + 30)) / 130, 0, 1) ** 1.5  # the far band at the horizon
            w = (w * .3 * k)[:, None, None]; x += (sky - x) * w
        a[..., :3] = np.clip(x + .5, 0, 255).astype(np.uint8)

    def light_on(self): return True
    def extra_lights(self):
        out = []
        for a in self.actors:  # soft hero light, pulled toward the key light so faces stay readable but keep their direction
            k = self.key_light(a.x, a.y + head_cy(a.look) * a.s) if self.char_light() else None
            dx = -k['dir'] * 70 * a.s if k else 0
            out.append(('pool', a.x + dx, a.y + (head_cy(a.look) + 120) * a.s, 330 * a.s, .5 if k else .55))
        return out

    def char_light(self):
        v = self.spec.get("char_light", self.tl.story.get("char_light", True))
        return v is not False

    TIME_RIM = dict(night=('#FFD29A', .5), dusk=('#FFC79E', .42), day=('#FFF3DC', .22))

    def key_mode(self):  # 28. 11.: "key": "high" | "mid" | "low" on the shot, or "key_sections" in the story (like grade_sections)
        if "key" in self.spec and self.spec["key"] in ("high", "mid", "low"): return self.spec["key"]
        st_ = self.tl.story if hasattr(self.tl, "story") else {}; m = st_.get("key", "mid"); k_ = self.sh.get("k", 0)
        for (i0, mm) in st_.get("key_sections", []):
            if k_ >= i0: m = mm
        return m if m in ("high", "mid", "low") else "mid"

    def key_light(self, x, y):
        """Key light for a character at (x, y): side (dir -1 = light from the left), rim colour and strength.
        From the strongest lamp/window pool of the set near the character; close-ups use their glow side."""
        if not self.char_light(): return None
        if getattr(self, '_key', None) is not None and self._key[0] == (round(x / 40), round(y / 40)): return self._key[1]
        info = self.info or {}; best, bx = 0.0, None; src = None
        raw = getattr(self, "_raw_info", None); sx_ = getattr(self, "_scene_x", None)
        if raw is not None and sx_ is not None:  # 28. 11.: closeup / medium / ots take the light of the room where the figure really sits (continuity)
            info = raw; x = sx_; y = getattr(self, "_scene_y", 700)
        for L in (info.get("lights") or []):
            if L[0] in ('pool', 'oval') and len(L) >= 5:
                lx, ly, r, a = L[1], L[2], L[3], L[-1]
                if abs(lx - x) < 60 and abs(ly - y) < 160: continue  # a light right on the character (hero pool) has no side
                d = math.hypot(lx - x, ly - y); sc = a * math.exp(-(d / max(r * 1.6, 1)) ** 2) * (r / 400)
                if sc > best: best, bx = sc, lx
        for b in (info.get("bulbs") or []):
            if len(b) >= 4 and isinstance(b[0], (int, float)):
                d = math.hypot(b[0] - x, b[1] - y); sc = .6 * math.exp(-(d / max(b[2] * 2.2, 1)) ** 2) * (b[2] / 300)
                if sc > best: best, bx = sc, b[0]; src = b[3] if len(b) > 3 and isinstance(b[3], str) else None
        if self.kind in ("closeup", "medium", "ots") and not (raw is not None and sx_ is not None): bx = x - (600 if x > 960 else -420)
        for (wx0, wy0, wx1, wy1) in (info.get("windows") or []) if bx is None else []:
            bx = (wx0 + wx1) / 2; src = '#CFDDEE' if self.time == 'day' else '#9FB0D0'  # a window: cool light
        d = -1 if bx is None or bx < x else 1
        rimc, ra = self.TIME_RIM.get(self.time, self.TIME_RIM['night'])
        if src is None: src = '#FFE2B0' if self.time != 'day' else '#FFF0D8'
        k = dict(dir=d, src=src, rim=rimc, rim_a=ra * float(self.spec.get("rim", self.tl.story.get("rim", 1.0))),
                 two_tone=self.spec.get("two_tone", self.tl.story.get("two_tone", True)) is not False,  # look v5 (26. 11. 2026)
                 outline=float(self.spec.get("outline", self.tl.story.get("outline", 2.4)) or 0))
        self._key = ((round(x / 40), round(y / 40)), k); return k
    def extra_glow(self): return []

    def draw_bg(self, c): c.drawImage(self.bg, -PADX, -PADY, LINEAR)

    # --- per-frame layers
    bgxf = None  # (tx, ty, scale) when the set is drawn transformed (close-ups)

    def seat(self):
        from .sets import SEATS
        return (self.info or {}).get("seat") or SEATS.get(self.setname, 905)

    def atmo_back(self, c, t):
        on_ = getattr(self, "atmo", None) is not None and self.atmo.active(); bl_ = getattr(self, "blasts", None)
        if not on_ and not bl_: return
        if self.bgxf: c.save(); c.translate(self.bgxf[0], self.bgxf[1]); c.scale(self.bgxf[2], self.bgxf[2])
        if on_: self.atmo.back(c, t)
        if bl_:
            from . import blast as _BL; _BL.draw(self, c, t, "back")  # 9. 12.: explosion behind the figures
        if self.bgxf: c.restore()

    def world(self, c, t):
        self.draw_bg(c); self.atmo_back(c, t); self.back_props(c, t); self.draw_layer(c, t)

    def draw_layer(self, c, t):
        """Characters (far to near) then world props; perspective sets interleave both by depth (engine/persp.py)."""
        lay_ = sorted(((getattr(self, "info", None) or {}).get("layers") or ()), key=lambda r: r[0]); k_ = 0  # 2. 12.: set parts at a depth (see persp.py)
        for a in sorted(self.actors, key=lambda a: a.y):
            while k_ < len(lay_) and lay_[k_][0] <= a.y: lay_[k_][1](c, t); k_ += 1
            a.draw(c, t)
        for (_, fn) in lay_[k_:]: fn(c, t)
        self.world_props(c, t)
        fr_ = (getattr(self, "info", None) or {}).get("front")  # 29. 11.: set parts in front of the figures (e.g. a banister they walk behind)
        if fr_: fr_(c, t)

    def back_props(self, c, t):
        """Props with "back": true are drawn behind the characters (e.g. a billboard a character stands in)."""
        from .props import IN_SET as _INS
        ins_ = os.environ.get("RM_INSET_OLD") != "1"
        for p in self.spec.get("props", []):
            if not p.get("back") and not (ins_ and p["icon"] in _INS): continue
            tt = self.cue(p.get("at"), 0); u = K(t, tt, .35)
            xf_ = ins_ and p["icon"] in _INS and self.bgxf  # 18. 12. (petrov83 row 3): a part of the set (the lit СТАРТ panel) moves with the set's close-up transform
            if xf_: c.save(); c.translate(self.bgxf[0], self.bgxf[1]); c.scale(self.bgxf[2], self.bgxf[2])
            if t >= tt: draw_prop(c, p["icon"], p.get("x", 1500), p.get("y", 760), p.get("s", .6) * (back(u, 1.5) if p.get("pop", True) else 1.0), t, rot=p.get("rot", 0), since=t - (self.cue(p["change_at"], 0) if p.get("change_at") is not None else tt) - .35, **{k: v for k, v in p.items() if k not in ("icon", "x", "y", "s", "at", "rot", "change_at", "since", "back")})
            if xf_: c.restore()

    def world_props(self, c, t):
        self.draw_interactions(c, t)
        from .props import IN_SET as _INS
        for p in [q for q in self.spec.get("props", []) if not q.get("back") and not _lit_over(q) and not (q["icon"] in _INS and os.environ.get("RM_INSET_OLD") != "1")]:
            tt = self.cue(p.get("at"), 0); u = K(t, tt, .35)
            if t >= tt: draw_prop(c, p["icon"], p.get("x", 1500), p.get("y", 760), p.get("s", .6) * (back(u, 1.5) if p.get("pop", True) else 1.0), t, rot=p.get("rot", 0), since=t - (self.cue(p["change_at"], 0) if p.get("change_at") is not None else tt) - .35, **{k: v for k, v in p.items() if k not in ("icon", "x", "y", "s", "at", "rot", "change_at", "since")})

    def over(self, c, t):
        for p in [q for q in self.spec.get("props", []) if _lit_over(q)]:  # 14. 12. (b59, his note 07:47): light and blast props are not dimmed by the night mask
            draw_prop(c, p["icon"], p.get("x", 1500), p.get("y", 760), p.get("s", .6), t, rot=p.get("rot", 0), since=t - (self.cue(p["change_at"], 0) if p.get("change_at") is not None else self.cue(p.get("at"), 0)) - .35, **{k: v for k, v in p.items() if k not in ("icon", "x", "y", "s", "at", "rot", "change_at", "since", "back", "pop")})
        if getattr(self, "atmo", None) and self.atmo.kinds: self.atmo.front(c, t)
        if getattr(self, "blasts", None):
            from . import blast as _BL; _BL.draw(self, c, t, "front")  # 9. 12.: flash, glow, near-blast dust over the figures
        for L in self.labels:
            font = MARKER if L.get("font") == "marker" else None; x = L.get("x", self.label_x()); mw = max(400, min(1500, 2 * min(x, W - x) - 140))
            poplabel(c, L["text"], x, L["y"], t - L["t"], L.get("size", 120), colr(L.get("color"), LIME if len(self.labels) < 2 or self.labels.index(L) % 2 else CREAM), L["rot"], font, max_w=mw)
        if self.stamp:
            s = self.stamp; x = s.get("x", self.label_x()); mw = max(400, min(1100, 2 * min(x, W - x) - 260))
            stamp(c, s["text"], x, s.get("y", 640 if self.labels else 420), (t - s["t"]) / .9, s.get("rot", -9), s.get("size", 130), colr(s.get("color"), RED), max_w=mw)
        b = self.spec.get("bubble")
        if b:
            a = self.actor(b.get("who")); tb = self.cue(b.get("at"), .1)
            hx_, hy_ = (a.head if a else (960, 600)); bx = b.get("x", hx_ + (380 if hx_ < 1000 else -380)); by = b.get("y", max(220, hy_ - 260))
            bubble(c, bx, by, b.get("w", 560), b.get("h", 360), t - tb, b.get("text"), b.get("icon"), (hx_ + (60 if bx > hx_ else -60), hy_ - 60), t, b.get("thought", True))

    def screen(self, c, t):
        if self.spec.get("tag"): tag(c, self.spec["tag"], (t - self.t0 - .2) / 1.0)
        lt = self.spec.get("lower_third")
        if lt: lower_third(c, lt["name"], lt.get("sub", ""), t - self.cue(lt.get("at"), .15), lt.get("x", 90), lt.get("y", 930))
        if self.spec.get("ontext"):  # 13. 12.: text over the scene from the shot list's `text` column (engine/ontext.py, RM_TEXT_OLD=1 = none)
            from . import ontext as _OT
            if not _OT.OFF: _OT.draw(c, self.spec["ontext"], t, self.t1, lambda at, d: self.tl.cue(self.sh, at, d), self.label_x(), self.spec.get("carry_out", ()))
        if self.spec.get("ontext_in"):  # 14. 12.: texts carried over the cut from the shot before (ontext.carry)
            from . import ontext as _OT
            if not _OT.OFF: _OT.draw_in(c, self.spec["ontext_in"], t, self.label_x())

    def label_x(self):
        xs = [a.x for a in self.actors]
        if not xs: return 1420
        return 1440 if sum(xs) / len(xs) < 960 else 480

    def actor(self, id_):
        for a in self.actors:
            if a.d["id"] == id_: return a
        return self.actors[0] if self.actors else None

    def camera(self, u):
        mv = self.cam.get("move") if isinstance(self.cam, dict) else None
        z = self.cam.get("zoom", [1.0, self.default_zoom() if getattr(self, "auto_push", True) else 1.0]); f = self.cam.get("focus", [[960, 545], [960, 545]])
        if mv:  # cinematic presets (all slow and eased: no shake)
            a = self.actors[0] if self.actors else None; hx, hy = (a.head if a else (960, 545))
            z, f = dict(push=([1.0, 1.12], [[960, 545], [960, 545]]), pull=([1.14, 1.0], [[960, 545], [960, 545]]),
                        pan_left=([1.14, 1.14], [[1080, 545], [840, 545]]), pan_right=([1.14, 1.14], [[840, 545], [1080, 545]]),
                        rise=([1.1, 1.1], [[960, 640], [960, 470]]), sink=([1.1, 1.1], [[960, 470], [960, 640]]),
                        push_face=([1.0, 1.55], [[960, 545], [hx, hy + 60]]), pull_face=([1.55, 1.0], [[hx, hy + 60], [960, 545]]),
                        slow=([1.0, 1.05], [[960, 545], [960, 545]]),
                        push_soft=([1.0, 1.12], [[960, 545], [hx, hy + 80]])).get(mv, (z, f))  # 28. 11.: slow emotional push toward the face
        if isinstance(f[0], (int, float)): f = [f, f]
        e = ease(u); zz, fx, fy = lerp(z[0], z[1], e), lerp(f[0][0], f[1][0], e), lerp(f[0][1], f[1][1], e); rot = self.cam.get("rot", 0) * (e - .5)
        if self.cam.get("keys"): zz, fx, fy, rot = self._cam_keys(self.cam_t(u))  # 3. 12. (P3): any number of camera keys on words
        if self.drift:  # a very slow floating drift (period ~13 s, a few px): makes holds feel alive without shaking
            tt = self.t0 + u * (self.t1 - self.t0); fx += 5 * math.sin(tt * .48); fy += 3.5 * math.sin(tt * .37 + 1); zz *= 1 + .004 * math.sin(tt * .3)
        hh = self.cam.get("handheld")
        if hh:  # 3. 12. (P3): hand-held camera (profile: fear / POV only) - deterministic, a few px, eased in and out
            dx_, dy_, dz_, dr_ = _CAMX.handheld(self, hh, self.cam_t(u)); fx += dx_ / zz; fy += dy_ / zz; zz *= 1 + dz_; rot += dr_
        return zz, fx, fy, rot

    def cam_t(self, u):
        """3. 12. (P3): camera u (0..1 over the shot's frames) -> output time."""
        return self.f0 / FPS + u * max(0, self.f1 - self.f0 - 1) / FPS

    def _cam_keys(self, t):
        if not hasattr(self, "_ck"): self._ck = _CAMX.keys(self)
        return _CAMX.keys_at(self, self._ck, t)

    def vertigo(self, t):
        """3. 12. (P3): (m, anchor x, anchor y): the room behind the subject scales by m around the subject's head, the
        subject keeps its size (dolly zoom). m = 1 = none."""
        v = self.cam.get("vertigo") if isinstance(self.cam, dict) else None
        if not v: return 1.0, 0.0, 0.0
        if not hasattr(self, "_vt"): self._vt = _CAMX.vertigo_setup(self, v)
        return _CAMX.vertigo_at(self, self._vt, t)

    def default_zoom(self): return 1.07

    def sfx_events(self):
        ev = self.events + [(n, t) for n, t in self.extra_sfx]
        st_ = self.tl.story if hasattr(self.tl, "story") else {}; nm = self.spec.get("steps", st_.get("auto_steps"))
        if nm and self.kind == "wide":  # 28. 11.: a footstep sound on every foot contact of an acted walk (foley in sync with the picture)
            for a in self.actors:
                for g in (a.acts or ()):
                    if g["do"] == "walk":
                        tw = g.get("tw", 0.0); ta_, tb_ = g["t0"] + tw, g["t1"]
                        st_px = None
                        if a.look.get("char") and os.environ.get("RM_WALKSPEED_OLD") != "1":  # 8. 12.: a charfmt figure steps every half of its drawn stride (the old rig's 156.4 px gave ~40 % too many footsteps)
                            from . import body as _BD, kit as _KT
                            st_px = .5 * _BD.stride(getattr(a, "_stride0", 1.0) * _MOT.char_stride()) * a.s * _KT.fig_px(a.look) / _BD.H
                        for tt in _MOT.step_times(ta_, tb_ - ta_, abs(g["x1"] - g["x0"]), a.s * getattr(a, "_stride0", 1.0), st_px):
                            # 29. 11. (user: footsteps spill into the next shot): only inside this shot and while the walker is on screen
                            xx = g["x0"] + (g["x1"] - g["x0"]) * min(1.0, max(0.0, (tt - ta_) / max(.01, tb_ - ta_)))
                            from . import locomotion as _LOC
                            if not _LOC.old(): xx = _LOC.at(a, tt, a.act_state(tt), _LOC.story_emotion(a, tt))["x"]  # 7. 12. (audit P4): where the body really is
                            if tt < self.t1 - .25 and -60 < xx < 1980: ev.append((nm, tt))
        return ev


# ---------------------------------------------------------------- kinds
class Wide(Shot):
    kind = "wide"

    def __init__(self, *a):
        super().__init__(*a); self.setname = self.setname or "office"
        floor = {"office": 1024, "home": 1030, "street": 1000, "skyline": 1000, "board": 1060, "void": 1010,
                 "bedroom": 1030, "kitchen": 1066, "park": 1030, **LK.FLOORS}.get(self.setname, 1010)
        chars = self.spec.get("chars", [])
        default_x = {1: [1000], 2: [700, 1250], 3: [520, 960, 1400]}.get(len(chars), [300 + i * 300 for i in range(len(chars))])
        for i, d in enumerate(chars):
            x = default_x[i] if i < len(default_x) else 960; face = .7 if x < 960 else -.7
            if len(chars) == 1: face = d.get("face", -.3)
            if d.get("sit") and "x" not in d and len(chars) == 1:  # 27. 11.: a lone sitter goes onto the set's own seat (sofa, bed, bench, cafe chair)
                from .sets import SEAT_SPANS
                sp_ = SEAT_SPANS.get(self.setname, [])
                if sp_ and not any(a_ <= x <= b_ for (a_, b_) in sp_):
                    a_, b_ = min(sp_, key=lambda r_: min(abs(x - r_[0]), abs(x - r_[1])))
                    x = (a_ + b_) / 2 if b_ - a_ < 300 else min(max(x, a_ + 150), b_ - 150)
            if d.get("sit") and "face" not in d and not d.get("sit_pose"): face = .65 if d.get("x", x) < 960 else -.65  # 27. 11.: a 3/4 turn shows the thighs on the seat (front-on sitting read as standing)
            self.actors.append(Actor(self, d, x, d.get("y", floor), d.get("s", 1.0), face))
            if d.get("enter") or d.get("walk"): self.events.append(("steps", self.t0))
        if self.spec.get("interact"): self.setup_interactions()
        for a in self.actors:
            for (tm, _, d_) in a.moves: self.events.append(("steps_n", (tm, d_)))


PRONE_UP = .07  # 12. 12.: a prone figure's chest rests on the floor - the laid-down drawing is raised by this share of its height


class Walk(Wide):
    kind = "walk"

    def __init__(self, sh, tl, cast, env):
        sh["spec"].setdefault("set", "street")
        for d in sh["spec"].get("chars", []):
            if d.get("acts") and os.environ.get("RM_ACROSS_OLD") != "1": continue  # 9. 12.: a recipe "across" walks by acts (no snap to the front at the end)
            d.setdefault("walk", [80, 1700])
        super().__init__(sh, tl, cast, env)


class Closeup(Shot):
    kind = "closeup"; vig = .6

    def __init__(self, *a):
        super().__init__(*a); self.setname = self.setname or "office"
        side = self.spec.get("side", "left"); x = self.spec.get("cx", 840 if side == "left" else 1080); face = .72 if side == "left" else -.72
        d = {k: v for k, v in self.spec.items() if k not in ("s", "x", "y", "labels", "props", "stamp", "beats")}
        d["id"] = self.spec["who"]; d["beats"] = []
        d.setdefault("talk", self.spec.get("talk")); d.setdefault("x", x)
        v2 = is_v2(self.cast[d["id"]]); cs = self.spec.get("cs", 2.55 if v2 else 2.15)  # v2: smaller head -> bigger scale, same framing
        self.actors.append(Actor(self, d, x, 480 - head_cy(self.cast[d["id"]]) * cs if v2 else 1390, cs, d.get("face", face))); self.dark_ok = False
        if self.kind == "closeup": self._fit_char(self.actors[-1])

    def _fit_char(self, a):
        """7. 12.: a full-body charfmt figure in a closeup / medium / ots gets the bust's head size and place (charfmt.frame_fit)."""
        if self.spec.get("char_frame") is False or a.d.get("s") is not None: return
        from . import charfmt as _CFF
        r_ = _CFF.frame_fit(a.look, a.s, a.y)
        if r_ is None: return
        a.s, a.y = r_; a.floor = a.y

    def build_bg(self, c):
        self.bgxf = (-900 if self.spec.get("side", "left") == "right" else -1500, -200, 1.5)
        blur_begin(c, self.spec.get("bg_blur", 13)); c.save(); c.translate(self.bgxf[0], self.bgxf[1]); c.scale(1.5, 1.5)
        info = self._call_set(self.setname, c, self.set_opts()); c.restore(); c.restore()
        if info.get("ambient"): night(c, [('pool', 960, 520, 900, .55)], info["ambient"] if self.time != "day" else '#E8E2DA')
        self._raw_info = info; self._scene_place()
        self.info = dict(info, lights=None, bulbs=[])

    def _scene_place(self):  # 28. 11.: where does "who" sit in the wide shot of the same set (for light continuity)?
        who = str(self.spec.get("who", "")).split("_")[0]; self._scene_x = self.spec.get("scene_x")
        if self._scene_x is None:
            shots_ = self.tl.story.get("shots", []); k_ = self.sh.get("k", 0)
            for j in list(range(k_ - 1, -1, -1)) + list(range(k_ + 1, len(shots_))):
                sp = shots_[j]
                if sp.get("set") == self.setname and sp.get("kind", "wide") == "wide":
                    for c_ in sp.get("chars", []):
                        if isinstance(c_, dict) and str(c_.get("id", "")).split("_")[0] == who: self._scene_x = float(c_.get("x", 960)); break
                if self._scene_x is not None: break
        self._scene_y = 760

    def extra_glow(self):
        a = self.actors[0]; k = self.key_light(a.x, 500)
        d = k["dir"] if k else (-1 if a.x > 960 else 1); col = (k or {}).get("src", '#FFD98A')
        return [(a.x + d * (520 if self.kind != "closeup" else 600), 380, 700, col, 36 if self.night else 18)]

    def default_zoom(self): return 1.05


class Pov(Wide):
    """28. 11. 2026: point of view - what the character sees. No figure of the viewer; the camera sits closer (zoom ~1.25)
    on "look": [x, y], breathes a little (hand-held, slow), stronger vignette. Use right after a shot where the character looks."""
    kind = "pov"; vig = .85

    def camera(self, u):
        lx, ly = self.spec.get("look", [960, 560]); z0 = float(self.spec.get("zoom", 1.25)); t = u * max(.1, (self.f1 - self.f0) / FPS)
        lks = self.spec.get("looks") if os.environ.get("RM_OTSPOV_OLD") != "1" else None
        if lks:  # 12. 12. (Hranice lacks 1): the eye line moves to each thing on its cue word, 0.9 s eased
            tt = self.t0 + u * (self.t1 - self.t0)
            for q in lks:
                tq = self.cue(q.get("at"), 0.0)
                if tt < tq: break
                f_ = ease(min(1.0, (tt - tq) / .9)); lx, ly = lerp(lx, q["look"][0], f_), lerp(ly, q["look"][1], f_)
        locked = lks is not None and (self.tl.story.get("camera") or {}).get("auto_push") is False  # his 15:27: no automatic push
        z = z0 + (0.0 if locked else .03 * ease(u)); fx = lx + 6 * math.sin(t * .9) + 3 * math.sin(t * 2.3); fy = ly + 4 * math.sin(t * .7 + 1.0); r = .25 * math.sin(t * .6)
        hh = self.cam.get("handheld") if isinstance(self.cam, dict) else None
        if hh:  # 3. 12. (P3): a hand-held POV on top of the slow breathing
            dx_, dy_, dz_, dr_ = _CAMX.handheld(self, hh, self.cam_t(u)); fx += dx_ / z; fy += dy_ / z; z *= 1 + dz_; r += dr_
        return z, fx, fy, r


class Medium(Closeup):
    """28. 11. 2026: medium shot - the figure from the waist up, eyes on the upper third, background less magnified."""
    kind = "medium"; vig = .45

    def __init__(self, sh, tl, cast, env):
        sh["spec"].setdefault("cs", 2.05); super().__init__(sh, tl, cast, env)
        a = self.actors[0]
        if is_v2(a.look): a.y = 400 - head_cy(a.look) * a.s
        self._fit_char(a)

    def build_bg(self, c):
        self.bgxf = (-420 if self.spec.get("side", "left") == "right" else -700, -120, 1.22)
        blur_begin(c, self.spec.get("bg_blur", 6)); c.save(); c.translate(self.bgxf[0], self.bgxf[1]); c.scale(1.22, 1.22)
        info = self._call_set(self.setname, c, self.set_opts()); c.restore(); c.restore()
        if info.get("ambient"): night(c, [('pool', 960, 520, 900, .55)], info["ambient"] if self.time != "day" else '#E8E2DA')
        self._raw_info = info; self._scene_place()
        self.info = dict(info, lights=None, bulbs=[])


class OverShoulder(Medium):
    """28. 11. 2026: over-the-shoulder - "who" faces the camera side of the 180 line, "over" is a big dark shoulder +
    back of the head in the foreground at the opposite edge (keeps the 180-degree line: who on side, over on the other)."""
    kind = "ots"

    def __init__(self, sh, tl, cast, env):
        super().__init__(sh, tl, cast, env)
        ov = self.spec.get("over")
        if self.spec.get("solo") and os.environ.get("RM_OTSPOV_OLD") != "1":  # 12. 12. (Hranice lacks 1): over his own shoulder -
            # alone, his back and shoulder big at the named third, the set he faces less blurred behind him
            a = self.actors[0]; a.s *= 1.15; a.y += 150
        elif ov and ov in self.cast:
            a = self.actors[0]; side = self.spec.get("side", "left"); fx = 1740 if side == "left" else 180
            cs2 = a.s * 1.5; lk = self.cast[ov]
            y2 = (560 - head_cy(lk) * cs2) if is_v2(lk) else 1500
            d2 = {"id": ov, "x": fx, "face": -.35 if side == "left" else .35, "view": "back", "beats": [], "emotion": self.spec.get("over_emotion", "neutral")}
            b = Actor(self, d2, fx, y2, cs2, d2["face"]); b.fg_dim = .55; b.is_over = True; self.actors.append(b)
            self._fit_char(b)

    def rack_blur(self, actor, t):
        """28. 11.: focus pull between "who" (far) and "over" (near): "rack": [{"at": word, "to": "over" | "who", "dur": .7}].
        Returns (blur px, dim) for the actor, or None when the shot has no rack."""
        rk = self.spec.get("rack")
        if not rk: return None
        F = 0.0  # 0 = the face (who) is sharp, 1 = the near shoulder (over) is sharp
        for r_ in (rk if isinstance(rk, list) else [rk]):
            t0 = self.cue(r_.get("at")) if r_.get("at") else self.t0
            if t < t0: break
            tgt = 1.0 if r_.get("to", "over") == "over" else 0.0; F = lerp(F, tgt, ease(min(1.0, (t - t0) / float(r_.get("dur", .7)))))
        if getattr(actor, "is_over", False): return (lerp(6.0, 0.0, F), lerp(.55, .1, F))
        return (lerp(0.0, 5.0, F), lerp(0.0, .18, F))


class Title(Shot):
    kind = "title"; card = True

    def build_bg(self, c):
        st_ = self.spec.get("set")
        if st_ and st_ in SETS and st_ != "black" and self.spec.get("lines"):  # 14. 12. (b59): closing lines over a silent scene, dimmed (INSTRUKCE: no black screens, no text-only cards)
            self._call_set(st_, c, self.set_opts()); c.drawRect(skia.Rect(-900, -600, W + 900, H + 600), fp((0, 0, 0), int(255 * float(self.spec.get("dim", .5))))); self.info = {}; return
        SETS["black"](c, {"color": self.spec.get("bg", "#000000")}); self.info = {}

    def world(self, c, t):
        self.draw_bg(c); txt = self.spec.get("text", ""); sub = self.spec.get("sub")
        if self.spec.get("lines"):  # 29. 11.: closing fact card - lines fade in one after another, centred; "foot" = small source line
            L_ = self.spec["lines"]; gap = float(self.spec.get("line_gap", 1.6)); sz = self.spec.get("size", 58); y0 = H / 2 - (len(L_) - 1) * sz * 1.05
            fn_ = None
            if self.spec.get("font") == "oswald":  # 14. 12. (b59 `card` recipe): the channel's Oswald instead of the handwriting face
                from . import ontext as _OTf
                fn_ = _OTf._tf("Oswald-var.ttf")
            for i_, ln in enumerate(L_):
                ta = self.t0 + .4 + i_ * gap
                if t > ta: label(c, ln, W / 2, y0 + i_ * sz * 2.1, fit_size(ln, sz, 1700, fn_), colr(self.spec.get("color"), '#EDE6D6'), font=fn_, align='center', skew=0.0, alpha=K(t, ta, .8))
            ft = self.spec.get("foot")
            if ft and t > self.t0 + .4 + len(L_) * gap: label(c, ft, W / 2, H - 110, fit_size(ft, 30, 1700), '#9A9488', align='center', skew=0.0, alpha=K(t, self.t0 + .4 + len(L_) * gap, .8))
            return
        if self.sh["sents"]:
            a, b = self.tl.sent_span(self.sh["sents"][0]); b = self.tl.sent_span(self.sh["sents"][-1])[1]; t0, d = a, max(.3, b - a - .15)
        else: t0, d = self.t0 + .15, .45
        typed(c, txt, t, t0, d, self.spec.get("size", 140), colr(self.spec.get("color"), '#FFFFFF'), y=H / 2 - (40 if sub else 0))
        if sub and t > t0 + d: label(c, sub, W / 2, H / 2 + 150, fit_size(sub, 64, 1500), GOLD, align='center', skew=-0.1, alpha=K(t, t0 + d, .3))

    def default_zoom(self): return 1.03


class Skyline(Shot):
    kind = "skyline"

    def __init__(self, *a):
        super().__init__(*a); self.setname = "skyline"

    def default_zoom(self): return 1.1


class Table(Shot):
    kind = "table"; vig = .46

    def __init__(self, *a):
        super().__init__(*a); self.setname = "table"; self.dark_ok = False
        self.items = [dict(it, t=self.cue(it.get("at"), .02 + .3 * i)) for i, it in enumerate(self.spec.get("items", [{"type": "newspaper"}]))]
        if self.items: self.items[0]["t"] = self.early(self.items[0]["t"], "first item")
        for it in self.items:
            self.events.append(("paper", it["t"]))
            if it.get("stamp"):
                it["st"] = self.cue(it["stamp"].get("at"), .65); self.events.append(("thud", it["st"]))
                if it["stamp"].get("shake", _cam_profile(self.tl).get("stamp_shake", True)) is not False: self.shakes.append(it["st"])  # 3. 12. (P6)
            if it.get("ring_at") is not None: it["rt"] = self.cue(it["ring_at"]); self.events.append(("scribble", it["rt"]))
        hid = self.spec.get("hand"); self.hand = make_look(self.cast[hid]) if hid in self.cast else make_look({})

    def light_on(self): return False

    def world(self, c, t):
        self.draw_bg(c); n = len(self.items)
        # slow drift-rotate only the paper layer (a rotated full-frame background is very slow to draw)
        r = self.cam.get("rot", 1.6) * (ease(K(t, self.t0, self.t1 - self.t0)) - .5)
        c.save(); c.translate(960, 540); c.rotate(r); c.translate(-960, -540); self._items(c, t, n); c.restore()

    def _items(self, c, t, n):
        slots = {1: [(760, 545, 4)], 2: [(560, 560, -5), (1300, 520, 6)], 3: [(480, 560, -6), (1000, 520, 4), (1480, 580, -3)]}.get(n, [(400 + i * 360, 540, (-1) ** i * 5) for i in range(n)])
        for i, it in enumerate(self.items):
            if t < it["t"]: continue
            x, y, rot = slots[i % len(slots)]; k = back(K(t, it["t"], .5), 1.3); fromx = -900 if x < 960 else W + 900; px = lerp(fromx, x, k)
            c.save(); c.translate(px, y); c.rotate(rot); sc = it.get("scale", .82 if n > 1 else 1.0); c.scale(sc, sc)
            DOCS[it.get("type", "newspaper")](c, it, t, K(t, it.get("rt", 1e9), .45))
            if it.get("stamp"): stamp(c, it["stamp"]["text"], it["stamp"].get("x", -60), it["stamp"].get("y", 220), (t - it["st"]) / .9, -14, it["stamp"].get("size", 96), colr(it["stamp"].get("color"), RED))
            c.restore()
            if i == 0 and t - it["t"] < 2.2:
                hx_ = px - (480 if fromx < 0 else -480); sv = 1 if fromx < 0 else -1
                sleeve(c, hx_ - 560 * sv, 700, hx_, 640, 170, self.hand['suit'], skin=self.hand['skin'])

    def label_x(self): return 1440 if len(self.items) < 2 else 960

    def default_zoom(self): return 1.08

    def camera(self, u):
        z, fx, fy, r = super().camera(u); return z, fx, fy, 0.0


class Map(Shot):
    kind = "map"; vig = .55

    def __init__(self, *a):
        super().__init__(*a); self.setname = "map"; self.dark_ok = False
        pl = self.spec.get("places", [{"name": "A"}, {"name": "B"}]); n = len(pl)
        for i, p in enumerate(pl):
            p.setdefault("x", 420 + i * (1080 / max(1, n - 1)) if n > 1 else 960); p.setdefault("y", 640 - (i % 2) * 110)
        self.places = pl; self.rt = self.cue(self.spec.get("at"), .15); self.events.append(("whoosh", self.rt))

    def light_on(self): return False

    def world(self, c, t):
        self.draw_bg(c); pl = self.places; dur = max(1.2, min(2.6, (self.t1 - self.rt) * .7)); u = ease(K(t, self.rt, dur)) * (len(pl) - 1)
        for p in pl:
            for k_, a_ in ((46, 30), (28, 60)): c.drawCircle(p["x"], p["y"], k_, fp('#FFD98A', a_))
            circ(c, p["x"], p["y"], 13, '#FFE9A0', LW * .7); label(c, p["name"], p["x"], p["y"] + 90, fit_size(p["name"], 62, 440), CREAM, align='center', stroke=10)
        def arc(P0, P1, f): return lerp(P0["x"], P1["x"], f), lerp(P0["y"], P1["y"], f) - 190 * math.sin(math.pi * f)
        for j in range(len(pl) - 1):
            seg = min(max(u - j, 0), 1)
            for i in range(0, 41, 2):
                if i / 40 <= seg: c.drawCircle(*arc(pl[j], pl[j + 1], i / 40), 7, fp(RED))
        if u > 0 and len(pl) > 1:
            j = min(int(u), len(pl) - 2); self.vehicle(c, arc(pl[j], pl[j + 1], min(u - j, 1)), t)

    def vehicle(self, c, pos, t):
        v = self.spec.get("vehicle", "train"); c.save(); c.translate(pos[0], pos[1] - 34)
        if v == "plane":
            poly(c, [(-70, 0), (60, -10), (80, 0), (60, 10)], '#E8E8F0', LW * .8); poly(c, [(-10, -4), (20, -60), (34, -60), (20, -4)], '#C8242C', LW * .7); poly(c, [(-60, -2), (-50, -34), (-40, -34), (-44, -2)], '#C8242C', LW * .7)
        elif v == "ship":
            poly(c, [(-80, 0), (80, 0), (60, 30), (-60, 30)], '#C8242C', LW * .8); rect(c, -30, -40, 30, 0, '#F4EFE2', LW * .7); rect(c, -8, -66, 8, -40, INK, LW * .5)
        elif v == "car":
            from .props import ICONS
            c.scale(.35, .35); ICONS['car'](c, t, {})
        else:
            rect(c, -60, -34, 40, 20, '#2B2D3C', LW * .8); rect(c, 40, -50, 76, 20, '#C8242C', LW * .8); rect(c, -44, -58, -20, -34, '#2B2D3C', LW * .7)
            for wx in (-36, 6, 54): circ(c, wx, 24, 13, '#D0A548', LW * .6)
            for i in range(3): c.drawCircle(-34 - i * 26 - (t * 40 % 26), -76 - i * 16, 14 + i * 5, fp('#C9D4FF', 90 - i * 25))
        c.restore()

    def default_zoom(self): return 1.06


class Chart(Shot):
    kind = "chart"; vig = .5

    def __init__(self, *a):
        super().__init__(*a); self.setname = "board"; self.time = self.spec.get("time", "day"); self.night = False
        self.ch = self.spec.get("chart", {}); self.ct = self.cue(self.ch.get("at"), .08)
        if self.spec.get("who"):
            d = dict(id=self.spec["who"], x=140, face=.7, pose=self.spec.get("pose", "point"), emotion=self.spec.get("emotion", "confident"))
            self.actors.append(Actor(self, d, 140, 1060, .95, .7))
        self.events.append(("tick", self.ct))

    def world(self, c, t):
        super().world(c, t); x0, y0, x1, y1 = self.info["board"]; chalk = self.info["chalk"]
        inkc = '#F4F2E8' if chalk else INK; ch = self.ch; vals = ch.get("values", [1, 2, 3]); labs = ch.get("labels", [""] * len(vals))
        title = ch.get("title", ""); unit = ch.get("unit", ""); suf = ch.get("suffix", "")
        if title: label(c, title, (x0 + x1) / 2, y0 + 86, fit_size(title, 70, x1 - x0 - 120), inkc, font=FONT_HAND, align='center', skew=0)
        gx0, gy0, gx1, gy1 = x0 + 120, y0 + 140, x1 - 80, y1 - 90
        c.drawLine(gx0, gy1, gx1, gy1, ink(5, inkc)); c.drawLine(gx0, gy0, gx0, gy1, ink(5, inkc))
        vmax = max(max(vals), 1e-9) * 1.12; n = len(vals); hi = colr(ch.get("color"), '#FF6F61' if ch.get("trend") == "down" else '#5FCB72')
        if ch.get("type", "bar") == "bar":
            bw = (gx1 - gx0) / n * .56
            for i, v in enumerate(vals):
                u = ease_out(K(t, self.ct + i * .18, .7)); cx = gx0 + (i + .5) * (gx1 - gx0) / n; hgt = (gy1 - gy0) * v / vmax * u
                rect(c, cx - bw / 2, gy1 - hgt, cx + bw / 2, gy1, hi if i == ch.get("highlight", n - 1) else ('#8FB8D8' if not chalk else '#A8C8B8'), LW * .8)
                if u > .05 and ch.get("show_values", True): label(c, f"{unit}{fmt(v * u)}{suf}", cx, gy1 - hgt - 18, fit_size(f"{unit}{fmt(v)}{suf}", 48, bw * 1.6), inkc, align='center', skew=0)
                label(c, str(labs[i]) if i < len(labs) else "", cx, gy1 + 56, fit_size(str(labs[i]) if i < len(labs) else "", 42, bw * 1.8), inkc, align='center', skew=0)
        else:
            u = ease(K(t, self.ct, min(2.4, (self.t1 - self.ct) * .7))); pts = [(gx0 + 30 + i * (gx1 - gx0 - 60) / max(1, n - 1), gy1 - (gy1 - gy0) * v / vmax) for i, v in enumerate(vals)]
            p = skia.Path(); p.moveTo(*pts[0]); last = pts[0]; prev = pts[0]
            for i in range(1, n):
                seg = min(max(u * (n - 1) - (i - 1), 0), 1)
                if seg <= 0: break
                q = (lerp(pts[i - 1][0], pts[i][0], seg), lerp(pts[i - 1][1], pts[i][1], seg)); p.lineTo(*q); prev, last = pts[i - 1], q
            c.drawPath(p, ink(12, hi))
            if u > 0 and n > 1: arrow(c, prev, last, hi, 40)
            for i, (px, py) in enumerate(pts):
                if i < len(labs): label(c, str(labs[i]), px, gy1 + 56, fit_size(str(labs[i]), 42, 200), inkc, align='center', skew=0)

    def default_zoom(self): return 1.05


def fmt(v):
    if abs(v) >= 1e9: return f"{v / 1e9:.1f}B".replace(".0B", "B")
    if abs(v) >= 1e6: return f"{v / 1e6:.1f}M".replace(".0M", "M")
    if abs(v) >= 1e4: return f"{v / 1e3:.0f}K"
    if abs(v - round(v)) < 1e-6 or abs(v) >= 100: return f"{round(v):,}"
    return f"{v:.1f}"


class Counter(Shot):
    kind = "counter"; vig = .5

    def __init__(self, *a):
        super().__init__(*a); self.setname = "void"; self.night = False
        self.v = self.spec.get("value", {"to": 100}); self.ct = self.cue(self.v.get("at"), .1)
        cmp_ = self.spec.get("compare"); self.cmp = dict(cmp_, t=self.cue(cmp_.get("at"), .6)) if cmp_ else None
        self.events += [("tick", self.ct)] + ([("pop", self.cmp["t"])] if self.cmp else [])

    def build_bg(self, c): self.info = SETS["void"](c, self.gfx_opts(False))

    def world(self, c, t):
        self.draw_bg(c); self.atmo_back(c, t); v = self.v; th = self.thm(); u = K(t, self.ct, v.get("dur", 1.3)); u = u if v.get("linear") else ease_out(u)
        if t < self.ct:  # empty-screen rule: show the icon and caption while waiting for the cue word
            if self.ct - self.t0 <= self.MAX_EMPTY or t < self.t0 + .6: return
            k = back(K(t, self.t0 + .6, .4), 1.5)
            if self.spec.get("icon"): LK.icon_plate(c, 300, 540, 175, th, t, self.t0 + .6); draw_prop(c, self.spec["icon"], 300, 560, .9 * k, t, since=0, **self.spec.get("icon_opts", {}))
            cap = self.spec.get("caption")
            if cap: LK.pill(c, cap, 1110 if self.spec.get("icon") else 960, 600, fit_size(cap, 76, 1100 if self.spec.get("icon") else 1300), th, alpha=K(t, self.t0 + .6, .3))
            return
        isint = v.get("int", not v.get("short") and float(v["to"]).is_integer() and float(v.get("from", 0)).is_integer() and abs(v["to"]) < 100)
        nf = (lambda q: str(int(math.floor(q + 1e-6)))) if isint else fmt if v.get("short") else (lambda q: f"{round(q):,}" if abs(v["to"]) >= 100 else f"{q:.1f}".rstrip("0").rstrip("."))
        val = lerp(v.get("from", 0), v["to"], u); txt = f"{v.get('prefix', '')}{nf(val)}{v.get('suffix', '')}"
        cx = 1110 if self.spec.get("icon") else 960  # with an icon on the left the number moves right and gets narrower (no overlap)
        full = f"{v.get('prefix', '')}{nf(v['to'])}{v.get('suffix', '')}"; size = fit_size(full, 240, 1180 if self.spec.get("icon") else 1500, MARKER); pu = pop(K(t, self.ct, .3))
        y = 470 if self.cmp or self.spec.get("caption") else 600
        LK.big_number(c, txt, cx, y, size, colr(v.get("color"), th["number"]), -3, pu)
        if self.spec.get("icon"): LK.icon_plate(c, 300, 540, 175, th, t, self.ct); draw_prop(c, self.spec["icon"], 300, 560, .9 * back(K(t, self.ct, .4), 1.5), t, since=t - self.ct, **self.spec.get("icon_opts", {}))
        cap = self.spec.get("caption")
        if cap: LK.pill(c, cap, cx, y + 150, fit_size(cap, 76, 1100 if self.spec.get("icon") else 1300), th, alpha=K(t, self.ct + .3, .3))
        if self.cmp and t >= self.cmp["t"]:
            k = back(K(t, self.cmp["t"], .35), 1.4); c.save(); c.translate(960, 860); c.scale(k, k); c.rotate(2)
            s_ = self.cmp["text"]; size = fit_size(s_, 70, 1400); w = text_w(s_, size)
            rect(c, -w / 2 - 50, -size, w / 2 + 50, size * .55, '#FFFFFF', LW, r=20); label(c, s_, 0, 0, size, RED, align='center', skew=-0.08)
            c.restore()
            if self.cmp.get("icon"): draw_prop(c, self.cmp["icon"], 1640, 560, .8 * back(K(t, self.cmp["t"], .4), 1.5), t)

    def default_zoom(self): return 1.06


def icon_mood_bg(c, col, motif=None, seed=7, n=14):
    """2. 12. (ep. 4, user: the empty screen behind the thermos - give it colour, a different one each time, from happy to
    sad, and fill the empty space with something that carries the emotion): "bg" = a colour wash over the archive paper
    (lighter in the middle, paper grain still showing), "motif" = faint symbols scattered round the edges, never behind
    the icon: "!" / "?" / "!?" (alarm, doubt), "heart", "sun", "note", "drop" (tears / rain), "dot". A list mixes them."""
    import random as _r
    rr_ = _r.Random(seed)
    c.drawRect(skia.Rect(0, 0, W, H), fp(shade(col, .9), 215)); c.drawCircle(960, 470, 760, fp(shade(col, 1.12), 150, blur=160))
    if not motif: return
    ms_ = motif if isinstance(motif, list) else [motif]; ink_ = shade(col, .62); pts_ = []
    for _ in range(400):
        if len(pts_) >= n: break
        x_, y_ = rr_.uniform(80, W - 80), rr_.uniform(70, H - 70)
        if ((x_ - 960) / 1.25) ** 2 + (y_ - 480) ** 2 < 390 ** 2: continue  # keep the middle (the icon and its label) clean
        if any((x_ - a) ** 2 + (y_ - b) ** 2 < 170 ** 2 for (a, b) in pts_): continue
        pts_.append((x_, y_))
    for k_, (x_, y_) in enumerate(pts_):
        m_ = ms_[k_ % len(ms_)]; sz_ = rr_.uniform(60, 120); rot_ = rr_.uniform(-18, 18); a_ = int(rr_.uniform(70, 120))
        c.save(); c.translate(x_, y_); c.rotate(rot_)
        if m_ in ("!", "?", "!?", "note"):
            tx_ = {"note": "♪"}.get(m_, m_); fn_ = skia.Font(skia.Typeface("DejaVu Sans", skia.FontStyle.Bold()), sz_)
            w_ = fn_.measureText(tx_); c.drawString(tx_, -w_ / 2, sz_ * .35, fn_, fp(ink_, a_))
        elif m_ == "heart":
            p_ = skia.Path(); r_ = sz_ * .28; p_.moveTo(0, r_ * 1.2); p_.cubicTo(-r_ * 2.2, -r_ * .2, -r_ * .9, -r_ * 1.9, 0, -r_ * .6); p_.cubicTo(r_ * .9, -r_ * 1.9, r_ * 2.2, -r_ * .2, 0, r_ * 1.2); p_.close(); c.drawPath(p_, fp(ink_, a_))
        elif m_ == "sun":
            c.drawCircle(0, 0, sz_ * .22, fp(ink_, a_))
            for j_ in range(8): c.rotate(45); c.drawLine(sz_ * .3, 0, sz_ * .45, 0, ink(sz_ * .06, ink_, a_))
        elif m_ == "drop":
            p_ = skia.Path(); r_ = sz_ * .18; p_.moveTo(0, -r_ * 2.2); p_.cubicTo(r_ * .4, -r_ * 1.2, r_ * 1.1, -r_ * .2, r_, r_ * .4); p_.cubicTo(r_ * .9, r_ * 1.5, -r_ * .9, r_ * 1.5, -r_, r_ * .4); p_.cubicTo(-r_ * 1.1, -r_ * .2, -r_ * .4, -r_ * 1.2, 0, -r_ * 2.2); p_.close(); c.drawPath(p_, fp(ink_, a_))
        else: c.drawCircle(0, 0, sz_ * .12, fp(ink_, a_))
        c.restore()


class Icon(Shot):
    kind = "icon"; vig = .5

    def __init__(self, *a):
        super().__init__(*a); self.setname = "void"; self.night = False
        ic = self.spec.get("icons", [{"name": "bulb"}]); n = len(ic); xs = {1: [960], 2: [620, 1300], 3: [460, 960, 1460]}.get(n, [300 + i * 1320 / max(1, n - 1) for i in range(n)])
        self.icons = [dict(d, t=self.cue(d.get("at"), .05 + .25 * i), x=d.get("x", xs[i]), y=d.get("y", 470)) for i, d in enumerate(ic)]
        if self.icons and not self.spec.get("chars"): self.icons[0]["t"] = self.early(self.icons[0]["t"], "first icon")
        self.events += [("pop", d["t"]) for d in self.icons]
        for d in self.spec.get("chars", []): self.actors.append(Actor(self, d, d.get("x", 1650), 1010, d.get("s", .8), d.get("face", -.6)))

    def build_bg(self, c):
        self.info = SETS["void"](c, self.gfx_opts(bool(self.spec.get("chars"))))
        if self.spec.get("bg"): icon_mood_bg(c, self.spec["bg"], self.spec.get("motif"), int(self.spec.get("motif_seed", 7)), self.spec.get("motif_n", 14))

    def world(self, c, t):
        super().world(c, t); th = self.thm()
        for d in self.icons:
            if t < d["t"]: continue
            k = back(K(t, d["t"], .4), 1.6); fl = 8 * math.sin((t - d["t"]) * 2.2); sc = d.get("s", 1.6 if len(self.icons) == 1 else 1.2 if len(self.icons) == 2 else .95)
            if self.spec.get("plate", True) and not d.get("no_plate"): LK.icon_plate(c, d["x"], d["y"] - 10, (225 if len(self.icons) == 1 else 205) * sc, th, t, d["t"])
            draw_prop(c, d["name"], d["x"], d["y"] + fl, sc * k, t, since=t - d["t"], **{x: v for x, v in d.items() if x not in ("name", "x", "y", "s", "at", "t", "label")})
            if d.get("label"):
                s_ = d["label"]; LK.pill(c, s_, d["x"], min(d["y"] + 210 * sc + 90, 868 if self.tl.story.get("captions") else 1010), fit_size(s_, 66, 560 if len(self.icons) < 3 else 440), th, alpha=K(t, d["t"] + .2, .2))

    def label_x(self): return 960 if len(self.icons) > 1 else 1440

    def default_zoom(self): return 1.06


class ListItem(Shot):
    kind = "list"; vig = .5

    def __init__(self, *a):
        super().__init__(*a); self.setname = "void"; self.night = False
        if self.spec.get("who"):
            d = dict(id=self.spec["who"], emotion=self.spec.get("emotion", "confident"), pose=self.spec.get("pose", "explain"), beats=self.spec.get("char_beats", []))
            self.actors.append(Actor(self, d, 1500, 1010, 1.0, -.6))
        self.events.append(("pop", self.t0 + .1))

    def build_bg(self, c): self.info = SETS["void"](c, self.gfx_opts(bool(self.spec.get("who"))))

    def world(self, c, t):
        super().world(c, t); n = self.spec.get("number", 1); txt = self.spec.get("text", ""); th = self.thm()
        cx = 700 if self.actors else 960
        lines0 = wrap(txt, 110, 1000 if self.actors else 1500); sz0 = 110 if len(lines0) <= 2 else 84; lines0 = wrap(txt, sz0, 1000 if self.actors else 1500)
        wmax = max([text_w(l, sz0, FONT_HAND) for l in lines0[:3]] or [400]); ca = K(t, self.t0 + .15, .3)
        if ca > 0 and self.spec.get("card", True):
            c.save(); c.translate(cx, 620); kk = back(ca, 1.3); c.scale(kk, kk); c.translate(-cx, -620)
            LK.text_card(c, cx - wmax / 2 - 90, 380, cx + wmax / 2 + 90, 560 + (min(3, len(lines0)) - 1) * sz0 * 1.1 + 110, th); c.restore()
        number_badge(c, n, cx, 300, t - self.t0 - .1, colr(self.spec.get("badge"), GOLD))
        lines = wrap(txt, 110, 1000 if self.actors else 1500)
        size = 110 if len(lines) <= 2 else 84; lines = wrap(txt, size, 1000 if self.actors else 1500)
        for i, ln in enumerate(lines[:3]):
            a = K(t, self.t0 + .35 + i * .15, .25); label(c, ln, cx, 560 + i * size * 1.1, size, th["text"] if self.spec.get("card", True) else INK, font=FONT_HAND, align='center', skew=0, alpha=a)
        u = K(t, self.t0 + .5, .5)
        if u > 0 and lines:
            w_ = min(1300, text_w(lines[0], size, FONT_HAND)) * ease(u); y = 560 + (min(3, len(lines)) - 1) * size * 1.1 + 40
            c.drawLine(cx - w_ / 2, y, cx + w_ / 2, y + 6, ink(14, colr(self.spec.get("badge"), GOLD)))

    def default_zoom(self): return 1.05


class Versus(Shot):
    kind = "versus"; vig = .45

    def __init__(self, *a):
        super().__init__(*a); self.setname = "void"; self.night = False
        self.sides = []
        for side, x, face in (("left", 520, .5), ("right", 1400, -.5)):
            d = dict(self.spec.get(side, {})); d.setdefault("x", x); d.setdefault("face", face)
            if d.get("who"):
                d["id"] = d["who"]; self.actors.append(Actor(self, d, x, 1000, d.get("s", 1.0), face))
            self.sides.append(dict(d, t=self.cue(d.get("at"), .05 if side == "left" else .45)))
        if self.sides: self.sides[0]["t"] = self.early(self.sides[0]["t"], "left side")
        self.events += [("pop", s_["t"]) for s_ in self.sides]

    def build_bg(self, c):
        lc, rc = self.spec.get("colors", ['#BFD9F2', '#F6C7B6'])
        LK.versus_bg(c, lc, rc)
        c.drawRect(skia.Rect(-900, 1000, W + 900, H + 700), fp((0, 0, 0), 40)); line(c, -900, 1000, W + 900, 1000, LW)
        if self.tl.story.get("grain", True): LK.grain(c)
        self.info = dict(floor=1000, ambient=None, lights=[], bulbs=[], motes='#FFFFFF')

    def world(self, c, t):
        self.draw_bg(c); self.atmo_back(c, t)
        for a in self.actors:
            side = next(s_ for s_ in self.sides if s_.get("id") == a.d["id"])
            if t >= side["t"] - .05: a.draw(c, t)
        zz = skia.Path(); zz.moveTo(960, -700)
        for i in range(30): zz.lineTo(960 + (24 if i % 2 else -24), -700 + i * 80)
        c.drawPath(zz, ink(LW * 1.4)); u = K(t, self.t0 + .2, .35)
        if u > 0:
            c.save(); c.translate(960, 520); k = back(u, 1.6); c.scale(k, k); circ(c, 0, 0, 92, RED, LW * 1.2); label(c, "VS", 0, 34, 100, '#FFFFFF', font=MARKER, align='center', skew=0); c.restore()
        for s_ in self.sides:
            if s_.get("title"): poplabel(c, s_["title"], s_["x"], 180, t - s_["t"], 100, CREAM if s_["x"] < 960 else LIME, -3 if s_["x"] < 960 else 3)

    def default_zoom(self): return 1.04


class Crowd(Shot):
    kind = "crowd"; vig = .55

    def __init__(self, *a):
        super().__init__(*a); self.setname = self.setname or "void"
        n = int(self.spec.get("count", 21)); r = random.Random(n); palette = ['#3B4660', '#7A5A3C', '#5A6B4A', '#6A4A6A', '#3F5F72', '#8A3A3A', '#C9A04A', '#2F6B9A']
        self.people = []
        rows = 3; per = math.ceil(n / rows)
        for i in range(n):
            row = i // per; x = 160 + (i % per) * (1600 / max(1, per - 1)) + (row % 2) * 40; y = 760 + row * 120; s = .42 + row * .1
            look = make_look(dict(skin=r.choice(list(SKINS)), outfit=r.choice(['suit', 'hoodie', 'tshirt', 'dress']), color=r.choice(palette),
                                  hair=r.choice(['short', 'slick', 'bun', 'long', 'curly', 'bald']), hair_col=r.choice(['#1C1B22', '#6B4A2A', '#C9A04A', '#8A8A92'])))
            self.people.append((x, y, s, look, r.uniform(-.6, .6), r.uniform(0, 6)))
        hid = self.spec.get("highlight"); self.hl = None
        if hid:
            self.hl = dict(t=self.cue(self.spec.get("at"), .5)); mid = len(self.people) // 2 + per // 2
            x, y, s, _, f, ph = self.people[min(mid, n - 1)]; self.people[min(mid, n - 1)] = (x, y, s, self.cast[hid], f, ph); self.hl.update(x=x, y=y, s=s)
            self.events.append(("scribble", self.hl["t"]))

    def build_bg(self, c):
        o = self.set_opts(floor=False)
        if self.setname == "void": o.update(self.gfx_opts(False))
        self.info = self._call_set(self.setname, c, o)

    def world(self, c, t):
        self.draw_bg(c); em = self.spec.get("emotion", "neutral"); e = EMOTIONS.get(em, EMOTIONS["neutral"])
        for (x, y, s, look, f, ph) in self.people:
            draw_char(c, x, y, s, look, face=f, eyes='closed' if blink(t, 2.6, ph) else e[0], mouth=e[1], brow=e[2], brow_tilt=e[3],
                      bob=3 * abs(math.sin(t * 2 + ph)), tilt=2 * math.sin(t * 1.7 + ph), light=-1)
        if self.hl: ring(c, self.hl["x"], self.hl["y"] - 330 * self.hl["s"], 190 * self.hl["s"] + 40, 330 * self.hl["s"] + 40, (t - self.hl["t"]) / .45)

    def light_on(self): return self.time != "day"
    def extra_lights(self): return []


def _lit_over(p):
    """14. 12. (b59): props that are light or a blast (props.LIT_OVER) are drawn in over(), after the set's light mask, so a lamp
    at night is white, not the ambient colour. RM_PROPOVER_OLD=1 = in the world like every other prop."""
    from . import props as _PR
    return p.get("icon") in getattr(_PR, "LIT_OVER", ()) and os.environ.get("RM_PROPOVER_OLD") != "1"


HOOKS = {}  # optional extensions (skia_fx: bg_lit = hatching baked into lit backgrounds)

KINDS = dict(wide=Wide, dialogue=Wide, walk=Walk, closeup=Closeup, medium=Medium, ots=OverShoulder, pov=Pov, title=Title, skyline=Skyline, table=Table, map=Map, chart=Chart,
             counter=Counter, icon=Icon, list=ListItem, versus=Versus, crowd=Crowd)


def build(sh, tl, cast, env):
    k = sh["spec"].get("kind", "wide")
    if k not in KINDS: raise SystemExit(f"shot {sh['k']}: unknown kind '{k}'. Kinds: {', '.join(KINDS)}")
    s = KINDS[k](sh, tl, cast, env); s.prepare(); return s


