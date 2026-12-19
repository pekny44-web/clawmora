# Cutting inside sentences, inserts, J/L cuts (3. 12. 2026, P2, engine/timeline.py)

Skill `kamera-strih-efekty` §6: cut on action / sound, J/L cuts, inserts of the object that matters, montage.

- `"from": "word"` on a spoken shot: the cut falls on that word INSIDE the shot's first sentence; the previous spoken
  shot covers the start of the same sentence, so `s` may start at the previous shot's last sentence
  (`{"s": [4, 6]}` then `{"s": [6, 7], "from": "stamp"}`). The picture cuts 2 frames (CUT_LEAD) before the word's onset.
  Not found -> warning, cut at the next sentence's start. Each side keeps >= 0.5 s.
  Montage (passing time, 4-8 short shots) = several shots in a row with `from`.
- `"cut_shift": s` moves the shot's cut against the voice, -0.8..+0.8 s (more -> warning, use `from`).
  The narrator is never moved; only the picture.
- `"inserts": [{"at": "stamp", "len": 1.2, "kind": "closeup", ...any shot fields}]` = a cutaway inside the shot.
  The parent keeps its clock under it: cut away and back, acts / chains / camera continue, nothing restarts.
  Inherits `set`, `time`, `grade`, `cold`, `weather` from the parent unless set; default kind closeup, no whip, hard cuts.
  Starts CUT_LEAD before its word, len >= 0.5 s, clipped to the parent; overlapping inserts are dropped with a warning.
  A shot that ends on an insert hard-cuts out (no whip). Inserts are listed in `plan` (`2.1 insert ...`), built and
  name-checked there, get their own tile in `stills`, their own placeholder in the animatic, their label in the burn-in
  (`#2.1`), and their sounds (stamp, labels, sfx; not steps) in `audio`. In `lint` they count as action / a visual change.
  Icon shot = `"icons": [{"name": ...}]` (a bare `"icon"` gets a warning).
- J / L cut of the place sound (diegetic: tram, radio, room): `"j": s` = this shot's ambience starts s before its
  picture and is at full level at the cut; `"l": s` = it runs s into the next shot, fading out. Max 3 s.
- Sound cue before the cut: `"sfx": [{"name": "tram_bell", "at": "-0.8"}]` (J); `"at": "+6"` past the shot's end plays
  over the next shot (L). Pictures cued outside their shot are simply not seen.
- Test 3. 12. (t2, 4 sentences): cut on "street" 2 frames before the word; cut_shift +0.4; inserts 2.1 / 2.2 cut in and
  back, 2.2 ends the shot without a whip; placeholder icon in the insert; J 1.0 s = ambience already full at the cut,
  L 0.8 s = audible ~1.1 s into the next shot. Without the new fields the stills are pixel-identical to v9 + patch P1.

## Transitions from the shot list (18 Dec 2026, his "2" 21:46)
Column `cut` (engine/cutcol.py, OVLADANI): `dissolve` / `slow` / `dip` -> the shot's `trans` (render.py TRANS_N fade 14, slow 36, dip 10 frames). Before, `build` rebuilt every shot and a hand-written `trans` never survived. Only in a voice pause (lint-shots). Measured on a /tmp copy of petrov83: dip into row 4 (brightness 66 -> 0 -> 47 over 0.67 s, no whip), dissolve into row 10 (71 -> 95 over 0.47 s, the bunker phone under the flat, no whip blur; it also hides the bright first frames of that shot).
