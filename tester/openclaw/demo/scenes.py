"""Demo video scenes for the OpenClaw Challenge entry (Clawmora render guard / director agent).
Every terminal line shown is real output recorded by rec.py (rec_shell.json, rec_claw.json) or copied from files in the repo.
Usage: python3 scenes.py <scene> <out.mp4>   (scene: title, inputs, claw, rows, checks, sheets, shell, end)
"""
import json, os, subprocess, sys, math
import cairocffi as cairo
import cv2, numpy as np

W, H, FPS = 1920, 1080, 30
BG = (0.07, 0.08, 0.11); FG = (0.88, 0.90, 0.93); DIM = (0.55, 0.58, 0.64)
GREEN = (0.45, 0.82, 0.52); RED = (0.93, 0.36, 0.33); BLUE = (0.48, 0.74, 1.0); AMBER = (1.0, 0.76, 0.35)
MONO, SANS = "DejaVu Sans Mono", "DejaVu Sans"
REPO = os.environ.get("CLAWMORA_REPO") or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))  # the repository root (was a path in the author's workspace)


def enc(out, n_frames, draw, audio=None):
    """draw(i) -> HxWx3 uint8 BGR. Silent stereo AAC track unless audio=(file, start, dur)."""
    tmp = out[:-4] + ".part.mp4"
    a_in = ["-f", "lavfi", "-t", f"{n_frames / FPS:.3f}", "-i", "anullsrc=r=48000:cl=stereo"] if audio is None else \
        ["-ss", str(audio[1]), "-t", str(audio[2]), "-i", audio[0]]
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", *a_in, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast",
                          "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2", "-shortest", tmp],
                         stdin=subprocess.PIPE)
    for i in range(n_frames): p.stdin.write(draw(i).tobytes())
    p.stdin.close(); assert p.wait() == 0
    import os; os.replace(tmp, out)


def surface():
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(s); return s, c


def to_bgr(s):
    a = np.frombuffer(s.get_data(), np.uint8).reshape(H, s.get_stride() // 4, 4)[:, :W, :3]
    return np.ascontiguousarray(a)


def text(c, s, x, y, size, col=FG, font=SANS, bold=False, alpha=1.0):
    c.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size); c.set_source_rgba(*col, alpha); c.move_to(x, y); c.show_text(s)


def chrome(c, label, sub=None):
    c.set_source_rgb(*BG); c.paint()
    c.set_source_rgb(0.12, 0.13, 0.17); c.rectangle(0, 0, W, 86); c.fill()
    for k, col in enumerate([(0.93, 0.36, 0.33), (1.0, 0.76, 0.35), (0.45, 0.82, 0.52)]):
        c.set_source_rgb(*col); c.arc(46 + k * 34, 43, 10, 0, 2 * math.pi); c.fill()
    text(c, label, 170, 55, 30, FG, SANS, True)
    if sub:
        c.select_font_face(SANS, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL); c.set_font_size(22)
        text(c, sub, W - 60 - c.text_extents(sub)[4], 55, 22, DIM)


def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def colour_of(ln):
    if "DENIED" in ln or "Permission denied" in ln or "fatal:" in ln or "exit=1" in ln: return RED
    if "lint-shots: OK" in ln or "0 ERROR" in ln or "written:" in ln or "backend: openshell" in ln: return GREEN
    if "openshell:resolve" in ln: return AMBER
    return FG


# ---- terminal scene: commands typed, then their recorded output lines -------------------------------------------
def terminal(out, label, sub, blocks, secs, caption=None, size=26):
    """blocks: [{"show": cmd, "lines": [[t, text], ...]}]. Each command types at 40 chars/s, its lines follow at their
    recorded relative times compressed into <= 1.2 s, then a 0.6 s pause."""
    ev = []; t = 0.6
    for b in blocks:
        cmd = "$ " + b["show"]; dt = len(cmd) / 40.0; ev.append((t, "cmd", cmd, dt)); t += dt + 0.25
        lines = b["lines"]; span = max([l[0] for l in lines] + [0.001]); k = min(1.0, 1.2 / span)
        for (lt, ln) in lines: ev.append((t + lt * k, "out", ln, 0));
        t += min(span, 1.2) + 0.7
    n = int(max(secs, t + 1.5) * FPS); lh = size * 1.45; top = 150; maxl = int((H - top - (110 if caption else 50)) / lh)
    s0, c0 = surface(); c0.select_font_face(MONO); c0.set_font_size(size); cw = c0.text_extents("M" * 50)[4] / 50
    maxc = int((W - 2 * 60) / cw)  # characters that fit between 60 px margins
    def wrap(txt):
        if len(txt) <= maxc: return [txt]
        out_, rest = [txt[:maxc]], txt[maxc:]
        while rest: out_.append("    " + rest[:maxc - 4]); rest = rest[maxc - 4:]
        return out_
    def draw(i):
        s, c = surface(); now = i / FPS; chrome(c, label, sub); rows = []
        for (et, kind, txt, dt) in ev:
            if now < et: break
            if kind == "cmd": rows += [(w_, BLUE) for w_ in wrap(txt[:max(2, int(len(txt) * min(1, (now - et) / max(dt, .01))))])]
            else: rows += [(w_, colour_of(txt)) for w_ in wrap(txt)]
        rows = rows[-maxl:]
        for j, (txt, col) in enumerate(rows): text(c, txt, 60, top + j * lh, size, col, MONO)
        if caption:
            c.set_source_rgb(0.12, 0.13, 0.17); c.rectangle(0, H - 92, W, 92); c.fill(); text(c, caption, 60, H - 36, 28, FG)
        return to_bgr(s)
    enc(out, n, draw)


def card(out, lines, secs, bg_img=None, dim=0.55):
    """Text lines [(text, size, colour)] centred, over a darkened still if given."""
    base = None
    if bg_img:
        im = cv2.resize(cv2.imread(bg_img), (W, H)); base = (im * (1 - dim)).astype(np.uint8)
    n = int(secs * FPS)
    def draw(i):
        s, c = surface()
        if base is not None:
            img = cv2.cvtColor(base, cv2.COLOR_BGR2BGRA); buf = s.get_data()
            np.frombuffer(buf, np.uint8).reshape(H, s.get_stride() // 4, 4)[:, :W, :] = img; s.mark_dirty()
        else: c.set_source_rgb(*BG); c.paint()
        a = ease(i / (0.6 * FPS)) * (1 - ease((i - n + 0.5 * FPS) / (0.5 * FPS)))
        tot = sum(z * 1.5 for _, z, _ in lines); y = (H - tot) / 2 + lines[0][1]
        for (t_, z, col) in lines:
            c.select_font_face(SANS, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if z >= 50 else cairo.FONT_WEIGHT_NORMAL)
            c.set_font_size(z); w_ = c.text_extents(t_)[4]; text(c, t_, (W - w_) / 2, y, z, col, SANS, z >= 50, a); y += z * 1.5
        return to_bgr(s)
    enc(out, n, draw)


def sheets(out, imgs, secs, label, sub, caption):
    """Slow vertical pan over contact sheets stacked one under another."""
    ims = [cv2.imread(p) for p in imgs]; wmax = 1800
    ims = [cv2.resize(m, (wmax, int(m.shape[0] * wmax / m.shape[1]))) for m in ims]
    tall = np.vstack(ims); view_h = H - 86 - 92; n = int(secs * FPS)
    def draw(i):
        s, c = surface(); chrome(c, label, sub)
        y0 = int(ease(i / n) * max(0, tall.shape[0] - view_h)); crop = tall[y0:y0 + view_h]
        frame = to_bgr(s).copy(); frame[86:86 + crop.shape[0], 60:60 + wmax] = crop
        s2, c2 = surface(); c2.set_source_rgb(0.12, 0.13, 0.17); c2.rectangle(0, 0, W, 92); c2.fill(); text(c2, caption, 60, 56, 28, FG)
        frame[H - 92:] = to_bgr(s2)[:92]; return frame
    enc(out, n, draw)


def clip(out, src, start, dur, voice=None, caption=None):
    """Re-encode a part of a rendered film excerpt with the same settings; optional caption bar."""
    cap = cv2.VideoCapture(src); cap.set(cv2.CAP_PROP_POS_MSEC, start * 1000); n = int(dur * FPS)
    bar = None
    if caption:
        s, c = surface(); c.set_source_rgba(0, 0, 0, 0); text(c, caption, 60, H - 40, 28, FG); bar = to_bgr(s)[H - 92:]
    last = [None]
    def draw(i):
        ok, f = cap.read()
        if ok: last[0] = cv2.resize(f, (W, H))
        f = last[0].copy()
        if bar is not None:
            f[H - 92:] = (f[H - 92:] * 0.35).astype(np.uint8); m = bar.sum(2) > 40; f[H - 92:][m] = bar[m]
        return f
    enc(out, n, draw, audio=(src, start, dur) if voice else None)


if __name__ == "__main__":
    sc, out = sys.argv[1], sys.argv[2]
    R = json.load(open("/root/demo/rec_shell.json")); C = json.load(open("/root/demo/rec_claw.json"))
    if sc == "title":
        card(out, [("Tom & Ella: a 4-minute animated film", 60, FG), ("93 narrated sentences  ->  50-shot table", 40, FG),
                   ("filled and checked by one OpenClaw agent,  tools sandboxed by NVIDIA OpenShell", 34, AMBER)],
             7.0, bg_img="/root/demo/end_frame.jpg", dim=0.78)
    elif sc == "inputs":
        blocks = [{"show": "head -3 tester/episodes/tom-ella/script.txt", "lines": [[0, l] for l in open(REPO + "/tester/episodes/tom-ella/script.txt").read().splitlines()[:3]]},
                  {"show": "sed -n 5,8p tester/episodes/tom-ella/obraz.md", "lines": [[0, l[:116]] for l in open(REPO + "/tester/episodes/tom-ella/obraz.md").read().splitlines()[4:8]]},
                  {"show": "grep '^| ID' comradeyou/episodes/petrov83/shotlist.md   # the standard table, 12 columns",
                   "lines": [[0, "| ID | sents | world | set | framing | changes | act | scale | plate | recipe | text | sound |"]]}]
        terminal(out, "Input", "locked script + picture notes + an empty shot table", blocks, 11.0,
                 caption="The task: one table row per sentence group, in the format the engine builds from.")
    elif sc == "claw":
        tools = open("/root/demo/act4_tools.txt").read().strip()
        blocks = [C[1], {"show": "openclaw agent --agent main --session-id te-act4-r1 --model anthropic/claude-opus-5-5 --json --message-file TASK-ACT4.md > act4.json", "lines": []},
                  {"show": "jq -c .result.meta.toolSummary act4.json", "lines": [[0.3, tools]]}, C[0]]
        terminal(out, "OpenClaw runs the job", "recorded 19 Dec 2026", blocks, 13.0,
                 caption="An OpenClaw Goal keeps the agent working until the act is written, checked and reported.")
    elif sc == "rows":
        sl = [l for l in open(REPO + "/tester/episodes/tom-ella/shotlist.md").read().splitlines() if l.startswith(("| 14 |", "| 15 |", "| 16 |"))]
        lg = open(REPO + "/tester/episodes/tom-ella/AGENT-LOG.md").read().splitlines()
        cause = [l for l in lg if l.startswith("3. Rows 25 and 27")][:1]
        blocks = [{"show": "grep -E '^\\| 1[456] \\|' tester/episodes/tom-ella/shotlist.md | cut -c1-220", "lines": [[0.2 * k, l[:220]] for k, l in enumerate(sl)]},
                  {"show": "grep 'Rows 25 and 27' tester/episodes/tom-ella/AGENT-LOG.md", "lines": [[0.2, cause[0][:400] + " ..."]]}]
        terminal(out, "The agent's rows and its own log", "shotlist.md, AGENT-LOG.md", blocks, 12.0, size=24,
                 caption="It writes the rows, renders stills, finds the cause in the engine and logs every fix.")
    elif sc == "checks":
        terminal(out, "Machine checks, whole film", "recorded 19 Dec 2026", [C[3], C[4], C[5]], 9.0,
                 caption="50 rows, lint 0 errors, gcheck 0 errors / 0 warnings.")
    elif sc == "sheets":
        sheets(out, [f"{REPO}/tester/openclaw/evidence/2026-12-19_full_film_sheet_{k}.jpg" for k in (1, 2, 3)], 11.0,
               "All 50 shots", "stills with rulers, built from the agent's table", "Every still: scale rulers in metres, checked by eye after each act.")
    elif sc == "shell":
        terminal(out, "NVIDIA OpenShell: the agent's sandbox", "recorded 19 Dec 2026", [R[1], R[2], R[3], R[4], R[5], R[6]], 15.0, size=24,
                 caption="Writes only in /sandbox. No network, no git push. The API key never enters the sandbox.")
    elif sc == "film":
        clip(out, "/root/demo/out/excerpt_crash.mp4", 0, 19.0, voice=True)
    elif sc == "end":
        card(out, [("What the agent did, 19 Dec 2026", 52, FG), ("7 acts + 2 fix rounds   ·   $12.73 metered API (Claude Opus 5.5, Sonnet 5.5), goal turns in the background not metered", 30, FG),
                   ("Pre-existing: the Clawmora 2D engine, the script, Kokoro AI voice.", 30, DIM),
                   ("New for this entry: the OpenClaw workflow, OpenShell policy, 6 engine additions from the agent's LACK list.", 30, DIM)],
             8.0, bg_img="/root/demo/end_frame.jpg", dim=0.75)
