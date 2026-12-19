# Skia effects (24. 11. 2026, `engine/skia_fx.py`)

All off by default except soft shadows; old story.json files render the same (only shadows under table documents and the polaroid are now truly blurred).

| Key | Where | Values | What it does |
|---|---|---|---|
| `boil` | story or shot | `true` (1.6 px), number 0-4, `false` | Hand-drawn wobble of every ink outline drawn per frame (characters, props), redrawn 8x per second ("on twos"). Backgrounds, text, captions and screen overlays stay still. Same on-screen size in close-ups. No render cost. Changes the channel look: use for a whole video, or only for dream / memory / flashback shots. |
| `hatch` | story or shot | `true`, strength 0-1 (default .55), `{"strength": .55, "angle": 45, "gap": 11}` | Pencil hatching in the dark parts of lamp-lit sets (dusk, night, lights). Baked into the background once per shot, no render cost. Invisible in daylight sets (`plan` warns). |
| `grade: "past"` | shot `grade`, `grade_sections` | | Warm sepia, low colour: old photo. For "How Did People Actually ___?" history scenes. |
| `grade: "faded"` | same | | Washed-out, half colour, lifted blacks: memories, "back then". |
| `ripple` | shot | `true` (= `"in"`), `"in"`, `"out"`, `{"at": "word", "dur": 1.6, "amp": 14}` | Water ripple over the picture. `in` = shot starts rippled and settles in ~1.4 s (into a dream / memory), `out` = ripple grows in the last ~1.4 s (out of it), `at` = swell and fade around a word. Captions stay sharp. ~+0.2 s render per rippled frame. |
| `soft_shadows` | story | `false` | Restores the old stacked-rectangle shadows. |
| `gobo` | shot | `true` or `{"x", "y", "w", "h", "lean", "panes", "bar", "strength", "colour", "soft"}` | Window light from a window outside the frame: a soft slanted window shape with bars, screen-blended (only brightens), in set px under the camera (moves with pans). Defaults: centre 30 % / 45 % of the frame, 520 x 640, lean -0.25 (minus = light from the right), panes [2, 2], bar .07, strength .4, colour cool `#AFC4FF` at night / dusk / evening, warm `#FFE0A8` otherwise, soft 14. Drawn before the foreground (`fg`, `over`). Reads on dark and night sets; on a bright day set it hardly shows. With a recipe camera that is closer than the plate, check the place on a still (x 1500 fell outside the hall frame). 14. 12. 2026, engine/gobo.py, `RM_GOBO_OLD=1` = none. |

Good pairs: memory or history shot = `"grade": "past"` + `"ripple": "in"` on its first shot and `"ripple": "out"` on its last; night bedroom = `"hatch": true`.
Tested 24. 11. 2026: plan, stills, render 720p (6 shots, 32 s, 56 s on 2 cores); regression on the example video: only the table document shadows and the polaroid shadow changed.
