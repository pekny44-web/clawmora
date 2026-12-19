"""Mental Tips helpers: stretch the pauses of a guided breathing exercise, and check a finished video.

  breath <P> --sents 132-145 [--count 1.0] [--in 3.0] [--out 4.5] [--hold 3.0] [--after 136:3,137:5]
     TTS counts too fast ("one two three four" in 1.8 s). Spreads the counting words in those sentences to
     --count seconds apart, and after each sentence adds a pause by its last instruction (breathe in / out / hold).
     The original voice is kept in <P>/orig/ (re-running always starts from it). Run `align` again afterwards.
  check <P> [--file out.mp4]
     Final check: resolution, fps, length (story.json format -> gates.json script.<format>.duration_s, upper end + 12 s
     What Happened Next card; RM_CHECKLEN_OLD=1 or no format = old 8:10-8:40), size (over 370 MB: two-pass encode to RM_MAX_MB, default 360), BT.709,
     loudness -14 LUFS / true peak -1 dB, SSML in the voice text, title <= 60 characters, empty/flat screen
     longer than 1.5 s outside chapter cards, and 8 frames at key moments into P/work/check_*.jpg.
"""
import json, os, re, shutil, subprocess
import numpy as np

COUNT = {'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten'}


def _rng(s):
    out = []
    for part in s.split(','):
        a, _, b = part.partition('-'); out += list(range(int(a), int(b or a) + 1))
    return out


def breath(P, sents, count=1.0, t_in=3.0, t_out=4.5, t_hold=3.0, after=None):
    import soundfile as sf
    from .render import voice_path
    vp = voice_path(P); od = os.path.join(P, 'orig'); os.makedirs(od, exist_ok=True)
    if not os.path.exists(os.path.join(od, 'timing.json')):  # first run: keep the original voice + its timing
        shutil.copy(vp, os.path.join(od, os.path.basename(vp))); shutil.copy(os.path.join(P, 'timing.json'), os.path.join(od, 'timing.json'))
    orig = next(os.path.join(od, f) for f in os.listdir(od) if f.lower().startswith(('voice.', 'voiceover.')))
    T = json.load(open(os.path.join(od, 'timing.json'))); S = {s['i']: s for s in T['sentences']}
    a, sr = sf.read(orig); ins = []; report = []
    for i in sents:
        if i not in S: continue
        w = S[i]['words']
        for k in range(1, len(w)):
            if w[k]['n'] in COUNT and w[k - 1]['n'] in COUNT | {'in', 'out', 'hold', 'breathe'}:
                g = w[k]['t'] - w[k - 1]['t']
                if g < count: ins.append((w[k]['t'] - .06, count - g))
        txt = S[i]['text'].lower(); last = None
        for m in re.finditer(r"\b(in|out|hold)\b", txt): last = m.group(1)
        d = dict(in_=t_in, out=t_out, hold=t_hold).get('in_' if last == 'in' else last) if last else None
        if after and i in after: d = after[i]
        if d and i + 1 in S:
            nxt = S[i + 1]['start']; e = S[i]['end']; cut = (e + nxt) / 2 if nxt > e else e + .02
            ins.append((cut, d)); report.append(f"{i}:{last or 'set'}+{d:g}s")
    if not ins: raise SystemExit("nothing to stretch in those sentences (check --sents)")
    ins.sort(); out = []; prev = 0
    for t, d in ins:
        n = int(t * sr); out.append(a[prev:n]); out.append(np.zeros((int(d * sr),) + a.shape[1:])); prev = n
    out.append(a[prev:]); b = np.concatenate(out)
    for f in os.listdir(P):
        if f.lower().startswith(('voice.', 'voiceover.')): os.remove(os.path.join(P, f))
    sf.write(os.path.join(P, 'voice.wav'), b, sr)
    print(f"added {sum(d for _, d in ins):.1f} s ({len(ins)} pauses: {', '.join(report)}) -> voice.wav {len(b) / sr:.1f} s")
    print("now run: python3 -m engine align", P)


def _probe(f):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height,r_frame_rate:format=duration,size',
                        '-of', 'json', f], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _limits(P, f, dur):
    """29. 11.: the channel's mechanical limits (project instructions): length 8:10-8:40, no <break> / SSML in the voice text,
    title <= 60 characters, BT.709 colour, loudness -14 LUFS / true peak <= -1 dB. Prints a PROBLEM line for each miss."""
    ok = True
    def bad(msg):
        nonlocal ok; ok = False; print("  PROBLEM: " + msg)
    win = None  # 11. 12. (his "ano" 05:33): window per format from gates.json; RM_CHECKLEN_OLD=1 = old fixed 8:10-8:40
    if os.environ.get("RM_CHECKLEN_OLD") != "1":
        try:
            fmt = json.load(open(os.path.join(P, "story.json"), encoding="utf-8")).get("format", "").lower()
            from .chpaths import channel_file as _chf
            g = json.load(open(_chf("gates.json", P), encoding="utf-8"))
            lo, hi = g["script"][fmt]["duration_s"]; win = (lo, hi + 12, fmt.upper())  # + the <=12 s What Happened Next card (INSTRUKCE Tone)
        except Exception:
            win = None
    mm = lambda x: f"{int(x // 60)}:{int(x % 60):02d}"
    if win:
        if not win[0] <= dur <= win[1]: bad(f"length {int(dur // 60)}:{dur % 60:04.1f} is outside {mm(win[0])}-{mm(win[1])} ({win[2]}, gates.json)")
        else: print(f"  length: inside {mm(win[0])}-{mm(win[1])} ({win[2]})")
    elif dur > 300:
        if not 490 <= dur <= 520: bad(f"length {int(dur // 60)}:{dur % 60:04.1f} is outside 8:10-8:40 (mid-roll ads from 8:00, channel target)")
        else: print("  length: inside 8:10-8:40")
    for nm in ("script.txt", "vo.txt", "VO.txt"):
        p = os.path.join(P, nm)
        if os.path.exists(p):
            tx = open(p, encoding="utf-8").read(); m = re.search(r"<\s*(break|speak|prosody|emphasis|phoneme|say-as)\b[^>]*>", tx, re.I)
            if m: bad(f"{nm} contains SSML '{m.group(0)}' (ElevenLabs reads it aloud)")
            dg = re.findall(r"\b\d+\b", tx)
            if dg: print(f"  NOTE: {nm} has digits ({', '.join(dg[:5])}): numbers in words keep the voice / script match exact")
    try:
        st = json.load(open(os.path.join(P, "story.json"), encoding="utf-8")); tt = st.get("title", "")
        if tt and len(tt) > 60: bad(f"title has {len(tt)} characters (max 60): {tt}")
        elif tt: print(f"  title: {len(tt)} characters")
    except Exception: pass
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=color_space,color_primaries,color_transfer',
                        '-of', 'json', f], capture_output=True, text=True)
    cs = (json.loads(r.stdout or '{}').get('streams') or [{}])[0]
    if cs.get('color_space') != 'bt709': bad(f"video is not tagged BT.709 (color_space={cs.get('color_space', 'none')}): colours shift on YouTube; render with rm8+")
    else: print("  colour: BT.709")
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', f, '-map', '0:a:0', '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                       capture_output=True, text=True)
    I = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr); TP = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r.stderr)
    if I:
        li, tp = float(I[-1]), float(TP[-1]) if TP else None
        msg = f"loudness {li:.1f} LUFS" + (f", true peak {tp:.1f} dB" if tp is not None else "")
        if abs(li + 14) > 1 or (tp is not None and tp > -1): bad(msg + " (target -14 LUFS +-1, true peak <= -1 dB)")
        else: print("  " + msg)
    return ok


def check(P, f=None):
    out = os.path.join(P, 'out')
    if not f:
        c = [os.path.join(out, x) for x in os.listdir(out) if x.endswith('.mp4') and not x.endswith('_big.mp4')] if os.path.isdir(out) else []
        if not c: raise SystemExit("no MP4 in P/out (run final first)")
        f = max(c, key=os.path.getmtime)
    j = _probe(f); v = next(s for s in j['streams'] if s['codec_type'] == 'video'); dur = float(j['format']['duration'])
    size = int(j['format']['size']) / 1e6; ok = True
    fps = eval(v['r_frame_rate']); print(f"file: {os.path.basename(f)}\n  {v['width']}x{v['height']} @ {fps:g} fps, {int(dur // 60)}:{dur % 60:04.1f}, {size:.0f} MB")
    if not any(s['codec_type'] == 'audio' for s in j['streams']): print("  PROBLEM: no audio track"); ok = False
    lim = float(os.environ.get("RM_MAX_MB", "360"))
    if size > 370 or (size > lim and os.environ.get("RM_FIT") == "1"):  # 29. 11.: target size instead of crf 23 at 200 MB (that cost quality for no reason)
        from .audio import fit_size
        size = fit_size(f, lim)
    print(f"  size: {size:.0f} MB (limit 370)")
    ok = _limits(P, f, dur) and ok
    titles = []
    try:
        from .render import setup, _G
        setup(P); titles = [(s['t0'], s['t1']) for s in _G['tl'].shots if s['spec'].get('kind') == 'title']
        keys = [(s['t0'] + s['t1']) / 2 for s in _G['tl'].shots]
    except Exception: keys = []
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-vf', 'fps=10,scale=96:54,format=gray', '-f', 'rawvideo', '-'],
                         capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, 54, 96)[:, 10:44, 16:80].astype(np.float32)
    flat = fr.reshape(len(fr), -1).std(1) < 6; runs = []; k = 0
    if os.environ.get("RM_FLATEDGE_OLD") != "1" and flat.any():  # 18 Dec 2026 (tempelhof78 17 Dec: pale paper maps with borders and
        # names flagged as empty at std < 6): a frame is flat only if it also has almost no drawn line (Canny edges < 1 %, 192x108)
        import cv2
        r2 = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-vf', 'fps=10,scale=192:108,format=gray', '-f', 'rawvideo', '-'], capture_output=True, check=True).stdout
        g2 = np.frombuffer(r2, np.uint8).reshape(-1, 108, 192)[:, 20:88, 32:160]
        for i in np.flatnonzero(flat[:len(g2)]): flat[i] = (cv2.Canny(np.ascontiguousarray(g2[i]), 40, 100) > 0).mean() < .01
    while k < len(flat):
        if flat[k]:
            e = k
            while e < len(flat) and flat[e]: e += 1
            a, b = k / 10, e / 10
            if b - a > 1.5 and not any(t0 - .3 <= a and b <= t1 + .3 for t0, t1 in titles): runs.append((a, b))
            k = e
        else: k += 1
    if runs: ok = False; print("  PROBLEM: flat/empty screen > 1.5 s at " + ", ".join(f"{a:.1f}-{b:.1f}s" for a, b in runs))
    else: print("  empty screen: none longer than 1.5 s (chapter cards excluded)")
    if os.environ.get("RM_HEADTAIL_OLD") != "1" and len(fr) > 12:  # 9. 12. (Fable §6 item 12): head and tail of the file
        mv0 = float(np.abs(fr[1:6] - fr[:5]).mean(axis=(1, 2)).max())  # the first half second: does anything move?
        if fr[0].mean() < 8 or mv0 < .15: ok = False; print(f"  PROBLEM: the first frame is {'black' if fr[0].mean() < 8 else 'a still picture'} (first 0.5 s move {mv0:.2f}) - open on moving picture")
        else: print(f"  head: moving picture from the first frame (first 0.5 s move {mv0:.2f})")
        l1, l0 = float(fr[-1].mean()), float(fr[-11].mean())
        if l1 > 12 and l1 > .5 * l0: ok = False; print(f"  PROBLEM: the picture does not fade at the end (last frame {l1:.0f}, 1 s before {l0:.0f}) - fade the last second")
        else: print(f"  tail: picture fades (last frame {l1:.0f}, 1 s before {l0:.0f})")
        try:
            a_ = subprocess.run(['ffmpeg', '-v', 'error', '-sseof', '-2', '-i', f, '-map', '0:a:0', '-ac', '1', '-ar', '8000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
            a_ = np.frombuffer(a_, np.float32)
            if len(a_) > 800:
                db = lambda x: 20 * np.log10(np.sqrt(np.mean(x.astype(np.float64) ** 2)) + 1e-9); e_, b_ = db(a_[-400:]), db(a_)
                if e_ > -45 and e_ > b_ - 20: ok = False; print(f"  PROBLEM: the sound is cut at the end (last 50 ms {e_:.0f} dBFS, last 2 s {b_:.0f}) - let the tail ring out or fade it")
                else: print(f"  tail: sound ends cleanly (last 50 ms {e_:.0f} dBFS)")
        except Exception as e_: print(f"  tail sound not measured ({type(e_).__name__})")
    pts = sorted(keys, key=lambda t: t)[::max(1, len(keys) // 8)][:8] if keys else [dur * q for q in (.05, .2, .35, .5, .65, .8, .9, .98)]
    for i, t in enumerate(pts):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{t:.2f}', '-i', f, '-frames:v', '1', '-vf', 'scale=640:-2',
                        os.path.join(P, 'work', f'check_{i}.jpg')], check=True)
    print(f"  {len(pts)} frames -> {os.path.join(P, 'work')}/check_*.jpg")
    print("CHECK OK" if ok else "CHECK FOUND PROBLEMS"); return ok


# ---------------------------------------------------------------- quality lint (run by `plan`)
WORLD_KINDS = ("wide", "dialogue", "walk", "closeup", "crowd")
SCREENS = {"phone", "laptop"}


def lint(story, tl, built):
    """Channel rules checked before rendering. built: {shot index: Shot}. Returns a list of warnings."""
    from .kit import text_w, W, head_cy
    out = []; allow = story.get("allow_phone"); prev_kind = None; act = 0; act_sets = {}
    cp6_ = story.get("camera") if isinstance(story.get("camera"), dict) else {}  # 3. 12. (P6): shot length limits and the static default come from the story's camera profile
    own6_ = any(k in cp6_ for k in ("shot_min", "hook_min", "shot_max")); mn6_ = float(cp6_.get("shot_min", 3.9)); mx6_ = float(cp6_.get("shot_max", 10.5))
    hk6_ = min(mn6_, float(cp6_.get("hook_min", 1.9))); static6_ = cp6_.get("auto_push") is False
    from .camx import is_static as _st6
    for i, s in enumerate(tl.shots):
        sp = s["spec"]; kind = sp.get("kind", "wide"); kind = "wide" if kind == "dialogue" else kind; d = s["t1"] - s["t0"]; sh = built.get(i)
        if kind == "title":
            act += 1; prev_kind = None; continue
        if kind == "clock" and sp.get("s") is None: prev_kind = None; continue  # silent time card = like a chapter card
        hook = s["t0"] < HOOK_S  # cold open: faster cuts are allowed (2-10 s)
        lo6_ = hk6_ if hook else mn6_; long6_ = d > mx6_ and not (static6_ and sp.get("hold"))  # (a marked hold may run long in a static-default profile: waiting, silence)
        if not sp.get("polaroid") and (d < lo6_ - 1e-9 or long6_):
            out.append(f"shot {i}: {d:.1f} s (camera profile {lo6_:g}-{mx6_:g} s per shot)" if own6_ else f"shot {i}: {d:.1f} s (channel rule {'2' if hook else '4'}-10 s per shot)")
        if kind == prev_kind and kind not in ("list", "art") and not sp.get("repeat"): out.append(f"shot {i}: same kind '{kind}' as the shot before")  # 3. 12. (P6): "repeat": true = a deliberate repetition (ritual, time passing)
        prev_kind = kind
        if kind in ("wide", "closeup") and d > 3.0 and story.get("look") == "period":  # 28. 11.: no static scenes (Behind the Curtain)
            chs = sp.get("chars", []); moving = any(c.get(k) for c in chs for k in ("acts", "walk", "enter", "exit", "sit_down", "stand_up", "beats"))
            moving = moving or bool(sp.get("beats")) or any(p.get("drive") or p.get("approach") for p in sp.get("props", [])) or (bool(sp.get("cam")) and not (static6_ and _st6(sp.get("cam"))))  # (P6: a locked-off "cam" is not an action)
            moving = moving or any(c.get("pose") in ("cup", "pat") for c in chs) or (kind == "closeup" and sp.get("beats"))
            moving = moving or bool(tl.inserts_of(i))  # 3. 12. (P2): a cutaway inside the shot is a visual change
            if static6_:  # 3. 12. (P6): static default - a marked hold is allowed
                if not moving and not sp.get("hold"): out.append(f"shot {i}: {d:.1f} s with no action (give a character something to do: acts / walk / sit_down / a beat, or mark a deliberate hold \"hold\": true)")
            elif not moving: out.append(f"shot {i}: {d:.1f} s with no action (give a character something to do: acts / walk / sit_down / a beat, or move the camera)")
        for L in sp.get("labels", []):
            n = len(L.get("text", "").split())
            if n > 4: out.append(f"shot {i}: label '{L['text']}' has {n} words (max 4)")
        icons = {p.get("icon") for p in sp.get("props", [])} | {c.get("name") for c in sp.get("icons", [])} | {it.get("type") for it in sp.get("items", [])}
        icons |= {c.get("holding") for c in sp.get("chars", [])}
        if not allow and icons & SCREENS: out.append(f"shot {i}: phone/laptop in the picture (set \"allow_phone\": true only when the user allowed it)")
        if sp.get("set") == "office" and sp.get("era", "modern") == "modern" and kind in WORLD_KINDS and not allow:
            out.append(f"shot {i}: office has a monitor; use \"era\": \"clean\"")
        if kind in WORLD_KINDS and sp.get("set"):  # time-of-day continuity of one place inside an act
            k_ = (act, sp["set"]); tm = sp.get("time", "night")
            if k_ in act_sets and act_sets[k_] != tm: out.append(f"shot {i}: '{sp['set']}' is '{tm}' but '{act_sets[k_]}' earlier in this act")
            act_sets.setdefault(k_, tm)
        if not sh: continue
        for a in sh.actors:  # framing: characters cut by the frame edge (not while walking in/out)
            if a.walk or a.enter or a.exit or kind == "closeup": continue
            half = 110 * a.s
            ent_ = any(isinstance(g_, dict) and g_.get("enter") is not None for g_ in (a.d.get("acts") or [])[:1])  # 9. 12.: starts off screen on purpose (walk_in / across)
            if a.d.get('ride') is None and not ent_ and (a.x - half < 0 or a.x + half > W): out.append(f"shot {i}: '{a.d['id']}' is cut by the frame edge (x={a.x:.0f})")
        for L in getattr(sh, "labels", []):  # labels over faces
            x = L.get("x", sh.label_x()); size = L.get("size", 120); w = min(text_w(L["text"], size), 1500); y = L["y"]
            box = (x - w / 2 - 20, y - size, x + w / 2 + 20, y + size * .3)
            for a in sh.actors:
                hx, hy = a.head; r = 80 * a.s * (.75 if a.look.get("rig", "v2") != "v1" else 1.0)
                if box[0] < hx + r and box[2] > hx - r and box[1] < hy + r and box[3] > hy - r:
                    out.append(f"shot {i}: label '{L['text']}' covers {a.d['id']}'s face"); break
    from . import camx as _CX  # 3. 12. (P3): camera profile - hand-held only in fear / POV, big moves counted
    cp_ = story.get("camera") or {}
    for i, s in enumerate(tl.shots):
        cm = s["spec"].get("cam") or {}
        if not isinstance(cm, dict) or not cm.get("handheld"): continue
        if cp_.get("handheld") is False: out.append(f"shot {i}: hand-held camera, but the story's camera profile forbids it"); continue
        if s["spec"].get("kind") != "pov" and s["spec"].get("mode") not in ("fear", "pov", "chaos", "dream"):
            out.append(f"shot {i}: hand-held camera only in fear / POV shots (mark the shot \"mode\": \"fear\" or use kind pov)")
    lim_ = cp_.get("big_moves", 3 if story.get("look") == "period" else None); bm_ = _CX.big_moves(story, tl)
    if lim_ is not None and len(bm_) > int(lim_):
        out.append(f"camera: {len(bm_)} big moves (profile max {lim_}, turning points only): " + ", ".join(f"shot {k} {w}" for k, w in bm_))
    if story.get("look") == "period" and "multiplane" not in story and not any(x["spec"].get("kind") == "art" for x in tl.shots):  # 3. 12. (P5): kamera-strih-efekty par. 3 - never one flat plate
        out.append("camera: no \"multiplane\" in story.json - set \"multiplane\": true (sky / window views lag the room on camera moves)")
    from . import shots as _SHm
    for i, sh in sorted(built.items()):
        if story.get("multiplane") and sh is not None and sh.kind in ("wide", "walk", "dialogue") and getattr(sh, "setname", None) \
                and sh.setname not in ("void", "black", "map") and getattr(sh, "far", None) is None and type(sh).world is _SHm.Shot.world:
            out.append(f"shot {i}: set '{sh.setname}' has no far plane (no window / sky found) - multiplane moves nothing here; "
                       "outdoor sets need MP_.far_end(c) after their sky + far houses")
    from .progress import lint as progress_lint
    from .belief import lint as belief_lint
    from .art import lint as art_lint  # 4. 12. (P9): art shots - plates, items, scale, archive license
    from .mapx import lint as map_lint  # 3. 12. (P4): maps max 3 labels / 1 move / hold >= 3 s / big -> small; charts zero baseline + source
    return out + names_lint(story, tl, built) + rhythm_lint(story, tl, built) + progress_lint(story, tl, built) + belief_lint(story, tl) + map_lint(story, tl) + art_lint(story, tl)


HOOK_S = 15.0      # the cold open
HOOK_GAP = 3.5     # max seconds without a visual change inside the cold open
RHYTHM_GAP = 30.0  # max seconds without a pattern interrupt in the rest of the video
GRAPHIC_KINDS = ("icon", "list", "counter", "versus", "chart", "table", "map", "board", "chain", "progress", "clock", "split", "paper_map", "plan_chart")  # 3. 12. (P4): + paper_map, plan_chart
QUIET_SFX = ("steps", "steps_n")


def rhythm_lint(story, tl, built):
    """Retention rhythm (Mental Tips, 25. 11. 2026).
    Cold open (first 15 s): a visual change at least every ~3 s (cut, label, icon pop, thought, camera push...).
    Rest: a pattern interrupt at least every 30 s = a switch between world and graphics shots, a chapter card, a pop /
    label / sound accent, a camera push, freeze, ripple, thought stream, interaction, lights or eyelids.
    "rhythm": false in the story switches the check off; "rhythm_gap": 40 changes the limit."""
    if story.get("rhythm") is False: return []
    gap_max = float(story.get("rhythm_gap", RHYTHM_GAP)); out = []
    cuts, accents = [0.0], [0.0]; prev_fam = None
    for i, s in enumerate(tl.shots):
        sp = s["spec"]; kind = sp.get("kind", "wide"); t0, t1 = s["t0"], s["t1"]; sh = built.get(i)
        fam = "card" if kind == "title" or (kind == "clock" and sp.get("s") is None) else "gfx" if kind in GRAPHIC_KINDS else "world"
        cuts.append(t0)
        for d_ in tl.inserts_of(i): cuts += [d_["t0"], d_["t1"]]; accents.append(d_["t0"])  # 3. 12. (P2): cut to an insert and back
        if fam == "card" or fam != prev_fam: accents.append(t0)
        prev_fam = fam
        cue = (lambda at, d=.3: sh.cue(at, d)) if sh else (lambda at, d=.3: t0 + d * (t1 - t0))
        if sh:
            for n, t in sh.sfx_events():
                if n not in QUIET_SFX and t0 - .05 <= t <= t1 + .05: accents.append(t)
        mv = (sp.get("cam") or {}).get("move")
        if mv: accents.append(t0 + .4 * (t1 - t0) if mv in ("push_face", "push") else t0)
        for key in ("freeze", "ripple", "lights_off", "lights_on", "eyelids", "breath_guide"):
            v = sp.get(key)
            if v: accents.append(cue(v.get("at") if isinstance(v, dict) else None, .2))
        for th in sp.get("thoughts", []): accents.append(cue(th.get("at"), .2))
        if sp.get("stream"): accents.append(cue(sp["stream"].get("at"), .2))
        for it in sp.get("interact", []): accents.append(cue(it.get("at"), .4))
        for L in sp.get("labels", []): accents.append(cue(L.get("at"), .25))
        if kind == "paper_map":  # 3. 12. (P4): a map's zoom, its names and its drawn line are visual changes
            for v in (sp.get("views") or [])[1:]: accents.append(cue(v.get("at"), .5))
            for L in sp.get("names", []): accents.append(cue(L.get("at") if not isinstance(L.get("at"), list) else None, .15))
            if isinstance(sp.get("move"), dict): accents.append(cue(sp["move"].get("at"), .3))
        if kind == "plan_chart": accents += [cue((sp.get("chart") or {}).get("at"), .1), cue((sp.get("chart") or {}).get("real_at"), .5)]
    end = tl.duration
    hook = sorted(t for t in cuts + accents if t <= HOOK_S) + [min(HOOK_S, end)]
    for a, b in zip(hook, hook[1:]):
        if b - a > HOOK_GAP:
            out.append(f"rhythm: cold open has {b - a:.1f} s without a visual change ({a:.1f}-{b:.1f} s); aim for a change every 2-3 s in the first {HOOK_S:.0f} s (shorter shot, label, icon pop, thought, push)")
    acc = sorted(set(round(t, 2) for t in accents if t >= 0)) + [end]
    for a, b in zip(acc, acc[1:]):
        if b - a > gap_max and b > HOOK_S:
            ks = [s["k"] for s in tl.shots if s["t1"] > a and s["t0"] < b]
            out.append(f"rhythm: {b - a:.0f} s without a pattern interrupt ({a:.0f}-{b:.0f} s, shots {ks[0]}-{ks[-1]}); add a graphic shot, a label pop, a push_face, a thought or a reaction cut")
    return out


def sh_set_day(sp, story):
    return sp.get("time", "day") in ("day", "noon", "afternoon", "morning") and sp.get("kind", "wide") in ("wide", "walk", "closeup")


def names_lint(story, tl, built):
    """Typos that would only crash (or silently fall back) at render time: unknown kinds, sets, icons, poses, emotions,
    presets, grades, transitions, cast ids, clock times; eyelids that leave the screen black too long."""
    from .shots import KINDS, PRESETS
    from .sets import SETS
    from .props import ICONS
    from .kit import POSES, EMOTIONS, GRADES
    from .channel import WARN as CAST_WARN
    out = [f"story: {w}" for w in CAST_WARN]; cast = story.get("cast", {})
    for key, ent in cast.items():  # 11. 12.: a hat on a charfmt figure is silently ignored - the charfmt path (engine/charfmt.py) never reads "hat"; hats are drawn only by the old rig (engine/kit.py)
        from . import hair3d as _H3
        hats_ = [k_ for k_ in _H3.data().get("hat", {}) if not k_.startswith("_")]  # 12. 12.: charfmt hats (engine/data/hairs.json "hat")
        if isinstance(ent, dict) and ent.get("char") and ((ent.get("hat") is not None and (ent.get("hat") not in hats_ or os.environ.get("RM_CHARHAT_OLD") == "1")) or ent.get("hat_col") is not None):
            out.append(f"cast '{key}': 'hat' {ent.get('hat')!r} is ignored on a charfmt figure (char '{ent.get('char')}') - charfmt hats: {', '.join(hats_)}; colour with colors.hat / hat2, not hat_col")

    def chk(i, what, v, ok):
        if v is not None and v not in ok: out.append(f"shot {i}: unknown {what} '{v}'")

    def chars(i, sp):
        for ch in sp.get("chars", []):
            if ch.get("id") not in cast: out.append(f"shot {i}: character '{ch.get('id')}' is not in the cast")
            chk(i, "pose", ch.get("pose"), POSES); chk(i, "emotion", ch.get("emotion"), EMOTIONS); chk(i, "preset", ch.get("preset"), PRESETS)
            if isinstance(ch.get("sit"), str): chk(i, "sit", ch.get("sit"), {"cross": 1, "knees": 1})
            if isinstance(ch.get("in_bed"), str): chk(i, "in_bed", ch.get("in_bed"), {"side": 1})
            chk(i, "icon (holding)", ch.get("holding"), ICONS)
            for b in ch.get("beats", []): chk(i, "pose", b.get("pose"), POSES); chk(i, "emotion", b.get("emotion"), EMOTIONS)
        for b in sp.get("beats", []): chk(i, "pose", b.get("pose"), POSES); chk(i, "emotion", b.get("emotion"), EMOTIONS)
        if sp.get("who") and sp.get("who") not in cast: out.append(f"shot {i}: 'who' '{sp['who']}' is not in the cast")
        for p in sp.get("props", []): chk(i, "icon", p.get("icon"), ICONS)
        for it in sp.get("interact", []): chk(i, "icon (prop)", it.get("prop"), ICONS)
        if sp.get("kind") != "art": chk(i, "set", sp.get("set"), SETS)  # 4. 12. (P9): an art shot names a plate from assets.json, not a coded set
    for g in [story.get("grade")] + [g for _, g in story.get("grade_sections", [])]: 
        if g and g not in GRADES: out.append(f"story: unknown grade '{g}' ({', '.join(GRADES)})")
    for i, s in enumerate(tl.shots):
        sp = s["spec"]; kind = sp.get("kind", "wide")
        chk(i, "kind", kind, KINDS); chars(i, sp); chk(i, "grade", sp.get("grade"), GRADES)
        for d_ in tl.inserts_of(i) if hasattr(tl, "inserts_of") else []:  # 3. 12. (P2): inserts get the same name checks
            isp = d_["spec"]; lb = f"{i} insert {d_['label']}"; chk(lb, "kind", isp.get("kind"), KINDS); chars(lb, isp); chk(lb, "grade", isp.get("grade"), GRADES)
            for ic in isp.get("icons", []) or []: chk(lb, "icon", ic.get("name") if isinstance(ic, dict) else ic, ICONS)
            if isp.get("icon") and not isp.get("icons"): out.append(f"shot {lb}: \"icon\" is not a field of an icon shot - use \"icons\": [{{\"name\": \"{isp['icon']}\"}}]")
        if sp.get("trans") not in (None, "fade", "dip", "cut", "slow"): out.append(f"shot {i}: unknown trans '{sp['trans']}' (fade, dip, slow)")  # 1. 12. (v8): render knows "slow" (long dissolve) - the lint did not
        if kind == "closeup": chk(i, "emotion", sp.get("emotion"), EMOTIONS); chk(i, "pose", sp.get("pose"), POSES); chk(i, "preset", sp.get("preset"), PRESETS)
        for d in sp.get("icons", []): chk(i, "icon", d.get("name"), ICONS)
        chk(i, "icon", sp.get("icon"), ICONS); chk(i, "icon", (sp.get("compare") or {}).get("icon"), ICONS)
        for r in sp.get("rows", []) + ([{"steps": sp["steps"]}] if sp.get("steps") else []):
            for st in r.get("steps", []): chk(i, "icon", st.get("icon"), ICONS)
        for rw in sp.get("rewrites", []): chk(i, "icon", rw.get("icon"), ICONS)
        for side in ("left", "right"):
            if isinstance(sp.get(side), dict) and kind == "split": chars(i, sp[side])
        for key in ("clock",):
            cl = sp.get(key) if key in sp else None
            if kind == "clock": cl = {"clock": sp.get("clock", "9:00 AM"), "from": sp.get("from")}
            if cl:
                from .clock import parse_time
                for v in ([cl] if isinstance(cl, str) else [cl.get("clock", cl.get("time")), cl.get("from")]):
                    if v is None: continue
                    try: parse_time(v)
                    except ValueError as e: out.append(f"shot {i}: {e}")
        rp = sp.get("ripple")  # skia_fx
        if rp is not None and not (rp is True or rp in ("in", "out") or isinstance(rp, dict)): out.append(f"shot {i}: ripple must be true, \"in\", \"out\" or {{\"at\": word}}")
        if isinstance(rp, dict) and rp.get("mode") not in (None, "in", "out"): out.append(f"shot {i}: unknown ripple mode '{rp['mode']}' (in, out)")
        if sp.get("hatch") and sh_set_day(sp, story): out.append(f"shot {i}: hatch shows only in lamp-lit sets (dusk / night); this shot is daylight")
        bo = sp.get("boil", story.get("boil"))
        if bo not in (None, True, False) and not isinstance(bo, (int, float)): out.append(f"shot {i}: boil must be true, false or a number (px)")
        e = sp.get("eyelids"); sh = built.get(i)
        if e and sh is not None and "close" in e and "open" not in e:
            black = s["t1"] - (sh.cue(e["close"], .5) + float(e.get("dur", 1.2)))
            if black > 1.5 and float(e.get("max", 1.0)) >= .95:
                out.append(f"shot {i}: eyelids stay closed (black) {black:.1f} s at the end (max 1.5 s: close later, end the shot sooner or add \"open\")")
    return out
