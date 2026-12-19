"""Episode stages, approvals and the engine guard (8 Dec 2026, Fable workflow items 2 + 3).

An episode folder (any folder with stav.json, or any folder under <channel>/episodes/) has a state file stav.json:
  {"slug", "stage": "S1".."S7", "approvals": [{"gate", "sha": {file: sha1}, "quote", "date"}], "waivers": [], "overrides": []}
Gates (the user decides; the assistant records his words with `approve`):
  G1 brief      brief.md + fakta.md
  G2 script+VO  script.txt + voice.* + timing.json        (VO locked after this)
  G3 shots      shotlist.md (+ keys.json for the key frames)  -> unlocks story.json, plan, stills, animatic
                = A3: needs out/pilot.mp4 (`animatic --keys`, allowed after G2) newer than keys.json; no F2
  G4 animatic   story.json                                 -> unlocks render --res 720
                = machine gate: `approve <P> G4` without a quote checks report (fresh, 0 errors), jumps 0 and F3
  RM_GATEFLOW_OLD=1: the old rules (F2 at G3, his quote at G4, no pilot, recipe optional).
  G5 720p       story.json                                 -> unlocks render 1080 + final
  G6 upload     (the user uploads himself)
Guard: an engine command on an episode folder runs only when the gate it needs is approved AND the gate's files are unchanged since.
  A refusal prints what is missing and the next allowed action. RM_GATE_OLD=1 bypasses it; every bypass is logged in stav.json
  "overrides" and shown by `status`. Folders outside <channel>/episodes/ without stav.json (selftest, examples) are never guarded.
"""
import datetime, glob, hashlib, json, os, re, sys

LEGACY = ("melouch",)
SIX = os.environ.get("RM_SIXSTEP_OLD") != "1" and os.environ.get("RM_GATEFLOW_OLD") != "1"  # 9. 12. (audit, his word 22:22 + "Ano, 6 kroků podle auditu"):
# G1 packaging line + brief, G2 voice, G3 pilot WITH sound, G4 = his approval of the 720p review copy with sound (the mute 480p
# animatic is the assistant's own check, no approval), G5 = delivery. RM_SIXSTEP_OLD=1 = the 11-step flow (G4 machine, G5 720p, G6 upload)
NEW_FLOW = os.environ.get("RM_GATEFLOW_OLD") != "1"  # 8. 12. (INSTRUKCE Process, Fable process): G3 = A3 pilot, no F2; G4 = machine gate. RM_GATEFLOW_OLD=1 = the old G1-G6 rules  # episodes approved before chain.md / G1 existed

GATES = {
    "G1": ("brief", ["brief.md", "fakta.md"]),
    "G2": ("script + VO", ["script.txt", "voice.*", "timing.json", "chain.md?"]),
    "G3": ("shot package", ["shotlist.md", "keys.json"]),
    "G4": ("animatic", ["story.json"]),
    "G5": ("720p", ["story.json"]),
    "G6": ("upload", []),
}
NEXT_STAGE = {"G1": "S2", "G2": "S3", "G3": "S4", "G4": "S5", "G5": "S6", "G6": "S7"}
if SIX:
    GATES = {"G1": ("packaging + brief", ["brief.md", "fakta.md"]), "G2": ("voice", ["script.txt", "voice.*", "timing.json", "chain.md?"]),
             "G3": ("pilot", ["shotlist.md", "keys.json"]), "G4": ("720p review", ["story.json"]), "G5": ("delivery", [])}
    NEXT_STAGE = {"G1": "S2", "G2": "S3", "G3": "S4", "G4": "S5", "G5": "S6"}
A1GATE = SIX and os.environ.get("RM_CYMETHOD_OLD") != "1" and os.environ.get("RM_A1GATE_OLD") != "1"  # 18 Dec 2026 (DALSI-KROK leftover, his "Vse" 07:38): B-KANAL A1 (topic + package) recorded before G1 = A2; RM_A1GATE_OLD=1 = no A1
if A1GATE:
    GATES = {"A1": ("topic+package", ["brief.md"]), **GATES}; NEXT_STAGE = {"A1": "S1", **NEXT_STAGE}
STAGES = {  # stage: (what to make, skills to load, files to read, gate that ends it)
    "S1": ("brief.md (header: Format, Hero, Aliases, Cases, Marker, Signature) + fakta.md -> G1 mission card (150 words, Czech)",
           ".claude/skills/cy-script/SKILL.md sections 1-3 (read the file); fakta-moda-za-oponou for clothes/goods",
           "notes.md, comradeyou/gates.json script.<format>, briefs of the two previous episodes", "G1"),
    "S2": ("chain.md -> script.txt -> `lint-script` 0 errors -> Kokoro VO + align -> `lint-script` again -> G2 (F1 only on his request)",
           ".claude/skills/cy-script/SKILL.md sections 4-11 (read the file)",
           "brief.md, fakta.md, notes.md (MID format: comradeyou/scenaristika/NARRATIVE-MODE.md)", "G2"),
    "S3": ("shotlist.md (format: .claude/skills/cy-direct/SKILL.md, a recipe on every row) + keys.json (<= 12 key shots) -> `lint-shots` -> `stills --keys --rulers` -> `animatic --keys` (pilot <= gates.json pilot.max_s = 45 s, out/pilot.mp4) -> look at every tile -> G3 = A3"
           if NEW_FLOW else "shotlist.md (format: .claude/skills/cy-direct/SKILL.md) + keys.json -> `lint-shots`, `stills --keys --rulers`",
           ".claude/skills/cy-direct/SKILL.md (read the file)", "script.txt + `sentences`, timing.json, notes.md, STAV-ENGINE.md", "G3"),
    "S4": ("story.json from the approved shot list (recipes, every shot \"sl\") -> plan (SCALE lines fixed or accepted) -> stills --rulers -> animatic -> `report` 0 errors -> critique -> F3 -> G4"
           + (" (machine gate: `approve <P> G4` with no quote checks report, jumps and F3)" if NEW_FLOW else ""),
           ".claude/skills/cy-direct/SKILL.md sections 6-8 (read the file)",
           "shotlist.md, notes.md, STAV-ENGINE.md, references/story-format.md", "G4"),
    "S5": ("audio -> listen -> render --res 720 -> `report --video out/<720 file>` (mix numbers) -> G5; one fix round via --shots",
           ".claude/skills/cy-direct/SKILL.md sections 9-10", "notes.md, animatic-check.md", "G5"),
    "S6": ("render 1080 + final + check + delivery files -> `report --delivery` 0 errors -> G6",
           ".claude/skills/cy-direct/SKILL.md section 11", "comradeyou/INSTRUKCE.md Process step 11 + Safety", "G6"),
    "S7": ("delivered; he uploads", "-", "-", None),
}
if SIX:
    STAGES = {
        "S1": ("brief.md (header: Format, Hero, Aliases, Cases, Marker, Signature, Title, Thumbnail - the last two his) + fakta.md -> G1 card (Czech, <= 5 lines)",
               ".claude/skills/cy-script/SKILL.md sections 1-3 (read the file)", "notes.md, comradeyou/gates.json script.<format>, briefs of the two previous episodes", "G1"),
        "S2": ("chain.md -> script.txt (hook in danger within 15 s) -> `lint-script` 0 errors -> fresh-agent logic check (F1 only on his request) -> Kokoro VO by beats (scripts/vo_kokoro.py) + align -> `lint-script` -> G2",
               ".claude/skills/cy-script/SKILL.md sections 4-11 (read the file)", "brief.md, fakta.md, notes.md (MID: comradeyou/scenaristika/NARRATIVE-MODE.md)", "G2"),
        "S3": ("shotlist.md with color script, music cues and key SFX (a recipe on every row) + keys.json (hook + climax) -> `lint-shots` -> `stills --keys --rulers` -> `audio` on the pilot + `animatic --keys --mix` (<= 45 s, with sound) -> G3",
               ".claude/skills/cy-direct/SKILL.md (read the file)", "script.txt + `sentences`, timing.json, notes.md, STAV-ENGINE.md", "G3"),
        "S4": ("story.json -> plan -> animatic (480p, your own check) -> `report` 0 errors (staging checks) + jumps 0 -> (F3 only on his request) -> audio -> render --res 720 -> `report --video out/<720 file>` -> G4 (his words on the 720p copy); one fix round via --shots",
               ".claude/skills/cy-direct/SKILL.md sections 6-10 (read the file)", "shotlist.md, notes.md, STAV-ENGINE.md", "G4"),
        "S5": ("render 1080 + final + check + delivery files -> `report --delivery` 0 errors -> G5",
               ".claude/skills/cy-direct/SKILL.md section 11", "comradeyou/INSTRUKCE.md Process step 6 + Safety", "G5"),
        "S6": ("delivered; he uploads", "-", "-", None),
    }
if SIX and os.environ.get("RM_CYMETHOD_OLD") != "1":  # 17 Dec 2026 (his "tak jo" 17:44): B-KANAL / A-OBRAZ method; same gates, new texts. A2 = G1, A3 = G2, A4 = G3, A5 = G4 + G5 (one quote). RM_CYMETHOD_OLD=1 = the v27 texts
    STAGES = {
        "S1": ("temata.md row + brief.md (header: Format, Protagonist, Aliases, Title, Thumbnail; the five comparables) = A1; then fakta.md + chain.md -> G1 = A2 (chain in ten Czech lines)",
               "comradeyou/B-KANAL.md sections 2-6", "notes.md, comradeyou/temata.md, comradeyou/gates.json script.mid", "G1"),
        "S2": ("script.txt + obraz.md -> `lint-script` 0 errors -> fresh-agent fact and logic check -> names reel -> Kokoro VO (scripts/vo_kokoro.py) + align -> `lint-script` -> G2 = A3",
               "comradeyou/B-KANAL.md section 7", "brief.md, fakta.md, chain.md, notes.md", "G2"),
        "S3": ("shotlist.md header, places, cast, cold-open rows (a recipe on every row) + keys.json -> `lint-shots` -> stills -> thumbnail still -> pilot with sound -> G3 = A4",
               "comradeyou/A-OBRAZ.md sections 1-4, cy-grammar", "obraz.md, `sentences`, timing.json, notes.md, references/OVLADANI.md, STAV-ENGINE.md", "G3"),
        "S4": ("one act per window (A-OBRAZ section 5) -> plan, report 0 errors, jumps 0 -> OpenFilm render (B-KANAL section 8) -> frame walk -> G4 with his A5 words",
               "comradeyou/A-OBRAZ.md sections 5-7, comradeyou/B-KANAL.md section 8", "shotlist.md, notes.md, references/openfilm.md", "G4"),
        "S5": ("upload.md, credits, Safety on frames -> G5 with the same A5 words", "comradeyou/B-KANAL.md sections 8-9", "notes.md, credits.md", "G5"),
        "S6": ("delivered; he uploads", "-", "-", None),
    }
NEEDS = {  # command -> gate (None = free)
    "sentences": None, "join": None, "align": None, "audio": None, "listen": None, "status": None, "approve": None,
    "lint-shots": None, "lint-script": None, "srt": None, "breath": "G1", "report": None,
    "keys": "G2",
    "plan": "G3", "build": "G2" if os.environ.get("RM_BUILDG3_OLD") != "1" else "G3", "stills": "G3",  # 12. 12. (Fable grammar task 8): build in window 4, before the pilot
    "animatic": "G3", "jumps": "G3", "ingest": "G2",
    "render720": "G4",
    "render": "G5", "final": "G5", "all": "G5", "check": "G5",
}
if SIX: NEEDS.update(render720="G3", render="G4", final="G4", all="G4", check="G4")
VOICE_CMDS = ("audio", "listen", "animatic", "render", "final", "all")  # 9. 12. (audit #2): these mix or show the voice


def is_episode(P):
    P = os.path.abspath(P)
    return (os.path.exists(os.path.join(P, "stav.json")) or os.path.basename(os.path.dirname(P)) == "episodes"
            or any(os.path.exists(os.path.join(P, f)) for f in ("brief.md", "script.txt", "shotlist.md")))


def load(P):
    p = os.path.join(P, "stav.json")
    if os.path.exists(p): return json.load(open(p, encoding="utf-8"))
    return {"slug": os.path.basename(os.path.abspath(P)), "stage": "S1", "approvals": [], "waivers": [], "overrides": []}


def save(P, st):
    json.dump(st, open(os.path.join(P, "stav.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def _files(P, gate):
    out = []
    for pat in GATES[gate][1]:
        opt = pat.endswith("?"); pat = pat.rstrip("?")
        hits = sorted(glob.glob(os.path.join(P, pat)))
        if not hits and not opt: out.append((pat, None))
        out += [(os.path.basename(h), h) for h in hits]
    return out


def sha(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()[:12]


def approval(st, gate):
    a = [x for x in st.get("approvals", []) if x["gate"] == gate]
    return a[-1] if a else None


def changed(P, st, gate):
    """Files of an approved gate that changed (or vanished) since the approval."""
    a = approval(st, gate)
    if not a: return None
    out = []
    for name, s in (a.get("sha") or {}).items():
        p = os.path.join(P, name)
        if "#ch" in name:
            if _chapter_sha(P, name) != s: out.append(f"{name} changed")
            continue
        if not os.path.exists(p): out.append(f"{name} missing")
        elif sha(p) != s: out.append(f"{name} changed")
    return out


def fmt(P):
    """short / mid / long from brief.md 'Format:' or stav.json."""
    from .scriptlint import _hdr
    f = _hdr(os.path.join(P, "brief.md")).get("format", "") or load(P).get("format", "")
    return (str(f).lower().split() or [""])[0]


def _chapter_sha(P, name):
    """sha of a LONG chapter: 'shotlist.md#ch2' = its shot-list rows, 'story.json#ch2' = the story shots on those rows."""
    from .shotlint import chapter_rows
    base, ch = name.split("#ch"); rows, rng = chapter_rows(P, ch)
    if rows is None: return None
    if base == "shotlist.md":  # 14. 12. (audit A4): every cell, the recipe included; RM_CHSHA_OLD=1 = the nine columns as before
        cols_ = ("ID", "sents", "world", "set", "framing", "changes", "act", "scale", "plate") if os.environ.get("RM_CHSHA_OLD") == "1" else None
        blob = "\n".join("|".join(str(r.get(c, "")) for c in (cols_ or sorted(r))) for r in rows)
    else:
        try: story = json.load(open(os.path.join(P, "story.json"), encoding="utf-8"))
        except Exception: return None
        ids = {r["ID"] for r in rows}
        blob = json.dumps([s for s in story.get("shots", []) if str((s.get("sl") if not isinstance(s.get("sl"), list) else s["sl"][0])) in ids], sort_keys=True)
    return hashlib.sha1((f"{rng}" + blob).encode()).hexdigest()[:12]


def chapters_of(P):
    from .shotlint import parse, chapters
    return sorted(chapters(parse(os.path.join(P, "shotlist.md"))[0]))


def approve_chapter(P, gate, quote, waive=None):
    """LONG: G3.N (chapter N shot package) / G4.N (chapter N animatic)."""
    g, n = gate.split("."); st = load(P)
    if fmt(P) != "long": sys.exit(f"{gate}: per-chapter gates are for LONG episodes only")
    if not approval(st, "G2"): sys.exit(f"{gate}: G2 is not approved yet")
    if int(n) not in chapters_of(P): sys.exit(f"{gate}: no header line 'Chapter {n}: <first>-<last>' in shotlist.md")
    if g == "G4" and not approval(st, f"G3.{n}"): sys.exit(f"{gate}: G3.{n} is not approved yet")
    wv = (waive or "").lower()
    if g == "G3":
        from .shotlint import lint_file
        errs = [m for lv, m in lint_file(P, int(n))[0] if lv == "ERROR"]
        if errs and not wv.startswith("lint:"): sys.exit(f"{gate}: lint-shots --chapter {n} has errors:\n  " + "\n  ".join(errs))
        name = f"shotlist.md#ch{n}"
    else:
        from .report import errors
        e = errors(P, "animatic-check.md")
        if e is None and not wv.startswith("lint:"): sys.exit(f"{gate}: run `report` on the chapter's animatic first")
        if e and not wv.startswith("lint:"): sys.exit(f"{gate}: animatic-check.md has errors:\n  " + "\n  ".join(e))
        name = f"story.json#ch{n}"
    st.setdefault("approvals", []).append(dict(gate=gate, sha={name: _chapter_sha(P, name)}, quote=quote, date=datetime.datetime.now().strftime("%Y-%m-%d %H:%M")))
    if waive: st.setdefault("waivers", []).append(f"{gate}: {waive}")
    save(P, st); print(f"{gate} approved (chapter {n})"); status(P)


def approve(P, gate, quote, waive=None):
    if re.fullmatch(r"G[34]\.\d+", gate or ""):
        if not quote: sys.exit("approve needs --quote \"<the user's own words>\"")
        return approve_chapter(P, gate, quote, waive)
    if gate not in GATES: sys.exit(f"unknown gate {gate} ({', '.join(GATES)}, or G3.N / G4.N for a LONG chapter)")
    machine = NEW_FLOW and not SIX and gate == "G4" and not quote
    if not quote and not machine: sys.exit("approve needs --quote \"<the user's own words>\"")
    st = load(P); order = list(GATES); i = order.index(gate); wv = (waive or "").lower()
    Wv = lambda k: wv.startswith(k + ":")
    if waive and not (re.match(r"(files|chain|lint|fcheck|gcheck):", wv) or re.search(r"\bs\d\d\b", wv)):
        sys.exit("--waive must name what it waives: files: / chain: / lint: / fcheck: / gcheck: / a lint ID such as S02, then his reason")
    if i and not approval(st, order[i - 1]) and not (order[i - 1] == "G1" and st.get("slug") in LEGACY) and not (order[i - 1] == "A1" and approval(st, "G1")): sys.exit(f"{gate}: {order[i - 1]} is not approved yet")
    for g in order[:i]:
        ch = [] if g == "G4" else [c for c in (changed(P, st, g) or []) if not (g == "G1" and c.startswith("fakta.md"))]
        if ch: sys.exit(f"{gate}: {g} files changed since his approval ({', '.join(ch)}): approve {g} again first")
    fs = _files(P, gate); miss = [n for n, p in fs if p is None]
    if gate == "G2" and os.environ.get("RM_VOICELOCK_OLD") != "1":
        from .vostamp import voice_files
        if len(voice_files(P)) > 1: sys.exit(f"G2: {len(voice_files(P))} voice files ({', '.join(voice_files(P))}) - exactly one may be locked; move the old one out")
    if miss and not Wv("files"): sys.exit(f"{gate}: missing {', '.join(miss)}")
    if SIX and gate in ("G1", "A1") and not Wv("files"):  # 18. 12.: A1 too (the package is A1); 9. 12. (audit, his "Ano, do briefu jako vstup"): the script must know the promise
        from .scriptlint import _hdr
        h = _hdr(os.path.join(P, "brief.md")); miss_p = [k for k in ("title", "thumbnail") if not h.get(k)]
        if miss_p: sys.exit(f"G1: brief.md header needs {' and '.join(k.capitalize() + ':' for k in miss_p)} (his working title and the one image of the thumbnail)")
    has_chain = os.path.exists(os.path.join(P, "chain.md"))
    if gate == "G2" and not has_chain and not (Wv("chain") and st.get("slug") in LEGACY): sys.exit("G2: chain.md missing (cy-script section 4)")
    if gate == "G2" and has_chain:
        from .scriptlint import lint as _sl
        res, M, _ = _sl(P); okid = {x.upper() for x in re.findall(r"\bs\d\d\b", wv)}
        if "(est)" in str(M.get("duration")): sys.exit("G2: timing.json does not match script.txt: record and align again")
        errs = [f"{k} {m}" for lv, k, m in res if lv == "ERROR" and k not in okid]
        if errs: sys.exit("G2: lint-script has errors:\n  " + "\n  ".join(errs))
    if gate == "G3":
        from .shotlint import lint_file
        errs = [m for lv, m in lint_file(P)[0] if lv == "ERROR"]
        if errs and not Wv("lint"): sys.exit("G3: lint-shots has errors:\n  " + "\n  ".join(errs))
        from .gcheck import ok as _gok  # 12. 12. (Fable grammar task 7): the pilot's keys pass gcheck B1-B10
        gok_, gwhy_ = _gok(P, True)
        if not gok_ and not Wv("gcheck"): sys.exit("G3: " + gwhy_)
        pv, kj = os.path.join(P, "out", "pilot.mp4"), os.path.join(P, "keys.json")
        if NEW_FLOW and not Wv("files") and (not os.path.exists(pv) or (os.path.exists(kj) and os.path.getmtime(kj) > os.path.getmtime(pv))):
            sys.exit("G3 (A3): no pilot clip newer than keys.json - run `python3 -m engine animatic " + P + " --keys` and show him out/pilot.mp4")
        if SIX and not Wv("files"):
            try: mixed = json.load(open(os.path.join(P, "out", "pilot.json"), encoding="utf-8")).get("mix")
            except Exception: mixed = False
            if not mixed: sys.exit("G3 (A3): the pilot has no sound - `animatic " + P + " --keys --mix` (music, ambience, SFX), then show him the stamped pilot")
    if gate in ("G3", "G4") and fmt(P) == "long":
        chs = chapters_of(P); miss_ = [n for n in chs if not approval(st, f"{gate}.{n}") or changed(P, st, f"{gate}.{n}")]
        if not chs: sys.exit(f"{gate}: a LONG shot list needs 'Chapter N: a-b' header lines")
        if miss_: sys.exit(f"{gate}: LONG chapters not approved (or changed since): {', '.join(f'{gate}.{n}' for n in miss_)}")
    if gate in ("G4", "G5", "G6"):
        from .report import errors
        dlv = gate == ("G5" if SIX else "G6"); mixg = gate == ("G4" if SIX else "G5")
        nm = "delivery-check.md" if dlv else "animatic-check.md"; e = errors(P, nm)
        if e is None and not Wv("lint"): sys.exit(f"{gate}: no {nm} - run `python3 -m engine report {P}{' --delivery' if dlv else ''}`")
        if SIX and gate == "G4":
            from .selftest import jumps_cmd
            nj = len(jumps_cmd(P, verbose=False) or [])
            if nj and not Wv("lint"): sys.exit(f"G4: `jumps` finds {nj} jump(s) - fix them first")
        if mixg and e is not None and "integrated loudness" not in open(os.path.join(P, nm), encoding="utf-8").read() and not Wv("lint"):
            sys.exit(f"{gate}: {nm} has no mix numbers - run `report --video out/<720 file>` after `audio` + `render --res 720`")
        if e and not Wv("lint"): sys.exit(f"{gate}: {nm} has errors:\n  " + "\n  ".join(e))
    if machine:
        rp, sp = os.path.join(P, "animatic-check.md"), os.path.join(P, "story.json")
        if os.path.exists(rp) and os.path.exists(sp) and os.path.getmtime(sp) > os.path.getmtime(rp): sys.exit("G4: story.json is newer than animatic-check.md - run `report` again")
        from .selftest import jumps_cmd
        nj = len(jumps_cmd(P, verbose=False) or [])
        if nj: sys.exit(f"G4: `jumps` finds {nj} jump(s) - fix them (run `python3 -m engine jumps {P}` for the list)")
    fc = {"G2": "F1", "G3": "F2", "G4": "F3"}.get(gate)
    if NEW_FLOW and gate == "G3": fc = None  # A3 judges the pilot; no F2 check
    FC_OLD = os.environ.get("RM_FCHECK_OLD") == "1"  # 13 Dec 2026, his word 21:26: Fable only on request, never a gate condition
    if fc and not FC_OLD:
        _c = next((c for c in (os.path.join(P, "checks", f"{fc}{x}.md") for x in ("-recheck", "")) if os.path.exists(c)), None)
        if _c: print(f"{gate}: {fc} exists ({os.path.basename(_c)}) - informational only (RM_FCHECK_OLD=1 makes it a gate)")
        fc = None
    if fc and not Wv("fcheck") and not (gate == "G2" and not has_chain):
        cand = [os.path.join(P, "checks", f"{fc}{x}.md") for x in ("-recheck", "")]; last = next((c for c in cand if os.path.exists(c)), None)
        if not last: sys.exit(f"{gate}: no {fc} check - run scripts/fable_check.py {st.get('slug')} {fc} (or --waive \"fcheck: <his reason>\")")
        body = open(last, encoding="utf-8").read()
        if "VERDICT: STOP" in body: sys.exit(f"{gate}: {fc} says STOP - fix it and use the one re-check")
        if "VERDICT: FIX" in body and not body.split("## Answers (assistant)")[-1].strip(): sys.exit(f"{gate}: answer every {fc} defect in {os.path.basename(last)} first")
    prev = (st.get("approvals") or [{}])[-1].get("date", "")
    ov = [o for o in st.get("overrides", []) if o[:16] > prev]
    if ov: print("OVERRIDES since the last approval (tell the user):\n  " + "\n  ".join(ov))
    if machine:
        fv = next((open(c, encoding="utf-8").read() for c in (os.path.join(P, "checks", f"F3{x}.md") for x in ("-recheck", "")) if os.path.exists(c)), "")
        quote = "machine: report 0 errors, jumps 0, F3 " + ("FIX answered" if "VERDICT: FIX" in fv else "OK" if fv else "waived")
    st.setdefault("approvals", []).append(dict(gate=gate, sha={n: sha(p) for n, p in fs if p}, quote=quote,
                                               date=datetime.datetime.now().strftime("%Y-%m-%d %H:%M")))
    if waive: st.setdefault("waivers", []).append(f"{gate}: {waive}")
    if gate == "G3" and NEW_FLOW and os.environ.get("RM_PIN_OLD") != "1":  # 9. 12. (Fable §6 item 4): pin the engine at A3
        st["pin"] = pin_now(); print(f"engine pinned: {st['pin']['engine']} (commit {st['pin']['commit']}), flags {st['pin']['flags'] or 'none'}")
    st["stage"] = NEXT_STAGE[gate]; save(P, st); print(f"{gate} approved -> stage {st['stage']}")
    if gate == "G2":
        from .vostamp import clean_after_g2; clean_after_g2(P)
    status(P)


def long_partial(P, st=None):
    """LONG before the whole G3: the approved, unchanged chapters (G3.N) whose rows story.json may use."""
    st = st or load(P)
    if approval(st, "G3") or fmt(P) != "long": return []
    return [n for n in chapters_of(P) if approval(st, f"G3.{n}") and not changed(P, st, f"G3.{n}")]


def ok_for(P, need):
    """(True, '') or (False, reason)."""
    st = load(P)
    if need == "G3" and long_partial(P, st) and approval(st, "G2") and not changed(P, st, "G2"): return True, ""
    order = list(GATES)
    for g in order[:order.index(need) + 1]:
        if g == "A1" and approval(st, "G1"): continue  # 18. 12.: episodes approved at G1 before A1 existed
        if g == "G1" and approval(st, "G2"): continue  # G1 may have been waived for an episode started before the pipeline
        if not approval(st, g): return False, f"{g} ({GATES[g][0]}) is not approved"
    ch = changed(P, st, need) if (need != "G4" or SIX) else []  # story.json evolves in the 720p fix round; 1080 (G5) must match its approval
    if need == "G4" and not SIX: ch = [c for c in (changed(P, st, "G3") or [])]
    if ch: return False, f"{need} files changed since the approval ({', '.join(ch)}): get the user's approval again (`approve {need}`)"
    if order.index(need) >= order.index("G3"):
        ch2 = changed(P, st, "G2")
        if ch2: return False, f"locked VO changed since G2 ({', '.join(ch2)})"
    return True, ""


def pin_now():
    import subprocess
    try: cm = subprocess.run(["git", "-C", os.path.dirname(ENGINE_DIR), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    except Exception: cm = "?"
    return dict(engine=engine_hash(), commit=cm, flags=sorted(k + "=" + v for k, v in os.environ.items() if k.startswith("RM_") and k.endswith("_OLD") and k != "RM_GATE_OLD"),
                date=datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))


def pin_ok(P):
    """render after A3: same drawing engine and the same RM_*_OLD flags as pinned (RM_PIN_OLD=1 = no pin check)."""
    pin = load(P).get("pin")
    if not pin or os.environ.get("RM_PIN_OLD") == "1": return True, ""
    now = pin_now()
    if now["engine"] != pin["engine"]: return False, f"the drawing engine changed since A3 (pinned {pin['engine']} at commit {pin['commit']}, now {now['engine']}): the picture may differ from what he approved - ask him, then approve G3 again"
    if now["flags"] != pin["flags"]: return False, f"RM_*_OLD flags differ from the A3 pin ({pin['flags'] or 'none'} vs {now['flags'] or 'none'})"
    return True, ""


def guard(cmd, P):
    """Called by __main__ before a command on a project folder. Exits on refusal."""
    if not is_episode(P): return
    key = cmd
    if cmd == "render" or (cmd == "final" and os.environ.get("RM_FINAL720_OLD") != "1"):  # 10. 12. (his "1"): `final --res 720` = the review copy for A4 (cy-direct §10), gated like render 720
        res = sys.argv[sys.argv.index("--res") + 1] if "--res" in sys.argv[:-1] else os.environ.get("RM_RES")
        key = "render720" if str(res) == "720" else cmd
    if cmd in ("stills", "animatic") and "--keys" in sys.argv: key = "keys"
    if cmd == "build" and "--keys" in sys.argv and os.environ.get("RM_BUILDKEEP_OLD") != "1": key = "keys"  # 12. 12. (task 3): the pilot's keys.json is built after G2
    need = NEEDS.get(key, "G5")
    if cmd in VOICE_CMDS:  # 9. 12. (audit #2): the locked voice only, never a second voice.* lying beside it
        from .vostamp import check as _vchk
        vok, vwhy = _vchk(P)
        if not vok: return _refuse(cmd, P, "voice lock: " + vwhy)
    if need is None: return
    ok, why = ok_for(P, need)
    if SIX and key == "render720" and ok:
        ok, why = review_ready(P)
    if cmd in ("plan", "stills", "animatic") and key != "keys" and ok:
        ok, why = story_ids_ok(P)
    if key == "keys" and ok:
        try: n = len(json.load(open(os.path.join(P, "keys.json"), encoding="utf-8")).get("shots", []))
        except Exception: n = 0
        if n > 12: ok, why = False, f"keys.json has {n} shots (max 12 before G3)"
    if ok and cmd in ("stills", "animatic") and not (cmd == "build"):  # 12. 12. (Fable grammar task 7): gcheck B1-B10 without ERROR
        from .gcheck import ok as _gok
        ok, why = _gok(P, key == "keys")
    if key in ("render720", "render", "final", "all") and ok:
        ok, why = pin_ok(P)
    if key == "render720" and ok:
        ok, why = selftest_fresh()
    if key in ("animatic", "render720") and ok:
        ok, why = scale_ok(P)
    if ok: return
    _refuse(cmd, P, why)


def _refuse(cmd, P, why):
    if os.environ.get("RM_GATE_OLD") == "1":
        st = load(P); st.setdefault("overrides", []).append(f"{datetime.datetime.now():%Y-%m-%d %H:%M} {cmd}: {why}"); save(P, st)
        os.environ["RM_DRAFT"] = "1"  # 9. 12. (audit #2): every file this run makes is stamped UNAPPROVED DRAFT (engine/vostamp.py)
        print(f"GATE OVERRIDE (logged in stav.json, output marked DRAFT): {why}"); return
    print(f"REFUSED: `{cmd}` on {os.path.basename(P)} - {why}.")
    st = load(P); print(f"Stage {st.get('stage')}: {STAGES.get(st.get('stage'), ('?',))[0]}")
    print("Run `python3 -m engine status " + P + "` for the next allowed action."); sys.exit(3)


def review_ready(P):
    """six-step flow: the 720p review copy only after the assistant's own 480p check - report fresh with 0 errors."""
    from .report import errors
    rp, sp = os.path.join(P, "animatic-check.md"), os.path.join(P, "story.json")
    e = errors(P, "animatic-check.md")
    if e is None: return False, "no animatic-check.md: run `animatic` and `report` first (your own 480p check)"
    if os.path.exists(sp) and os.path.getmtime(sp) > os.path.getmtime(rp): return False, "story.json is newer than animatic-check.md: run `animatic` and `report` again"
    if e: return False, f"animatic-check.md has {len(e)} error(s), first: {e[0]}"
    return True, ""


def story_ids_ok(P):
    """Every story.json shot carries an approved shot-list ID ("sl")."""
    sp = os.path.join(P, "story.json")
    if not os.path.exists(sp): return True, ""
    from .shotlint import parse, chapter_rows
    rows = parse(os.path.join(P, "shotlist.md"))[1]
    part = long_partial(P)
    if part: rows = [r for n in part for r in chapter_rows(P, n)[0]]  # LONG: only rows of approved chapters
    ids = {r["ID"] for r in rows}
    story = json.load(open(sp, encoding="utf-8")); bad = []
    for i, s in enumerate(story.get("shots", [])):
        v = s.get("sl")
        vs = v if isinstance(v, list) else [v]
        if not v or any(str(x) not in ids for x in vs): bad.append(i)
    from collections import Counter
    rowset = {r["ID"]: r["set"].strip() for r in rows}
    used = Counter(str(x) for s in story.get("shots", []) for x in (s.get("sl") if isinstance(s.get("sl"), list) else [s.get("sl")]) if x)
    over = [k for k, n in used.items() if n > 2]; unused = sorted(ids - set(used))
    wrong = [s.get("sl") for s in story.get("shots", []) if not isinstance(s.get("sl"), list) and s.get("set") and rowset.get(str(s.get("sl")), "-") not in ("", "-", "—", s.get("set"))]
    if not bad and (over or unused or wrong):
        return False, f"story.json against the shot list: IDs used more than twice {over[:8]}, rows with no shot {unused[:8]}, other set than approved {wrong[:8]}"
    if bad: return False, f"story.json shots without an approved shot-list ID (\"sl\"): {bad[:12]}{'...' if len(bad) > 12 else ''}"
    return True, ""


def scale_ok(P):
    """plan's SCALE lines (work/scale.json) must be fixed or accepted with a reason in stav.json "scale_accepted": ["<line> | <reason>"]."""
    sj = os.path.join(P, "work", "scale.json"); sp = os.path.join(P, "story.json")
    if not os.path.exists(sj) or (os.path.exists(sp) and os.path.getmtime(sp) > os.path.getmtime(sj)): return False, "run `plan` first (story.json is newer than its SCALE check)"
    acc = {x.split(" | ")[0] for x in load(P).get("scale_accepted", [])}
    op = [l for l in json.load(open(sj, encoding="utf-8")).get("lines", []) if l not in acc]
    if op: return False, f"{len(op)} SCALE line(s) neither fixed nor accepted (stav.json \"scale_accepted\": [\"<line> | <reason>\"]): {op[0]}"
    return True, ""


ENGINE_DIR = os.path.dirname(os.path.abspath(__file__))
SELFTEST_OK = os.path.join(os.path.dirname(ENGINE_DIR), "selftest-ok.json")  # 11. 12.: engine state lives in the root


def engine_hash():
    h = hashlib.sha1()
    for p in sorted(glob.glob(os.path.join(ENGINE_DIR, "**", "*.py"), recursive=True)):
        if os.path.basename(p) in ("gate.py", "shotlint.py", "scale.py", "scriptlint.py", "report.py", "recipes.py", "pilot.py", "__main__.py", "vostamp.py", "stagecheck.py"): continue  # tooling and CLI, not drawing
        h.update(open(p, "rb").read())
    return h.hexdigest()[:12]


BASELINE = os.path.join(os.path.dirname(ENGINE_DIR), "selftest-baseline.json")


def record_selftest(scenes, report=None):
    """After every selftest run: which scenes ran and which failed (from report.json), for the current engine hash."""
    failed = None
    try:
        d = json.load(open(report)); failed = sorted({x["name"] for x in d.get("scenes", []) if x.get("jumps") or x.get("errors")
                                                     or any(q.get("over") for q in x.get("switches", []))})
    except Exception: pass
    off_ = set(_official())
    if os.environ.get("RM_SELFTESTREC_OLD") == "1" or "all" in scenes or not off_ or off_ <= set(scenes):
        json.dump(dict(engine=engine_hash(), scenes=sorted(scenes), failed=failed, date=datetime.datetime.now().strftime("%Y-%m-%d %H:%M")),
                  open(SELFTEST_OK, "w"), indent=1)
    else:  # 11. 12.: a run of other scenes (mocap, repro) no longer overwrites the record of the official list (RM_SELFTESTREC_OLD=1 = it does)
        print("selftest: not the official list (selftest-baseline.json), selftest-ok.json left as it was")
    new = sorted(set(failed or []) - set(_known()))
    if new: print("SELFTEST: NEW failures against selftest-baseline.json:", ", ".join(new))
    return new


def _official():
    try: return json.load(open(BASELINE)).get("scenes", [])
    except Exception: return []


def _known():
    try: return json.load(open(BASELINE)).get("known_fails", [])
    except Exception: return []


def selftest_fresh():
    try: d = json.load(open(SELFTEST_OK))
    except Exception: return False, "no selftest recorded for this engine (selftest-ok.json)"
    if not _official(): return False, "selftest-baseline.json missing or empty"
    if d.get("failed") is None: return False, "the last selftest left no readable report"
    if d.get("engine") != engine_hash(): return False, f"engine changed since the last selftest ({d.get('date')}): run the selftest"
    need = set(_official()) - set(d.get("scenes", []))
    if d.get("scenes") != ["all"] and need: return False, f"the last selftest missed {len(need)} official scene(s) (selftest-baseline.json): run the official list"
    new = sorted((set(d.get("failed", [])) & set(_official() or d.get("failed", []))) - set(_known()))
    if new: return False, f"selftest failures not in the baseline: {', '.join(new)}"
    return True, ""


CAPS = {"comradeyou/INSTRUKCE.md": 3300, "comradeyou/CLAUDE.md": 350, "comradeyou/POSTUP.md": (1000 if os.environ.get("RM_POSTUPCAP_OLD") == "1" else 1050),  # 14. 12. 2026 (his 18:41 "zvedni limit na 1050")
        "CLAUDE.md": 100, ".claude/skills/cy-script/SKILL.md": 2000,
        ".claude/skills/cy-direct/SKILL.md": 2000, "comradeyou/DALSI-KROK.md": 300, "comradeyou/lekce/LEKCE.md": (400 if os.environ.get("RM_LEKCECAP_OLD") == "1" else 1500),  # 18. 12. (his "Zvednout limit" 07:38)
        ".claude/skills/cy-grammar/SKILL.md": 1150}  # 9. 12. (Fable §3): word caps; 11. 12.: channel CLAUDE.md, router, LEKCE; 12. 12.: cy-grammar (his "aby se nerozrůstal")
if os.environ.get("RM_CYMETHOD_OLD") != "1":  # 17 Dec 2026: B-KANAL §10 caps; the deleted v27 files leave the list
    for _k in ("comradeyou/INSTRUKCE.md", "comradeyou/POSTUP.md", ".claude/skills/cy-script/SKILL.md", ".claude/skills/cy-direct/SKILL.md"): CAPS.pop(_k, None)
    CAPS.update({"comradeyou/A-OBRAZ.md": 1200, "comradeyou/B-KANAL.md": 2000})


def caps_line():
    root = os.path.dirname(ENGINE_DIR); out = []
    for f, cap in CAPS.items():
        try:  # 11. 12.: words by the one rule (scripts/count.py = scriptlint WORD); RM_CAPSPLIT_OLD=1 = whitespace split
            t = open(os.path.join(root, f), encoding="utf-8").read()
            if os.environ.get("RM_CAPSPLIT_OLD") == "1": n = len(t.split())
            else: from .scriptlint import WORD as _W; n = len(_W.findall(t))
        except Exception: continue
        out.append(f"{os.path.basename(os.path.dirname(f)) if f.endswith('SKILL.md') else f} {n}/{cap}" + (" OVER" if n > cap else ""))
    sk = os.path.join(root, ".claude", "skills")
    for d in sorted(os.listdir(sk)) if os.path.isdir(sk) else []:
        t = open(os.path.join(sk, d, "SKILL.md"), encoding="utf-8").read() if os.path.exists(os.path.join(sk, d, "SKILL.md")) else ""
        part = t.split("Rules from corrections")[-1] if "Rules from corrections" in t else ""
        n = sum(1 for l in part.splitlines() if l.startswith("- "))
        if n > 5: out.append(f"{d} corrections {n}/5 OVER")
    return "WORDS: " + ", ".join(out)


def status(P):
    print(caps_line())
    st = load(P); stage = st.get("stage", "S1"); what, skills, read, gate = STAGES.get(stage, ("?", "?", "?", None))
    print(f"EPISODE {st.get('slug')}  stage {stage}")
    for g in GATES:
        a = approval(st, g)
        if a:
            ch = changed(P, st, g)
            print(f"  {g} {GATES[g][0]:13s} approved {a['date']}  \"{a['quote'][:70]}\"" + (f"  !! {', '.join(ch)}" if ch else ""))
        else: print(f"  {g} {GATES[g][0]:13s} -")
    for a in st.get("approvals", []):
        if "." in a["gate"]: print(f"  {a['gate']:16s} approved {a['date']}  \"{a['quote'][:60]}\"" + ("  !! changed" if changed(P, st, a["gate"]) else ""))
    for w in st.get("waivers", []): print("  waiver:", w)
    for o in st.get("overrides", [])[-5:]: print("  OVERRIDE:", o)
    print(f"NOW: {what}\nSKILLS: {skills}\nREAD: {read}")
    if A1GATE and stage == "S1" and not approval(st, "A1") and not approval(st, "G1"): gate = "A1"  # 18. 12.: stop at A1 first
    if gate == "G4" and NEW_FLOW and not SIX: print(f"G4 is a machine gate: `python3 -m engine approve {P} G4` (no quote) once report, jumps and F3 are clean")
    elif gate: print(f"STOP at {gate}: show the user, record his words with `python3 -m engine approve {P} {gate} --quote \"...\"`")
    allowed = [c for c, g in NEEDS.items() if g is None or ok_for(P, g)[0]]
    print("ALLOWED:", ", ".join(sorted(set({"render720": "render --res 720", "keys": "stills --keys, animatic --keys"}.get(c, c) for c in allowed))))
    if stage in ("S4", "S5", "S6") and not (SIX and stage == "S6"):
        ok, why = selftest_fresh(); print("SELFTEST:", "fresh" if ok else why)
    n = os.path.join(P, "notes.md")
    if os.path.exists(n):
        op = [l.strip() for l in open(n, encoding="utf-8") if l.strip().startswith("- [ ]")]
        if op: print("OPEN NOTES:\n  " + "\n  ".join(op[:10]))
