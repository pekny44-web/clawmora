# Paper maps and plan-vs-reality charts (3. 12. 2026, P4, engine/mapx.py)

Skill `kamera-strih-efekty` §8 + ComradeYou camera profile: maps on period paper, English names, big -> small,
max 3 names, one moving element, hold >= 3 s; charts in-world, plan vs reality, zero baseline, sourced.

## `paper_map`
A folded atlas page: flat print (land tints, water lining along the coast, dash-dot land borders, rivers, graticule),
then the paper's tooth, stains and two fold creases multiplied over it; names in a condensed serif with a paper halo.

```json
{"kind": "paper_map", "s": [0, 1], "year": 1968, "accent": "CSSR",
 "views": [{"at": "+0", "center": [16, 51], "span": 2800},
           {"at": "Czechoslovakia", "center": "CSSR", "span": 1150, "dur": 2.6}],
 "names": [{"country": "CSSR", "at": "sits"}, {"country": "GDR", "pos": [13.4, 51.3]}, {"city": "Prague", "at": "Prague"}],
 "move": {"draw": "iron_curtain", "at": "border", "dur": 2.2},
 "layers": ["rivers", "graticule"]}
```
- `views`: `center` = country id, city name or `[lon, lat]`; `span` = frame width in km (a country id alone fits the
  country). Between views the map zooms INTO the target point (log zoom; the target slides to the centre as it grows).
  `dur` default 2.6 s, `ease` inout / out / linear. Zooming out gets a `CHECK` (maps go big -> small).
  Detail switches at 1400 km (coarse ~5 km / fine ~1.2 km simplification).
- `names` (max 3, more = `CHECK ... ERROR`): `{"country": id}` at the pole of inaccessibility of its largest part (or
  `pos`), letter-spaced caps; `{"city": name}` dot (square = capital) + name right (`"side": "left"`); `{"text", "pos"}`
  for an area ("WEST BERLIN"). `text` overrides. `at` = word / fraction; fade-in 0.35 s. A name whose box leaves the 5 %
  safe area when it appears or at the end of the shot gets a WARNING. (`labels` stay the hand-written stickers; on a
  map they get a CHECK.)
- City names follow `"year"` (shot or story): Karl-Marx-Stadt 1953-1990 (Chemnitz), Gottwaldov 1949-1989 (Zlín),
  Leningrad 1924-1991, Stalingrad 1925-1961, Stalinogród 1953-1956 (Katowice), Stalin 1949-1956 (Varna),
  Orașul Stalin 1950-1960 (Brașov). In a year of change both names are possible: set `text` from the brief.
  Sources: chemnitz.de (10 May 1953 / 1 June 1990), Aktuálně.cz (Zlín 1 Jan 1949 / 1 Jan 1990), Wikipedia list of
  places named after Stalin + list of renamed places in Romania (8 Sep 1950 - 24 Dec 1960).
- Pin for a place the data lacks (15. 12.): `{"city": "Tempelhof", "pos": [13.40, 52.47]}` (recipe `city:Tempelhof@13.40/52.47`) draws a dot with that name; before, an unknown city raised an error (`RM_MAPPIN_OLD=1`).
- Recipe row (15. 12.): `map ... move=route route="Gdansk; 13.40/52.47"` gives the route's places (city names or lon/lat with `/`); before, the key stayed on the shot and the route had no points (`RM_MAPROUTE_OLD=1`).
- `move` (one object; a list = ERROR): `iron_curtain` (drawn north -> south, barbed heavy line), `wall` (the 1989 ring
  round West Berlin from its northernmost point; West Berlin's tint fades in with it), `route` (`"route": [places]`,
  dashed pencil line with a moving dot).
- `accent`: one country (warm fill + border), one city (warm dot) or `"WB"` (West Berlin). Everything else in faded
  beige / olive / sand tints (no ostalgic kitsch, no political colours).
- `layers`: `rivers` (Danube, Elbe, Vltava, Oder, Vistula, Morava, Rhine, Volga ... 15; only up to a 2000 km span -
  wider, a simplified river reads as a border), `graticule` (5 deg above
  1200 km, 1 deg above 250 km), `iron_curtain` (static), `wall` (static; below 400 km the Berlin city limit is dashed).
- Hold: a `CHECK` when the map holds < 3 s after its last view change, line or name.
- Camera: fixed (the zoom is the re-projected map, lines stay crisp); `fold`, `stain` false to switch off.
- Speed at 1080: ~60-100 ms per frame.

## Data (`engine/data/geo_coldwar.json`, 0.7 MB, rebuilt by `scripts/build_geo.py`)
- Natural Earth 1:10m v5, public domain (no permission or credit needed): countries, German Länder, lakes, rivers,
  populated places. Karlovy Vary and Radom are not in NE 10m: town-centre coordinates (GeoNames). NE misspells Plzeň
  "Pizen" (aliased).
- Berlin Wall 1989: Senate of Berlin, "Verlauf der Berliner Mauer 1989" (Geoportal Berlin; data of the Land Berlin are
  under Datenlizenz Deutschland - Zero 2.0, credit optional: "Geoportal Berlin / Verlauf der Berliner Mauer 1989");
  copy used: npm `berlin-wall-shape` 1.0.1. Digitised from aerial photographs of 25 April 1989 at 1:5000 / 1:10000,
  "not exact to the plot". Pieces joined into one ring (river crossings < 0.8 km): West Berlin from the ring =
  488 km² (official 480 km²) - the check that the ring is right.
- Cold War borders from successor states: GDR = MV, BB, BE, SN, ST, TH (all of Berlin; Amt Neuhaus, GDR until 1993,
  sits in Niedersachsen today - below map scale except at < 200 km), CSSR = CZE + SVK, USSR = 15 republics,
  Yugoslavia = SVN HRV BIH SRB MNE MKD KOS; POL HUN ROU BGR ALB AUT unchanged since 1945-47. Projection: Lambert
  azimuthal equal-area centred 15 E 52 N.
- Iron Curtain = land border between the Warsaw Pact (USSR POL GDR CSSR HUN ROU BGR) and the rest; Albania (left
  1968) and Yugoslavia are not on it. Europe only (west of 41 E): from the Soviet-Norwegian border on the Barents Sea,
  along Finland, the GDR, CSSR and Hungary, to Bulgaria's borders with Greece and Turkey at the Black Sea (no
  Caucasus). For a narrower line (Stettin to Trieste) draw a `route`.
- No streets: at city scale (< 40 km) the map is outlines only - use a set for streets.

## `plan_chart`
An official typed report on a desk (Courier, slight tilt): PLAN hatched next to ACTUAL solid, typed values, legend.

```json
{"kind": "plan_chart", "s": [4, 4],
 "chart": {"title": "Tractors delivered, 1975", "unit": "tractors per year", "at": "plan", "real_at": "delivers",
           "accent": "real", "groups": [{"label": "1975", "plan": 60000, "real": 21000}],
           "source": "statistical yearbook 1976, p. 211 (fact sheet #12)"}}
```
- Always from zero; `min` / `baseline` / `ymin` other than 0 = ERROR. Negative values = ERROR. Max 4 groups.
- `source` is REQUIRED (ERROR without it) and never drawn: it ties the number to the fact sheet.
- The plan bars rise on `at`, the reality bars on `real_at` (the reveal; ~0.8 s each, 0.15 s stagger), values typed
  when a bar is 60 % up. `accent`: the warm colour on `real` or `plan` (or none).
- Camera: the default slow push and P3 camera keys work (no rotation).

## Tests 3. 12. (t5 = 3 maps + 1 chart, fake word timing; t6 = the same with mistakes)
- t5: zoom Europe -> CSSR (2800 -> 1150 km) smooth, curtain drawn north -> south, names fade in; Prague -> Vienna
  route, Zlín shown as Gottwaldov for 1968; Berlin 700 -> 48 km, wall ring drawn, West Berlin tint fades in; chart:
  plan, then reality. Map lints clean. Animatic 38 s in 19 s; 720p render 43 s in 81 s (2 jobs).
- t6: 4 names, 2 moves, zoom out, `labels` on a map, chart without source and with min 10000 -> all reported.
- Regression: stills of the selftest project pixel-identical to P3 (2nd run; the 1st run differs only by the known
  mouth.json quirk); selftest walk / netbag / scarf / headscarf 0 jumps.
