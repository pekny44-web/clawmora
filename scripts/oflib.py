"""OpenFilm library -> episode in one step (18 Dec 2026, his "Ok a pokračuj" 21:39 after "naučit engine pracovat s knihovnou").

Before: search, `--take` inside a scratch project, convert, credits.md line and catalog line were five hand steps, and a
forgotten credits line silently dropped the sound from the mix (engine/audio.py licensed()).

  python3 scripts/oflib.py search music|sfx "<words>" [--limit 6] [--sec 30]
  python3 scripts/oflib.py take P <id> <name> [--gain -20] [--note "<his words>"] [--force]
        <id> as search prints it (music/... or sound/...); <name> = the file name the shot list uses (sfx / amb name),
        music goes to P/music/<name>.wav (engine/audio.py file_bed), sounds to P/sounds/<name>.wav (_user_sound).

take: copies the item through `openfilm media get <music|sfx>-search --take` in a scratch project (the only place it
takes), converts to 48 kHz stereo wav (optional gain in dB), reads the item's licence from OpenFilm's own catalog
(~/.openfilm/library/community/v2: the item's licence, else its pack's), refuses one outside CC0 / CC-BY / MIT / OFL or
without a licence, writes the credits.md line (CC-BY with its author and credit), adds the catalog line when the channel
has zvuky/ZVUKY-KATALOG.md, and prints length, peak and loudness: the measurement a pick needs before it goes in.
Needs the library hosts openfilm.dev and assets.openfilm.dev (allowed in the cloud sandbox since 18 Dec).
"""
import datetime, glob, json, os, re, shutil, subprocess, sys, tempfile

OFVER = os.environ.get("OPENFILM_VER", "0.5.7")
LIB = os.path.expanduser("~/.openfilm/library/community/v2")
OK_LIC = ("CC0-1.0", "CC-BY-4.0", "MIT", "OFL-1.1")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _of(args, cwd):
    r = subprocess.run(["npx", "-y", f"openfilm@{OFVER}", "media", "get"] + args, cwd=cwd, capture_output=True, text=True)
    if r.returncode: sys.exit(f"oflib: openfilm {' '.join(args)} failed ({r.returncode}): {(r.stderr or r.stdout)[-400:]}")
    return r.stdout


def search(kind, words, limit, sec):
    a = [f"{kind}-search", "--prompt", words, "--limit", str(limit)] + (["--sec", str(sec)] if sec else [])
    with tempfile.TemporaryDirectory() as d: print(_of(a, d))


def licence(iid):
    """-> (record, licence, pack) from OpenFilm's cached catalog; record None when the id is not there."""
    cat = json.load(open(os.path.join(LIB, "catalog.json"), encoding="utf-8"))["packs"]; by_shard = {p["shard"]["sha256"]: p for p in cat if p.get("shard")}
    for f in glob.glob(os.path.join(LIB, "shards", "*.json")):
        txt = open(f, encoding="utf-8").read()
        if f'"{iid}"' not in txt: continue
        d = json.loads(txt); recs = d if isinstance(d, list) else (d.get("items") or d.get("records") or list(d.values()))
        for r in recs:
            if isinstance(r, dict) and r.get("id") == iid:
                pk = by_shard.get(os.path.splitext(os.path.basename(f))[0], {})
                return r, r.get("license") or pk.get("license"), pk
    return None, None, {}


def _measure(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    lu = re.findall(r"I:\s+(-?[\d.]+) LUFS", r); pk = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True).stdout or 0)
    return dur, (float(lu[-1]) if lu else None), (float(pk[-1]) if pk else None)


def _add_line(path, head, line):
    """Append line under the '## head' section (created at the end when missing)."""
    t = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
    if line.split(":")[0] in t: return False
    L = t.rstrip("\n").split("\n") if t else []
    if f"## {head}" in L:
        i = L.index(f"## {head}") + 1
        while i < len(L) and not L[i].startswith("## "): i += 1
        while i > 0 and not L[i - 1].strip(): i -= 1
        L.insert(i, line)
    else: L += ["", f"## {head}", line]
    open(path, "w", encoding="utf-8").write("\n".join(L) + "\n"); return True


def take(P, iid, name, gain, note, force):
    if not re.fullmatch(r"[a-z0-9_]+", name): sys.exit("oflib: <name> = lowercase letters, digits, _ (the shot list's sfx / amb name)")
    kind = "music" if iid.startswith("music/") else "sfx" if iid.startswith("sound/") else None
    if not kind: sys.exit(f"oflib: id '{iid}' must start music/ or sound/ (as search prints it)")
    dst = os.path.join(P, "music" if kind == "music" else "sounds", f"{name}.wav")
    if os.path.exists(dst) and not force: sys.exit(f"oflib: {dst} exists (--force to replace)")
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, "film.html"), "w").write('<!doctype html><html><head><meta charset="utf-8"></head><body><section></section></body></html>\n')
        _of([f"{kind}-search", "--take", iid], d)
        got = [f for f in glob.glob(os.path.join(d, "assets", "*")) if os.path.isfile(f)]
        if len(got) != 1: sys.exit(f"oflib: --take left {len(got)} files in assets/, expected 1")
        rec, lic, pk = licence(iid)
        if rec is None: sys.exit(f"oflib: {iid} not in the cached catalog ({LIB}); licence unknown, not taken")
        if lic not in OK_LIC: sys.exit(f"oflib: {iid} licence '{lic}' not in {', '.join(OK_LIC)}; not taken")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        af = ["-af", f"volume={gain}dB"] if gain else []
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", got[0]] + af + ["-ar", "48000", "-ac", "2", dst], check=True)
    title = (rec.get("name") or {}).get("en") if isinstance(rec.get("name"), dict) else rec.get("name")
    title = title or rec.get("about", "").split(",")[0]; by = rec.get("by") or pk.get("by") or "?"
    today = datetime.date.today().strftime("%-d %b %Y")
    extra = (f", by {by}" + (f", credit: {rec['credit']}" if rec.get("credit") else "") + (f", source: {rec['source']}" if rec.get("source") else "")) if lic != "CC0-1.0" else ""
    rel = os.path.relpath(dst, P)
    line = f'- {rel}: "{title}", {iid}, licence {lic}{extra}' + (f" (level {gain:+g} dB)" if gain else "") + (f" ({note})" if note else "")
    head = (f"{'Music' if kind == 'music' else 'Sound effects'} (OpenFilm library, `scripts/oflib.py take`, `openfilm media get {kind}-search`; "
            "48 kHz wav)")
    _add_line(os.path.join(P, "credits.md"), head, line)
    cat = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(P))), "zvuky", "ZVUKY-KATALOG.md")
    if os.path.exists(cat):
        _add_line(cat, "Soubory dílů z OpenFilmu (zapisuje scripts/oflib.py)", f'- {os.path.basename(os.path.abspath(P))}/{rel}: "{title}", {iid}, {lic}, {today}')
    dur, lu, pkv = _measure(dst)
    print(f"took {iid} -> {rel} ({lic}); {dur:.2f} s, {lu} LUFS, peak {pkv} dBFS; credits.md" + (" + ZVUKY-KATALOG.md" if os.path.exists(cat) else ""))
    print(f"use: sound column `sfx {name} @\"word\"` or `amb {name}`" if kind == "sfx" else "use: engine audio picks P/music/*.wav by mood (engine/audio.py file_bed)")


if __name__ == "__main__":
    a = sys.argv[1:]
    def opt(k, d=None):
        return a[a.index(k) + 1] if k in a else d
    if a[:1] == ["search"] and len(a) >= 3: search(a[1], a[2], int(opt("--limit", 6)), opt("--sec"))
    elif a[:1] == ["take"] and len(a) >= 4: take(a[1], a[2], a[3], float(opt("--gain", 0)), opt("--note"), "--force" in a)
    else: print(__doc__)
