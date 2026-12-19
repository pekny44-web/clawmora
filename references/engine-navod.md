# ReachMora engine map

> 11 Dec 2026 (W7.1, Fable D2): cut to the engine map. The old generic manual (stages 4.0-4.7, hard rules, style bible) contradicted comradeyou/INSTRUKCE.md (camera, chapter cards) and is in git history (4b0a18f). Commands: references/OVLADANI.md. ComradeYou process: comradeyou/B-KANAL.md (picture: A-OBRAZ.md).

## Engine map (for edits beyond story.json)

- `engine/kit.py`: colours, easing, ink shapes, lighting (`night()` multiply darkness with punched light pools), grade and quarter-res bloom, and the puppet `draw_char()` (outfits, hair, hats, expressions, arm poses, walk cycle). Fonts ship in `fonts/` (OFL/Apache).
- `engine/sets.py`: office, home, street, skyline, board, table, void, black and map sets, each with night, dusk and day versions.
- `engine/props.py`: table documents and icons. Add a new icon as `ic_name(c, t, o)` drawn about 300 px wide around (0,0), and register it in `ICONS`.
- `engine/fx.py`: pop labels, stamps, tags, lower thirds, typed cards, bubbles and badges.
- `engine/shots.py`: shot kinds (`KINDS`). A new kind subclasses `Shot`, draws in `world()` (lit), `over()` (unlit overlay) and `screen()` (after the grade).
- `engine/timing.py`: sentence splitting, ASR word timestamps aligned to the script, and the pause-based fallback. `engine/timeline.py`: shot times, cues and silent-card gaps.
- `engine/render.py`: camera, whips, shake, polaroid, parallel segment render, contact sheets. `engine/audio.py`: music, SFX, mix and loudness.
- **Performance rule:** CPU skia is very slow at full-frame gradients, blend modes, colour filters, blur filters and rotated image draws (hundreds of ms per frame). Anything static goes into the per-shot caches built in `Shot.prepare()` (background, light map, glow map). Full-frame effects run in numpy (`finish`, `multiply_into`, `add_into`, `hblur` in `kit.py`). Per-frame drawing should be vector shapes and axis-aligned image blits only. Frame buffers are premultiplied native-format numpy arrays (`np_surface`); other formats trigger a slow conversion.

---
*ReachMora 2D Long-Form. Made by ReachMora. Third-party credits: `CREDITS.md`.*
