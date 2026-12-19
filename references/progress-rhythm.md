# Progress tracker + rhythm check (Mental Tips, 25. 11. 2026)

## Progress tracker (`engine/progress.py`)
For list videos ("5 Core Beliefs ..."): the viewer always sees how far along the list they are.

Story (once):
```json
"progress": {"title": "5 CORE BELIEFS",
  "items": [{"icon": "report_card", "label": "NOT GOOD ENOUGH"}, {"icon": "gift", "label": "PLEASE EVERYONE"}, ...],
  "steps": [[12, 1], [24, 2], [36, 3], [48, 4], [60, 5], [72, 0]]}
```
- `steps` = [index of the first shot, step], like `grade_sections`; step 0 hides the badge (e.g. the ending).
- Corner badge on every shot of a step (top-left, below a clock badge if there is one, lower under a freeze badge; not on chapter cards, progress, versus or split shots, whose titles sit there):
  pill `2 / 5` + dots (done = green check, current = accent ring, still to come = hollow).
- Per shot: `"step": 3` overrides, `"step": 0` or `"progress": false` hides, `"tick": "word"` = the current dot gets its check on that word (pop).
- `"badge": false` in story progress = only the grid shots, no corner badge. `x`, `y` move the badge.
- Item `opts` = icon options (e.g. `{"text": "..."}` for `sticky_note`).

Grid shot:
```json
{"kind": "progress", "s": [40], "step": 3, "at": "third", "tick": "word"}
```
- Up to 5 items in one row, 6-10 in two rows. Done cards: icon + label + check. Current card flips from `?` to its icon on `at` and lifts with an accent border. Cards still to come show a dim `?`.
- `"reveal_all": true` = overview at the start (all icons, no checks). `"all": true` = recap, everything checked.
- Use it at the start (overview), at each new item (instead of or next to the chapter card) and in the answer (recap).

## Rhythm check (`plan`, `engine/tools.py` → `rhythm_lint`)
- **Cold open (first 15 s):** a visual change at least every 3.5 s (cut, label, icon pop, thought, push...). Shots inside the cold open may be 2-10 s (elsewhere 4-10 s).
- **Rest of the video:** a pattern interrupt at least every 30 s = a switch world ↔ graphics shot, a chapter card, a pop / label / sound accent, a camera push, freeze, ripple, thought stream, interaction, lights, eyelids.
- `CHECK: rhythm: ...` lines say where and what to add. Story `"rhythm_gap": 40` changes the limit, `"rhythm": false` switches the check off.
