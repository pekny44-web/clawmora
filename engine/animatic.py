"""3. 12. 2026 (P1, skill kamera-strih-efekty: camera first, a 480p animatic of the whole video before any full render).

`python3 -m engine animatic <P> [--jobs 2] [--step 2] [--shots ...]` -> P/out/animatic.mp4 (854x480, voice only = "radio play"
first, the picture judged against it). Switches, all on only in the animatic (RM_ANIMATIC=1, set by the command):
- 854x480 (kit RES 480; `--res 480` used to fall back to 1080 silently),
- every `step`-th frame drawn and repeated (default 2 = 15 fps; chains, mouths and cues still run on the 30 fps clock),
- no film grain / paper boil (filmlook orwo / paper), no bloom; grade, light, vignette and depth stay (they carry the era),
- x264 ultrafast crf 30,
- placeholders for what the engine does not have yet: an unknown set -> a neutral floor + "[NEW: name]", an unknown icon
  (props, held things, icon cards) -> a dashed box with its name. The plan still lists them (CHECK: unknown ...).
- a burn-in strip: shot number, kind, set, length, sentence range + the spoken sentence (to judge it muted on a phone).
Its own segment folder (work/segs480a), so it never mixes with 720 / 1080 segments."""
import os

ON = os.environ.get("RM_ANIMATIC") == "1"
STEP = max(1, int(os.environ.get("RM_ANIMATIC_STEP", "2")))
MISSING = {"set": set(), "icon": set()}


def _placeholder_set(name):
    def fn(c, o):
        import skia
        from .kit import W, H, fp, ink, label, KALAM, hx, sp, radial, LW, line
        v = '#C9C4B6'; c.drawRect(skia.Rect(-900, -700, W + 900, H + 700), sp(radial(960, 520, 1400, [hx('#D6D2C6'), hx(v), hx('#A9A496')], [0, .55, 1])))
        floor = 1050; c.drawRect(skia.Rect(-900, floor, W + 900, H + 700), fp('#B3AE9F')); line(c, -900, floor, W + 900, floor, LW)
        for k in range(-12, 13):  # floor grid towards a vanishing point: depth still reads
            c.drawLine(960 + k * 40, 560, 960 + k * 420, H + 700, ink(2, '#9A9586'))
        f = skia.Font(KALAM, 64); t = f"[NEW: {name}]"; w = f.measureText(t)
        c.drawRect(skia.Rect(960 - w / 2 - 30, 150, 960 + w / 2 + 30, 250), fp('#FFF6DC', 230)); c.drawRect(skia.Rect(960 - w / 2 - 30, 150, 960 + w / 2 + 30, 250), ink(4, '#C8242C'))
        label(c, t, 960, 222, 64, '#C8242C', align='center', skew=0)
        return dict(floor=floor, ambient=None, lights=[], bulbs=[], spots=[(560, floor), (960, floor), (1360, floor)])
    return fn


def _placeholder_icon(name):
    def fn(c, t, o):
        import skia
        from .kit import fp, label
        r = skia.RRect.MakeRectXY(skia.Rect(-150, -150, 150, 150), 26, 26); c.drawRRect(r, fp('#FFF6DC', 220))
        p = skia.Paint(Color=skia.Color(200, 36, 44), Style=skia.Paint.kStroke_Style, StrokeWidth=8, AntiAlias=True, PathEffect=skia.DashPathEffect.Make([26, 16], 0))
        c.drawRRect(r, p); c.drawLine(-150, -150, 150, 150, p); c.drawLine(150, -150, -150, 150, p)
        n = name if len(name) <= 14 else name[:13] + "."
        label(c, n, 0, 24, 300 / max(6, len(n)) * 1.6, '#C8242C', align='center', skew=0)
    return fn


def register(story, tl):
    """Unknown sets and icons (as the plan's names lint sees them) get placeholders - only in the animatic."""
    if not ON: return
    import re
    from .tools import names_lint
    from .sets import SETS
    from .props import ICONS
    for w in names_lint(story, tl, {}):
        m = re.search(r"unknown (set|icon[^']*) '([^']+)'", w)  # (inserts included, 3. 12. P2)
        if not m: continue
        kind, name = ("set" if m.group(1) == "set" else "icon"), m.group(2)
        if kind == "set" and name not in SETS: SETS[name] = _placeholder_set(name)
        if kind == "icon" and name not in ICONS: ICONS[name] = _placeholder_icon(name)
        MISSING[kind].add(name)
    for sp_ in story.get("shots", []) + [d_["spec"] for i_ in range(len(tl.shots)) for d_ in tl.inserts_of(i_)]:  # icon cards are not in the names lint (3. 12. P2: + inserts)
        for ic in sp_.get("icons", []) or []:
            n = ic.get("name") if isinstance(ic, dict) else ic
            if n and n not in ICONS: ICONS[n] = _placeholder_icon(n); MISSING["icon"].add(n)


def burn_in(c, shot, t):
    """top-left: #k kind set length sentences; bottom: the sentence being spoken (design coordinates)."""
    import skia
    from .kit import fp, label, W, H, KALAM
    sh = shot.sh; sp_ = shot.spec; tl = shot.tl
    rng = f"s{sh['sents'][0]}-{sh['sents'][-1]}" if sh.get("sents") else "silent"
    head = f"#{sh.get('label', sh['k'])}  {sp_.get('kind', 'wide')}  {sp_.get('set', '')}  {sh['t1'] - sh['t0']:.1f}s  {rng}"
    f = skia.Font(KALAM, 40)
    c.drawRect(skia.Rect(0, 0, f.measureText(head) * 1.02 + 40, 62), fp((0, 0, 0), 150)); label(c, head, 20, 46, 40, '#FFFFFF', skew=0)
    label(c, "ANIMATIC", W - 20, 46, 40, '#F2C14E', align='right', skew=0)
    for i in sh.get("sents") or []:
        a, b = tl.sent_span(i)
        if a <= t < b + .15:
            txt = tl.S[i]["text"]; size = 44 if len(txt) < 80 else 34
            c.drawRect(skia.Rect(0, H - 76, W, H), fp((0, 0, 0), 160)); label(c, txt, W / 2, H - 24, size, "#FFF6DC", align='center', skew=0)
            break


def voice_track(P, tl, out_wav, sr=24000):
    """the voice on the video's timeline (inserted holds, cards and pauses as silence) - the animatic's sound."""
    import subprocess, wave
    import numpy as np
    from .render import voice_path
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", voice_path(P), "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"], capture_output=True, check=True).stdout
    vx = np.frombuffer(raw, dtype=np.int16); y = np.zeros(int(tl.duration * sr) + sr, np.int16)
    for (a, b, o) in tl.voice_segments():
        seg = vx[int(a * sr):int(b * sr)]; i = int(o * sr); seg = seg[:max(0, len(y) - i)]; y[i:i + len(seg)] = seg
    with wave.open(out_wav, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(y.tobytes())
