"""lint-shots: measure comradeyou/episodes/<slug>/shotlist.md BEFORE any story.json (8 Dec 2026, Fable workflow item 5).

Shot list format (the craft is in .claude/skills/cy-direct/SKILL.md):
  header lines before the table, one of them "Hero: <name>" (more names: "Hero: Karel, Jana")
  | ID | sents | world | set | framing | changes | act | scale | plate |
  ID     unique (1, 2, 2a ...); story.json shots carry it as "sl"
  sents  sentence numbers from `python3 -m engine sentences` ("12" or "12-14"); every sentence exactly once, in order
  world  SCENE | FILE | PHOTO | CARD
  act    who DOES what on which cue word: Karel climbs down @"hallway"; Jana hands over the envelope @"cash" (SCENE: required)
  scale  the scale reference of a SCENE shot: "door 2.05 = 656 px; Karel s .8 = 1.72 m" (SCENE: required)
  plate  name of the background plate / FILE layout (counts reuse)
  recipe 10th column, required (RM_GATEFLOW_OLD=1: optional): how `engine build` compiles the row into a story.json shot (engine/recipes.py)
Numbers come from comradeyou/gates.json "shots" (one home for numbers).
LONG (8 Dec 2026, Fable review 3B): header lines "Chapter 1: 0-41", "Chapter 2: 42-97" ... (sentence ranges); `lint-shots <P> --chapter N`
measures only that chapter's rows (SCENE share against shots.long.chapter_scene_pct) and is the gate for G3.N.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COLS = ["ID", "sents", "world", "set", "framing", "changes", "act", "scale", "plate"]
WORLDS = {"SCENE", "FILE", "PHOTO", "CARD"}


def gates(P=None):
    """gates.json "shots": common merged with the episode's format (brief.md 'Format:' or stav.json "format")."""
    from .chpaths import channel_file as _chf  # 11. 12.: gates.json of the episode's channel
    g = json.load(open(_chf("gates.json", P), encoding="utf-8")); s = g["shots"]
    if "common" not in s: return s
    from .scriptlint import _hdr
    f = _hdr(os.path.join(P, "brief.md")).get("format", "") if P else ""
    if not f and P:
        try: f = json.load(open(os.path.join(P, "stav.json"), encoding="utf-8")).get("format", "")
        except Exception: pass
    f = (f.lower().split() or [""])[0]
    fmts = ("short", "mid", "long") if os.environ.get("RM_FORMATS_OLD") == "1" else tuple(k for k in g["script"] if k != "common" and not k.startswith("_"))  # 9 Dec: formats = gates.json keys; RM_FORMATS_OLD=1 = fixed list
    if f not in fmts: sys.exit("lint-shots: add 'Format: " + "|".join(x.upper() for x in fmts) + "' to brief.md or \"format\" to stav.json")
    return dict(s["common"], **s[f], _script=g["script"][f])


def _norm(w): return re.sub(r"[\W_]", "", w.lower())


# 12 Dec 2026 (Fable docs/fable/FABLE-GRAMATIKA-DO-VIDEA-2026-12-12.md task 1, his word 14:47): the framing cell is strict,
# "size, side, third[, push|pull]", so `build` can carry it into the video. RM_FRAMECELL_OLD=1 = free text, hero from the act text.
FRAME_OLD = os.environ.get("RM_FRAMECELL_OLD") == "1"
LIFE_OLD = os.environ.get("RM_LIFE_OLD") == "1"  # 15. 12.: eye line / frontal / idle hands checks (see check below)
_VT = []
def _VERBS():
    """act verbs that draw something (engine/data/verbs.json: every class's verbs, pose verbs with a pose, Mixamo verbs), cached"""
    if not _VT:
        d = json.load(open(os.path.join(os.path.dirname(__file__), "data", "verbs.json"))); ks = set()
        for cl in (d.get("classes") or {}).values():
            vs = cl.get("verbs") or []
            for k in (vs if isinstance(vs, list) else [k for k, v in vs.items() if v]): ks.add(_norm(k.split()[0]))
        for k, v in ((d.get("mixamo") or {}).get("verbs") or {}).items():
            if v: ks.add(_norm(k.split()[0]))
        _VT.append(ks)
    return _VT[0]
SCENE_SIZES = ("xwide", "wide", "mlong", "medium", "close", "ots", "pov")
PAPER_SIZES = ("insert", "close")
SIDES = ("front", "3/4 l", "3/4 r", "profile l", "profile r", "behind", "two")
THIRDS = ("left", "center", "right", "crosses", "empty")


def _scaled_sets():
    """sets with a px/m in engine/data/sets_scale.json (18. 12.)"""
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "sets_scale.json")
    try: return {k for k in json.load(open(p, encoding="utf-8")) if not k.startswith("_")}
    except Exception: return set()

def frame_cell(cell, world):
    """-> (dict(size, side, third, cam), error or None). SCENE: size, side, third[, push|pull]; ots side 'behind <name>',
    pov side free ('eye line'), '3/4 two' = side 'two', 'left third' = 'left'. FILE / PHOTO / CARD: insert|close, <what>."""
    parts = [x.strip().lower() for x in (cell or "").split(",") if x.strip()]
    # 18. 12. (petrov83 row 13, his 20:26 "Jo"): push_big / pull_big = a big camera move (camx.big_moves, max 3 per period
    # episode), not limited by push_in_pct_max. RM_BIGMOVE_OLD=1 = not accepted (a framing error), as before.
    big_ = ("push_big", "pull_big") if os.environ.get("RM_BIGMOVE_OLD") != "1" else ()
    cam = parts.pop() if parts and parts[-1] in ("push", "pull") + big_ else None
    f = dict(size=parts[0] if parts else "", side=None, third=None, cam=cam)
    if world != "SCENE":
        return f, (None if f["size"] in PAPER_SIZES else f"framing '{cell}': {world} size must be {' / '.join(PAPER_SIZES)}")
    if len(parts) != 3: return f, f"framing '{cell}': write size, side, third[, push|pull]"
    size, side, third = parts
    if size not in SCENE_SIZES: return f, f"framing '{cell}': size must be {' / '.join(SCENE_SIZES)}"
    side = "two" if side in ("3/4 two", "two") else "behind" if side.startswith("behind") and size == "ots" else side
    if size != "pov" and side not in SIDES: return f, f"framing '{cell}': side must be {' / '.join(SIDES)} (profile needs L or R)"
    third = re.sub(r"\s+third$", "", third)
    if third not in THIRDS: return f, f"framing '{cell}': third must be {' / '.join(THIRDS)}"
    if third == "crosses" and size not in ("xwide", "wide", "mlong"): return f, f"framing '{cell}': crosses needs a wide size"
    f.update(size=size, side=side, third=third); return f, None


def _grammar(P=None):
    from .chpaths import channel_file as _chf
    try: return json.load(open(_chf("gates.json", P), encoding="utf-8")).get("grammar", {})
    except Exception: return {}


def skill_check():
    """12 Dec (Fable cy-grammar check 11, his "Jj" 15:27): the grammar skill is over its word cap (engine/gate.py CAPS) or names a
    `shots.*` / `grammar.*` key that gates.json lacks -> ERROR, so the skill cannot grow or drift quietly. RM_SKILLCAP_OLD=1 = no check."""
    if os.environ.get("RM_SKILLCAP_OLD") == "1": return []
    f = os.path.join(ROOT, ".claude", "skills", "cy-grammar", "SKILL.md")
    if not os.path.exists(f): return []
    from .gate import CAPS
    from .scriptlint import WORD
    t = open(f, encoding="utf-8").read(); out = []; cap = CAPS.get(".claude/skills/cy-grammar/SKILL.md")
    n = len(WORD.findall(t))
    if cap and n > cap: out.append(("ERROR", f"cy-grammar: {n} words, cap {cap} (a new rule replaces an old one)"))
    g = json.load(open(os.path.join(ROOT, "comradeyou", "gates.json"), encoding="utf-8"))
    for k in sorted(set(re.findall(r"`((?:shots|grammar)\.[a-z_.]+)`", t))):
        d = g
        for part in k.split("."):
            d = d.get(part) if isinstance(d, dict) else None
        if d is None: out.append(("ERROR", f"cy-grammar names `{k}`, which gates.json does not have"))
    # 12 Dec 15:54 (his "tak si to hlídej"): he keeps a copy on his claude.ai account; when it differs from the repo, say so
    import glob
    # 13 Dec: the account sync writes `name: "cy-grammar"` and drops the last newline, so compare
    # without frontmatter quotes and trailing spaces (RM_ACCGRAMMAR_OLD=1 = byte for byte)
    def _norm(s):
        if os.environ.get("RM_ACCGRAMMAR_OLD") == "1": return s
        return "\n".join(re.sub(r'^(\w+): "(.*)"$', r"\1: \2", l).rstrip() for l in s.rstrip().splitlines())
    for acc in glob.glob(os.path.expanduser("~/.claude/skills/synced/*/cy-grammar/SKILL.md")):
        if _norm(open(acc, encoding="utf-8").read()) != _norm(t):
            out.append(("WARN", "cy-grammar on his account differs from the repo: send him .claude/skills/cy-grammar/SKILL.md to replace it"))
    return out


def recipe_ids(recipe):
    """figure ids named by the recipe ('act pavel ...', 'deal postman,pavel ...'); none for file / map / empty"""
    t = (recipe or "").split()
    if len(t) < 2 or t[0] in ("file", "map", "empty", "chart") or "=" in t[1]: return []
    ids = [x for x in t[1].split(",") if x]
    if t[0] == "across" and os.environ.get("RM_GROUND_OLD") != "1":  # 12. 12. (Hranice lacks 2): hide=<id> lies still while the others cross
        ids += [x.split("=", 1)[1] for x in t[2:] if x.startswith("hide=") and len(x) > 5]
    return ids


def parse(path):
    """(header dict, rows, problems)"""
    hdr, rows, bad = {}, [], []
    if not os.path.exists(path): return hdr, rows, [("ERROR", f"{os.path.basename(path)} missing")]
    cols = None
    for n, line in enumerate(open(path, encoding="utf-8"), 1):
        l = line.strip()
        if not l.startswith("|"):
            m = re.match(r"^\**([A-Za-z][A-Za-z0-9 ]*)\**:\s*(.+)$", l)
            if m and cols is None: hdr[m.group(1).strip().lower()] = m.group(2).strip()
            continue
        cells = [c.strip() for c in l.strip("|").split("|")]
        if cols is None:
            cols = cells
            if [c.lower() for c in cols[:len(COLS)]] != [c.lower() for c in COLS]:
                bad.append(("ERROR", f"line {n}: table columns must be {' | '.join(COLS)}")); return hdr, rows, bad
            continue
        if set("".join(cells)) <= set("-: "): continue
        if len(cells) < len(COLS): bad.append(("ERROR", f"line {n}: {len(cells)} cells, need {len(COLS)}")); continue
        r = dict(zip(COLS, cells)); r["_line"] = n
        for k, v in zip(cols[len(COLS):], cells[len(COLS):]): r[k.strip().lower()] = v  # optional extra columns: recipe (engine/recipes.py)
        rows.append(r)
    if cols is None: bad.append(("ERROR", "no shot table found"))
    return hdr, rows, bad


def _sents(v):
    m = re.match(r"^(\d+)\s*(?:[-–]\s*(\d+))?$", v.strip())
    if not m: return None
    a = int(m.group(1)); b = int(m.group(2) or a)
    return list(range(a, b + 1)) if b >= a else None


def chapters(hdr):
    """{N: (first sentence, last sentence)} from header lines 'Chapter N: a-b'."""
    out = {}
    for k, v in hdr.items():
        m = re.match(r"chapter\s*(\d+)$", k); r = _sents(v) if m else None
        if m and r: out[int(m.group(1))] = (r[0], r[-1])
    return out


def chapter_rows(P, n):
    """(rows of chapter n, (a, b)) or (None, None)."""
    hdr, rows, _ = parse(os.path.join(P, "shotlist.md")); ch = chapters(hdr).get(int(n))
    if not ch: return None, None
    return [r for r in rows if _sents(r["sents"]) and ch[0] <= _sents(r["sents"])[0] <= ch[1]], ch


def lint_file(P, chapter=None):
    """([(level, message)], metrics dict). chapter=N: only that chapter's rows (LONG)."""
    G = gates(P); out = []
    hdr, rows, out_ = parse(os.path.join(P, "shotlist.md")); out += out_
    if not rows: return out, {}
    try: T = json.load(open(os.path.join(P, "timing.json"), encoding="utf-8"))
    except Exception: return out + [("ERROR", "timing.json missing (align the locked VO first)")], {}
    S = T["sentences"]; dur = float(T.get("duration") or S[-1]["end"])
    ch = None
    if chapter is not None:
        ch = chapters(hdr).get(int(chapter))
        if not ch: return out + [("ERROR", f"no header line 'Chapter {chapter}: <first>-<last>' (sentence numbers)")], {}
        rows = [r for r in rows if _sents(r["sents"]) and ch[0] <= _sents(r["sents"])[0] <= ch[1]]
        if not rows: return out + [("ERROR", f"chapter {chapter}: no rows in sentences {ch[0]}-{ch[1]}")], {}
        S = S[:ch[1] + 1]; dur = T["sentences"][ch[1] + 1]["start"] if ch[1] + 1 < len(T["sentences"]) else dur
        G = dict(G, scene_pct=G.get("chapter_scene_pct", G["scene_pct"]))
    if not hdr.get("hero"):  # older episodes keep hero / aliases / cases in stav.json
        try:
            st_ = json.load(open(os.path.join(P, "stav.json"), encoding="utf-8"))
            for k in ("hero", "aliases", "cases"):
                v = st_.get(k); hdr.setdefault(k, ", ".join(v) if isinstance(v, list) else (v or ""))
        except Exception: pass
    heroes = {_norm(x) for k in ("hero", "aliases", "cases") for x in re.split(r"[\s,/]+", hdr.get(k, "")) if len(_norm(x)) > 2}
    if not heroes: out.append(("ERROR", "header line 'Hero: <name>' missing"))
    if not hdr.get("skills"): out.append(("WARN", "header line 'Skills: ...' missing (which craft was loaded)"))
    seen, ids, nxt = set(), set(), (ch[0] if ch else 0); shots = []
    for r in rows:
        sid = r["ID"]; w = r["world"].upper(); ss = _sents(r["sents"])
        if sid in ids: out.append(("ERROR", f"shot {sid}: duplicate ID"))
        ids.add(sid)
        if w not in WORLDS: out.append(("ERROR", f"shot {sid}: world '{r['world']}' (SCENE / FILE / PHOTO / CARD)"))
        if ss is None and w in ("CARD", "SCENE") and r["sents"].strip() in ("-", "—") and (w == "CARD" or r["set"].strip().lower() not in ("", "-", "—", "void", "black")) and os.environ.get("RM_CARDROW_OLD") != "1":
            # 14. 12. (b59, his 10:38 "závěrečná karta ještě, 5s"): a silent closing row (sents -, recipe `card lines="a; b" [foot=] [hold=5]`): world CARD = on black, world SCENE with a set = over that scene, dimmed
            if not (r.get("recipe") or "").strip().startswith("card "): out.append(("ERROR", f"shot {sid}: a silent CARD row needs the recipe `card lines=\"...; ...\" [foot=] [hold=5]`"))
            continue
        if ss is None: out.append(("ERROR", f"shot {sid}: sents '{r['sents']}' (use 12 or 12-14)")); continue
        if ss[0] != nxt: out.append(("ERROR", f"shot {sid}: starts at sentence {ss[0]}, expected {nxt} (every sentence once, in order)"))
        if ss[-1] >= len(S): out.append(("ERROR", f"shot {sid}: sentence {ss[-1]} does not exist (0-{len(S) - 1})")); continue
        nxt = ss[-1] + 1
        words = {_norm(x["w"]) for i in ss for x in S[i].get("words", [])} | {_norm(x) for i in ss for x in S[i]["text"].split()}
        if w == "SCENE":
            if not r["act"] or r["act"] in ("-", "—"): out.append(("ERROR", f"shot {sid}: SCENE without an act (who DOES what on which cue word)"))
            # 18. 12. (petrov83, his 22:42 "Spravit co nesedí"): a set with no px/m in engine/data/sets_scale.json (space, a desk
            # top from above, a plate) has no metric scale to give; there the cell says "not to scale". RM_NOSCALE_OLD=1 = refused.
            _ns = (os.environ.get("RM_NOSCALE_OLD") != "1" and "not to scale" in r["scale"].lower() and r.get("set", "").strip() not in _scaled_sets())
            if not _ns and not (re.search(r"\d[\d.,]*\s*m\b", r["scale"]) and re.search(r"\d\s*px", r["scale"])):
                out.append(("ERROR", f"shot {sid}: scale must give metres and px (door 2.05 m = 656 px; Karel 1.72 m)"))
            if r["set"].strip().lower() in ("", "-", "—", "void", "black", "map"): out.append(("ERROR", f"shot {sid}: SCENE needs a real set"))
        if r["plate"].strip() in ("", "-", "—"): out.append(("ERROR", f"shot {sid}: plate missing (a blank plate dodged the reuse limit)"))
        if os.environ.get("RM_GATEFLOW_OLD") != "1" and r.get("recipe", "").strip() in ("", "-", "—"):  # 8. 12. (INSTRUKCE Process step 5): RM_GATEFLOW_OLD=1 = recipe optional
            out.append(("ERROR", f"shot {sid}: recipe missing (10th column; `engine build` compiles every row from it)"))
        cues = re.findall(r'@"([^"]+)"|@(\S+)', r["act"] + " " + r["changes"])
        for c in cues:
            c = c[0] or c[1]
            if _norm(c.split()[0]) not in words: out.append(("ERROR", f"shot {sid}: cue word '{c}' is not in sentences {r['sents']}"))
        if w == "SCENE" and not cues: out.append(("WARN", f"shot {sid}: SCENE act without a cue word (@\"word\")"))
        if r.get("text"):  # 13. 12.: text over the scene (engine/ontext.py; RM_TEXT_OLD=1 = column ignored)
            from . import ontext as _OT
            if not _OT.OFF:
                its, bd = _OT.parse(r["text"])
                out += [(lv, f"shot {sid}: {m}") for lv, m in bd]
                for it in its:
                    if it["at"] and _norm(it["at"].split()[0]) not in words: out.append(("ERROR", f"shot {sid}: text cue '{it['at']}' is not in sentences {r['sents']}"))
        if r.get("sound"):  # 14. 12.: sound column (engine/soundcol.py; RM_SOUNDCOL_OLD=1 = column ignored)
            from . import soundcol as _SC
            if not _SC.OFF:
                _, bd_, cw_ = _SC.parse(r["sound"])
                out += [(lv, f"shot {sid}: {m}") for lv, m in bd_]
                for c_ in cw_:
                    if _norm(c_.split()[0]) not in words: out.append(("ERROR", f"shot {sid}: sound cue '{c_}' is not in sentences {r['sents']}"))
        if r.get("cut"):  # 18. 12. (his "2" 21:46): the engine's own transition into this row (engine/cutcol.py; RM_CUTCOL_OLD=1 = ignored)
            from . import cutcol as _CC
            if not _CC.OFF:
                tr_, bd_ = _CC.parse(r["cut"]); out += [(lv, f"shot {sid}: {m}") for lv, m in bd_]
                if tr_:
                    ix_ = rows.index(r); pr_ = rows[ix_ - 1] if ix_ else None
                    if pr_ is None or ss[0] == 0: out.append(("ERROR", f"shot {sid}: cut {r['cut']} on the first row (nothing to come from)"))
                    else:
                        gap_ = S[ss[0]]["start"] - S[ss[0] - 1]["end"]; nd_ = _CC.pause_needed(tr_)
                        if gap_ < nd_: out.append(("ERROR", f"shot {sid}: cut {r['cut']} wants a voice pause of {nd_:.2f} s, there is {gap_:.2f} s (sentences {ss[0] - 1}/{ss[0]}): hard cut, or a row that starts after a longer pause"))
        if r.get("over"):  # 18. 12.: OpenFilm overlays (engine/overcol.py; RM_OVER_OLD=1 = column ignored)
            from . import overcol as _OC
            if not _OC.OFF:
                its_, bd_, cw_ = _OC.parse(r["over"])
                out += [(lv, f"shot {sid}: {m}") for lv, m in bd_]
                for c_ in cw_:
                    if _norm(c_.split()[0]) not in words: out.append(("ERROR", f"shot {sid}: over cue '{c_}' is not in sentences {r['sents']}"))
                if its_:
                    from . import ontext as _OT2
                    tx_ = _OT2.parse(r["text"])[0] if r.get("text") and not _OT2.OFF else []
                    out += [(lv, f"shot {sid}: {m}") for lv, m in _OC.row_checks(its_[0], r, {x["ID"]: x for x in rows}, tx_, _OC.fakta_rows(P))]
        act = [_norm(x) for x in r["act"].split()]
        if not FRAME_OLD:
            fc, fe = frame_cell(r["framing"], w)
            if fe: out.append(("ERROR", f"shot {sid}: {fe}"))
            r.update(size=fc["size"], side=fc["side"], third=fc["third"], cam=fc["cam"])
            rid = [_norm(x) for x in recipe_ids(r.get("recipe", ""))]
            hero_ = w in ("SCENE", "PHOTO") and any(t in heroes or t[:-1] in heroes for t in rid)
            if w == "SCENE" and hero_ != any(t in heroes or t[:-1] in heroes for t in act):
                out.append(("ERROR", f"shot {sid}: the act names {'the hero' if not hero_ else 'no hero'} but the recipe draws {'no hero' if not hero_ else 'the hero'} ({r.get('recipe', '').split(' ')[0:2]})"))
        if w == "SCENE" and len(cues) < 2 and any(v in act for v in G.get("pose_verbs", [])): out.append(("WARN", f"shot {sid}: the act reads as a pose"))
        if w == "SCENE" and not LIFE_OLD:  # 15. 12. (his "Ano" 18:40, the Submarine diagnosis: figures stood frontal, arms down,
            # looking at nothing): a lone figure row states where he looks (look=), is never frontal without look=camera, and
            # gives the hands a job (poses= / holding= / a clip). RM_LIFE_OLD=1 = these checks off
            rt_ = (r.get("recipe") or "").split(); rn_ = rt_[0] if rt_ else ""
            lone_ = rn_ in ("works", "close", "sit", "act") and len(recipe_ids(r.get("recipe", ""))) == 1
            ots_ = r.get("size") in ("ots", "pov")
            if lone_ and not ots_:
                kv_ = {x.split("=", 1)[0]: x.split("=", 1)[1] for x in rt_[2:] if "=" in x}
                if "look" not in kv_: out.append(("ERROR", f"shot {sid}: no eye line - add look=<x of the drawn thing he looks at> (or look=camera)"))
                elif r.get("side") == "front" and kv_.get("look") != "camera": out.append(("ERROR", f"shot {sid}: framed front but look= is not camera - he would stare into the lens at nothing; turn him 3/4 to what he looks at"))
                if rn_ in ("works", "close") and not any(k in kv_ for k in ("poses", "holding", "clip")) and not any(v for v in act if v not in G.get("pose_verbs", []) and v in _VERBS()):
                    out.append(("ERROR", f"shot {sid}: the figure only stands - give the hands a job (poses=, holding=) or an act verb"))
        shots.append(dict(id=sid, world=w, t0=S[ss[0]]["start"], plate=r["plate"].strip().lower(), framing=r["framing"].strip().lower(), cues=len(cues),
                          size=r.get("size"), side=r.get("side"), third=r.get("third"),
                          hero=(w in ("SCENE", "PHOTO") and any(t in heroes or t[:-1] in heroes for t in act)) if FRAME_OLD else hero_))  # 12 Dec: the hero is who the recipe draws
    if nxt != len(S) and nxt: out.append(("ERROR", f"sentences {nxt}-{len(S) - 1} have no shot"))
    if not shots: return out, {}
    shots[0]["t0"] = S[ch[0]]["start"] if ch and ch[0] else 0.0
    for a, b in zip(shots, shots[1:] + [dict(t0=dur)]): a["len"] = max(0.0, b["t0"] - a["t0"])
    tot = sum(s["len"] for s in shots) or 1.0
    pct = {w: 100 * sum(s["len"] for s in shots if s["world"] == w) / tot for w in WORLDS}
    avg = tot / len(shots); lens = [s["len"] for s in shots]
    plates = {}
    for s in shots: plates[s["plate"]] = plates.get(s["plate"], 0) + 1
    gap = run = 0.0; gap_at = 0.0; t_run = 0.0
    for s in shots:
        if s["hero"]: run = 0.0
        else:
            if run == 0.0: t_run = s["t0"]
            run += s["len"]
            if run > gap: gap, gap_at = run, t_run
    M = dict(shots=len(shots), minutes=round(tot / 60, 2), scene_pct=round(pct["SCENE"]), file_pct=round(pct["FILE"]),
             photo_pct=round(pct["PHOTO"]), avg_s=round(avg, 1), min_s=round(min(lens), 1), max_s=round(max(lens), 1),
             max_plate=max(plates.values()), no_hero_s=round(gap), no_hero_at=round(gap_at))
    lo, hi = G["scene_pct"]
    if not lo <= M["scene_pct"] <= hi: out.append(("ERROR", f"SCENE {M['scene_pct']} % (target {lo}-{hi} %)"))
    lo, hi = G["avg_shot_s"]
    if not lo <= avg <= hi: out.append(("ERROR", f"average shot {avg:.1f} s (target {lo}-{hi} s)"))
    lo, hi = G["shot_s"]
    for s in shots:
        top = G.get("file_shot_max_s", hi) if s["world"] == "FILE" else hi
        if not lo <= s["len"] <= top: out.append(("ERROR", f"shot {s['id']}: {s['len']:.1f} s (range {lo}-{top} s)"))
        k = G.get("file_layer_every_s", 3) if s["world"] == "FILE" else G.get("cue_every_s", 3)
        if s["world"] == "FILE" and s["len"] > 2 * k and s["cues"] < G.get("file_layers_min", 2): out.append(("ERROR", f"shot {s['id']}: FILE {s['len']:.0f} s with {s['cues']} layer cue(s) (half-empty sheet)"))
        elif s["world"] in ("FILE", "SCENE") and s["cues"] < int(s["len"] // k): out.append(("WARN", f"shot {s['id']}: {s['cues']} cue(s) in {s['len']:.0f} s (one every {k} s)"))
        if s["world"] == "SCENE" and s["len"] > G.get("new_image_max_s", 99): out.append(("WARN", f"shot {s['id']}: one picture for {s['len']:.0f} s"))
    for a, b in zip(shots, shots[1:]):
        if a["plate"] == b["plate"] and a["framing"] == b["framing"]: out.append(("ERROR", f"shots {a['id']}, {b['id']}: same plate and framing in a row"))
    if not FRAME_OLD and os.environ.get("RM_NEIGHBOUR_OLD") != "1":  # 12 Dec (Fable cy-grammar check 4, his "Jj" 15:27): neighbours differ in >= N of size, side, third
        from .gatesrc import level as _lv
        gg = _grammar(P); nmin = int(gg.get("neighbour_diff_min", 0) or 0)
        for a, b in zip(shots, shots[1:]):
            if nmin and a["world"] == b["world"] == "SCENE" and a.get("size") and b.get("size"):
                d = sum(a[k] != b[k] for k in ("size", "side", "third"))
                if d < nmin: out.append((_lv("grammar.neighbour_diff_min", "ERROR"), f"shots {a['id']}, {b['id']}: differ in {d} of size, side, third (min {nmin}, grammar.neighbour_diff_min)"))
    out += skill_check()
    run = 0.0
    for s in shots:
        run = 0.0 if s["world"] == "SCENE" else run + s["len"]
        if run > G.get("file_run_max_s", 1e9): out.append(("WARN", f"paper for {run:.0f} s up to shot {s['id']} (max {G['file_run_max_s']})")); run = 0.0
    op = [s["len"] for s in shots if s["t0"] < G.get("opening_s", 30)]
    if op and "opening_avg_shot_s" in G and not G["opening_avg_shot_s"][0] <= sum(op) / len(op) <= G["opening_avg_shot_s"][1]: out.append(("WARN", f"opening shots average {sum(op) / len(op):.1f} s"))
    if pct["CARD"] > G.get("card_pct_max", 100): out.append(("ERROR", f"CARD {pct['CARD']:.0f} % (max {G['card_pct_max']})"))
    sc = {} if ch else G.get("_script", {}); br = [] if ch or not os.environ.get("RM_PACKAGING_OLD") else [x.strip() for x in hdr.get("breaks", "").split(",") if x.strip()]; last = -1e9
    if sc and not sc.get("midrolls", [0, 0])[0] <= len(br) <= sc.get("midrolls", [0, 99])[1]: out.append(("WARN", f"{len(br)} breaks declared in 'Breaks:' (script gate {sc.get('midrolls')})"))
    for b in br:
        s = next((x for x in shots if x["id"] == b), None)
        if not s: out.append(("ERROR", f"break shot {b} not in the table")); continue
        if s["world"] != "SCENE" or not s["framing"].startswith("wide") or not s["hero"]: out.append(("ERROR", f"break shot {b}: must be a wide SCENE with the hero"))
        if s["t0"] < sc.get("midroll_not_before_s", 60) or s["t0"] - last < sc.get("midroll_min_gap_s", 300): out.append(("ERROR", f"break shot {b}: too early or too close to the last break"))
        last = s["t0"]
    for p, n in plates.items():
        if n > G["max_per_plate"] and p not in ("", "-", "—"): out.append(("ERROR", f"plate '{p}' used {n}x (max {G['max_per_plate']}, each reuse a new framing + new content)"))
    if gap > G["max_no_hero_s"]: out.append(("ERROR", f"{gap:.0f} s without the hero from {gap_at:.0f} s (max {G['max_no_hero_s']} s)"))
    return out, M


def main(P, chapter=None):
    out, M = lint_file(P, chapter)
    if M:
        print("SHOT LIST " + "  ".join(f"{k}={v}" for k, v in M.items()))
    for lv, m in out: print(f"{lv}: {m}")
    e = sum(1 for lv, _ in out if lv == "ERROR")
    print(f"lint-shots: {e} error(s)" if e else "lint-shots: OK"); return 1 if e else 0
