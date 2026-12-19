"""18. 12. 2026 (his "Jo" 20:59): OpenFilm overlays from the shot list's `over` column.

Why: A-OBRAZ §1 counts OpenFilm overlays (a chart or a mini map in a corner over a live scene, a time pill) as kinds, but
they existed only as hand-written iframe lines in examples/openfilm-overlay/; `openfilm_bridge.py segs` wrote shots only.
Now a cell in the shot list is enough: lint checks it, `segs` writes the overlay pages and their track in film.html
(local files only, so OpenFilm's render resume still works). The engine itself draws nothing here: the overlays exist only
in the OpenFilm film (film.sh step 4), not in the animatic.

Cell `over` (optional column after `sound`), at most one item per row:
    chart WARNING TIME MIN = radar 15 F5, satellite 30 F5 @"thirty"     2-4 bars: label, value, fakta row
    pill 00:15 · 26 SEP 1983 @"quarter"                                  one line, <= 4 words (no cue = the cut)
    inset 13 crop=1180,741 @"warning"                                    another row's shot, its end frame, small
    -                                                                    none
Options on any item: `hold=5` (2-8 s, default 5), `at=tr|tl|br|bl` (a fixed corner; normally left out, see resolve()),
chart `src="IEEE Spectrum 2000"` (one source line, by type; the description carries the full sources).
inset `crop=x,y` = an 800x450 window round x,y of the 1920x1080 frame (the pin); without it the whole frame.
inset `frame=<s>` = the picture at s seconds into that shot; default 1 s before its end (a map's route and pins finished).
An overlay ends after `hold` or at the cut, whichever comes first; it runs on into the next shot only when that shot is on
the same set, as the engine's own text does (engine/ontext.carry, his 16 Dec 10:06).
Each overlay appears 0.2 s before its cue word, as the engine's own text does (engine/ontext.py).
RM_OVER_OLD=1 = the column is ignored (lint and segs).
"""
import os
import re

OFF = os.environ.get("RM_OVER_OLD") == "1"
KINDS = ("chart", "pill", "inset")
NEEDS_CUE = ("chart", "inset")
CORNERS = ("tr", "tl", "br", "bl")
TOP = {"chart": "t", "inset": "t", "pill": "b"}  # chart / inset high, pill low; the side comes from the framing (resolve)
SIZE = {"chart": (640, 400), "inset": (480, 270), "pill": (600, 90)}  # in 1920x1080 px
MARGIN = 60
HOLD = 5.0
LEAD = 0.2
_CUE = re.compile(r'@"([^"]+)"|@(\S+)')
_OPT = re.compile(r'\b(hold|at|crop|src|frame)=("([^"]*)"|\S+)')


def parse(cell):
    """-> ([item dict], [(level, problem)], [cue words])"""
    cell = (cell or "").strip(); items, bad, cues = [], [], []
    if cell in ("", "-", "—"): return items, bad, cues
    parts = [p.strip() for p in cell.split(";") if p.strip()]
    if len(parts) > 1: bad.append(("ERROR", f"over: {len(parts)} items, at most one overlay per row"))
    for part in parts[:1]:
        m = _CUE.search(part); at_w = (m.group(1) or m.group(2)) if m else None
        body = _CUE.sub("", part); opts = {}
        for o in _OPT.finditer(body): opts[o.group(1)] = o.group(3) if o.group(3) is not None else o.group(2)
        body = _OPT.sub("", body).strip()
        kind, _, val = body.partition(" "); kind = kind.lower(); val = val.strip()
        if kind not in KINDS: bad.append(("ERROR", f"over '{part}': kind must be one of {', '.join(KINDS)}")); continue
        it = {"kind": kind, "cue": at_w, "corner": opts.get("at"), "fixed": "at" in opts, "hold": HOLD, "src": opts.get("src")}
        if it["fixed"] and it["corner"] not in CORNERS: bad.append(("ERROR", f"over '{part}': at={it['corner']}, use {'/'.join(CORNERS)}"))
        try:
            it["hold"] = float(opts.get("hold", HOLD))
            if not 2 <= it["hold"] <= 8: bad.append(("ERROR", f"over '{part}': hold={it['hold']:g}, use 2-8 s"))
        except ValueError: bad.append(("ERROR", f"over '{part}': hold must be seconds"))
        if kind in NEEDS_CUE and not at_w: bad.append(("ERROR", f"over '{part}': {kind} needs its cue word (@\"word\")"))
        if at_w: cues.append(at_w)
        if kind == "pill":
            if not val: bad.append(("ERROR", f"over '{part}': pill without text")); continue
            n = len([w for w in val.split() if w not in ("·", "-", "—")])
            if n > 4: bad.append(("ERROR", f"over '{part}': pill has {n} words, at most 4"))
            it["text"] = val
        elif kind == "chart":
            title, eq, rest = val.partition(" = ")
            if not eq: bad.append(("ERROR", f"over '{part}': chart needs 'TITLE = label value F#, label value F#'")); continue
            bars = []
            for b in [x.strip() for x in rest.split(",") if x.strip()]:
                t = b.split()
                if len(t) < 3 or not re.fullmatch(r"F\d+", t[-1]) or not re.fullmatch(r"\d+(\.\d+)?", t[-2]):
                    bad.append(("ERROR", f"over chart bar '{b}': write 'label value F#' (value digits only, no thousands commas)")); continue
                lab = " ".join(t[:-2])
                if len(lab.split()) > 2: bad.append(("ERROR", f"over chart bar '{b}': label over 2 words"))
                bars.append({"label": lab, "value": float(t[-2]), "raw": t[-2], "fact": t[-1]})
            if not 2 <= len(bars) <= 4: bad.append(("ERROR", f"over '{part}': chart has {len(bars)} bars, use 2-4"))
            if len(title.split()) > 5: bad.append(("ERROR", f"over '{part}': chart title over 5 words"))
            it.update(title=title.strip(), bars=bars)
        else:  # inset
            t = val.split()
            if not t: bad.append(("ERROR", f"over '{part}': inset needs a row ID")); continue
            it["row"] = t[0]
            if "crop" in opts:
                c = re.fullmatch(r"(\d+),(\d+)", opts["crop"])
                if not c: bad.append(("ERROR", f"over '{part}': crop=x,y in 1920x1080 px")); continue
                it["crop"] = (int(c.group(1)), int(c.group(2)))
            if "frame" in opts:
                try: it["frame"] = float(opts["frame"])
                except ValueError: bad.append(("ERROR", f"over '{part}': frame= is seconds into that row's shot")); continue
        items.append(it)
    return items, bad, cues


def resolve(seq):
    """18. 12. (his 21:01 "Dynamika, nebude pokaždé mapa vlevo a graf vpravo, jednou tak a jednou tak"): no fixed corner per kind.
    seq = [(item, third, [text items of its row])] in film order; sets item["corner"] where at= was not given:
    side = away from the subject (framing third left -> overlay right, right -> left); a centred or crossing subject
    takes the side the previous overlay did not use (the first one: right); height: chart / inset top, pill bottom;
    a corner the row's own text uses (place tr, name / line bl) flips up/down, then left/right."""
    last = "l"
    for it, third, texts in seq:
        if not it.get("fixed"):
            h = "r" if third == "left" else "l" if third == "right" else ("l" if last == "r" else "r")
            v = TOP[it["kind"]]; used = {_TEXT_CORNER.get(t["kind"]) for t in texts}
            c = v + h
            if c in used: c = ("b" if v == "t" else "t") + h
            if c in used: c = v + ("l" if h == "r" else "r")
            it["corner"] = c
        last = it["corner"][1]
    return seq


def rect(it):
    """(left, top, w, h) in 1920x1080 px for the item's corner."""
    w, h = SIZE[it["kind"]]; c = it["corner"]
    x = MARGIN if c[1] == "l" else 1920 - MARGIN - w
    y = MARGIN if c[0] == "t" else 1080 - MARGIN - h
    return x, y, w, h


_TEXT_CORNER = {"place": "tr", "name": "bl", "line": "bl"}  # engine/ontext.py positions


def row_checks(it, row, rows_by_id, text_items, fakta):
    """Checks that need the whole shot list and fakta.md -> [(level, problem)]."""
    out = []
    for t in text_items:
        c = _TEXT_CORNER.get(t["kind"])
        if it.get("fixed") and c == it["corner"]: out.append(("ERROR", f"over {it['kind']} at={it['corner']} covers the row's own text '{t['kind']}' (same corner); move it with at="))
        if t["kind"] == "num": out.append(("WARN", f"over {it['kind']} and a num callout in one row: check on the stills that they do not meet"))
    if it["kind"] == "chart":
        for b in it.get("bars", []):
            f = fakta.get(b["fact"])
            if f is None: out.append(("ERROR", f"over chart: {b['fact']} is not a row of fakta.md")); continue
            digits = re.sub(r"[,\s]", "", f["number"])
            if b["raw"] not in re.findall(r"\d+(?:\.\d+)?", digits): out.append(("ERROR", f"over chart: value {b['raw']} is not in {b['fact']}'s number column ('{f['number']}')"))
            if not f["label"].upper().startswith("FACT"): out.append(("ERROR", f"over chart: {b['fact']} is labelled '{f['label']}', a chart shows FACT rows only"))
    if it["kind"] == "inset":
        r2 = rows_by_id.get(it.get("row"))
        if r2 is None: out.append(("ERROR", f"over inset: row {it.get('row')} is not in the shot list"))
        elif it["row"] == row["ID"]: out.append(("ERROR", "over inset: a row cannot inset itself"))
        elif not (r2.get("recipe") or "").split()[:1] or (r2.get("recipe") or "").split()[0] not in ("map", "paper_map", "plan_chart"):
            out.append(("WARN", f"over inset: row {it['row']} is not a map (recipe '{(r2.get('recipe') or '').split()[:1]}'); a mini map is the use it was tested for"))
    return out


def fakta_rows(P):
    """{F#: {"number", "label"}} from P/fakta.md (B-KANAL §5 table)."""
    out = {}; p = os.path.join(P, "fakta.md")
    if not os.path.exists(p): return out
    for l in open(p, encoding="utf-8"):
        c = [x.strip() for x in l.strip().strip("|").split("|")]
        if len(c) >= 7 and re.fullmatch(r"F\d+", c[0]): out[c[0]] = {"number": c[2], "label": c[6]}
    return out
