"""lint-script: measure comradeyou/episodes/<slug>/script.txt (+ timing.json, brief.md, chain.md, fakta.md) against comradeyou/gates.json
"script" (common + the episode's format). Spec: FABLE-SCENARISTIKA (git history) section 5; craft: .claude/skills/cy-script.

    python3 -m engine lint-script comradeyou/episodes/<slug> [--legacy]

Writes comradeyou/episodes/<slug>/script-check.md. Exit 1 on any ERROR. --legacy skips the chain / facts / signature rules (S19-S27)
for episodes approved before chain.md existed (Melouch). Format, hero, aliases, cases and signature come from the header lines
of brief.md ("Format: SHORT", "Hero: Karel", "Aliases: Horák, Karel Horák", "Cases: ...", "Signature: hook=... | shape=... |
ending=... | you=... | trials=...") or, for older episodes, from stav.json keys format / hero / aliases / cases.
Times come from timing.json when its sentences match the script, else from words / wpm_kokoro (marked "est").
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORD = re.compile(r"[^\W_]+(?:['’\-][^\W_]+)*")  # 8. 12. (Fable review A3): "přestavba", "Škoda" are one word
NUMWORDS = set("zero two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen "
               "nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million billion half quarter third percent "
               "twice dozen".split())
def _isnum(w): return bool(re.search(r"\d", w)) or any(p in NUMWORDS for p in w.lower().split("-"))


INNER_OK = re.compile(r"\binner\s+(courtyard|yard|door|pocket|city|room|wall|lining)\b")
ART_OK = re.compile(r"\b(a|an|the|this|that|every|no)\s+(notice|heart|breath)\b")


def _hedged(t, H):
    for h in H:
        for m in re.finditer(rf"\b{re.escape(h)}\b((?:\s+\S+){{0,3}})", t):
            if h not in ("about", "around", "some") or any(_isnum(w) for w in WORD.findall(m.group(1))): return True
    return False


PRON = re.compile(r"\b(he|his|him|she|her|hers)\b", re.I)
YOU = re.compile(r"\b(you|your|you're|yours)\b", re.I)


def _hdr(path):
    h = {}
    if os.path.exists(path):
        for l in open(path, encoding="utf-8"):
            m = re.match(r"^\**([A-Za-z ]+)\**:\s*(.+)$", l.strip())
            if m: h.setdefault(m.group(1).strip().lower(), m.group(2).strip())
    return h


def _table(path):
    rows, cols = [], None
    if not os.path.exists(path): return rows
    for l in open(path, encoding="utf-8"):
        l = l.strip()
        if not l.startswith("|"): continue
        c = [x.strip() for x in l.strip("|").split("|")]
        if cols is None: cols = [x.lower() for x in c]; continue
        if set("".join(c)) <= set("-: "): continue
        rows.append(dict(zip(cols, c + [""] * (len(cols) - len(c)))))
    return rows


def _split(text):
    try:
        from .timing import sentences as _s
    except Exception:
        _s = lambda t: [x for x in re.split(r"(?<=[.?!])\s+", t.strip()) if x]
    beats = [b for b in re.split(r"\n\s*\n", text.strip()) if b.strip()]
    S = []
    for bi, b in enumerate(beats):
        for s in _s(" ".join(b.split())): S.append(dict(text=s, beat=bi))
    return S, len(beats)


def _rng(v):
    out = []
    for part in re.split(r"[,;]", v or ""):
        m = re.match(r"^\s*L?(\d+)\s*(?:[-–]\s*L?(\d+))?\s*$", part)
        if m: a = int(m.group(1)); b = int(m.group(2) or a); out += list(range(a, b + 1))
    return out


def _prev_briefs(P):
    P = os.path.abspath(P); eps = os.path.dirname(P); out = []
    mine = None
    try:
        a_ = [x for x in json.load(open(os.path.join(P, "stav.json"), encoding="utf-8")).get("approvals", []) if x["gate"] == "G2"]
        mine = a_[-1]["date"] if a_ else None
    except Exception: pass
    roots = [eps]  # 12 Dec 2026: archived episodes count too (<channel>/archiv/, POSTUP window 10); RM_ARCHIVSIG_OLD=1 = episodes/ only
    if os.environ.get("RM_ARCHIVSIG_OLD") != "1" and os.path.basename(eps) == "episodes": roots.append(os.path.join(os.path.dirname(eps), "archiv"))
    for d, q in ((d, os.path.join(r, d)) for r in roots if os.path.isdir(r) for d in sorted(os.listdir(r))):
        if q == P or not os.path.isdir(q): continue
        try:
            st = json.load(open(os.path.join(q, "stav.json"), encoding="utf-8"))
            a = [x for x in st.get("approvals", []) if x["gate"] == "G2"]
            if a and (mine is None or a[-1]["date"] < mine):
                h = _hdr(os.path.join(q, "brief.md"))
                if not h.get("signature") and st.get("signature"): h["signature"] = st["signature"]
                out.append((a[-1]["date"], d, h))
        except Exception: pass
    return [x for x in sorted(out, reverse=True)]


def _sig(s):
    return {k.strip().lower(): v.strip().lower() for k, v in (p.split("=", 1) for p in (s or "").split("|") if "=" in p)}


def lint(P, legacy=False):
    P = os.path.abspath(P); out = []
    E = lambda i, m: out.append(("ERROR", i, m)); W = lambda i, m: out.append(("WARN", i, m)); I = lambda i, m: out.append(("INFO", i, m))
    from .chpaths import channel_file as _chf  # 11. 12.: gates.json of the episode's channel
    G0 = json.load(open(_chf("gates.json", P), encoding="utf-8"))["script"]
    brief = _hdr(os.path.join(P, "brief.md"))
    st = {}
    try: st = json.load(open(os.path.join(P, "stav.json"), encoding="utf-8"))
    except Exception: pass
    fmt = (brief.get("format") or st.get("format") or "").lower().split()[0] if (brief.get("format") or st.get("format")) else ""
    fmts = ("short", "mid", "long") if os.environ.get("RM_FORMATS_OLD") == "1" else tuple(k for k in G0 if k != "common" and not k.startswith("_"))  # 9 Dec: formats = gates.json keys (SIX added); RM_FORMATS_OLD=1 = fixed list
    if fmt not in fmts: E("S00", f"format unknown ('{fmt}'): add 'Format: {'|'.join(x.upper() for x in fmts)}' to brief.md"); fmt = "mid"
    G = dict(G0["common"], **G0[fmt])
    NEWM = os.environ.get("RM_CYMETHOD_OLD") != "1"  # 17 Dec 2026 (his "tak jo" 17:44, B-KANAL): real protagonist, no trials / case cards / signature; RM_CYMETHOD_OLD=1 = the v27 checks
    hero = [x.strip() for x in re.split(r"[,/]", brief.get("hero") or (brief.get("protagonist") if NEWM else None) or st.get("hero") or "") if x.strip()]
    aliases = [x.strip() for x in re.split(r"[,/]", brief.get("aliases") or ", ".join(st.get("aliases", []))) if x.strip()]
    cases = [x.strip() for x in re.split(r"[,/]", brief.get("cases") or ", ".join(st.get("cases", []))) if x.strip()]
    names = [n.lower() for n in hero + aliases]
    names += [t for n in hero for t in n.lower().split() if len(t) > 2 and t not in names]
    if not names: E("S00", "hero unknown: add 'Hero:' (and 'Aliases:') to brief.md")
    sp = os.path.join(P, "script.txt")
    if not os.path.exists(sp): E("S00", "script.txt missing"); return out, {}, []
    S, nbeats = _split(open(sp, encoding="utf-8").read())
    for s in S: s["w"] = WORD.findall(s["text"]); s["n"] = len(s["w"])
    if not legacy:
        try:
            from .timing import sentences as _s1
            for k, ln in enumerate(open(sp, encoding="utf-8"), 1):
                if ln.strip() and len(_s1(ln.strip())) > 1: E("S00", f"script line {k} holds more than one sentence (one sentence per line: chain 'lines' = line numbers)")
        except Exception: pass
    nw = sum(s["n"] for s in S)
    # times
    T = None; est = True
    try:
        T = json.load(open(os.path.join(P, "timing.json"), encoding="utf-8"))
        nz = lambda t: re.sub(r"\W+", "", t.lower())
        if len(T["sentences"]) == len(S) and all(nz(q.get("text", "")) == nz(s["text"]) for q, s in zip(T["sentences"], S)): est = False
    except Exception: T = None
    if est:
        t = 0.0; k = 60.0 / G["wpm_kokoro"]
        for s in S: s["t0"] = t; t += s["n"] * k; s["t1"] = t
        dur = t
    else:
        for s, q in zip(S, T["sentences"]): s["t0"], s["t1"] = q["start"], q["end"]
        dur = float(T.get("duration") or S[-1]["t1"])
    tag = " (est)" if est else ""
    fm = lambda x: f"{int(x // 60)}:{int(x % 60):02d}"
    # layers
    beat_you = {}
    for s in S:
        if s["beat"] not in beat_you: beat_you[s["beat"]] = bool(re.match(r"^\W*(you|your|you['’]re)\b", s["text"], re.I))
    last_beat = -1; hero_on = False
    for s in S:
        if s["beat"] != last_beat: hero_on = False; last_beat = s["beat"]
        low = s["text"].lower()
        if beat_you[s["beat"]]: s["layer"] = "YOU"
        elif any(re.search(rf"\b{re.escape(n)}\b", low) for n in names): s["layer"] = "HERO"; hero_on = "HERO"
        elif any(re.search(rf"\b{re.escape(c.lower())}\b", low) for c in cases): s["layer"] = "CASE"; hero_on = "CASE"
        elif hero_on and PRON.search(s["text"]): s["layer"] = hero_on
        else: s["layer"] = "SPINE"; hero_on = False
    for s in S: s["auto"] = s["layer"]
    chain = _table(os.path.join(P, "chain.md"))
    if NEWM:  # B-KANAL §6 columns: act, who does what (documented), F rows
        for r in chain:
            r.setdefault("trial", r.get("act", "")); r.setdefault("visible act", r.get("who does what (documented)", "")); r.setdefault("facts", r.get("f rows", ""))
    if chain and not legacy:
        for r in chain:
            for i in _rng(r.get("lines")):
                if 0 <= i - 1 < len(S) and r.get("layer"): S[i - 1]["layer"] = r["layer"].upper()
    # S01-S09
    lo, hi = G["words"]
    from .gatesrc import level as _lv  # 8. 12. (Fable §2): severity from gates.json "_src"; RM_GATESRC_OLD=1 = old
    if not lo <= nw <= hi: (E if _lv("script.words", "ERROR" if est else "WARN") == "ERROR" else W)("S01", f"words {nw} (target {lo}-{hi} for {fmt.upper()})")
    lo, hi = G["duration_s"]
    if not est and not lo <= dur <= hi and not any("duration" in w for w in st.get("waivers", [])): E("S02", f"duration {fm(dur)} (target {fm(lo)}-{fm(hi)})")
    avg = nw / max(1, len(S)); lo, hi = G["sentence_words_avg"]
    if not lo <= avg <= hi: (E if _lv("script.sentence_words_avg") == "ERROR" else W)("S03", f"average {avg:.1f} words per sentence (target {lo}-{hi})")
    for i, s in enumerate(S, 1):
        if s["n"] > G["sentence_words_max"]: E("S04", f"L{i} {s['n']} words: \"{s['text'][:60]}...\"")
    punch = sum(1 for s in S if s["n"] <= G["punch_max_words"]) / max(1, len(S))
    if punch < G["punch_share_min"]: W("S05", f"short punch lines {punch:.0%} (min {G['punch_share_min']:.0%})")
    yre = re.compile(G["digits_allowed_regex"])
    for i, s in enumerate(S, 1):
        bad = [c for c in G["forbidden_chars"] if c in s["text"]]
        digs = [w for w in s["w"] if re.search(r"\d", w) and not yre.match(w.strip("'’-"))]
        if bad or digs: E("S06", f"L{i} {'chars ' + ''.join(bad) if bad else ''}{' digits ' + ', '.join(digs) if digs else ''} (numbers in words, years in digits)")
    _sus = G.get("suspect_hero_scope", [])  # RM_SUSPECT_OLD=1 = the suspect words are banned again (one list, as before 12. 12.)
    BANNED_HS = G["banned_hero_scope"] + (_sus if os.environ.get("RM_SUSPECT_OLD") == "1" else [])
    SUSPECT_HS = [] if os.environ.get("RM_SUSPECT_OLD") == "1" else _sus
    for i, s in enumerate(S, 1):
        low = " " + s["text"].lower() + " "
        low_ok = ART_OK.sub(" ", INNER_OK.sub(" ", low))
        for b in BANNED_HS:
            if re.search(rf"\b{re.escape(b)}\b", low_ok):
                if s["layer"] in ("YOU", "HERO"): E("S07", f"L{i} banned '{b}' in a {s['layer']} sentence")
                elif '"' not in s["text"]: W("S07", f"L{i} '{b}' in the spine (allowed only about things, never about the hero)")
        for b in SUSPECT_HS:  # 12. 12. (his "to bude v každém díle nějaké slovo"): words with a common non-feeling sense warn, the writer judges
            if re.search(rf"\b{re.escape(b)}\b", low_ok):
                if s["layer"] in ("YOU", "HERO"): W("S07", f"L{i} suspect '{b}' in a {s['layer']} sentence: fine as an act or a thing, not as a feeling")
                elif '"' not in s["text"]: W("S07", f"L{i} '{b}' in the spine (allowed only about things, never about the hero)")
        for b in G["banned_anywhere"]:
            if b in low: E("S08", f"L{i} banned phrase '{b}'")
    if S and (re.match(G["banned_openers_regex"], S[0]["text"].lower()) or re.match(r"^\s*(in\s+)?(1[89]|20)\d\d\W*$", S[0]["text"])): E("S08", "first sentence is a greeting, 'today', or a bare date")
    if S and S[0]["n"] > G["hook_first_sentence_words_max"]: E("S09", f"first sentence {S[0]['n']} words (max {G['hook_first_sentence_words_max']})")
    # S10-S14 you scenes
    yb = sorted(b for b, v in beat_you.items() if v)
    if len(yb) > G["you_max"]: E("S10", f"{len(yb)} 'you' scenes (max {G['you_max']})")
    ytot = 0.0
    for b in yb:
        ss = [s for s in S if s["beat"] == b]; d = ss[-1]["t1"] - ss[0]["t0"]; ytot += d
        lo, hi = G["you_scene_s"]
        if d > hi: E("S11", f"'you' scene at {fm(ss[0]['t0'])}{tag} lasts {d:.0f} s (max {hi})")
        elif d < lo: W("S11", f"'you' scene at {fm(ss[0]['t0'])}{tag} only {d:.0f} s (min {lo})")
        if not ss[-1]["text"].rstrip().endswith("?"): E("S13", f"'you' scene at {fm(ss[0]['t0'])} does not end on a question")
        for s in ss:
            if s["n"] > G["you_sentence_words_max"]: W("S14", f"'you' sentence {s['n']} words: \"{s['text'][:50]}\"")
            for b2 in G["warn_you_scope"]:
                if re.search(rf"\b{re.escape(b2)}\b", s["text"].lower()): W("S14", f"'{b2}' in a 'you' scene: \"{s['text'][:50]}\"")
    gy = [i for i, s in enumerate(S, 1) if not beat_you[s["beat"]] and YOU.search(s["text"]) and '"' not in s["text"]]
    if gy: (W if len(gy) > G.get("generic_you_max", 3) else I)("S14", f"generic 'you' in {len(gy)} spine line(s): " + ", ".join(f"L{i}" for i in gy))
    if ytot / max(dur, 1) > G["you_share_max"]: E("S12", f"'you' share {ytot / dur:.0%} (max {G['you_share_max']:.0%})")
    # S15-S18
    first = next((s for s in S if any(re.search(rf"\b{re.escape(n)}\b", s["text"].lower()) for n in names)), None)
    if not first: E("S15", "the hero is never named")
    elif first["t0"] > G["hero_named_by_s"]: E("S15", f"hero first named at {fm(first['t0'])}{tag} (by {G['hero_named_by_s']} s)")
    vis = set()
    if chain and not legacy:  # planned screen presence: the hero / a case / 'you' named in the chain's visible act
        who = names + [c.lower() for c in cases] + ["you"]
        for r in chain:
            if any(re.search(rf"\b{re.escape(n)}\b", (r.get("visible act") or "").lower()) for n in who): vis.update(_rng(r.get("lines")))
    gap = gat = 0.0; lastp = 0.0
    for i, s in enumerate(S, 1):
        if s["layer"] in ("HERO", "YOU", "CASE") or i in vis:
            if s["t0"] - lastp > gap: gap, gat = s["t0"] - lastp, lastp
            lastp = s["t1"]
    if dur - lastp > gap: gap, gat = dur - lastp, lastp
    if gap > G["hero_gap_max_s"]:
        (E if chain and not legacy else W)("S16", f"{gap:.0f} s without hero / 'you' / case in VO or planned picture ({fm(gat)}-{fm(gat + gap)}{tag}, max {G['hero_gap_max_s']}; lint-shots measures the screen)")
    q = sum(s["text"].count("?") for s in S)
    if q > G["questions_max"]: W("S17", f"{q} questions (max {G['questions_max']})")
    ngap = nat = 0.0; lastn = 0.0
    for s in S:
        if any(_isnum(w) for w in s["w"]):
            if s["t0"] - lastn > ngap: ngap, nat = s["t0"] - lastn, lastn
            lastn = s["t1"]
    if ngap > G["number_gap_max_s"]: W("S18", f"{ngap:.0f} s without a number ({fm(nat)}{tag}, max {G['number_gap_max_s']})")
    # S19-S27 chain, facts, signature
    trials = []
    if not legacy:
        if not chain: E("S19", "chain.md missing (cy-script section 4: the chain comes before any prose)")
        else:
            ids = {r.get("#", "").strip() for r in chain}
            for k, r in enumerate(chain):
                lk = (r.get("link") or "").strip()
                if k and not re.match(r"^(BUT|THEREFORE)\b", lk, re.I): E("S19", f"chain row {r.get('#')}: link '{lk[:30]}' must start with BUT or THEREFORE")
                if re.match(r"^(BUT|THEREFORE)\W+(" + "|".join(map(re.escape, G["weak_links"])) + r")\b", lk, re.I): E("S19", f"chain row {r.get('#')}: weak link '{lk[:30]}'")
                if not NEWM and (r.get("layer") or "").upper() in ("SPINE", "CASE"):
                    svs = [x for x in re.split(r"[,; ]+", (r.get("serves") or "").strip()) if x]
                    tgt = [x for x in chain if x.get("#", "").strip() in svs and (x.get("layer") or "").upper() in ("HERO", "YOU") and x.get("trial") == r.get("trial")]
                    if not tgt:
                        E("S20", f"chain row {r.get('#')}: 'serves' must name a HERO/YOU row of the same trial (else it is about nothing)")
            nbut = sum(1 for r in chain if re.match(r"BUT\b", (r.get("link") or "").strip(), re.I))
            ntr = len({r.get("trial") for r in chain if re.fullmatch(r"[1-9]\d*", (r.get("trial") or "").strip())})
            if nbut < ntr: E("S19", f"{nbut} BUT links for {ntr} trials: a trial without an obstacle")
            cov = [i for r in chain for i in _rng(r.get("lines"))]
            if cov != list(range(1, len(S) + 1)): E("S21", f"chain 'lines' cover {len(set(cov))} of {len(S)} sentences or are out of order")
            for r in chain:
                L_ = (r.get("layer") or "").upper(); ls_ = [S[i - 1] for i in _rng(r.get("lines")) if 0 < i <= len(S)]
                if not NEWM and ls_ and L_ == "HERO" and not any(x["auto"] == "HERO" for x in ls_): E("S21", f"chain row {r.get('#')}: layer HERO but no sentence names the hero")
                if not NEWM and ls_ and L_ == "YOU" and not all(beat_you[x["beat"]] for x in ls_): E("S21", f"chain row {r.get('#')}: layer YOU but the beat does not start with 'You'")
            trials = sorted({r.get("trial") for r in chain if re.fullmatch(r"[1-9]\d*", (r.get("trial") or "").strip())})  # prologue / epilogue rows: trial P / E
            lo, hi = G["trials"]
            if not NEWM and not lo <= len(trials) <= hi: E("S22", f"{len(trials)} trials (target {lo}-{hi})")
            costly = sum(1 for r in chain if (r.get("layer") or "").upper() in ("HERO", "YOU") and (r.get("price or gain") or r.get("price") or "").strip() not in ("", "-", "—"))
            if not NEWM and costly < G["costly_choices_min"]: E("S22", f"{costly} hero rows with a price (min {G['costly_choices_min']})")
            grp, cur = [], []
            for r in chain:
                if (r.get("layer") or "").upper() == "CASE": cur += [i for i in _rng(r.get("lines")) if 0 < i <= len(S)]
                elif cur: grp.append(cur); cur = []
            if cur: grp.append(cur)
            ctot = 0.0
            for g_ in grp:
                d_ = S[max(g_) - 1]["t1"] - S[min(g_) - 1]["t0"]; ctot += d_; lo, hi = G["case_card_s"]
                if not NEWM and not lo <= d_ <= hi: W("S23", f"case card at {fm(S[min(g_) - 1]['t0'])}{tag}: {d_:.0f} s (target {lo}-{hi})")
            if not NEWM and ctot / max(dur, 1) > G["side_share_max"]: E("S23", f"case cards {ctot / dur:.0%} of the runtime (max {G['side_share_max']:.0%})")
            nc = len(grp); lo, hi = G["case_cards"]
            if not NEWM and not lo <= nc <= hi: (W if nc == 0 and lo == 0 else E)("S23", f"{nc} case cards (target {lo}-{hi})")
            fk = {r.get("f#", "").strip(): r for r in _table(os.path.join(P, "fakta.md"))}
            if not fk: E("S24", "fakta.md has no table (F# | claim | ... | FACT / THEORY / UNKNOWN)")
            for r in chain:
                lines = _rng(r.get("lines")); txt = " ".join(S[i - 1]["text"] for i in lines if 0 < i <= len(S))
                fids = [x.strip() for x in re.split(r"[,; ]+", r.get("facts") or "") if x.strip() and x.strip() not in ("-", "—")]
                hasnum = any(_isnum(w) for w in WORD.findall(txt))
                if hasnum and not fids: E("S24", f"chain row {r.get('#')}: a number without a fact ID")
                for f in fids:
                    if f not in fk: E("S24", f"chain row {r.get('#')}: fact {f} not in fakta.md"); continue
                    lab = (list(fk[f].values())[-1] or "").upper()
                    if "UNKNOWN" in lab: E("S25", f"chain row {r.get('#')}: uses UNKNOWN fact {f}")
                    elif "THEORY" in lab and not _hedged(txt.lower(), G["hedge_words"]): E("S25", f"chain row {r.get('#')}: THEORY fact {f} stated without a hedge")
                allf = " ".join(" ".join(fk[f].values()) for f in fids if f in fk)
                for y in set(re.findall(r"\b(1[89]\d\d|20\d\d)\b", txt)):
                    if fids and y not in allf: W("S26", f"chain row {r.get('#')}: year {y} in none of its facts")
        prev = _prev_briefs(P)[:G["signature_lookback"]] if not NEWM else []
        me = _sig(brief.get("signature"))
        VOC = dict(hook={"you-in-action", "paradox-number", "object", "document", "case-first"}, shape={"quest", "trickster", "fable", "fall", "relay"},
                   ending={"win-at-cost", "loss-reframed", "irony", "tragedy"})
        for k_, v_ in (VOC.items() if not NEWM else ()):
            if me and me.get(k_) not in v_: E("S27", f"signature {k_}='{me.get(k_)}' not in {sorted(v_)}")
        if NEWM: pass  # B-KANAL W8: no signature rule
        elif not me: E("S27", "brief.md 'Signature:' missing (hook / shape / ending / you / trials)")
        elif len(prev) < 1: I("S27", "no earlier episode with a signature to compare")
        else:
            for k, (_, d, hb) in enumerate(prev):
                o = _sig(hb.get("signature"))
                if not o: I("S27", f"{d}: no signature"); continue
                diff = sum(1 for key in VOC if me.get(key) != o.get(key))
                if diff < G["signature_min_diff"]: E("S27", f"signature differs from {d} in {diff} field(s) (min {G['signature_min_diff']})")
                if k == 0 and me.get("hook") and me.get("hook") == o.get("hook"): E("S27", f"same hook type as the previous episode ({d})")
    # S28-S30
    if fmt == "long" and chain and not legacy:
        lo, hi = G["chapters"]
        if not lo <= len(trials) <= hi: E("S28", f"{len(trials)} chapters (target {lo}-{hi})")
        for tr in trials:
            ls = [i for r in chain if r.get("trial") == tr for i in _rng(r.get("lines")) if 0 < i <= len(S)]
            if ls:
                d = S[max(ls) - 1]["t1"] - S[min(ls) - 1]["t0"]; lo, hi = G["chapter_s"]
                if not lo <= d <= hi: W("S28", f"chapter {tr}: {d:.0f} s (target {lo}-{hi})")
    if os.environ.get("RM_PACKAGING_OLD") and G.get("midrolls", [0, 0])[1] > 0:  # 8 Dec 22:38: mid-rolls are the user's (YouTube), not the process
        cand = []; lastc = -1e9
        for b in range(1, nbeats):
            ss = [s for s in S if s["beat"] == b]
            if not ss or beat_you.get(b) or beat_you.get(b - 1): continue
            t = ss[0]["t0"]
            if t >= G.get("midroll_not_before_s", 60) and t - lastc >= G.get("midroll_min_gap_s", 300): cand.append(t); lastc = t
        I("S29", "mid-roll candidates (beat borders outside 'you' scenes): " + (", ".join(fm(t) for t in cand) or "none"))
        if len(cand) < G["midrolls"][0]: W("S29", f"{len(cand)} mid-roll candidates (need {G['midrolls'][0]})")
    if not est:
        for a, b in zip(S, S[1:]):
            if a["beat"] == b["beat"] and b["t0"] - a["t1"] > G["gap_max_s"]: W("S30", f"silence {b['t0'] - a['t1']:.1f} s at {fm(a['t1'])} inside a beat")
    M = dict(format=fmt.upper(), words=nw, duration=fm(dur) + tag, sentences=len(S), avg_words=round(avg, 1), you_scenes=len(yb),
             you_share=f"{ytot / max(dur, 1):.1%}", hero_gap_s=round(gap), questions=q, trials=len(trials) if trials else "n/a")
    return out, M, S


def main(P, legacy=False):
    out, M, S = lint(P, legacy)
    e = sum(1 for o in out if o[0] == "ERROR"); w = sum(1 for o in out if o[0] == "WARN")
    lines = [f"{lv:5s} {i} {m}" for lv, i, m in out]
    summ = f"lint-script {os.path.basename(P)} {M.get('format', '?')}: {e} errors, {w} warnings | " + " | ".join(f"{k} {v}" for k, v in M.items() if k != "format")
    print("\n".join(lines + [summ]))
    if M:
        md = [f"# Script check - {os.path.basename(P)} ({'legacy, ' if legacy else ''}engine lint-script)", "", summ, "", "## Findings", ""]
        md += [f"- {l}" for l in lines] or ["- none"]
        md += ["", "## By hand (cy-script section 9)", "", "Retell in one sentence: ", "", "Because -> therefore, one line per trial:", "- ", ""]
        p = os.path.join(P, "script-check.md")
        keep = ""
        if os.path.exists(p):
            old = open(p, encoding="utf-8").read()
            if "## By hand" in old: keep = old[old.index("## By hand"):]
        if keep: md = md[:md.index("## By hand (cy-script section 9)")] + [keep]
        open(p, "w", encoding="utf-8").write("\n".join(md) + "\n")
    return 1 if e else 0
