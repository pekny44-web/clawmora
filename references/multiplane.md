# Multiplane sets (3. 12. 2026, P5, engine/multiplane.py)

Skill `kamera-strih-efekty` §3: on any camera move the layers move at different speeds; never move a scene as one flat plate.

```json
"multiplane": true,          // story (or per shot): true = k .4 (3. 12.: stronger, was .55) | number 0.2-0.9 | false
"multiplane_max": 60         // optional: max lag of the far plane in design px (default 60, was 40)
```

Planes of a world shot: **far** (sky, the view through a window, far skyline; k) → **room + figures** (1.0) →
**fg overlay** (`"fg"`, depth.py, 1.6). Closeups keep their blurred room at 0.5 and the far plane lags that.

- No set is redrawn. `prepare()` draws the set a second time on a `KeyCanvas` (proxy of the skia canvas):
  - windows: every sky helper calls `MP_.sky_hit(c)`; inside a clip smaller than 70 % of the plate the far region closes
    at the `c.restore()` that ends the clip (sky + the house opposite + city view = far);
  - outdoor: the set calls `MP_.far_end(c)` after its sky + far houses (added to all outdoor sets 3. 12.).
    A new outdoor set needs it, else `plan` says "has no far plane".
- far colour = the finished lit plate; behind window bars, the lamp and the lace band the gaps are bridged line by line,
  past the window edge the edge colour continues, the rest push-pull. Colour only from 3 px inside the region (no ink).
- Motion is relative to the shot's middle frame: there the picture is exactly the old one (contact sheets unchanged);
  toward the ends the far plane lags by (1 − k) of the camera change, capped at `multiplane_max` px (60) measured at the
  window corners. A static shot = no change.
- Without `"multiplane"` stills are pixel-identical to P4 (with `PYTHONHASHSEED=0`; without it some frames differ
  between any two runs, also on the old engine). `plan` (look period) asks for `"multiplane": true`.
- Cost: ~+12 % render time (720p test). Sets with no far plane: `bus`, `factory_hall` (no sky).
- Test 3. 12. (t7): kitchen60 / berlin_kitchen pan (window view lags, no ghost of the lamp or bars), kitchen60 night
  push, prague_street pan, square68 push 1.25 (spire / dome / sky lag), closeup push. All 37 sets build with the
  proxy, masks checked on an overview sheet. Selftest walk / netbag 0 jumps.
