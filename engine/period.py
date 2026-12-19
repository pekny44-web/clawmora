"""9. 12. 2026 (Fable §6 item 13): period accuracy of what is drawn - a list, not a gate.

`plan` prints a PERIOD: list of every set, prop / vehicle icon, held object, foreground piece and text on a FILE sheet the
story uses, with the shots it appears in, and whether its name (underscores read as spaces) occurs in P/fakta.md.
The assistant ticks the list against fakta.md before A3 (CHANNEL: every prop, vehicle and uniform has a fakta row).
"in fakta" is a word match only - it says the row may exist, not that it is right. RM_PERIOD_OLD=1 = no list.
"""
import os, re


def items(story):
    out = {}  # (kind, name) -> [shot indices]
    def add(kind, name, i):
        if name: out.setdefault((kind, str(name)), []).append(i)
    for i, sp in enumerate(story.get("shots", [])):
        add("set", sp.get("set"), i)
        for p in sp.get("props", []) or []:
            if isinstance(p, dict): add("prop", p.get("icon"), i)
        for c in sp.get("chars", []) or []:
            if isinstance(c, dict):
                add("holding", c.get("holding"), i)
        for f in sp.get("fg", []) or []:
            add("foreground", f.get("type") if isinstance(f, dict) else f, i)
        d = sp.get("doc") or {}
        for k in ("title",):
            if d.get(k): add("file text", d[k], i)
        for ln in d.get("lines", []) or []: add("file text", ln.get("text") if isinstance(ln, dict) else ln, i)
        if isinstance(d.get("verdict"), dict): add("file text", d["verdict"].get("text"), i)
    return out


def lines(P, story):
    if os.environ.get("RM_PERIOD_OLD") == "1": return []
    fp = os.path.join(P, "fakta.md")
    fk = open(fp, encoding="utf-8").read().lower() if os.path.exists(fp) else None
    res = []
    for (kind, name), sh in sorted(items(story).items()):
        if kind == "foreground" and name.startswith("frame_"): continue  # a frame edge, not a period object
        nm = name.replace("_", " ").lower().strip()
        st = "no fakta.md" if fk is None else ("in fakta" if re.search(r"(?<!\w)" + re.escape(nm) + r"(?!\w)", fk) else "NOT in fakta")
        res.append(f"{kind:10s} {name[:48]:48s} shots {','.join(map(str, sorted(set(sh))))[:40]:40s} {st}")
    return res


def glyphs(story):
    """9. 12. (Fable §6 item 9, fonts checked once): Special Elite (the typewriter of FILE sheets) has Czech, Polish, German,
    Slovak and Hungarian letters but NO Cyrillic; Oswald has all of them. A story text with letters the typewriter lacks
    is listed (they would draw as boxes). RM_GLYPH_OLD=1 = no check."""
    if os.environ.get("RM_GLYPH_OLD") == "1": return []
    import skia
    fp = os.path.join(os.path.dirname(__file__), "fonts", "SpecialElite-Regular.ttf")
    font = skia.Font(skia.Typeface.MakeFromFile(fp)); out = []; seen = set()
    def walk(v):
        if isinstance(v, dict): [walk(x) for x in v.values()]
        elif isinstance(v, list): [walk(x) for x in v]
        elif isinstance(v, str) and any(ord(ch) > 127 for ch in v) and v not in seen:
            seen.add(v); bad = "".join(dict.fromkeys(ch for ch, g in zip(v, font.textToGlyphs(v)) if g == 0 and not ch.isspace()))
            if bad: out.append(f"text '{v[:40]}' has letters the typewriter font (Special Elite) lacks: {bad} - they draw as boxes on a FILE sheet")
    walk(story.get("shots", [])); return out
