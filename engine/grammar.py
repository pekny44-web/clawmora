"""Shot grammar, measured only (11 Dec 2026, PLAN-PRACI W3.1; Muse's spec on branch muse/gramatika-zaberu-kamery §2, §5, §7).

Nothing here changes a render. `plan` calls check() on the shots it has built, prints GRAMMAR lines and writes
P/work/grammar.json; `report` reads that file into the ANIMATIC CHECK table (warnings only, never an error).

Played shot = a shot outside report.FILE_KINDS / CARD_KINDS. For each played shot:
  size   closeup -> close, medium -> medium, ots / pov -> ots / pov, skyline -> xwide; every other played kind from the hero's
         height on screen at the first of 11 points of the shot where the hero's root (Actor.root_x) is inside the frame
         (a figure that walks in later is measured when it arrives; never in frame = wide, a place): soles to top of head = s * kit.fig_px(look) * zoom / 1080 (a mocap figure with
         rig "adult", as bvh.draw_actor). Bands (gates "grammar.size_bands", Muse §2.1): < 25 % xwide, <= 55 % wide (rounded to .1), < 75 % mlong,
         < 110 % medium, else close. A new recipe wide (recipes._depth, FIG_SHARE .55) lands at 55.0 % = wide. Tunnel 57 shows
         ~59 % (mlong): its story.json keeps s from an older, smaller kit.fig_px, so its figures now draw 1.85-1.89 m tall.
  hero   the first figure whose id is a hero name (brief.md / stav.json, as report), else the tallest one on screen.
  zoom   end / start zoom of shot.camera() and its origin: written (cam.move, cam.keys, or a cam.zoom the build did not make),
         build (cam = zoom + still focus only, ratio 1.04, multiplane: the recipe step recipes._depth), auto (no cam: the
         kind's default push), none (ratio 1).
Checks (all WARN; numbers in gates.json "grammar"):
  G1 share of xwide + wide among played shots over the format's ceiling
  G2 run of the same size longer than shots.same_frame_run_max (a FILE / CARD shot ends a run)
  G3 neighbouring played shots with the same size, the hero facing the same side and in the same third of the frame (where he enters)
  G4 the hero under legible_min_pct of the frame height at any of those points while he is in the frame
  G5 shots whose zoom moves with no written camera (build / auto)
  G6 the most common zoom ratio (rounded to .005) shared by more than uniform_zoom_share_max % of played shots
  G10 no action (character acts / beats / pass, a shot beat, a prop with drive / dig / pop / at / change_at, "hold") and no
      written camera move, longer than animatic.static_max_s; build / auto zoom does not count as a move (Muse §5.2.4)
RM_GRAMMARIN_OLD=1 = size at the cut (u = 0) even with the hero still off screen, wide under 55 % (as 5fa765a).
RM_GRAMMAR_OLD=1 = no GRAMMAR lines, no work/grammar.json, no grammar rows in `report`.

Coverage (11 Dec 2026, PLAN-PRACI W3.2; his 08:35 "nebudeme využívat 80 procent enginu a budeme brečet, že se postavy nehýbou";
Muse §9.2: the coverage row sits beside the grammar row). What the episode writes, counted in shots (a shot's inserts count with their shot), against what the engine has:
  kinds         shot "kind" (every shot, FILE / CARD too)          / shots.KINDS
  poses         every "pose" written in a shot (char, beats, from), + the poses of a char "preset" (shots.PRESETS) / kit.POSES
  interactions  "interact" type                                    / shots.Shot.GAP + look
  acts          char "acts" do; a char "walk" counts as walk, "pass" (door / shaft) as pass, "mocap" as mocap / ACT_DOS below
  held          char "holding" + the "prop" of an interaction      / props.ICONS
  props         shot "props" icon                                  / props.ICONS
  sets          shot "set"                                         / sets.SETS
  camera        cam.move preset name, cam.keys, handheld, vertigo; "zoom" = a written cam.zoom (origin "written" above),
                "focus" = a written cam.focus that moves (with or without a zoom change); build / auto zoom is not written and not
                counted                                            / CAM_MOVES below (the presets of Shot.camera)
Only what the story writes: a pose an interaction or an act draws on its own is not counted. Measured only, no warning, no render
change. A used name the engine does not know is listed as "unknown" and left out of the count. Lists in `plan` show the six most
used names (all names: work/grammar.json); "never:" only where the engine has at most 15.
(Fable review 11 Dec 17:58, checked against the code: inserts, focus pans and pass were missed in the first version.)
RM_COVERAGE_OLD=1 = no coverage line, no "coverage" in work/grammar.json, no coverage rows in `report` (as 118d1c1).
Floors (11 Dec 2026, W7.4, Fable B, his "Vše" 18:39): gates.json grammar.coverage per format (_src warn, guesses from Tunnel 57).
Below a floor: "GRAMMAR: C<n> <what> <have>, floor <FMT> <want>: rows <ids> give a reason (<verb> -> <recipe>)" or "...: no row
gives a reason" (an accepted answer). Reasons come only from VERBS in the act cell of SCENE rows (cue words @"..." left out), for rows whose shot lacks it.
WARN only, never blocks, no render change. RM_COVFLOOR_OLD=1 = no floor lines, no "floors" in work/grammar.json, no floor rows.
"""
import hashlib, json, os, re
from collections import Counter

OFF = os.environ.get("RM_GRAMMAR_OLD") == "1"
IN_OLD = os.environ.get("RM_GRAMMARIN_OLD") == "1"  # 11. 12. 16:43: measure at the cut (u = 0) even off screen, wide = under 55 % (5fa765a)
COV_OFF = os.environ.get("RM_COVERAGE_OLD") == "1"  # 11. 12. (W3.2): coverage off
ACT_DOS = ("walk", "sit", "stand", "wait", "coat_off", "stoke", "mail", "pour", "pass", "mocap")  # shots.Actor._build_acts / act_state, char "pass", recipe "act" clip
CAM_MOVES = ("push", "pull", "pan_left", "pan_right", "rise", "sink", "push_face", "pull_face", "slow", "push_soft",  # Shot.camera presets
             "keys", "zoom", "focus", "handheld", "vertigo")
COV = ("kinds", "poses", "interactions", "acts", "held", "props", "sets", "camera")
FLOOR_OFF = COV_OFF or os.environ.get("RM_COVFLOOR_OLD") == "1"  # 11. 12. (W7.4, his "Vše" 18:39): coverage floors, WARN only
FLOORS = (("C1", "acts_min", "distinct acts (not walk / wait)"), ("C2", "interactions_min", "interaction types"),
          ("C3", "poses_min", "distinct poses"), ("C4", "camera_written_min", "written camera kinds"),
          ("C5", "action_shot_pct_min", "% played shots with body action"), ("C6", "mocap_shot_pct_min", "% played shots with mocap"))
# Fable B5: a verb in the row's act cell (SCENE rows) -> the recipe that would draw it (one fixed table, no other suggestion).
# Regexes, not bare words: "mrk's hands grip the wheel", "the old car passes", "rope over his shoulder" are no reasons (Tunnel 57 rows 1, 3, 4).
VERBS = ((r"\b(hands|gives|passes|pays)\b(?=[^.;,]*\bto\b)|\bhand(s|ed)? over\b|\btakes (it|the)\b|\bholds out\b", "deal ... hand=<icon> (give)", ("C2", "C5")),
         (r"\bsits\b|\bsit down\b", "sit", ("C1", "C5")),
         (r"\b(argues|explains|shouts|waves|drinks|digs|runs)\b", 'act clip= (mocap-find "<verb>")', ("C1", "C5", "C6")),
         (r"\b(hugs|embraces|arm (round|around)|hand on (his|her) shoulder)\b", "interact by hand, only after W5.1 shows a hug reads", ("C2", "C5")))

FIXED = dict(closeup="close", medium="medium", ots="ots", pov="pov", skyline="xwide")
ORDER = ("xwide", "wide", "mlong", "medium", "close", "ots", "pov")


def _gates(P):
    from .chpaths import channel_file
    g = json.load(open(channel_file("gates.json", P), encoding="utf-8"))
    gr = dict(g.get("grammar", {}))
    gr.setdefault("size_bands", [25, 55, 75, 110]); gr.setdefault("legible_min_pct", 20)
    gr.setdefault("uniform_zoom_share_max", 25); gr.setdefault("wide_share_max", dict(short=30, six=30, mid=35, long=40))
    gr["run_max"] = int(g.get("shots", {}).get("common", {}).get("same_frame_run_max", 2))
    gr["static_max_s"] = float(g.get("animatic", {}).get("static_max_s", 3))
    return gr


def _played(kind):
    from .report import FILE_KINDS, CARD_KINDS
    return kind not in FILE_KINDS and kind not in CARD_KINDS


def _height(a, z):
    from .kit import fig_px
    lk = a.look if isinstance(getattr(a, "look", None), dict) else {}
    if (getattr(a, "d", None) or {}).get("mocap"): lk = dict(lk, rig="adult")
    try: return 100.0 * float(a.s) * fig_px(lk) * z / 1080.0
    except Exception: return None


def _origin(sp, sh, ratio):
    cam = sp.get("cam") if isinstance(sp.get("cam"), dict) else {}
    if cam.get("move") or cam.get("keys"): return "written"
    if "zoom" in cam:
        f = cam.get("focus"); still = not f or not isinstance(f[0], (list, tuple)) or f[0] == f[-1]
        if set(cam) <= {"zoom", "focus"} and still and sp.get("multiplane") and abs(ratio - 1.04) < .004: return "build"
        return "written" if abs(ratio - 1) > .001 else "none"
    if abs(ratio - 1) > .001: return "auto"
    return "none"


def _acts(sp):
    if sp.get("hold") or sp.get("beats"): return True
    if os.environ.get("RM_G10SET_OLD") != "1":  # 17. 12. (Muse 01:16, tempelhof78 sky78 rows): a set that moves by itself is action, as in stagecheck
        from .props import MOVING_SETS as _MSG
        if sp.get("set") in _MSG: return True
    for c in sp.get("chars", []) or []:
        if isinstance(c, dict) and (c.get("acts") or c.get("beats") or c.get("pass") or c.get("interact") or c.get("walk") or c.get("mocap")): return True
    for p in sp.get("props", []) or []:
        if isinstance(p, dict) and (p.get("drive") or p.get("dig") or p.get("pop") or p.get("at") is not None or p.get("change_at") is not None): return True
    return False


def measure(P, tl, built):
    G = _gates(P)
    from .report import _heroes
    try: heroes = _heroes(P)
    except Exception: heroes = set()
    rows = []
    for i, s in enumerate(tl.shots):
        sp = s["spec"]; kind = sp.get("kind", "wide"); sh = built.get(i)
        r = dict(k=s["k"], kind=kind, t0=round(s["t0"], 2), t1=round(s["t1"], 2), played=_played(kind))
        if not r["played"]: rows.append(r); continue
        dr_ = getattr(sh, "drift", None)  # the slow floating drift (zoom x(1 +- .004)) is not a camera move: measure without it
        try:
            if dr_ is not None: sh.drift = False
            z0 = float(sh.camera(0.0)[0]); z1 = float(sh.camera(1.0)[0])
        except Exception: z0 = z1 = 1.0
        ratio = z1 / z0 if z0 else 1.0
        r.update(zoom=round(ratio, 4), origin=_origin(sp, sh, ratio), acts=_acts(sp))
        acts_ = [a for a in (getattr(sh, "actors", None) or []) if getattr(a, "look", None) is not None]
        hero = None
        for a in acts_:
            if str((getattr(a, "d", None) or {}).get("id", "")).lower().replace("_", "") in heroes: hero = a; break
        if hero is None and acts_: hero = max(acts_, key=lambda a: _height(a, 1.0) or 0)
        if hero is not None:  # 11. 12. (his "Jj" 16:43): measured only while the hero is in the frame (a figure walking in later counted before)
            hs = []; first = None
            for u in ((0.0, .25, .5, .75, 1.0) if IN_OLD else [n_ / 10.0 for n_ in range(11)]):
                try: zz, fx, _fy, _r = sh.camera(u)
                except Exception: zz, fx = 1.0, 960.0
                try: hx = float(hero.x) if IN_OLD else float(hero.root_x(s["t0"] + u * (s["t1"] - s["t0"])))
                except Exception: hx = float(hero.x)
                sx = (hx - float(fx)) * float(zz) + 960.0
                if not IN_OLD and not 0 <= sx <= 1920: continue
                h = _height(hero, float(zz))
                if h is None: continue
                hs.append(h)
                if first is None: first = (u, h, sx)
            if first:
                fu, fh, sx = first
                r.update(hero=(hero.d or {}).get("id"), h0=round(fh, 1), hmin=round(min(hs), 1), in_at=round(fu, 1),
                         third=0 if sx < 640 else 2 if sx > 1280 else 1, sx=round(sx), side=0 if not float(hero.face or 0) else (1 if float(hero.face) > 0 else -1))
            else: r.update(hero=(hero.d or {}).get("id"), off_screen=True)
        if kind in FIXED: r["size"] = FIXED[kind]
        elif r.get("h0") is None and not acts_ and os.environ.get("RM_EMPTYSIZE_OLD") != "1":
            # 18. 12. (petrov83 act 2): a shot with no figure has no hero to measure, so it read "wide" whatever its frame and
            # three diagram rows in a row tripped B4's run rule; now its size comes from its camera zoom, the inverse of
            # gbuild.EMPTY_Z (xwide 1.0, wide 1.2, mlong 1.45, medium 1.8). RM_EMPTYSIZE_OLD=1 = "wide", as before.
            r["size"] = "medium" if z0 >= 1.79 else "mlong" if z0 >= 1.44 else "wide" if z0 >= 1.19 else "xwide"
        elif r.get("h0") is None: r["size"] = "wide"
        else:
            b = G["size_bands"]; h = r["h0"] if IN_OLD else round(r["h0"], 1)  # 11. 12. (his "Jj" 16:43): a band's upper edge belongs to it - a new recipe wide lands at 55.0 %
            r["size"] = "xwide" if h < b[0] else "wide" if (h < b[1] if IN_OLD else h <= b[1]) else "mlong" if h < b[2] else "medium" if h < b[3] else "close"
        if dr_ is not None: sh.drift = dr_
        rows.append(r)
    return G, rows


def findings(P, story, G, rows):
    """-> (summary dict, [warning lines])"""
    pl = [r for r in rows if r["played"]]; out = []; n = len(pl)
    if not n: return dict(played=0), ["G0: no played shots - nothing measured"]
    sizes = Counter(r["size"] for r in pl)
    fmt = str(story.get("format", "")).lower(); cap = (G["wide_share_max"] or {}).get(fmt)
    wides = sizes["xwide"] + sizes["wide"]; share = 100.0 * wides / n
    if cap is not None and share > cap: out.append(f"G1 wide shots {wides}/{n} played ({share:.0f} %), ceiling for {fmt.upper()} {cap} %")
    if cap is None: out.append(f"G1 wide shots {wides}/{n} played ({share:.0f} %); format '{fmt or '?'}' has no ceiling in gates grammar.wide_share_max")
    allr = []; cur = []
    for r in rows:
        if r["played"] and cur and cur[-1]["size"] == r["size"]: cur.append(r); continue
        if cur: allr.append(cur)
        cur = [r] if r["played"] else []
    if cur: allr.append(cur)
    runs = [c for c in allr if len(c) > G["run_max"]]
    kr = []; cur = []  # the same run by kind (what Muse counted on Tunnel 57: "wide" 47 of 51, run 9)
    for r in rows:
        if r["played"] and cur and cur[-1]["kind"] == r["kind"]: cur.append(r); continue
        if cur: kr.append(cur)
        cur = [r] if r["played"] else []
    if cur: kr.append(cur)
    kinds = Counter(r["kind"] for r in pl); kmax = max(kr, key=len)
    for c in runs: out.append(f"G2 {len(c)} {c[0]['size']} shots in a row: shots {c[0]['k']}-{c[-1]['k']} (max {G['run_max']})")
    for a, b in zip(rows, rows[1:]):
        if a["played"] and b["played"] and a["size"] == b["size"] and a.get("third") is not None and (a.get("third"), a.get("side")) == (b.get("third"), b.get("side")):
            out.append(f"G3 shots {a['k']} and {b['k']}: same size ({a['size']}), hero facing the same way in the same third - a jump cut unless the set changes the picture")
    for r in pl:
        if r.get("hmin") is not None and r["kind"] not in FIXED and r["hmin"] < G["legible_min_pct"]:
            out.append(f"G4 shot {r['k']}: {r.get('hero')} down to {r['hmin']:.0f} % of the frame height (floor {G['legible_min_pct']} %)")
    un = [r for r in pl if r["origin"] in ("build", "auto")]
    org = Counter(r["origin"] for r in pl)
    if un: out.append(f"G5 {len(un)}/{n} played shots zoom with no written camera (build {org['build']}, auto {org['auto']}): shots {', '.join(str(r['k']) for r in un[:12])}{' ...' if len(un) > 12 else ''}")
    zc = Counter(round(round(r["zoom"] / .005) * .005, 3) for r in pl)
    zr, zn = zc.most_common(1)[0]
    if 100.0 * zn / n > G["uniform_zoom_share_max"]: out.append(f"G6 zoom x{zr:.3f} in {zn}/{n} played shots ({100.0 * zn / n:.0f} %, max {G['uniform_zoom_share_max']} %)")
    for r in pl:
        if not r["acts"] and r["origin"] != "written" and r["t1"] - r["t0"] > G["static_max_s"]:
            out.append(f"G10 shot {r['k']}: {r['t1'] - r['t0']:.1f} s with no action and no written camera move ({r['origin']} zoom x{r['zoom']:.3f} does not count)")
    summ = dict(played=n, sizes={k: sizes[k] for k in ORDER if sizes[k]}, wide=wides, wide_pct=round(share), wide_cap=cap,
                longest_run=max(len(c) for c in allr), run_max=G["run_max"], origins=dict(org), unwritten=len(un),
                common_zoom=zr, common_zoom_n=zn, kinds=dict(kinds.most_common()), kind_run=len(kmax), kind_run_kind=kmax[0]["kind"],
                kind_run_at=[kmax[0]["k"], kmax[-1]["k"]])
    return summ, out


def _available():
    from . import shots as SH, kit, props as PR, sets as ST
    return dict(kinds=sorted(SH.KINDS), poses=sorted(kit.POSES), interactions=sorted(list(SH.Shot.GAP) + ["look"]), acts=list(ACT_DOS),
                held=sorted(PR.ICONS), props=sorted(PR.ICONS), sets=sorted(ST.SETS), camera=list(CAM_MOVES))


def _poses(o, out):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "pose" and isinstance(v, str): out.add(v)
            else: _poses(v, out)
    elif isinstance(o, list):
        for v in o: _poses(v, out)


def coverage(tl, rows):
    """-> {category: dict(used={name: shots}, unknown={name: shots}, n_used, n_avail, unused=[names])}"""
    from .shots import PRESETS
    av = _available(); seen = {c: Counter() for c in COV}
    org = {r["k"]: r.get("origin") for r in rows}
    def names(v): return {x for x in (v if isinstance(v, list) else [v]) if isinstance(x, str)}
    for i, s in enumerate(tl.shots):
        u = {c: set() for c in COV}
        try: ins = [d_["spec"] for d_ in tl.inserts_of(i)]
        except Exception: ins = []
        for j, sp in enumerate([s["spec"]] + ins):  # j > 0: an insert, counted with its shot
            u["kinds"].add(sp.get("kind", "wide")); u["sets"] |= names(sp.get("set"))
            for it in sp.get("interact", []) or []:
                if isinstance(it, dict): u["interactions"] |= names(it.get("type")); u["held"] |= names(it.get("prop"))
            for p in sp.get("props", []) or []:
                if isinstance(p, dict): u["props"] |= names(p.get("icon"))
            cam = sp.get("cam") if isinstance(sp.get("cam"), dict) else {}
            u["camera"] |= names(cam.get("move")) | {k for k in ("keys", "handheld", "vertigo") if cam.get(k)}
            if not cam.get("move") and not cam.get("keys"):
                o = org.get(s["k"]) if j == 0 else None
                if "zoom" in cam and o == "written": u["camera"].add("zoom")
                f = cam.get("focus")
                if o != "build" and isinstance(f, list) and len(f) > 1 and isinstance(f[0], (list, tuple)) and f[0] != f[-1]: u["camera"].add("focus")
            _poses(sp.get("beats"), u["poses"])
            for c in sp.get("chars", []) or []:
                if not isinstance(c, dict): continue
                _poses(c, u["poses"])
                u["poses"].update(b["pose"] for b in PRESETS.get(c.get("preset"), []) if isinstance(b, dict) and isinstance(b.get("pose"), str))
                for a in c.get("acts", []) or []:
                    if isinstance(a, dict): u["acts"] |= names(a.get("do"))
                u["acts"] |= {k for k in ("walk", "pass", "mocap") if c.get(k)}
                u["held"] |= names(c.get("holding"))
        for c in COV: seen[c].update(u[c])
    out = {}
    for c in COV:
        A = set(av[c]); used = {k: v for k, v in seen[c].most_common() if k in A}
        out[c] = dict(used=used, unknown={k: v for k, v in seen[c].items() if k not in A}, n_used=len(used), n_avail=len(A),
                      unused=[k for k in av[c] if k not in used])
    return out


def _cov_text(d):
    """'top six used ...; never: ...; unknown to the engine: ...' - one wording for `plan` and `report`."""
    us = ", ".join(f"{k} {v}" for k, v in list(d["used"].items())[:6]) + (" ..." if d["n_used"] > 6 else "")
    never = f"; never: {', '.join(d['unused'])}" if d["n_avail"] <= 15 and d["unused"] else ""
    unk = f"; unknown to the engine: {', '.join(d['unknown'])}" if d["unknown"] else ""
    return (us or "none") + never + unk


def cov_lines(cv):
    yield "GRAMMAR: coverage (written in the story / available in the engine): " + ", ".join(f"{c} {cv[c]['n_used']}/{cv[c]['n_avail']}" for c in COV)
    for c in COV: yield f"GRAMMAR: coverage {c}: {_cov_text(cv[c])}"


def _action(sp):
    """Fable B: body action = an act other than walk / wait, an interact, a mocap, or a pose beat."""
    if sp.get("interact"): return True
    if any(isinstance(b, dict) and b.get("pose") for b in (sp.get("beats") or [])): return True
    for c in sp.get("chars", []) or []:
        if not isinstance(c, dict): continue
        if c.get("mocap") or c.get("interact"): return True
        if any(isinstance(a, dict) and a.get("do") not in (None, "walk", "wait") for a in c.get("acts", []) or []): return True
        if any(isinstance(b, dict) and b.get("pose") for b in (c.get("beats") or [])): return True
    return False


def _mocap(sp): return any(isinstance(c, dict) and c.get("mocap") for c in sp.get("chars", []) or [])


def _reasons(P, tl):
    """{floor code: [(row id, verb, recipe)]} - shot-list rows whose act / changes cell names a verb from VERBS
    and whose shot does not already draw it (a row with an interact is no reason for C2, a mocap shot none for C6)."""
    from .shotlint import parse
    _, rows, _ = parse(os.path.join(P, "shotlist.md")); out = {}
    by_sl = {}
    for s in tl.shots: by_sl.setdefault(str(s["spec"].get("sl", "")), []).append(s["spec"])
    for r in rows:
        if r.get("world", "").strip().upper() != "SCENE": continue
        txt = re.sub(r'@"[^"]*"', "", r.get("act", "")).lower(); specs = by_sl.get(str(r.get("ID", "")).strip(), [])
        has = dict(C2=any(sp.get("interact") or any(isinstance(c, dict) and c.get("interact") for c in sp.get("chars", []) or []) for sp in specs),
                   C5=any(_action(sp) for sp in specs), C6=any(_mocap(sp) for sp in specs), C1=any(_action(sp) for sp in specs))
        for vs, rec, codes in VERBS:
            m = re.search(vs, txt)
            if not m: continue
            v = m.group(0)
            for c in codes:
                if not has.get(c): out.setdefault(c, []).append((r.get("ID", "?"), v, rec))
    return out


def floors(P, story, tl, rows, cv):
    """-> (list of dicts, lines). Per-format floors in gates.json grammar.coverage (_src warn); below a floor the line names the
    shot-list rows that give a reason, or says that none does (an accepted answer). Never blocks."""
    G = _gates(P).get("coverage") or {}; fmt = str(story.get("format", "")).lower()
    if not G or not fmt: return [], []
    pl = {r["k"] for r in rows if r["played"]}; specs = [s["spec"] for s in tl.shots if s["k"] in pl]; n = len(specs) or 1
    have = dict(acts_min=len([k for k in cv["acts"]["used"] if k not in ("walk", "wait")]), interactions_min=cv["interactions"]["n_used"],
                poses_min=cv["poses"]["n_used"], camera_written_min=cv["camera"]["n_used"],
                action_shot_pct_min=round(100.0 * sum(_action(sp) for sp in specs) / n), mocap_shot_pct_min=round(100.0 * sum(_mocap(sp) for sp in specs) / n))
    try: why = _reasons(P, tl)
    except Exception as e: why = {}; print(f"GRAMMAR: coverage floor reasons not read ({type(e).__name__}: {e})")
    res, lines = [], []
    for code, key, what in FLOORS:
        want = (G.get(key) or {}).get(fmt)
        if want is None or have[key] >= want: continue
        rs = why.get(code, []); unit = " %" if key.endswith("pct_min") else ""
        tail = (f"rows {', '.join(dict.fromkeys(str(r[0]) for r in rs[:12]))}{' ...' if len(rs) > 12 else ''} give a reason ("
                + "; ".join(dict.fromkeys(f"{v} -> {rec}" for _, v, rec in rs)) + ")") if rs else "no row gives a reason"
        res.append(dict(code=code, what=what, have=have[key], floor=want, rows=[r[0] for r in rs]))
        lines.append(f"{code} {what} {have[key]}{unit}, floor {fmt.upper()} {want}{unit}: {tail}")
    return res, lines


def check(P, story, tl, built):
    """`plan`: print GRAMMAR lines, write work/grammar.json. Returns the warning lines."""
    if OFF: return []
    G, rows = measure(P, tl, built)
    summ, out = findings(P, story, G, rows)
    sp = os.path.join(P, "story.json")
    sha = hashlib.sha1(open(sp, "rb").read()).hexdigest()[:12] if os.path.exists(sp) else None
    os.makedirs(os.path.join(P, "work"), exist_ok=True)
    d = dict(story_sha=sha, summary=summ, warnings=out, shots=rows)
    cv = None
    if not COV_OFF:  # 11. 12. (W3.2): coverage, measured only
        try: cv = coverage(tl, rows); d["coverage"] = cv
        except Exception as e: print(f"GRAMMAR: coverage not measured ({type(e).__name__}: {e})")
    fl = []
    if cv and not FLOOR_OFF:  # 11. 12. (W7.4): floors, WARN only
        d["floors"], fl = floors(P, story, tl, rows, cv)
    json.dump(d, open(os.path.join(P, "work", "grammar.json"), "w", encoding="utf-8"), indent=1)
    print(line(summ))
    for w in out: print("GRAMMAR:", w)
    if cv:
        for l_ in cov_lines(cv): print(l_)
    for l_ in fl: print("GRAMMAR:", l_)
    return out


def line(s):
    if not s.get("played"): return "GRAMMAR: no played shots"
    sz = ", ".join(f"{k} {v}" for k, v in s["sizes"].items())
    o = s["origins"]; kd = ", ".join(f"{k} {v}" for k, v in s.get("kinds", {}).items())
    return (f"GRAMMAR: kinds of the {s['played']} played shots: {kd}; longest run of one kind {s.get('kind_run')} ({s.get('kind_run_kind')}, shots {s.get('kind_run_at', ['?', '?'])[0]}-{s.get('kind_run_at', ['?', '?'])[1]})\n"
            f"GRAMMAR: sizes of the {s['played']} played shots: {sz}; wide {s['wide']}/{s['played']} ({s['wide_pct']} %); longest same-size run {s['longest_run']}; "
            f"zoom written {o.get('written', 0)}, build {o.get('build', 0)}, auto {o.get('auto', 0)}, none {o.get('none', 0)}")


def report_rows(P):
    """`report`: (table rows, findings) from work/grammar.json; WARN only."""
    if OFF: return [], []
    p = os.path.join(P, "work", "grammar.json")
    if not os.path.exists(p): return [], [("WARN", "work/grammar.json missing - run `plan` first (shot grammar not measured)")]
    d = json.load(open(p, encoding="utf-8")); s = d.get("summary", {}); out = []
    sp = os.path.join(P, "story.json")
    if os.path.exists(sp) and d.get("story_sha") != hashlib.sha1(open(sp, "rb").read()).hexdigest()[:12]:
        out.append(("WARN", "work/grammar.json is older than story.json - run `plan` again"))
    if not s.get("played"): return [], out
    tab = [("shot kinds, played", ", ".join(f"{k} {v}" for k, v in s.get("kinds", {}).items()) + f"; longest run of one kind {s.get('kind_run')}", "measured", "-"),
           ("shot sizes, played (grammar)", ", ".join(f"{k} {v}" for k, v in s["sizes"].items()), "measured, no target yet", "-"),
           ("wide share, played", f"{s['wide']}/{s['played']} ({s['wide_pct']} %)", f"≤{s['wide_cap']} % (proposal)" if s.get("wide_cap") is not None else "no ceiling", "WARN" if s.get("wide_cap") is not None and s["wide_pct"] > s["wide_cap"] else "OK"),
           ("longest same-size run", str(s["longest_run"]), f"≤{s['run_max']}", "WARN" if s["longest_run"] > s["run_max"] else "OK"),
           ("zoom with no written camera (build / auto)", f"{s['unwritten']}/{s['played']}", "measured", "-"),
           ("most common zoom ratio", f"x{s['common_zoom']:.3f} in {s['common_zoom_n']}/{s['played']}", "measured", "-")]
    out += [("WARN", "grammar " + w) for w in d.get("warnings", [])]
    cv = d.get("coverage") if not COV_OFF else None
    if not COV_OFF and not cv: out.append(("WARN", "coverage not measured (work/grammar.json has none) - run `plan` again; a coverage error is printed there"))
    for c in COV if cv else ():  # 11. 12. (W3.2): coverage rows, measured only
        if c in cv: tab.append((f"coverage: {c} (shots)", f"{cv[c]['n_used']}/{cv[c]['n_avail']} - {_cov_text(cv[c])}", "measured", "-"))
    for f in d.get("floors", []) if not FLOOR_OFF else ():  # 11. 12. (W7.4): below a floor = WARN; answer it under ## Verdict (fixed, or the reason)
        tab.append((f"coverage floor {f['code']}: {f['what']}", str(f["have"]), f"≥{f['floor']} (proposal)", "WARN"))
        out.append(("WARN", f"coverage {f['code']} {f['what']} {f['have']} below {f['floor']}: " + (f"rows {', '.join(map(str, f['rows'][:12]))} give a reason" if f["rows"] else "no row gives a reason") + " - answer under ## Verdict"))
    return tab, out
