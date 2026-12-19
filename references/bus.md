# Bus episode additions (27. 11. 2026, `engine/bus.py`)

Part 6 of the thinking series ("Do You Have to Control Your Thoughts?"). Everything is original code drawing in the channel style.

## Set `bus`
City bus interior, side view. A row of blue patterned seats along the wall (`"sit": true` works for x 220-1700, seat 880),
three big windows, a grab rail with hand straps, yellow poles with red stop buttons, an ad strip and an LED panel.
- `time`: night (default) / dusk / day.
- `moving` (true): the city scrolls past the windows (far blocks slowly, near lamps / trees / shops fast), the straps sway and
  a warm glow sweeps along the wall each time a street lamp passes. `false` = the bus stands at a stop.
- `speed` (1.0), `ad` (text on the poster above the left window, e.g. "MASTER YOUR MIND IN 7 DAYS"; `false` = no poster),
  `sign` (dim text on the LED panel, default "NEXT STOP").
- Ambience: room + city traffic (quieter when `moving` is false).
- Per-frame set life works through `info["anim"]` (list of `f(c, t)`), drawn by `Atmosphere.back`; any set can use it.

## Props / icons
- `stop_button`: big red STOP button on a yellow pole (close-up icon). `pressed`: seconds after appearing (it sinks, glows, rings).
- `bus_sign`: the LED panel lit, `text` ("STOP REQUESTED"), blinks for 1.2 s. Over the set panel: prop at x 1580, y 202, s .62.
- `bus`: a city bus from the street (side view, ~1480 px at s 1). `doors` open/closed, `color`, `number`, `lit`, `moving` (wheels).
  Use as a `"back": true` prop on `street` (y 1000).
- `bus_stop`: stop sign on a pole, `text`.
- `cactus`: giant potted cactus (~1.3 x character height at s .62 on the bus seat row: x next to a sitter, y 1000, `back: true`).
  `sweater: true` = knitted sweater on the stem, `flower`, `sway`.
- `gift_bag` (`color`), `knitting` (`color`, `click`), `sandwich`, `balloons` (`number`, `colors`). All work as `holding`.

## Living room party
`"set": "home", "party": true` adds bunting, a snack table with a cake and candles (they glow), and balloons with a gold number
(`"party_number": "30"`).

## Characters
- Mia ponytail: `"hair": "ponytail"` (allowed by the channel lock) = the v5 up-do hairline + a thick swinging tail behind the head
  (front: on the side away from the face turn; profile: from the crown; back: down the middle with a scrunchie, `"scrunchie"` colour).
- Dress: knee-length flared skirt with folds and a thin sash with a bow (`"belt": "#hex"` or `false`).
- Build: `"width"` (1.0; e.g. 1.3 wider, .8 slimmer) scales the body, arms and legs but not the head; `"height"` scales the whole
  figure. Works in front, profile and back views.
- Hat `beanie` (`hat_col`, `pompom`), also in profile / back. Profile and back views now draw a side character's `bun` and
  profile `glasses`.
