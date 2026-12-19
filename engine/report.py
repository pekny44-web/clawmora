"""engine report: the ANIMATIC CHECK and the mix / delivery checks, measured, never estimated (8 Dec 2026, Fable workflow item 14).

python3 -m engine report <P> [--video F] [--delivery]
  default     story.json + timeline + shotlist.md (+ lint-script) -> world shares, shot length, distinct images, plate reuse,
              hero on screen, "you" scenes, banned words, side quests, unaccepted SCALE lines (work/scale.json from `plan`);
              with a video (out/animatic.mp4 by default, or --video): flat/black screens and the longest stretch with
              nothing new on screen; with an audio track: integrated LUFS, true peak, LRA and silent gaps.
  --delivery  S6: credits.md, README.md, the video file size and its mix. No packaging (title, thumbnail, youtube.md):
              the user's own work (8 Dec 22:38; RM_PACKAGING_OLD=1 = old checks).
Numbers: comradeyou/gates.json "animatic", "mix", "delivery" (+ "shots" for the shared ones). Writes P/animatic-check.md
(or P/delivery-check.md); exit 1 on any ERROR. `approve G4` / `G5` / `G6` refuse while the matching report has errors.
"""
import glob, json, os, re, subprocess, sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCENE_KINDS = {"wide", "dialogue", "walk", "closeup", "crowd", "medium", "ots", "pov", "skyline", "acting", "in_bed", "net_bag", "drift", "atmo", "base", "set"}
FILE_KINDS = {"table", "map", "paper_map", "plan_chart", "file_doc", "chart", "counter", "icon", "list", "versus", "newspaper", "stamp", "quote"}
CARD_KINDS = {"title", "chapter", "card", "clock"}


def _G(P):
    from .chpaths import channel_file as _chf  # 11. 12.: gates.json of the episode's channel
    g = json.load(open(_chf("gates.json", P), encoding="utf-8"))
    from .shotlint import gates as _sg
    try: sh = _sg(P)
    except SystemExit: sh = dict(g["shots"]["common"], **g["shots"].get("mid", {}))
    return dict(sh, **g.get("animatic", {})), g.get("mix", {}), g.get("delivery", {})


def _norm(w): return re.sub(r"[\W_]", "", str(w).lower())


def _heroes(P):
    from .scriptlint import _hdr
    h = _hdr(os.path.join(P, "brief.md")); names = []
    try: st = json.load(open(os.path.join(P, "stav.json"), encoding="utf-8"))
    except Exception: st = {}
    for k in ("hero", "aliases", "cases"):
        v = h.get(k) or st.get(k) or ""
        v = ", ".join(v) if isinstance(v, list) else v
        names += [_norm(x) for x in re.split(r"[\s,/]+", v) if len(_norm(x)) > 2]
        if os.environ.get("RM_HERONAME_OLD") != "1":  # 9. 12.: "Mr K" split into "mr" + "k" (both too short) -> no hero at all; the whole name without spaces = the cast id "mrk"
            names += [_norm(x.replace(" ", "")) for x in re.split(r"[,/]+", v) if len(_norm(x.replace(" ", ""))) > 2]
    return set(names)


def _world(sp, rows):
    sl = sp.get("sl"); sl = sl[0] if isinstance(sl, list) else sl
    if sl is not None and str(sl) in rows: return rows[str(sl)]["world"].upper()
    k = sp.get("kind", "wide")
    if k == "art": return "PHOTO" if sp.get("photo") else "SCENE"
    return "FILE" if k in FILE_KINDS else "CARD" if k in CARD_KINDS else "SCENE"


def _who(sp):
    ids = [sp.get("who")] + [c.get("id") for c in sp.get("chars", []) if isinstance(c, dict)]
    return {_norm(x) for x in ids if x}


def _frames(video, fps=10):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps={fps},scale=96:54,format=gray", "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, 54, 96).astype(np.float32)


def _runs(mask, fps):
    out, k = [], 0
    while k < len(mask):
        if mask[k]:
            e = k
            while e < len(mask) and mask[e]: e += 1
            out.append((k / fps, e / fps)); k = e
        else: k += 1
    return out


def _audio(f, silence_db):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", f, "-map", "0:a:0", "-af",
                        f"ebur128=peak=true,silencedetect=noise={silence_db}dB:d=0.5", "-f", "null", "-"], capture_output=True, text=True).stderr
    if "Stream #0" not in r or "Audio" not in r: return None
    g = lambda pat: (lambda m: float(m[-1]) if m else None)(re.findall(pat, r))
    tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)
    sil = [(float(a), float(b)) for a, b in zip(re.findall(r"silence_start: (-?[\d.]+)", r), re.findall(r"silence_end: (-?[\d.]+)", r))]
    return dict(I=g(r"I:\s+(-?[\d.]+) LUFS"), LRA=g(r"LRA:\s+(-?[\d.]+) LU"), TP=float(tp[-1]) if tp else None, silences=sil)


def animatic(P, video=None):
    """-> (rows [(metric, value, target, result)], findings [(level, msg)])"""
    A, MX, _ = _G(P); out = []; tab = []
    E = lambda m: out.append(("ERROR", m)); W = lambda m: out.append(("WARN", m))
    from .render import load_project
    story, tl, cast = load_project(P)
    from .shotlint import parse
    hdr, rl, _ = parse(os.path.join(P, "shotlist.md")); rows = {r["ID"]: r for r in rl}
    shots = [s for s in tl.shots]; dur = tl.duration or (shots[-1]["t1"] if shots else 0)
    if not shots: return [], [("ERROR", "story.json has no shots")]
    heroes = _heroes(P)
    # world shares
    tot = {w: 0.0 for w in ("SCENE", "FILE", "PHOTO", "CARD")}
    for s in shots: tot[_world(s["spec"], rows)] += s["t1"] - s["t0"]
    pct = {w: 100 * v / max(dur, 1e-6) for w, v in tot.items()}
    lo, hi = A["scene_pct"]; ok = lo <= pct["SCENE"] <= hi
    tab.append(("SCENE / FILE / PHOTO / CARD", " / ".join(f"{pct[w]:.0f} %" for w in tot), f"SCENE {lo}-{hi} %, CARD ≤{A['card_pct_max']} %", "OK" if ok and pct["CARD"] <= A["card_pct_max"] else "ERROR"))
    if not ok: E(f"SCENE {pct['SCENE']:.0f} % (target {lo}-{hi} %)")
    if pct["CARD"] > A["card_pct_max"]: E(f"CARD {pct['CARD']:.0f} % (max {A['card_pct_max']} %)")
    nph = sum(1 for s in shots if _world(s["spec"], rows) == "PHOTO")
    if nph > A.get("photos_max", 8): E(f"{nph} archive photos (max {A.get('photos_max', 8)})")
    # shot length, distinct images, plates
    lens = [s["t1"] - s["t0"] for s in shots]; avg = sum(lens) / len(lens); lo, hi = A["avg_shot_s"]
    tab.append(("shots, average length", f"{len(shots)}, {avg:.1f} s", f"{lo}-{hi} s", "OK" if lo <= avg <= hi else "ERROR"))
    if not lo <= avg <= hi: E(f"average shot {avg:.1f} s (target {lo}-{hi} s)")

    def plate(s):
        sl = s["spec"].get("sl"); sl = sl[0] if isinstance(sl, list) else sl
        return (rows.get(str(sl), {}).get("plate") or s["spec"].get("set") or s["spec"].get("kind", "")).lower()
    img, prev = 0, None
    for s in shots:
        key = (plate(s), s["spec"].get("kind", "wide"), s["spec"].get("zoom"), s["spec"].get("side"))
        if key != prev: img += 1
        prev = key
    per_img = dur / max(img, 1)
    tab.append(("time per distinct image", f"{per_img:.1f} s ({img} images)", f"≤{A['new_image_max_s']} s", "OK" if per_img <= A["new_image_max_s"] else "WARN"))
    if per_img > A["new_image_max_s"]: W(f"a new image every {per_img:.1f} s on average (≤{A['new_image_max_s']} s)")
    pc = {}
    for s in shots: pc[plate(s)] = pc.get(plate(s), 0) + 1
    worst = max(pc.items(), key=lambda kv: kv[1])
    tab.append(("max shots per plate", f"{worst[1]} ({worst[0]})", f"≤{A['max_per_plate']}", "OK" if worst[1] <= A["max_per_plate"] else "ERROR"))
    for p_, n_ in pc.items():
        if n_ > A["max_per_plate"] and p_: E(f"plate '{p_}' in {n_} shots (max {A['max_per_plate']})")
    # hero on screen
    gap = run = 0.0; at = t_run = 0.0
    for s in shots:
        seen = _world(s["spec"], rows) in ("SCENE", "PHOTO") and bool(_who(s["spec"]) & heroes or any(h in w_ for w_ in _who(s["spec"]) for h in heroes))
        if seen: run = 0.0
        else:
            if run == 0.0: t_run = s["t0"]
            run += s["t1"] - s["t0"]
            if run > gap: gap, at = run, t_run
    mx = A["max_no_hero_s"]
    if not heroes: W("no hero names (brief.md 'Hero:' / stav.json) - hero gap not measured")
    tab.append(("longest stretch without hero / case person on screen", f"{gap:.0f} s from {at:.0f} s" if heroes else "n/a", f"≤{mx} s", "OK" if gap <= mx or not heroes else "ERROR"))
    if heroes and gap > mx: E(f"{gap:.0f} s without the hero or a case person on screen from {at:.0f} s (max {mx} s)")
    # staging measured from the story (9 Dec, audit: fog and the push-in hid empty and frozen shots from the pixel test)
    from .stagecheck import check as _stage
    t2, o2 = _stage(P, tl, story); tab += t2; out += o2
    from .grammar import report_rows as _gram  # 11. 12. (W3.1): shot grammar from work/grammar.json (`plan`), WARN only; RM_GRAMMAR_OLD=1 = no rows
    t3, o3 = _gram(P); tab += t3; out += o3
    # script layers (lint-script on the locked script)
    try:
        from .scriptlint import lint as _sl
        res, M, _S = _sl(P, legacy=os.path.basename(os.path.abspath(P)) in ("melouch",))
        ban = [m for lv, k, m in res if k in ("S07", "S08") and lv == "ERROR"]
        side = [m for lv, k, m in res if k == "S23"]
        tab.append(("'you' scenes, share", f"{M.get('you_scenes')}, {M.get('you_share')}", "gates.json script", "OK" if not [1 for lv, k, _m in res if k in ("S10", "S11", "S12") and lv == "ERROR"] else "ERROR"))
        tab.append(("banned inner-state words in the VO", str(len(ban)), "0", "OK" if not ban else "ERROR"))
        for m in ban: E("VO: " + m)
        for m in side: W("side quests: " + m)
    except SystemExit as e: W(f"lint-script not run ({e})")
    except Exception as e: W(f"lint-script not run ({type(e).__name__}: {e})")
    # scale lines from plan
    sj = os.path.join(P, "work", "scale.json")
    try:
        st = json.load(open(os.path.join(P, "stav.json"), encoding="utf-8"))
    except Exception: st = {}
    acc = {x.split(" | ")[0] for x in st.get("scale_accepted", [])}
    if os.path.exists(sj):
        open_ = [l for l in json.load(open(sj, encoding="utf-8")).get("lines", []) if l not in acc]
        tab.append(("SCALE lines not accepted", str(len(open_)), "0", "OK" if not open_ else "ERROR"))
        for l in open_[:12]: E("SCALE: " + l)
    else: W("work/scale.json missing - run `plan` first")
    # video
    vid = video or os.path.join(P, "out", "animatic.mp4")
    if os.path.exists(vid):
        fps = 10; fr = _frames(vid, fps); crop = fr[:, 6:48, 8:88]
        flat = crop.reshape(len(crop), -1).std(1) < A.get("flat_std", 6)
        cards = [(s["t0"], s["t1"]) for s in shots if _world(s["spec"], rows) == "CARD"]
        bl = [(a, b) for a, b in _runs(flat, fps) if b - a > A.get("black_max_s", 1.5) and b < len(fr) / fps - .2  # a fade-out at the very end is allowed
              and not any(c0 - .3 <= a and b <= c1 + .3 for c0, c1 in cards)]
        tab.append(("black / empty screens > %.1f s" % A.get("black_max_s", 1.5), str(len(bl)), "0", "OK" if not bl else "ERROR"))
        for a, b in bl: E(f"empty screen {a:.1f}-{b:.1f} s")
        d = np.abs(np.diff(crop, axis=0)).mean((1, 2)); still = np.concatenate([[False], d < A.get("still_diff", 0.35)])
        st_ = [(a, b) for a, b in _runs(still, fps) if b - a > A["static_max_s"]]
        lng = max((b - a for a, b in st_), default=0.0)
        tab.append(("longest stretch with nothing new on screen", f"{lng:.1f} s", f"≤{A['static_max_s']} s", "OK" if not st_ else "WARN"))
        for a, b in st_[:10]: W(f"nothing moves {a:.1f}-{b:.1f} s ({b - a:.1f} s)")
        au = _audio(vid, MX.get("silence_db", -50))
        if au and "--mix" not in sys.argv and vid.endswith("animatic.mp4") and not os.path.exists(os.path.join(P, "work", "mix.wav")):
            tab.append(("mix", "voice only (animatic)", "measured at S5", "-"))
        elif au: tab += _mix_rows(au, MX, out) + _phone_rows(P, MX, out)
    else: W(f"no video ({os.path.relpath(vid, P)}) - screen checks skipped; run `animatic` then `report` again")
    return tab, out


def _mix_rows(au, MX, out):
    tab = []; lo, hi = MX["lufs"]
    tab.append(("integrated loudness", f"{au['I']:.1f} LUFS" if au["I"] is not None else "?", f"{lo} to {hi}", "OK" if au["I"] is not None and lo <= au["I"] <= hi else "ERROR"))
    tab.append(("true peak", f"{au['TP']:.1f} dBTP" if au["TP"] is not None else "?", f"≤{MX['true_peak_max']}", "OK" if au["TP"] is not None and au["TP"] <= MX["true_peak_max"] else "ERROR"))
    tab.append(("loudness range", f"{au['LRA']:.1f} LU" if au["LRA"] is not None else "?", f"≤{MX['lra_max']}", "OK" if au["LRA"] is not None and au["LRA"] <= MX["lra_max"] else "ERROR"))
    gaps = [(a, b) for a, b in au["silences"] if b - a > MX["gap_max_s"]]
    tab.append((f"silent gaps > {MX['gap_max_s']} s", str(len(gaps)), "0 (the bed never stops)", "OK" if not gaps else "ERROR"))
    for row in tab:
        if row[3] == "ERROR": out.append(("ERROR", f"{row[0]}: {row[1]} (target {row[2]})"))
    for a, b in gaps[:10]: out.append(("ERROR", f"silence {a:.1f}-{b:.1f} s"))
    if os.environ.get("RM_GATESRC_OLD") != "1" and au["LRA"] is not None and MX.get("lra_warn") and MX["lra_warn"] < au["LRA"] <= MX["lra_max"]:
        out.append(("WARN", f"loudness range {au['LRA']:.1f} LU above the template's {MX['lra_warn']} LU"))
    return tab


def _phone_rows(P, MX, out):
    """9. 12. (Fable §6 item 10): the voice against the bed on a phone speaker - the stems of the last `audio` folded to mono,
    the low end cut (high-pass 250 Hz), measured only while he speaks. MX["voice_bed_ref"] (dB) is the value of the first cut
    he approved; more than 2 dB under it = WARN. RM_PHONE_OLD=1 = no row."""
    if os.environ.get("RM_PHONE_OLD") == "1": return []
    st = {n: os.path.join(P, "work", f"stem_{n}.wav") for n in ("voice", "music", "sfx", "ambience")}
    if not all(os.path.exists(f) for f in st.values()): return []
    try:
        import soundfile as sf
        from scipy.signal import butter, sosfilt
        ld = {}
        for n, f in st.items():
            y, sr = sf.read(f, dtype="float32"); ld[n] = y.mean(1) if y.ndim > 1 else y
        L_ = min(len(v) for v in ld.values()); sos = butter(4, 250, "highpass", fs=sr, output="sos")
        v = sosfilt(sos, ld["voice"][:L_]); b = sosfilt(sos, (ld["music"] + ld["sfx"] + ld["ambience"])[:L_])
        hop = int(sr * .4); n_ = L_ // hop
        rv = np.sqrt((v[:n_ * hop].reshape(n_, hop) ** 2).mean(1)); rb = np.sqrt((b[:n_ * hop].reshape(n_, hop) ** 2).mean(1))
        sp = rv > np.percentile(rv, 90) * .25
        if not sp.any(): return []
        d = 20 * np.log10(np.sqrt((rv[sp] ** 2).mean()) / (np.sqrt((rb[sp] ** 2).mean()) + 1e-12))
    except Exception as e:
        out.append(("WARN", f"phone check not measured ({type(e).__name__}: {e})")); return []
    ref = MX.get("voice_bed_ref")
    st_ = "-" if ref is None else ("OK" if d >= float(ref) - 2 else "WARN")
    if st_ == "WARN": out.append(("WARN", f"voice over the bed on a phone {d:.1f} dB, {float(ref) - d:.1f} dB under the approved reference {ref}"))
    return [("voice over the bed, phone (mono, >250 Hz)", f"{d:.1f} dB", f"reference {ref} dB" if ref is not None else "no reference yet (first approved cut sets it)", st_)]


def delivery(P, video=None):
    _, MX, D = _G(P); out = []; tab = []; slug = os.path.basename(os.path.abspath(P))
    E = lambda m: out.append(("ERROR", m)); W = lambda m: out.append(("WARN", m))
    for f in D.get("files", []):
        f = f.replace("<slug>", slug); ok = bool(glob.glob(os.path.join(P, f)) or glob.glob(os.path.join(P, "out", f)))
        tab.append((f, "yes" if ok else "missing", "required", "OK" if ok else "ERROR"))
        if not ok: E(f"{f} missing")
    yt = os.path.join(P, "youtube.md")
    if os.environ.get("RM_PACKAGING_OLD") and os.path.exists(yt):  # 8 Dec 22:38: packaging is the user's
        t = open(yt, encoding="utf-8").read()
        m = re.search(r"(?im)^\W*title\W*:?\s*(.+)$", t); title = m.group(1).strip() if m else ""
        tab.append(("title length", f"{len(title)} chars" if title else "no 'Title:' line", f"≤{D['title_max_chars']}", "OK" if 0 < len(title) <= D["title_max_chars"] else "ERROR"))
        if not 0 < len(title) <= D["title_max_chars"]: E(f"title '{title}' ({len(title)} chars, max {D['title_max_chars']})")
        tags = set(re.findall(r"(?<!\w)#\w+", t))
        if len(tags) != D["hashtags"]: W(f"{len(tags)} hashtags (want {D['hashtags']})")
        for need, msg in ((r"composite", "composite disclosure missing in youtube.md"), (r"made for kids\W*:?\s*no", "'Made for kids: No' missing"),
                          (r"altered", "altered-content answer missing")):
            if not re.search(need, t, re.I): E(msg)
        for bad in D.get("banned_words", []):
            if re.search(rf"\b{re.escape(bad)}\b", t, re.I): E(f"youtube.md says '{bad}'")
    th = [] if not os.environ.get("RM_PACKAGING_OLD") else [f for f in glob.glob(os.path.join(P, "out", "thumb*")) + glob.glob(os.path.join(P, "thumb*")) if f.lower().endswith((".jpg", ".png"))]
    sizes = set()
    for f in th:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", f], capture_output=True, text=True).stdout.strip()
        if r: sizes.add(tuple(int(x) for x in r.split(",")[:2]))
    need = {tuple(x) for x in D.get("thumb_sizes", [])}
    if th: tab.append(("thumbnails", ", ".join(f"{w}x{h}" for w, h in sorted(sizes)) or "none", " + ".join(f"{w}x{h}" for w, h in sorted(need)), "OK" if need <= sizes else "ERROR"))
    if th and not need <= sizes: E("thumbnail sizes missing: " + ", ".join(f"{w}x{h}" for w, h in sorted(need - sizes)))
    vids = [video] if video else [f for f in glob.glob(os.path.join(P, "out", "*.mp4")) if "animatic" not in f and "_720p" not in f]
    if vids:
        v = max(vids, key=os.path.getmtime); mb = os.path.getsize(v) / 1e6
        tab.append(("upload file size", f"{mb:.0f} MB", f"≤{D['max_mb']} MB", "OK" if mb <= D["max_mb"] else "ERROR"))
        if mb > D["max_mb"]: E(f"{os.path.basename(v)} is {mb:.0f} MB")
        au = _audio(v, MX.get("silence_db", -50))
        if au: tab += _mix_rows(au, MX, out) + _phone_rows(P, MX, out)
    else: E("no final video in out/")
    return tab, out


def write(P, name, title, tab, out):
    e = sum(1 for lv, _ in out if lv == "ERROR"); w = sum(1 for lv, _ in out if lv == "WARN")
    md = [f"# {title} - {os.path.basename(os.path.abspath(P))} (engine report, measured)", "", "| metric | value | target | result |", "|---|---|---|---|"]
    md += [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in tab]
    md += ["", f"**{e} error(s), {w} warning(s)**", "", "## Findings", ""] + ([f"- {lv} {m}" for lv, m in out] or ["- none"])
    md += ["", "## Verdict (cy-direct section 7, by hand)", "", "Would I keep watching: ", "Does the mission move in every trial: ", "Three worst moments (tc, fix): ", ""]
    p = os.path.join(P, name); keep = ""
    if os.path.exists(p):
        old = open(p, encoding="utf-8").read()
        if "## Verdict" in old: keep = old[old.index("## Verdict"):]
    if keep: md = md[:md.index("## Verdict (cy-direct section 7, by hand)")] + [keep]
    open(p, "w", encoding="utf-8").write("\n".join(md) + "\n")
    for a, b, c, d in tab: print(f"{d:5s} {a}: {b} (target {c})")
    for lv, m in out: print(f"{lv}: {m}")
    print(f"report -> {p}: {e} error(s), {w} warning(s)"); return 1 if e else 0


def errors(P, name):
    """ERROR lines of a written report, or None when it does not exist."""
    p = os.path.join(P, name)
    if not os.path.exists(p): return None
    return [l[8:].strip() for l in open(p, encoding="utf-8") if l.startswith("- ERROR")]


def main(P, video=None, deliver=False):
    if deliver:
        tab, out = delivery(P, video); return write(P, "delivery-check.md", "Delivery check", tab, out)
    tab, out = animatic(P, video)
    return write(P, "animatic-check.md", "Animatic check", tab, out)
