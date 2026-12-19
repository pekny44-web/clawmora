"""Staging checks on story.json, measured from the timeline, not the video (9 Dec 2026, audit 'Tunnel 57', his word
"uděláme kompletní změny podle návrhu").

Why: the video test in `report` (frame difference) is masked by fog, snow and the slow push-in, so an empty yard or two
frozen figures passed as "moving". These checks read what the shot DOES, from the story itself:
  EMPTY START  every figure of a SCENE shot is off screen for longer than shots.empty_start_max_s after the cut
               (walk_in on a late cue word: 2-3.5 s of an empty set).
  NOTHING      a SCENE shot with no figure, no hands, no timed prop and no moving vehicle.
  FROZEN       inside a SCENE shot no figure, prop or layer starts, walks or changes for longer than animatic.static_max_s
               (fog, motes and the push-in do not count).
  OVERLAP      two figures in one shot closer than shots.overlap_min_m at the same moment (walking inside each other).
  SAME FRAME   more than shots.same_frame_run_max shots in a row on the same set with the same camera; the plate NAME is
               ignored (renaming one plate yard-a .. yard-i dodged max_per_plate).
  SET+CAMERA   shots on one set with one camera across the episode (max shots.max_per_plate).
  ENDING       SCENE share of the last shots.end_s seconds under shots.end_scene_pct_min (the paper ending).
  SETS         distinct sets above script.<format>.sets_max (WARN: a density that depends on the story).
Numbers: comradeyou/gates.json. Called by `report` (rows + ERRORs) and `plan` (lines). RM_STAGECHECK_OLD=1 = off.
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1920, 1080
SCENE_HINT = {"file_doc", "map", "paper_map", "table", "chart", "counter", "icon", "list", "versus", "newspaper", "stamp", "quote",
              "title", "chapter", "card", "clock", "plan_chart"}


def _ppm(set_):
    try: d = json.load(open(os.path.join(ROOT, "engine", "data", "sets_scale.json"), encoding="utf-8"))
    except Exception: d = {}
    return float((d.get(set_ or "", {}) or {}).get("px_per_m", 320))


def _view(sp):
    """visible x range of the shot at its first frame (design space)."""
    cam = sp.get("cam") or {}; z = (cam.get("zoom") or [1.0])[0]; fx = ((cam.get("focus") or [[960, 540]])[0])[0]
    return fx - 960 / z, fx + 960 / z


def _speed(c, ppm):
    from .motion import CHAR_WALK_MPS, WALK_MPS
    return (CHAR_WALK_MPS if c.get("_char") else WALK_MPS) * ppm * float(c.get("s", 1.0) or 1.0)


def _events(tl, shot, cast):
    """-> (list of (t0, t1) motion intervals relative to the cut, list of figure tracks for overlap)."""
    sp = shot["spec"]; t0 = shot["t0"]; ppm = _ppm(sp.get("set")); iv = []; tracks = []
    cue = lambda at, d=0.0: tl.cue(shot, at, d) - t0
    for c in sp.get("chars", []) or []:
        if not isinstance(c, dict): continue
        c = dict(c, _char=bool((cast.get(c.get("id")) or {}).get("char")))
        x = float(c.get("x", 960)); spd = max(_speed(c, ppm), 1.0); ct = .15; path = [(0.0, x)]
        for a in c.get("acts", []) or []:
            ta = max(ct, cue(a.get("at")) if a.get("at") is not None else ct)
            if a.get("do") == "walk":
                to = float(a.get("to", x)); dur = max(.8, abs(to - x) / spd) * float(a.get("slow", 1.0))
                if a.get("enter") is not None: ta -= abs(float(a["enter"]) - x) / spd
                iv.append((ta, ta + dur)); path += [(ta, x), (ta + dur, to)]; x = to; ct = ta + dur
            else:
                iv.append((ta, ta + 1.5)); ct = ta + 1.5
        for b in c.get("beats", []) or []:
            if b.get("at") is not None: tb = cue(b["at"]); iv.append((tb, tb + .6))
        pz = c.get("pass"); vis = (-1e9, 1e9)  # 10. 12.: a pass through a door / shaft is motion; hidden = no overlap (RM_PASS_OLD=1 = ignored)
        if isinstance(pz, dict) and os.environ.get("RM_PASS_OLD") != "1":
            tp = cue(pz.get("at")); dp = float(pz.get("dur", 1.4)); iv.append((tp, tp + dp))
            vis = (-1e9, tp + dp) if pz.get("dir", "in") == "in" else (tp, 1e9)
        if c.get("prone") and os.environ.get("RM_PRONEREC_OLD") != "1":  # 13. 12.: lying flat he lifts the head on each cue word (2 s)
            for w_ in c.get("lift") or []:
                tl_ = cue(w_) if isinstance(w_, str) else None
                if tl_ is not None: iv.append((tl_, tl_ + 2.0))
        mc_ = c.get("mocap")
        if mc_ and os.environ.get("RM_STAGEMOCAP_OLD") != "1":  # 13. 12. (Hranice 480p check): a mocap clip is motion, as gcheck B6 counts it
            for g in (mc_ if isinstance(mc_, list) else [mc_]):
                if not isinstance(g, dict): continue
                tg = cue(g.get("at")) if g.get("at") else 0.0
                if os.environ.get("RM_MOCAPHIT_OLD") != "1": tg = max(0.0, tg - float(g.get("lead") or 0.0))  # 14. 12.: starts "lead" s before its word
                dur = ((float(g["to"]) - float(g.get("from", 0))) / float(g.get("speed", 1))) if g.get("to") is not None else (shot["t1"] - t0)
                iv.append((tg, tg + max(.5, dur)))
        tracks.append((c.get("id"), path, ppm, vis))
    for b in sp.get("beats", []) or []:
        if isinstance(b, dict) and b.get("at") is not None: tb = cue(b["at"]); iv.append((tb, tb + .6))
    if os.environ.get("RM_STAGEMOCAP_OLD") != "1":  # 13. 12.: an interaction (give, hands) is motion, as gcheck B6
        for it in sp.get("interact", []) or []:
            if isinstance(it, dict): ti = cue(it.get("at"), .15); iv.append((ti, ti + 1.6))
        for q in sp.get("looks", []) or []:  # a pov's eye line moving to the next thing (gcheck B6 NEWK)
            if isinstance(q, dict): tq = cue(q.get("at")); iv.append((tq, tq + .9))
    for p in sp.get("props", []) or []:
        if not isinstance(p, dict): continue
        if p.get("at") is not None: tp = cue(p["at"]); iv.append((tp, tp + 1.0))
        elif p.get("change_at") is not None and os.environ.get("RM_PROPACT_OLD") != "1":  # 13. 12.: a prop acting on its cue word (spark, a window lighting) moves then
            tp = cue(p["change_at"]); iv.append((tp, tp + 1.0))
        if p.get("drive") or p.get("v") or p.get("roll") or p.get("dig"): iv.append((0.0, shot["t1"] - t0))  # a moving or digging prop
    if sp.get("hands") or sp.get("speed"): iv.append((0.0, shot["t1"] - t0))  # hands at work; a driving view (car_inside "speed")
    for k in ("blast", "lower_third"):
        if isinstance(sp.get(k), dict) and sp[k].get("at") is not None: tk = cue(sp[k]["at"]); iv.append((tk, tk + 1.0))
    for k in ("labels", "texts"):
        for l in sp.get(k, []) or []:
            if isinstance(l, dict) and l.get("at") is not None: tl_ = cue(l["at"]); iv.append((tl_, tl_ + .6))
    return iv, tracks


def _x_at(path, t):
    for (ta, xa), (tb, xb) in zip(path, path[1:]):
        if ta <= t <= tb and tb > ta: return xa + (xb - xa) * (t - ta) / (tb - ta)
    last = [x for tt, x in path if tt <= t]
    return last[-1] if last else path[0][1]


def check(P, tl=None, story=None, cast=None):
    """-> (rows [(metric, value, target, result)], findings [(level, msg)])"""
    if os.environ.get("RM_STAGECHECK_OLD") == "1": return [], []
    from .chpaths import channel_file as _chf  # 11. 12.: gates.json of the episode's channel
    g = json.load(open(_chf("gates.json", P), encoding="utf-8"))
    from .shotlint import gates as _sg
    try: A = dict(_sg(P))
    except SystemExit: A = dict(g["shots"]["common"])
    A.update(g.get("animatic", {}))
    if tl is None:
        from .render import load_project
        story, tl, _c = load_project(P)
    cast = (story or {}).get("cast", {}) if cast is None else cast
    from .report import _world
    from .shotlint import parse
    try: rows = {r["ID"]: r for r in parse(os.path.join(P, "shotlist.md"))[1]}
    except Exception: rows = {}
    out, tab = [], []
    E = lambda m: out.append(("ERROR", m)); Wn = lambda m: out.append(("WARN", m))
    emax, smax, omin = float(A.get("empty_start_max_s", 1.0)), float(A.get("static_max_s", 3)), float(A.get("overlap_min_m", .45))
    n_empty = n_frozen = n_overlap = n_nothing = 0
    for shot in tl.shots:
        sp = shot["spec"]; lab = sp.get("sl", shot["k"]); L = shot["t1"] - shot["t0"]
        if _world(sp, rows) != "SCENE" or sp.get("kind") in SCENE_HINT: continue
        iv, tracks = _events(tl, shot, cast)
        if not tracks and not iv and os.environ.get("RM_NOTHINGSET_OLD") != "1":  # 16. 12. (Muse, tempelhof78 rows 58/64/73/78): a set that moves by itself is not NOTHING
            from .props import MOVING_SETS as _MSN
            if sp.get("set") in _MSN: iv = [(0.0, L)]
        if not tracks and not iv:
            n_nothing += 1; E(f"NOTHING: shot {lab} ({L:.1f} s) - a SCENE shot with no figure, hands, timed prop or vehicle"); continue
        if tracks:
            a, b = _view(sp)
            first = min(max(_first_in(p, a - .2 * pm, b + .2 * pm), _v[0]) for _i, p, pm, _v in tracks)  # a figure counts once a part of the body (0.2 m) is in frame
            if first > emax:
                n_empty += 1; E(f"EMPTY START: shot {lab} - nobody on screen for {first:.1f} s after the cut (max {emax} s): start the walk at the cut")
        if os.environ.get("RM_MOVINGPROP_OLD") != "1":  # 14. 12. (b59 A4): a prop that travels the whole shot (props.MOVING) is motion
            from .props import MOVING as _MV
            if any(isinstance(q, dict) and q.get("icon") in _MV for q in sp.get("props", []) or []): iv = list(iv) + [(0.0, L)]
            from .props import MOVING_SETS as _MS
            if sp.get("set") in _MS: iv = list(iv) + [(0.0, L)]  # 16. 12.: a set that moves by itself (sky78)
        # frozen: longest gap with no motion interval
        iv = sorted((max(0.0, x), min(L, y)) for x, y in iv if y > 0 and x < L)
        cur, gap, at = 0.0, 0.0, 0.0
        for x, y in iv:
            if x - cur > gap: gap, at = x - cur, cur
            cur = max(cur, y)
        if L - cur > gap: gap, at = L - cur, cur
        if gap > smax:
            n_frozen += 1; E(f"FROZEN: shot {lab} - nothing starts, walks or changes for {gap:.1f} s ({at:.1f}-{at + gap:.1f} s into the shot, max {smax} s)")
        for i in range(len(tracks)):
            for j in range(i + 1, len(tracks)):
                (ia, pa, pm, va), (ib, pb, _, vb) = tracks[i], tracks[j]
                for k in range(0, int(L * 4) + 1):
                    t = k / 4
                    if not (va[0] <= t <= va[1] and vb[0] <= t <= vb[1]): continue  # one of them is through the door / down the shaft
                    if abs(_x_at(pa, t) - _x_at(pb, t)) < omin * pm:
                        n_overlap += 1; E(f"OVERLAP: shot {lab} - '{ia}' and '{ib}' less than {omin} m apart at {t:.1f} s (inside each other)"); break
    # same set + same camera
    def frame(sp):  # 14. 12. (b59): a pov shot's camera is where the eyes go ("looks"), so two pov shots on one set looking at different things are two framings (RM_POVFRAME_OLD=1 = looks ignored)
        lk = json.dumps(sp.get("looks"), sort_keys=True) if sp.get("kind") == "pov" and os.environ.get("RM_POVFRAME_OLD") != "1" else None
        # 19. 12. (petrov83 assembly, his 03:44): the set's view (wide / reverse / side / pov) is where the camera stands, so a
        # reverse angle is another camera, not the same one. RM_VIEWFRAME_OLD=1 = view ignored, as before.
        vw = (sp.get("view"),) if os.environ.get("RM_VIEWFRAME_OLD") != "1" and sp.get("view") else ()
        return (sp.get("set"), sp.get("kind", "wide"), json.dumps(sp.get("cam"), sort_keys=True), json.dumps(sp.get("fg"))) + ((lk,) if lk else ()) + vw
    run, best, prev, cnt = 0, (0, None), None, {}
    for shot in tl.shots:
        sp = shot["spec"]
        if not sp.get("set") or _world(sp, rows) != "SCENE": prev, run = None, 0; continue
        f = frame(sp); cnt[f] = cnt.get(f, []) + [str(sp.get("sl", shot["k"]))]
        run = run + 1 if f == prev else 1; prev = f
        if run > best[0]: best = (run, sp.get("sl", shot["k"]))
    rmax = int(A.get("same_frame_run_max", 2)); pmax = int(A.get("max_per_plate", 3))
    if best[0] > rmax: E(f"SAME FRAME: {best[0]} shots in a row on one set with one camera, ending at shot {best[1]} (max {rmax})")
    worst = max(cnt.items(), key=lambda kv: len(kv[1]), default=(None, []))
    for f, ids in cnt.items():
        if len(ids) > pmax: E(f"SET+CAMERA: set '{f[0]}' with one camera in {len(ids)} shots ({', '.join(ids[:12])}) - max {pmax}; a new framing, not a new plate name")
    # ending
    es, emin = float(A.get("end_s", 30)), float(A.get("end_scene_pct_min", 60)); dur = tl.duration or tl.shots[-1]["t1"]; sc = 0.0
    if tl.shots and tl.shots[-1].get("silent") and os.environ.get("RM_ENDWHN_OLD") != "1":
        dur = tl.shots[-1]["t0"]  # 13. 12.: the silent What Happened Next sheet (INSTRUKCE Tone, his choice) is not the story's ending
    for shot in tl.shots:
        a, b = max(shot["t0"], dur - es), shot["t1"]
        if b > a and _world(shot["spec"], rows) == "SCENE": sc += b - a
    ep = 100 * sc / max(es, 1e-6)
    if ep < emin: E(f"ENDING: SCENE {ep:.0f} % of the last {es:.0f} s (min {emin:.0f} %) - no paper ending")
    # sets
    sets = sorted({s["spec"].get("set") for s in tl.shots if s["spec"].get("set")})
    try:
        from .gate import fmt
        smx = g["script"].get(fmt(P), {}).get("sets_max", g["script"]["common"].get("sets_max"))
    except Exception: smx = None
    if smx and len(sets) > int(smx): Wn(f"SETS: {len(sets)} sets ({', '.join(sets)}), script.sets_max {smx}")
    tab += [("empty starts > %.1f s" % emax, str(n_empty), "0", "OK" if not n_empty else "ERROR"),
            ("SCENE shots where nothing happens", str(n_nothing), "0", "OK" if not n_nothing else "ERROR"),
            ("frozen stretches > %.0f s (story, not pixels)" % smax, str(n_frozen), "0", "OK" if not n_frozen else "ERROR"),
            ("figures inside each other", str(n_overlap), "0", "OK" if not n_overlap else "ERROR"),
            ("longest run of one set + camera", f"{best[0]}", f"≤{rmax}", "OK" if best[0] <= rmax else "ERROR"),
            ("most shots on one set + camera", f"{len(worst[1])}", f"≤{pmax}", "OK" if len(worst[1]) <= pmax else "ERROR"),
            (f"SCENE in the last {es:.0f} s", f"{ep:.0f} %", f"≥{emin:.0f} %", "OK" if ep >= emin else "ERROR")]
    return tab, out


def _first_in(path, a, b):
    """first time a figure's path crosses into [a, b] (linear between path points), else a big number."""
    if a <= path[0][1] <= b: return 0.0
    for (ta, xa), (tb, xb) in zip(path, path[1:]):
        if tb <= ta: continue
        lo, hi = min(xa, xb), max(xa, xb)
        if hi < a or lo > b: continue
        if a <= xa <= b: return ta
        edge = a if xa < a else b
        return ta + (tb - ta) * (edge - xa) / (xb - xa)
    return 99.0
