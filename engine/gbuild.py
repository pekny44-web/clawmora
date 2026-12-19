"""Grammar carried by `build` (12 Dec 2026, Fable plan docs/fable/FABLE-GRAMATIKA-DO-VIDEA-2026-12-12.md task 2; his "ano začni" 15:38).

The shot list's framing cell (engine/shotlint.frame_cell: size, side, third[, push|pull]) and scale cell become the shot's camera
and figure, with no hand step after `build`:
  size   -> cam.zoom: the hero's height = the size's target share of the frame (TARGET, inside gates.json grammar.size_bands),
            never below zoom 1.0 (the plate edge). A size the set cannot reach is a build problem "LACK:" (lacks list).
  third  -> cam.focus x: the hero (a pair: its middle) on screen x 640 / 960 / 1280; if the plate edge stops the camera,
            the figure moves instead.
  side   -> the figure's face: front .15, 3/4 .6, profile 1.0, sign R = + (as walk_in from=left); front turns toward the
            frame's centre (looking room). Replaces the recipe's face=.
  push / pull -> a written zoom of gates shots.common.push_in_pct_max %; otherwise the camera is locked (equal zooms).
  scale  -> "<Name> <m> m" gives the figure's height (replaces m=); "<m> m = <px> px" must match the set's px/m within 2 %.
The story gets "camera": {"auto_push": false} (his 15:27: no automatic push). Foreground and multiplane stay (recipes._depth).
RM_GBUILD_OLD=1 = the old recipes._depth camera (figure ~55 %, x1.04 push), recipe face= / m= as before.
"""
import json, os, re

TARGET = {"xwide": 18.0, "wide": 45.0, "mlong": 65.0, "medium": 92.0}   # % of the frame height (Fable task 2)
THIRD_X = {"left": 640.0, "center": 960.0, "right": 1280.0}
SIDE_FACE = {"front": .15, "3/4": .6, "profile": 1.0}
FLOOR_Y = 1050.0
Z_MAX = 3.0
GROUND_OFF = os.environ.get("RM_GROUND_OLD") == "1"  # 12. 12. (Hranice lacks 2-3): ground= and a far xwide


def on():
    return os.environ.get("RM_GBUILD_OLD") != "1" and os.environ.get("RM_FRAMECELL_OLD") != "1"


def _gates():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    try: return json.load(open(os.path.join(root, "comradeyou", "gates.json"), encoding="utf-8"))
    except Exception: return {}


def band(h, bands):
    return "xwide" if h < bands[0] else "wide" if h <= bands[1] else "mlong" if h < bands[2] else "medium" if h < bands[3] else "close"


def metres(r, ppm, probs):
    """{name: metres} from the scale cell ("Pavel 1.75 m = 560 px (320 px/m)"); door / bed / sheet entries are skipped."""
    out = {}
    for part in re.split(r";", r.get("scale", "")):
        m = re.match(r"\s*([A-Za-z][\w]*)\s+(\d+(?:\.\d+)?)\s*m\b(?:\s*=\s*(\d+)\s*px)?", part)
        if not m: continue
        name, mv, px = m.group(1).lower(), float(m.group(2)), m.group(3)
        if name in ("door", "bed", "sheet", "map", "table", "railing", "counter"): continue
        out[name] = mv
        if px and ppm and abs(float(px) - mv * ppm) > .02 * mv * ppm:
            probs.append(f"row {r['ID']}: scale cell says {name} {mv} m = {px} px, the set has {ppm} px/m ({mv * ppm:.0f} px)")
    return out


def horizon(set_):
    """12. 12. (Hranice lacks 2-3): y where a side-on set's ground plane vanishes (engine/data/sets_scale.json "horizon"), or None"""
    if GROUND_OFF: return None
    try: d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "sets_scale.json"), encoding="utf-8"))
    except Exception: return None
    h = (d.get(set_ or "") or {}).get("horizon")
    return float(h) if h is not None else None


def ground(c, set_, y):
    """put figure c with its feet at y on the set's ground plane: scale x (y - horizon) / (floor - horizon); -> k or None"""
    hz = horizon(set_)
    if hz is None or not FLOOR_Y > float(y) > hz: return None
    k = (float(y) - hz) / (FLOOR_Y - hz)
    c["y"] = round(float(y)); c["ground_k"] = round(k, 4)
    if c.get("s"): c["s"] = round(float(c["s"]) * k, 4)
    return k


def face(fc):
    """face value from the framing cell, or None (two / behind / pov: the recipe decides)."""
    side = (fc or {}).get("side") or ""
    if side == "front": f = SIDE_FACE["front"]
    elif side.startswith("3/4 "): f = SIDE_FACE["3/4"]
    elif side.startswith("profile "): f = SIDE_FACE["profile"]
    else: return None
    if side.endswith(" l"): return -f
    if side.endswith(" r"): return f
    return -f if fc.get("third") == "right" else f  # front: toward the frame's centre


EMPTY_Z = {"xwide": 1.0, "wide": 1.2, "mlong": 1.45, "medium": 1.8}


def camera_empty(sh, fc, kv):
    """14. 12. (b59 window 7: report SET+CAMERA, twelve sea62 rows with one camera): an `empty` row (no figure) is framed from
    its cell too. Size -> zoom (xwide 1.0 = the whole plate and no cam key, wide 1.2, mlong 1.45, medium 1.8); the subject is
    focus=x,y of the recipe (set px), else the middle of the row's cue props; the named third puts it left / right of centre;
    the camera stops at the plate edge. RM_EMPTYCAM_OLD=1 = the plate's own camera for every empty row."""
    f = kv.pop("focus", None); z = EMPTY_Z.get((fc or {}).get("size"))
    # 19. 12. (petrov83 assembly, report SET+CAMERA, his 03:44 "první všechno oprav"): an xwide empty row (whole plate, a
    # full-frame diagram or insert) takes the cell's push / pull too: a slow 3 % move on the frame centre (gates
    # shots.common.push_in_pct_max), so full-frame rows on one plate are three framings (still, push, pull) and nothing
    # is cropped. RM_XWIDEPUSH_OLD=1 = xwide stays locked, as before.
    if (z == 1.0 and (fc or {}).get("cam") in ("push", "pull") and not sh.get("cam") and os.environ.get("RM_EMPTYCAM_OLD") != "1"
            and os.environ.get("RM_XWIDEPUSH_OLD") != "1"):
        G = _gates(); p = float(((G.get("shots") or {}).get("common") or {}).get("push_in_pct_max", 3)) / 100.0; z1 = round(1.0 + p, 3)
        sh["cam"] = {"zoom": [1.0, z1] if fc["cam"] == "push" else [z1, 1.0], "focus": [[960, 540], [960, 540]]}; return
    if os.environ.get("RM_EMPTYCAM_OLD") == "1" or not z or z <= 1.0 or sh.get("cam"): return
    if f is not None: px, py = [float(v) for v in str(f).split(",")[:2]]
    else:
        ps = [p for p in sh.get("props", []) if p.get("change_at") is not None] or sh.get("props", [])
        if not ps: return
        px = sum(float(p["x"]) for p in ps) / len(ps); py = sum(float(p["y"]) for p in ps) / len(ps)
    fx = px + {"left": 320.0, "right": -320.0}.get((fc or {}).get("third"), 0.0) / z
    fx = min(max(fx, 960 / z), 1920 - 960 / z); fy = min(max(py, 540 / z), 1080 - 540 / z)
    sh["cam"] = {"zoom": [z, z], "focus": [[round(fx), round(fy)], [round(fx), round(fy)]]}
    # 18. 12. (petrov83 row 13, Astra's "pull back"): the cell's push / pull token was dropped on empty rows; now the same
    # written zoom as figure rows (gates shots.common.push_in_pct_max). RM_EMPTYPULL_OLD=1 = locked, as before.
    mv = (fc or {}).get("cam")
    if mv in ("push", "pull") and os.environ.get("RM_EMPTYPULL_OLD") != "1":
        G = _gates(); p = float(((G.get("shots") or {}).get("common") or {}).get("push_in_pct_max", 3)) / 100.0
        z1 = round(z * (1 + p), 3); sh["cam"]["zoom"] = [z, z1] if mv == "push" else [z1, z]
    # 18. 12. (petrov83 row 13, his 20:26 "Jo"): pull_big = from twice the cell's zoom on the subject (focus=) out to the
    # cell's frame, push_big the other way, over the first 2.0 s of the shot (cam keys, ease inout); counted by
    # camx.big_moves (cam "big"). RM_BIGMOVE_OLD=1 = no such token (the cell is refused by lint-shots).
    if mv in ("push_big", "pull_big") and os.environ.get("RM_BIGMOVE_OLD") != "1":
        zb = round(min(z * 2.0, 3.0), 3); cx = min(max(px, 960 / zb), 1920 - 960 / zb); cy = min(max(py, 540 / zb), 1080 - 540 / zb)
        near = {"zoom": zb, "focus": [round(cx), round(cy)]}; far = {"zoom": z, "focus": [round(fx), round(fy)]}
        a, b = (near, far) if mv == "pull_big" else (far, near)
        sh["cam"] = {"keys": [dict(a, at="+0"), dict(b, at="+2.0", ease="inout")], "big": mv, "drift": False}


def camera(sh, r, fc, set_, ppm, hero_m, probs):
    """cam.zoom / cam.focus of a recipe shot from its framing cell; moves the figure when the plate edge stops the camera.
    Returns (z0, z1, fx, fy) for recipes._depth (foreground), or None when the shot keeps its own camera."""
    size = (fc or {}).get("size")
    if size not in TARGET or not ppm or not sh.get("chars"): return None
    G = _gates(); bands = (G.get("grammar") or {}).get("size_bands", [25, 55, 75, 110])
    fig = float(hero_m) * float(ppm)                       # design px of the hero
    z = max(1.0, min(Z_MAX, TARGET[size] / 100.0 * 1080.0 / fig))
    h = 100.0 * fig * z / 1080.0
    if size == "xwide" and band(round(h, 1), bands) != size and z <= 1.0 and horizon(set_) is not None:
        # 12. 12. (Hranice lacks 3): the plate cannot zoom out past 1.0, so the figures stand farther back on the ground plane
        k = TARGET["xwide"] / h; gy = horizon(set_) + k * (FLOOR_Y - horizon(set_))
        if all(ground(c, set_, gy) for c in sh["chars"] if "y" not in c):
            fig *= k; h *= k
            for c in sh["chars"]:  # a far walker at a fraction of the size would need the whole shot to come in: he starts inside
                for a in c.get("acts", []) or []:
                    if a.get("do") == "walk" and a.get("enter") is not None:
                        a.pop("enter"); c["x"] = 480 if float(c.get("face", 1)) > 0 else 1440
    if band(round(h, 1), bands) != size:
        probs.append(f"LACK: row {r['ID']}: size {size} not reachable on set '{set_}' (hero {h:.0f} % of the frame at zoom {z:.2f}; lacks list)")
    # vertical: full-body sizes keep the feet in frame with a small margin; medium puts the head near the top
    hs = fig * z
    fl_ = max([float(c.get("y", FLOOR_Y)) for c in sh["chars"]] or [FLOOR_Y])  # the nearest feet (a far xwide: the raised ground)
    if size == "medium":  # 14. 12. (b59 window 4): .07 cut the crown, a cap or hair above the ruler height; .12 keeps them (RM_MEDHEAD_OLD=1 = .07)
        head_sy = (.07 if os.environ.get("RM_MEDHEAD_OLD") == "1" else .12) * 1080; feet_sy = head_sy + hs
    else: feet_sy = 1080 - max(30.0, (1080 - hs) * .3)
    fy = fl_ - (feet_sy - 540) / z
    fy = min(max(fy, 540 / z), 1080 - 540 / z)
    # horizontal: the hero (a pair: its middle) on the named third
    xs = []
    for c in sh["chars"]:
        to = [a["to"] for a in c.get("acts", []) if a.get("do") == "walk" and "to" in a]
        xs.append(float(to[-1] if to else c.get("x", 960)))
    third = fc.get("third")
    if third == "crosses" or sh.get("kind") == "walk": fx = 960.0
    else:
        hx = (min(xs) + max(xs)) / 2 if fc.get("side") == "two" or len(xs) > 1 else xs[0]
        X = THIRD_X.get(third, 960.0); fx = hx - (X - 960.0) / z
        fxc = min(max(fx, 960 / z), 1920 - 960 / z)
        anch_ = any(c.get("anchor") for c in sh["chars"]) and os.environ.get("RM_ANCHOR_OLD") != "1"
        # 18. 12. (petrov83 rows 1-2): a figure seated at the set's own furniture (sit at_desk=1: Petrov at the duty desk) was
        # moved with the others when the plate edge stopped the camera - off his chair, the walk off the platform. Anchored
        # figures stay; the camera stops at the edge and he sits off the named third (CHECK line). RM_ANCHOR_OLD=1 = moved as before
        if abs(fxc - fx) > .5 and anch_:
            probs.append(f"row {r['ID']}: the plate edge stops the camera - the seated figure stays at his desk, off the {third} third")
        if abs(fxc - fx) > .5 and not anch_:  # the plate edge stops the camera: the figures move instead
            dx = (fxc + (X - 960.0) / z) - hx
            for c in sh["chars"]:
                if "x" in c and not (c.get("acts") and c["acts"][0].get("enter") is not None): c["x"] = round(float(c["x"]) + dx)
                for a in c.get("acts", []) or []:
                    if a.get("do") == "walk" and "to" in a: a["to"] = round(float(a["to"]) + dx)
            fx = fxc
    z1 = z
    p = float(((G.get("shots") or {}).get("common") or {}).get("push_in_pct_max", 3)) / 100.0
    if fc.get("cam") == "push": z1 = z * (1 + p)
    elif fc.get("cam") == "pull": z, z1 = z * (1 + p), z
    fy = min(max(fy, 540 / min(z, z1)), 1080 - 540 / min(z, z1)); fx = min(max(fx, 960 / min(z, z1)), 1920 - 960 / min(z, z1))
    return z, z1, fx, fy


# ---- 12. 12. (Fable grammar task 5): verbs of the act column -> movement, engine/data/verbs.json -------------------------
VERBS_OFF = os.environ.get("RM_VERBS_OLD") == "1"
NOUN_BODY = os.environ.get("RM_HANDSNOUN_OLD") != "1"  # 12. 12. (Hranice lacks 6)
_VT = None
BODY = {"hand", "hands", "fist", "jaw", "eyes", "head", "fingers", "face", "arm", "arms"}
STOP_SUBJ = {"the", "a", "an", "his", "her", "their", "its", "then", "and", "but", "no", "one", "every", "all"}


def verb_table():
    """{verb: (class, value)}, two-word verbs included; recipes per class"""
    global _VT
    if _VT is None:
        all_ = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "verbs.json"), encoding="utf-8"))
        d = all_["classes"]
        vt = {}
        for cl, e in d.items():
            vs = e["verbs"]
            for v in (vs if isinstance(vs, list) else list(vs)): vt[v] = (cl, None if isinstance(vs, list) else vs[v])
        if os.environ.get("RM_MIXVERBS_OLD") != "1":  # 14. 12. (references/mocap-verbs.md): the Mixamo clip verbs, laid over the clip class
            for v, val in ((all_.get("mixamo") or {}).get("verbs") or {}).items(): vt[v] = ("clip", val)
        if os.environ.get("RM_TEVERBS_OLD") == "1": vt.pop("codes", None)  # 19. 12. (tester tom-ella): "codes" = hands on the table (pose verb)
        _VT = (vt, {cl: set(e["recipes"]) for cl, e in d.items()})
    return _VT


def clauses(act, ids=()):
    """[(subject or None, verb or None, first word after the verb guess, cue or None)] per clause of the act cell"""
    out, subj = [], None
    for cl in re.split(r"[,;]|\band\b|\bthen\b|\bbut\b", act or ""):
        cues = re.findall(r'@"([^"]*)"', cl); txt = re.sub(r'@"([^"]*)"', r"\1", cl).strip()
        if not txt: continue
        w = re.findall(r"[A-Za-z][A-Za-z'\-]*", txt)
        s_ = None
        for i, x in enumerate(w[:3]):
            base = re.sub(r"'s$", "", x)
            if x[0].isupper() and base.lower() not in STOP_SUBJ: s_ = base.lower(); break
        vt, _ = verb_table(); low = [x.lower() for x in w]; body = False
        if not s_ and len(low) > 1 and low[0] in ("the", "a", "an", "his", "her", "their"):  # "the light slides", "his hand slides"
            n_ = next((x for x in low[1:4] if x not in vt and x not in ("empty", "last", "old", "tower", "own") or x in ("tower",)), None)
            if n_ in BODY: body = True
            elif n_ in ids: s_ = n_  # "the guide walks away": a figure named without a capital
            elif n_: s_ = "~" + n_  # a thing, not a figure: its verb moves no one
        if s_: subj = s_
        vb = None; unk = None
        for i in range(len(low)):
            if NOUN_BODY and low[i] in BODY and i and (w[i - 1].endswith("'s") or low[i - 1] in ("his", "her", "their", "the", "both", "own")):
                body = True; continue  # 12. 12. (Hranice lacks 6): "Pavel's hands sink", "his hands empty" - a noun, not the verb "hands"
            two = " ".join(low[i:i + 2])
            if two in vt: vb = two; break
            if low[i] in vt: vb = low[i]; break
        if vb is None:  # the first -s word after the subject (not after the / his / her: a noun), for the "not in verbs.json" list
            for i, x in enumerate(low):
                if i and x.endswith("s") and len(x) > 3 and x not in STOP_SUBJ and not (NOUN_BODY and x in BODY) and not w[i][0].isupper() and low[i - 1] not in STOP_SUBJ: unk = x; break
        out.append((subj, vb, unk, cues[0] if cues else None, body))
        if s_ and s_.startswith("~"): subj = None
    return out


def verbs(r, name, who, kv, ids_all, face_now):
    """-> ({cue: pose or "flinch"}, [ERROR texts], [CHECK texts], [unknown verbs]) for one SCENE row (Fable task 5)"""
    if VERBS_OFF: return {}, [], [], []
    vt, rec = verb_table(); poses, errs, chk, unk = {}, [], [], []
    ws = {w.lower() for w in who}
    for subj, vb, uk, cue, body in clauses(r.get("act", ""), ids_all):
        if subj and subj.startswith("~"): continue  # the light / the post / the tower moves, no figure
        if subj and subj in ids_all and subj not in ws:
            errs.append(f"row {r['ID']}: '{subj}' acts in the act cell, the recipe draws {', '.join(who) or 'nobody'}")
            continue
        if vb is None:
            if uk: unk.append(uk)
            continue
        cl, val = vt[vb]
        if body and cl not in ("pose", "flinch"): continue  # "his hand slides over the table": a hand, not the body
        if cl in ("clip", "walk") and "prone" in kv and os.environ.get("RM_PRONEREC_OLD") != "1": continue  # 13. 12.: prone=1 draws crawl / slide / press itself
        if name not in rec[cl]:
            errs.append(f"row {r['ID']}: '{vb}' is a {cl} verb - recipe {name} cannot draw it (use {' / '.join(sorted(rec[cl]))})")
            continue
        if cl == "clip": poses.setdefault("_clips", []).append((cue, vb, val))  # 12. 12. (task 6): every clip verb, in order
        if cl == "clip" and isinstance(val, dict) and val.get("refuse") and os.environ.get("RM_DRIVESREFUSE_OLD") != "1":
            # 15. 12. (his "Ok" 10:46): a verb the engine draws another way says where (drives: a car with its driver)
            errs.append(f'row {r["ID"]}: "{vb}" is not drawn as a clip - {val["refuse"]}'); continue
        if cl == "clip" and name == "act" and "clip" not in kv and not val:
            errs.append(f'row {r["ID"]}: engine cannot draw "{vb}" (no vetted clip in engine/data/verbs.json; LACK)')
        if cl in ("pose", "flinch") and cue:
            p_ = "flinch" if cl == "flinch" else val
            if p_ == "reach_side": p_ = "reach_r" if face_now < 0 else "reach_l"  # looked at 12 Dec: reach_r = the right arm, which reaches screen-left
            elif isinstance(p_, str) and p_.endswith("_side"): p_ = p_[:-5] + ("_r" if face_now < 0 else "_l")  # 15. 12.: tell / argue / plead / recoil, same side rule
            if p_: poses[cue] = p_
    return poses, errs, chk, unk
