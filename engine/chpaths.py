"""chpaths: which channel folder an episode belongs to (11 Dec 2026, repo split per channel, his word 06:46).

Layout: the repo root is the shared engine; each channel is a folder with its own gates.json, say.json,
fable-checks.md and episodes/ (ComradeYou: comradeyou/). An episode at <root>/<channel>/episodes/<slug> uses
<root>/<channel>/gates.json; anything else (selftest, examples, no path) falls back to comradeyou/.
RM_CHPATHS_OLD=1 = always comradeyou/ (the layout before 11 Dec).
Standard library only, so scripts/ can load it by file path without importing the engine package.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT = "comradeyou"


def channel_dir(P=None):
    if os.environ.get("RM_CHPATHS_OLD") != "1" and P:
        d = os.path.abspath(P)
        while d != os.path.dirname(d):
            if os.path.basename(os.path.dirname(d)) == "episodes":
                ch = os.path.dirname(os.path.dirname(d))
                if os.path.exists(os.path.join(ch, "gates.json")): return ch
            d = os.path.dirname(d)
    return os.path.join(ROOT, DEFAULT)


def channel_file(name, P=None):
    """<channel>/<name>, e.g. channel_file("gates.json", P)."""
    return os.path.join(channel_dir(P), name)


def episode_dir(slug):
    """<root>/<channel>/episodes/<slug> for the first channel that has it; default channel if none."""
    for ch in sorted(os.listdir(ROOT)):
        p = os.path.join(ROOT, ch, "episodes", slug)
        if os.path.isdir(p) and os.path.exists(os.path.join(ROOT, ch, "gates.json")): return p
    return os.path.join(ROOT, DEFAULT, "episodes", slug)
