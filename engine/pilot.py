"""Pilot (8 Dec 2026, INSTRUKCE Process step 6, approval A3): `animatic <P> --keys` = a moving clip of the key shots with their voice.

keys.json (story.json format, <= 12 shots from the shot list, "s" = sentence numbers of the LOCKED script) becomes a scratch
project P/work/pilot:
  - only the key shots' sentences are kept: their voice is cut out of voice.* and joined with GAP s of silence,
  - timing.json and script.txt are rebuilt for those sentences (renumbered 0..n-1, times shifted),
  - the shots' "s" and the characters' "talk" lists are renumbered; cue words ("at", "from") still match because the words are the same,
  - every other project file is linked in.
The normal animatic then runs on the scratch project; __main__ copies its out/animatic.mp4 to P/out/pilot.mp4.
A pilot longer than MAX_S seconds is refused (fewer or shorter key shots).
"""
import json, os, shutil, subprocess, wave

GAP = .45      # silence between two key shots' voice pieces
PAD = .12      # voice kept before the first / after the last word of a piece
MAX_S = 60.0   # RM_SIXSTEP_OLD=1 only; normally gates.json pilot.max_s (45 s), next line
if __import__("os").environ.get("RM_SIXSTEP_OLD") != "1":  # 9. 12. (audit): 45 s = the hook + 20 s of the climax, gates.json pilot.max_s
    try: MAX_S = float(__import__("json").load(open(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__))), "comradeyou", "gates.json"))).get("pilot", {}).get("max_s", MAX_S))
    except Exception: pass
MAX_SHOTS = 12
SR = 48000


def _rng(s):
    if s is None: return None
    if isinstance(s, int): return (s, s)
    return (int(s[0]), int(s[-1]))


def make(P):
    from .render import voice_path
    kp = os.path.join(P, "keys.json")
    if not os.path.exists(kp): raise SystemExit("animatic --keys needs keys.json - `python3 -m engine build <P> --keys <IDs>` (<= 12 key shots)")
    from .recipes import keys_ok as _kok  # 12. 12. (Fable grammar task 3): keys.json only from `build --keys`
    _ok, _why = _kok(P)
    if not _ok: raise SystemExit("animatic --keys: " + _why)
    keys = json.load(open(kp, encoding="utf-8")); keys.pop("_built", None); shots = keys.get("shots", [])
    if not shots: raise SystemExit("keys.json has no shots")
    if len(shots) > MAX_SHOTS: raise SystemExit(f"keys.json: {len(shots)} shots, at most {MAX_SHOTS} key shots")
    T = json.load(open(os.path.join(P, "timing.json"), encoding="utf-8")); S = {s["i"]: s for s in T["sentences"]}
    # pieces of voice: one per spoken key shot (its sentence range), in shot order
    pieces, seen = [], set()
    for k, sh in enumerate(shots):
        r = _rng(sh.get("s"))
        if r is None: continue
        ids = list(range(r[0], r[1] + 1))
        bad = [i for i in ids if i not in S]
        if bad: raise SystemExit(f"keys.json shot {k}: sentence {bad[0]} is not in timing.json (0-{len(S) - 1})")
        new = [i for i in ids if i not in seen]
        if new != ids and new: raise SystemExit(f"keys.json shot {k}: sentences {ids[0]}-{ids[-1]} overlap an earlier key shot")
        if not new: continue  # same sentences as the previous key shot ("from" cut inside a sentence): shares its piece
        seen.update(ids); pieces.append(ids)
    if not pieces: raise SystemExit("keys.json: no key shot has sentences (\"s\")")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", voice_path(P), "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    import numpy as np
    vx = np.frombuffer(raw, dtype=np.int16); out, sents, remap, t = [], [], {}, 0.0
    for n, ids in enumerate(pieces):
        a = max(0.0, S[ids[0]]["start"] - PAD); b = min(len(vx) / SR, S[ids[-1]]["end"] + PAD)
        if n: out.append(np.zeros(int(GAP * SR), np.int16)); t += GAP
        seg = vx[int(a * SR):int(b * SR)]; out.append(seg); sh = t - a
        for i in ids:
            s = S[i]; j = len(sents); remap[i] = j
            sents.append(dict(s, i=j, start=round(s["start"] + sh, 3), end=round(s["end"] + sh, 3),
                              words=[dict(w, t=round(w["t"] + sh, 3)) for w in s.get("words", [])]))
        t += len(seg) / SR
    holds = sum(float(sh.get("hold", 1.6)) for sh in shots if _rng(sh.get("s")) is None)
    if t + holds > MAX_S: raise SystemExit(f"pilot would be {t + holds:.0f} s (max {MAX_S:.0f} s): fewer or shorter key shots in keys.json")
    K = os.path.join(P, "work", "pilot"); shutil.rmtree(K, ignore_errors=True); os.makedirs(K)
    skip = {"story.json", "work", "out", "keys.json", "stav.json", "timing.json", "script.txt"}
    for f in os.listdir(P):
        if f in skip or f.lower().startswith(("voice.", "voiceover.")): continue
        os.symlink(os.path.join(P, f), os.path.join(K, f))
    with wave.open(os.path.join(K, "voice.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(np.concatenate(out).tobytes())
    json.dump(dict(duration=round(t, 3), sentences=sents, pilot_of=[i for ids in pieces for i in ids]),
              open(os.path.join(K, "timing.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    open(os.path.join(K, "script.txt"), "w", encoding="utf-8").write("\n".join(s["text"] for s in sents) + "\n")
    st = json.loads(json.dumps(keys))
    for sh in st["shots"]:
        r = _rng(sh.get("s"))
        if r is not None: sh["s"] = [remap[r[0]], remap[r[1]]]
        if isinstance(sh.get("talk"), list): sh["talk"] = [remap[i] for i in sh["talk"] if i in remap]
        for c in sh.get("chars", []) or []:
            if isinstance(c.get("talk"), list): c["talk"] = [remap[i] for i in c["talk"] if i in remap]
    json.dump(st, open(os.path.join(K, "story.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"pilot: {len(shots)} key shots, {len(sents)} sentences, {t:.1f} s of voice" + (f" + {holds:.1f} s of holds" if holds else "") + f" -> {K}")
    return K
