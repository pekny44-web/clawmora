# Styl „letter“ (schváleno 7. 12. 2026, nahrazuje všechny staré postavy)

Zdroj: test uživatele z ChatGPT `The_Letter.py` (ruční polygony, žádný rig). Prototyp hlavy: `postavy-vozidla/keyhead.py`. Datový formát postavy: `references/char-format.md`, vzorová postava `engine/data/chars/muz_a.json`.

## Kresba
- Jen rovné úsečky (`lineTo`), žádné křivky. Oblost dělá víc bodů, ne bezier.
- Obrys: inkoust `K` #141922, tloušťka 2–4 logické px (1 jen na jemné detaily: obočí, líce). Spoje i konce kulaté (round join, round cap). Měřítko: logické px × 3 = 1080p.
- Výplně ploché, žádné přechody. Stín = samostatný polygon bez obrysu (`ink: 0`), oříznutý tvarem, na kterém leží (`clip`).
- Vlasy: plná `K` s šedým leskem `G` (1–2 polygony bez obrysu).
- Výchozí pohled 3/4 (35°).

## Paleta (tokeny, v JSON jen tokeny, nikdy hex v dílu)
| token | barva | použití |
|---|---|---|
| K | #141922 | inkoust, vlasy, tmavé oblečení |
| W | #eee2c8 | bělmo, papír, světlé plochy |
| G | #667579 | pozadí, lesk vlasů |
| D | #34414a | stín oblečení, tmavé plochy |
| A | #ffac32 | akcent (jediná nejsilnější barva záběru) |
| F | #e4b38b | kůže |
| H | #a56b56 | stín kůže (polygon bez obrysu) |
| O | #737653 | oblečení (olivová) |

Nová barva = nový token v paletě postavy. Akcent `A` jen na ústřední obraz.

## Otočka (schváleno „looks good“)
- Klíčové tvary 0 / 35 / 90°, všechny se stejným počtem bodů, mezi nimi lineární prolnutí. Záporný úhel = zrcadlo.
- 0° musí být zrcadlově souměrné (kontroluje validátor), jinak by průchod nulou skočil.
- Držená póza nikdy nestojí: ±3–4° pomalý drift (`charfmt.hold`).
- Otočka 5–7 snímků, oči v půlce zavřené, hlava se během otočky propadne o 7, překmit 8 % a dosednutí za 4 snímky (`charfmt.turn`).
- Vzdálené oko zůstává u kořene nosu. V profilu se schová vzdálené obočí (`show`).

## Krk (výzkum 7. 12.)
- Krk patří k tělu a vede nahoru POD hlavu; vršek zakulacený a bez obrysu (obrys jen po stranách, `ink_segs`).
- Pivot hlavy leží nad krkem (u čelisti), hlava se točí a naklání kolem něj.
- Stín pod bradou patří krku (`clip: neck`), ale jede s hlavou (skupina `head`).
- Spodek krku jede s tělem, vršek s hlavou (`drive: mix`).

## Známé limity (7. 12.)
- Tělo má klíče 0 / 35 / 90 (7. 12.). Ruce zatím nejsou (busta).
- Když hlava a tělo míří na opačné strany, krk (mix) se zrcadlí podle hlavy; spodek je pod límcem, změřeno bez skoku.
