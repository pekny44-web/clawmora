#!/usr/bin/env python3
"""One research question to Fable over the API (8 Dec 2026): files + a prompt -> answer file with usage and cost.

    python3 scripts/fable_ask.py <prompt.md> <answer.md> [--model claude-fable-5-2] [--max-usd 7] [--dry]

<prompt.md>: a line "FILES: a, b, c" (repo paths) and the prompt in a ```text block. --dry estimates the cost offline
(words / 0.75 tokens), sends nothing. Key: env ANTHROPIC_API_KEY, else ~/.config/anthropic_key (never in the repo).
"""
import datetime, json, os, re, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRICE = {"claude-fable-5-2": (8e-6, 40e-6), "claude-opus-5-5": (4e-6, 20e-6)}


def main():
    src, dst = sys.argv[1], sys.argv[2]
    model = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else "claude-fable-5-2"
    t = open(src, encoding="utf-8").read()
    files = [f.strip() for f in re.search(r"^FILES:\s*(.+)$", t, re.M).group(1).split(",")]
    prompt = re.search(r"```text\n(.*?)```", t, re.S).group(1)
    blocks, words = [], len(prompt.split())
    for f in files:
        p = os.path.join(ROOT, f)
        if not os.path.exists(p): sys.exit(f"missing: {f}")
        body = open(p, encoding="utf-8").read(); words += len(body.split())
        blocks.append({"type": "text", "text": f'<document path="{f}">\n{body}\n</document>'})
    blocks.append({"type": "text", "text": prompt})
    pi, po = PRICE.get(model, PRICE["claude-fable-5-2"])
    mt = 64000  # 12 Dec: --max-usd D = output budget from a dollar cap (his "limit 7 dolarů", 14:40), so thinking does not eat the answer; default unchanged
    if "--max-usd" in sys.argv: mt = max(1000, min(128000, int((float(sys.argv[sys.argv.index("--max-usd") + 1]) - int(words / 0.75) * pi) / po)))
    if "--dry" in sys.argv:
        n = int(words / 0.75); print(f"{len(files)} files, ~{n} input tokens = ${n * pi:.2f} in + max ${mt * po:.2f} out ({mt} tokens)"); return
    key = os.environ.get("ANTHROPIC_API_KEY") or open(os.path.expanduser("~/.config/anthropic_key")).read().strip()
    H = {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"}
    body = {"model": model, "max_tokens": mt, "thinking": {"type": "adaptive"}, "output_config": {"effort": "medium"}, "messages": [{"role": "user", "content": blocks}]}
    try: out = json.loads(urllib.request.urlopen(urllib.request.Request("https://api.anthropic.com/v1/messages", data=json.dumps(body).encode(), headers=H), timeout=1200).read())
    except urllib.error.HTTPError as e: sys.exit(f"HTTP {e.code}: {e.read().decode()[:400]}")
    if not "".join(b.get("text", "") for b in out["content"] if b["type"] == "text").strip(): print("WARNING: no text in the answer (thinking used the budget)")
    u = out["usage"]; cost = u["input_tokens"] * pi + u["output_tokens"] * po
    txt = "".join(b["text"] for b in out["content"] if b["type"] == "text")
    open(dst, "w", encoding="utf-8").write(f"# Fable answer ({datetime.datetime.now():%Y-%m-%d %H:%M}, {model}, ${cost:.2f}, "
                                            f"stop {out.get('stop_reason')}) - UNVERIFIED until judged line by line\nPrompt: {os.path.relpath(src, ROOT)}\n\n{txt}\n")
    print(f"-> {dst}: {u['input_tokens']} in / {u['output_tokens']} out = ${cost:.2f}, stop {out.get('stop_reason')}")


if __name__ == "__main__":
    main()
