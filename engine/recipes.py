"""Shot recipes: story.json shots compiled from approved shot-list rows (8 Dec 2026, Fable workflow design section 7 "hand-written
story.json is the cost centre": scale errors and frozen figures came from typing raw coordinates).

python3 -m engine build <P> [--force] [--dry]
  Reads shotlist.md; every row with a 10th column `recipe` becomes one story.json shot with "sl" = the row ID, "s" = the row's
  sentences, "set" = the row's set, the figures at TRUE SCALE (s from engine/data/sets_scale.json px/m and the cast look,
  default stature 1.72 m) and one act / beat / layer on each cue word of the row (@"word" in the act or changes column, in order).
  Every recipe row is rebuilt on every run (12 Dec, Fable grammar task 3: hand edits to a recipe shot never survive;
  RM_BUILDKEEP_OLD=1 = old: a recipe row whose ID is already in story.json is kept unless --force). Rows without a
  recipe are listed as TODO (write them by hand, references/story-format.md). --dry prints the shots, writes nothing.
python3 -m engine build <P> --keys 1,2,71 [--dry]
  The pilot's keys.json from the same build (<= 12 recipe rows, shot-list order, byte-equal to those story shots); story.json
  is not written. Top level from story.json, else the old keys.json. keys.json carries "_built" (shot list sha); `stills --keys`
  and `animatic --keys` refuse a keys.json that is typed or older than shotlist.md (RM_BUILDKEEP_OLD=1 = no check).
  The story's top level (title, cast, look ...) is kept; a new story.json starts with an empty cast to fill (char-format.md).

Recipe column: `<name> <who>[,<who2>] key=value ...` (values with spaces in double quotes). Recipes:
  works   <who> [x=960] [face=.15] [holding=icon]     lone figure at work / at a decision, near-front (INSTRUKCE facing rule);
          [poses=think,explain,...]                   a face turn + a body action on every cue (10 Dec; RM_RECIPEACT_OLD=1 = face only)
  walk_in <who> [from=left|right] [to=x] [late=1]    walks in from just off the visible edge, crossing it at the cut (9 Dec), and
                                                      stops; turns toward us on the cues (late=1: crosses on cue 1, empty set before)
  across  <who>[,<who2>] [from=left|right] [late=1]   kind "walk": in at the cut and out past the other edge; each next figure
                                                      1.2 s behind (late=1: on cue 1, the next ones on the next cues)
  deal    <a>,<b> [gap=0.8] [cx=960] [hand=icon]      two people 3/4 toward each other, gap metres apart (xa= / xb= pixels win);
                                                      a holds the object (hand=coins); the cues alternate a, b body actions
                                                      (poses=explain,b:reach_l,...)
  sit     <who> [x=960] [to=x]                        walks to x on cue 1, sits on cue 2 (no coats on seated figures: cast look)
  close   <who> [side=left] [poses=...]               closeup, a face turn + a body action on every cue
  act     <who>[,<who2>] clip=cmu:18_10 [from=8 to=15] [x=960] [face=.6] [holding=icon] [speed=1]
          [clip2=cmu:19_10 from2= to2=] [gap=1.2]     the figure plays a library clip (engine/bvh.py) from cue 1: walk, gestures,
          [hand=r|l] [hands=fist|r:fist,l:open]       (11. 12.: hand that holds bottle / cup / handset, hand shapes,
          [turn=0] [depth=0|6]                        the clip's own turning off, size by distance off / camera metres)
          [loop=1]                                    (11. 12.: run mode - the clip's best cycle repeated, walks / runs on)
          [hit=0.56] [inplace=1|<m/s>]                (14. 12.: hit = clip second that lands on the cue word; inplace = an
                                                      in-place walk cycle travels; clip ids mixamo:<Name> - references/mocap-verbs.md)
                                                      head; eyes and mouth from the engine. Two figures: 3/4 toward each other,
                                                      gap metres apart, each its own clip (CMU pairs: 18_xx A + 19_xx B ...).
                                                      Find clips: python3 -m engine mocap-find "angry gestures"
  map     [center=CSSR|lon,lat] [span=km] [names="country:CSSR; city:Prague; text:BAVARIA"] [zoom="FRG:600"]
          [move=iron_curtain|wall] [accent=] [year=] [layers="rivers,graticule"] [order=names,zoom,move]
                                                      paper_map (references/maps.md); one layer per cue word (12. 12.)
  empty   [pops="icon@x,y; icon@x,y"] [weather=..]   no figure (aftermath, closing image): pop i appears on cue i (12. 12.)
  pair    <a>,<b> type=give|hands|hug|shoulder [gap=0.8] [cx=960] [prop=icon]   (12 Dec, task 5) two people, one situation
                                                      (engine interact on cue 1, until the last cue); give needs prop=
  file    [title=".."] [lines="a; b; c"] [strike=2] [verdict=DENIED] [counter="131:LABEL:source"] [clear=1]
                                                      file_doc: title, lines, strike, verdict, counter, page turn on the cues in order;
        [order=counter,title,lines]                   the same layers take the cue words in this order (9 Dec, shot 58)
Any other key=value goes into the shot as is (time=night, view=..., zoom=...), numbers parsed. m=1.65 sets the stature (metres)
of the figures in order (m=1.72,1.65); prop=icon@x places a standing prop on the floor from the start (ladder, table); several with ";", *s = scale (13. 12.: prop="sidecar@1300,1010*0.8; chair@620,1010*0.8", RM_PROPLIST_OLD=1 = one prop). Unknown recipe = ERROR line, the row stays TODO.
"""
import json, os, re, shlex, sys

from .shotlint import parse, _sents



def _mc_extra(kv, sfx, m_):
    """14. 12. (references/mocap-verbs.md): pops hit<sfx> and inplace<sfx> from kv -> mocap keys. hit = the clip second the
    action lands on (a punch connects, the thrown thing leaves the hand) -> "lead" = (hit - from) / speed seconds played before
    the cue word (engine/shots.mc_lead). inplace = 1 / true: an in-place walk cycle travels at the speed its feet imply,
    a number below or above 1 = that many m/s (engine/bvh.add_travel)."""
    out = {}
    if "lead" + sfx in kv: out["lead"] = float(kv.pop("lead" + sfx))
    if "hit" + sfx in kv:
        h_ = float(kv.pop("hit" + sfx)); out["lead"] = round(max(0.0, (h_ - float(m_.get("from", 0.0))) / float(m_.get("speed", 1.0) or 1.0)), 3)
    if "inplace" + sfx in kv:
        v_ = kv.pop("inplace" + sfx)
        if str(v_).lower() not in ("0", "0.0", "false", "no", "off", "none"):
            out["inplace"] = True if str(v_).lower() in ("1", "1.0", "true", "yes", "on") else float(v_)
    # 14. 12. (his "Jj" 20:35): world=lever | chest - a thing in the set the clip's hands work on (engine/mocap_world.py),
    # world_dx = metres in front of the feet, world_hand = r | l (the lever's grip hand)
    if "throw" + sfx in kv:  # 16. 12.: throw=x,y - the held thing leaves the hand on the cue word and flies there (engine/shots._throw_draw)
        tv_ = [float(q) for q in str(kv.pop("throw" + sfx)).split(",")[:2]]
        if len(tv_) == 2: out["throw"] = tv_
    if "muzzle" + sfx in kv: out["muzzle"] = str(kv.pop("muzzle" + sfx))  # 14. 12.: muzzle flash times (engine/muzzle.py)
    if "world" + sfx in kv: out["world"] = str(kv.pop("world" + sfx))
    if "world_dx" + sfx in kv: out["world_dx"] = float(kv.pop("world_dx" + sfx))
    if "world_hand" + sfx in kv: out["world_hand"] = str(kv.pop("world_hand" + sfx))
    if "world_open" + sfx in kv:  # chest: "2.6,4.6,85" = clip seconds the lid starts / ends lifting, degrees
        v_ = kv.pop("world_open" + sfx); out["world_open"] = [float(q) for q in (v_ if isinstance(v_, (list, tuple)) else str(v_).split(","))]
    return out


def _num(v):
    try: return float(v) if re.fullmatch(r"-?\d+(\.\d+)?|-?\.\d+", v) else v
    except Exception: return v


def _cues(r):
    c = [a or b for a, b in re.findall(r'@"([^"]+)"|@(\S+)', r["act"] + " " + r["changes"])]
    if os.environ.get("RM_FRAMECELL_OLD") == "1": return c
    return list(dict.fromkeys(c))  # 12 Dec (Fable grammar task 1): a cue in both act and changes is one cue, act first (row 2 "spark" made two beats)


def _scale(set_, look, m):
    """s for a figure of m metres on this set, or None when the set has no px/m."""
    from .scale import registry
    from .kit import fig_px
    ppm = (registry().get(set_) or {}).get("px_per_m")
    if not ppm: return None
    try: return round(float(m) * float(ppm) / fig_px(look or {}), 3)
    except Exception: return None


def _ppm(set_):
    from .scale import registry
    return (registry().get(set_) or {}).get("px_per_m")


def _fig_m(set_, m):
    """height in px of an m-metre figure on this set (300 px when the set has no scale)"""
    p = _ppm(set_); return float(m) * float(p) if p else 300.0


FLOOR_Y = 1050      # floor line of the side-on sets in sets_scale.json
FIG_SHARE = .55     # the figure fills about this share of the frame height
FG_BY_SET = {"panel_stairwell": "banister", "berlin_stairwell": "banister", "panel_kitchen": "chair_back",
             "berlin_kitchen": "chair_back", "village_room": "chair_back"}


def _depth(sh, set_, m, cam=None):
    """8. 12. (his note 23:48, "vždy"): a recipe's wide shot gets depth instead of a flat side-on plate:
    the camera closer on the figures (figure ~55 % of the frame, slow push), a dark foreground shape on the far side
    (banister / chair back / frame edge, parallax x1.6) and multiplane. Keys typed in the recipe win. RM_DEPTH_OLD=1 = off."""
    from .scale import registry
    ppm = (registry().get(set_) or {}).get("px_per_m")
    if not ppm or not sh.get("chars"): return
    xs = []
    for c in sh["chars"]:
        to = [a["to"] for a in c.get("acts", []) if a.get("do") == "walk" and "to" in a]
        xs.append(float(to[-1] if to else c.get("x", 960)))
    fig = float(m) * float(ppm); spread = max(xs) - min(xs) + .6 * fig
    if cam: z, z1, fx, fy = cam  # 12. 12. (engine/gbuild.py, Fable task 2): size / third / push from the framing cell
    else:
        z = max(1.0, min(1.6, FIG_SHARE * 1080 / fig, .8 * 1920 / max(spread, 1))); z1 = z * 1.04
        fx = (min(xs) + max(xs)) / 2; fy = FLOOR_Y - .5 * fig
        fx = min(max(fx, 960 / z), 1920 - 960 / z1); fy = min(max(fy, 540 / z), 1080 - 540 / z1)  # never show past the plate
    sh["cam"] = {"zoom": [round(z, 3), round(z1, 3)], "focus": [[round(fx), round(fy)], [round(fx), round(fy)]]}
    # the foreground layer moves with a stronger camera (depth.fg_cam): place it so it sits at the screen edge
    zf = 1 + (z - 1) * 1.6; fxf = 960 + (fx - 960) * 1.6
    at = lambda sx: fxf + (sx - 960) / zf  # design x of the fg layer that lands on screen x
    side = "left" if fx >= 960 else "right"; t = FG_BY_SET.get(set_)
    if t == "banister": sh["fg"] = [{"type": "banister", "x": round(at(1700) if side == "right" else at(230) - 480)}]
    elif t == "chair_back": sh["fg"] = [{"type": "chair_back", "x": round(at(1700) if side == "right" else at(220) - 210)}]
    else:
        vis = {sd: (at(0) <= x1 and at(1920) >= x0) for sd, (x0, x1) in (("left", (0, 150)), ("right", (1770, 1920)))}
        if not vis[side]: side = "left" if side == "right" else "right"
        if vis[side]: sh["fg"] = [f"frame_{side}"]
    sh["multiplane"] = True


# 10. 12. (audit item 4a, his "Jo" 00:43): works / deal / close only turned the head on the cue words, so a figure at a decision
# stood with hanging arms. Now every cue word also gets a body action from the rig's POSES (engine/kit.py; "flinch" = the
# acting beat {"flinch": true}). Row key poses=a,b,... sets them in cue order (a short list repeats; deal: "b:reach_l" picks the
# figure, else a, b, a ...); without it a calm default cycle per recipe. RM_RECIPEACT_OLD=1 = the old head-only beats.
def _act_on(): return os.environ.get("RM_RECIPEACT_OLD") != "1"
# defaults looked at on rm-char figures 10 Dec (scratch stills): think / lean put the hand on arms[1] - hidden behind the body on a
# figure facing left (face < 0, close-up side=right), so those get lean_l (the hand at the chin on arms[0]); explain on a close-up
# facing left read as a raised "stop" palm; point reaches across the frame; hold / hand_* are out of a close-up's frame
ACT_CYCLE = {"works": ("think", "explain"), "works_left": ("lean_l", "explain"), "deal_a": ("reach_r", "think", "explain"),
             "deal_b": ("reach_l", "lean_l", "explain"), "close": ("think", "explain"), "close_right": ("lean_l", "idle")}


def _cyc(name, i):
    c = ACT_CYCLE[name]; return c[i % len(c)]


def _act(p):
    return {"flinch": True} if p == "flinch" else {"pose": p}


def _acts(kv, r, probs, cues, cycle):
    """-> [(who or None, pose or None)] one per cue word: from poses= (repeated when short), else the cycle (None = caller's)."""
    from .kit import POSES
    raw = [x.strip() for x in str(kv.pop("poses", "")).split(",") if x.strip()]
    vp = kv.pop("_vposes", {}) or {}; vold = os.environ.get("RM_VERBS_OLD") == "1"
    lst = []
    for x in raw:
        w_, _, p_ = x.rpartition(":"); w_ = w_ or None
        if w_ not in (None, "a", "b"): probs.append(f"row {r['ID']}: poses item '{x}' - figure must be a: or b:"); w_ = None
        if p_ != "flinch" and p_ not in POSES:
            probs.append(("" if vold else "ERROR: ") + f"row {r['ID']}: pose '{p_}' is not in kit.POSES (think explain point hold reach_r reach_l hand_r hand_l ... or flinch) - default used"); p_ = None
        lst.append((w_, p_))
    out = []
    for i, cw in enumerate(cues):
        w_, p_ = lst[i % len(lst)] if lst else (None, None)
        if cw in vp:  # 12. 12. (Fable grammar task 5): the verb on this cue gives the body action; a written poses= item still wins
            if not lst: p_ = vp[cw]
            elif p_ != vp[cw]: probs.append(f"row {r['ID']}: the verb on \"{cw}\" means {vp[cw]}, poses= gives {p_} - poses= kept")
        if p_ is None and cycle: p_ = _cyc(cycle, i)
        out.append((w_, p_))
    return out


def compile_row(r, cast):
    """-> (shot dict or None, [problems])"""
    rec = r.get("recipe", "").strip(); probs = []
    if not rec or rec in ("-", "—"): return None, []
    try: tok = shlex.split(rec)
    except ValueError as e: return None, [f"row {r['ID']}: recipe does not parse ({e})"]
    name = tok[0]; who = []; kv = {}
    for t in tok[1:]:
        if "=" in t: k, v = t.split("=", 1); kv[k] = _num(v)
        else: who += [w for w in t.split(",") if w]
    if name == "card" and os.environ.get("RM_CARDROW_OLD") != "1":  # 14. 12. (b59): a silent closing card: lines fade in one after another on black
        sh = {"kind": "title", "sl": r["ID"], "lines": [x.strip() for x in str(kv.get("lines", "")).split(";") if x.strip()], "hold": float(kv.get("hold", 5))}
        if kv.get("foot"): sh["foot"] = str(kv["foot"])
        if kv.get("gap"): sh["line_gap"] = float(kv["gap"])
        sh["size"] = float(kv.get("size", 84)); sh["font"] = "oswald"
        if r["set"].strip() not in ("", "-", "—"):  # the lines over a silent scene: the row's set, dimmed (dim=0..1), the set's own options ride along
            sh["set"] = r["set"].strip(); sh.update({k_: v_ for k_, v_ in kv.items() if k_ not in ("lines", "hold", "foot", "gap", "size")})
        return (sh, []) if sh["lines"] else (None, [f"ERROR: row {r['ID']}: card without lines=\"...; ...\""])
    ss = _sents(r["sents"]); cues = _cues(r); set_ = r["set"].strip()
    sh = {"kind": "wide", "s": [ss[0], ss[-1]] if ss else None, "sl": r["ID"]}
    if set_ and set_ not in ("-", "—"): sh["set"] = set_
    cue = lambda i, d=None: cues[i] if i < len(cues) else d
    m_typed = "m" in kv; ms = [float(x) for x in str(kv.pop("m", "1.72")).split(",")]
    from . import gbuild as _GB
    gb = _GB.on() and r["world"].upper() == "SCENE"; fc = None; mm = {}
    if gb:  # 12. 12. (Fable task 2): framing cell -> camera / face, scale cell -> heights
        from .shotlint import frame_cell
        fc, fe_ = frame_cell(r["framing"], "SCENE")
        if fe_: fc = None; probs.append(f"row {r['ID']}: {fe_} - old camera used")
        mm = _GB.metres(r, _ppm(set_), probs)
        if m_typed: probs.append(f"row {r['ID']}: m= in the recipe is ignored - the scale cell gives the heights"); m_typed = False
    hm = max([mm.get(w.lower(), ms[i] if i < len(ms) else 1.72) for i, w in enumerate(who)] or [max(ms)])
    if gb and fc and name in ("works", "act") and len(who) == 1:
        f_ = _GB.face(fc)
        if f_ is not None:
            if "face" in kv and abs(float(kv["face"]) - f_) > .01: probs.append(f"row {r['ID']}: face={kv['face']} ignored - the framing side gives {f_}")
            kv["face"] = f_
    otspov_ = gb and fc and name == "close" and fc.get("size") in ("ots", "pov") and OTSPOV
    if gb and fc and name == "close" and fc.get("size") != "close" and not otspov_: probs.append(f"row {r['ID']}: recipe close draws a close-up, the framing cell says {fc.get('size')}")

    def fig(w, **extra):
        k_ = who.index(w) if w in who else 0
        c = {"id": w}; s = _scale(set_, cast.get(w), mm.get(w.lower(), ms[k_] if k_ < len(ms) else 1.72))
        if s: c["s"] = s
        else: probs.append(f"row {r['ID']}: set '{set_}' has no px/m (engine/data/sets_scale.json) - '{w}' scale left to the default, check `stills --rulers`")
        if w not in cast: probs.append(f"row {r['ID']}: '{w}' is not in the story cast")
        c.update(extra); return c

    if name in ("works", "walk_in", "sit", "close", "across", "deal", "act", "pair") and not who: return None, [f"row {r['ID']}: recipe '{name}' needs a figure id"]
    if r["world"].upper() == "SCENE" and name not in ("map", "file", "empty"):  # 12. 12. (Fable grammar task 5): verbs -> movement
        fn_ = float(kv.get("face", -1.0 if (name == "close" and kv.get("side") == "right") else .15))
        who_v_ = who + ([str(kv["hide"])] if name == "across" and "hide" in kv and not _GB.GROUND_OFF else [])  # 12. 12.: the still figure acts too
        vp_, ve_, _vc, vu_ = _GB.verbs(r, name, who_v_, kv, _IDS_ALL | {w.lower() for w in cast}, fn_)
        probs += ["ERROR: " + e for e in ve_] + _vc; _UNKNOWN.update((u, r["ID"]) for u in vu_)
        cl_ = vp_.pop("_clips", [])
        if name == "act" and cl_:  # 12. 12. (tasks 5-6): the clip verbs' vetted clips; a written clip= is the first verb's
            segs_ = []
            for j_, (cw_, vb_, val_) in enumerate(cl_):
                if j_ == 0 and "clip" in kv: continue
                if not val_: continue
                if val_.get("provisional"): probs.append(f"row {r['ID']}: clip {val_['clip']} for \"{vb_}\" is provisional - judge it in the video")
                sv_ = {k_: v_ for k_, v_ in val_.items() if k_ != "provisional"}
                sv_.update(_mc_extra(sv_, "", sv_))  # 14. 12.: hit -> lead (a later segment goes into the story as it is)
                segs_.append(dict(sv_, at=cw_ or cue(0, 0.05)))
            if "clip" not in kv and segs_:
                f_ = segs_.pop(0); kv.update({k_: v_ for k_, v_ in f_.items() if k_ != "at" and not (k_ == "holding" and "holding" in kv)})  # 14. 12.: a written holding= wins over the verb's
            if segs_ and os.environ.get("RM_MOCAPSEQ_OLD") != "1": kv["_segs"] = segs_
        if vp_: kv["_vposes"] = vp_
    if name == "works":
        f = float(kv.pop("face", .15)); c = fig(who[0], x=int(kv.pop("x", 960)), face=f)
        if "holding" in kv: c["holding"] = kv.pop("holding")
        sg_w = (1.0 if f >= 0 else -1.0) if os.environ.get("RM_WORKSSIGN_OLD") != "1" else 1.0  # 13. 12. (Hranice rows 8, 23: face -.15 + .25 = .10
        # turned him through the front - the drawing mirrors there, a 2-6 % outline jump): the turns keep the side he faces
        c["beats"] = [{"at": w, "face": round(f + sg_w * (.25 if i % 2 == 0 else -.1), 2), "pose": "hold" if c.get("holding") else "idle"} for i, w in enumerate(cues)]
        if _act_on():
            for b_, (_, p_) in zip(c["beats"], _acts(kv, r, probs, cues, "works_left" if f < 0 else "works")):
                b_.pop("pose", None); b_.update(_act(p_))
        if c.get("holding") and c.get("beats") and c["beats"][0].get("pose") == "hold" and os.environ.get("RM_WORKSHOLD_OLD") != "1":
            c["pose"] = "hold"  # 16. 12. (tempelhof78 row 90, jumps "outline changed 3.4 %"): he holds the thing from the cut; the first
            # beat blended from idle, and the far arm swung up and vanished behind the photo in one frame. RM_WORKSHOLD_OLD=1 = from idle
        sh["chars"] = [c]
    elif name == "walk_in":
        side = kv.pop("from", "left"); to = int(kv.pop("to", 960)); x0 = -160 if side == "left" else 2080
        late = os.environ.get("RM_WALKIN_LATE_OLD") == "1" or kv.pop("late", None)  # 9. 12. (audit Tunnel 57): he entered on cue 1, so the set
        # stood empty 1.3-3.6 s after the cut (shots 1, 10, 17 ...). Now he crosses the edge at the cut and the cue words turn his head;
        # late=1 on the row = the old entrance on cue 1 (a deliberate empty set)
        c = fig(who[0], x=x0, acts=[{"do": "walk", "to": to, "at": cue(0, 0.05) if late else "+0.1"}])
        if os.environ.get("RM_WALKIN_OLD") != "1": c["face"] = 1.0 if side == "left" else -1.0  # 9. 12.: already walking that way (x and "enter" set after the camera)
        c["beats"] = [{"at": w, "face": .2 if side == "left" else -.2} for w in (cues[1:] if late else cues)]
        sh["chars"] = [c]
    elif name == "across" and "vehicle" in kv and os.environ.get("RM_VEHRIDE_OLD") != "1":
        # 13. 12. (Hranice row 12 "He rides his father's old motorbike": the walk ignored vehicle=, he walked): the vehicle drives
        # across on cue 1 with the figure as its rider (curtain_vehicles driver); RM_VEHRIDE_OLD=1 = he walks, vehicle= ignored
        side = kv.pop("from", "left"); sg_ = 1 if side == "left" else -1; vh_ = str(kv.pop("vehicle"))
        sh["kind"] = "wide"; sh["chars"] = []
        sh.setdefault("props", []).append({"icon": vh_, "x": 960, "y": 1040, "s": round(.8 * (_ppm(set_) or 320) / 320, 3), "pop": False,
                                           "view": "side", "face": sg_, "drive": {"from": -sg_ * 1150, "to": sg_ * 1300, "dur": float(kv.pop("dur", 3.0))},
                                           "driver": who[0], "at": cue(0, 0.0)})
    elif name == "across":
        sh["kind"] = "walk"
        if os.environ.get("RM_ACROSS_OLD") == "1": sh["chars"] = [fig(w) for w in who]
        else:  # 9. 12. (proof clip finding 4): it walked 80 -> 1700 and snapped profile -> front at the end. Now it walks in from off
            # screen on cue 1, already walking, and out past the other edge: no turn on screen
            side = kv.pop("from", "left"); sh["chars"] = []; late = os.environ.get("RM_WALKIN_LATE_OLD") == "1" or kv.pop("late", None)
            for k_, w in enumerate(who):
                c = fig(w); half = .35 * _fig_m(set_, ms[who.index(w)] if who.index(w) < len(ms) else 1.72)
                c["x"] = round(-half if side == "left" else 1920 + half); c["face"] = 1.0 if side == "left" else -1.0
                if os.environ.get("RM_ACROSSSTAGGER_OLD") != "1":  # 16. 12. (tempelhof78 row 85, report OVERLAP kurt / soldier2 at 0.0 s):
                    # the walkers who wait off screen stood on one x, inside each other; now each next one waits one body width
                    # (2 x half) farther out. The walk starts earlier by that distance ("enter"), so he still crosses the edge
                    # at the same moment. RM_ACROSSSTAGGER_OLD=1 = all on one x, as before
                    c["x"] = round(c["x"] - 2 * half * k_) if side == "left" else round(c["x"] + 2 * half * k_)
                # 9. 12. (audit, shot 37): every figure got the same x and cue and they walked inside each other. Now the first crosses
                # the edge at the cut and each next one 1.2 s later (about 1 m behind); late=1: the first on cue 1, the next ones on
                # the next cue words (cue 1 again when there are none). RM_ACROSSGAP_OLD=1 = all on cue 1
                if os.environ.get("RM_ACROSSGAP_OLD") == "1": at_ = cue(0, 0.05)
                elif late: at_ = cue(k_, cue(0, 0.05))
                else: at_ = f"+{0.1 + 1.2 * k_:.1f}"
                c["acts"] = [{"do": "walk", "to": round(1920 + half if side == "left" else -half), "at": at_, "enter": 0 if side == "left" else 1920}]
                if "holding" in kv and os.environ.get("RM_ACROSSHOLD_OLD") != "1": c["holding"] = str(kv["holding"])
                if "emotion" in kv and os.environ.get("RM_ACROSSHOLD_OLD") != "1": c["emotion"] = str(kv["emotion"])
                if "look_out" in kv: c["head_out"] = float(kv["look_out"])  # 13. 12.: the walkers' heads turned toward us by this share (0.4 = a glance out)
                if "dog" in kv and who.index(w) == 0 and os.environ.get("RM_PATROLDOG_OLD") != "1":  # 13. 12.: the first walker leads a dog; dog=<cue> = it runs ahead on that word
                    dv_ = str(kv["dog"]).strip().strip('"'); dv_ = "1" if dv_ in ("1.0", "true", "yes") else dv_; c["dog"] = {"at": dv_} if dv_ != "1" else True
                    if dv_ != "1" and dv_ not in cues: probs.append(f"row {r['ID']}: dog={dv_} - not a cue word of the row")  # 12. 12. (his 19:48): a patrol walks upright, chin up (proud)  # 12. 12. (Hranice cast): each walker (a patrol's rifles); not the hide figure
                if "ground" in kv and not _GB.GROUND_OFF:  # 12. 12. (Hranice lacks 2): the walkers on a farther ground line (a patrol along the wire)
                    if _GB.ground(c, set_, kv["ground"]) is None: probs.append(f"row {r['ID']}: ground={kv['ground']} - set '{set_}' has no horizon in sets_scale.json or y is off its ground")
                sh["chars"].append(c)
            kv.pop("ground", None)
            if os.environ.get("RM_ACROSSHOLD_OLD") != "1": kv.pop("holding", None); kv.pop("emotion", None)
            kv.pop("dog", None); kv.pop("look_out", None)
            if "hide" in kv and not _GB.GROUND_OFF:  # 12. 12. (Hranice lacks 2): one figure lies flat in front while the others cross
                # (row 24 "a patrol crosses, Pavel presses into the mud"): the crawl clip slowed to a creep from the cut, then still
                hid_ = str(kv.pop("hide")); hx_ = int(kv.pop("hx", 960)); fc_f_ = _GB.face(fc) if gb and fc else None
                f_h_ = fc_f_ if fc_f_ is not None else (-1.0 if side == "right" else 1.0)
                if os.environ.get("RM_PRONE_OLD") != "1":  # 12. 12. (his 20:37 "jak kdyby ležel na nohách"): flat on the belly, lifts the head on the cues
                    sh["chars"].insert(0, fig(hid_, x=hx_, face=f_h_, prone=True, lift=list(cues), walk=False))
                else:
                    hv_ = (_GB.verb_table()[0].get("crawls") or (None, None))[1] or {"clip": "cmu:111_03", "from": 3.0}
                    sh["chars"].insert(0, fig(hid_, x=hx_, face=f_h_,
                                              mocap={"clip": hv_["clip"], "from": float(hv_.get("from", 3.0)), "to": float(hv_.get("from", 3.0)) + 1.0,
                                                     "speed": .3, "turn": False}, walk=False))  # walk=False: a walk shot would walk him across
    elif name == "deal":
        b = who[1] if len(who) > 1 else None
        if not b: return None, [f"row {r['ID']}: deal needs two ids (a,b)"]
        xa, xb = int(kv.pop("xa", 700)), int(kv.pop("xb", 1220))
        ppm_ = _ppm(set_)
        if os.environ.get("RM_DEALM_OLD") != "1" and ppm_ and "xa" not in rec and "xb" not in rec:
            # 9. 12. (proof clip finding 5): xa / xb were pixels, so the pair stood 2.6 m apart on a 200 px/m set. Now a hand-over
            # distance in metres (gap=0.8, centre to centre) around cx (default 960)
            g_ = float(kv.pop("gap", .8)) * ppm_; cx_ = float(kv.pop("cx", 960)); xa, xb = round(cx_ - g_ / 2), round(cx_ + g_ / 2)
        ca = fig(who[0], x=xa, face=.6); cb = fig(b, x=xb, face=-.6)
        ca["beats"] = [{"at": w, "face": .45 if i % 2 else .7} for i, w in enumerate(cues[1:])]
        sh["chars"] = [ca, cb]
        if "hand" in kv: ca["holding"] = kv.pop("hand")  # the object is in a's hand (a floor prop read as dropped coins, 8 Dec still)
        gv_ = kv.pop("give", None)
        _g0_ = str(gv_).strip().lower() in (("0",) if os.environ.get("RM_GIVEZERO_OLD") == "1" else ("0", "0.0", "false", "no", "off"))
        # 16. 12. (tempelhof78 rows 50, 114: "her bag is clean", the Stasi questions the mother - the bag and the file were handed
        # over all the same): give=0 is read as the number 0.0, and "0.0" != "0" switched the hand-over on. RM_GIVEZERO_OLD=1 = as before
        if ca.get("holding") and _act_on() and os.environ.get("RM_DEALGIVE_OLD") != "1" and cues and not _g0_:
            # 10. 12. (audit 4a): the object never changed hands (the hands met, the envelope stayed at a's chest). Now a hands it to b
            # on a cue word (give=N, the N-th cue; default the 1st: "hands", "takes") - the engine's "give" interaction;
            # give=0 = a keeps it. That cue's body actions are the hand-over (no pose beat from the cycle on it)
            gi_ = (int(gv_) - 1) if gv_ is not None else 0; gi_ = max(0, min(len(cues) - 1, gi_))
            sh["interact"] = [{"type": "give", "a": who[0], "b": b, "at": cues[gi_], "prop": ca.pop("holding")}]
            kv["_give_i"] = gi_
        if _act_on():  # 10. 12. (4a): the cue words alternate a, b, a ... ("b:reach_l" in poses= picks the figure); a keeps its face beats
            fa_ = {i + 1: b for i, b in enumerate(ca["beats"])}; ba_, bb_ = [], []; na_ = nb_ = 0; gi_ = kv.pop("_give_i", None)
            if gi_ is not None and os.environ.get("RM_DEALFACE_OLD") != "1": fa_.pop(gi_, None)
            # 16. 12. (tempelhof78 rows 9, 48, 52, jumps "outline changed 8.9 %" on the hand-over word): a's face beat of the cue cycle
            # and the give interaction's own reach + face beat fell on one instant, the reach started again and the arm snapped. The
            # hand-over cue now carries only the interaction's beats. RM_DEALFACE_OLD=1 = both, as before
            for i, (who_, p_) in enumerate(_acts(kv, r, probs, cues, None)):
                if i == gi_: continue  # the hand-over cue: the give interaction moves both figures
                fb_ = (who_ or ("a" if i % 2 == 0 else "b")) == "b"
                if p_ is None: p_ = _cyc("deal_b" if fb_ else "deal_a", nb_ if fb_ else na_)
                if fb_: nb_ += 1; bb_.append(dict({"at": cues[i]}, **_act(p_)))
                else: na_ += 1; b_ = fa_.pop(i, None) or {"at": cues[i]}; b_.update(_act(p_)); ba_.append((i, b_))
            ba_ += [(i, b) for i, b in fa_.items()]  # face beats on b's cue words stay with a
            ca["beats"] = [b for _, b in sorted(ba_, key=lambda x: x[0])]
            if bb_: cb["beats"] = bb_
    elif name == "pair":  # 12. 12. (Fable grammar task 5): two people, one situation - interact give / hands / hug / shoulder on cue 1
        b = who[1] if len(who) > 1 else None; tp_ = str(kv.pop("type", "hands"))
        if not b or tp_ not in ("give", "hands", "hug", "shoulder", "gunpoint"): return None, [f"ERROR: row {r['ID']}: pair needs two ids and type=give|hands|hug|shoulder|gunpoint"]
        g_ = float(kv.pop("gap", .8)) * (_ppm(set_) or 200.0); cx_ = float(kv.pop("cx", 960))
        ca = fig(who[0], x=round(cx_ - g_ / 2), face=.6); cb = fig(b, x=round(cx_ + g_ / 2), face=-.6); sh["chars"] = [ca, cb]
        if tp_ == "gunpoint" and "holding" in kv: ca["holding"] = str(kv.pop("holding"))  # 15. 12.: the pistol in a's hand
        it_ = {"type": tp_, "a": who[0], "b": b, "at": cue(0, 0.3)}
        if tp_ == "give": it_["prop"] = str(kv.pop("prop", kv.pop("hand", "envelope")))
        if len(cues) > 1 and tp_ != "give": it_["until"] = cues[-1]
        sh["interact"] = [it_]
    elif name == "sit" and str(kv.get("seated", "0")) in ("1", "1.0") and os.environ.get("RM_SITSEATED_OLD") != "1":
        # 15. 12. (Tempelhof 78 rows 69-71, his "akt 2 ať je 100%" 17:52): a pilot in flight is in his seat at the cut; `sit` walked
        # him to the seat and sat him down mid-sentence (gcheck B2 "front L at the cut"). seated=1 = seated from the cut, facing as
        # the framing cell says. RM_SITSEATED_OLD=1 = key ignored, walk + sit as before
        kv.pop("seated", None); f_ = _GB.face(fc) if fc else None
        sh["chars"] = [fig(who[0], x=int(kv.pop("x", 960)), sit=True, face=f_ if f_ is not None else .6)]
        if len(who) > 1 and os.environ.get("RM_SIT2_OLD") != "1":  # 19. 12. (tester tom-ella, agent LACK rows 18, 47): the second
            # seated figure, seated from the cut too, turned 3/4 toward the first (`sit tom,ella seated=1 x=.. x2=..`)
            x1_ = sh["chars"][0]["x"]; x2_ = int(kv.pop("x2", x1_ + 300))
            sh["chars"].append(fig(who[1], x=x2_, sit=True, face=-.3 if x2_ > x1_ else .3))
        if str(kv.get("at_desk", "0")) in ("1", "1.0") and set_ == "bunker_hall" and os.environ.get("RM_DESKSEAT_OLD") != "1":
            # 18. 12. (petrov83): the duty officer on his desk's platform - feet on y 954, at Astra's duty chair (wide 937, reverse 983);
            # the shot keeps "at_desk" for the set (engine/curtain_p83.py _desk_seat)
            sh["chars"][0]["y"] = 954; sh["chars"][0]["x"] = 983 if str(kv.get("view", "")) == "reverse" else 937
            if os.environ.get("RM_ANCHOR_OLD") != "1": sh["chars"][0]["anchor"] = True  # 18. 12.: the camera never moves him off the chair (gbuild.camera)
        if "holding" in kv: sh["chars"][0]["holding"] = str(kv.pop("holding"))
        if "pose" in kv: sh["chars"][0]["pose"] = str(kv.pop("pose"))  # a seated pose for the whole shot (kit.POSES)
        if "emotion" in kv and "rise" not in kv and os.environ.get("RM_SEATEMO_OLD") != "1":
            # 19. 12. (tester tom-ella row 1): a seated figure without rise= dropped emotion= silently (the face stayed at the
            # mimika default, angry-looking brows); now it rides on him as with rise=. RM_SEATEMO_OLD=1 = dropped as before
            sh["chars"][0]["emotion"] = str(kv.pop("emotion"))
        if "rise" in kv and os.environ.get("RM_RISE_OLD") != "1":
            # 18. 12. (petrov83 row 1, his 18:44 "vyděšené tři kroky k blikající siréně"): seated from the cut, he stands up on the
            # cue word rise=<word> and walks to=<x> (the engine's stand + walk acts); emotion=<name> rides on him (a nervous or
            # shocked figure stands and walks faster, EMO_TEMPO). At the duty desk the walk stops 40 px inside the platform's edge
            # (608..1312), he never steps into the air. RM_RISE_OLD=1 = keys ignored, seated for the whole shot
            c0_ = sh["chars"][0]; rw_ = str(kv.pop("rise")).strip().strip('"'); x0_ = float(c0_.get("x", 960))
            to_ = float(kv.pop("to", x0_ + 350 * (1 if float(c0_.get("face", .6)) >= 0 else -1)))
            if rw_ not in cues: probs.append(f"row {r['ID']}: rise={rw_} - not a cue word of the row (@\"{rw_}\")")
            if c0_.get("y") == 954 and kv.get("at_desk"):
                lim_ = min(1312 - 40, max(608 + 40, to_))
                if lim_ != to_: probs.append(f"row {r['ID']}: rise to={to_:.0f} is off the platform - stops at {lim_:.0f}")
                to_ = lim_
            c0_["acts"] = [{"do": "stand", "at": rw_, "tempo": float(kv.pop("rise_tempo", .55))}, {"do": "walk", "to": round(to_), "gap": .15, "noturn": True}]  # a startled jump up (2.0 s x .55), straight into the steps
            if "emotion" in kv: c0_["emotion"] = str(kv.pop("emotion"))
            ep_ = str(kv.pop("end_pose", "recoil_r" if float(c0_.get("face", .6)) >= 0 else "recoil_l"))  # he arrives braced, hands up, not hanging
            if ep_ != "none": c0_["beats"] = [{"at": .9, "face": float(c0_.get("face", .6)), "pose": ep_}]
        if "poses" in kv and _act_on() and os.environ.get("RM_SEATPOSES_OLD") != "1":
            # 16. 12. (tempelhof78 rows 69, 71, his 09:40 "První slabé místa"): a figure seated from the cut had no beat, so it
            # sat frozen (gcheck B6). poses= now gives him a beat on every cue word, his face kept as the cell says (a small turn
            # toward it and back). RM_SEATPOSES_OLD=1 = poses= ignored on a seated figure.
            f0_ = sh["chars"][0].get("face", .6); sg_ = 1.0 if f0_ >= 0 else -1.0
            sh["chars"][0]["beats"] = [{"at": w, "face": round(f0_ + sg_ * (.12 if i % 2 == 0 else -.08), 2)} for i, w in enumerate(cues)]
            for b_, (_, p_) in zip(sh["chars"][0]["beats"], _acts(kv, r, probs, cues, "works" if f0_ >= 0 else "works_left")): b_.update(_act(p_))
    elif name == "sit":
        kv.pop("seated", None); x = int(kv.pop("x", 960)); to = int(kv.pop("to", x))
        sh["chars"] = [fig(who[0], x=x, acts=([{"do": "walk", "to": to, "at": cue(0, 0.05)}] if to != x else []) + [{"do": "sit", "at": cue(1 if to != x else 0, 0.4)}])]
        if to != x and os.environ.get("RM_SITFACE_OLD") != "1": sh["chars"][0]["face"] = .3 if to > x else -.3  # 9. 12. (proof clip finding 6):
        # he stood at the default -0.3 and turned through the front to walk right - a 5.5 % outline jump; he now stands toward the way he will go
        if len(who) > 1 and os.environ.get("RM_SIT2_OLD") != "1":  # 19. 12. (tester tom-ella, agent LACK rows 18, 47): a second
            # seated figure (`sit tom,ella x=.. x2=..`): both sit on the first cue, turned 3/4 toward each other
            x2_ = int(kv.pop("x2", x + 300))
            sh["chars"].append(fig(who[1], x=x2_, acts=[{"do": "sit", "at": cue(0, 0.4)}]))
            if to == x: sh["chars"][0]["face"] = .3 if x2_ > x else -.3
            sh["chars"][1]["face"] = -.3 if x2_ > to else .3
    elif name == "close" and otspov_:  # 12. 12. (Hranice lacks 1): the framing cell's ots / pov is drawn, not a close-up
        p_ = float(((_GB._gates().get("shots") or {}).get("common") or {}).get("push_in_pct_max", 3)) / 100.0
        kv.pop("side", None); kv.pop("view", None); X_ = _GB.THIRD_X.get(fc.get("third"), 960.0)
        if fc["size"] == "ots":  # over his shoulder, alone: his back big at the named third, the world he faces beyond
            sh["kind"] = "ots"; sh["who"] = who[0]; sh["solo"] = True; sh["view"] = "back"
            sh["cx"] = int(X_ + (120 if X_ > 960 else -120 if X_ < 960 else 0)); sh["side"] = "right" if X_ > 960 else "left"
            f0_ = -.35 if X_ >= 960 else .35; sh["face"] = f0_
            sh["beats"] = [{"who": who[0], "at": w, "face": round(f0_ * (1.25 if i % 2 else 1.0), 2)} for i, w in enumerate(cues)]
            if _act_on():
                for b_, (_, p2_) in zip(sh["beats"], _acts(kv, r, probs, cues, "close")): b_.update(_act(p2_))
            if fc.get("cam") in ("push", "pull") and cues:
                za_, zb_ = (1.0, 1.0 + p_) if fc["cam"] == "push" else (1.0 + p_, 1.0)
                sh["cam"] = {"keys": [{"at": cues[0], "zoom": za_}, {"at": cues[-1], "zoom": zb_}]}
        else:  # pov: what he sees, no figure; the eye line moves to each thing on its cue word (looks="x,y; x,y")
            sh["kind"] = "pov"; sh["pov_of"] = who[0]; sh["chars"] = []; kv.pop("poses", None); kv.pop("holding", None)
            lk_ = [q.strip() for q in str(kv.pop("looks", "")).split(";") if q.strip()]
            if not lk_: probs.append(f"row {r['ID']}: pov without looks=\"x,y; x,y\" - the eye line rests on the third"); lk_ = [f"{X_:.0f},560"]
            pts_ = [[int(float(v)) for v in q.split(",")[:2]] for q in lk_]
            sh["look"] = pts_[0]; sh["looks"] = [{"at": w, "look": pts_[min(i, len(pts_) - 1)]} for i, w in enumerate(cues)]
            if len(pts_) > len(cues): probs.append(f"row {r['ID']}: looks= has {len(pts_)} points, the row {len(cues)} cue words")
    elif name == "close":
        sh["kind"] = "closeup"; sh["who"] = who[0]; sh["side"] = kv.pop("side", "left")
        if gb and fc and fc.get("size") == "close" and os.environ.get("RM_GCHECK_OLD") != "1":  # 12. 12. (task 7, gcheck B2 / B3): the cell
            # decides the close-up too: R = faces right = stands on the left of the frame, looking across; third -> head x
            f_ = _GB.face(fc)
            if f_ is not None and abs(f_) > .2:
                sd_ = "left" if f_ > 0 else "right"
                if sd_ != sh["side"] and "side=" in rec: probs.append(f"row {r['ID']}: side={sh['side']} ignored - the framing side {fc.get('side')} puts him on the {sd_}")
                sh["side"] = sd_
            if f_ is not None: sh["face"] = f_ if abs(f_) > .2 else (f_ if sh["side"] == "left" else -f_)  # front: a little toward the frame
            if fc.get("third") in _GB.THIRD_X: sh["cx"] = int(_GB.THIRD_X[fc["third"]])
        if os.environ.get("RM_CLOSEFACE_OLD") == "1": sh["beats"] = [{"who": who[0], "at": w, "face": .3 if i % 2 else .1} for i, w in enumerate(cues)]
        else:  # 9. 12. (proof clip finding 6): side=right faces -0.72 and the beats went to +0.1 - the head crossed the front and the
            # drawing flipped in one frame (10.6 %). The beats stay on the side the close-up faces: a smaller turn, no crossing
            sg_ = -1.0 if sh["side"] == "right" else 1.0
            a0_, a1_ = (.4, .55)
            if "face" in sh and os.environ.get("RM_GCHECK_OLD") != "1": a0_ = abs(sh["face"]); a1_ = min(1.0, a0_ + .15)  # 12. 12.: turns stay in the cell's class
            sh["beats"] = [{"who": who[0], "at": w, "face": round(sg_ * (a1_ if i % 2 else a0_), 2)} for i, w in enumerate(cues)]
        if _act_on():
            for b_, (_, p_) in zip(sh["beats"], _acts(kv, r, probs, cues, "close_right" if sh["side"] == "right" else "close")): b_.update(_act(p_))
    elif name == "act":  # 11. 12. (his "i jako recept, ať se to aktivně používá"): a figure driven by a library clip
        if "clip" not in kv: return None, probs + [f"row {r['ID']}: act needs clip=cmu:<id> (python3 -m engine mocap-find \"words\")"]
        def mc(sfx):
            m_ = {"clip": str(kv.pop("clip" + sfx))}
            for k_ in ("from", "to", "speed"):
                if k_ + sfx in kv: m_[k_] = float(kv.pop(k_ + sfx))
            if "from" in m_ and "to" in m_ and m_["to"] <= m_["from"]: probs.append(f"row {r['ID']}: act clip{sfx} to= must be after from=")
            # 11. 12.: hand=r|l (which hand holds the thing), hands=fist | r:fist,l:open, turn=0 (ignore the clip's turning), depth=0 | <m>
            if "hand" + sfx in kv: m_["hand"] = str(kv.pop("hand" + sfx))
            if "hands" + sfx in kv:
                hv_ = str(kv.pop("hands" + sfx)); m_["hands"] = dict(q.split(":", 1) for q in hv_.split(",")) if ":" in hv_ else hv_
            if "turn" + sfx in kv: tv_ = kv.pop("turn" + sfx); m_["turn"] = tv_ if isinstance(tv_, bool) else str(tv_).lower() not in (("0", "false", "no") if os.environ.get("RM_TURNZERO_OLD") == "1" else ("0", "0.0", "false", "no", "off"))  # 14. 12.: a verb's JSON false stays false; 14. 12. 20:50: turn=0 is read as the number 0.0 - that turned (RM_TURNZERO_OLD=1)
            if "depth" + sfx in kv: dv_ = str(kv.pop("depth" + sfx)); m_["depth"] = False if dv_ in ("0", "false", "no", "off") else float(dv_)
            if "loop" + sfx in kv and str(kv.pop("loop" + sfx)).lower() not in ("0", "0.0", "false", "no", "off"): m_["loop"] = True  # 11. 12. (W2.1): run mode
            m_.update(_mc_extra(kv, sfx, m_))  # 14. 12.: hit= (the action lands on the cue word), inplace= (an in-place cycle travels)
            m_["at"] = cue(0, 0.05); return m_
        if len(who) == 1:
            sg_ = kv.pop("_segs", None)
            f = float(kv.pop("face", .6)); c = fig(who[0], x=int(kv.pop("x", 960)), face=f, mocap=mc(""))
            if sg_: c["mocap"] = [c["mocap"]] + sg_  # 12. 12. (task 6): segments, one per clip verb's cue (engine/bvh.motion_seq)
            if "holding" in kv: c["holding"] = kv.pop("holding")
            if "ground" in kv and not _GB.GROUND_OFF:  # 13. 12. (row 71: he climbs the fence, so his feet are at the fence's foot)
                if _GB.ground(c, set_, kv.pop("ground")) is None: probs.append(f"row {r['ID']}: ground= - set '{set_}' has no horizon or y is off its ground")
            if gb and fc and fc.get("side") == "behind" and os.environ.get("RM_ACTBACK_OLD") != "1": c["view"] = "back"  # 13. 12.: seen from behind, going away
            sh["chars"] = [c]
        else:
            if "clip2" not in kv: return None, [f"row {r['ID']}: act with two figures needs clip2= for {who[1]}"]
            ppm_ = _ppm(set_) or 200.0; cx_ = float(kv.pop("cx", 960)); gm_ = kv.pop("gap", None)
            ma_, mb_ = mc(""), mc("2")
            if gm_ is None:  # a pair captured together (CMU 18_xx + 19_xx ...): the distance between them at the clip's start
                try:
                    from . import bvh as _BV
                    A_, B_ = _BV.motion_for(ma_, 25.0), _BV.motion_for(mb_, 25.0)
                    gm_ = _BV.pair_gap(A_, B_); ma_["along"] = mb_["along"] = _BV.pair_line(A_, B_)
                    sw_ = _BV.pair_swap(A_, B_)  # they walk round each other: on screen a swap of sides reads as a pass-through
                    if sw_ is not None: probs.append(f"row {r['ID']}: in these clips the two get closer than 0.35 m along their line (or swap sides) {sw_:.1f} s in - end the clips before (to=) or pick other clips")
                    if not (.4 <= gm_ <= 4.0): probs.append(f"row {r['ID']}: the two clips start {gm_:.1f} m apart - not one capture? gap=1.2 used"); gm_ = 1.2
                except Exception as e: probs.append(f"row {r['ID']}: pair distance not read ({e}) - gap=1.2"); gm_ = 1.2
            g_ = float(gm_) * ppm_
            ca = fig(who[0], x=round(cx_ - g_ / 2), face=.6, mocap=ma_); cb = fig(who[1], x=round(cx_ + g_ / 2), face=-.6, mocap=mb_)
            if "holding" in kv: ca["holding"] = kv.pop("holding")
            sh["chars"] = [ca, cb]
            # 16. 12. (tempelhof78 row 15, his "všechno oprav" 23:09): a third named figure with clip3= stands one gap beyond the
            # second, facing the pair (the VO names three people meeting). RM_ACT3_OLD=1 = the third id is ignored as before.
            if len(who) > 2 and os.environ.get("RM_ACT3_OLD") != "1":
                if "clip3" not in kv: return None, probs + [f"row {r['ID']}: act with three figures needs clip3= for {who[2]}"]
                g3_ = float(kv.pop("gap3", gm_)) * ppm_
                c3_ = fig(who[2], x=round(cx_ + g_ / 2 + g3_), face=-.6, mocap=mc("3"))
                if "holding3" in kv: c3_["holding"] = kv.pop("holding3")  # "none" drops what the set's continuity would carry
                sh["chars"].append(c3_)
        try:  # how far the clip walks: a long walk leaves the closer depth camera
            from . import bvh as _BV
            for c_ in sh["chars"]:
                if isinstance(c_["mocap"], list): continue  # segments: chained at shot time (cue times)
                mo_ = _BV.motion_for(c_["mocap"], 25.0)
                if c_["mocap"].get("loop"):  # 11. 12. (W2.1): run mode walks on for ever - say how fast, not how far
                    sp_ = abs(mo_.root(mo_.n - 1)[0]) / 1000.0 / (mo_.n / 25.0)
                    if sp_ > .3: probs.append(f"row {r['ID']}: clip {c_['mocap']['clip']} in run mode moves {sp_:.1f} m/s - check the frame (stills)")
                    continue
                tr_ = max(abs(mo_.root(i)[0]) for i in range(mo_.n)) / 1000.0
                if tr_ > 1.5: probs.append(f"row {r['ID']}: clip {c_['mocap']['clip']} walks {tr_:.1f} m - check the frame (stills) or cut it with from= / to=")
        except SystemExit as e: probs.append(f"row {r['ID']}: {e}")
        except Exception as e: probs.append(f"row {r['ID']}: clip not readable ({e})")
    elif name == "map":  # 12. 12. (Hranice lack L7): paper_map from one row (references/maps.md). Layers take the cue words in
        # order (default names, zoom, move): each name fades in on its cue, zoom="id:span" re-frames on its cue, move draws on its cue
        sh["kind"] = "paper_map"; sh.pop("set", None)
        cen = str(kv.pop("center", "CSSR")); cen = [float(v) for v in cen.split(",")] if "," in cen else cen
        sh["views"] = [{"at": "+0", "center": cen, "span": int(kv.pop("span", 1150))}]
        order = [x.strip() for x in str(kv.pop("order", "names,zoom,move")).split(",") if x.strip()]
        names = [x.strip() for x in str(kv.pop("names", "")).split(";") if x.strip()]; i = 0; sh["names"] = []
        for k_ in order:
            if k_ == "names":
                for nm in names[:3]:
                    typ, _, val = nm.partition(":"); val, _, pos = val.partition("@")
                    e_ = {typ if typ in ("country", "city", "text") else "text": val or typ, "at": cue(i, .3)}
                    pos, _, sd_ = pos.partition(":") if os.environ.get("RM_MAPSIDE_OLD") != "1" else (pos, "", "")
                    if sd_ in ("left", "right"): e_["side"] = sd_  # 15. 12. (Tempelhof 78 row 43): city:Schönefeld@13.52/52.38:left = name left of the pin, off a route coming from the east
                    if pos: e_["pos"] = [float(v) for v in pos.split("/")]  # text:BAVARIA@11.9/49.0
                    sh["names"].append(e_); i += 1
            elif k_ == "zoom" and "zoom" in kv:
                zc, _, zs = str(kv.pop("zoom")).partition(":"); zc = [float(v) for v in zc.split("/")] if "/" in zc else zc
                sh["views"].append({"at": cue(i, 1.0), "center": zc, "span": int(float(zs or 600)), "dur": 2.6}); i += 1
            elif k_ == "move" and "move" in kv:
                sh["move"] = {"draw": str(kv.pop("move")), "at": cue(i, .5), "dur": 2.2}; i += 1
                if sh["move"]["draw"] == "route" and "route" in kv and os.environ.get("RM_MAPROUTE_OLD") != "1":
                    # 15. 12. (Tempelhof 78): route="Gdansk; 13.40/52.47" -> the route's places (a city name or lon/lat);
                    # before, the key stayed on the shot and the route had no points. RM_MAPROUTE_OLD=1 = as before
                    sh["move"]["route"] = [[float(v) for v in x.strip().split("/")] if "/" in x else x.strip()
                                           for x in re.split(r"[;,](?![\d.]*/)", str(kv.pop("route"))) if x.strip()]
        if not sh["names"]: sh.pop("names")
        if "layers" in kv: sh["layers"] = [x.strip() for x in str(kv.pop("layers")).split(",") if x.strip()]
        if i > len(cues): probs.append(f"row {r['ID']}: map has {i} layers but {len(cues)} cue words - add @\"word\" cues (one layer per cue)")
    elif name == "empty":  # 12. 12. (Hranice lack L11): a shot with no figure (aftermath, closing image, place); something moves on
        # every cue: each pops= entry "icon@x,y" appears on the next cue word (pop false = it is just there from the cue)
        sh["chars"] = []; pops = [x.strip() for x in str(kv.pop("pops", "")).split(";") if x.strip()]
        if not pops and not kv.get("weather") and not ("@" in str(kv.get("prop", "")).split("*")[0].split(";")[0] and os.environ.get("RM_PROPLIST_OLD") != "1" and str(kv.get("prop", "")).count("@") >= 2): probs.append(f"row {r['ID']}: empty shot with nothing moving - give pops= or weather=")
        for i, pp in enumerate(pops):
            ic, _, xy = pp.partition("@"); xs_ = [float(v) for v in (xy or "960,760").split(",")]
            sh.setdefault("props", []).append({"icon": ic, "x": int(xs_[0]), "y": int(xs_[1] if len(xs_) > 1 else 760), "s": .6, "pop": True, "at": cue(i, 0.05), "change_at": cue(i, 0.05)})
    elif name == "file":
        sh["kind"] = "file_doc"; sh.pop("set", None); doc = {}
        # 9. 12. (audit, shot 58): layers took the cue words by position (title, lines, strike, verdict, counter), so the counter
        # "57 PEOPLE THROUGH" landed on "twenty-one" (the guard's age). order=counter,title,lines gives the layers the cue words in
        # that order; the default order is the old one
        order = [x.strip() for x in str(kv.pop("order", "title,lines,strike,verdict,counter,clear")).split(",") if x.strip()]
        for k_ in ("title", "lines", "strike", "verdict", "counter", "clear"):
            if k_ not in order: order.append(k_)
        lines = [x.strip() for x in str(kv.pop("lines", "")).split(";") if x.strip()]  # ";" because "|" splits the table
        doc["lines"] = []; i = 0
        for k_ in order:
            nxt = lambda: cue(i, round(.2 + .15 * i, 2)) if i else cue(0, 0.05)
            if k_ == "title" and "title" in kv: doc["title"] = str(kv.pop("title")); doc["title_at"] = nxt(); i += 1
            elif k_ == "lines":
                for ln in lines[:6]: doc["lines"].append({"text": ln, "at": nxt()}); i += 1
            elif k_ == "strike" and "strike" in kv: doc["strikes"] = [{"line": int(kv.pop("strike")), "at": nxt()}]; i += 1
            elif k_ == "verdict" and "verdict" in kv: doc["verdict"] = {"text": str(kv.pop("verdict")), "at": nxt()}; i += 1
            elif k_ == "counter" and "counter" in kv:
                p_ = str(kv.pop("counter")).split(":"); doc["counter"] = {"to": _num(p_[0]), "at": nxt(), "label": p_[1] if len(p_) > 1 else "", "source": p_[2] if len(p_) > 2 else ""}; i += 1
            elif k_ == "clear" and kv.pop("clear", None): doc["clear_at"] = nxt(); i += 1
        miss = [k for k in ("title_at",) if k in doc and doc[k] is None] + [f"line {n + 1}" for n, l in enumerate(doc["lines"]) if l["at"] is None]
        if miss or i > len(cues): probs.append(f"row {r['ID']}: file has {i} layers but {len(cues)} cue words - add @\"word\" cues (one layer per cue)")
        if not doc["lines"]: doc.pop("lines")
        if "icons" in kv and os.environ.get("RM_FILEICONS_OLD") != "1":  # 13. 12. (Hranice F3 defect 4: one typed line on blank paper):
            # icons="dog@420,-60@dogs; warning@420,170@shoot" = drawn objects on the sheet (FileDoc icons, sheet-local x / y), each
            # fading in on its cue word of the row; *s = scale
            doc["icons"] = []
            for q_ in [x.strip() for x in str(kv.pop("icons")).split(";") if x.strip()]:
                q_, _, sc_ = q_.partition("*"); pp_ = q_.split("@"); xy_ = (pp_[1] if len(pp_) > 1 else "420,0").split(",")
                w_ = pp_[2].strip().strip('"') if len(pp_) > 2 else None
                if w_ and w_ not in cues: probs.append(f"row {r['ID']}: icon {pp_[0]} on \"{w_}\" - not a cue word of the row")
                doc["icons"].append({"icon": pp_[0].strip(), "x": int(float(xy_[0])), "y": int(float(xy_[1] if len(xy_) > 1 else 0)),
                                     "s": float(sc_ or 1.0), "at": w_ or (cues[0] if cues else None)})
        sh["doc"] = doc
    else:
        return None, [f"row {r['ID']}: unknown recipe '{name}' (works walk_in across deal sit close act file empty map)"]
    if "prone" in kv and sh.get("chars") and os.environ.get("RM_PRONEREC_OLD") != "1":
        # 13. 12. (Hranice F3 defect 2: in the climax he stood upright in the beam): prone=1 lays the first figure flat on its belly
        # (the 12 Dec prone drawing: head lifts on the cue words), no clip; crawl_to=x = he slides on the belly to x from cue 1;
        # ground=y = on a farther ground line (with border53 depth=1 the fence planes in front of y are drawn over him)
        kv.pop("prone"); c0_ = sh["chars"][0]; c0_.pop("mocap", None); c0_.pop("acts", None); c0_.pop("beats", None)
        c0_.update(prone=True, lift=list(cues), walk=False)
        if "ground" in kv: _GB.ground(c0_, set_, float(kv.pop("ground")))
        if "crawl_to" in kv:
            ct_ = float(kv.pop("crawl_to")); c0_["face"] = 1.0 if ct_ > float(c0_.get("x", 960)) else -1.0
            c0_["acts"] = [{"do": "walk", "to": round(ct_), "at": cue(0, 0.1), "slow": float(kv.pop("crawl_slow", 3.0))}]
    if "feet" in kv and sh.get("chars") and os.environ.get("RM_FEETY_OLD") != "1":
        # 19. 12. (tester tom-ella, Ella in the hall doorway): feet=y puts the first figure's feet on that floor line at the set's
        # own scale (a set whose back wall is drawn at 320 px/m: a doorway threshold), unlike ground= (perspective scaling)
        sh["chars"][0]["y"] = round(float(kv.pop("feet")))
    _gbn = ("works", "walk_in", "sit", "deal", "act", "across") + (("pair",) if os.environ.get("RM_PAIRCAM_OLD") != "1" else ())  # 13. 12.: a pair is framed from its cell too
    if gb and fc and name in _gbn:
        cam_ = _GB.camera(sh, r, fc, set_, _ppm(set_), hm, probs)
        if cam_ and os.environ.get("RM_DEPTH_OLD") != "1": _depth(sh, set_, hm, cam=cam_)
        elif cam_: sh["cam"] = {"zoom": [round(cam_[0], 3), round(cam_[1], 3)], "focus": [[round(cam_[2]), round(cam_[3])]] * 2}
    elif name in ("works", "walk_in", "sit", "deal", "act") and os.environ.get("RM_DEPTH_OLD") != "1":
        _depth(sh, set_, max(ms))
    if name == "walk_in" and os.environ.get("RM_WALKIN_OLD") != "1":  # 9. 12. (proof clip finding 1): he stood off screen at x -160 for the
        # whole shot. Start just outside the edge the camera really shows and cross it on the cue (shots.py "enter")
        z_ = sh.get("cam", {}).get("zoom", [1.0])[0]; fx_ = (sh.get("cam", {}).get("focus") or [[960, 540]])[0][0]
        half = .35 * _fig_m(set_, ms[0]); edge = fx_ - 960 / z_ if side == "left" else fx_ + 960 / z_
        c["x"] = round(edge - half if side == "left" else edge + half); c["acts"][0]["enter"] = round(edge)
    if "poses" in kv:  # 10. 12.: never into the shot as a raw key (old mode, or a recipe without body actions)
        kv.pop("poses"); probs.append(f"row {r['ID']}: poses= " + ("ignored (RM_RECIPEACT_OLD=1)" if not _act_on() else f"is for works / deal / close, not {name}"))
    _plist = [str(kv.pop("prop"))] if "prop" in kv else []
    if _plist and os.environ.get("RM_PROPLIST_OLD") != "1":  # 13. 12. (Hranice row 82: motorbike + empty chair): prop="a@x,y; b@x,y*s"
        _plist = [x.strip() for x in _plist[0].split(";") if x.strip()]
    for _pv in _plist:
        _ps = None
        if "*" in _pv and os.environ.get("RM_PROPLIST_OLD") != "1": _pv, _, _ps = _pv.partition("*")  # *s = prop scale (vehicles 0.8 at 320 px/m)
        pv_ = _pv.split("@"); ic = pv_[0].strip(); xy_ = (pv_[1] if len(pv_) > 1 else "").split(",")
        pp_ = {"icon": ic, "x": int(float(xy_[0] or 1400)), "y": 1050, "pop": False}
        if _ps: pp_["s"] = float(_ps)
        if os.environ.get("RM_PROPCUE_OLD") != "1":  # 12. 12. (Hranice lacks 5): prop=spark@x,y@spark = at x, y, it acts on that cue word
            if len(xy_) > 1 and xy_[1]: pp_["y"] = int(float(xy_[1]))
            if len(pv_) > 2 and pv_[2]:
                cw_ = pv_[2].strip().strip('"')
                if cw_ not in cues: probs.append(f"row {r['ID']}: prop {ic} on \"{cw_}\" - not a cue word of the row (@\"{cw_}\")")
                pp_["change_at"] = cw_
        sh.setdefault("props", []).append(pp_)
    if name == "empty":  # 14. 12. (b59): an empty row is framed from its cell too (gbuild.camera_empty, RM_EMPTYCAM_OLD)
        if gb: _GB.camera_empty(sh, fc, kv)
        kv.pop("focus", None)
    if "look" in kv and os.environ.get("RM_LOOK_OLD") != "1":  # 15. 12. (his "Ano" 18:40 to the Submarine diagnosis): the eye line.
        # look=<x>[,<y>] = the drawn thing he looks at (set x), look=camera = into the lens. The face must point at it: a cell that
        # faces the other way is an ERROR here (fix the cell or the thing's place), never a silent turn. RM_LOOK_OLD=1 = key ignored
        lk_ = str(kv.pop("look")).strip()
        if lk_ != "camera":
            try: lx_ = [float(v) for v in lk_.split(",")][:2]
            except ValueError: lx_ = None; probs.append(f"ERROR: row {r['ID']}: look={lk_} - write look=x[,y] (set px) or look=camera")
            tgt_ = [c_ for c_ in (sh.get("chars") or []) if isinstance(c_, dict)][:1] if sh.get("kind") != "closeup" else [sh]
            for c_ in (tgt_ if lx_ else []):
                fx_ = float(c_.get("x", c_.get("cx", 640 if c_.get("side") == "left" else 1280))); f0_ = float(c_.get("face", .6))
                if abs(lx_[0] - fx_) > 40 and f0_ * (lx_[0] - fx_) < 0:
                    probs.append(f"ERROR: row {r['ID']}: look={lk_} is on his {'left' if lx_[0] < fx_ else 'right'} but he faces {'R' if f0_ > 0 else 'L'} - turn the cell or move the thing")
                c_["look_at"] = lx_
        else: sh["look_at"] = "camera"
    if "crew" in kv and os.environ.get("RM_CREW_OLD") != "1":  # 18. 12. (petrov83, his 18:07 "vrstvením na sebe, za sebe", "Jo" 18:19)
        _crew(sh, r, kv, set_, cast, mm, probs)
    kv.pop("_vposes", None); kv.pop("_segs", None); sh.update(kv)
    if r["world"].upper() == "SCENE" and name != "file" and not cues: probs.append(f"row {r['ID']}: SCENE recipe without cue words: the figure only stands")
    return sh, probs


def _crew(sh, r, kv, set_, cast, mm, probs):
    """18. 12. (petrov83): crew=a,b,c seats more figures at the set's own operator seats (set info "seats"), seated from the
    cut, each with small working beats of its own (staggered fractions of the shot, not the row's cue words, so they never move
    in unison). Seats fill nearest the frame centre first, front row before back row; the back row stands on its farther
    floor line, scaled with it, and is drawn behind the row's figure, the front row in front. Facing follows the console
    (back to us at a console in front of him, 3/4 toward a console beside him). Heights: the scale cell, else the cast
    height x 1.75 m. Only sets with a crew_seats() table (bunker_hall). RM_CREW_OLD=1 = key ignored, as before."""
    ids = [w for w in str(kv.pop("crew")).split(",") if w.strip()]
    try:
        from .curtain_p83 import crew_seats
        seats = crew_seats(set_, str(kv.get("view", "wide")))
    except Exception as e: seats = None; probs.append(f"row {r['ID']}: crew= - seats not read ({e})")
    if not seats: probs.append(f"row {r['ID']}: crew= - set '{set_}' has no operator seats table"); return
    # a seat whose head would stand right behind the row's own figure (within half its body width) is skipped: one head behind
    # the other read as one body (scratch still, view reverse, back seat 948 behind Petrov at 983); a shoulder behind stays
    occ_ = [(float(c_.get("x", 960)), .35 * _fig_m(set_, mm.get(str(c_.get("id", "")).lower()) or float((cast.get(c_.get("id")) or {}).get("height", 1.0)) * 1.75))
            for c_ in (sh.get("chars") or []) if isinstance(c_, dict)]
    seats = [q for q in seats if all(abs(q["x"] - x_) >= h_ for x_, h_ in occ_)]
    cam_ = sh.get("cam") or {}
    if cam_.get("zoom") and cam_.get("focus"):  # a seat outside the frame the row's camera shows is not used (view wide: the back consoles)
        z_ = float(cam_["zoom"][0]); fx_ = float(cam_["focus"][0][0])
        seats = [q for q in seats if fx_ - 960 / z_ + 60 <= q["x"] <= fx_ + 960 / z_ - 60]
    if len(ids) > len(seats): probs.append(f"row {r['ID']}: crew= has {len(ids)} figures, {len(seats)} free seats in the frame - the rest left out"); ids = ids[:len(seats)]
    back_, front_ = [], []
    for j, (w, st_) in enumerate(zip(ids, seats)):
        if w not in cast: probs.append(f"row {r['ID']}: crew '{w}' is not in the story cast")
        m_ = mm.get(w.lower()) or round(float((cast.get(w) or {}).get("height", 1.0)) * 1.75, 3)
        s_ = _scale(set_, cast.get(w), m_)
        c = {"id": w, "x": int(st_["x"]), "y": int(st_["y"]), "sit": round(.45 * (_ppm(set_) or 320) * st_["k"], 1), "face": st_["face"]}
        if s_: c["s"] = round(s_ * st_["k"], 4)
        if st_.get("view"): c["view"] = st_["view"]
        f0_ = st_["face"]; sg_ = 1.0 if f0_ >= 0 else -1.0; P_ = st_.get("poses", ("reach_r", "think"))
        c["beats"] = [{"at": round(min(.95, .12 + .17 * j + .38 * i), 2), "face": round(f0_ + sg_ * (.1 if i % 2 == 0 else -.06), 2),
                       "pose": P_[(i + j) % len(P_)]} for i in range(3) if .12 + .17 * j + .38 * i < .95]
        (back_ if st_["row"] == "back" else front_).append(c)
    sh["chars"] = back_ + list(sh.get("chars") or []) + front_


_IDS_ALL = set(); _UNKNOWN = set()  # 12. 12. (task 5): figure ids of every recipe in the shot list; verbs not in verbs.json
HELD = os.environ.get("RM_HELDPOSE_OLD") != "1"  # 12. 12. (Fable grammar task 4)
DROP_VERBS = ("drops", "buries", "puts", "burns")
OTSPOV = os.environ.get("RM_OTSPOV_OLD") != "1"  # 12. 12. (Hranice lacks 1): close + framing ots / pov
CARRY_ALL = os.environ.get("RM_CARRYALL_OLD") != "1"  # 12. 12. (Hranice lacks 4): a hand-over / let-go ends the carry on every set


class _CloseFig(dict):
    """a close-up shot seen as one figure for _carry: id = "who", holding read and written on the shot"""
    def __init__(self, sh): super().__init__(); self.sh = sh
    def get(self, k, d=None): return self.sh.get("who") if k == "id" else self.sh.get(k, d)
    def __getitem__(self, k): return self.sh["who"] if k == "id" else self.sh[k]
    def __setitem__(self, k, v): self.sh[k] = v
    def pop(self, k, *d): return self.sh.pop(k, *d)


def _dropped(r, sh, cont):
    """12. 12. (task 4): "<who> drops / buries / puts / burns the <thing>" in the act column ends the carry of that thing
    after this row (row 25 buries the cutters - row 71 no longer holds them)"""
    st_ = sh.get("set"); c = cont.get(st_ or "", {}).get("hold", {})
    act = (r.get("act") or "").lower()
    for fid, item in list(c.items()):
        words = [w for w in re.split(r"[_\W]+", str(item).lower()) if len(w) > 2]
        if any(re.search(r"\b" + v + r"\b[^@.;]{0,30}?\b" + re.escape(w), act) for v in DROP_VERBS for w in words):
            c.pop(fid, None); print(f"CARRY: row {r['ID']}: {fid} lets go of {item} (act: '{next(v for v in DROP_VERBS if v in act)}') - later shots on {st_ if not CARRY_ALL else 'every set'} without it")
            if CARRY_ALL:  # 12. 12. (Hranice lacks 4): let go is let go on every set
                for c2 in cont.values():
                    if c2.get("hold", {}).get(fid) == item: c2["hold"].pop(fid, None)


def _held_faces(r, sh):
    """12. 12. (task 4): a two-hand face pose (kit.FACE_BOTH) on a figure that holds something -> ERROR text"""
    from .kit import FACE_BOTH
    out = []
    figs = [(sh.get("who"), sh.get("holding"), sh.get("beats", []))] if sh.get("who") and not sh.get("chars") else \
           [(c.get("id"), c.get("holding"), list(c.get("beats", []) or []) + list(c.get("acts", []) or [])) for c in sh.get("chars", []) or []]
    for fid, h, bs in figs:
        bad = sorted({b.get("pose") for b in bs if isinstance(b, dict) and b.get("pose") in FACE_BOTH})
        if h and h != "none" and bad:
            out.append(f"row {r['ID']}: {fid} holds {h} and the pose {', '.join(bad)} takes both hands to the face - use flinch or holding=none")
    return out


def _carry(sh, cont, fill):
    """9. 12. (Fable §6 item 5): continuity by construction. A shot inherits time and weather, and each figure what it
    holds, from the previous shot on the same set unless it sets them ("holding": "none" drops it). RM_CONTINUITY_OLD=1 = off."""
    st_ = sh.get("set")
    if not st_: return
    c = cont.setdefault(st_, {"hold": {}})
    if fill:
        for k in ("time", "weather"):
            if k not in sh and k in c: sh[k] = c[k]
    figs = list(sh.get("chars", []) or [])
    if HELD and sh.get("who") and not figs: figs = [sh]  # 12. 12. (task 4): a close-up's figure is the shot ("who" + "holding")
    for ch in figs:
        if ch is sh: ch = _CloseFig(sh)
        h = ch.get("holding")
        if fill and h is None and c["hold"].get(ch.get("id")):
            rcv_ = {it.get("b") for it in sh.get("interact", []) or [] if it.get("type") == "give"} if os.environ.get("RM_GIVEHELD_OLD") != "1" else set()
            # 16. 12. (tempelhof78 row 52: Petra already held the pistol the officer then handed her - two pistols): the figure who
            # receives a thing in this shot does not also carry what it held in the last shot on this set. RM_GIVEHELD_OLD=1 = as before
            if ch.get("id") not in rcv_: ch["holding"] = c["hold"][ch["id"]]
        if ch.get("holding") == "none": ch.pop("holding"); c["hold"].pop(ch.get("id"), None)
        elif ch.get("holding"): c["hold"][ch.get("id")] = ch["holding"]
    for it in sh.get("interact", []) or []:  # 10. 12.: after a hand-over b holds the thing and a no longer does
        if it.get("type") == "give" and it.get("prop") and os.environ.get("RM_DEALGIVE_OLD") != "1":
            c["hold"].pop(it.get("a"), None); c["hold"][it.get("b")] = it["prop"]
            if CARRY_ALL:  # 12. 12. (Hranice lacks 4): the thing a gave away no longer follows him onto other sets (row 55 -> 56, 74, 79)
                for c2 in cont.values():
                    if c2 is not c and c2.get("hold", {}).get(it.get("a")) == it["prop"]: c2["hold"].pop(it.get("a"), None)
    for k in ("time", "weather"):
        if k in sh: c[k] = sh[k]


def keys_sha(P):
    """sha of shotlist.md that keys.json "_built" must carry (12 Dec, task 3: the pilot comes from build, never typed)"""
    import hashlib
    return hashlib.sha1(open(os.path.join(P, "shotlist.md"), "rb").read()).hexdigest()[:12]


def keys_ok(P):
    """-> (ok, why) for P/keys.json before `stills --keys` / `animatic --keys`"""
    if os.environ.get("RM_BUILDKEEP_OLD") == "1": return True, ""
    kp = os.path.join(P, "keys.json")
    if not os.path.exists(kp): return False, f"no keys.json - `python3 -m engine build {P} --keys <IDs>`"
    b = json.load(open(kp, encoding="utf-8")).get("_built") or {}
    if b.get("by") != "build --keys": return False, f"keys.json was not written by build - `python3 -m engine build {P} --keys <IDs>` (never type it)"
    if not os.path.exists(os.path.join(P, "shotlist.md")) or b.get("shotlist") != keys_sha(P):
        return False, f"keys.json is older than shotlist.md - `python3 -m engine build {P} --keys {','.join(b.get('ids', [])) or '<IDs>'}`"
    return True, ""


def build(P, force=False, dry=False, keys=None):
    keep = os.environ.get("RM_BUILDKEEP_OLD") == "1"
    if not keep: force = True  # 12. 12. (Fable grammar task 3): recipe rows are always rebuilt
    hdr, rows, bad = parse(os.path.join(P, "shotlist.md"))
    for lv, m in bad: print(f"{lv}: {m}")
    sp = os.path.join(P, "story.json"); kp = os.path.join(P, "keys.json")
    if not os.path.exists(sp) and os.path.exists(kp) and (keys is not None or os.environ.get("RM_GCHECK_OLD") != "1"):  # before G3 the
        # cast lives in keys.json; a new story.json starts from it (12. 12., task 7: gcheck needs the cast; RM_GCHECK_OLD=1 = empty cast)
        story = json.load(open(kp, encoding="utf-8")); story.pop("_built", None); story["shots"] = []
    else: story = json.load(open(sp, encoding="utf-8")) if os.path.exists(sp) else {"title": os.path.basename(P), "cast": {}, "shots": []}
    cast = story.get("cast") or {}
    have = {str(s.get("sl") if not isinstance(s.get("sl"), list) else s["sl"][0]): i for i, s in enumerate(story.get("shots", []))}
    new, todo, probs, made = [], [], [], 0; cont = {}; herr = []
    _IDS_ALL.clear(); _UNKNOWN.clear()
    for r_ in rows:
        t_ = (r_.get("recipe") or "").split()
        if len(t_) > 1 and "=" not in t_[1]: _IDS_ALL.update(w.lower() for w in t_[1].split(",") if w)
    for r in rows:
        sh, pr = compile_row(r, cast); probs += pr
        if sh is not None and r.get("text"):  # 13. 12.: the `text` column -> "ontext" (engine/ontext.py; RM_TEXT_OLD=1 = ignored)
            from . import ontext as _OT
            if not _OT.OFF:
                its, bd = _OT.parse(r["text"])
                herr += [f"row {r['ID']}: {m}" for lv, m in bd if lv == "ERROR"]; probs += [f"row {r['ID']}: {m}" for lv, m in bd if lv != "ERROR"]
                if its: sh["ontext"] = its
        if sh is not None and r.get("cut"):  # 18. 12. (his "2" 21:46): the `cut` column -> the engine's "trans" (engine/cutcol.py; RM_CUTCOL_OLD=1 = ignored)
            from . import cutcol as _CC
            if not _CC.OFF:
                tr_, bd_ = _CC.parse(r["cut"])
                herr += [f"row {r['ID']}: {m}" for lv, m in bd_ if lv == "ERROR"]
                if tr_: sh["trans"] = tr_
        if sh is not None and r.get("sound"):  # 14. 12.: the `sound` column -> sfx / ambience / music (engine/soundcol.py; RM_SOUNDCOL_OLD=1 = ignored)
            from . import soundcol as _SC
            if not _SC.OFF:
                sp_, bd_, _ = _SC.parse(r["sound"])
                herr += [f"row {r['ID']}: {m}" for lv, m in bd_ if lv == "ERROR"]; probs += [f"row {r['ID']}: {m}" for lv, m in bd_ if lv != "ERROR"]
                sh.update(sp_)
        if sh is None:
            if r["ID"] not in have: todo.append(r["ID"])
            if r["ID"] in have: new.append(story["shots"][have[r["ID"]]])
            continue
        if r["ID"] in have and not force: new.append(story["shots"][have[r["ID"]]]); _carry(new[-1], cont, False); continue
        _carry(sh, cont, os.environ.get("RM_CONTINUITY_OLD") != "1"); new.append(sh); made += 1
        if HELD: herr += _held_faces(r, sh); _dropped(r, sh, cont)
    ids = {r["ID"] for r in rows}
    extra = [s for s in story.get("shots", []) if str(s.get("sl") if not isinstance(s.get("sl"), list) else s["sl"][0]) not in ids]
    herr += [p[7:] for p in probs if p.startswith("ERROR: ")]; probs = [p for p in probs if not p.startswith("ERROR: ")]
    for p in probs: print("CHECK:", p)
    if _UNKNOWN: print("CHECK: verbs not in engine/data/verbs.json (no movement written): " + ", ".join(f"{v} ({i})" for v, i in sorted(_UNKNOWN, key=lambda x: (x[0], x[1]))))
    for e in herr: print("ERROR:", e)  # 12. 12. (task 4): written, but build exits 1
    if extra: print(f"CHECK: {len(extra)} story shot(s) carry no shot-list ID of this list - kept at the end, fix or delete them")
    story["shots"] = new + extra
    from . import gbuild as _GB
    if _GB.on(): story.setdefault("camera", {})["auto_push"] = False  # 12. 12. (his 15:27): no automatic push; a push is written
    if keys is not None:
        rc_ = _write_keys(P, story, new, rows, made, keys, dry)
        if not rc_ and not dry: rc_ = _gcheck(P, True)
        return rc_ or (1 if herr else 0)
    if dry: print(json.dumps(new, indent=1, ensure_ascii=False)[:6000])
    else: json.dump(story, open(sp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"build: {made} shot(s) from recipes, {len(new) - made} kept, TODO by hand: {', '.join(todo) or 'none'}" + (" (dry run)" if dry else f" -> {sp}"))
    print("next: fill the TODO rows; gcheck 0 ERRORs; pilot: `build --keys <IDs>`; after G3 `plan`, `stills --rulers`, `animatic`, `report`")
    gc_ = _gcheck(P, False) if not dry and not todo else 0
    return 1 if herr or gc_ else 0


def _gcheck(P, keys):
    """12. 12. (Fable grammar task 7): gcheck B1-B10 on what build just wrote -> 1 on any ERROR"""
    from . import gcheck as _GC
    if _GC.OFF: return 0
    try: res = _GC.run(P, keys)
    except SystemExit as e:
        if "cast" in str(e): print(f"GCHECK: not run ({e}) - fill the cast in story.json, then build again"); return 0
        print(f"GCHECK: not run ({e})"); return 1
    except Exception as e: print(f"GCHECK: not run ({type(e).__name__}: {e})"); return 1
    for l_ in _GC.lines(res): print(l_)
    ne = sum(1 for r_ in res if r_[0] == "ERROR")
    print(f"gcheck: {ne} ERROR(s), {len(res) - ne} WARN(s) -> {_GC.out_path(P, keys)}")
    return 1 if ne else 0


def _write_keys(P, story, new, rows, made, keys, dry):
    """`build --keys`: keys.json = the story top level + the built shots of these rows (12 Dec, Fable grammar task 3)"""
    want = [k.strip() for k in str(keys).split(",") if k.strip()]
    if not want: print("ERROR: build --keys needs shot-list IDs, e.g. --keys 1,2,71"); return 1
    if len(want) > 12: print(f"ERROR: build --keys: {len(want)} IDs, at most 12 key shots"); return 1
    rid = {r["ID"] for r in rows}; rec = {r["ID"] for r in rows if (r.get("recipe") or "").strip() not in ("", "-", "\u2014")}
    miss = [k for k in want if k not in rid]; norec = [k for k in want if k in rid and k not in rec]
    if miss: print(f"ERROR: build --keys: no shot-list row {', '.join(miss)}"); return 1
    if norec: print(f"ERROR: build --keys: row {', '.join(norec)} has no recipe - a key shot is built, never typed"); return 1
    sl = lambda s: str(s.get("sl") if not isinstance(s.get("sl"), list) else s["sl"][0])
    shots = [s for s in new if sl(s) in want]
    if len(shots) != len(want): print("ERROR: build --keys: a key row compiled to no shot (see CHECK lines)"); return 1
    out = {k: v for k, v in story.items() if k != "shots"}
    out["_built"] = {"by": "build --keys", "shotlist": keys_sha(P), "ids": [sl(s) for s in shots]}
    out["shots"] = shots
    if dry: print(json.dumps(shots, indent=1, ensure_ascii=False)[:6000])
    else: json.dump(out, open(os.path.join(P, "keys.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"build --keys: {len(shots)} key shot(s) {', '.join(out['_built']['ids'])} from the same build as story.json (story.json not written)"
          + (" (dry run)" if dry else f" -> {os.path.join(P, 'keys.json')}"))
    print("next: `stills --keys --rulers`, then `animatic --keys --mix` (the pilot)")
    return 0
