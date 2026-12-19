# Adult rig (27. 11. 2026, Behind the Curtain)

Realistic adult proportions for the history channel, from the user's Flow references. Mia, Leo and every old story.json are unchanged.

- Cast entry: `"rig": "adult"` on any character, e.g.
  `"eva": {"rig": "adult", "skin": "light", "outfit": "blouse_skirt", "color": "#8A8A84", "skirt": "#6E7250", "pants": "#4A4642", "hair": "low_bun", "hair_col": "#3A3530", "lashes": true}`
- Body: ~6 heads tall (head scale .54, legs +134 px, shoulders `width` 1.24), longer narrower face, wider neck, arms reach mid-thigh,
  smaller natural hands, thinner ink and outer contour, no cheek blush. Optional overrides: `"head"` (head scale), `"legs"` (extra leg px), `"width"`.
- Eyes: small almond eye, small dark iris, one lid line (no Mia eyes, no lash wings).
- Faces: `kit.ADULT_FACES` maps every emotion to calm, readable faces (worried = wavy mouth + inner brows up, sad = half eyes + frown,
  angry = brows down + frown, happy = small smile, shocked = wide eyes + o). Blinks and lip-sync mouths are kept.
- Hair (front, profile, back): `side_part` and `crew` for men (always short: long hair was persecuted in ČSSR, "máničky", 1966),
  `low_bun` (middle part, hair pulled back, bun at the nape), `waves` (short 1960s waves, older women).
- Works in front, 3/4, profile and back views and in wide shots and closeups (head_cy / hip_h follow the rig).
- Not yet done: period outfits (cardigan, overalls, headscarf, flat cap, uniforms), hands in face poses (chin/cheek) may need tuning.

## Period outfits (27. 11. 2026, step 2)
- `outfit`: `cardigan` (open knitted cardigan over a blouse, `shirt` = blouse colour), `jacket` (short work jacket, collar, chest pockets),
  `overalls` (bib + straps over a shirt; sleeves = `shirt`), `uniform` (plain tunic, four pockets, belt; NO insignia or ranks),
  `coat` (adult rig: mid-calf; `"belt": false` = plain wool coat), `suit`, `sweater`. Any of cardigan / sweater / jacket + `"skirt": "#hex"` = knee-length skirt.
- `sleeve`: sleeve colour different from the body. Adult default trousers: same as the outfit for suit / overalls / uniform, dark grey otherwise.
- `hat`: `headscarf` (frames the face, knot under the chin, small dots; use with `"hair": "none"`), `flatcap`, `helmet` (plain steel helmet),
  `peaked` (police cap, plain band, no badge). All four also in profile and back views.
- `neckerchief`: true or a colour = pioneer neckerchief (front view only for now).
- `"age": "child"`: child proportions (head .7, shorter legs, height .74, narrower). On a full-body char (`"char": "muz_a"` boy / `"zena_a"` girl, 11. 12.): the head x1.25 grown from the chin, a child face (shorter lower face, rounder eyes, smaller nose, flatter brows, no under-eye line; hair fitted to the child head, fringe lower on the forehead: hair3d.CHILD_FRINGE), height .74; `"head_k"` overrides the head scale (charfmt.child_k). `RM_CHILDBODY_OLD=1` = a shrunk adult.
- Example cast: soldier `{"rig": "adult", "skin": "light", "outfit": "uniform", "color": "#5C6244", "hair": "crew", "hat": "helmet", "hat_col": "#545A3E"}`,
  grandmother `{"rig": "adult", "skin": "fair", "outfit": "coat", "belt": false, "color": "#4A453C", "hair": "none", "hat": "headscarf", "hat_col": "#6E6A58", "lashes": true}`.

## Sets for Behind the Curtain (27. 11. 2026, step 3, engine/curtain_sets.py)
- `"set": "prague_street"`: generic old tenement street (no landmarks), TRUE SCALE (floor ~3 m). `"view"`: `wide` (whole facades,
  people / tram / tank s .12), `mid` (ground + first floor, s .36), `near` (street level, door + shop window, s .72).
  The set info returns `scale` (the right s for that view) and `road` (y of the tram rails). Options: `lamps`, `tracks`, `wires` (all true), `lit` (share of lit windows), `seed`.
- `"set": "kitchen60"`: 1960s kitchen, two-tone oil-paint wall, tiles, enamel pots, tube radio on the counter (`"radio_on": true` = warm dial
  glow), window to the street with a lace half-curtain, oilcloth table + two chairs (`"sit": true`), pendant lamp. `radio_x` moves the radio.
- `"set": "square68"`: wide square, tenement row, cobbles, tram rails, crowd with Czechoslovak flags and blank signs (`crowd`, `rows`).
  Hero in front: feet y 1020, s ~.6. The tank prop (step 4) goes in the middle.
- `"time": "dawn"`: these sets draw a real grey dawn (cool sky, haze, few lit windows, lamps still on) + grade `grey_dawn`.
  Other sets still treat dawn as dusk light. `night` = 4 a.m. look (few lit windows, street lamps).
- `tube_radio(c, x, y, s, on)` and `crowd(...)`, `tenement(...)` are reusable drawing helpers.

## Props for Behind the Curtain (27. 11. 2026, step 4, engine/curtain_props.py)
- `tank`: generic 1960s Soviet medium tank (T-54/55 type after the user's reference: sloped glacis, spoked wheels, toothed sprocket,
  fender boxes, rear fuel drums `drums`, dome turret forward of centre; no markings). Origin = ground under the middle (~1000 px long at s 1).
  Options: `drive` {"from": -1500, "to": 0, "dur": 5, "ease": true} (offset along its driving direction from the moment it appears;
  wheels and tracks turn, dust behind), `face` (-1 = drives left), `stripe` (white identification stripe - check the fact sheet first),
  `hatch`, `turret` (gun angle, degrees up), `dust`.
- `tram`: Prague tram of the 1960s (Tatra T3 type, ~14 m, after the user's reference): cream skirt, red band, grey roof, three folding
  doors with narrow windows, bogies, diamond pantograph, mirror. `drive`, `face`, `lit`, `number`.
- Vehicles are drawn at REAL scale (27. 11. 2026 fix): use the same `s` as the characters next to them (tank ~1.4x a person's height,
  ~6 m hull). `drive` offsets are screen pixels (from -2200 = enters from 2200 px behind), independent of s.
- `tube_radio` (icon, `on`), `newspaper68` (special edition: `title`, `text`, `special`; default unreadable), `flag_cs` (Czechoslovak flag on
  a pole, waving), `bouquet` (`colors`, `paper`).
- New prop options for every prop: `"pop": false` = no pop-in scale (vehicles that drive in). Props in `props.GROUND` get no generic shadow.

## Channel colour style (27. 11. 2026, step 5, engine/period_look.py)
- story.json top level: `"look": "period"` = faded period print for the whole video: colours muted to ~66 % saturation toward
  grey / beige / olive, ONE accent hue keeps full colour (`"accent": "red"` default; also orange / yellow / green / blue / "#hex"),
  lifted blacks + softer whites with a slight warm-olive tint (`"fade": 1.0`), moving film grain (`"film_grain": 1.0`, 0 = off).
- A shot can opt out with `"look": "none"` or use its own `"accent"`. Cards (title / chapter) are not affected.
- Cost ~24 ms per 1080p frame (render ~15 % slower). Old stories without "look" are unchanged.

## Perspective (27. 11. 2026, engine/persp.py) - sizes are computed, never guessed
- Perspective sets have a horizon (screen y of the eye level) and a camera height (1.6 m). Pixels per metre at screen y =
  (y - horizon) / 1.6, so a 1.7 m adult anywhere has the eyes near the horizon; tank 2.35 m, tram 3.1 m follow automatically.
- On these sets LEAVE OUT "s" (or "s": "auto") for characters and ground props and give "y" = feet / wheels on the ground
  (bigger y = closer to the camera). Explicit numbers still win. Characters and props are drawn far-to-near (depth order).
  Prop option `"metres"` = real height of a non-vehicle prop standing on the ground (default 1.7 = drawn at character scale).
- `prague_street` default view is now `"persp"`: one-point street (road 10 m, two tram tracks, 3 m pavements, tenements both sides,
  lamps, wires, closed far away), horizon 520, `vx` moves the vanishing point. Flat views `wide` / `mid` / `near` still exist.
- `square68` is now in perspective: front row + side rows of tenements, cobbles, tram rails, crowd of ~600 people at real size
  by distance (flags, blank signs), open centre for the tank / hero. Horizon 500, `density`. Old flat version: `square68_flat`.
- `kitchen60` (side-on room) has a horizon too (538): characters at the floor line y 1050 get s .8 automatically.
- Typical placement on the square: tank y 620-700 (8-12 m away), hero y 960-1060 (2-3 m). Street: hero y 900-1060, far people y 600-700.
- Vehicles are side views: in a one-point street they look right only crossing the frame (parallel to the screen), not driving
  toward the camera (front views of tank / tram are still to do).
- Engine change: `Shot.draw_layer` (characters + world props) is used by both render paths, so sets can reorder them by depth.

## Front / rear views and driving toward the camera (27. 11. 2026, after the user's 2nd reference set)
- `tank` and `tram` take `"view": "front"` or `"rear"` (default side). Front tank: low wide turret dome, muzzle toward the camera,
  sloped glacis with V splash board, tracks end-on (links roll with `moving`), headlights; rear tank: engine grille + two fuel drums.
  Tram T3 front: split windscreen, three headlights, route board; rear: rear window, tail lamps. Same real-world scale (auto s).
- On perspective sets a ground prop can move in depth: `"approach": {"from_y": 560, "dur": 6, "ease": true}` = drives from far away
  (y 560) to its "y" (toward the camera) - or away when from_y > y - on its own line to the vanishing point; size follows the
  perspective every frame and the depth order with characters updates (it passes in front of / behind people correctly).
  Use view front for approach, view rear for driving away.

## Period facades (27. 11. 2026, after the user's 2nd reference set)
- Perspective tenements (`persp._facade`, used by the street and the square): window surrounds + sills, pediments on the first floor
  (triangular / segmental / flat per house), pilasters between bays, string course, heavy main cornice with dentils, roof + dormers,
  rusticated ground floor, arched doorway, shop windows with canvas awnings, drainpipes, damp stains. Ink width and detail fall off
  with distance; light distance haze only.
- One street side is in shadow (`"shade_side": 1` right / -1 left), real cobblestones near the camera, optional street lindens
  (`"trees": true`). The square's crowd lines the open middle (75 % in bands either side), denser near the camera.
- Far old-town skyline (generic baroque dome, gothic spire, clock tower; `"skyline": true` default) seen through the street opening
  and over the square's back row; street lindens are one merged crown silhouette with inner shading; ~14 % of the square's crowd
  raise an arm (protest, no weapons).

## 27. 11. 2026 (pilot Prague 1968)
- Hats: `"hat": "pilotka"` (Soviet side cap, khaki, worn tilted, small red star at the front; `star_col` to change) and
  `"hat": "tankcap"` (tanker's padded leather helmet, ribbed crown, ear flaps, no badge). Both also in profile / back views.
  Channel rule: the star stays small, part of the costume, never a thumbnail motif.
- Set `bakery68`: Czechoslovak bakery shop. Bread shelves with price cards (0,30 / 2,60 / 3,20), counter with dial scale,
  tube radio between scale and till, shop window to the street. o: `time`, `radio_on`, `loaf_on_scale`, `sign` (paper sign
  text, e.g. "OTEVŘENO"), `empty` (0..1 bare shelves), `radio_x`. Side-on like kitchen60 (floor 1050, scale like the kitchen).
- Props `field_map` (folded paper map, no names) and `loaf` (round loaf, `paper`).
- Graphics theme `"graphics_theme": "archive"` (story) or `"theme": "archive"` (shot): aged archive paper backdrop for icon / counter /
  list shots (fibres, halftone dots, fold creases, dark edges), plate = paper disc with a thin rust ring. Use it on this channel:
  the default pastel Mental Tips backdrop does not fit. Clock icon `"hm": "1:30"` = fixed hands. Vehicle icons need `"s": .3`.
- Avoid for now: `skyline` (modern towers) and `map` (fantasy blobs) - they do not fit 1968; use square68 night / icons instead.
  Adult `moustache` draws badly (grey strokes on the cheek). Counter: no `icon` with vehicles; `suffix` hides the number -> put units in `caption`.
- 27. 11. evening (pilot fixes): adult rig walking = true profile, ~1.3 m/s (520*s px/s), leg phase from distance (no foot slide);
  `enter`/`exit` duration follows the distance. Seated adults: hips land on the seat (extra leg length no longer subtracted twice).
  Sit at a side-on table: `"view": "profile"`, face toward the table, x on the chair (kitchen60 chairs 1190 / 1690).
  Vehicles in a one-point street drive only along the tracks (front view `approach`, or rear view receding); never side-on across.

## Behind the Curtain, díl 2 (28. 11. 2026): Berlín 1985 / 1992 (`engine/curtain_berlin.py`)
- `berlin_stairwell` – 4. patro starého činžáku (side-on, podlaha y 1050): dvoje dveře (vlevo její x 420, vpravo jeho x 1500), zábradlí dolů uprostřed, holá žárovka, okénko do dvora, opadaná omítka. `note: true` = lístek na levých dveřích, `bucket: x` (+ `bucket2`) = kbelík uhlí u dveří, `name_l`/`name_r` = text jmenovky. `variant: "hall"` = přízemí se schránkami, vchodovými dveřmi (x 1580) a schody nahoru.
- `reading_room92` – čítárna archivu 1992 (den): regály šedých krabic, vysoké okno, dlouhý stůl, zelené lampy, spis; židle na koncích stolu x 220 (face 1) a 1320 (face -1). `variant: "interrogation"` = výslechová místnost 1986 (noc): kartotéka, prázdný rám (žádný portrét), zatažené okno, stůl, lampa svítí na židli návštěvníka; židle x 780 (vyšetřovatel, face 1) a 1500 (návštěvník, face -1).
- `berlin_kitchen` – Annina kuchyně 1985: kachlová kamna vlevo (x 300, `glow` 0–1, v noci sama .7), kbelík uhlí (`bucket: x`, výchozí 520, 0 = žádný), dveře do chodby (x 700), dřez se závěsem, police (plechovka kávy, hrnky, malé rádio `radio_on`), okno s krajkou, stůl a židle jako kitchen60 (sedět x 1190 / 1690).
- Rekvizity/ikony: `coal_bucket` (na zemi), `kachelofen` (kachlová kamna na zemi, `glow` 0–1), `door_note` (`text`), `stasi_file` (`open`, `name`), `west_letter` (`wavy` = otevřená párou).
- Vylepšení 28. 11. (detaily, světlo, pohyb): schodiště má časové vypínače (oranžové tlačítko) a rohožky, žárovka v noci jemně bliká a občas zakolísá. Výslechovna: psací stroj, popelník, studené modré okolí, prach v kuželu lampy. Čítárna: prach v pruhu slunce. `berlin_kitchen`: kalendář, odkapávač s talíři, lopatka na uhlí, kamna plápolají (oheň se mění), `cups: true` = dva hrnky s tenkou párou na stole, `snow: true` = jemný sníh za oknem (nepoužívat `weather: snow`, je moc hustý), kouř z komínů za oknem (ve dne).
- Paže u stolu (28. 11.): sedící postavy z profilu mají místo visících rukou dlaně na stehnech (platí pro všechny kulisy). Nové pózy: `table` (předloktí na stole), `cup` (bližší ruka drží vlastní hrnek, kreslí se s rukou; zhruba každých 6,5 s usrkne: hrnek jde k puse, nakloní se a vrátí na stůl; ten hrnek pak vynech ze stolu, např. `"cups": [1560]`), `hands_folded` (ruce sepjaté na stole, výslech), `pat` (ruka přes stůl dvakrát poplácá druhého po ruce hned po beatu, např. `"beats": [{"at": "pats", "pose": "pat"}]`). Hrnky na stole: `cups: true` v `berlin_kitchen`.
- Schody (28. 11.): kulisa může v `info` vrátit `stairs = (x0, x1, stoupání na px)`; postava, která jde (walk/enter/exit) přes x0, stoupá po schodech (nohy se zvedají výš, stín slabší). `berlin_stairwell` `variant: "hall"` má schody od x 1200 doprava ven z obrazu: `"walk": [800, 2050]`. Vypnout pro postavu: `"stairs": false`.
- Annina kuchyň má menší stůl (0,9 m): sedět x 1240 / 1640, hrnky výchozí x 1390 / 1490. Pózy u stolu kratší (ruce u vlastní hrany stolu); `hand_out` = natažená ruka přes stůl (pro toho, koho druhý poplácá).
- Nohy z profilu mají koleno (28. 11.): zvednutá nebo přitažená noha se v koleni ohne dopředu (stehno = holeň, délka nohy stejná). Platí pro každou chůzi z profilu; na schodech se nohy zvedají výš, krok je kratší a chůze po schodech je ~1,9× pomalejší než po rovině.
- Schody v2 (28. 11.): chodidla dopadají na desku schodu, na kterém právě jsou (ne na šikmou rampu). Tělo stojí na nižší noze; vyšší noha se ohne v koleni, a když na ni postava přenese váhu, celé tělo se zhoupne o schod výš. Noha ve vzduchu přejde na další schod plynule u jeho hrany. `stairs` v info kulisy = (x0, x1, stoupání na px, šířka schodu).
- Vánoce v NDR (28. 11.): `berlin_kitchen` `christmas: true` = schwibbogen (krušnohorský svícen se 7 svíčkami, plamínky se chvějí) na parapetu okna, Räuchermann (kouřící figurka) na polici, štola na talíři na stole; `coffee_bag: x` = sáček západní kávy (bez značky, jen „KAFFEE“). Ikony: `schwibbogen`, `west_coffee`, `raeuchermann`.
- Přirozenost pohybu (28. 11., platí pro celý kanál, rig adult):
  - Sedání/vstávání (z profilu): u sedící postavy `"sit_down": "slovo"` = do toho slova stojí u židle, pak se za ~1 s posadí (kolena se ohnou, boky jdou dozadu, trup se předkloní, ruce vyrovnávají); `"stand_up": "slovo"` = opačně.
  - Chůze: první krok zrychluje, poslední zpomaluje; odchod (`exit`) začíná zlehka; při chůzi mírný předklon (víc v prvních krocích); stojná noha má lehce pokrčené koleno.
  - Přechody póz: dospělí pomaleji (0,42 s), loket jde napřed, ruka dobíhá a dokmitne.
  - Klid: ramena dýchají, oči spočinou na nejbližší druhé postavě (pohled zepředu), ruka se občas pohne (stojící, póza idle).
  - Otočení (`face` v beatu): pomalejší a plynulé, oči jdou napřed.
- Sedání v2 (28. 11.): nohy se v druhé půlce dosedání plynule přetvoří do tvaru sedu a ruce sjedou na stehna, takže konec nepřeskočí. Kabát a sukně z profilu se při sedání postupně přehodí přes stehna (přední lem za kolenem, zadní díl na sedáku) a v sedu tak zůstanou. Kulisy dílu 2 hlásí vlastní židle (`SEAT_SPANS`), engine k nim nepřidává druhou.
- Pravidlo (28. 11., od uživatele): v kabátě nikdo nesedí. Sedící postava má vždy verzi bez kabátu (svetr / sako, sukně); kabát visí na věšáku: rekvizita `coat_rack` (na zemi, `coat` = barva kabátu postavy, volitelně `hat`, `scarf`), např. `{"icon": "coat_rack", "x": 1720, "y": 1050, "pop": false, "coat": "#6E7050"}`.
- Akce v čase (28. 11.): u postavy `"acts": [...]`, každá akce začne u slova (`"at"`) nebo hned po předchozí:
  `{"do": "walk", "to": x}`, `{"do": "coat_off", "rack": x, "to": "<cast id bez kabátu>"}` (chytí límec, svlékne kabát, drží ho před sebou, pověsí ho na věšák), `{"do": "sit"}` / `{"do": "stand"}` (z profilu, čelem ve směru poslední chůze nebo `"face"`), `{"do": "wait", "dur": s}`.
  Věšák k tomu: `{"icon": "coat_rack", "x": ..., "y": 1050, "pop": false, "coat": "<barva>", "hang": "<id postavy>"}` = kabát se na něm objeví v okamžiku pověšení.
  Příklad (výslech): `"acts": [{"do": "walk", "to": 1640}, {"do": "coat_off", "rack": 1790, "to": "anna"}, {"do": "walk", "to": 1500}, {"do": "sit"}]`.
  9. 12.: `{"do": "walk", "to": x, "enter": <x okraje>}` = příchod zpoza okraje: bez otočky, okraj překročí na slovo (`RM_WALKIN_OLD=1` = postaru). Řetěz končící `sit` / `stand` se posune dřív, aby skončil 0,3 s před střihem, jinak varování (`RM_ACTFIT_OLD`). `sit` ze stoje čelem se nejdřív otočí do profilu (`RM_SITTURN_OLD`). Židle pro `sit` stojí celý záběr (`RM_SITCHAIR_OLD`). Kind `walk` s `acts` nedostane výchozí `walk` 80-1700 (`RM_ACROSS_OLD`).
- `plan` hlásí statické záběry: wide/closeup delší než 3 s bez akce postavy, beatu, jedoucí rekvizity nebo pohybu kamery (jen u `"look": "period"`).
- Další akce (28. 11.):
  - `{"do": "stoke", "stove": x, "times": 2}` – z profilu, čelem ke kamnům: dřep a předklon ke kbelíku, briketa v ruce, ruka k dvířkům kamen, oheň vzplane (jen `berlin_kitchen`; stát ~200 px od kamen, kbelík mezi postavou a kamny).
  - `{"do": "mail"}` (volitelně `"box": [sloupec 0-5, řada 0-1]`) – ve 3 krocích: ruka chytí dvířka schránky a stáhne je dolů (dvířka se otevírají na pantu dole, ruka je drží za horní hranu), sáhne dovnitř a vytáhne dopis, rukou s dopisem dvířka zase zvedne a zavře; pak se otočí a čte obálku a dopis drží dál. Bez `box` si vybere první schránku vpravo vedle ramene (spodní řada). Ruka míří přesně na dvířka (inverzní výpočet `arm_target_front`).
  - `{"do": "pour", "cup": x}` – stojí u stolu z profilu, nalije kávu z konvice (proud dopadne do hrnku, když stojí ~120 px před hrnkem).
  - Kabát při věšení putuje s rukou až na háček.
  - Ikona `stasi_file` s `"open": true, "flip": 2.0` = stránky se samy obracejí (každé 2 s).
  - Věci v ruce (briketa, konvice) se kreslí přesně v bližší ruce postavy z profilu (`hand_world`).
- Doladění akcí (28. 11.): postava se dívá na to, co dělá (hlava se skloní ke kbelíku, k hrnku, k dopisu, ke knoflíkům kabátu; zvedne se k háčku věšáku; při sedání krátký pohled na židli). Lem kabátu / sukně při chůzi z profilu zaostává a houpe se s krokem. Na drženém kabátu jsou vidět obě ruce. V dřepu zadní díl sukně tolik neodstává.
- Tempo akcí (28. 11.): akce mají přirozené tempo (sednutí ~1,5 s, vstání ~1,3 s, svléknutí a pověšení kabátu ~5 s, jedna briketa ~3,3 s, dopis ~4 s, nalití kávy ~4,5 s), mezi dvěma akcemi je 0,45 s na usazení, chůze v interiéru ~1,1 m/s. Jednotlivou akci lze zrychlit / zpomalit klíčem `"tempo"` (např. 0.8 / 1.2). Při plánování záběru počítej s délkou akcí: záběr s příchodem, kabátem a sednutím potřebuje ~11 s.
- Otáčení (28. 11.): dospělí se otáčejí ~0,6 s přes 3/4 pohled (`turn_frame`): zepředu nejdřív natočí obličej, pak přejdou do profilu, při půlobratu (zepředu ↔ zezadu) projdou profilem; kresba se v okamžiku výměny zúží jen málo. Platí pro změnu `view` / `face` v beatech i pro akce: před chůzí se postava nejdřív otočí směrem chůze (0,45 s na místě), po dojití se otočí zpět do místnosti (pokud další akce nechce profil: sednout, kamna, nalít), u schránky se plynule otočí zády a zpět.
- Oprava: chyběl `c.restore()` po otáčení (posouval další snímky při renderu).
- Otáčení v2 (28. 11.): otočení je úhel 0° (zepředu) → 90° (profil) → 180° (zezadu). Šířka těla se mění plynule jako u skutečného těla (hloubka těla = 0,54 šířky), hlava se natáčí do 3/4 napřed, kresby se střídají krátkým prolnutím kolem 60° a 120° (bez průsvitnosti: odcházející kresba zůstává plná, nová přijde přes ni). Během otočení postava udělá malý přešlap.
- Hlava při otáčení (28. 11.): hlava se otáčí s tělem, ale nezužuje se (je kulatá); při prolnutí kreseb je vždy vidět jen JEDNA hlava (druhá kresba je oříznutá pod bradou), takže otočka obstojí i zpomaleně. Po dojití a po otočení hlava lehce dokývne (follow-through).
- Zpomalený záběr: `"slowmo": 0.25` u záběru = pohyb postav běží čtvrtinovou rychlostí (VO a zvuk normálně).
- Plynulost pohybů (28. 11., kontrola skoků snímek po snímku):
  - Otočka hlavy přes 3/4: obličej se natočí až na 1,3 (blíž profilu), v okamžiku výměny kresby postava mrkne a hlava se lehce zúží (jako při skutečném natočení).
  - Chůze: krok se na prvním metru otevírá a na posledním zavírá (žádné skočení do / z kroku), stejně tak náklon těla.
  - Otočka před chůzí začíná z pohledu, ve kterém postava opravdu je (po přikládání nebo nalévání z profilu; když už jde stejným směrem, neotáčí se; opačným směrem se otočí přes čelní pohled).
  - Svlékání kabátu: kabát se rozplyne přes tělo, balík kabátu v rukou postupně vyroste, při zvednutí na věšák se balík přelije do visícího kabátu, volná ruka klesá plynule.
  - Schránka: druhá ruka jde k dopisu plynule.
  - Dosednutí: přistání sedí na pozici sedící kresby z obou stran (vlevo i vpravo) a posledních 7 % se prolne do sedící kresby.
- Kontrola skoků: `python3 ~/scripts/pops.py work/segs720/NNNN.mp4` vypíše snímky, kde se náhle změní hodně pixelů (mrknutí jsou v pořádku).
- Svlékání kabátu v2 (28. 11.): ruce od límce stáhnou kabát dopředu (kabát sjede z ramen s měkkým okrajem), balík kabátu se zformuje přímo ve skutečných rukou (límec v rukou, opravdové prsty místo koleček), hlava se k věšáku natáčí plynule, kabát letí na věšák z místa, kde ho ruce držely.
- Kbelík s uhlím v ruce (28. 11.): `"holding": "coal_bucket"` (nebo `hold` v akcích) u dospělé postavy = kbelík visí z bližší ruky (paže dolů), při chůzi se houpe s krokem; u stojící postavy se lehce pohupuje. `coal_bucket(..., shadow=False)` = bez stínu.
- Popisky v closeupu: `x` se počítá před posunem kamery closeupu; když mají jít vedle obličeje, dej postavu `"side": "left"` a popisky bez `x` (jdou na volnou stranu).
- Ženy v sukni (28. 11., od uživatele: „sedí na kabátě / zástěře“): žena v sukni (i pod kabátem) má silonové punčochy v tělové barvě (užší nohy, tmavé lodičky), ne tmavé kalhoty. Tmavé punčocháče jen na přání `"tights": "dark"`.
- Čtení z profilu: postava s `holding` dopisem / lístkem / spisem z profilu drží papír v bližší ruce před hrudí (paže `read`) a dívá se na něj (dřív papír visel ve vzduchu u hrudi a ruce ležely na stehnech).
- Doladění 28. 11. (při renderu dílu 2): když postava dojde k židli zády k ní (`sit` s `face` proti směru chůze), nejdřív se na místě otočí přes čelní pohled (0,7 s) a pak si sedne. Ruka v klidu se nezačne pohybovat uprostřed akce ani hned po ní (žádné „cuknutí“ ruky po svléknutí kabátu, přiložení, nalití). Dosednutí se do sedící kresby prolíná posledních 14 %.
- 28. 11. (výtky k dílu 2): přesýpací hodiny – písek zůstává uvnitř skla (oříznutý tvarem skla), sype se jednou a pomalu, dole roste kopeček (dřív se dole plnil čtverec přes stěny skla a smyčka se po 6 s skokem vracela). Dosednutí: cílová sedící kresba se kreslí přesně na místě skutečného sedu, stín pod boky se při sedání postupně objeví, u dospělých na dřevěných židlích nejsou čáry „prohnutého polštáře“.
- VO bez pauz (TTS slévá krátké věty): před `align` se do voice.wav vloží ticho mezi věty (min. 0,38 s uvnitř odstavce, 0,65 s na konci odstavce, řez v nejtišším místě); originál zůstane jako voice_orig.wav.
- 28. 11. (výtky v3): sukně při sedání a v dřepu sleduje stehna (přehodí se přes nejpřednější koleno už v první polovině sedání, počítá s předklonem trupu), takže kolena nečouhají. VO: rychlé věty (> 3,4 slova/s) se zpomalí rubberbandem (max o 20 %, výška a barva hlasu zůstává), pak se doplní pauzy (0,34 s / 0,6 s na konci odstavce): skript `~/scripts/vo_fix.py R PIN PPAR write` z voice_orig.wav + timing_orig.json.

## Pohyb podle měření (28. 11. večer)
- `engine/motion.py`: konstanty pohybu ze studií chůze a vstávání (chůze 1,32 m/s, ~118 kroků/min; sednutí 1,5 s: předklon → boky dozadu a dolů → narovnání; vstávání 1,7 s: předklon → zvednutí → narovnání; otočka čelem vzad 0,9 s). Chůze se rozjíždí a dobrzďuje přes první/poslední krok (`walk_frac`).
- Konec sednutí dojede přesně do kresby vsedě (kyčel, koleno, chodidlo spočítané, žádné prolínání dvou kreseb). Chodidla vsedě stojí na stejné úrovni jako ve stoje.
- Sukně: z profilu úzká jako pas (schová se pod svetr), vsedě leží na stehnech, přes koleno, lem kousek pod kolenem, záda rovná se zády trupu.
- Ruce: skok pózy mezi dvěma snímky doklouže za ~0,25 s. Pózy u stolu (`cup`, `table`, `hands_folded`, `pat`, `hand_out`) platí jen vsedě. Vstávání z `cup`: nejdřív odloží hrnek na stůl (zůstane tam).
- Kontrola plynulosti: `python3 -m engine.motion <P>` (po renderu náhledu) hlásí POP / HARD STOP / HARD START s časem. Známé a přijaté: výměna kresby hlavy při otočce (1 snímek, s mrknutím).

## Kompozice a nové záběry (28. 11. noc)
- Bez twinningu: druhá ruka v klidu kousek níž a dál, vzdálenější chodidlo vsedě o kus dál. Drobný přenos váhy ve stoji/sedu je náklon z boků (chodidla stojí, neklouzají) a plynule mizí před akcí a naskočí po ní.
- `"kind": "medium"` = postava od pasu (oči v horní třetině), `"side": "left"/"right"`, `"who"`, jako closeup.
- `"kind": "ots"` = přes rameno: `"who"` (tvář) + `"over"` (záda a týl v popředí, ztmavené a rozostřené, na opačném okraji). Strana `side` drž podle osy 180° (kdo je v širokém záběru vlevo, má `side: left`).
- `plan` vypisuje `COMPOSE:` rady: místo před obličejem (lead room), postava uprostřed bez důvodu (třetiny; záměrná symetrie `"symmetric": true`), postavy na jedné čáře (hloubka), osa 180° u closeupů, směr chůze mezi záběry, pestrost velikostí záběrů.

## Hloubka (28. 11. noc)
- `"fg": [...]` v záběru = tmavá měkká vrstva v popředí, posouvá se 1,6× rychleji než místnost (parallaxa): `frame_left/right` (zárubeň), `curtain_left/right`, `chair_back` (`x`), `shelf_left/right`, `banister` (`x`). Nedávat na stejnou stranu jako postavu v popředí u `ots`.
- `closeup`, `medium`, `ots`: rozmazaná místnost se při jízdě kamery hýbe poloviční rychlostí než postava (parallaxa). U širokých záběrů ne – postavy stojí na podlaze kulisy.
- Stojící dospělí mají jemný kontaktní stín pod chodidly.
- Atmosférická perspektiva (vzdálené světlejší a chladnější) se kreslí přímo v kulisách – u nových kulis (ulice 1992) povinně.

## Světlo a barva (28. 11. noc)
- Barevný scénář: `"grade_sections": [[index_záběru, "hope"|"washed"|"cold"|"rain"|"archive"|"past"|"faded"], ...]` – hope = teplá naděje, washed = vyšisované léto, cold = vesnice, rain = déšť 1992, archive = tvrdá bílá čítárna.
- Světelný lem kolem dospělých postav (odlišení od zdi) je zapnutý; vypnout `"rim": false`, barva `"rim_color": "#FFE6BE"` (v záběru nebo v celém story).
- Široké záběry tmavnou směrem od hlavní postavy (`"focus": "<id>"` vybere jinou; `"focus_spot": false` vypne).

## Střih a kamera (28. 11. noc)
- `"cam": {"move": "push_soft"}` = pomalé najetí k tváři (1,0 → 1,12) na emoční větu.
- Střih v pohybu: v navazujícím záběru `{"do": "sit", "from": 0.5}` (nebo `stand`) = záběr začne s pohybem už z poloviny hotovým. Předchozí záběr skonči uprostřed téhož pohybu.
- Obrazový rým (match cut): dva záběry se stejnou kompozicí a stejným předmětem na stejném místě (fólie, šála) – řeší se v story.json, hard cut.
- J-cut: zvuk další scény dej jako `sfx` na slovo pár vteřin před koncem předchozího záběru.
- `plan` hlásí záběry delší než 8 s bez vnitřního úderu (kamera, akce, beat, štítek).

## Dodělávky (28. 11. noc, poslední body seznamu)
- `"trans": "slow"` = dlouhá prolínačka (36 snímků) pro skok v čase; `"fade"` = krátká (14).
- `"kind": "pov"` = co postava vidí: bez postavy diváka, `"look": [x, y]` (kam kouká), `"zoom"` (výchozí 1,25), kamera jemně „dýchá“, silnější vinětace. Dávat hned po záběru, kde se postava podívá.
- `berlin_kitchen` `"variant": "wall2"` = protější stěna kuchyně (kredenc s talíři, věšák s Anniným kabátem, zrcátko, hodiny, fotka bez obličeje) pro záběry z druhé strany.
- Okna do dvora (kuchyň, schodiště, čítárna) mají atmosférickou perspektivu: vzdálené domy světlejší a chladnější.
- Otočka: v okamžiku výměny kresby se obě hlavy na pár snímků prolnou (s mrknutím) – hlava už neskočí.
- `plan` `COMPOSE:` navíc: hlava na hraně okna / na liště, lampa „roste z hlavy“, střih přesně v bocích nebo kolenou (closeup/medium/ots), skok pohledu přes celý obraz po střihu.

## Světlo podle pravidel (28. 11. noc, viz claude/SVETLO-PRAVIDLA.md v projektu)
- Hlavní světlo a lem postavy mají barvu skutečného zdroje (žárovka = teplá, okno = studené); světelný lem je teď podle zdroje.
- Kontinuita: closeup / medium / ots najde, kde postava sedí v celku téže kulisy, a vezme světlo odtamtud (strana i barva). Ručně: `"scene_x": 1240`.
- `"key": "high" | "mid" | "low"` na záběru nebo `"key_sections": [[index, "high"], ...]` v story: high = měkké a světlé (naděje), low = tmavé rohy, silnější vinětace a lem (strach, samota).
- Stíny na postavách jsou chladnější (ne šedohnědé), stojící postavy vrhají na podlahu dlouhý měkký stín na stranu od světla. Při chůzi kolem lampy se světlo na postavě mění (počítá se z polohy).

## Překvapení (28. 11. noc)
- `"film": "orwo"` na záběru (nebo `"film_sections": [[index, "orwo"], [index, null]]` v story) = vzpomínka na východoněmeckém amatérském filmu ORWO: zrno měnící se každý snímek, jemné blikání expozice, „plavání“ obrazu v okénku projektoru, nižší kontrast, zemitý teplozelený nádech, tmavší okraje, občas prach a škrábanec. `"film_strength": 0.6` zjemní. Pro díl 2: celá vzpomínka 1985–1991 v ORWO, rok 1992 čistý.
- Přeostření v záběru přes rameno: `"rack": [{"at": "slovo", "to": "over"}, {"at": "slovo", "to": "who"}]` – ostrost (a jas) se plynule přelije z tváře na rameno v popředí a zpět (`"dur"` délka, výchozí 0,7 s).

## Herectví a počasí (28. 11. pozdě v noci)
- Emoce řídí tempo těla (`motion.EMO_TEMPO`): smutná / unavená postava chodí a sedá pomaleji (×0,72–0,78), nervózní rychleji (×1,18). Bere se z `emotion` postavy.
- Mrkání s důvodem: mrknutí při každé změně emoce nebo pózy (změna myšlenky) a při uhnutí pohledem a návratu.
- `"cold": true` na záběru (nebo u postavy) = viditelný dech v zimě, obláček při každém výdechu.
- Déšť venku má tři vrstvy: jemný vzdálený za postavami, běžný a pár velkých rychlých kapek úplně vpředu.
- ORWO vzhled zjemněn (méně tmavý a zelený).

## Herectví 2 (28. 11. před půlnocí)
- Sednutí končí malým přestřelením a ustálením trupu; vstávání začíná malým záklonem (anticipace).
- Oči: uhnutí pohledem je skok na 2 snímky, výdrž a skok zpět (ne plynulé kývání). Vlasy jsou na pružině: při rozejití se zpozdí, při zastavení přestřelí.
- `"auto_steps": "step_wood"` v story (nebo `"steps"` v záběru) = zvuk kroku přesně na každý došlap při chůzi z `acts`. Název zvuku musí být v knihovně.
- `"paper": true` v story = jemná „papírová“ textura, která se překresluje každý třetí snímek (ruční dojem). Neplatí pro záběry s `film: orwo`.
- `stills --silhouette` = contact sheet s postavami jako černé siluety (test čitelnosti póz) → `work/silhouette_*.jpg`.
- Stoj: v klidu má dospělá postava jedno chodidlo kousek vpředu (váha na jedné noze); plynule mizí před akcí. Prsty svírají hrnek (`cup`/`sip`), dlaň na stole je plochá. Lem sukně / kabátu je na stejné pružině jako vlasy.
- Pusa podle hlásek (dospělí, když mluví): kulatá na o / u / w, zavřená na m / b / p, užší na f / v / s / t / d; bere se z časů slov. Rameno vede gesto (malý zdvih ramene na začátku změny pózy). Věc v ruce (`hand_item`) se houpe na pružině těla.
- Kontrapost (zepředu, ve stoje): váha na jedné noze – boky se posunou nad stojnou nohu (její kyčel výš), volná noha povolí v koleni a chodidlo jde kousek ven, ramena se nakloní proti bokům, hlava se srovná. Zhruba každých 8 s postava plynule přenese váhu na druhou nohu. Chodidla zůstávají na místě. Vypnuto u postav s beaty měnícími `view`/`face` a kolem akcí.

## Herecká vrstva (29. 11., `engine/acting.py`) – postava myslí, poslouchá a má status
Platí automaticky pro `"rig": "adult"`. Vypnutí u postavy: `"acting": false`. Nic z toho nemění staré story.
- **Akce těla z receptů (10. 12., audit 4a):** `build` dá v receptech `works` / `deal` / `close` každému slovu-cue vedle otočení hlavy i pózu z `kit.POSES` (`"flinch"` = beat `"flinch": true`). Klíč řádku `poses=think,explain,...` v pořadí cue (krátký seznam se opakuje); u `deal` se cue střídají a, b, a … a `b:reach_l` / `a:reach_r` určí postavu. Výchozí: works think, explain (postava čelem doleva lean_l, explain); deal a reach_r, think, explain / b reach_l, lean_l, explain; close think, explain (side=right: lean_l, idle). Důvod: think / lean dávají ruku na arms[1], u postavy čelem doleva je za tělem. `RM_RECIPEACT_OLD=1` = jen hlava (build bajtově stejný jako f89e602).
- **Předání v `deal` (10. 12.):** s `hand=<ikona>` dá build záběru `"interact": [{"type": "give", ...}]` na cue `give=N` (výchozí 1. cue, `give=0` = a si to nechá); a drží věc v nastavené ruce (`present`), na cue natáhne ruku, věc přejde do ruky b a b ji drží dál; další záběr na téže kulise ji přenese u b (`_carry`). U rm-char postav se věc kreslí v jejich skutečně nakreslené ruce (`charfmt.HANDS`), otočení k druhému jde v jednom beatu s natažením. `RM_GIVECHAR_OLD=1` = starý give (body starého rigu), `RM_DEALGIVE_OLD=1` = recept bez předání.
- **Ruce u obličeje na rm-char (10. 12.):** `head` (stressed, facepalm), `cheek` (head_in_hands), `cheek_lean` (lean, lean_l) míří zápěstím na spánek / tvář podle úhlu hlavy, loket visí před tělem a paže je kreslená zkrácená k divákovi (`charfmt.FACE_AT`); přechod k nim a od nich vede klouby rovně (otáčení kostí dělalo skok 2,2 %). Dřív pravé délky paží hodily ruce nad hlavu. `RM_FACEPOSE_OLD=1` = postaru.
- **Plynulé přechody rukou (10. 12., jumps):** ohyb zápěstí a obrys ruky se při změně tvaru ruky prolínají (dřív skok v k = 0,5, v closeupu 3,2 %; `RM_WRISTBLEND_OLD=1`); pohyb do nošené pózy (`hold`, `read`, `snack_chest`) míří rovnou na změřené místo (dřív na konci skok 7,4 %; `RM_HOLDBLEND_OLD=1`); klidový „drift“ ruky neběží, dokud paže dobíhá z jiné pózy ani 1,5 s před a 2,3 s po beatu s pózou (dřív skok 9,8 % a 2,8 %; `RM_DRIFTBLEND_OLD=1`).
- **Opravy od Muse, kolo 1/1b/1c (11. 12.):** blend paže bez přestřelu, `ease()` místo `back()` (`RM_ARMEASE_OLD=1`); pózový blend běží od posledního beatu s `pose`, ne od posledního beatu jakéhokoli druhu, a trvá aspoň dráhu ruky / `POSE_TRAVEL_PX_S` = 500 design px/s (`shots.py`, `RM_POSETRACK_OLD=1`; zdvih přes celé tělo teď ~0,6 s); posun visící ruky podle stoje slábne s blendem (`kit._down_w`, `RM_DOWNW_OLD=1`); u `interact` hug a shoulder přijde pózový beat spolu s otočením (dřív o 0,1 s dřív, `RM_INTERACTBEAT_OLD=1`); jídlo v ruce (`SNACKS`) zůstává při vstávání v ruce, kterou mělo na začátku vstávání, do dalšího beatu s `face` (čistá funkce záběru, ne paměť minulého snímku), při vstávání je ruka dole a po něm se za 0,5 s zvedne (`RM_SNACKHAND_OLD=1`); sedící nohy starého rigu se při otočce prolínají přes |face| 0,35–0,65 (`RM_SITBLEND_OLD=1`); židle postavy, která záběr začíná sedět, stojí celý záběr (`RM_SITCHAIR2_OLD=1`, `RM_SITCHAIR_OLD=1` dál vrací celou opravu z 9. 12.). Ověřeno na repro scénách (hands 2→0, hug 4→0, shoulder 3→0 skoků, rohlík 105 px pryč, židle na snímcích stojí) a oficiálním selftestu 29/0. Zbývá: otočka beatem vsedě a pak vstávání s jídlem (charfmt) má dál skok ruky (bylo 3, je 4); walk-pop (nález 2) neřešen.
- **Myšlenka před změnou emoce:** půl vteřiny před beatem s `emotion` oči uhnou, postava mrkne a nadechne se (ramena); po změně vydechne.
- **Tvář po fázích:** obočí vede, víčka jdou o ~2 snímky později, pusa o ~4. Obočí a víčka jsou jedna maska (obočí nahoru = oči víc otevřené, zamračení = přivřené). Víčko je plynulé (`kit._eye_adult`), ne tři kresby.
- **Nesouměrnost:** jedno obočí výš, jeden koutek výš (`acting.ASYM`, nejvíc smug / thinking / greedy).
- **Druhy mrknutí** podle emoce (`acting.BLINK`): nervózní rychle a často, unavený pomalu a napůl, relieved dlouze. Zavírá se rychleji, než otevírá.
- **Směr pohledu** podle emoce (`acting.GAZE`): sad dolů, embarrassed dolů a stranou, thinking nahoru stranou, confident / angry na druhého.
  Ručně beatem `"gaze": "down" | "away" | "up" | "at"` (oči skočí první, hlava jde za nimi; `null` zruší).
- **Posluchač reaguje:** kdo nemluví, dívá se na mluvčího, na konci fráze lehce kývne; na změnu emoce druhého zareaguje o 0,35 s později (obočí, mrknutí, pohled).
- **Oči vedou čin:** pohled na věc před pózou `cup` / `table` / `pat` / `hand_out` / `hold`, pohled ve směru chůze před prvním krokem.
- **Podtext – maska:** `"mask": "happy"` u postavy (nebo v beatu, `null` zruší) = tuhle emoci ukazuje, dokud se na ni někdo dívá; půl vteřiny po odvrácení druhého spadne na skutečnou `emotion`. Ručně `"watched": true/false`.
- **Status:** `"status": "high" | "low"` (postava nebo beat). High: málo drobného pohybu, hlava výš, drží pohled, pomalejší změny. Low: víc pohybu, hlava a ramena schoulené, co ~3 s uhne očima dolů a stranou.
- **Tempo změn (textura):** samo podle emoce (`acting.TEMPO`: shocked ×0,45 … tired ×1,8), nebo v beatu `"tempo": "snap" | "quick" | "slow"`.
- **Klid jako volba:** `"still": true` (postava nebo beat; `false` zruší) = zůstane jen dech, žádné uhýbání očí, mrkání řídké.
- **Náklon a ucuknutí:** beat `"lean": -6` (stupně, + dopředu, − dozadu; z profilu) = odtažení / naklonění k druhému. Beat `"flinch": true` = ucuknutí (ramena nahoru, trup dozadu, oči se rozšíří), hodí se s `"pose": "lap"`.
- **Linie akce (profil):** horní polovina těla se ohýbá v pase (`acting.STAND_CURVE`): smutek a únava hrbí, sebevědomí prohýbá dozadu. Vsedě podle nálady (`acting.SIT_MOOD`): unavený svezlý dozadu, nervózní na kraji židle, smug rozvalený s nohou vpředu.
- **Ruce hrají:** svěšené ruce jsou u sad / tired ochablé (`limp`), u angry v pěst. Nové pózy: `lap` (ruce spojené v klíně, vsedě z profilu), `wring` (žmoulání rukou ve stoje). Ruka se ohýbá v zápěstí (`kit.WRIST`), papír drží špetkou (`pinch`).
- **Dráha ruky je oblouk** (ven od těla a nahoru), ramena těsně před gestem klesnou (anticipace), svěšené paže se při rozejití zpozdí a při zastavení přestřelí.
- **Chůze patří postavě:** v castu `"gait": "old" | "heavy" | "light"` nebo `{"stride": .8, "bob": .7, "swing": .6, "lean": 3, "speed": .8}`; emoce ji mění samy (`acting.EMO_GAIT`). Kroky se nekloužou (fáze z ujeté dráhy).
- **Váha věcí:** `"holding": "suitcase" | "coal_bucket"` visí v bližší ruce (funguje i s `acts`), ruka s nákladem se nehoupe, krok je kratší a pomalejší; `"carry": 0..1` nastaví váhu ručně. Nové rekvizity: `suitcase`, `moving_box`.
- **Dech po námaze:** po schodech nebo s těžkým nákladem je dech rychlejší a hlubší a ~6 s se uklidňuje; ručně `"breath": "hard"`.
- Po zastavení se trup zhoupne přes bod zastavení a vrátí; těsně před prvním krokem kolena povolí.
- Dospělý rig už nemá kreslené zmáčknutí těla na beatu (dřív celé tělo kleslo o ~25 px ve 3 snímcích).
- `"twos": true` (story nebo záběr) = postavy se hýbou ve 12 pózách za vteřinu pod plynulou kamerou (ruční dojem; jen na zkoušku).
- Zepředu ve stoje už nejsou ruce zrcadlové; při váze na jedné noze sedí ruka na straně stojné nohy u boku.
- **Pozor při ladění enginu:** `render` si pamatuje hotové záběry podle story, ne podle kódu. Po změně enginu smaž `work/segs`.

## Dodělávky herecké vrstvy (29. 11. v noci)
- **Rozejití:** trup se nakloní DO prvního kroku (váha jde dopředu těsně před krokem). Dřív zůstal rovně, zatímco noha už vykročila – vypadalo to jako záklon. Chůze ani stoj se už nikdy neprohýbají dozadu (záporné náklony u smug / confident zrušeny).
- **Sed zepředu:** ruce dospělé postavy leží na stehnech (`knee_f`), dřív visely až k holením.
- **Ruce stolu nesou váhu:** u póz `table` / `cup` / `hands_folded` / `pat` / `hand_out` vsedě jde trup o kousek dopředu a ramena nahoru; při změně pózy se to plynule přelije.
- **Další tvary ruky:** `tense` (nervózní, napůl sevřená), `spread` (šok, roztažené prsty), `cradle` (věc v dlani; používá ji `hold`). Svěšené ruce: nervous / worried / embarrassed = `tense`, shocked = `spread`.
- **Záběr začíná uprostřed změny:** u postavy `"from": {"emotion": "happy", "pose": "table"}` (volitelně `"ago": 0.12`) = záběr se otevře ve chvíli, kdy z toho stavu právě přechází do své `emotion` / `pose`.
- **Zepředu:** smutek postavu o kousek zkrátí a svěsí hlavu, sebevědomí ji zvedne (linie akce bez profilu).
- Otočka: hlava jde první (3/4 natočení kresby zepředu předbíhá tělo), pak výměna kresby s prolnutím – samostatná mezikresba 3/4 proto není potřeba.

## Díl 2, doplnění 29. 11. (`engine/curtain_berlin2.py`)
- Kulisy: `berlin_front92` (ulice před činžákem 1992, venku, s `weather: rain`; dvoukřídlé dveře x 1080, roh domu x 1640 = „za roh“), `school_office` (ředitelna, bezobličejový portrét, telefon; `variant: "corridor"` + `figures: 0–2` = šedé siluety za matným sklem), `village_room` (vesnický pokoj, kachlová kamna plápolají, `foil: true` = fólie na parapetu s odleskem).
- `berlin_stairwell` + `scarf_door: true` = šedá šála na klice pravých dveří.
- Ikony: `silver_foil` (`flat` true/false, putující teplý odlesk), `knit_scarf`, `sealed_twice` (obálka přelepená podruhé).
- Krause 1992: `outfit: coat`, `belt: false`, šedá #6E7074 + `scarf: "#8E9090"`.

## Retence a střih, 29. 11. (`engine/retention.py`, výzkum `claude/PRAVIDLA-ANIMACE-REZIE-RETENCE.md`)
- `plan` vypisuje řádky `EDIT:` (jen doporučení):
  - rychlost úvodu (0–30 s, záběry 3–5 s);
  - ústřední obraz do 15 s, uprostřed a v pointě;
  - velký reset aspoň každé ~2,5 min;
  - closeup nad 6,5 s, záběr bez pohybu nad 12 s;
  - stejný pohyb kamery a stejný closeup dvakrát po sobě;
  - zrcadlový konec ve stejné kulise jako začátek.
- Story pole:
  - `"central": ["silver_foil", "foil"]` = názvy ikon, rekvizit a voleb kulisy ústředního obrazu;
  - u záběru `"hold": true` = záměrné zdržení.
- Mrkání podle pohlaví: ženy (sukně, řasy, šaty) ~19 za minutu, muži ~11 za minutu. Přepsat jde přes cast `"blink_rate": N`.
- 29. 11. (výtka „prázdný záběr na rodný dům“): `berlin_front92` + `"dog": s` = toulavý pes (~0,55 m) proběhne klusem po chodníku zprava doleva `s` sekund po začátku záběru (`"dog_dur"` = délka průběhu, výchozí 5 s). Set funkce teď dostávají `shot_t0` (začátek záběru). Pravidlo: záběr kulisy bez postavy musí mít něco živého (zvíře, chodec, pohyb světla).
- 29. 11. (výtky k náhledu dílu 2):
  - Vlasy z profilu mají stejnou výšku temene jako zepředu. Adult `waves`, `crew`, `side_part` a `low_bun` mají vlastní profilový tvar; `waves` drží objem vzadu.
  - Akce `{"do": "walk", "fill": true}` (jen poslední akce postavy) natáhne chůzi tak, aby skončila ~0,6 s před střihem, nejvýš 1,6× pomaleji. Pravidlo: když VO dává čas, chůze nekončí v půlce záběru.
- 29. 11. (výtky k dílu 2):
  - Automatické kroky (`auto_steps`) zní jen uvnitř svého záběru (do 0,25 s před střihem) a jen když je chodec v obraze.
  - Krabice v ruce: `holding_opts: {"s": .5}` (výchozí je malá).
  - Pravidlo: vedlejší postava stejného pohlaví a věku jako hrdinka musí mít jiné vlasy (barvu i účes) a jiný kabát, aby se nepletly.
- 29. 11. (výtky k dílu 2, druhé kolo):
  - Krabice (`moving_box`, `box`, `crate`) se nese oběma rukama před hrudí: ruce v póze `hold`, dno krabice v úrovni rukou, z profilu přední ruka na rohu krabice. Velikost přes `holding_opts.s` (0,8 = skutečných ~0,5 m).
  - Kroky: nahrávky chůze (`step_wood` = 20 s záznam) se rozřežou na jednotlivé došlapy (`audio._single_steps`). Každý došlap hraje jeden krok, ne celou nahrávku (zněla jako víc lidí a přetékala do dalších záběrů). Venku v dešti kroky vypnuté (`"steps": null`).
- 29. 11. (výtky k dílu 2, třetí kolo):
  - Info kulisy může vracet `front(c, t)`: díl kulisy kreslený PŘED postavami (i v perspektivních kulisách). `berlin_stairwell` `hall`: zábradlí je před postavou na schodech a dole otevřené.
  - Podesta `berlin_stairwell`: mezi byty je zeď (žádné zahrazené schody), nad olejovým soklem šablonový vlys, jeden zvonek u dveří (bez spínačů světla).
  - Polička s rádiem v `berlin_kitchen` je ve výšce ~1,8 m.
  - `school_office` `corridor`: nástěnka (Wandzeitung) s malou hvězdičkou a dvěma skutečnými hesly (DE + řádek EN).
  - `village_room`: polička s knihami, kopretiny v květináči na stole, karafiáty v truhlíku.
  - Obrys dospělých postav má na obrazovce vždy ~3,4 px (stejně v celku i v detailu).
  - Druhá postava kvůli hloubce stojí NA podlaze (`y` > 1050, např. 1075), nikdy výš než podlaha (vznáší se).
  - `title` + `"lines": [...]`, `"foot"`, `"line_gap"`, `"hold"` = závěrečná karta s fakty, řádky se objevují postupně.

## Skirt and coat in profile (29. 11. 2026, patch on v4)
- Walking: the hem no longer trails like a flag while the front leg pierces its side. It spans the legs: the front hem sits just past the leading knee, the back hem covers the trailing leg (`views._LEGSK`, legs converted to skirt space). A coat caps the spread at +70 and opens at the split.
- Seated: the draped skirt hugs the knee (+30 instead of +44 past it).
- Bending forward (sitting down, standing up): the back hem stays on the legs; no wedge behind the hips.
- `RM_SKIRT_OLD=1` = the old shapes (A/B test).

## Motion fixes (29. 11. 2026, patch on v4) - found with `python3 -m engine.posecheck`
- **Breathing phase (the "trembling" of episode 2):** the phase was `t * 2pi / 4.2 * brate`. Whenever `brate` changed (an emotion change, or the breath calming after stairs / a load), the phase raced at up to ~7 Hz because t is large (e.g. 110 s): head and shoulders shook for a few seconds. `Actor._breath_phase` now uses a constant rate per figure plus the exact integral of the out-of-breath extra. Shoulders, breath and cold puffs share it. `RM_BREATH_OLD=1` = old.
- **Stairs:** the body rises along a continuous ramp while walking (it jumped a whole step in one frame); it blends from / to the step it stands on over 0.45 s at the start and end of the walk. `RM_STAIRS_OLD=1` = old.
- **After a walk:** the idle bob and head tilt fade in over 0.45 s (they switched on in one frame). `RM_SETTLE_OLD=1` = old.
- Still open: small shoulder / head snaps (~1.5 px) around 1.37 s into some shots; a turn from profile to front after a walk changes the head height ~15 px over 3 frames; the suitcase is not in the hand in the front view.
- **Dlaně (29. 11., rm8):** dospělá loutka kreslí ruku `_hand_adult` (kit.py): zápěstí, zúžená dlaň a dvoučlánkové prsty. Uvolněná ruka je mírně ohnutá, ukazováček trochu odstává, prostředníček, prsteníček a malíček drží u sebe. Při přechodu mezi tvary se zavírá od malíčku a otevírá od ukazováčku, zápěstí se uprostřed pohybu zalomí (táhne, prsty se zpožďují). Gesto při mluvení, které běží v okamžiku nové pózy, ruka plynule dojede, místo aby spadla za 1 snímek. Návrat ke starým rukám: `RM_HANDS_OLD=1`. Mitten a dětské loutky beze změny.

## Sídliště a obchod (29. 11. 2026, podle referencí z Flow) - `engine/curtain_estate.py`
- `estate_street`: `view: "persp"` (výchozí) = ulice sídliště v perspektivě (paneláky 5 a 8 pater s lodžiemi a vchody, druhá řada domů v mezerách, tráva s vyšlapanými místy, mladé holé stromy, lampy, auta podélně vpravo; postavám dávat jen `y`, bez `s`), `view: "near"` = přízemí paneláku zboku, podlaha 1050, 320 px/m (spáry panelů, zelenkavé a béžové panely, sokl s větracími mřížkami, vchod se stříškou `entrance: x` (1180, `null` = bez vchodu), prosklené dveře se schránkami uvnitř, kolo-stojan, betonový koš; večer svítí lampička pod stříškou), `view: "block"` = celý panelák přes silnici v malém měřítku, `info.scale` = `s` pro člověka na chodníku.
- `state_shop`: `view: "inside"` (výchozí) = potraviny zboku: dřevěné regály (`stock: "sparse" | "empty" | "full"`), pult se zakreslí PŘED postavy (`front`): prodavačka stojí za pultem x 1200–1800, zákazníci vlevo x < 900; váha, pokladna, sáčky, `crate: "bananas" | "oranges"` = bedna na pultu (teplý akcent). `view: "outside"` = obchod v přízemí starého domu: prázdná cedule, výloha (`window: "cans" | "empty" | "bananas"`), dveře x 1340–1640, večer svítí výloha; `queue: n` = fronta n živých dospělých postav (dýchají, občas se ohlédnou, čelem ke dveřím, různé rozestupy, výšky a hloubka).
- Prodavačka = `outfit: "coat"`, `color: "#E4E2DA"`, `belt: false` (bílý plášť). Babička = `coat` + `hat: "headscarf"`.
- Rekvizity: `banana_crate`, `orange_crate` (na zem), `net_bag` (síťovka; `"holding": "net_bag"` visí z ruky jako kufr - nově funguje každá věc z `CARRY`), `shop_scale`, `cash_register`.
- **Rodinné auto (29. 11., `engine/curtain_car.py`, po v5):** prop `small_car` = vlastní malé dvoudveřové dvoutaktní auto doby (žádný skutečný model, bez znaku a SPZ), skutečná velikost 3,5 m, stejné `s` jako postava. `driver` / `passengers` (id z castu, hlavy a ramena v oknech, ruka na volantu), `drive` / `face` jako tramvaj, `engine` (třes volnoběhu + modrý obláček dvoutaktu), `rack` (kufry na střeše), `cover` (plachta), `hood` (otevřená kapota), `view: "rear"` (zezadu, do perspektivní ulice). Kulisa `car_inside` = pohled řidiče: čelní sklo, ulice sídliště ubíhá proti autu, tenký volant se dvěma rukama v rukávech (`coat`), budík s ručičkou podle `speed` (km/h, 0 = stojí). Od 10. 12. `passengers` (spolujezdec vpravo z profilu, zadní dva v zrcátku; `RM_CARPASS_OLD=1`), viz references/vehicles.md.
- **Kulisy k autu a paneláku (29. 11. večer, `curtain_car.py`):** `garage_row` (řada cihlových garáží; `open: 0-2` otevřená garáž s ponkem, nářadím, lampou, pneumatikami a kanystrem, křídla vrat jsou vrstva `front`; auto dovnitř jako `small_car` `view: "rear"`, `y` ~1000, `s` ~.72), `petrol_station` (kiosek se stříškou, jeden stojan `pump_col` = teplý akcent, sloup s dráty, pole a kopce; auto k x ~1100), `car_office` (úřad pro objednávky aut: okna, kartotéky, věšák, hodiny, stůl jako `front`; úředník sedí za stolem `sit: true` x 1300–1600, návštěvník stojí x 500–1000; razítko, poduška, formuláře, červené desky = akcent), `panel_kitchen` (kuchyň v paneláku: kuchyňská linka, sporák s konvičkou, lednička, okno na protější panelák, radiátor, stolek, `sit: true` u x 1250 / 1600). Rekvizity `petrol_pump`, `oil_can` (`tilt` 0–1 = lije).
- **Další sídliště (29. 11. noc, `curtain_car.py`):** `bus_stop` (betonová zastávka s lavičkou `sit: true` x 560–1000 bez kreslené židle, lampa, sloupek s prázdnou cedulí, silnice, paneláky a holé stromy), `panel_stairwell` (podesta: dveře bytu se zvonkem a rohožkou, dveře výtahu s drátěným sklem a tlačítkem `called: true` = rozsvícené, zelený olejový sokl, okno na mezipodestě, schody nahoru vpravo se zábradlím před postavami; chůze do schodů přes `stairs`), `estate_court` (dvůr mezi paneláky: balkony s prádlem, klepadlo `carpet: true` s kobercem, pískoviště s kyblíčkem, lavička `sit: true` x 1500–1760, stromky u kůlů).
- **Barvy sídliště (29. 11. noc, pravidlo 48):** každý panelák má jednu vybledlou barvu (`curtain_estate.ACC`: okr, cihlová, modrá, zelená, žlutá, fialová) na schodišťové věži, parapetech lodžií a stříšce vchodu; `weather()` přidá vybledlé skvrny, stékající šmouhy, špínu dole a oprýskaná místa. Ve dne modřejší nebe s mraky a zelenější tráva, teplejší ambient. Story `"period_sat": .8` = dobový filtr méně ubírá sytost (staré díly .66). `RM_ESTATE_GREY=1` = původní šedá verze.

## Ramena a somatotypy (29. 11. 2026, rm9)
Problém: zepředu ramena hranatá jako ramínko na kabát, paže jako trubky přilepené na roh trupu. První oprava (svěšený úzký trup, paže uvnitř) byla špatně: postavy vypadaly, že ramena nemají (uživatel).
Anatomie, ze které se vychází:
- Nejširší místo horní poloviny těla je **bideltoidní šířka** = vnější okraj deltových svalů na pažích (muži ~48 cm, ženy ~41 cm). Kostěné ramenní body (**biakromiální šířka**) jsou užší: muži ~40–41 cm, ženy ~35–36 cm. Hrudník je ještě užší.
- Paže tedy visí **vedle** hrudníku a jejich zaoblený vršek (deltoid) dělá vnější linku ramen. Trapéz jde od krku k ramennímu bodu šikmo (~20–25°), nikdy vodorovně.
- Somatotypy (Sheldon, Heath-Carter): ektomorf = úzká ramena i boky, tenké končetiny; mezomorf = široká ramena nad užšími boky (u žen přesýpací hodiny); endomorf = kulatější, pas a boky širší vzhledem k ramenům.
V enginu:
- `kit.BODY_CM` = poloviční šířky v cm (oblečené) pro muže a ženy × ecto / meso / endo: bideltoid, akromion, hrudník, pas, boky, tloušťka paže, krk. `CM` = 3,345 jednotek paže na cm (postava 1,7 m, šířka ×1,24). Story: `"somatotype": "ecto" | "meso" | "endo"` u postavy v castu (výchozí meso).
- `torso_front(build, spec)`: krk → šikmý trapéz → ramenní bod → zaoblení dolů do užšího hrudníku → pas → boky. `shoulder_x` = bideltoid − půl paže, `shoulder_y` = BODY_TOP + 44 (muži) / 46 (ženy), `arm_w` = tloušťka paže podle typu.
- Kořen paže uvnitř trupu se vygumuje (`_deltoid_erase`, kruh ∩ trup) a tenký šev rukávu (`_sleeve_seam`) vede z vnitřní strany paže k ramennímu bodu. Vně trupu zůstává vršek paže = deltoid.
- Sukně a kabát začínají v pase typu (`skirt_top_k`) a lem se řídí boky (`skirt_k`). Klopy a límce se zúží s rameny (`lk_`). Z profilu má endomorf hlubší hrudník a břicho, ektomorf plošší.
- Nepoužívat: kulatou „čepičku“ s obrysem (vycpávky), rozmazané gumování (šmouha), svěšená úzká ramena s pažemi na trupu (bez ramen).
- **Nohy, krk, chodidla (29. 11. pozdě večer):** `BODY_CM` má i stehno, koleno, lýtko, kotník (celé šířky), délku a šířku boty a půl šířky krku. Chodidlo je ~15 % výšky (muži ~26–27 cm, ženy ~23–24), krk muži ~12–13 cm, ženy ~10–11. `leg_path()` kreslí nohu jako zužující se tvar (dřív jedna čára stejné šířky): kalhoty rovně od stehna, punčochy tvarované (stehno, štíhlé koleno, lýtko, štíhlý kotník). `draw_shoe()`: z profilu skutečně dlouhá bota (pata za kotníkem, špička ~3/4 délky vpředu, podrážka, podpatek), zdvižená noha v chůzi se sklopí špičkou dolů; zepředu špička boty. `neck_w()` = krk podle typu. Boty dospělých mají výchozí koženou barvu (uniforma černé, montérky hnědé pracovní, ostatní tmavé), nikdy barvu kalhot; `shoes` v castu ji přepíše.
- `RM_SHOULDER_OLD=1` vrací staré rameno, nohy, boty i krk (a VERSION rm8 kvůli cache).

## May Day float + poles (30. 11. 2026, ep. 3 "The Paper Tractor", patch on v7)
- Prop `paper_parade` (engine/curtain_parade.py): real small tractor (dusty orange-red, open seat, `driver` cast id, exhaust puffs)
  pulling a low flat trailer with a giant glossy cardboard tractor (accent `#D2552E`, seams, tape, painted "1975").
  Origin = road under the trailer middle, 400 units/m (same scale as characters), `"pop": false`, `drive` like the tram.
  `state`: `ok` | `corner` (front-bottom bonnet panel peels open over `peel_dur`, or fixed `peel` 0..1) | `lean` (`lean` deg,
  `lean_dur`, damped wobble, `recover_at` + `recover_dur` back to straight) | `slump` (folds down onto the deck over `slump_dur` 3.5 s,
  one loose panel drifts down). `view`: side (default) / rear / front. `tractor: false` = trailer only. `poles` = lean-to poles.
- Held sticks (shots.py): `"holding": "pole"` (long steadying pole through the raised hand; `holding_opts`: `angle` deg from
  vertical toward the face side, `len` m, `grip` 0..1) and `"holding": "flag_stick"` (little May Day flag, `color`: `red` | `pl`).
  Use `"view": "profile"` + `"pose": "push"` for people steadying the float; the fist is drawn on the pole.
- Set `warsaw_parade` (engine/curtain_warsaw.py): perspective (horizon 520, camera 1.6 m; feet y only). `view`: `persp` (down the
  avenue), `near` (across the avenue; float at y ~ 780-900), `tribune` (reviewing stand, tower behind), `side` (quiet side street);
  `near` + `"street": "side"` = across the side street. o: time, crowd, density, seed, palace, wave, banners, litter, parade, march,
  march_dir, march_banners, march_from, march_lane, march_lane_z, empty_road. No portraits, no star. Avenue = dark asphalt,
  tribune square and side street = granite setts; 1970s `FASHION` colours in crowds, `PREWAR` pastels on the side street.
- Set `factory_hall` (engine/curtain_hall.py): side-on hall at night, floor y 1050 at 200 px/m (characters only x and y). Teal dado,
  black steel windows, fluorescent tubes (`flicker`), pennant garland, two real 1970s slogans (PL + EN line), wall newspaper,
  lathes, workbench, five empty beer bottles, a dusty real tractor (`real_tractor`). The float is built on the trailer:
  `paper_parade` with `"tractor": false`, `"build"` 0..1. Finished float (`build` >= 1, or `decor`): skirt with the Ursus greeting,
  paper carnations, flags, greenery on the tractor grille.
- Characters ride on a prop: `"ride": <prop index>` + `"dx"` (prop units) + optional `"deck"` (-360). Moves with its `drive`.
- Props: `"change_at": "<word>"` = cue for a state change of a prop that is in the shot from the start.
- Child on the shoulders (engine/carry.py): give the child `"on": "<bearer id>"`; bearer in front view. Options `carry_dx`,
  `carry_dy`, `legs_apart`, `socks`, `shoes`.
  Full-body figures (both with `"char"`, 11. 12.): the child sits astride (thighs out over the shoulders, shins down the chest),
  the bearer's fists on the shins (charfmt.CARRY_HANDS), knee spread `legs_apart` (child units, default 0), `carry_seat` (bearer
  local y of the shoulder line, 176), `carry_arms` (the child's arms, default down = on the thighs). 12. 12.: any angle and
  walking - the seat follows the bearer's ears (155 units above the shoulder line), the child turns with the bearer, turned
  away the legs go behind it. `RM_CARRYTURN_OLD=1` = front / standing only. `RM_CHARCARRY_OLD=1` = the old-rig drawing.
  Selftest `char_child_carry`, `char_child_carry_walk`. Tip: trousers of the child in another colour than the bearer's coat.
- Scouts: `outfit: "uniform"` + `age: "child"`, `"shorts": "<colour>"` (leg below = knee sock in `pants`), `skirt` works with
  `uniform`, `neckerchief` also in profile, hat `beret` (front + profile). Hair `wavy` + `"ribbon"` = big hair bow (kokarda).
- Icons: `ice_cream`, `sausage_roll`, `soda_glass`, `cardboard_bit`, `carnations` (held up in the fist: `SNACKS` in shots.py),
  `clipboard`, `paint_can`, `paint_brush`, `saturator` (soda cart, GROUND prop, `view` side | front).
- Faces (1. 12.): `ADULT_FACES` 5th item = extras `cheek`, `lines`, `crow`, `forehead`, `knit`, `blush`, `bags`; emotions
  `laugh`, `shout`, `surprised`, `proud`, `tender`, `hold`, `beam` smile with teeth; mouths `beam`, `shout`, `pressed`.
  Bolder adult brows; flat cap 14 units higher. Adult `dress`: skirt flows from the waist. Dark near sleeves a touch lighter.
- Grade `festive` (grade_sections) for holiday episodes; `SFX_TRIM` puts crowd laughs and distant applause under the voice.

## v8 (1. 12. 2026): baked zip
- v8 = v7 + reachmora-full-engine.patch + reachmora-etapa0.patch (selftest, jumps, ENGINE_HASH) + short-9x16-engine.patch
  (`--res 2160` 4K source for 9:16 Shorts, `HANDHELD2` = knit scarf in both hands, `elbow_world_front`).
- `OW, OH`: 720 / 1440 / 2160 / 1080 (`--res`).
- Audio: `loudness` limits 4x oversampled (true peak) at -1.9 dBFS; `mux` measures the encoded file and re-limits only the audio
  (video copied) until true peak <= -1 dB (`tp_fix`). `RM_LIMIT_OLD=1` = old sample-peak limiter.
- `plan` accepts `trans: "slow"` (render knew it, the lint did not).
- No need to delete work/segs by hand any more: the segment hash contains the engine code hash (`ENGINE_HASH`).
- 2. 12. (user: who is in front of / behind the fence, more small life): `border61` draws the wire as DEPTH LAYERS
  (`info["layers"]` = [(feet y, fn)], sorted with characters in `draw_layer` / persp): posts (wire_z + .9), ground coil
  (+ .6), trestles + top coil (- .5). West people (y > trestle y) stand in front, guards / East family behind. `wire_front: true`
  = whole wire over everyone (medium of an East person), `"soft"` = blurred foreground wire, `flat_wire: true` = old baked wire.
  Near view: family ~1.5 m behind the posts (wire 3.6 -> y ~722-745). Small life (`life: false` to switch off - do it in
  medium / close-up, the anims are not blurred): neighbours in open East windows (they turn, now and then wave), washing on a
  line, pigeons on the concrete posts. Generic: any set may return `layers`; a persp prop may give `depth_y` to sort as if
  standing there (a radio on a seated man's knees: his feet y + 1).
- 2. 12. (ep. 4, user notes on the 720p preview): `wire_front: "hint"` (border61 near) = only the low ground coil, soft, for a
  medium of a guard / East person (the full wire came up to the chest). Close-ups on border61 take `flat_wire: true` (the
  depth layers drew sharp over the blurred facades). Icon shots: `"bg"` colour wash + `"motif"` ("!", "?", "!?", "heart",
  "sun", "note", "drop", "dot" or a list, `motif_n`) round the edges - colour goes from warm to grey over the episode.
  `shots.WRAP_GRIP[name] = half-width` - a thick held thing (thermos61) gets four finger bands on its surface + a thumb,
  not a fist inside its outline. Headscarf in profile: the face opening mirrors with the facing (walking left she looked
  turned backwards), tied ends at the nape. `ribbon_s` scales the hair bow (adult women ~.55). park61: benches along the
  path face it, dandelions on summer lawns, high-rise blocks far behind, house outlines in the rain; border61 booth = closed
  box (visible side towards the centre, door, planks, roof slab, step) + barrier on a pivot post and a rest.


## P13 (4. 12. 2026): realistický vzhled dospělých (`"face": "real"`, díl 5 Betonárka)
Jen pro nové díly; bez `face: real` je kresba pixelově shodná s P12 (ověřeno). Cast:
`"face": "real"`, `"head": .5`, `"neck_drop": 58`. Hlava podle proporcí (Oehler 1927, Loomis): temeno −R, oči 0, obočí −0,2R,
konec nosu +0,4R, rty +0,6R, brada +R (nikdy níž), uši od obočí k nosu, šířka hlavy ~3/4 délky (uživatel 4. 12.: brada byla moc,
stín pod bradou vypadal jako vole). `chin` / `jaw` se v real režimu nepoužívají;
`"stubble": .12` (strniště mužů, 0 = žádné). Kreslí: delší obličej, nos s hřbetem, špičkou a křídly, zavřená ústa níž s linkou rtů,
stínem pod spodním rtem a žlábkem, záhyb horního víčka, rovnější tenčí obočí níž, mužské krátké vlasy s objemem, nerovným
vrškem, M-hranicí vlasů a kotletami, prameny s leskem. Výchozí lehké vrásky od nosu (`lines`).
Plochy obličeje (stín pod lícní kostí, v důlku, na spánku). Profil: realistická silueta (čelo, nadočnicový oblouk, nos, rty, brada,
úhel čelisti), ústa a nosní křídlo. `"boots": true` = pracovní boty s vysokou holení a šněrováním; `"width"` širší postava.
Ruka visící podél těla: hřbet ven, palec dopředu, prsty volně zahnuté (`_hand_hang`), ruka ~1,2× větší. Kalhoty: záhyby nad botami,
záhyb a odřené místo na koleni. Test chůze na plátně: `jumps` 0. Vlasy z profilu (nízké temeno, hranice nad čelem, kotlety, prameny). Zatím po staru: záda, hranatá bunda. `fig_px(spec)` = skutečná výška postavy pro měřítko na plátně.
- **Vstávání po sedícím otočení (11. 12., W4.1):** když beat (`beats` s `face`) otočí sedící postavu před aktem `stand`, otočka na sedadle začne z obličeje toho beatu, ne z obličeje, se kterým si sedla (dřív skok zpět o ~2 v obličeji v jednom snímku a jídlo přeskočilo do druhé ruky). `RM_STANDBEAT_OLD=1` = postaru. Repro r_food (eva sedí face 1 se `sausage_roll`, beat face −1 na +1, wait 2, stand, walk to 560): skoky 4 → 2. Zbývá: r_food2 (bez beatu) 7,57 s obrys 9 %, neověřeno po opravě níže.
- **Jídlo v ruce při otočce a ve stoje (11. 12. večer, W4.1, jeho „A“):** jídlo (`SNACKS`) drží celý záběr jedna ruka, ta, která byla ke kameře na začátku záběru; po otočce je to vzdálenější ruka (engine/shots.py `_snack_face`; v profilu ho kreslí do té ruky, `hand_world(side=)`). U charfmt postavy při otočce určuje bližší a vzdálenou paži strana kresleného těla, ne `face` (úhel těla přejde přes 0 o 2–3 snímky dřív). Dřív jídlo při otočce vsedě přeletělo 105 px přes čelo. `RM_TURNHAND_OLD=1` = postaru. Ve stoje jde ruka s jídlem na změřený bod před hrudí, loket dolů (`SNACK_STAND` v engine/charfmt.py; dřív loket ~280 jednotek vpředu ve výšce ramene, paže trčela jako pochodeň); vsedě beze změny. `RM_SNACKSTAND_OLD=1` = postaru. r_food: 105 px → 8 a 13 px v rychlé fázi otočky (na snímcích plynulé). Oba přepínače = HEAD pixel po pixelu (ověřeno 11. 12.).
- **Z obratu vstoje do chůze (11. 12. večer, W4.1):** konečný úhel obratu z beatu (zepředu 3/4, −58°) držel tělo i po vstávání, kdy je postava podle aktu v profilu, a chůze ho v prvním snímku zahodila (−90°, obrys 41 % v 7,30 s r_food). Teď se tělo během otočky na místě před chůzí (`tw`) z konce obratu dotočí do profilu (engine/shots.py, `RM_BEATWALK_OLD=1` = postaru). Jídlo zvednuté v ruce klesá posledních 0,45 s otočky na místě a je dole, když chůze začne (`RM_SNACKWALK_OLD=1` = spadne v prvním snímku chůze). r_food: skok v 7,30 s zmizel; oba přepínače = HEAD pixel po pixelu.

