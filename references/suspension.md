# Odpružení vozidel (3. 12. 2026, plán etapa 1 – jen fyzika, žádný nový vzhled)

`curtain_props.suspension(o, t, wheelbase, pitch_gain, f_pitch, f_heave, zeta, max_deg)` – karoserie jako dvě tlumené pružiny:
- **předklon / záklon** proti zrychlení křivky `drive` (rozjezd = příď nahoru, brzda = příď dolů, po zastavení jeden zhoupnutí zpět
  a klid), plus náklon z nerovnosti pod přední a zadní nápravou;
- **zhoupnutí** z vlnění silnice; `"road": "smooth" | "normal" | "setts" | "rough"` (výchozí normal), dlažba přidává jemné drncání;
- simulace pevným krokem od objevení rekvizity, takže každý snímek je deterministický (žádný stav mezi snímky);
- vypnout: `"suspension": false` u rekvizity, nebo `RM_SUSP_OLD=1` pro celý render.

Použito: `small_car` z boku (pivot mezi nápravami, kola zůstávají na zemi, podběhy jedou s karoserií), `tram` (skříň na podvozcích,
rozvor 8,4 m, max ±0,25°, kolej = smooth). Typické hodnoty: malé auto při rozjezdu −1,5°, při brzdění +1,1°, po zastavení −0,3°.
Ještě ne: tank (trup + věž zvlášť od pásů), auto zezadu (náklon do strany v zatáčce), autobus, náklaďák, cestující se nehoupou.
