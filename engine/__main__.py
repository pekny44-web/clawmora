"""ReachMora 2D long-form engine CLI.  python3 -m engine <command> <project_dir> [options]

  sentences <P> [--minutes M]   number the sentences of P/script.txt (use these indices in story.json)
  join      <P> a.mp3 b.mp3 ..  join voiceover parts into P/voice.wav (0.45 s pauses)
  align     <P>                 voice.* + script.txt -> P/timing.json (word-level timing)
  plan      <P>                 check story.json against the timing; print the shot table
  plan      <P> --quiet         blocking lines (ERROR, LINT: ERROR, SCALE, quality check) + one count per other prefix; full text P/work/plan.txt
  stills    <P> [--shots 0,5,9] [--fracs .3,.7]   contact sheets in P/work/sheet_*.jpg
  animatic  <P> [--jobs 2] [--step 2] [--shots ...] [--mix]   whole video at 854x480, 15 fps drawn, no grain/bloom, placeholders
                                for unknown sets/icons, burn-in (shot, sentence) + voice only -> P/out/animatic.mp4
  render    <P> [--jobs N] [--shots ...] [--res 720]   render shot segments (resumable) + concat
            (--res 720 = fast 1280x720 draft/final; the default is 1920x1080. Use the same --res for final.)
  audio     <P> [--mood M] [--music-db -20] [--amb-db -23]   music (your tracks in P/music if any) + ambience + SFX + mix
  listen    <P> [--from S] [--to S]   after audio: work/listen.mp3 to hear the mix before the render
  final     <P> [--title T]     mux -> P/out/<title>.mp4 + <title>.srt (subtitles)
  srt       <P>                 subtitles only -> P/out/subtitles.srt
  all       <P>                 align (if needed), plan, render, audio, final
  breath    <P> --sents 132-145 [--count 1] [--in 3] [--out 4.5] [--hold 3] [--after 136:3]
                                stretch counting + pauses of a guided breathing part (then align again)
  selftest  [P] [--official | --only walk,sit] [--thr 1.0] [--switch-thr 0.15] [--budget 180] [--strips all|found|none]
                                [--order-every 30] [--order-thr 0]
                                test scenes (walk, turn, sit, stand, breath, net bag, two figures, chain): jumps, drawing switches
                                over the threshold, exceptions and scenes over the budget (s) = failure (exit 1); strips around
                                every transition; report.txt/json rewritten after every scene (P default ~/rm_selftest)
  ingest    <P> [--only id1,id2]   raw illustrations (P/art/raw/{sets,cast,fg}) -> plates, cut-outs, assets.json + ingest_sheet.jpg (4. 12., P9)
  mocap-find <words>            CMU + 100STYLE library clips whose description has all the words -> clip ids for the recipe "act"
jumps     <P> [--shots 3,7] [--thr 1.0] [--switch-thr 0.15]   jumps in head / hands / feet / outline measured from the drawing (no render)
  (plan also runs engine/breakdown_lint.py: 'LINT:' lines - labels in the 5 % safe area and readable long enough, breakdown.json vs story)
  status    <P>                 episode stage, approvals, next allowed action, skills to load (engine/gate.py)
  approve   <P> G1..G5 | G3.N | G4.N --quote "<user's words>" [--waive "reason"]   record the user's approval of a gate (sha of its files)
  lint-script <P> [--legacy]    measure script.txt (+ timing, brief, chain, fakta) against gates.json "script" -> script-check.md
  lint-shots <P> [--chapter N]  measure shotlist.md (SCENE %, shot lengths, acts, cue words, scale, plates) - engine/shotlint.py
                                (--chapter N: only LONG chapter N, header line "Chapter N: a-b")
  build     <P> [--dry]             story.json shots from the shot list's recipe column (engine/recipes.py), true scale, always rebuilt
            <P> --keys 1,2,71       the pilot's keys.json from the same build (story.json not written; allowed after G2)
  report    <P> [--video F] [--delivery]   ANIMATIC CHECK measured (shares, shots, plates, hero on screen, empty / still screens,
                                scale, mix) -> animatic-check.md; --delivery = S6 files -> delivery-check.md (engine/report.py)
  stills    <P> --keys [--rulers]   key frames from P/keys.json (<= 12 shots) before story.json; --rulers = door-height rulers
  animatic  <P> --keys              the pilot (A3): key shots from P/keys.json with their voice, <= gates.json pilot.max_s (45 s) -> P/out/pilot.mp4
  (on episode folders every command checks its gate first; RM_GATE_OLD=1 bypasses it and is logged in stav.json)
  check     <P> [--file F]      final check: size (<= 370 MB, encodes to target), length, colour, loudness, SSML, title, empty screens, key frames
"""
import json, os, sys, time

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); __package__ = "engine"


def arg(name, default=None):
    if name in sys.argv:
        i = sys.argv.index(name); return sys.argv[i + 1]
    return default


def ints(s): return [int(x) for x in s.split(",")] if s else None


QUIET_KEEP = ("ERROR", "LINT: ERROR", "SCALE", "quality check")  # lines that block a step: printed in full by plan --quiet


def _plan_quiet():
    """11. 12. (W7.3, Fable D): plan --quiet = blocking lines in full, one count per other prefix; full text to P/work/plan.txt. Opt-in flag."""
    import io, contextlib, re
    sys.argv.remove("--quiet"); P = os.path.abspath(sys.argv[2]); buf = io.StringIO(); code = 0
    try:
        with contextlib.redirect_stdout(buf): main()
    except SystemExit as e: code = e.code
    txt = buf.getvalue(); os.makedirs(os.path.join(P, "work"), exist_ok=True)
    open(os.path.join(P, "work", "plan.txt"), "w", encoding="utf-8").write(txt)
    counts = {}
    for ln in txt.splitlines():
        if not ln.strip() or ln.startswith("  "): continue
        if ln.startswith(QUIET_KEEP) or re.match(r"^\d+ shots, ", ln): print(ln); continue
        m = re.match(r"^(#|[A-Za-z ]+?):", ln); k = "shot rows (#)" if ln.startswith("#") else (m.group(1) if m else "other")
        if k == "GRAMMAR" and ln.startswith("GRAMMAR: coverage"): k = "GRAMMAR coverage"
        counts[k] = counts.get(k, 0) + 1
    print("other lines: " + ", ".join(f"{k} {v}" for k, v in counts.items()) + f" - full text: {os.path.join(P, 'work', 'plan.txt')}")
    if code: sys.exit(code)


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "plan" and "--quiet" in sys.argv: return _plan_quiet()
    if len(sys.argv) >= 2 and sys.argv[1] == "selftest":  # 1. 12. 2026 (plan etapa 0)
        os.environ.setdefault("RM_RES", arg("--res", "720"))
        if "--official" in sys.argv:  # 11. 12. (W7.3, Fable D): the official list from selftest-baseline.json instead of 29 typed names
            from .gate import _official
            if arg("--only"): sys.exit("selftest: --official and --only together - pick one")
            if not _official(): sys.exit("selftest: selftest-baseline.json missing or empty")
            sys.argv.remove("--official"); sys.argv += ["--only", ",".join(_official())]
        from .selftest import selftest
        P_ = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else None
        bad = selftest(P_, set(arg("--only").split(",")) if arg("--only") else None, float(arg("--thr", 1.0)), float(arg("--switch-thr", .15)),
                       float(arg("--budget", 180)), arg("--strips", "all"), int(arg("--order-every", 30)),
                       float(arg("--order-thr", 0)))
        from .gate import record_selftest  # 8. 12. (Fable workflow item 3): 720p on an episode needs a full selftest of this engine with no failure outside selftest-baseline.json
        record_selftest(arg("--only").split(",") if arg("--only") else ["all"], os.path.join(os.path.expanduser(P_ or "~/rm_selftest"), "work", "selftest", "report.json"))
        sys.exit(1 if bad else 0)
    if len(sys.argv) >= 3 and sys.argv[1] == "mocap-find":  # 11. 12.: library clips by words (engine/bvh.py), for the recipe "act"
        from .bvh import find
        hits = find(" ".join(sys.argv[2:]), n=40)
        for cid, desc in hits: print(f"{cid if ':' in cid else 'cmu:' + cid}\t{desc}")
        if not hits: print("no CMU or 100STYLE clip has all these words - try fewer or other words (walk, sit, gesture, angry, drink, wave ...)")
        return
    if len(sys.argv) < 3: print(__doc__); return
    cmd, P = sys.argv[1], os.path.abspath(sys.argv[2])
    if arg("--res"): os.environ["RM_RES"] = arg("--res")  # must be set before the kit is imported (workers inherit it)
    from . import gate as _GT  # 8. 12. (Fable workflow items 2 + 3): stages, approvals, guard
    if cmd == "status": _GT.status(P); return
    if cmd == "approve":
        _GT.approve(P, sys.argv[3] if len(sys.argv) > 3 else "", arg("--quote"), arg("--waive")); return
    if cmd == "lint-script":  # 8. 12. (Fable scriptwriting design): script.txt against gates.json "script"
        from .scriptlint import main as _scl; sys.exit(_scl(P, "--legacy" in sys.argv))
    if cmd == "lint-shots":
        from .shotlint import main as _sl; sys.exit(_sl(P, arg("--chapter")))
    if cmd == "report":  # 8. 12. (Fable workflow item 14): the ANIMATIC CHECK / mix / delivery measured
        from .report import main as _rp; sys.exit(_rp(P, arg("--video"), "--delivery" in sys.argv))
    _GT.guard(cmd, P)
    if cmd == "build":  # 8. 12. (Fable design 7): story.json shots from shot-list recipes, figures at true scale
        from .recipes import build as _bd; sys.exit(_bd(P, "--force" in sys.argv, "--dry" in sys.argv, arg("--keys") if "--keys" in sys.argv else None))
    if cmd == "stills" and "--keys" in sys.argv:  # key frames before story.json: P/keys.json (<= 12 shots) in a scratch project
        kp = os.path.join(P, "keys.json")
        if not os.path.exists(kp): sys.exit("stills --keys needs keys.json (story.json format, <= 12 key shots from the shot list)")
        if len(json.load(open(kp, encoding="utf-8")).get("shots", [])) > 12: sys.exit("keys.json: at most 12 key shots")
        from .recipes import keys_ok as _kok  # 12. 12. (Fable grammar task 3): keys.json only from `build --keys`
        _ok, _why = _kok(P)
        if not _ok: sys.exit("stills --keys: " + _why)
        import shutil
        K = os.path.join(P, "work", "keys"); shutil.rmtree(K, ignore_errors=True); os.makedirs(K)
        for n in os.listdir(P):
            if n in ("story.json", "work", "out", "keys.json", "stav.json"): continue
            os.symlink(os.path.join(P, n), os.path.join(K, n))
        shutil.copy(kp, os.path.join(K, "story.json")); P = K
    PILOT_OF = None
    if cmd == "animatic" and "--keys" in sys.argv:  # 8. 12. (INSTRUKCE Process step 6, A3): the pilot = key shots with their voice, <= gates.json pilot.max_s (45 s) (engine/pilot.py)
        from .pilot import make as _pilot
        PILOT_OF = P; P = _pilot(P)
    from .timing import sentences, align
    if cmd == "join":  # join numbered voice parts into P/voice.wav with 0.45 s pauses
        import subprocess
        parts = sys.argv[3:]; lst = os.path.join(P, "parts.txt"); gap = os.path.join(P, "gap.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "0.45", gap], check=True)
        norm_ = []
        for i, p in enumerate(parts):
            q = os.path.join(P, f"part{i:02d}.wav"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p, "-ac", "1", "-ar", "48000", q], check=True); norm_.append(q)
        with open(lst, "w") as fh:
            for i, q in enumerate(norm_): fh.write(("" if i == 0 else f"file '{gap}'\n") + f"file '{q}'\n")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, os.path.join(P, "voice.wav")], check=True)
        for q in norm_ + [gap, lst]: os.remove(q)
        print("joined", len(parts), "parts ->", os.path.join(P, "voice.wav")); return
    if cmd == "breath":
        from .tools import breath, _rng
        af = {int(a): float(b) for a, b in (x.split(":") for x in arg("--after").split(","))} if arg("--after") else None
        breath(P, _rng(arg("--sents")), float(arg("--count", 1.0)), float(arg("--in", 3.0)), float(arg("--out", 4.5)), float(arg("--hold", 3.0)), af); return
    if cmd == "srt":
        from .render import setup, _G
        from .captions import srt
        setup(P); os.makedirs(os.path.join(P, "out"), exist_ok=True); srt(_G["tl"], os.path.join(P, "out", "subtitles.srt")); return
    if cmd == "ingest":  # 4. 12. (P9): illustrated plates and cut-outs
        from .art_ingest import ingest
        sys.exit(ingest(P, set(arg("--only").split(",")) if arg("--only") else None))
    if cmd == "jumps":  # 1. 12. 2026 (plan etapa 0): measured from the drawing, no render
        from .selftest import jumps_cmd
        jumps_cmd(P, ints(arg("--shots")), float(arg("--thr", 1.0)), switch_thr=float(arg("--switch-thr", .15))); return
    if cmd == "check":
        from .tools import check
        check(P, arg("--file")); return
    if cmd == "sentences":
        ss = sentences(open(os.path.join(P, "script.txt"), encoding="utf-8").read()); nw = sum(len(s.split()) for s in ss)
        for i, s in enumerate(ss): print(f"{i:3d}  {s}")
        print(f"\n{len(ss)} sentences, {nw} words, about {nw / 150:.1f} min at 150 wpm ({nw / 140:.1f}-{nw / 160:.1f} min)"); return
    if cmd in ("align", "all") and (cmd == "align" or not os.path.exists(os.path.join(P, "timing.json"))):
        from .render import voice_path
        ss = sentences(open(os.path.join(P, "script.txt"), encoding="utf-8").read()); t = time.time()
        T = align(ss, voice_path(P)); json.dump(T, open(os.path.join(P, "timing.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print(f"aligned {len(T['sentences'])} sentences, {T['duration']:.1f} s of voice, method={T['method']} matched={T['matched']:.0%} ({time.time() - t:.0f}s)")
        if T["method"] == "fallback": print("WARNING: no speech model; timing is estimated from pauses. Check the plan carefully.")
        bad = [s for s in T["sentences"] if s["end"] - s["start"] < .25]
        if bad: print("very short sentences (check):", [s["i"] for s in bad])
        if cmd == "align": return
    if cmd in ("plan", "all"):
        from .render import load_project, whip_flags
        story, tl, cast = load_project(P); wh = whip_flags(tl)
        for s, w in zip(tl.shots, wh):
            sp = s["spec"]; rng_ = f"{s['sents'][0]}-{s['sents'][-1]}" if s["sents"] else "silent"
            ex_ = (f" from '{sp['from']}'" if sp.get("from") else "") + (f" cut{float(sp['cut_shift']):+.2f}" if sp.get("cut_shift") else "") + (f" J{float(sp['j']):.1f}" if sp.get("j") else "") + (f" L{float(sp['l']):.1f}" if sp.get("l") else "")
            print(f"#{s['k']:3d} {sp.get('kind', 'wide'):9s} {sp.get('set', ''):8s} {s['t0']:7.2f}-{s['t1']:7.2f} ({s['t1'] - s['t0']:4.1f}s) sents {rng_:9s}{' whip' if w else ''}{ex_}")
            for d_ in tl.inserts_of(tl.shots.index(s)):  # 3. 12. (P2)
                print(f"  {d_['label']:>4s} insert {d_['spec'].get('kind'):9s} {d_['t0']:7.2f}-{d_['t1']:7.2f} ({d_['t1'] - d_['t0']:4.1f}s)")
        print(f"\n{len(tl.shots)} shots, {tl.duration / 60:.2f} min, {tl.total_frames} frames")
        for w in tl.warn: print("WARNING:", w)
        # build every shot once so cue warnings and bad params surface before rendering
        from .render import setup, _G
        from .shots import build
        setup(P); n0 = len(tl.warn)
        built = {}; broken = []
        for i, s in enumerate(_G["tl"].shots):  # one bad shot must not hide the rest of the report
            try:
                built[i] = build(s, _G["tl"], _G["cast"], _G["env"])
                for _k in ("bg", "mask", "glow", "lit", "mask_a", "glow_a"):  # 29. 11.: plan only needs metadata; long videos ran out of memory
                    if hasattr(built[i], _k): setattr(built[i], _k, None)
            except Exception as e: broken.append(f"shot {i}: cannot be built ({type(e).__name__}: {e})")
            for d_ in _G["tl"].inserts_of(i):  # 3. 12. (P2): inserts are built too (bad params, unknown icons)
                try: build(d_, _G["tl"], _G["cast"], _G["env"])
                except Exception as e: broken.append(f"insert {d_['label']}: cannot be built ({type(e).__name__}: {e})")
        for w in _G["tl"].warn[n0:]: print("WARNING:", w)
        for w in broken: print("ERROR:", w)
        from .tools import lint
        q = lint(story, _G["tl"], built)
        for w in q: print("CHECK:", w)
        for s_ in _G["tl"].shots:  # 7. 12.: charfmt characters are busts (no arms, no legs) -> closeup only
            sp_ = s_["spec"]; ids_ = [sp_["who"]] if sp_.get("who") else []
            ids_ += [c_.get("id") for c_ in sp_.get("chars", []) if isinstance(c_, dict)]
            for id_ in dict.fromkeys(ids_):
                lk_ = (_G["cast"] or {}).get(id_) or {}
                lk_ = lk_ if isinstance(lk_, dict) else getattr(lk_, "look", {}) or {}
                if lk_.get("char") and sp_.get("kind", "wide") != "closeup":
                    from . import charfmt as _CFm  # 7. 12.: a character file with legs is a whole figure (engine/body.py); only busts stay closeup-only
                    try: full_ = _CFm.full_body(_CFm.get(lk_["char"]), lk_)
                    except Exception: full_ = False
                    if not full_: print(f"CHECK: shot {s_['k']}: {id_} uses char '{lk_['char']}' (a bust: no arms, no legs) in a '{sp_.get('kind', 'wide')}' shot - closeup only")
        from .compose import check as _cmp
        for w in _cmp(story, _G["tl"], built): print("COMPOSE:", w)
        from .retention import check as _ret
        for w in _ret(story, _G["tl"]): print("EDIT:", w)
        from .scale import check as _scl  # 8. 12. (Fable workflow item 4): figure height against the set's door
        _sc_ = list(_scl(_G["tl"], built))
        for w in _sc_: print("SCALE:", w)
        from .blast import check as _blc  # 9. 12.: figures inside a blast, blast without px/m
        _bq_ = _blc(_G["tl"], built)
        for w in _bq_: print("CHECK:", w)
        os.makedirs(os.path.join(P, "work"), exist_ok=True)  # 8. 12. (Fable review 3C): the guard blocks animatic / 720p on SCALE lines not accepted in stav.json
        json.dump(dict(lines=[str(w) for w in _sc_]), open(os.path.join(P, "work", "scale.json"), "w", encoding="utf-8"), indent=1)
        from .breakdown_lint import lint_project as _bdl  # 3. 12.: labels in the safe area / readable long enough (L1, L2) + breakdown vs story (L7, L9)
        _lo, _bd = _bdl(P, story, _G["tl"])
        for (lv_, sid_, r_, m_) in _lo: print(f"LINT: {lv_} {sid_} {r_}: {m_}")
        if not _bd: print("LINT: (no breakdown.json - only L1 + L2)")
        from .period import lines as _per  # 9. 12. (Fable §6 item 13): what is drawn, to tick against fakta.md before A3
        for w in _per(P, story): print("PERIOD:", w)
        from .grammar import check as _gram  # 11. 12. (W3.1): shot sizes, runs, zoom origin, G1-G6 + G10 - WARN only, no render change (RM_GRAMMAR_OLD=1 = off)
        _gram(P, story, _G["tl"], built)
        from . import gcheck as _GC  # 12. 12. (Fable grammar task 7): B1-B10 on the built story -> work/gcheck.json
        _gcq = _GC.check(P, story, _G["tl"], built, os.path.join(P, "story.json"))
        for w in _GC.lines(_gcq): print(w)
        from .period import glyphs as _gly
        _gq = _gly(story)
        for w in _gq: print("CHECK:", w)
        q = q + _gq
        q = q + _bq_
        q = q + [o for o in _lo if o[0] == "ERROR"] + [o for o in _gcq if o[0] == "ERROR"]
        print(f"quality check: {len(q) + len(broken)} issue(s)" if q or broken else "quality check: OK")
        if cmd == "plan": return
    if cmd == "stills":
        from .render import stills
        if "--rulers" in sys.argv: os.environ["RM_RULERS"] = "1"  # 8. 12.: door-height rulers beside every figure (engine/scale.py)
        if "--silhouette" in sys.argv: os.environ["RM_SILHOUETTE"] = "1"  # figures as black shapes: is every pose readable?
        fr = [float(x) for x in arg("--fracs", ".5").split(",")]; stills(P, ints(arg("--shots")), fr, out_name="silhouette" if "--silhouette" in sys.argv else "sheet"); return
    if cmd == "animatic":  # 3. 12. (P1, kamera-strih-efekty: camera first, the animatic before any full render)
        from .render import render_all, concat, voice_path, SEGS
        from . import animatic as _AN
        import subprocess; t_ = time.time(); j = arg("--jobs"); render_all(P, int(j) if j else 2, ints(arg("--shots")))
        if _AN.MISSING["set"] or _AN.MISSING["icon"]: print("placeholders:", ", ".join(sorted(f"set {x}" for x in _AN.MISSING["set"]) + sorted(f"icon {x}" for x in _AN.MISSING["icon"])))
        vid_ = os.path.join(P, "work", "animatic_video.mp4")
        if arg("--shots") or not os.path.exists(vid_): return
        from .render import _G
        os.makedirs(os.path.join(P, "out"), exist_ok=True); out = os.path.join(P, "out", "animatic.mp4"); wav_ = os.path.join(P, "work", "animatic_voice.wav")
        mix_ = os.path.join(P, "work", "mix.wav")  # --mix: the built mix (after `audio`) instead of the bare voice
        if PILOT_OF and "--mix" in sys.argv:  # 9. 12. (audit): the pilot is heard WITH music, ambience and SFX - build them on the scratch project
            from .audio import build as _abuild, loudness as _loud
            _loud(_abuild(P, arg("--mood"), float(arg("--music-db", -17)), float(arg("--sfx-db", -9)), float(arg("--amb-db", -23))), mix_)
        if not ("--mix" in sys.argv and os.path.exists(mix_)): _AN.voice_track(P, _G["tl"], wav_); mix_ = wav_
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", vid_, "-i", mix_, "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-c:a", "aac"] + (["-b:a", "192k", "-ac", "2"] if mix_ != wav_ and os.environ.get("RM_ANIMTP_OLD") != "1" else ["-b:a", "96k", "-ac", "1"])
                       + ["-shortest", out], check=True)  # 10. 12. evening: the mix stays stereo 192k like final (mono 96k summed the peaks to +1.6 dBTP and the limiter then cost 1.4 LU)
        if mix_ != wav_ and os.environ.get("RM_ANIMTP_OLD") != "1":  # 10. 12.: the AAC encode of a --mix animatic overshot to +1.4 dBTP; re-limit like final
            from .audio import tp_fix as _tpf; _tpf(out)
        if PILOT_OF:
            import shutil; os.makedirs(os.path.join(PILOT_OF, "out"), exist_ok=True); po = os.path.join(PILOT_OF, "out", "pilot.mp4"); shutil.copy(out, po); out = po
            json.dump(dict(mix="--mix" in sys.argv and os.path.exists(mix_) and mix_ != wav_), open(os.path.join(PILOT_OF, "out", "pilot.json"), "w"))
        print(f"animatic -> {out} ({os.path.getsize(out) / 1e6:.1f} MB, {(time.time() - t_) / 60:.1f} min)")
        from .vostamp import stamp as _stamp  # 9. 12. (audit #2): the copy for his phone names its voice and commit
        _stamp(out, PILOT_OF or P, 480, "pilot" if PILOT_OF else "review"); return
    if cmd in ("render", "all"):
        from .render import render_all
        j = arg("--jobs"); render_all(P, int(j) if j else None, ints(arg("--shots")))
        if cmd == "render": return
    if cmd in ("audio", "all"):
        from .audio import build, loudness
        raw = build(P, arg("--mood"), float(arg("--music-db", -17)), float(arg("--sfx-db", -9)), float(arg("--amb-db", -23)))
        loudness(raw, os.path.join(P, "work", "mix.wav"))
        if cmd == "audio": return
    if cmd == "listen":
        src = os.path.join(P, "work", "mix.wav"); dst = os.path.join(P, "work", "listen.mp3")
        a = float(arg("--from", 0)); b = arg("--to"); cmd_ = ["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-i", src]
        if b: cmd_ += ["-t", str(float(b) - a)]
        import subprocess; subprocess.run(cmd_ + ["-c:a", "libmp3lame", "-b:a", "192k", dst], check=True); print("listen ->", dst); return
    if cmd in ("final", "all"):
        from .audio import mux
        story = json.load(open(os.path.join(P, "story.json"), encoding="utf-8"))
        fo = mux(P, arg("--title", story.get("title", "final")))
        from .vostamp import stamp as _stamp  # 9. 12. (audit #2): 720p review copy -> <slug>_vo<sha>_<commit>_720p.mp4 with VO:<sha> burned in
        _stamp(fo, P, os.environ.get("RM_RES", "1080")); return
    if cmd not in ("all",): print(__doc__)


if __name__ == "__main__":
    main()
