"""29. 11. 2026: retention + editing checks for `plan` (lines prefixed 'EDIT:', advisory - they never stop a render).

From the research report (claude/PRAVIDLA-ANIMACE-REZIE-RETENCE.md):
- the first 30 s are the fastest part: shots of 3-5 s; the central image is seen within 15 s (story "central": [icon / prop names])
- a big visual reset (chapter card / title / map / newspaper / graphic / new set) at least every ~2 min
- the central image as an insert ~3x: in the opening, around the middle, in the payoff
- the bigger the face, the shorter the shot: a closeup over ~6 s needs a reason ("hold": true)
- a hold over ~12 s with nothing moving needs a reason (acts, a camera move or "hold": true)
- never the same camera move on two shots in a row; no two closeups of the same person in a row
- mirror ending: the last world shot returns to the set of the first one (same composition, one thing changed)"""

GRAPHIC = {"title", "table", "icon", "counter", "chart", "versus", "list", "map", "newspaper", "card", "chapter", "stamp", "quote", "paper_map", "plan_chart"}  # 3. 12. (P4)


def _dur(s): return (s.get("t1") or s.get("v1") or s["t0"]) - s["t0"]


def _names(sp):
    out = set()
    for key in ("icons", "props"):
        for it in sp.get(key, []) or []:
            if isinstance(it, dict): out.add(it.get("name") or it.get("icon"))
    for k_, v_ in sp.items():
        if isinstance(v_, bool) and v_: out.add(k_)  # set options like "foil": true
        if k_ == "holding" or (isinstance(v_, str) and k_ in ("holding", "prop")): out.add(v_)
    for c in sp.get("chars", []) or []:
        if c.get("holding"): out.add(c["holding"])
        out.add(c.get("id"))
    if sp.get("who"): out.add(sp["who"])
    return out


def check(story, tl):
    out = []; shots = tl.shots
    if not shots: return out
    end = max((s.get("t1") or s.get("v1") or s["t0"]) for s in shots)
    # opening pace
    op = [s for s in shots if s["t0"] < 30]
    if op:
        avg = sum(min(_dur(s), 30 - s["t0"]) for s in op) / len(op)
        if avg > 5.5: out.append(f"opening 0-30 s: average shot {avg:.1f} s - cut faster (3-5 s) in the first 30 s")
    central = set(story.get("central", []) or [])
    if central:
        hits = [s["t0"] for s in shots if _names(s["spec"]) & central]
        if not hits or hits[0] > 15: out.append(f"central image {sorted(central)} first seen at {hits[0]:.0f} s" if hits else f"central image {sorted(central)} never shown")
        else:
            for lbl, a_, b_ in (("middle", .35, .65), ("payoff", .8, 1.01)):
                if not any(a_ * end <= h <= b_ * end for h in hits): out.append(f"central image {sorted(central)} missing in the {lbl} ({a_ * end:.0f}-{min(b_, 1) * end:.0f} s)")
    # resets every ~2 min
    resets = [0.0]; prev_set = None
    for s in shots:
        sp = s["spec"]; k = sp.get("kind", "wide")
        if k in GRAPHIC or sp.get("chapter") or (sp.get("set") and prev_set and sp.get("set") != prev_set): resets.append(s["t0"])
        if sp.get("set"): prev_set = sp.get("set")
    resets.append(end)
    for a_, b_ in zip(resets, resets[1:]):
        if b_ - a_ > 150: out.append(f"{a_:.0f}-{b_:.0f} s: {b_ - a_:.0f} s without a big visual reset (chapter card, map, newspaper, graphic or a new place) - add one about every 2 min")
    # shot by shot
    prev = None
    for i, s in enumerate(shots):
        sp = s["spec"]; k = sp.get("kind", "wide"); d = _dur(s)
        moving = bool(sp.get("cam") or any(c.get("acts") or c.get("walk") for c in sp.get("chars", []) or []))
        if k == "closeup" and d > 6.5 and not sp.get("hold"): out.append(f"shot {i}: closeup {d:.1f} s - the bigger the face the shorter the shot; split it or mark \"hold\": true")
        if d > 12 and not moving and not sp.get("hold") and k not in GRAPHIC: out.append(f"shot {i}: {d:.1f} s with nothing moving - add an action, a slow camera move or mark \"hold\": true")
        if prev is not None:
            pk = prev.get("kind", "wide")
            from .camx import is_static as _st6  # 3. 12. (P6)
            if sp.get("cam") and sp.get("cam") == prev.get("cam") and not sp.get("repeat") and not _st6(sp.get("cam")): out.append(f"shot {i}: same camera move '{sp['cam']}' as the shot before")
            if k == pk == "closeup" and sp.get("who") and sp.get("who") == prev.get("who") and not sp.get("repeat"): out.append(f"shot {i}: two closeups of {sp['who']} in a row - jump cut; change size or angle")
        prev = sp
    world = [s["spec"] for s in shots if s["spec"].get("set") and s["spec"].get("kind", "wide") not in GRAPHIC]
    _open = story.get("mirror") if isinstance(locals().get("story"), dict) else None  # P15: the story may name the opening place it mirrors
    if len(world) > 4 and (_open or world[0].get("set")) != world[-1].get("set"):
        out.append(f"mirror ending: the last world shot ({world[-1].get('set')}) is not in the opening place ({world[0].get('set')})")
    return out
