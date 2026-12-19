"""Machine check of the BUILT story against the shot list's grammar (12 Dec 2026, Fable plan docs/fable/FABLE-GRAMATIKA-DO-VIDEA-
2026-12-12.md task 7; his "Jj" 17:04: B1-B4 may block on his word 14:38 "Nepotřebuju gramatiku na shot list když ji potom
nedáš do videa").

Run by `plan` (story.json) and at the end of `build` (story.json, or keys.json with --keys). Results: P/work/gcheck.json
(story) / P/work/gcheck-keys.json (keys), with the sha of the file checked. `stills`, `animatic` (also --keys) and approve G3
refuse while that file is missing, older than its story / keys file, or has an ERROR (engine/gate.py). RM_GCHECK_OLD=1 = off.

Measured from the built shots (engine/grammar.measure: the hero's height and screen x at the first in-frame point of 11) and
from the story (motion intervals as engine/stagecheck._events, plus mocap clips and interactions). Story, not pixels.
  B1  measured size band != the framing cell's size (bands gates grammar.size_bands; close / ots / pov from the kind)
  B2  the hero's face at the cut != the cell's side: sign (L -, R +) and class (front < .35 <= 3/4 <= .8 < profile)
  B3  the hero on screen nearer another third line than the cell's (left 640, center 960, right 1280); crosses / empty not checked
  B4  neighbouring played SCENE shots share size + side + third; or more than shots.same_frame_run_max of one size in a row
  B5  a walk / clip / pair verb of the act cell has no motion from its cue -0.2 s to +1.0 s
  B6  a SCENE shot with no motion for longer than shots.cue_every_s
  B7  a held thing and a pose that takes both hands to the face (kit.FACE_BOTH): the thing would sit in the face
  B8  zoom ratio != 1 without push / pull in the cell; a push / pull over shots.push_in_pct_max; push or pull on two shots in a row
  B9  a figure the act cell names is not drawn; or the hero under grammar.legible_min_pct of the frame (not in xwide)
  B10 a figure's drawn height (s * fig_px / px per m) differs from the scale cell by more than 2 %
Severity from engine/gatesrc.py (a "warn" source only warns).
"""
import hashlib, json, os

OFF = os.environ.get("RM_GCHECK_OLD") == "1"
KEYS = {"B1": "grammar.size_bands", "B2": "grammar.size_bands", "B3": "grammar.size_bands", "B4": "grammar.neighbour_diff_min",
        "B5": "shots.cue_every_s", "B6": "shots.cue_every_s", "B7": "grammar.size_bands", "B8": "shots.push_in_pct_max",
        "B9": "grammar.legible_min_pct", "B10": "grammar.size_bands"}
SIDE_SIGN = {"l": -1, "r": 1}


NEWK = os.environ.get("RM_OTSPOV_OLD") != "1"  # 12. 12. (Hranice lacks 1): pov eye line = motion, the pov's owner is not missing
GROUNDK = os.environ.get("RM_GROUND_OLD") != "1"  # 12. 12. (Hranice lacks 2-3): B10 measures a figure on a farther ground line


def _sha(p):
    return hashlib.sha1(open(p, "rb").read()).hexdigest()[:12] if os.path.exists(p) else None


def out_path(P, keys=False):
    return os.path.join(P, "work", "gcheck-keys.json" if keys else "gcheck.json")


def _cls(f):
    f = abs(float(f or 0)); return "front" if f < .35 else "3/4" if f <= .8 else "profile"


def check(P, story, tl, built, src_file):
    """-> [(level, code, label, message)]; writes the result next to src_file's kind (story / keys)"""
    if OFF: return []
    from . import gatesrc, grammar, gbuild
    from .shotlint import parse, frame_cell
    from .stagecheck import _events, _ppm
    from .kit import fig_px, FACE_BOTH
    _, rows, _ = parse(os.path.join(P, "shotlist.md")); R = {r["ID"]: r for r in rows}
    G, mrows = grammar.measure(P, tl, built)
    gj = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "comradeyou", "gates.json"), encoding="utf-8"))
    common = gj["shots"]["common"]; cue_every = float(common.get("cue_every_s", 3)); pmax = float(common.get("push_in_pct_max", 3))
    run_max = int(common.get("same_frame_run_max", 2)); cast = story.get("cast", {}) or {}
    ids_all = {w.lower() for w in cast} | {str(c.get("id", "")).lower() for s in story.get("shots", []) for c in (s.get("chars") or []) if isinstance(c, dict)}
    out = []
    def F(code, lab, msg): out.append((gatesrc.level(KEYS[code]), code, lab, msg))
    prev = None; run = []; prev_cam = None
    for i, (s, m) in enumerate(zip(tl.shots, mrows)):
        sp = s["spec"]; sl = sp.get("sl"); sl = str(sl[0] if isinstance(sl, list) else sl) if sl is not None else None
        r = R.get(sl) if sl else None; lab = f"row {sl}" if sl else f"shot {s['k']}"
        scene = bool(r) and r["world"].strip().upper() == "SCENE" and m.get("played")
        if not scene: prev = None; run = []; prev_cam = None; continue
        fc, fe = frame_cell(r["framing"], "SCENE")
        if fe: F("B1", lab, f"framing cell does not parse ({fe})"); prev = None; continue
        size, side, third, cam = fc["size"], fc["side"] or "", fc["third"] or "", fc.get("cam")
        figs_ = bool(sp.get("who")) or any(isinstance(c, dict) for c in sp.get("chars", []) or [])
        # B1
        if figs_ and m.get("size") and m["size"] != size and not (size == "close" and sp.get("kind") == "closeup"):
            F("B1", lab, f"built {m['size']} (hero {m.get('h0', '?')} % of the frame), the cell says {size}")
        # B2
        hero = None
        for a in (getattr(built.get(i), "actors", None) or []):
            if (getattr(a, "d", None) or {}).get("id") == m.get("hero"): hero = a; break
        if hero is not None and side and side not in ("two", "behind") and size not in ("ots", "pov"):
            f0 = float(getattr(hero, "face", 0) or 0); want = side.split()[0]; sg = SIDE_SIGN.get(side.split()[-1]) if " " in side else None
            if _cls(f0) != want or (sg and f0 * sg < 0):
                F("B2", lab, f"hero {m.get('hero')} faces {f0:+.2f} ({_cls(f0)}{' L' if f0 < 0 else ' R'}) at the cut, the cell says {side}")
        # B3
        sx_ = m.get("sx")
        acs_ = [a for a in (getattr(built.get(i), "actors", None) or []) if getattr(a, "look", None) is not None]
        if side == "two" and len(acs_) > 1:  # a pair: its middle (as gbuild third)
            try:
                zz_, fx_, _fy, _r = built[i].camera(0.0); sx_ = round((sum(float(a.x) for a in acs_[:2]) / 2 - float(fx_)) * float(zz_) + 960)
            except Exception: pass
        if sx_ is not None and third in ("left", "center", "right"):  # the third LINE nearest the head (640 / 960 / 1280)
            m = dict(m, sx=sx_)
            got = "left" if m["sx"] < 800 else "right" if m["sx"] > 1120 else "center"
            if got != third: F("B3", lab, f"hero {m.get('hero')} enters at screen x {m['sx']} ({got}), the cell says {third}")
        # B4
        key = (m.get("size"), m.get("side"), m.get("third"))
        if prev is not None and None not in key and key == prev[1]:
            F("B4", lab, f"same size, side and third as row {prev[0]} - a jump cut")
        prev = (sl, key)
        run = run + [sl] if run and run_sz == m.get("size") else [sl]; run_sz = m.get("size")
        if len(run) == run_max + 1: F("B4", lab, f"{len(run)} {run_sz} shots in a row (rows {', '.join(run)}; max {run_max})")
        # B5 / B6: motion
        try: iv, _tr = _events(tl, s, cast)
        except Exception: iv = []
        L = s["t1"] - s["t0"]
        for c in sp.get("chars", []) or []:
            mc = c.get("mocap") if isinstance(c, dict) else None
            if mc:
                segs = mc if isinstance(mc, list) else [mc]
                for g in segs:
                    ta = tl.cue(s, g.get("at"), 0.0) - s["t0"] if g.get("at") else 0.0
                    if os.environ.get("RM_MOCAPHIT_OLD") != "1": ta = max(0.0, ta - float(g.get("lead") or 0.0))  # 14. 12.: the clip starts "lead" s before its word
                    dur = ((float(g["to"]) - float(g.get("from", 0))) / float(g.get("speed", 1))) if g.get("to") is not None else L
                    iv.append((ta, ta + max(.5, dur)))
        for it in sp.get("interact", []) or []:
            ti = tl.cue(s, it.get("at"), .15) - s["t0"]; iv.append((ti, ti + 1.6))
        if NEWK:  # 12. 12. (Hranice lacks 1): a pov's eye line moving to the next thing is its motion
            for q in sp.get("looks", []) or []:
                tq = tl.cue(s, q.get("at"), 0.0) - s["t0"]; iv.append((tq, tq + .9))
        if os.environ.get("RM_MOVINGPROP_OLD") != "1":  # 14. 12. (b59 A4): a prop that travels the whole shot (props.MOVING) is motion
            from .props import MOVING as _MV
            if any(isinstance(q, dict) and q.get("icon") in _MV for q in sp.get("props", []) or []): iv.append((0.0, L))
            from .props import MOVING_SETS as _MS
            if sp.get("set") in _MS: iv.append((0.0, L))  # 16. 12.: a set that moves by itself (sky78)
        iv = sorted((max(0.0, x), min(L, y)) for x, y in iv if y > 0 and x < L)
        cur, gap, at = 0.0, 0.0, 0.0
        for x, y in iv:
            if x - cur > gap: gap, at = x - cur, cur
            cur = max(cur, y)
        if L - cur > gap: gap, at = L - cur, cur
        if gap > cue_every: F("B6", lab, f"no motion for {gap:.1f} s ({at:.1f}-{at + gap:.1f} s into the shot, max {cue_every:.0f} s)")
        vt, _rec = gbuild.verb_table(); who = [c.get("id") for c in sp.get("chars", []) or [] if isinstance(c, dict)] + ([sp["who"]] if sp.get("who") else [])
        if os.environ.get("RM_VEHRIDE_OLD") != "1":  # 13. 12.: a vehicle's driver / passengers are drawn on it
            for p_ in sp.get("props", []) or []:
                if isinstance(p_, dict): who += [x for x in [p_.get("driver")] + list(p_.get("passengers") or []) if x]
        for subj, vb, _u, cw, body in gbuild.clauses(r.get("act", ""), ids_all):
            if subj and not subj.startswith("~") and subj in ids_all and subj not in [str(w).lower() for w in who] and not (NEWK and subj == str(sp.get("pov_of", "")).lower()):
                F("B9", lab, f"{subj} acts in the act cell and is not drawn")
            if vb is None or body or not cw or (subj or "").startswith("~") or not figs_: continue
            if vt[vb][0] in ("walk", "clip", "pair"):
                tc = tl.cue(s, cw, 0.0) - s["t0"]
                if not any(x < tc + 1.0 and y > tc - .2 for x, y in iv): F("B5", lab, f"'{vb}' on \"{cw}\" - nothing moves from -0.2 s to +1.0 s")
        # B7
        figs = [(c.get("id"), c.get("holding"), c.get("beats") or []) for c in sp.get("chars", []) or [] if isinstance(c, dict)]
        if sp.get("who"): figs.append((sp["who"], sp.get("holding"), sp.get("beats") or []))
        for fid, h, bs in figs:
            bad = sorted({b.get("pose") for b in bs if isinstance(b, dict) and b.get("pose") in FACE_BOTH})
            if h and h != "none" and bad and os.environ.get("RM_HELDPOSE_OLD") != "1": F("B7", lab, f"{fid} holds {h} in {', '.join(bad)} - the thing sits in the face")
        # B8
        z = float(m.get("zoom", 1.0)); moved = abs(z - 1.0) > .001
        if moved and not cam: F("B8", lab, f"zoom x{z:.3f} with no push / pull in the cell ({m.get('origin')})")
        if cam and not str(cam).endswith("_big") and abs(z - 1.0) * 100 > pmax + .05: F("B8", lab, f"{cam} {abs(z - 1) * 100:.1f} % (max {pmax:.0f} %)")
        if cam and prev_cam: F("B8", lab, f"{cam} after {prev_cam} on the row before - two camera moves in a row")
        prev_cam = cam
        # B9 legible
        if m.get("hmin") is not None and size not in ("xwide", "ots", "pov") and sp.get("kind") not in grammar.FIXED and m["hmin"] < G["legible_min_pct"]:
            F("B9", lab, f"hero {m.get('hero')} down to {m['hmin']:.0f} % of the frame (min {G['legible_min_pct']} %)")
        # B10
        if sp.get("kind") not in grammar.FIXED:
            ppm = _ppm(sp.get("set")); mm = gbuild.metres(r, ppm, [])
            for c in sp.get("chars", []) or []:
                if not isinstance(c, dict) or c.get("s") is None or str(c.get("id", "")).lower() not in mm: continue
                lk = dict(cast.get(c["id"]) or {}); lk = dict(lk, rig="adult") if c.get("mocap") else lk
                try: hm = float(c["s"]) * fig_px(lk) / ppm / (float(c.get("ground_k") or 1.0) if GROUNDK else 1.0)  # a farther ground line
                except Exception: continue
                want = mm[str(c["id"]).lower()]
                if abs(hm - want) > .02 * want: F("B10", lab, f"{c['id']} drawn {hm:.2f} m, the scale cell says {want:.2f} m")
    os.makedirs(os.path.join(P, "work"), exist_ok=True)
    keys = os.path.basename(src_file) == "keys.json"
    json.dump(dict(file=os.path.basename(src_file), sha=_sha(src_file), errors=sum(1 for o in out if o[0] == "ERROR"),
                   findings=[dict(level=l, code=c, at=a, msg=m_) for l, c, a, m_ in out]),
              open(out_path(P, keys), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    return out


def run(P, keys=False):
    """Build the shots of story.json (or keys.json in a scratch copy) and check them -> [(level, code, label, msg)]"""
    if OFF: return []
    import shutil
    src = os.path.join(P, "keys.json" if keys else "story.json"); Q = P
    if keys and os.environ.get("RM_GKEYSPILOT_OLD") != "1":  # 14. 12. (b59 pilot: hook 0-5 + climax 93-98): on the full episode
        # timing a key shot ran to the next key shot's sentence (row 6 "no motion for 343.9 s"); check the pilot's own timeline
        from . import pilot as _PL
        Q = _PL.make(P); os.makedirs(os.path.join(Q, "work"), exist_ok=True)
    elif keys:  # as `stills --keys`: a scratch project with keys.json as its story
        Q = os.path.join(P, "work", "gkeys"); shutil.rmtree(Q, ignore_errors=True); os.makedirs(Q)
        for n in os.listdir(P):
            if n in ("story.json", "work", "out", "keys.json", "stav.json"): continue
            os.symlink(os.path.join(P, n), os.path.join(Q, n))
        shutil.copy(src, os.path.join(Q, "story.json"))
    from .render import load_project, setup, _G
    from .shots import build
    story, tl, _c = load_project(Q); setup(Q); built = {}
    for i, s in enumerate(_G["tl"].shots):
        try:
            built[i] = build(s, _G["tl"], _G["cast"], _G["env"])
            for k_ in ("bg", "mask", "glow", "lit", "mask_a", "glow_a"):  # as `plan`: metadata only (memory)
                if hasattr(built[i], k_): setattr(built[i], k_, None)
        except Exception: pass
    res = check(Q, story, _G["tl"], built, src)
    if keys:  # the result belongs to the episode folder
        os.makedirs(os.path.join(P, "work"), exist_ok=True); shutil.move(out_path(Q, True), out_path(P, True))
    return res


def ok(P, keys=False):
    """-> (ok, why) for the gate: the result exists, is for the current file and has no ERROR"""
    if OFF: return True, ""
    src = os.path.join(P, "keys.json" if keys else "story.json"); op = out_path(P, keys)
    what = "keys.json" if keys else "story.json"; how = f"`python3 -m engine build {P}{' --keys <IDs>' if keys else ''}` (or `plan`)"
    if not os.path.exists(op): return False, f"gcheck has not run on {what} - {how}"
    d = json.load(open(op, encoding="utf-8"))
    if d.get("sha") != _sha(src): return False, f"gcheck is older than {what} - {how}"
    if d.get("errors"): return False, f"gcheck: {d['errors']} ERROR(s) on {what} (P/work/{os.path.basename(op)}) - fix the shot list, build again"
    return True, ""


def lines(res):
    return [f"GCHECK: {l} {c} {a}: {m}" for l, c, a, m in res]
