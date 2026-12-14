---
name: batch-video
description: Många filmer i ett svep ("gör 20 videor", "gör 10 reels till farsdag") med materialet i REKLAMMATERIAL och referensfilmerna i 06 Inspiration – sortera inkorgen, hämta och bryt ner nya referenser, planera N olika filmer (referenser + idébanken i olika genrer), skriv en storyboard per film och visa alla på ett översiktsark. Stannar där: inget renderas och inget betalt genereras förrän Jonas valt vilka som ska byggas. Använd ALLTID när Jonas ber om flera filmer på en gång.
---

# Batch – många filmer, en beslutsrunda

Beslut Jonas 2026-12-10: Jonas ska kunna säga "gör 20 videor" och få 20 olika filmer byggda på vårt eget material och
våra referensfilmer. Kvaliteten väljs **vid storyboarden**: Jonas ser alla 20 på ett ark och väljer, sedan byggs bara de
valda. Storyboard-regeln (`skills/video-regler`) gäller fullt ut – en batch är ingen genväg förbi den.

## 0. Materialet – läs innan något planeras

Allt material ligger i **REKLAMMATERIAL** (`C:\Users\rydqv\REKLAMMATERIAL`, miljövariabeln `GK_MATERIAL` annars).
Läs `LÄS MIG.txt` där om mappindelningen är oklar.

```bash
python scripts/material.py sortera            # vad som ligger i "00 Släng in här" och vart det ska
python scripts/material.py sortera --flytta   # sortera; osäkra bilder: titta på dem och
python scripts/material.py flytta <fil> "03 Personer/<namn>"   # (eller 02 Golfbanor/<klubb>, 05 Bilder …)
python scripts/material.py index              # → work/_material/MATERIAL.md – läs den
python scripts/material.py referenser         # status per länk/videofil i 06 Inspiration
```
Nya länkar i `06 Inspiration/länkar.txt`: fråga Jonas en gång om de får hämtas (det laddar ner videofiler), sedan
`python scripts/material.py referenser --hamta --rea` (gratis och lokalt, ~2 min per film för nedbrytningen) och
**granska varje ny nedbrytning** enligt `skills/referens` punkt 3 innan den används. Kommentaren efter `#` i
länkar.txt är Jonas önskan ("tänkt till farsdag", "gör vår version") – den styr vad filmen ska bli.

## 1. Planera

```bash
python scripts/batch.py planera <namn> --antal 20 [--langd 10] --bestallning "<vad Jonas bad om>" [--format 9:16] [--referenser 8]
```
Väljer N olika utgångspunkter: Jonas egna länkar först, sedan granskade referensfilmer (högst en per varumärke) och
resten ur idébanken i **olika genrer** (nyligen använda och 👎 längre ner, Meta-resultat väger in). Skapar
`work/_batch/<namn>/batch.json` och en mapp per film, `work/<namn>-NN/film.json`, med ett tomt `"storyboard"`.
Referensfilmer med nedbrytning får `storyboard-referens.json` som utgångsläge. Får du färre än N: säg det – fyll inte
ut med varianter av samma idé.

## 2. En storyboard per film

För varje film, samma krav som i `skills/ny-video` (gärna parallellt med underagenter, en film var, alla med den här
skillen och `work/_material/MATERIAL.md` som underlag):
- **Referens:** skriv om varje scen i `storyboard-referens.json` till vårt innehåll (`skills/referens` punkt 5).
- **Idé:** premissen i `film.json` → `kalla` blir en hel riktning (formspråk, bärande effekt, text, ljud).
- **Riktigt material ur REKLAMMATERIAL** i varje scen, med sökväg i `i_bild`: banfoton (rätt klubb), loggor
  (01 Loggor – läggs alltid på som riktiga filer, AI ritar aldrig loggor, appskärmar eller kvitton), personer
  (03 Personer, samma person genom hela filmen), klipp, golfprylar, ljud (07 Ljud – godkända ljud; säg aldrig att
  ett ljud saknas innan du letat där och i `library/sounds`). Våra byggblock (3D-telefonen, 3D-golfbollen,
  Tourleif/Chefen, Spotlight-slutbilden) enligt `skills/ny-video`.
- **AI-video (Higgsfield) – för filmer som kopierar en inspo/referens** (Jonas 2026-12-10: "inte alltid, men när du
  ska göra en video utifrån våra inspos, för att kopiera"). Där skapar Higgsfield de bilder vårt material saknar för att
  följa referensen scen för scen: skriv i scenen vilken modell och varför (Kling 3.0 för rörelse ur ett riktigt
  startfoto, Seedance 2.5 för kamerafärd …) och att startbilden är ett riktigt foto ur mappen. Idéfilmer byggs på
  riktigt material utan AI-video, om inte Jonas ber om det. Inget genereras nu.
- **Slutet:** godkända portalslutet `library/templates/golfkuponger-portal-slut/ut/gk-portal-slut-9x16.mp4` (4,5 s,
  oklippt) eller Spotlight – aldrig gamla stillbilder ur andra filmer (vita kort under loggorna är underkända).
- `blender`, `material` (vad som saknas i rött), tekniker ur teknikbanken (`skills/teknik`), anti-slop-frågan:
  *kunde den här filmen ha haft en annan logga i slutet?*
- Faktapåståenden ur faktabanken (`skills/golfkuponger-friskvard`).

Rendera arket per film: `python scripts/storyboard.py work/<namn>-NN` (med `--fran-video` för referensbilder om det
hjälper). Rätta alla FEL (läsregeln, tidslinjen) innan översikten.

## 3. Översiktsarket → Jonas väljer

```bash
python scripts/batch.py ark <namn>      # → work/_batch/<namn>/out/oversikt.png
```
Titta på arket själv först, i full storlek. Visa det för Jonas med en rad per
film och en uppskattad kostnad för de filmer som har AI-video (färskt estimat från Higgsfield före betald start,
`engine/media_providers.estimate_video`). Jonas svarar med nummer, t.ex. "1, 4, 7, 12".

## 4. Godkänn de valda

```bash
python scripts/batch.py godkann <namn> 1,4,7,12 --av Jonas      # bara efter Jonas ja – låser upp ./make.sh bild
```
Spara Jonas omdömen (även om de bortvalda) i idébanken och `library/smak/jonas.md` (`skills/ny-video` punkt 5).

## 5. Bygga – bara när Jonas säger till

Jonas 2026-12-10: batchen ska **inte** börja generera videor av sig själv. Bygg först när Jonas uttryckligen ber om
det, och då bara de godkända. Varje film byggs som vanligt (`skills/film`, `./make.sh`, QA, AI-granskning, låst
version). Betald AI-generering: visa totalkostnaden och få Jonas ja först. Lokalt måste Higgsfield-nycklarna heta
`HIGGSFIELD_API_KEY_GK` / `HIGGSFIELD_API_SECRET_GK` i `.env` (Render har dem redan).

**AI-klipp till en film** (`scripts/higgsfield_klipp.py`, direkt in i `work/<film>/ai/`):
1. `python scripts/higgsfield_klipp.py pris work/<film> --modell kling3 --start "<riktigt foto>" --prompt "…" --sek 5`
   för varje AI-klipp i filmerna – GRATIS, ger pris per klipp (`modeller` listar alla).
2. Visa Jonas en lista: film, klipp, modell, pris – och summan. Vänta på hans ja.
3. Efter ja: `generera work/<film> <id> --godkant-av Jonas` per klipp. Nytt prisestimat först; dyrare än godkänt eller
   över `HIGGSFIELD_MAX_USD` (2 USD/klipp) → stopp. Ett enda startanrop, aldrig automatiskt nytt försök. Klippet hamnar
   som `work/<film>/ai/<id>.mp4` och byggs in som vanligt material. Avbrutet väntande: `hamta work/<film> <id>`.
Loggor, appskärmar, priser och kvitton genereras aldrig – de läggs på som riktiga filer i bygget.
