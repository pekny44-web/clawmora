# `art` shot, `ingest`, asset registry (4. 12. 2026, P9)

An illustrated film shot: a plate (finished illustration of a place), cut-out figures and things placed by their real
height, layers that move against each other with the camera, light and weather on top. It replaces nothing: puppet shots
still exist for episodes 1-4, new episodes use `art`, `paper_map`, `plan_chart`, `title`, `icon` ... and nothing else.

## What it cannot do
Animate a figure inside its picture (walk, talk, gesture); make depth from one flat picture (parallax needs layers that
are supplied: separate items, `fg` layers); change a pose (that is a cut to another picture of the same character).

## Folders and `ingest`
`P/art/` (and optionally a shared library: story `"art_lib": "path"` or env `RM_ART_LIB`; the project overrides the library):
```
art/raw/sets/*.jpg|png   plates, 16:9, no people, no text (ideal 2560x1440)
art/raw/cast/*.jpg|png   figures / things on a plain light background, or PNG with alpha
art/raw/fg/*.png         full-frame foreground layers with alpha
art/raw/ingest.json      {"anna_sit": {"holes": true, "blue": false, "box": [x0,y0,x1,y1], "tol": 30}}
art/assets.json          registry (written by ingest, edited by hand)
art/ingest_sheet.jpg     every cut-out on a dark and a light background + halo / luma numbers: LOOK AT IT
```
`python3 -m engine ingest <P> [--only id1,id2]` -> `art/sets/<id>.jpg`, `art/cast/<id>.png`, `art/fg/<id>.png`.
Cut-out = the pilot's method (flood fill from the corners, floor shadow removed when it touches the background, holes
kept with `holes: true`, soft edge) + the edge colour bled in from the inside (no light fringe). Existing registry
entries are never overwritten; new ones get `h_m` / `horizon` = null and `ingest` lists what is still missing.

## assets.json
```json
{"sets": {"kitchen_night": {"file": "sets/kitchen_night.jpg", "horizon": 540, "cam_h": 1.6, "floor_y": 1000,
                            "ref": {"y": 842, "px": 263, "h_m": 1.5}}},
 "cast": {"anna_sit": {"file": "cast/anna_sit.png", "h_m": 1.15, "facing": "R", "pose": "sit", "shadow_w": .6}},
 "fg":   {"fence_fg": {"file": "fg/fence_fg.png"}},
 "archive": {"news_1": {"file": "archive/news_1.jpg", "source": "...", "license": "..."}}}
```
All pixel numbers are in design space (1920x1080), whatever the file's resolution. A plate needs `horizon` OR `ref`
(one object of known height standing at a known row: `y` = its feet row, `px` = its pixel height, `h_m` = real height;
the horizon is then y - cam_h * px / h_m). Scale of an item: h_m * (ground_y - horizon) / cam_h px. No scale = `plan` says so.

## The shot
```json
{"kind": "art", "s": [3, 5], "set": "kitchen_night", "time": "night", "plate_par": 1.0,
 "items": [{"id": "anna_sit", "x": 820, "ground_y": 900, "face": "R", "depth": "mid", "behind": null,
            "par": 1.0, "at": "radio", "until": null, "tone": 1.0, "tint": null, "shadow": true,
            "move": {"to_x": 1400, "to_y": 900, "at": "tank", "dur": 5, "ease": "inout"}}],
 "fg": [{"id": "fence_fg", "par": 1.6}],
 "glows": [{"x": 1300, "y": 560, "r": 260, "color": "#E9A23B", "a": .5, "flicker": .25, "at": "radio"}],
 "weather": "rain", "outdoor": true, "cam": {"move": null}, "warm": "radio",
 "labels": [], "stamp": null, "grade": null}
```
- `x` = feet centre, `ground_y` = feet row (design px). `h_m` is taken from the registry unless given; `px_h` = manual
  pixel height (then `plan` notes it is not measured). `face` L/R flips when it differs from the registry `facing`.
- Drawing order: `depth` back < mid < near < front, then `ground_y`; `behind: id` draws just before that item.
- `move`: the item travels (x and ground_y; scale follows ground_y, so a car driving away gets smaller). `at` / `until`
  make an item appear / disappear (0.35 s fade).
- Parallax: a layer with factor `par` moves `par` times as much as the camera; reference = the camera of the shot's
  middle frame (so a contact sheet equals the composition). Plate `plate_par`, items `par` (default 1.0), foreground
  `par` (default 1.6). Static camera = no parallax. Camera = the usual `cam` (move presets, zoom, focus, keys, handheld);
  the default is STATIC (no auto push, no drift).
- `glows`: additive light (screen blend) with deterministic flicker (a function of time, same in every render).
- `weather` (rain, snow, fog, leaves) reuses the existing atmosphere; rain in an art shot is outdoor unless `"outdoor": false`.
- `tone` multiplies a cut-out's brightness (a figure lighter than its plate: 0.8), `tint` multiplies its colour. `warm` names
  the one item or glow that carries the accent (for the director's check; not drawn).
- Labels, stamp, `grade`, `time`, `hold`, `trans`, captions and the camera profile work as in every shot.

## plan lines
`art plate ... is not in assets.json`, `plate file missing`, `item ... not in assets.json`, `no h_m`, `no scale`,
`only N px tall` / `more than 1.4 frames`, `manual px_h`, `archive ... has no source / license`, `more than 3 archive moments`.
Missing plate / item = a placeholder in every render (red `[NEW: name]`, dashed box), so the animatic runs before assets exist.

## Not built yet (spec phases 3 and 4)
Archive frames (`archive` is only linted), automatic tone matching of cut-out and plate, atmospheric depth,
overlays beyond weather and glows (smoke, searchlight, dust), size check against a second reference object.


## P10 (4. 12. 2026): široké kulisy a složené místo
- Plate s `"panorama": true` v assets.json se neořezává na 16:9: výška = rámec, kamera / `view_x` (design px) posouvá po šířce.
- `layers` v art záběru (zezadu dopředu): `{"id", "part": all|above|below, "par", "dy", "x", "scale", "feather", "tone", "over"}`.
  `id` je z `layers` nebo ze `sets`. Registrový `horizon` vrstvy dopadne na řádek `horizon` záběru (default 540) + `dy`;
  `part above/below` ořízne vrstvu v tom řádku s měkkým přechodem `feather` (px). Záběr bez `set`, jen s `layers`, je složené místo
  (škála postav z `horizon` záběru). `over: true` = vrstva se kreslí přes postavy.
- Registr `layers`: PNG s alfou (+ `horizon`). Vyrobí ho `engine.art_ingest.key_sky(im, cut_row, tol=9)`: obloha po řádcích
  (gradient, uzavřené kapsy mezi dráty), země pod `cut_row` pryč.
- Neověřeno: shoda světla a barev mezi vrstvami z různých obrázků (dusk obloha + day sídliště nesedí), švy u dlouhých pásů,
  postavy v složeném místě (jen kulisy testovány).


## P11 (4. 12. 2026): světlo podle `time`, focus na prvek, ambience
- `time` u `art` záběru: `day` = beze změny; `dusk` = teplé přebarvení, `night` = modré ztmavení celého obrazu (plátno, prvky, vrstvy, popředí). Záře (`glows`) se kreslí až nad ním, lampa v noci zůstane jasná. `"wash": [r, g, b]` přepíše barvu, `"wash": false` vypne, `"wash_a"` (0..1) je síla. První laděný odhad barev: ověřit na dalších plátnech.
- `cam.keys[].focus` může být id vystřiženého prvku z `items` (kamera míří na jeho hlavu = `y` nohou − 0,85 × výška).
- `art` záběr bere ambienci jen z pole `ambience`; bez něj je ticho (dřív ji ignoroval a dostal půl-hlasitě ambienci předchozího záběru). Výchozí „room" se pro `art` nepoužívá.


## P12 (4. 12. 2026): rig postavy na plátně (`chars` v `art` záběru)
Pokyny v10/v11 §0: postavy kreslí a animuje kód, ilustrace jsou jen pozadí. `art` záběr proto bere i `chars` se stejnými poli
jako `wide` (`acts`, `walk`, `enter`, `beats`, `emotion`, `pose`, `holding`, `talk`, `interact` …) plus:
- `ground_y` = řádek nohou (design px); měřítko z plátna: `s = h_m * px_per_m(ground_y) / 680` (680 px při s 1 = 1,7 m).
  `h_m` u postavy, jinak v castu, jinak 1,7. Ruční `s` přepíše (plan to hlásí).
- `depth` (back / mid / near / front) a `par` (paralaxa jako u `items`); postavy a výřezy sdílí jedno pořadí (hloubka, pak řádek nohou).
- Světlo rigu: ze nejbližší `glows`, jinak `"light": {"dir": -1 | 1, "src": "#hex"}` (výchozí zleva, denní). Měkký kontaktní stín
  a dlouhý vržený stín od světla jako ve `wide`.
- Kreslené rekvizity (`props`, např. rádio, tramvaj) se kreslí po postavách, zatím bez paralaxy a bez měřítka z plátna (`s` ručně).
- Postava chodí po přímce ve stejném `ground_y` (měřítko se v chůzi nemění); chůze do hloubky zatím ne.
- Plátno je jedna plochá vrstva: co má být PŘED postavou (formy, zábradlí, sloup), musí přijít jako `fg` / `layers` s `over: true`
  nebo jako výřez v `items` s vyšší hloubkou. Postavu stavět jen na volnou podlahu plátna (ověřit ve stills).
Ověřeno 4. 12.: test tovární hala (horizont 605) + sídliště (690), chůze, druhá postava v hloubce, pan, 720p snímky a výřezy;
selftest 10 scén 0 skoků; `jumps` na testu 0. Neověřeno: sed na plátně, `interact`, noc s `glows`, celý díl.
Vzhled rigu ještě není v §14 looku (tenčí obrys, plochá pleť) – to je samostatný krok enginu (look update).

## P14 (5. 12. 2026): kódové rekvizity v art záběru (`engine/art_props.py`)
- Položka `items` s `"code": jméno` místo `id`: nekreslí se z obrázku, ale kódem; měřítko z plate (px/m v `ground_y`) jako u rig postavy,
  řadí se do hloubky s postavami (`depth`, `ground_y`), funguje `par`, `at` / `until`, `move`. Bez záznamu v assets.json.
- Kreslí se v metrech, obrys 0,015 m = LW rigu (1,7 m = 680 px), ploché barvy + měkký cel stín na straně od světla (`light` 1 = světlo zleva).
- `qz` (díl 5, albánský bunkr QZ; rozměry z fact sheetu: kopule Ø 3 m, válec Ø 1,8 m uvnitř, stěny ~0,3 m):
  `part` dome | mould (ocelová mísa dnem vzhůru) | unit (kopule na válci) | sunk (kopule zapuštěná, hlína před okrajem);
  `turn` (°, 0 = střílna ke kameře) + `turn_to/at/dur`; `lift` (m nad zemí) + `lift_to/at/dur`; `hook` (lano, hák, 4 řetězy, kývání `sway`);
  `wet` 0..1 (tmavší, pohyblivý lesk); `seam` (šev formy na okraji, výchozí ano); `thumb` (otisk palce v okraji, jen pro velké záběry); `tone`.
- `plan` hlásí neznámé jméno, chybějící měřítko plate a rekvizitu menší než 24 px.
- `lorry` (díl 5, Jiefang CA-10 podle ref6 č. 28; ~6,7 m, rozvor ~4 m, kabina ~2,2 m, kola ~1 m): `view` side | front, `face` R | L (side),
  `load: "qz"` = kopule na korbě (v boku za bočnicemi, zepředu nad kabinou), `driver` (sedí, výchozí ano), `turn` střílny nákladu.
  Kola se točí podle ujeté dráhy z `move`, při jízdě lehce pruží karoserie a z výfuku jde kouř. Jezdí jen po zemi (`move` po `ground_y`).
- `tv` (díl 5, podle ref5 č. 21; skříň 0,62 × 0,48 m): `elev` (m nad podlahou = výška stolku), `screen: {"set", "pan": [u0, u1], "zoom", "from", "dur", "v", "gain"}`
  = plate z assets.json v č/b s řádkováním a blikáním; `img2: {..., "at"}` druhý obraz; `snow_at` sníh; `off_at` obraz se stáhne do čárky a tečky;
  `dial_at` knoflík se otočí; `can_at` plechovka na anténě. Najetí do obrazovky = `cam.keys` se zoomem (obraz se kreslí v plném rozlišení plate).

## P15 (5. 12. 2026): drobné kódové rekvizity dílu 5 (`engine/art_props2.py`)
- `hand` (předloktí + ruka pro inserty; `side`, `angle`, `keys` [[cue, dx_m, dy_m]], `thumb`, `hold` pen|coupon, `scribble`), `print` (otisk palce),
  `sleeper` (spáč pod dekou, dýchá, `turn_at`), `sack` (`n` stoh), `pile` (hromada písku, `h_to` mění výšku), `desk`, `stool`, `nailhole`.
- Všechny berou `k` (násobek měřítka, když je rekvizita na zdi / blízko objektivu) a `oy` (posun v px, když řádek nohou musí ležet pod horizontem).
- Postava s ručním `s` + `"s_ok": true` = vědomě mimo měřítko plate (blízko objektivu, vleže); `plan` ji pak nehlásí.
- Story `"mirror": "<set>"` = otevírací místo, které konec zrcadlí (když hook začíná jinde). `plan` L2 nehlásí položky bez textu.
Ověřeno na stillech a 480p animatiku dílu 5 (93 záběrů); selftest 10 scén 0 skoků.

## Chůze do hloubky (7. 12. noc, `engine/depthwalk.py`)
Postava na art plátně může jít do hloubky: od kamery (zmenšuje se) nebo ke kameře (roste).
```json
{"id": "novak", "x": 700, "ground_y": 1000, "to_x": 1100, "to_y": 760}
{"id": "novak", "x": 300, "ground_y": 760, "acts": [{"do": "walk", "to": 1500, "to_y": 900}, {"do": "wait", "dur": 1}, {"do": "walk", "to": 900}]}
```
- `to_y` (cílový řádek chodidel) a `to_x` u postavy, nebo `to_y` u chůze v `acts` (víc úseků za sebou; úsek bez `to_y` zůstane na řádku, kde postava je). `walk: [x0, x1]` + `to_y` = chůze z x0 do (x1, to_y).
- **Princip:** postava jde obyčejnou rovnou chůzí enginu ve „virtuálním“ x při své počáteční velikosti. Délka té chůze = skutečná vzdálenost po zemi v metrech. Každý snímek se pak celá postava vykreslí přes jednu transformaci: kořen → bod na zemi, kam došla, zvětšený / zmenšený podle perspektivy. Rychlost (m/s, `gait.speed`, `walk_slow`), časování kroků, zamčená chodidla, rozjezd a dojezd kroku i zvuk kroků jsou tak ty samé, už otestované. Nohy nekloužou ani při změně velikosti.
- **Hloubka:** plátno dává jen velikost (px na metr = (y − horizont) / cam_h), ne vzdálenost. K té je potřeba ohnisko: `focal` (design px) u záběru nebo u plátna v `assets.json`, výchozí je zorný úhel 50° (2059 px). Přímka na obrazovce je přímka i na zemi, takže postava jde po úsečce, ale rovnoměrně v metrech: jak se vzdaluje, na obrazovce zpomaluje, jako skutečná chůze.
- **Natočení:** chůze hlavně do strany = profil jako dřív. Hlavně do hloubky (hloubka > 1,2× bok) = zezadu (od kamery), nebo zepředu (ke kameře). Postava se do směru nejdřív otočí, na konci se otočí zpátky do místnosti.
- **Délka:** chůze trvá, kolik potřebují metry. Když skončí po střihu, `plan` to hlásí (delší záběr, kratší chůze, nebo `gait.speed`). `plan` (lint) hlásí i velikost postavy v cíli (pod 40 px nebo přes 1,6 snímku).
- Kamera s `focus` na postavu, pohled jiných postav (`root_x`) a boční světlo (`rim`) berou skutečný bod na obrazovce.
- Selftest: `depth_away`, `depth_toward` (vlastní rýsované plátno ulice, 0 skoků). Dosavadních 20 scén selftestu je beze změny.
- Nejde (zatím): chůze po křivce (jen úsečky za sebou), schody v hloubce. Zezadu krok čte méně výrazně než z profilu (jen zdvih nohou).
- `RM_DEPTHWALK_OLD=1` = `to_y` se ignoruje.
- **I na perspektivních kulisách enginu** (9. 12.): `estate_street`, `park61`, `border61`, `prague_street`, `warsaw_parade`, `berlin_kitchen` a další sady s `persp.PERSP` berou `to_y` / `to_x` stejně, jen se startovní řádek chodidel píše jako `y` (ne `ground_y`). Země je vlastní kamera kulisy (ohnisko 700, horizont a `vx` ze záběru), takže postava jde po stejné zemi, jakou kulisa kreslí. Ověřeno na `estate_street`: Ivan odchází od kamery po silnici k zaparkovanému autu, Eva jde z dálky šikmo ke kameře; velikost sedí s autem a chodníkem v každém snímku. Selftest `depth_set_away`, `depth_set_toward`: 0 skoků, 0 přepnutí. `RM_DEPTHSET_OLD=1` = na kulisách enginu se `to_y` ignoruje.
