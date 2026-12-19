"""14. 12. 2026 (his "A" 07:18, b59 window 6): sound from the shot list's `sound` column.

Why: cy-direct §9 and INSTRUKCE "Sound" plan sound with the picture (music moves, key SFX, place sound per set, written in
the shot list), but `build` rebuilds every recipe shot, so a hand-written "sfx" / "ambience" / "music" in story.json never
survived and the shot list had no cell for them.

Cell `sound` (optional column after `recipe` / `text`), items separated by `;`:
    sfx sonar_ping @"sonar"       an effect on the cue word (also @+1.2 = 1.2 s into the shot; no cue = 0.1 s in)
    sfx charge_near @"blasts" x3  three of them, 0.45 s apart (a burst; x2..x8)
    amb sub_silent+drip           the shot's place sound, replacing the set's default (`amb none` = silence of place)
    music drop @"word"            a music move: drop / stop / swell (on the word; no cue = the cut)
    -                             nothing (the set's default place sound, no effect)
build writes "sfx": [{"name", "at"}], "ambience": [...], "music" / "music_at" on the shot (engine/audio.py reads them).
RM_SOUNDCOL_OLD=1 = the column is ignored.
"""
import os
import re

OFF = os.environ.get("RM_SOUNDCOL_OLD") == "1"
KINDS = ("sfx", "amb", "music")
MOVES = ("drop", "stop", "swell")
_CUE = re.compile(r'@"([^"]+)"|@(\S+)')
_REP = re.compile(r"\s[x×](\d)\b")
GAP = .45  # s between the effects of a burst


def parse(cell):
    """-> (spec dict, [(level, problem)], [cue words])"""
    cell = (cell or "").strip(); spec, bad, cues = {}, [], []
    if cell in ("", "-", "—"): return spec, bad, cues
    for part in [p.strip() for p in cell.split(";") if p.strip()]:
        m = _CUE.search(part); at = (m.group(1) or m.group(2)) if m else None
        rp = _REP.search(" " + part); n = int(rp.group(1)) if rp else 1
        body = _REP.sub("", " " + _CUE.sub("", part)).strip()
        kind, _, val = body.partition(" "); kind = kind.lower(); val = val.strip()
        if kind not in KINDS: bad.append(("ERROR", f"sound '{part}': kind must be one of {', '.join(KINDS)}")); continue
        if not val: bad.append(("ERROR", f"sound '{part}': no name")); continue
        if at and not at.startswith("+"): cues.append(at)
        if kind == "sfx":
            if not 1 <= n <= 8: bad.append(("ERROR", f"sound '{part}': x{n}, a burst is x2..x8")); n = max(1, min(8, n))
            a0 = at or "+0.1"
            for k in range(n):
                spec.setdefault("sfx", []).append({"name": val, "at": a0, **({"after": round(k * GAP, 2)} if k else {})})
        elif kind == "amb":
            if "amb" in [k for k, *_ in spec.get("_k", [])] or "ambience" in spec: bad.append(("ERROR", f"sound '{part}': one amb per shot (join layers with +)")); continue
            spec["ambience"] = [] if val.lower() == "none" else [a.strip() for a in val.split("+") if a.strip()]
        else:
            if val.lower() not in MOVES: bad.append(("ERROR", f"sound '{part}': music move must be one of {', '.join(MOVES)}")); continue
            if "music" in spec: bad.append(("ERROR", f"sound '{part}': one music move per shot")); continue
            spec["music"] = val.lower()
            if at: spec["music_at"] = at
    return spec, bad, cues
