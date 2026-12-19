"""OpenFilm x ReachMora bridge (16 Dec 2026, his "Vše" 13:37; trial on tempelhof78 rows 82-91, references/openfilm.md).

OpenFilm cuts, mixes and exports; every picture comes from the ReachMora engine: a shot page's frame(t) fetches a JPEG of
that shot at t from this server. One server process per CPU core (the engine is single-threaded); a page picks its port
by the frame number, so `film render --workers N` keeps N servers busy.

  python3 scripts/openfilm_bridge.py serve P [--port 8765]            one engine server (start one per port)
  python3 scripts/openfilm_bridge.py make P OUT --rows 82-91 [--ports 8765,8766]
        OUT/rm.js, OUT/rowNNN.html (one page per shot list row), OUT/film.html (the rows end to end + voice.wav under them)

Before G3 the episode must be a /tmp copy with RM_GATE_OLD=1 (the engine refuses stills on the episode), as for stills.
Sound (17 Dec): the engine's whole mix work/mix.wav (`python3 -m engine audio P` first: voice, music, sfx, place sound, loudness)
when it exists, else voice.wav with a warning; RM_OFMIX_OLD=1 = voice.wav only. Needs `export PYTHONHASHSEED=0`."""
import json, os, re, shutil, sys, threading, time, urllib.request, wave
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def serve(P, port):
    import skia
    from engine import render as R
    R.setup(P); tl = R._G["tl"]; shots = {}; lock = threading.Lock(); stats = []
    # 16. 12. (Muse, whole tempelhof78 on 8 GB: OOM-killed twice at ~60 shots): keep only the last RM_OFCACHE built shots
    # (default 6; OpenFilm renders the film in order, so an evicted shot is not asked for again). RM_OFCACHE_OLD=1 = keep every shot.
    keep = None if os.environ.get("RM_OFCACHE_OLD") == "1" else max(1, int(os.environ.get("RM_OFCACHE", "6")))

    def shot(i):
        if i in shots:
            if keep: shots[i] = shots.pop(i)  # most recent last
            return shots[i]
        shots[i] = R.SH.build(tl.shots[i], tl, R._G["cast"], R._G["env"])
        while keep and len(shots) > keep:
            shots.pop(next(iter(shots)))
            # 16. 12. 23:05 (Muse: RSS 4.9 GB with cache 6): built shots sit in reference cycles, so popping alone frees nothing;
            # collect after each eviction (measured 60 shots: 1.26 GB flat vs 3.37 GB growing). RM_OFGC_OLD=1 = no collect.
            if os.environ.get("RM_OFGC_OLD") != "1": import gc; gc.collect()
        return shots[i]

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def _send(self, code, body, ctype):
            self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Cache-Control", "no-store"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

        def do_GET(self):
            u = urlparse(self.path); q = parse_qs(u.query)
            try:
                with lock:
                    if u.path == "/meta":
                        s = shot(int(q["shot"][0]))
                        return self._send(200, json.dumps({"fps": R.FPS, "f0": s.f0, "f1": s.f1, "t0": s.f0 / R.FPS, "dur": (s.f1 - s.f0) / R.FPS}).encode(), "application/json")
                    if u.path == "/frame":
                        t0 = time.time(); s = shot(int(q["shot"][0])); t = float(q["t"][0])
                        f = min(s.f1 - 1, max(s.f0, s.f0 + int(round(t * R.FPS)))); fr = R.Frame()
                        if s.pol and f / R.FPS >= s.pol["t"]: R.draw_frame(s, fr, int(s.pol["t"] * R.FPS + 1), False, False)
                        R.draw_frame(s, fr, f, False, False)
                        body = bytes(fr.image().encodeToData(skia.kJPEG, 90)); stats.append(time.time() - t0)
                        return self._send(200, body, "image/jpeg")
                    if u.path == "/stats":
                        return self._send(200, json.dumps({"n": len(stats), "avg_s": sum(stats) / max(1, len(stats)), "max_s": max(stats or [0])}).encode(), "application/json")
                self._send(404, b"no", "text/plain")
            except Exception as e:
                self._send(500, repr(e).encode(), "text/plain")

    print("ready", port, flush=True); HTTPServer(("127.0.0.1", port), H).serve_forever()


RM_JS = """// written by scripts/openfilm_bridge.py: each frame comes from the ReachMora engine (one server per port)
const PORTS = %s;
export function shotPage(shot, duration) {
  const ctx = document.getElementById("c").getContext("2d");
  window.film = {
    duration,
    async frame(t) {
      const port = PORTS[Math.round(t * 30) %% PORTS.length];
      const r = await fetch(`http://127.0.0.1:${port}/frame?shot=${shot}&t=${t.toFixed(4)}`, { cache: "no-store" });
      if (!r.ok) throw new Error("engine frame " + r.status);
      const bmp = await createImageBitmap(await r.blob()); ctx.drawImage(bmp, 0, 0, 1920, 1080); bmp.close();
    },
  };
}
"""
PAGE = """<!doctype html>
<html><head><meta charset="utf-8"><style>html,body{margin:0;background:#000}canvas{display:block}</style></head>
<body><canvas id="c" width="1920" height="1080"></canvas>
<script type="module">import { shotPage } from "./rm.js"; shotPage(%d, %s); // ReachMora row %d</script></body></html>
"""


def make(P, out, rows, ports):
    a, b = (int(v) for v in rows.split("-")); os.makedirs(os.path.join(out, "assets"), exist_ok=True)
    src = os.path.join(P, "voice.wav"); mix = os.path.join(P, "work", "mix.wav")
    if os.environ.get("RM_OFMIX_OLD") != "1":
        if os.path.exists(mix): src = mix
        else: print("WARNING: no work/mix.wav - run `python3 -m engine audio P` first; the film gets the voice only")
    shutil.copy(src, os.path.join(out, "assets", "voice.wav"))
    open(os.path.join(out, "rm.js"), "w").write(RM_JS % json.dumps(ports))
    clips = []; t0 = end = None
    for row in range(a, b + 1):
        m = json.load(urllib.request.urlopen(f"http://127.0.0.1:{ports[0]}/meta?shot={row - 1}"))
        t0 = m["t0"] if t0 is None else t0; d = round(m["dur"], 4); end = m["t0"] + m["dur"]
        open(os.path.join(out, f"row{row:03d}.html"), "w").write(PAGE % (row - 1, d, row))
        clips.append(f'  <iframe id="row{row}" src="row{row:03d}.html#t=0,{d}" at="{round(m["t0"] - t0, 4)}"></iframe>')
    vo_end = end
    if os.environ.get("RM_OFVOCLAMP_OLD") != "1":  # 16 Dec (Muse, muse-test): last shot ends after voice.wav -> OpenFilm refuses the film
        try:
            with wave.open(src) as w_: vlen = w_.getnframes() / w_.getframerate()
        except Exception:  # 17 Dec: mix.wav may be float, which wave cannot read
            import soundfile as _sf; vlen = _sf.info(src).duration
        vo_end = min(end, int(vlen * 1000) / 1000)  # floor to ms, never past the file
    film = ('<!doctype html>\n<html>\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=1920, height=1080">\n</head>\n<body>\n'
            '<section>\n' + "\n".join(clips) + '\n</section>\n<section>\n'
            f'  <audio id="vo" src="assets/voice.wav#t={round(t0, 4)},{round(vo_end, 4)}"></audio>\n</section>\n</body>\n</html>\n')
    open(os.path.join(out, "film.html"), "w").write(film); print(f"film.html: rows {a}-{b}, {end - t0:.2f} s, voice {t0:.2f}-{vo_end:.2f}")


def segs(P, out, folder="segs480a", audio="mix"):
    """17 Dec 2026 (his plan 20:31, window B): a film of LOCAL files only, so OpenFilm's render resume works (render.mjs 871:
    chunks are reused only when the film made no external request; bridge pages fetch from 127.0.0.1:<port> and lose them).
    The engine's finished shot mp4s (work/<folder>/NNNN.mp4 with .ok, from `engine animatic` or `render`) are copied into
    OUT/assets/shots/, end to end on one track by their own lengths; work/mix.wav (else voice.wav) as the sound track."""
    import subprocess
    src = os.path.join(P, "work", folder); shots = sorted(f for f in os.listdir(src) if f.endswith(".mp4") and not f.endswith(".tmp.mp4"))
    missing = [f for f in shots if not os.path.exists(os.path.join(src, f + ".ok"))]
    if not shots or missing: sys.exit(f"segs: {len(shots)} shot mp4s in {src}, without .ok: {missing[:5]} - finish `engine animatic` / `render` first")
    idx = [int(f[:4]) for f in shots]
    if idx != list(range(len(idx))): sys.exit(f"segs: shot numbers not 0..{len(idx) - 1} without a gap")
    os.makedirs(os.path.join(out, "assets", "shots"), exist_ok=True); clips = []; at = 0.0
    for f in shots:
        d = os.path.join(out, "assets", "shots", f); shutil.copy(os.path.join(src, f), d)
        n = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets",
                                "-of", "csv=p=0", d], capture_output=True, text=True, check=True).stdout.strip())
        dur = n / 30.0; clips.append(f'  <video id="s{f[:4]}" src="assets/shots/{f}#t=0,{dur:.4f}" at="{at:.4f}"></video>'); at += dur
    snd = os.path.join(P, "work", "mix.wav") if audio == "mix" and os.path.exists(os.path.join(P, "work", "mix.wav")) else os.path.join(P, "voice.wav")
    if audio == "mix" and not snd.endswith("mix.wav"): print("WARNING: no work/mix.wav - run `python3 -m engine audio P` first; the film gets the voice only")
    shutil.copy(snd, os.path.join(out, "assets", "sound.wav"))
    import soundfile as _sf; slen = int(_sf.info(snd).duration * 1000) / 1000
    wh = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0",
                         os.path.join(out, "assets", "shots", shots[0])], capture_output=True, text=True, check=True).stdout.strip().split(",")  # frame = the shots' size
    starts = [float(re.search(r'at="([\d.]+)"', c).group(1)) for c in clips]
    over = overlays(P, out, starts, at, (int(wh[0]), int(wh[1])), src)
    film = (f'<!doctype html>\n<html>\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width={wh[0]}, height={wh[1]}">\n'
            + ('<style>@keyframes rmpop { from { scale: .85; opacity: 0 } to { scale: 1; opacity: 1 } }</style>\n' if over else '') + '</head>\n<body>\n'
            + (('<section>\n' + "\n".join(over) + '\n</section>\n') if over else '') +
            '<section>\n' + "\n".join(clips) + '\n</section>\n<section>\n'
            f'  <audio id="sound" src="assets/sound.wav#t=0,{min(at, slen):.3f}"></audio>\n</section>\n</body>\n</html>\n')
    open(os.path.join(out, "film.html"), "w").write(film)
    print(f"film.html: {len(shots)} local shot clips, {at:.3f} s; sound {os.path.basename(snd)} {slen:.3f} s")


OVER_PAGE = """<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{font-family:RMOswald;src:url(../assets/fonts/Oswald-var.ttf)}
html,body{margin:0;background:transparent;overflow:hidden}
#w{position:absolute;left:0;top:0;width:%(w)dpx;height:%(h)dpx;transform:scale(%(k).5f);transform-origin:0 0;font-family:RMOswald,"Arial Narrow",sans-serif}
%(css)s</style></head><body><div id="w">%(body)s</div>
<script type="module">
const ease=x=>x<0?0:x>1?1:1-Math.pow(1-x,3);
%(js)s
window.film={width:%(pw)d,height:%(ph)d,duration:%(d).4f,ready:document.fonts.load('48px RMOswald').then(()=>{%(ready)s}),frame(t){%(frame)s}};
</script></body></html>
"""


def _num(v): return str(int(v)) if float(v).is_integer() else f"{v:g}"


def overlays(P, out, starts, film_end, wh, segdir):
    """18. 12. (his "Jo" 20:59): the shot list's `over` column -> one page per overlay in OUT/over/ and its clip lines for the top
    track of film.html (engine/overcol.py has the cell syntax and the corner rule). Local files only. RM_OVER_OLD=1 = none."""
    import html as _h, subprocess
    from engine import overcol as OC, shotlint as SL, ontext as OT
    if OC.OFF or not os.path.exists(os.path.join(P, "shotlist.md")): return []
    _, rows, _ = SL.parse(os.path.join(P, "shotlist.md"))
    rows = [r for r in rows if (r.get("over") or "").strip() not in ("", "-", "—")]
    if not rows: return []
    story = json.load(open(os.path.join(P, "story.json"), encoding="utf-8")); first = {}
    for i, s in enumerate(story.get("shots", [])):
        for sl in (s.get("sl") if isinstance(s.get("sl"), list) else [s.get("sl")]): first.setdefault(str(sl), i)
    S = json.load(open(os.path.join(P, "timing.json"), encoding="utf-8"))["sentences"]
    seq = []
    for r in rows:
        its, bad, _ = OC.parse(r["over"]); errs = [m for lv, m in bad if lv == "ERROR"]
        if errs or not its: sys.exit(f"segs: row {r['ID']} over: {'; '.join(errs) or 'nothing'} - run lint-shots")
        it = its[0]; i0 = first.get(str(r["ID"]))
        if i0 is None or i0 >= len(starts): sys.exit(f"segs: row {r['ID']} has no built shot (story.json sl) - run build")
        t = starts[i0]
        if it["cue"]:
            ss = SL._sents(r["sents"]) or []; key = SL._norm(it["cue"].split()[0])
            hit = [w_["t"] for i in ss for w_ in S[i].get("words", []) if SL._norm(w_["w"]) == key]
            if not hit: sys.exit(f"segs: row {r['ID']} over cue '{it['cue']}' not timed in timing.json")
            t = max(starts[i0], hit[0] - OC.LEAD)
        # end at the cut unless the next shot is on the same set (ontext.carry rule; RM_OVERCARRY_OLD=1 = run on for hold s)
        sh_ = story["shots"]; j_ = max(i for i, s_ in enumerate(sh_) if str(r["ID"]) in [str(v) for v in (s_.get("sl") if isinstance(s_.get("sl"), list) else [s_.get("sl")])])
        cut = starts[j_ + 1] if j_ + 1 < len(starts) else film_end
        if j_ + 1 < len(starts) and sh_[j_ + 1].get("set") and sh_[j_ + 1].get("set") == sh_[j_].get("set"): cut = starts[j_ + 2] if j_ + 2 < len(starts) else film_end
        if os.environ.get("RM_OVERCARRY_OLD") == "1": cut = film_end
        it["t0"], it["t1"] = t, min(t + it["hold"], film_end, cut); it["_r"] = r
        if it["t1"] - it["t0"] < 2: print(f"WARNING: over row {r['ID']} shows only {it['t1'] - it['t0']:.1f} s before the cut - move its cue earlier")
        third = SL.frame_cell(r["framing"], r["world"].upper())[0].get("third")
        seq.append((it, third, OT.parse(r["text"])[0] if r.get("text") and not OT.OFF else []))
    seq.sort(key=lambda x: x[0]["t0"])
    for a, b in zip(seq, seq[1:]):
        if a[0]["t1"] > b[0]["t0"] - 0.1:
            print(f"WARNING: over row {a[0]['_r']['ID']} cut to end before row {b[0]['_r']['ID']}'s overlay"); a[0]["t1"] = b[0]["t0"] - 0.1
    OC.resolve(seq)
    k = wh[0] / 1920.0; os.makedirs(os.path.join(out, "over"), exist_ok=True); os.makedirs(os.path.join(out, "assets", "fonts"), exist_ok=True)
    shutil.copy(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "engine", "fonts", "Oswald-var.ttf"), os.path.join(out, "assets", "fonts", "Oswald-var.ttf"))
    lines = []
    for n, (it, _, _) in enumerate(seq, 1):
        x, y, w, h = OC.rect(it); d = it["t1"] - it["t0"]; name = f"o{n:02d}"; css = body = js = ready = frame = ""
        if it["kind"] == "pill":
            css = (".p{position:absolute;right:0;top:0;white-space:nowrap;padding:10px 26px;background:#2a2a2a;color:#f3ead7;font-weight:600;"
                   f"font-size:46px;letter-spacing:2px;border-radius:40px}}")
            if it["corner"][1] == "l": css = css.replace("right:0", "left:0")
            body = f'<div class="p" id="p">{_h.escape(it["text"].upper())}</div>'
            ready = "const p=document.getElementById('p');let s=46;while(p.offsetWidth>%d&&s>24){s-=2;p.style.fontSize=s+'px';}" % w
        elif it["kind"] == "chart":
            bars = it["bars"]; n_ = len(bars); slot = 560 / n_; mx = max(b["value"] for b in bars) or 1
            css = (".card{position:absolute;left:0;top:0;width:640px;height:400px;background:#f3ead7;border:6px solid #2a2a2a;border-radius:10px;box-sizing:border-box}"
                   ".t{position:absolute;left:24px;top:10px;font-size:44px;color:#2a2a2a;white-space:nowrap}"
                   ".bar{position:absolute;bottom:70px;width:110px;background:#c0392b}.lab{position:absolute;bottom:18px;width:150px;margin-left:-20px;text-align:center;font-size:40px;color:#2a2a2a;white-space:nowrap}"
                   ".val{position:absolute;width:110px;text-align:center;font-size:44px;color:#2a2a2a}.src{position:absolute;right:16px;bottom:2px;font-size:20px;color:#555}")
            body = f'<div class="card"><div class="t">{_h.escape(it["title"].upper())}</div>'
            for i, b in enumerate(bars):
                lx = 40 + i * slot + (slot - 110) / 2
                body += (f'<div class="bar" id="b{i}" style="left:{lx:.0f}px"></div><div class="val" id="v{i}" style="left:{lx:.0f}px"></div>'
                         f'<div class="lab" style="left:{lx:.0f}px">{_h.escape(b["label"])}</div>')
            body += (f'<div class="src">{_h.escape(it["src"])}</div>' if it.get("src") else "") + "</div>"
            js = f"const V={json.dumps([b['value'] for b in bars])},L={json.dumps([_num(b['value']) for b in bars])},H=190,MAX={mx};"
            frame = ("V.forEach((v,i)=>{const k=ease((t-0.3-i*0.35)/0.8);const h=H*v/MAX*k;document.getElementById('b'+i).style.height=h+'px';"
                     "const e=document.getElementById('v'+i);e.style.bottom=(78+h)+'px';e.textContent=k>0.95?L[i]:'';});")
        else:  # inset: the end frame of the row's first shot, cropped round crop=x,y
            j = first.get(str(it["row"]))
            if j is None: sys.exit(f"segs: inset row {it['row']} has no built shot")
            mp4 = os.path.join(out, "assets", "shots", f"{j:04d}.mp4"); png = os.path.join(out, "assets", "over", f"{name}.png")
            os.makedirs(os.path.dirname(png), exist_ok=True)
            vf = "null"
            if it.get("crop"):
                cw, ch = 800 * k, 450 * k; cx = min(max(it["crop"][0] * k - cw / 2, 0), wh[0] - cw); cy = min(max(it["crop"][1] * k - ch / 2, 0), wh[1] - ch)
                vf = f"crop={cw:.0f}:{ch:.0f}:{cx:.0f}:{cy:.0f}"
            sd = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4], capture_output=True, text=True, check=True).stdout)
            ft = min(max(0.0, it["frame"]), sd - 0.05) if it.get("frame") is not None else max(0.0, sd - 1.0)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{ft:.3f}", "-i", mp4, "-frames:v", "1", "-vf", vf, png], check=True)
            import cv2 as _cv
            if _cv.imread(png).mean() < 8: sys.exit(f"segs: inset row {it['row']} at {ft:.1f} s into its shot is near black (a fade?) - give frame=<s>")
            css = "img{position:absolute;left:0;top:0;width:480px;height:270px;object-fit:cover;border:5px solid #2a2a2a;border-radius:8px;box-sizing:border-box}"
            body = f'<img src="../assets/over/{name}.png">'
            ready = "return document.querySelector('img').decode();"
        pw, ph = round(w * k), round(h * k)
        open(os.path.join(out, "over", f"{name}.html"), "w").write(OVER_PAGE % dict(w=w, h=h, k=k, pw=pw, ph=ph, d=d, css=css, body=body, js=js, ready=ready, frame=frame))
        lines.append(f'  <iframe id="{name}" src="over/{name}.html#t=0,{d:.4f}" at="{it["t0"]:.4f}" style="left: {x * k:.0f}px; top: {y * k:.0f}px; width: {pw}px; height: {ph}px; '
                     f'animation: rmpop .4s ease-out both" overrides=\'[{{"fade":[0.3,0.4]}}]\'></iframe>')
        print(f"over {name}: row {it['_r']['ID']} {it['kind']} {it['corner']} {it['t0']:.2f}-{it['t1']:.2f} s")
    return lines


if __name__ == "__main__":
    ar = sys.argv[1:]
    def opt(k, d):
        return ar[ar.index(k) + 1] if k in ar else d
    if ar[:1] == ["serve"]: serve(ar[1], int(opt("--port", 8765)))
    elif ar[:1] == ["segs"]: segs(ar[1], ar[2], opt("--folder", "segs480a"), opt("--audio", "mix"))
    elif ar[:1] == ["make"]: make(ar[1], ar[2], opt("--rows", "1-1"), [int(p) for p in opt("--ports", "8765").split(",")])
    else: print(__doc__)
