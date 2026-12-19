"""Channel cast (Mental Tips, 24. 11. 2026): Mia, Leo and the ghost defined once, inside the engine.

In story.json a cast entry can start from a channel character and change only the outfit:
  "mia":      "mia"                                                   (her default look: sage pajamas)
  "mia_work": {"base": "mia", "outfit": "blouse_skirt", "color": "#F2E6CF", "skirt": "#2E3A4F", "hair": "wavy_bun"}
  "leo":      {"base": "leo", "color": "#7E9BC8"}
The face, skin, hair colour and rig of a channel character are locked (identity never drifts between videos);
`plan` reports any attempt to change them. Mia may wear her hair down ("wavy") or up ("wavy_bun").
Add "unlock": true to a cast entry only for a deliberate exception (dream sequence, costume).
"""
from . import kit, render

CHANNEL = {
    "mia": {"skin": "light", "outfit": "pajamas", "color": "#9AA582", "hair": "wavy", "hair_col": "#DE9A45", "lashes": True, "lips": "#D9737A",
            "mia5": True, "brow_col": "#795034"},  # look v5 (26. 11. 2026): golden wavy mane from the user's Flow references
    "mia_v4": {"skin": "light", "outfit": "pajamas", "color": "#9AA582", "hair": "wavy", "hair_col": "#C9A45E", "lashes": True, "lips": "#D9737A"},  # episodes 1-4
    "leo": {"skin": "light", "outfit": "tshirt", "color": "#9A9A9E", "hair": "messy", "hair_col": "#5E3B23", "pants": "#3A3A42",
            "leo5": True, "brow_col": "#3B2415", "chin": .13},  # look v5 (26. 11. 2026): tall tousled hair from the user's Flow references
    "leo_v4": {"skin": "light", "outfit": "tshirt", "color": "#9A9A9E", "hair": "messy", "hair_col": "#5A3A22", "pants": "#3A3A42"},  # episodes 1-6
    "boo": {"kind": "ghost"},
}
LOCKED = ("skin", "hair", "hair_col", "mia5", "leo5", "chin", "brow_col", "lashes", "lips", "eye_col", "rig", "blush", "beard", "glasses", "kind")
ALLOWED = {"mia": {"hair": ("wavy", "wavy_bun", "ponytail")}, "mia_v4": {"hair": ("wavy", "wavy_bun")}}
WARN = []

_orig = render.make_look


def expand(d, key=None):
    """Resolve "base" / string cast entries into a full spec; record identity changes in WARN."""
    if isinstance(d, str): d = {"base": d}
    base = d.get("base")
    if not base: return d
    if base not in CHANNEL: WARN.append(f"cast '{key}': unknown base '{base}' ({', '.join(CHANNEL)})"); return {k: v for k, v in d.items() if k != "base"}
    out = dict(CHANNEL[base])
    for k, v in d.items():
        if k in ("base", "unlock"): continue
        if k in LOCKED and v != out.get(k) and not d.get("unlock") and v not in ALLOWED.get(base, {}).get(k, ()):
            WARN.append(f"cast '{key}': '{k}' of {base} is locked ({out.get(k)!r}), ignored {v!r} (\"unlock\": true for a deliberate exception)"); continue
        out[k] = v
    return out


def make_look(d, key=None): return _orig(expand(d, key))


def install():
    if getattr(render.make_look, "_channel", False): return
    make_look._channel = True; render.make_look = make_look; kit.make_look = make_look
    ol = render.load_project

    def load_project(P):
        import json, os
        WARN.clear()
        story = json.load(open(os.path.join(P, "story.json"), encoding="utf-8"))
        for k, v in list(story.get("cast", {}).items()): expand(v, k)  # collect warnings with names
        n = len(WARN); r = ol(P); del WARN[n:]; return r
    render.load_project = load_project


install()
