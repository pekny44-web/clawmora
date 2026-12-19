"""Voice lock and version stamp (9 Dec 2026, audit 'Tunnel 57' #2: the morning draft with the old voice reached his phone and
nothing on the file or in the picture said which voice it carried).

- check(P): an episode has exactly ONE voice.* / voiceover.* file and, once G2 is approved, its sha1 equals the G2 sha.
  `audio`, `listen`, `animatic` (pilot too), `render`, `final`, `all` refuse otherwise (engine/gate.py guard). RM_VOICELOCK_OLD=1 = off.
- tag(P): {"vo": first 6 of the voice sha1, "commit": git short hash, "draft": True when the voice is not the locked one or a
  gate was bypassed with RM_GATE_OLD=1 in this run}.
- stamp(src, P, res, kind): an ffmpeg copy of a review video with "VO:<sha6> <commit>" burned top-left (and a red
  "UNAPPROVED DRAFT" bar when draft), named <DRAFT_><slug>_vo<sha6>_<commit>_<res>p.mp4 (kind "pilot": pilot_<slug>_...).
  1080 finals are never stamped. RM_VOSTAMP_OLD=1 = no stamped copy.
- clean_after_g2(P): a new voice lock drops the old mix and stems (work/mix.wav, stem_*.wav, listen.mp3, animatic_voice.wav)
  and moves audio lying in inbox/ to inbox/old/. RM_G2CLEAN_OLD=1 = off.
Tooling, not drawing: excluded from the engine hash (engine/gate.py engine_hash), so it never moves the A3 pin.
"""
import glob, os, shutil, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, "engine", "fonts", "Oswald-var.ttf")


def voice_files(P):
    return sorted(f for f in os.listdir(P) if f.lower().startswith(("voice.", "voiceover.")) and not f.lower().startswith("voice_prev"))


def check(P):
    """(True, '') or (False, reason)."""
    if os.environ.get("RM_VOICELOCK_OLD") == "1": return True, ""
    from .gate import load, approval, sha
    vf = voice_files(P)
    if len(vf) > 1: return False, f"{len(vf)} voice files ({', '.join(vf)}): exactly one may lie in the episode folder - move the old one out"
    if not vf: return False, "no voice.* file"
    a = approval(load(P), "G2")
    if not a: return False, "the voice is not locked (G2 not approved)"
    want = (a.get("sha") or {}).get(vf[0])
    if want is None: return False, f"{vf[0]} is not the file locked at G2 ({', '.join(k for k in (a.get('sha') or {}) if k.lower().startswith('voice'))})"
    if sha(os.path.join(P, vf[0])) != want: return False, f"{vf[0]} differs from the voice locked at G2 (sha {want})"
    return True, ""


def tag(P):
    from .gate import sha
    vf = voice_files(P); vo = sha(os.path.join(P, vf[0]))[:6] if vf else "none"
    try: cm = subprocess.run(["git", "-C", ROOT, "rev-parse", "--short=7", "HEAD"], capture_output=True, text=True).stdout.strip() or "nogit"
    except Exception: cm = "nogit"
    ok, _ = check(P) if os.environ.get("RM_VOICELOCK_OLD") != "1" else (True, "")
    return dict(vo=vo, commit=cm, draft=(not ok) or os.environ.get("RM_DRAFT") == "1")


def _esc(t): return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def stamp(src, P, res, kind="review"):
    """-> path of the stamped copy in P/out (or src when stamping is off)."""
    if os.environ.get("RM_VOSTAMP_OLD") == "1" or str(res) == "1080": return src
    t = tag(P); slug = os.path.basename(os.path.abspath(P)).replace("-", "")
    name = ("DRAFT_" if t["draft"] else "") + ("pilot_" if kind == "pilot" else "") + f"{slug}_vo{t['vo']}_{t['commit']}_{res}p.mp4"
    dst = os.path.join(P, "out", name); os.makedirs(os.path.dirname(dst), exist_ok=True)
    fs = "h/22"
    vf = [f"drawtext=fontfile='{FONT}':text='{_esc('VO:' + t['vo'] + '  ' + t['commit'])}':x=12:y=12:fontsize={fs}:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=6"]
    if t["draft"]:
        vf.insert(0, "drawbox=x=0:y=0:w=iw:h=ih/14:color=red@0.85:t=fill")
        vf.append(f"drawtext=fontfile='{FONT}':text='UNAPPROVED DRAFT':x=(w-tw)/2:y=(h/14-th)/2:fontsize=h/20:fontcolor=white")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vf", ",".join(vf), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                    "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", dst], check=True)
    print(f"stamped copy -> {dst}" + ("  (UNAPPROVED DRAFT)" if t["draft"] else "")); return dst


def clean_after_g2(P):
    if os.environ.get("RM_G2CLEAN_OLD") == "1": return
    gone = []
    for pat in ("work/mix.wav", "work/stem_*.wav", "work/listen.mp3", "work/animatic_voice.wav"):
        for f in glob.glob(os.path.join(P, pat)): os.remove(f); gone.append(os.path.relpath(f, P))
    ib = os.path.join(P, "inbox")
    if os.path.isdir(ib):
        for f in os.listdir(ib):
            if f.lower().endswith((".wav", ".mp3", ".m4a", ".flac", ".ogg")):
                os.makedirs(os.path.join(ib, "old"), exist_ok=True); shutil.move(os.path.join(ib, f), os.path.join(ib, "old", f)); gone.append("inbox/" + f + " -> inbox/old/")
    if gone: print("G2 clean-up (old mix / stems / inbox audio):", ", ".join(gone))
