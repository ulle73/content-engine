# Golfkuponger – portal-slutscen (återanvändbar)

Avslutning för filmer som hänvisar till förmånsportalen: GK-loggan i guld, **SÖK GOLFKUPONGER / i din förmånsportal**
och portalloggorna **Epassi, Benifex, Söderberg & Partners, Edenred** i färg, 2×2. 4,5 s, 9:16 och 4:5, tyst ljudspår
(filmens musik eller ljud får klinga ut över den). Godkänd av Jonas 2026-12-02 (första användning: `work/gk-psst`).

## Så rör den sig
Byggd efter hur stora varumärken gör (Disney+/Hulu/Max-bundlen, Zelle, Apple Pay, Stripe; Mastercard, Google Pay och
Apple förbjuder effekter på partnermärken): **ingen effekt på loggorna** utom en enda glans.
- 0–1,4 s: GK-loggan och rubriken kommer in som ett block och lägger sig (skala 1,05 → 1, mjuk ease-out).
- 0,55–1,0 s: portalloggorna tonar in tillsammans (bara opacitet), samma optiska höjd.
- 1,5–2,05 s: **svingloggans glans** (Spotlight-slutbilden): en snabb, nästan vit metallreflex glider snett över alla fyra.
- 1,97–2,47 s: en skarp fyruddig stjärna med tunna strålar tindrar vid Benifex hörn (där reflexen slutar).
- Hela tiden: bara ett mjukt ljus som driver långsamt i den gröna bakgrunden. Sedan står allt still (läsregeln: 3,9 s).

Underkänt på vägen (gör inte om): vita kort bakom loggorna, två glanssvep, puls och halo i tur och ordning, komet som
ritar ram, inflygning ur djupet, gnistor per logga, guldringar, neonflimmer.

## Använd
```
cd library/templates/golfkuponger-portal-slut
node rendera.mjs                  # -> ut/gk-portal-slut-9x16.mp4 + -4x5.mp4
```
I en film: kopiera mp4:an till filmens `src/assets/` och sätt `SLUTBILD=` i make.sh, eller concat med ffmpeg
(se `work/gk-psst/leverans.sh`). Varianter: `PARAM="l=mono"` (vita loggor), `PARAM="lay=rad"` (en rad), `PARAM="g=4"`
(stjärna per logga).

## Loggorna
Officiella SVG från företagens egna sajter (hämtade 2026-12-02): epassi.se (platt orange – gradienten är den gamla),
benifex.com (ny logga maj 2026, utan "A Zellis Company"), Söderberg & Partners webbplats-CDN, edenred.com.
`material/logos-svg/` = original, `mork/` = text omfärgad till vit för mörk bakgrund (Benifex svart text, S&P grå),
`mono/` = allt vitt. PNG byggs med `node material/svg_till_png.mjs` (KALLA=mork|mono, UTMAPP=png|png-mono) och
`python -I material/fixa_svg_logos.py` (Edenred får vit fyllning bakom de utstansade bokstäverna) → `src/assets/logos-v2/`.
Byter en portal logga: hämta ny SVG, kör de två stegen, rendera om.

Ersätter portalvarianten i `golfkuponger.template.golfare-i-stad-slutscen` (vita kort, underkända 2026-12-02).
