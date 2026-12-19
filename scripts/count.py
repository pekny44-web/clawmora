"""count: the one way to count characters and words in this repo (11 Dec 2026, his word 06:29).

    python3 scripts/count.py <file> [<file> ...]

Both Claude and Muse quote these numbers, never their own estimate or `wc` (wc -m counts bytes in the C locale:
INSTRUKCE.md gave 19,702 with wc and 19,614 here).
- chars       = Unicode characters of the text with trailing newlines removed (spaces and line breaks included);
                this is what a text box (e.g. claude.ai project instructions) counts.
- chars_nospace = the same without any whitespace.
- words       = lint-script's word rule (engine/scriptlint.py WORD, read from that file, not copied):
                letters/digits joined by ' ’ or - count as one word ("Škoda", "twenty-four", "don't").
Real VO length comes from timing.json, not from a word count.
No third-party packages; Python 3 only.
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _word_re():
    src = open(os.path.join(ROOT, "engine", "scriptlint.py"), encoding="utf-8").read()
    m = re.search(r'^WORD = re\.compile\((r".*?")\)', src, re.M)
    return re.compile(eval(m.group(1)))


def count(path, WORD=None):
    WORD = WORD or _word_re()
    t = open(path, encoding="utf-8").read().rstrip("\n")
    r = dict(file=os.path.relpath(os.path.abspath(path), ROOT), chars=len(t), chars_nospace=len(re.sub(r"\s", "", t)),
             words=len(WORD.findall(t)))
    return r


if __name__ == "__main__":
    if len(sys.argv) < 2: print(__doc__); sys.exit(1)
    W = _word_re()
    for p in sys.argv[1:]:
        r = count(p, W)
        print("  ".join(f"{k}={v:,}" if isinstance(v, int) else f"{k}={v}" for k, v in r.items()))
