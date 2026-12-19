"""Where every gates.json number comes from, and whether it may block (8 Dec 2026, Fable process §2).

gates.json "_src" names a source for each key as "<section>.<key>" (format sub-sections share the key: "script.questions_max").
Class rule (Fable §2): a number BLOCKS when the template states it as measured or absolute and the engine measures it on the
artifact; it WARNS when the template calls it provisional / an estimate / an upper estimate, or when it is a density that
depends on the story. A source starting with "warn" = guidance. A key with no source at all can only warn.
RM_GATESRC_OLD=1: the severities before 8 Dec 23:20 (every lint keeps its own hard-coded ERROR / WARN).
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SRC = None


def src():
    global _SRC
    if _SRC is None:
        try: _SRC = json.load(open(os.path.join(ROOT, "comradeyou", "gates.json"), encoding="utf-8")).get("_src", {})
        except Exception: _SRC = {}
    return _SRC


def blocks(key, old=True):
    """True when gates.json key `section.key` may block. `old` = what the lint did before (kept with RM_GATESRC_OLD=1)."""
    if os.environ.get("RM_GATESRC_OLD") == "1": return old
    s = src().get(key)
    return bool(s) and not str(s).lower().startswith("warn")


def level(key, old="ERROR"):
    return "ERROR" if blocks(key, old == "ERROR") else "WARN"
