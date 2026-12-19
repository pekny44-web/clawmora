#!/usr/bin/env python3
"""Independent Fable check of one stage (8 Dec 2026, Fable workflow item 9).

    python3 scripts/fable_check.py <slug> F1|F2|F3 [--model claude-fable-5-2] [--effort high] [--dry]

F1 before G2 (script locks the VO), F2 before G3 (shot package), F3 before G4 (animatic, contact sheets as images).
Files per check and the check prompts: comradeyou/fable-checks.md (one section per check).
Key: env ANTHROPIC_API_KEY, else ~/.config/anthropic_key (never in the repo). Writes comradeyou/episodes/<slug>/checks/F<n>.md with the
verdict, usage and cost; the assistant answers every defect there (accept / reject + reason). At most one re-check per gate.
--dry counts tokens only (free). Output: max_tokens 64000 with adaptive thinking and output_config.effort (default
"high" = the API default, set explicitly; 10 Dec: at 24000 the thinking used up the limit and no verdict came back).
"""
import base64, datetime, glob, json, os, re, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _chpaths():  # 11. 12.: channel folders (engine/chpaths.py, standard library only, loaded without the engine package)
    import importlib.util as _u
    sp = _u.spec_from_file_location("chpaths", os.path.join(ROOT, "engine", "chpaths.py")); m = _u.module_from_spec(sp); sp.loader.exec_module(m); return m


_P = [None]  # the episode folder once main() knows it
MAX_TOK = 64000  # 10 Dec: a 6k-token review used ~30k output tokens; 24000 ran out in thinking
EST_OUT = 30000
PRICE = {"claude-fable-5-2": (8e-6, 40e-6), "claude-opus-5-5": (4e-6, 20e-6)}


def section(name):
    txt = open(_chpaths().channel_file("fable-checks.md", _P[0]), encoding="utf-8").read()
    m = re.search(rf"^## {name}\b.*?$(.*?)(?=^## |\Z)", txt, re.S | re.M)
    if not m: sys.exit(f"comradeyou/fable-checks.md has no section '## {name}'")
    return m.group(1)


def files_of(sec):
    m = re.search(r"^FILES:\s*(.+)$", sec, re.M)
    return [f.strip() for f in m.group(1).split(",")] if m else []


def prompt_of(sec):
    m = re.search(r"```(?:text)?\n(.*?)```", sec, re.S)
    return m.group(1) if m else sec


def main():
    if len(sys.argv) < 3: sys.exit(__doc__)
    slug, chk = sys.argv[1], sys.argv[2].upper()
    model = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else "claude-fable-5-2"
    effort = sys.argv[sys.argv.index("--effort") + 1] if "--effort" in sys.argv else "high"
    if effort not in ("low", "medium", "high", "xhigh", "max"): sys.exit(f"--effort {effort}: use low | medium | high | xhigh | max")
    P = _chpaths().episode_dir(slug); _P[0] = P
    if not os.path.isdir(P): sys.exit(f"no episode folder {os.path.relpath(P, ROOT)}")
    led = os.path.join(P, "checks", "ledger.jsonl")  # paid checks with a verdict; max one re-check, counted before any money is spent
    done = [json.loads(l) for l in open(led, encoding="utf-8")] if os.path.exists(led) else []
    done = [r for r in done if r["check"] == chk and r.get("verdict")]
    dry = "--dry" in sys.argv
    if not dry and len(done) >= 2: sys.exit(f"{chk}: checked and re-checked already (max one re-check per gate)")
    if not dry and chk in ("F1", "F2") and subprocess.call([sys.executable, "-m", "engine", "lint-script" if chk == "F1" else "lint-shots", P], cwd=ROOT,
                                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL):
        sys.exit(f"{chk}: lint has errors - fix them first, the check costs money")
    common, sec = section("COMMON"), section(chk)
    content, images, missing = [], [], []
    for f in files_of(common) + files_of(sec):
        f = f.replace("<slug>", slug)
        if f.startswith("<prev2>/"):  # the two most recent other episodes (by G2 approval)
            sys.path.insert(0, ROOT); from engine.scriptlint import _prev_briefs
            hits = [os.path.join(os.path.dirname(P), d, f.split("/", 1)[1]) for _, d, _h in _prev_briefs(P)[:2]]
            hits = [h for h in hits if os.path.exists(h)]
            if not hits: missing.append(f)
        else:
            hits = sorted(glob.glob(os.path.join(ROOT, f)))
            if not hits: missing.append(f)
        if not hits: continue
        for h in hits:
            rel = os.path.relpath(h, ROOT)
            if h.lower().endswith((".jpg", ".jpeg", ".png")):
                images.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg" if h.lower().endswith(("jpg", "jpeg")) else "image/png",
                                                           "data": base64.b64encode(open(h, "rb").read()).decode()}})
                content.append({"type": "text", "text": f"(image above: {rel})"})
            else:
                content.append({"type": "text", "text": f'<document path="{rel}">\n{open(h, encoding="utf-8").read()}\n</document>'})
    if missing: print("missing (not sent):", ", ".join(missing))
    own = [m for m in missing if not m.startswith("<prev2>")]
    if own and "--partial" not in sys.argv and not dry: sys.exit("missing: " + ", ".join(own) + " (create them, or --partial)")
    if len(images) > 10:  # F3: at most 10 sheets, sampled evenly
        keep = [images[round(k * (len(images) - 1) / 9)] for k in range(10)]; images = keep; print("images sent: 10 sampled")
    blocks = []
    for c in content:  # keep each image next to its caption
        if c["text"].startswith("(image above") and images: blocks.append(images.pop(0))
        blocks.append(c)
    sys.path.insert(0, ROOT)
    from engine.scriptlint import _hdr
    fmt = ((_hdr(os.path.join(P, "brief.md")).get("format") or "MID").split() or ["MID"])[0].upper()
    blocks.append({"type": "text", "text": (prompt_of(common) + "\n" + prompt_of(sec)).replace("{SHORT | SIX | MID | LONG}", fmt).replace("{SHORT | MID | LONG}", fmt)})
    key = os.environ.get("ANTHROPIC_API_KEY") or open(os.path.expanduser("~/.config/anthropic_key")).read().strip()
    H = {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"}
    msgs = [{"role": "user", "content": blocks}]
    if "--dry" in sys.argv:
        r = urllib.request.Request("https://api.anthropic.com/v1/messages/count_tokens", data=json.dumps({"model": model, "messages": msgs}).encode(), headers=H)
        n = json.loads(urllib.request.urlopen(r, timeout=60).read())["input_tokens"]
        pi, po = PRICE.get(model, PRICE["claude-fable-5-2"])
        print(f"{chk} {slug}: {n} input tokens = ${n * pi:.2f} in + ~${EST_OUT * po:.2f} out (est.), at most ${n * pi + MAX_TOK * po:.2f} (effort {effort})"); return
    body = {"model": model, "max_tokens": MAX_TOK, "thinking": {"type": "adaptive"}, "output_config": {"effort": effort}, "messages": msgs}
    try: out = json.loads(urllib.request.urlopen(urllib.request.Request("https://api.anthropic.com/v1/messages", data=json.dumps(body).encode(), headers=H), timeout=900).read())
    except urllib.error.HTTPError as e: sys.exit(f"HTTP {e.code}: {e.read().decode()[:400]}")
    u = out["usage"]; pi, po = PRICE.get(model, PRICE["claude-fable-5-2"]); cost = u["input_tokens"] * pi + u["output_tokens"] * po
    txt = "".join(b["text"] for b in out["content"] if b["type"] == "text")
    os.makedirs(os.path.join(P, "checks"), exist_ok=True)
    m = re.search(r"VERDICT:\s*(PASS|FIX|STOP)", txt); verdict = m.group(1) if m else None
    open(led, "a", encoding="utf-8").write(json.dumps(dict(check=chk, date=f"{datetime.datetime.now():%Y-%m-%d %H:%M}", model=model, verdict=verdict,
                                                           stop=out.get("stop_reason"), cost=round(cost, 2))) + "\n")
    if not verdict: sys.exit(f"{chk}: no verdict in the answer (stop_reason {out.get('stop_reason')}, ${cost:.2f} spent, not counted) - raise max_tokens")
    dst = os.path.join(P, "checks", f"{chk}-recheck.md" if done else f"{chk}.md")
    open(dst, "w", encoding="utf-8").write(f"# {chk} {slug} ({datetime.datetime.now():%Y-%m-%d %H:%M}, {model}, "
                                           f"{u['input_tokens']} in / {u['output_tokens']} out, ${cost:.2f})\n\n{txt}\n\n## Answers (assistant)\n")
    print(txt); print(f"\n-> {os.path.relpath(dst, ROOT)}  usage {u['input_tokens']} in / {u['output_tokens']} out = ${cost:.2f}")


if __name__ == "__main__":
    main()
