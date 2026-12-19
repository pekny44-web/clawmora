#!/usr/bin/env python3
"""Kokoro voice for an episode (9 Dec 2026, Fable §6 items 1 + 11).

  python3 scripts/vo_kokoro.py comradeyou/episodes/<slug> [--voice V] [--by beat|sentence] [--speed 1.0] [--beat-gap 0.75] [--sent-gap 0.35]
  python3 scripts/vo_kokoro.py comradeyou/episodes/<slug> --beat N    (after the A2 lock: re-record beat N only, see below)

- script.txt: one sentence per line, a blank line between beats.
- comradeyou/say.json {"word": "respelling", ...} is applied ONLY to the text sent to the voice (whole words, case kept
  on the first letter); script.txt, subtitles and align keep the true spelling. Every word he hears wrong goes in once.
- Voice: comradeyou/gates.json voice.kokoro (one home, 9 Dec audit), brief.md 'Voice:' overrides it for one episode, --voice wins.
- --by beat (default since 9 Dec 22:22, audit 'Tunnel 57' + his "jedem podle auditu"): one Kokoro call per beat (the blank-line
  block, read in pieces of at most 3 sentences / 40 words since 9 Dec 23:55; RM_VO_BEATCHUNK_OLD=1 = the whole block
  in one read, which Kokoro splits itself at an uneven pace), so the voice carries the tension across sentences instead of the same rise and fall every 9 words; --beat-gap
  between beats. --by sentence (gates.json voice.by "sentence", or RM_VO_SENT_OLD=1) = the old one call per sentence with
  --sent-gap at the joins (his decision of 9 Dec morning), Kokoro's own silence kept (RM_VO_TRIM_OLD=1 = trimmed). A spoken count ("…: one, two, three, four, five.")
  is read one number per call and spliced with 0.25 s (13 Dec, b59; RM_VO_COUNT_OLD=1 = one read). Dramatic pauses are cut in the edit with place sound, not as silence here.
- --beat N (Fable §6 item 8, 9 Dec): one sentence changed after the voice lock. The whole beat N (counted from 1, beats are
  separated by blank lines) is re-recorded and fitted to its OLD length in voice.wav (padded with silence, or read up to
  1.15x faster; longer than that = refused), so every later time holds. voice.wav is kept as voice_prev.wav. Then: align,
  `plan` (cue words), and record his consent: `python3 -m engine approve <P> G2 --quote "<his words>" --waive "beat N re-recorded"`.
- Writes <P>/voice.wav (24 kHz mono). Then: `python3 -m engine align <P>`.
Model: kokoro-onnx with ~/kokoro/kokoro-v1.0.onnx + voices-v1.0.bin (GitHub release thewh1teagle/kokoro-onnx model-files-v1.0).
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _chpaths():  # 11. 12.: channel folders (engine/chpaths.py, standard library only, loaded without the engine package)
    import importlib.util as _u
    sp = _u.spec_from_file_location("chpaths", os.path.join(ROOT, "engine", "chpaths.py")); m = _u.module_from_spec(sp); sp.loader.exec_module(m); return m


def say_map(P=None):
    p = _chpaths().channel_file("say.json", P)
    try: return {k: v for k, v in json.load(open(p, encoding="utf-8")).items() if not k.startswith("_")}
    except Exception: return {}


def respell(text, m):
    for w, r in sorted(m.items(), key=lambda x: -len(x[0])):
        def sub(mo, r=r):
            s = mo.group(0); return (r[:1].upper() + r[1:]) if s[:1].isupper() else r
        text = re.sub(r"(?<!\w)" + re.escape(w) + r"(?!\w)", sub, text, flags=re.I)
    return text


def beats(script):
    out, cur = [], []
    for ln in script.splitlines():
        if ln.strip(): cur.append(ln.strip())
        elif cur: out.append(cur); cur = []
    if cur: out.append(cur)
    return out


MAX_SENT, MAX_WORDS = 3, 40  # 9 Dec 23:55 (his "každý beat četla jinak rychle"): one Kokoro read = at most 3 sentences / ~40 words


def phrases(b):
    """beat (list of sentences) -> reads. RM_VO_BEATCHUNK_OLD=1 = the whole beat in one read (Kokoro splits a long text
    on its own and reads every piece at another pace: Tunnel 57 blocks of 12-29 sentences went 180-221 wpm)."""
    if os.environ.get("RM_VO_BEATCHUNK_OLD") == "1": return [" ".join(b)]
    out, cur = [], []
    for s in b:
        if cur and (len(cur) >= MAX_SENT or len(" ".join(cur + [s]).split()) > MAX_WORDS): out.append(" ".join(cur)); cur = []
        cur.append(s)
    if cur: out.append(" ".join(cur))
    return out


NUMW = {"one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"}
COUNT_GAP_S = .25  # 13 Dec 22:41 (his "čísla si klidně namluv po jednom a poskladej za sebe", b59 sentence 36)


def count_parts(s):
    """'Dima counts them: one, two, three, four, five.' -> ['Dima counts them:', 'One.', 'Two.', ...]: a spoken count
    (lead + colon + 3+ number words) is read one number per Kokoro call, so every number lands on its own beat for
    the cut. The text in script.txt, subtitles and align stays as written. RM_VO_COUNT_OLD=1 = one read."""
    if os.environ.get("RM_VO_COUNT_OLD") == "1": return [s]
    m = re.match(r"^(.*?:)\s*((?:\w+,\s*){2,}\w+)\.$", s)
    if not m: return [s]
    items = [w.strip() for w in m.group(2).split(",")]
    if not all(w.lower() in NUMW for w in items): return [s]
    return [m.group(1)] + [w[:1].upper() + w[1:] + "." for w in items]


def _trim(y, sr):
    import numpy as np
    a = np.abs(y); th = max(a.max() * .02, 1e-4); idx = np.where(a > th)[0]
    if not len(idx): return y
    return y[max(0, idx[0] - int(.03 * sr)):idx[-1] + int(.06 * sr)]


def say(k, text, m, voice, speed):
    """one read at the given speed (no tempo tricks). By beat: its own leading/trailing silence trimmed so the gap is set
    here. By sentence (12 Dec, his "po větách"): Kokoro's own ~0.45 s of silence is kept, as Tunnel 57 was recorded on
    9 Dec (the trim of 10 Dec cut it to 0.23 s between sentences and the voice ran 7:43 instead of ~8:30);
    RM_VO_TRIM_OLD=1 = trim in every mode (10-12 Dec)."""
    import numpy as np
    y, sr = k.create(respell(text, m), voice=voice, speed=speed, lang="en-us"); y = y.astype(np.float32)
    if BY == "beat" or os.environ.get("RM_VO_TRIM_OLD") == "1": y = _trim(y, sr)
    return y, sr


def rebeat(P, N, k, m, voice, speed, sg):
    """re-record beat N (1-based) into the old span of voice.wav; -> the span (s)"""
    import numpy as np, soundfile as sf
    B = beats(open(os.path.join(P, "script.txt"), encoding="utf-8").read()); T = json.load(open(os.path.join(P, "timing.json"), encoding="utf-8"))["sentences"]
    if not 1 <= N <= len(B): raise SystemExit(f"beat {N}: script.txt has {len(B)} beats")
    if len(T) != sum(map(len, B)): raise SystemExit(f"timing.json has {len(T)} sentences, script.txt {sum(map(len, B))} lines - align the current voice first")
    i0 = sum(map(len, B[:N - 1])); i1 = i0 + len(B[N - 1]) - 1
    y0, sr = sf.read(os.path.join(P, "voice.wav"), dtype="float32")
    a = (T[i0 - 1]["end"] + T[i0]["start"]) / 2 if i0 else max(0.0, T[0]["start"] - .05)
    b = (T[i1]["end"] + T[i1 + 1]["start"]) / 2 if i1 + 1 < len(T) else min(len(y0) / sr, T[i1]["end"] + .3)
    lead = T[i0]["start"] - a; span = b - a
    for sp in (speed, None):
        parts = [np.zeros(int(lead * sr), np.float32)]
        chunks = phrases(B[N - 1]) if BY == "beat" else B[N - 1]
        for si, s in enumerate(chunks):
            if si: parts.append(np.zeros(int(sg * sr), np.float32))
            y, r_ = say(k, s, m, voice, sp or speed); parts.append(y)
        new = np.concatenate(parts); need = len(new) / sr
        if need <= span: break
        if sp is None or need / span > 1.15: raise SystemExit(f"beat {N}: the new read needs {need:.2f} s, the old span is {span:.2f} s (more than 1.15x) - shorten the sentence or re-record the whole voice")
        speed = speed * need / span * 1.01
    new = np.concatenate([new, np.zeros(int(span * sr) - len(new), np.float32)]) if len(new) < int(span * sr) else new[:int(span * sr)]
    if y0.ndim > 1: new = np.repeat(new[:, None], y0.shape[1], 1)
    os.replace(os.path.join(P, "voice.wav"), os.path.join(P, "voice_prev.wav"))
    out = np.concatenate([y0[:int(a * sr)], new, y0[int(a * sr) + len(new):]]); sf.write(os.path.join(P, "voice.wav"), out, sr)
    print(f"beat {N} (sentences {i0}-{i1}) re-recorded into {a:.2f}-{b:.2f} s ({span:.2f} s, speed {speed:.2f}); length {len(out) / sr:.2f} s = old {len(y0) / sr:.2f} s")
    print(f"next: `python3 -m engine align {P}`, `plan` (cue words), then his consent: approve {P} G2 --quote \"...\" --waive \"beat {N} re-recorded\"")


BY = "beat"


def conf(P):
    """voice name and mode: gates.json voice (one home) < brief.md 'Voice:' (this episode)."""
    try: g = json.load(open(_chpaths().channel_file("gates.json", P), encoding="utf-8")).get("voice", {})
    except Exception: g = {}
    v = g.get("kokoro", "af_nova"); by = g.get("by", "beat")
    try:
        for ln in open(os.path.join(P, "brief.md"), encoding="utf-8"):
            if re.match(r"\s*voice\s*:", ln, re.I): v = ln.split(":", 1)[1].strip().split()[0]; break
    except Exception: pass
    if os.environ.get("RM_VO_SENT_OLD") == "1": by = "sentence"
    return v, by, float(g.get("beat_gap_s", .75))


def main(a):
    P = a[0]; arg = lambda n, d: a[a.index(n) + 1] if n in a else d
    import numpy as np, soundfile as sf
    from kokoro_onnx import Kokoro
    home = os.path.expanduser(os.environ.get("RM_KOKORO", "~/kokoro"))
    k = Kokoro(os.path.join(home, "kokoro-v1.0.onnx"), os.path.join(home, "voices-v1.0.bin"))
    global BY
    v0, BY, bg0 = conf(P); BY = arg("--by", BY)
    m = say_map(P); voice = arg("--voice", v0); speed = float(arg("--speed", 1.0))
    bg, sg = float(arg("--beat-gap", bg0)), float(arg("--sent-gap", .35))
    if "--beat" in a: return rebeat(P, int(arg("--beat", 0)), k, m, voice, speed, sg)
    out, sr, n, reads = [], 24000, 0, 0
    for bi, b in enumerate(beats(open(os.path.join(P, "script.txt"), encoding="utf-8").read())):
        if bi: out.append(np.zeros(int(bg * sr), np.float32))
        chunks = phrases(b) if BY == "beat" else b  # beat: reads of <=3 sentences carry the intonation; sentence: clean ends, the pause set here
        for si, s in enumerate(chunks):
            if si: out.append(np.zeros(int(sg * sr), np.float32))
            parts = count_parts(s) if BY == "sentence" else [s]
            for pi, ps in enumerate(parts):
                if pi: out.append(np.zeros(int(COUNT_GAP_S * sr), np.float32))
                y, sr = say(k, ps, m, voice, speed); out.append(y); reads += 1
        n += len(b)
    y = np.concatenate(out); sf.write(os.path.join(P, "voice.wav"), y, sr)
    print(f"voice.wav: {n} sentences read by {BY} ({reads} reads, speed {speed}), {len(y) / sr:.1f} s, voice {voice}, {len(m)} respellings in say.json -> now `python3 -m engine align {P}`")


if __name__ == "__main__":
    if len(sys.argv) < 2: print(__doc__); sys.exit(1)
    main(sys.argv[1:])
