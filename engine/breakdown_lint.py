"""Breakdown lint (ComradeYou, 2. 12. 2026 - task 1 of the ep. 4 research handoff; in the engine since 3. 12., run by `plan`).

python3 -m engine.breakdown_lint <P> [--json out.json]
Reads <P>/story.json + <P>/timing.json (+ <P>/breakdown.json when present) and reports, per shot, what the first
version would get wrong BEFORE anyone renders it. No drawing: works from the specs, the timeline and the camera presets.

  L1  label / stamp / lower third outside the 5 % graphics safe area (EBU R95) - also after the camera zoom / push
  L2  label readable too briefly: needs max(1 s, 0.3 s x words) + 0.3 s pop, fully inside the safe area, before the cut
  L7  an icon or a card stands in for an action the breakdown asks for (hands pouring, handing over, writing ...)
  L9  breakdown vs story: cast, props (and who holds them), counts (cups, people sitting, turns ...), weather and season

Every line: shot id, rule, what was expected, what was found. ERROR = must be fixed before stills, WARN = justify or fix.
`plan` prints the same lines prefixed 'LINT:' (rules 71 and 72 in claude/STAV-ENGINE.md).
"""
import json, math, os, re, sys

W, H = 1920, 1080
SAFE_X, SAFE_Y = .05 * W, .05 * H  # EBU R95 graphics safe area: 5 % of the width / height from each edge
POP = .3
ZOOM = dict(wide=1.07, dialogue=1.07, walk=1.07, pov=1.07, closeup=1.05, medium=1.05, ots=1.05, title=1.03, skyline=1.1,
            table=1.08, map=1.06, chart=1.05, counter=1.06, icon=1.06, list=1.05, versus=1.04, crowd=1.07)
PRESETS = dict(push=([1.0, 1.12], None), pull=([1.14, 1.0], None), slow=([1.0, 1.05], None), push_soft=([1.0, 1.12], "head"),
               push_face=([1.0, 1.55], "head60"), pull_face=([1.55, 1.0], "head60r"))
PERSP_SETS = ("park61", "border61", "estate_street", "warsaw_parade", "prague_street")
LABEL_SLOTS = [(330, -5), (560, 4), (780, -3), (200, 5)]

# breakdown object (Czech) -> engine names that show it
PROP_IDS = {"termoska": ("thermos61",), "hrnek": ("thermos_cup", "cups4"), "silonky": ("stockings61",), "kabelka": ("handbag61",),
            "průkaz": ("handbag61",), "rádio": ("radio61",), "koláč": ("cake_bundle",), "noviny": ("newspaper68", "newspaper"),
            "kufr": ("suitcase",), "pes": ("dog",), "balík": ("parcel61",), "káva": ("west_coffee",), "halenka": ("parcel61",),
            "mince": ("coins",), "dopis": ("letter",), "obálka": ("envelope",), "oznámení": ("letter",), "štítek": ("parcel61",),
            "deštník": ("umbrella",), "klíč": ("key",), "záclony": ("curtains",), "drát": ("@border61",), "křída": ("@chalk",),
            "koleje": ("@park61",), "cedule": ("@border61",), "ošoupané": ("@bench",), "okno": ("@berlin_kitchen",),
            "postel": ("@berlin_kitchen",), "dveře": ("@berlin_stairwell",), "lavička": ("@bench",)}
HANDS = re.compile(r"\bruk|\bruce|\bruka|\bruku|podá|nalév|píše|balí|složí|vytáhne|zavře|položí|vkládá|staví|vylévá|zmačk")
SEASON = {"léto": "summer", "podzim": "autumn", "zima": "winter", "zima (podzim)": "autumn", "jaro": "spring"}


def _font():
    try:
        import skia
        from .kit import KALAM
        return lambda s, size: (skia.Font(KALAM, size).measureText(s), skia.Font(KALAM, size).getMetrics())
    except Exception:  # no skia: a Kalam-like estimate
        class M: fAscent, fDescent = 0, 0
        def f(s, size):
            m = M(); m.fAscent, m.fDescent = -.95 * size, .35 * size; return .52 * size * len(s), m
        return f
MEASURE = _font()


def text_box(s, size, max_w):
    w, m = MEASURE(s, size)
    if w > max_w: size *= max_w / w; w, m = MEASURE(s, size)
    return w, -m.fAscent, m.fDescent, size


def head_of(spec):
    """Where push_soft aims (the first actor's head), from the spec alone."""
    k = spec.get("kind", "wide")
    if k in ("closeup", "medium", "ots"):
        x = spec.get("cx", 840 if spec.get("side", "left") == "left" else 1080)
        return x, (480 if k == "closeup" else 400)
    ch = [c for c in spec.get("chars", []) if isinstance(c, dict)]
    if not ch: return 960, 545
    c = ch[0]; y = float(c.get("y", 1000))
    if spec.get("set") in PERSP_SETS: return float(c.get("x", 960)), 520.0  # eye level = horizon (camera 1.6 m)
    return float(c.get("x", 960)), y - 600 * float(c.get("s", 1.0))


def camera(spec, u):
    k = spec.get("kind", "wide"); cam = spec.get("cam") or {}
    z = cam.get("zoom", [1.0, ZOOM.get(k, 1.07)]); f = cam.get("focus", [[960, 545], [960, 545]])
    mv = cam.get("move")
    if mv in PRESETS:
        z, aim = PRESETS[mv]; hx, hy = head_of(spec)
        f = {None: [[960, 545], [960, 545]], "head": [[960, 545], [hx, hy + 80]], "head60": [[960, 545], [hx, hy + 60]],
             "head60r": [[hx, hy + 60], [960, 545]]}[aim]
    if isinstance(f[0], (int, float)): f = [f, f]
    e = u * u * (3 - 2 * u)
    return z[0] + (z[1] - z[0]) * e, f[0][0] + (f[1][0] - f[0][0]) * e, f[0][1] + (f[1][1] - f[0][1]) * e


def to_screen(spec, u, x, y):
    z, fx, fy = camera(spec, u); return (x - fx) * z + W / 2, (y - fy) * z + H / 2


def label_x(spec):
    k = spec.get("kind", "wide")
    if k == "icon": return 960 if len(spec.get("icons", [])) > 1 else 1440
    if k == "table": return 1440 if len(spec.get("items", [])) < 2 else 960
    xs = [float(c.get("x", 960)) for c in spec.get("chars", []) if isinstance(c, dict)]
    if k in ("closeup", "medium", "ots"): xs = [spec.get("cx", 840 if spec.get("side", "left") == "left" else 1080)]
    if not xs: return 1420
    return 1440 if sum(xs) / len(xs) < 960 else 480


def words(s): return len([w for w in re.split(r"\s+", s) if re.search(r"[A-Za-z0-9]", w)])


def need_time(s): return max(1.0, .3 * words(s)) + POP


def self_cam(spec): return bool((spec.get("cam") or {}).get("move")) or bool((spec.get("cam") or {}).get("zoom"))


class Lint:
    def __init__(self, story, tl, bd=None):
        self.story, self.tl, self.bd = story, tl, bd or []; self.out = []

    def add(self, lvl, sid, rule, msg): self.out.append((lvl, sid, rule, msg))

    # ---------------------------------------------------------------- L1 + L2: labels
    def _overlay(self, sid, spec, t0, t1, text, cue, x, y, size, max_w, world=True, box=None):
        if cue >= t1: self.add("ERROR", sid, "L2", f"„{text}“: nápis naskočí až po střihu (cue {cue - t0:.1f} s, záběr {t1 - t0:.1f} s)"); return
        if box: w, asc, desc = box
        else: w, asc, desc, size = text_box(text, size, max_w)
        n = 24; ok_t = 0.0; worst = None; frame_out = False
        for i in range(n + 1):
            tt = cue + POP + (t1 - cue - POP) * i / n if t1 - cue > POP else t1
            u = (tt - t0) / max(1e-6, t1 - t0)
            pts = [(x - w / 2, y - asc), (x + w / 2, y + desc)] if box is None or box[0] else [(x, y - asc), (x + w, y + desc)]
            if world: pts = [to_screen(spec, u, *p) for p in pts]
            (ax, ay), (bx, by) = pts; inside = ax >= SAFE_X and bx <= W - SAFE_X and ay >= SAFE_Y and by <= H - SAFE_Y
            in_frame = ax >= 0 and bx <= W and ay >= 0 and by <= H
            if not in_frame: frame_out = True
            if not inside:
                over = max(SAFE_X - ax, bx - (W - SAFE_X), SAFE_Y - ay, by - (H - SAFE_Y))
                if worst is None or over > worst[0]: worst = (over, tt - t0)
            if in_frame and i: ok_t += (t1 - cue - POP) / n  # readable = whole text on screen (the 5 % zone is L1)
        need = need_time(text)
        if worst and worst[0] > 2:
            self.add("ERROR" if frame_out else "WARN", sid, "L1", f"„{text}“: {'utíká z obrazu' if frame_out else 'mimo bezpečnou zónu 5 %'} o {worst[0]:.0f} px (v {worst[1]:.1f} s záběru"
                     + (", kamera ho odveze" if world and (self_cam(spec)) else "") + ")")
        if ok_t + POP < need:
            self.add("ERROR", sid, "L2", f"„{text}“: čitelný {max(0, ok_t):.1f} s, potřeba {need - POP:.1f} s ({words(text)} slov) – naskočí {t1 - cue:.1f} s před střihem")

    def labels(self):
        for s in self.tl.shots:
            sp = s["spec"]; sid = f"sh{s['k']:03d}"; t0, t1 = s["t0"], s["t1"]
            for i, L in enumerate(sp.get("labels", [])):
                y0, _ = LABEL_SLOTS[i % len(LABEL_SLOTS)]; x = float(L.get("x", label_x(sp))); y = float(L.get("y", y0))
                cue = self.tl.cue(s, L.get("at"), (.25 + .2 * i) * (t1 - t0) if (.25 + .2 * i) <= 1 else .25 + .2 * i)
                mw = max(400, min(1500, 2 * min(x, W - x) - 140))
                self._overlay(sid, sp, t0, t1, L["text"], cue, x, y, float(L.get("size", 120)), mw)
            st = sp.get("stamp")
            if st:
                x = float(st.get("x", label_x(sp))); y = float(st.get("y", 640 if sp.get("labels") else 420)); mw = max(400, min(1100, 2 * min(x, W - x) - 260))
                w, asc, desc, size = text_box(st["text"], float(st.get("size", 130)), mw)
                self._overlay(sid, sp, t0, t1, st["text"], self.tl.cue(s, st.get("at"), 0), x, y, size, mw, box=(w + 100, size * .98, size * .36))
            lt = sp.get("lower_third")
            if lt:
                x, y = float(lt.get("x", 90)), float(lt.get("y", 930))
                w = max(MEASURE(lt["name"], 76)[0], MEASURE(lt.get("sub", ""), 40)[0], 380) + 84
                self._overlay(sid, sp, t0, t1, f"{lt['name']} {lt.get('sub', '')}".strip(), self.tl.cue(s, lt.get("at"), .15 * (t1 - t0)), x, y, 76, 9999, world=False, box=(0, 74, 74))
                self.out[-1:] = [o if o[1] != sid or "bezpečnou" not in o[3] else (o[0], o[1], o[2], o[3] + f"; spodní lišta začíná na x {x:.0f}, zóna od {SAFE_X:.0f}") for o in self.out[-1:]]
            if sp.get("kind") == "title":
                txt = " ".join(sp.get("lines") or [sp.get("text", ""), sp.get("sub", "")]); d = t1 - t0
                if d < need_time(txt) - POP: self.add("ERROR", sid, "L2", f"karta: {words(txt)} slov za {d:.1f} s, potřeba {need_time(txt) - POP:.1f} s")
            for it in sp.get("items", []):
                txt = f"{it.get('title', '')} {it.get('text', '')}"; cue = self.tl.cue(s, it.get("at"), 0)
                if not txt.strip(): continue  # P15 (5. 12.): art items / code props carry no text to read
                if t1 - cue < need_time(txt): self.add("ERROR", sid, "L2", f"„{txt.strip()}“: na čtení {t1 - cue:.1f} s, potřeba {need_time(txt):.1f} s i s naskočením")

    # ---------------------------------------------------------------- breakdown
    def present(self, sp):
        """Everything the shot shows: engine names of props / icons / held things / table items + set flags."""
        P = {}
        def put(n, who="scéna"): P.setdefault(n, []).append(who)
        for p in sp.get("props", []): put(p.get("icon"))
        for ic in sp.get("icons", []): put(ic.get("name"))
        for it in sp.get("items", []): put(it.get("type"))
        for c in sp.get("chars", []):
            if isinstance(c, dict) and c.get("holding"): put(c["holding"], c.get("id"))
        if sp.get("holding"): put(sp["holding"], sp.get("who"))
        if sp.get("set"): put("@" + sp["set"])
        if sp.get("view"): put("@" + sp["view"])
        if sp.get("chalk"): put("@chalk")
        return P

    def cast_of(self, sp):
        ids = [c["id"] for c in sp.get("chars", []) if isinstance(c, dict)]
        if sp.get("who"): ids.append(sp["who"])
        if sp.get("over"): ids.append(sp["over"])
        return ids

    def breakdown(self):
        shots = {f"sh{s['k']:03d}": s for s in self.tl.shots}
        for b in self.bd:
            sid = b["shot_id"]; s = shots.get(sid)
            if not s: self.add("ERROR", sid, "L9", "záběr z breakdownu v story.json není"); continue
            sp = s["spec"]; k = sp.get("kind", "wide"); bk = b.get("kind"); act = (b.get("action_key_beat") or {}).get("action", "")
            ref = f" ({b['rezie_ref']})" if b.get("rezie_ref") else ""
            # L7: icon instead of action
            hands = bool(HANDS.search(act))
            if k in ("icon", "table") and bk != "card":
                if hands: self.add("ERROR", sid, "L7", f"ikona/karta místo akce{ref}: čekáno „{act}“ (insert s rukama), nalezeno {k}")
                elif bk in ("wide", "medium", "close"): self.add("ERROR", sid, "L7", f"ikona místo záběru{ref}: čekáno {bk} „{act}“, nalezeno {k}")
                elif bk == "insert": self.add("WARN", sid, "L7", f"detail věci{ref} jako ikona na barevném pozadí, ne v prostoru scény – zdůvodnit")
            elif bk == "insert" and hands and k in ("closeup", "medium"):
                self.add("WARN", sid, "L7", f"čekán detail rukou „{act}“{ref}, nalezen {k} tváře {sp.get('who')}")
            if bk == "card" or k == "title": continue
            # L9 cast
            want = set(b["cast"]["visible"]); got = set(self.cast_of(sp))
            if k not in ("icon", "table"):
                miss = sorted(want - got); extra = sorted(got - want)
                if miss: self.add("ERROR", sid, "L9", f"chybí postavy{ref}: {', '.join(miss)} (čekáno {', '.join(sorted(want)) or '—'}, nalezeno {', '.join(sorted(got)) or '—'})")
                if extra and bk != "wide": self.add("WARN", sid, "L9", f"navíc postavy: {', '.join(extra)}")
            # L9 props + holder
            P = self.present(sp)
            for pr in b.get("props", []):
                obj = pr["object"]; key = next((n for n in PROP_IDS if obj.lower().startswith(n) or n in obj.lower()), None)
                if not key: continue
                names = PROP_IDS[key]; found = [n for n in names if n in P]
                if not found:
                    gone = all(n not in ("thermos61", "thermos_cup", "cups4", "stockings61", "handbag61", "radio61", "cake_bundle", "newspaper68", "suitcase", "dog", "parcel61", "west_coffee", "coins", "letter", "envelope") and not n.startswith("@") for n in names)
                    self.add("ERROR", sid, "L9", f"chybí „{obj}“{ref}" + (" – rekvizita v enginu není (nová, potřebuje reference)" if gone else f" (čekáno {'/'.join(names)})"))
                    continue
                par = pr.get("parent", "")
                if "→" in par:  # a handover / a move from one parent to another: the engine cannot reparent yet (task 7)
                    a, bb = [p.strip() for p in par.split("→", 1)]
                    holders = sum((P[n] for n in found), [])
                    if not any(h == bb.replace("ruka ", "").replace("ruce ", "") for h in holders):
                        self.add("ERROR", sid, "L9", f"„{obj}“: čekáno předání {par}, nalezeno jen {', '.join(sorted(set(holders)))} (předání v enginu chybí – úkol 7)")
                elif par in b["cast"]["visible"] and k not in ("icon", "table"):
                    holders = sum((P[n] for n in found), [])
                    if par not in holders: self.add("WARN", sid, "L9", f"„{obj}“ má držet {par}, nalezeno: {', '.join(sorted(set(holders)))}")
            # L9 counts
            for key, want_n in (b.get("counts") or {}).items():
                got_n = self.count(key, sp, s)
                if got_n is None: continue
                lo, hi = (int(x) for x in want_n.split("–")) if isinstance(want_n, str) and "–" in want_n else (want_n, want_n)
                if isinstance(lo, str): continue
                if not (lo <= got_n[0] <= hi): self.add("ERROR", sid, "L9", f"počet {key}{ref}: čekáno {want_n}, nalezeno {got_n[0]}" + (f" ({got_n[1]})" if got_n[1] else ""))
            # L9 weather / season
            stw = b.get("set_time_weather") or {}
            if stw.get("weather") == "déšť" and sp.get("weather") != "rain" and k not in ("icon", "table", "closeup", "medium"):
                self.add("ERROR", sid, "L9", "čekán déšť, v záběru není")
            se = SEASON.get(stw.get("season", ""))
            if se and sp.get("set") == "park61" and k not in ("icon", "table"):
                got_se = sp.get("season", "autumn" if sp.get("weather") == "rain" else "summer")
                if got_se != se and not (se == "winter" and got_se == "autumn"): self.add("ERROR", sid, "L9", f"roční doba: čekáno {stw['season']}, nalezeno {got_se}")

    def count(self, key, sp, s):
        ch = [c for c in sp.get("chars", []) if isinstance(c, dict)]
        if key == "cups":
            n = sum(1 for p in sp.get("props", []) if p.get("icon") == "thermos_cup") + sum(int(i.get("n", 4)) if i.get("name") == "cups4" else int(i.get("name") == "thermos_cup") for i in sp.get("icons", []))
            n += sum(1 for c in ch if c.get("holding") == "thermos_cup"); return n, ""
        if key == "sitting": return sum(1 for c in ch if c.get("sit")), ""
        if key in ("guards",): return sum(1 for c in ch if str(c.get("id", "")).startswith("kg")), ""
        if key == "dogs": return sum(1 for p in sp.get("props", []) if p.get("icon") == "dog"), ""
        if key == "suitcases": return sum(1 for c in ch if c.get("holding") == "suitcase"), ""
        if key == "pigeons":
            if sp.get("weather") == "rain" or not (sp.get("pigeons") or sp.get("birds")): return (len(sp.get("birds", [])) if sp.get("pigeons") else 0), ("v dešti engine ptáky nekreslí" if sp.get("weather") == "rain" else "")
            return len(sp.get("birds", [])), ""
        if key == "queue_people": return sum(1 for c in ch if not str(c.get("id", "")).startswith("kg") and c.get("view") == "profile"), ""
        if key == "turns":  # a "turn around" = look back + look ahead again: 2 changes of facing; an odd number ends looking back
            best = (0, "")
            for c in ch:
                f = [float(c.get("face", 1))] + [float(b["face"]) for b in c.get("beats", []) if "face" in b]
                flips = sum(1 for a, b in zip(f, f[1:]) if (a >= 0) != (b >= 0))
                if flips:
                    ts = [self.tl.cue(s, b.get("at"), 0) for b in c.get("beats", []) if "face" in b]; gap = min((b - a for a, b in zip(ts, ts[1:])), default=9)
                    turns = flips / 2; note = f"{flips} změny směru u {c['id']} → {turns:g} otočky" + (", končí zády ke směru chůze" if flips % 2 else "") + (f", mezi otočkami jen {gap:.1f} s" if gap < 1.2 else "")
                    if flips > best[0] or not best[1]: best = (turns, note)
            return best
        return None

    def run(self):
        self.labels()
        if self.bd: self.breakdown()
        key = lambda o: (o[1], {"L1": 1, "L2": 2, "L7": 7, "L9": 9}.get(o[2], 0))
        return sorted(self.out, key=key)


def lint_project(P, story=None, tl=None):
    """3. 12.: the same lint as a function, for `plan` (returns [(level, shot, rule, msg)], bd loaded or None)."""
    if story is None or tl is None:
        from .timeline import Timeline
        story = json.load(open(os.path.join(P, "story.json"), encoding="utf-8")); timing = json.load(open(os.path.join(P, "timing.json"), encoding="utf-8"))
        tl = Timeline(story, timing)
    bdp = os.path.join(P, "breakdown.json"); bd = json.load(open(bdp, encoding="utf-8")) if os.path.exists(bdp) else None
    return Lint(story, tl, bd).run(), bd


def main():
    P = os.path.abspath(sys.argv[1])
    out, bd = lint_project(P)
    for lvl, sid, rule, msg in out: print(f"{lvl:5s} {sid} {rule}: {msg}")
    e = sum(o[0] == "ERROR" for o in out); w = len(out) - e
    print(f"\nbreakdown lint: {e} chyb, {w} varování" + ("" if bd else " (bez breakdown.json: jen L1 + L2)"))
    if "--json" in sys.argv: json.dump([dict(level=a, shot=b, rule=c, msg=d) for a, b, c, d in out], open(sys.argv[sys.argv.index("--json") + 1], "w"), ensure_ascii=False, indent=1)
    sys.exit(1 if e else 0)


if __name__ == "__main__": main()
