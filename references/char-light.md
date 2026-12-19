# Character light, hair, body and depth (26. 11. 2026)

On by default for rig v2/v3 characters. Old look: story or shot `"char_light": false` (and `"depth": false`).

## Light on characters (`char_light`)
- The key light comes from the set: the strongest lamp / window pool near the character decides the side
  (close-ups: the side of their glow). Characters no longer depend on where they face.
- Cel shadow on the far side of head, body, arms, hair and legs; a thin rim light on the lit side
  (night warm lamp, dusk peach, day weak cream). `"rim": 0..2` (story or shot) scales the rim, 0 = none.
- The soft "hero light" pool that keeps faces readable is pulled toward the key light (strength .5).

## Hair
- Wavy (Mia): dark underlayer behind the neck, shadow side, flowing wavy strands, glossy shine ring
  on the crown (dashes), strand lines in the front locks, soft cast shadow of the locks on the forehead.
- Messy (Leo): shadow side + rim on the curls, shine dashes on the top locks, cast shadow on the forehead.

## Body
- Tapered arms (wide at the shoulder, round start), cel shadow + rim, knitted cuff line (shirt cuff for suits),
  mitten hands (palm along the forearm, thumb, finger split).
- Seated legs: thighs foreshortened toward the camera when the body faces us, knee cap, wider legs.
- `head_in_hands` (rig v3): hands cup the sides of the face and are drawn over the hair.
- `shoulder` interaction toward a seated partner uses a lower pose (`shoulder_low_r/_l`), the hand lands
  on the shoulder instead of the face.

## Depth (`depth`, wide / walk / dialogue)
- The set behind the characters is very slightly softened (blur 1.15 px) and 10 % desaturated, so the crisp
  characters pop. Outdoor sets (park, forest, street, skyline, balcony) also get aerial haze on the
  horizon band (hills, far trees fade toward the sky colour). `"depth": 0.5` = weaker, `2` = stronger.
- Baked once per shot: no per-frame cost. The whole upgrade costs ~+7 % render time.

## Faces, 3/4 view, floor shadow, line hierarchy (26. 11. 2026 afternoon)
- Expressive faces (with `char_light`): `happy` = laughing eyes ^ ^ and a big grin, `excited` grin + sparkle,
  `sad` = inner-up brows, frown, watery eyes with two small tears, `angry` = V brows, frown, flushed forehead and
  cheeks, `nervous` / `worried` = wobbly mouth, `embarrassed` = strong blush with shy hatch lines, eyes look away,
  `thinking` = small mouth pushed to one side, `tired` / `sleepy` = eye bags. Brows move more (x1.4).
  Lip-sync mouths and blinks keep working.
- Reaction takes: a beat into `shocked` / `excited` / `nervous` / `embarrassed` stretches the body up with a small
  hop and settles with a squash (0.5 s); a beat into `sad` / `tired` / `sleepy` / `relieved` sinks softly.
  While talking, the brows lift now and then.
- 3/4 view: when the face turns (|face| > .15) the head gets a smooth cheek/jaw bulge on that side and Mia's
  hair parting follows the turn.
- Standing characters in `wide` / `walk` cast a long soft shadow on the floor, away from the key light.
- Line hierarchy: the set's outlines are baked a little lighter and warmer (brown) than the characters' near-black
  ink, so characters read first. Part of `depth` (`"depth": false` turns it off).
- No measurable render cost.

## Face v4 (26. 11. 2026 evening, default with char_light)
- Head with a soft chin and jaw (follows the turn); cast key `"chin"` sets the size (Mia .085, everyone else .11).
- Features re-laid for the chin: eyes lower and wider apart, nose and mouth lower.
- Eyes: taller, big iris under the lid with lid shadow, ring and two highlights, no outline round the white; thick upper lid,
  thin lower lid at the outer side. With `lashes` a winged liner + lash (droops on heavy/half lids), without a short tick.
- Tapered brows (thick inner end), nose = bridge line + nostril + highlight, closed smile with corner ticks and a soft lower lip (`lips`).
- Soft blurred blush (faint for characters without lashes), ears for short hair.
- Shading: soft-edged warm cel shadow on the shadow side of the face, glow on the lit cheek and forehead, bounce under the chin;
  lit neck with the chin's cast shadow.
- `"face": "classic"` in a cast entry = the old face (older episodes). Render time unchanged.

## Body v4 (26. 11. 2026 evening, default with char_light)
- Hands with fingers; the shape follows the arm pose (`HAND_OF` in kit.py): open (present, gesture, shrug, wave, up, push, reach),
  point, fist (chin, hold, hip, mouth), flat (cheek, chest, belly, cross, hug, shoulder), relaxed (down). The hand grows out of the
  wrist along the forearm. Cast `"hands": "mitten"` = old mitten hands.
- Silhouette: `"build": "f"` (default with `lashes`) soft waist and slightly wider hips; `"m"` broader squarer shoulders. Cloth folds
  at the waist, hem and inner elbows. Cast `"body": "classic"` = old torso and no idle life.
- New seats/poses: `"sit": "cross"` (cross-legged on the seat, hands on the knees), `"sit": "knees"` (knees pulled up, arms around
  them), `"pose": "lean"` / `"lean_l"` (head resting on the right/left hand), `"in_bed": "side"` (lying on the side, curled bumps under the duvet).
- Automatic motion: slow weight shift, lazy head tilt, glances away and back every few seconds; while a character talks (`talk`) one hand
  opens into a gesture per sentence (only from the idle pose); a small dip before every pose change; hair settles after each beat.
  `"life": false` on a character turns the idle life off.

## Look v5 (26. 11. 2026 večer): dvoutónové stíny + silnější obrys
- Výchozí zapnuto (s `char_light`). Každý cel stín postav má uvnitř druhý, tmavší pás (core shadow) s měkkým okrajem; obličej má tmavší jádro stínu u čelisti.
- Celá postava dostane silnější vnější obrys (inkoustová kontura kolem siluety), vnitřní linky zůstávají tenké.
- Story nebo záběr: `"two_tone": false` vypne dva tóny, `"outline": 0` vypne silnější obrys, číslo = síla (výchozí 2.4).
- Cena: render ~+20–45 % (closeup nejvíc). Thumbnaily mají vlastní kreslenou Miu v `engine/thumbface.py` (busta ve stylu AI referencí, jen pro thumbnail).

## Mia look v5 (26. 11. 2026 večer, podle AI referencí uživatele z Flow)
- `"mia": "mia"` = nový vzhled: zlatooranžová vlnitá hříva (#EA9A22) s pěšinkou, objemem, gradientem, lesky a pramínky, vlasy přes ramena do půli hrudi; větší kulatější oči; hnědé obočí (#795034). Klíče `mia5` a `brow_col` jsou zamčené.
- Starý vzhled pro úpravy dílů 1–4: `"mia": "mia_v4"` (tmavší blond, menší oči).
- Drdol (`wavy_bun`) má novou barvu, ale původní tvar pramenů.
