"""28. 11. 2026: composition checks for `plan` (film grammar: rule of thirds, lead room, 180-degree rule, screen
direction, depth staging, shot-size variety). Advisory lines prefixed 'COMPOSE:' - they do not stop the render."""
W = 1920.0


def _chars(sp):
    return [c for c in sp.get("chars", []) if isinstance(c, dict)]


def _walk_dir(c):
    if c.get("walk"): return 1 if c["walk"][1] > c["walk"][0] else -1
    for a in c.get("acts", []) or []:
        if a.get("do") == "walk" and "to" in a: return 1 if float(a["to"]) > float(c.get("x", 960)) else -1
    if c.get("enter"): return 1 if c["enter"] == "left" else -1
    if c.get("exit"): return 1 if c["exit"] == "right" else -1
    return 0


def check(story, tl, built=None):
    out = []; shots = story.get("shots", []); kinds = []
    axis = {}  # set -> {char id: side ('L'/'R')} from the last wide two-shot (the 180-degree line)
    prev_walk = None
    for i, sp in enumerate(shots):
        k = sp.get("kind", "wide"); kinds.append(k); cs = [c_ for c_ in _chars(sp) if c_.get("ride") is None]; st = sp.get("set")  # 1. 12.: riders on a float are placed by the float
        if k == "wide" and cs:
            still = [c for c in cs if not _walk_dir(c) and not c.get("acts")]
            # lead room: someone in profile looking at the near edge
            for c in still:
                x = float(c.get("x", 960)); f = float(c.get("face", 0) or 0)
                if (c.get("view") == "profile" or abs(f) > .6) and ((f > 0 and x > W * .72) or (f < 0 and x < W * .28)):
                    out.append(f"shot {i}: {c['id']} looks toward the near edge (x {x:.0f}) - give lead room: put them in the opposite third")
            # thirds: a single still figure close to dead centre without a reason
            if len(cs) == 1 and still and not sp.get("symmetric"):
                x = float(still[0].get("x", 960))
                if abs(x - W / 2) < 110: out.append(f"shot {i}: {still[0]['id']} stands in the dead centre - move to a third (x ~640 / ~1280) or mark the shot \"symmetric\": true")
            # depth: two or more figures on the same ground line
            ys = [float(c.get("y", 1050)) for c in cs]
            if len(cs) >= 2 and max(ys) - min(ys) < 20 and not any(c.get("sit") for c in cs):
                out.append(f"shot {i}: {len(cs)} figures on one ground line - stage someone deeper (y) for depth")
            # remember the 180-degree line for this set
            if len(cs) >= 2 and st:
                srt = sorted(cs, key=lambda c: float(c.get("x", 960)))
                axis[st] = {srt[0]["id"].split("_")[0]: "L", srt[-1]["id"].split("_")[0]: "R"}
            # screen direction across consecutive walking shots
            for c in cs:
                dv = _walk_dir(c)
                if dv:
                    who = c["id"].split("_")[0]
                    if prev_walk and prev_walk[0] == who and prev_walk[1] != dv and prev_walk[2] == i - 1 and prev_walk[3] != st:
                        out.append(f"shot {i}: {who} walks the other way than in shot {i - 1} - keep the screen direction (or show the turn)")
                    prev_walk = (who, dv, i, st)
        if k == "closeup" and st in axis and sp.get("who"):
            who = sp["who"].split("_")[0]; side = sp.get("side")
            want = axis[st].get(who)
            if want and side and (side[0].upper() != want):
                out.append(f"shot {i}: closeup of {who} on the {side} - in the wide shot {who} is on the {'left' if want == 'L' else 'right'}: keep the 180-degree line (side \"{'left' if want == 'L' else 'right'}\")")
    # rhythm: a long hold needs an inner beat (camera move, action, beat, label, prop pop)
    for i, sp in enumerate(shots):
        try: sh = tl.shots[i]; dur = (sh["f1"] - sh["f0"]) / float(__import__("engine.kit", fromlist=["FPS"]).FPS)
        except Exception: continue
        if sp.get("kind", "wide") in ("title",) or dur < 8.0: continue
        inner = bool(sp.get("cam") or sp.get("beats") or sp.get("labels") or sp.get("props") or sp.get("stamp"))
        inner = inner or bool(sp.get("views") and len(sp["views"]) > 1 or sp.get("move") or sp.get("names") or (sp.get("chart") or {}).get("real_at"))  # 3. 12. (P4): maps / charts
        inner = inner or any(c.get("acts") or c.get("beats") or c.get("walk") or c.get("talk") for c in _chars(sp))
        if (story.get("camera") or {}).get("auto_push") is False:  # 3. 12. (P6): static default - no push as decoration; a marked hold is fine
            if not inner and not sp.get("hold"): out.append(f"shot {i}: {dur:.1f} s hold without an inner beat - add a gesture, an insert or a cut, or mark a deliberate hold \"hold\": true")
        elif not inner: out.append(f"shot {i}: {dur:.1f} s hold without an inner beat - add a slow push (\"cam\": {{\"move\": \"push_soft\"}}), a gesture, or cut")
    if built:  # 28. 11.: geometry checks on the built shots (tangents, crops at joints, eye trace across cuts)
        from .kit import head_cy, hip_h
        prev_focus = None
        for i in sorted(built):
            sh = built[i]
            if getattr(sh, "card", False) or not getattr(sh, "actors", None):
                prev_focus = None; continue
            a = sh.actors[0]
            if a.d.get("ride") is not None: prev_focus = None; continue  # 1. 12.: a rider's place is known only while drawing
            try:
                hx, hy = float(a.x), float(a.y + a.s * head_cy(a.look))
                if a.d.get("sit") and hasattr(sh, "seat"): hy += (sh.seat() - 18 * a.s) - (a.y - hip_h(a.look) * a.s)  # seated head
                elif a.d.get("acts"): continue  # starts an action: checked where it ends up, not here
            except Exception: continue
            if sh.kind == "wide":
                info = getattr(sh, "info", {}) or {}
                for (x0, y0, x1, y1) in info.get("windows", []) or []:
                    for ex in (x0, x1):
                        if abs(hx - ex) < 70 * a.s and y0 < hy < y1: out.append(f"shot {i}: {a.d.get('id')}'s head sits on the window edge (x {ex:.0f}) - move a little so the edge doesn't cut the head")
                    for ey in (y0, y1):
                        if abs(hy - ey) < 40 * a.s and x0 < hx < x1: out.append(f"shot {i}: {a.d.get('id')}'s head touches the window frame line (y {ey:.0f})")
                for b in info.get("bulbs", []) or []:
                    if abs(b[0] - hx) < 60 and 0 < hy - b[1] < 260: out.append(f"shot {i}: the lamp grows out of {a.d.get('id')}'s head - shift the figure sideways")
            if sh.kind in ("closeup", "medium", "ots"):
                for nm, ly in (("hips", -hip_h(a.look)), ("knees", -hip_h(a.look) * .5)):
                    sy = a.y + a.s * ly
                    if abs(sy - 1080) < 30: out.append(f"shot {i}: the frame edge cuts {a.d.get('id')} exactly at the {nm} - frame a bit higher or lower")
            fcs = (hx, hy)
            if prev_focus and abs(fcs[0] - prev_focus[0]) > W * .55:
                out.append(f"shot {i}: the eye has to jump across the frame after the cut ({prev_focus[0]:.0f} -> {fcs[0]:.0f}) - put the new subject nearer where the last one was")
            prev_focus = fcs
    # shot-size variety
    n = len(kinds)
    if n >= 12:
        wc = sum(1 for k in kinds if k in ("wide", "closeup"))
        if "medium" not in kinds and "ots" not in kinds and wc / n > .6:
            out.append(f"{wc} of {n} shots are wide or closeup - add medium / over-the-shoulder shots for variety")
    return out
