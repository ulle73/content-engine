# Mallmotor för Content Engine

*   **Författare:** Claude (för Jonas)
*   **Status:** Draft
*   **Datum:** 2026-11-18

--------------------------------------------------------------------------------

## Översikt

Content Engine ska kunna göra samma innehåll som vi gör för hand i Claude Code, men som mallar i dashboarden.
Första exemplet är bilden "Golfare i [stad]" i 4:5 och 9:16.
Jonas väljer foto, etikett, bannamn, storlekar, mellanrum, loggstorlek och typsnitt, ser resultatet direkt och renderar.
Det han godkänner sparas i Google Drive under en ny mapp, CONTENT, och postas i Discord.

Mallen "slutmall" under "Generera video" fungerar redan ungefär så. Den blir förebilden och flyttas först till det nya upplägget.

Det långsiktiga kravet är att en ny film som Jonas gillar i Claude Code ska bli en mall med ett kommando och en kontroll, utan ny kod i dashboarden.

## Problemet

I dag finns tre hinder:

1. **Varje mall kräver egen kod på flera ställen.**
   Slutmallens reglage och gränsvärden finns i tre kopior: i Django (`engine/smsfilm/spec.py`), i sidan (`slutmall.html`) och i `render.mjs`. En ny mall skulle kräva en fjärde och femte kopia, plus ny formulärkod i dashboarden.
2. **Kedjan klarar bara en video per jobb.**
   En Golfare-annons ger fyra filer (stillbild och film, två format). En JPG avvisas i dag.
3. **Godkänt innehåll hamnar inte automatiskt någonstans.**
   Jonas lägger filer i Drive för hand (beslut 2026-10-28). Det finns ingen mappstruktur för publicerat material, och presentkortsfilerna som delas med Gifted ligger i samma Drive.

Dessutom finns två risker i dagens data:

- Ett sparat slutmallsjobb har bara de värden som skiljer sig från standard. Ändras ett standardvärde ändras gamla jobb tyst.
- Förhandsvisningen kör den kod som Render har publicerat, men renderingen hämtar det som ligger på `main` just då. De kan skilja sig.

**Lösningen i korthet:** varje mall blir en mapp med en beskrivningsfil (`mall.json`), en sida som följer ett skrivet kontrakt och ett eget renderingsskript. Dashboarden bygger formuläret från beskrivningsfilen. Jobbet sparar alla värden och kan ge flera filer. En Godkänn-knapp laddar upp till Drive via den n8n-väg som redan finns.

## Mål

*   **Mallar i dashboarden:** Jonas kan göra en Golfare-stillbild i 4:5 och 9:16 med reglage, förhandsvisning och rendering, utan att öppna Claude Code.
*   **Slutmallar flyttade:** slutmallarna styrs av `mall.json`, och varje gammalt slutmallsjobb ger samma bild som före flytten. SMS-filmer som pekar på dem fungerar som förut.
*   **Ingen ny dashboardkod per mall:** en ny mall syns i dashboarden när mappen finns och kontrollen går igenom.
*   **Verktyg för nya mallar:** ett kommando gör en film i `work/<film>` till en mallmapp, en kontroll säger vad som saknas, och en lokal provrendering ger samma resultat som molnet.
*   **Godkänn till Drive:** knappen lägger filen i `CONTENT/01 Publicerat/<kampanj>/` med namnet `<kampanj>_<stad>_<variant>_<format>_v<NN>` och postar i Discord.
*   **Presentkortsfilerna skyddade:** flödet kan bara skapa nya filer i mappar under CONTENT. Det kan inte ändra, flytta eller radera något.
*   **Samma kod i förhandsvisning och rendering:** varje jobb sparar vilken kodversion som renderade det.

## Icke-mål

*   Att bygga eller ändra mallar inifrån dashboarden. Mallar byggs i Claude Code.
*   Att flytta SMS-filmen från HyperFrames.
*   Att publicera i Meta. Byrån laddar upp under 2026.
*   En bildbank med alla klubbfoton. Uppladdning i formuläret räcker först.
*   Sparade stilar, A/B-tester och massproduktion av många städer på en gång. "Duplicera jobb" räcker tills vidare.
*   Att flytta eller röra befintliga filer i Drive (VIDEOS, GOLFKUPONGER, GIFTED).
*   Notis när klipp läggs i `02 Källmaterial`. Den byggs senare, efter Godkänn-flödet.

## Öppna frågor

*   **Golfares reglage:** vilka av de cirka 20 inställningarna visas direkt, vilka ligger under "Fler inställningar" och vilka tas bort? Jag föreslår en lista i Detaljerad plan.
*   **Dagsgräns:** ska 30 jobb per dag höjas för mallar? Med flera filer per jobb räcker 30 längre, så jag föreslår att vänta.
*   **n8n:s Google-behörighet:** vad n8n:s Google-inloggning får göra i Drive. Kontrolleras innan steg 5 (Godkänn och Drive) byggs.

## Viktiga användarflöden (CUJ)

### CUJ 1: Jonas gör en Golfare-bild

*   **Givet:** mallen "Golfare i stad" finns i dashboarden, och Jonas har ett banfoto på datorn.
*   **När:** han väljer mallen, laddar upp fotot, skriver "Linköping" och bannamnet, flyttar fokuspunkten, ändrar loggstorleken och trycker Rendera.
*   **Då:** förhandsvisningen ändras medan han drar i reglagen. Efter renderingen finns två JPG-filer på jobbet, en i 4:5 och en i 9:16. Båda klarar kontrollen av säkra zoner, och jobbet sparar alla värden och kodversionen.

### CUJ 2: Jonas godkänner en fil

*   **Givet:** ett färdigt jobb med filer, och mappen CONTENT finns i Drive.
*   **När:** Jonas trycker Godkänn på 4:5-bilden och väljer kampanjen "golfare-i-stad".
*   **Då:** filen hamnar i `CONTENT/01 Publicerat/golfare-i-stad/` som `golfare-i-stad_linkoping_a_4x5_v01.jpg`. Ett kort postas i Discord med länk. Godkänner han en ny version av samma bild blir den `v02`. Inga filer utanför CONTENT påverkas.

### CUJ 3: Claude gör en ny film till en mall

*   **Givet:** en film i `work/<film>/` som Jonas gillar.
*   **När:** Claude kör kommandot som skapar mallmappen, flyttar in reglagen i `mall.json`, kör kontrollen och en lokal provrendering, och slår ihop ändringen till `main`.
*   **Då:** mallen syns i dashboarden efter nästa publicering, utan ändringar i Django, i dashboardens sidor eller i GitHub-flödet. Kontrollen stoppar om ett reglage aldrig används, om `KLAR`-signalen saknas eller om samma tid ger olika bilder.

### CUJ 4: Ett gammalt slutmallsjobb efter flytten

*   **Givet:** ett slutmallsjobb skapat före flytten, som en SMS-film pekar på.
*   **När:** flytten körs och någon öppnar jobbet, renderar det igen eller renderar SMS-filmen.
*   **Då:** formuläret visar samma värden som förut, renderingen ger samma bild, och SMS-filmen hittar sitt slut på samma jobb-id. Ett senare ändrat standardvärde påverkar inte jobbet.

### CUJ 5 (senare): Nicholas ser nytt material

*   **Givet:** mappen `CONTENT/02 Källmaterial` finns.
*   **När:** Jonas lägger in nya klipp.
*   **Då:** ett kort postas i Discord med mappnamn och antal filer.

## Teknisk plan (arkitektur)

### Flödet från mallmapp till Drive

```text
library/templates/<mall>/
  mall.json      (reglage, gränser, format, utdata, säkra zoner)
  <sida>.html    (följer sidkontraktet)
  render.mjs     (mallens eget renderingsskript)
        │
        │  build_catalog.py --check  (stoppar trasiga mallar före main)
        ▼
Django (engine/smsfilm)
  läser mall.json → bygger formuläret generiskt
  förhandsvisning: sidan i en iframe, window.PARAMS = formulärets värden
        │  Jonas trycker Rendera
        ▼
SmsFilmJob (utökat)
  mall-id, mallversion, ALLA värden (inte bara ändrade), render-commit
        │  service.dispatch()
        ▼
GitHub Actions  sms-film-render.yml   (checkar ut render-commit, inte main)
  dashboard-worker.mjs → mallens render.mjs (Playwright + ffmpeg)
  ett varv per format × utdata (t.ex. 4:5 JPG, 9:16 JPG)
        │  worker_api: en uppladdning per fil
        ▼
R2 + ny tabell SmsFilmOutput  (typ, format, variant, bredd/höjd, längd, fil)
        │  Jonas trycker Godkänn på en fil, väljer kampanj
        ▼
engine/review  → ber n8n om en uppladdnings-URL för en mapp under CONTENT
        │  filen går direkt från servern till Google, inte via n8n
        ▼
Drive  CONTENT/01 Publicerat/<kampanj>/<kampanj>_<stad>_<variant>_<format>_v<NN>.<ext>
        │
        ▼
Discord-kort med länk (befintlig kod i engine/review/discord.py)
```

### Mallmappen och `mall.json`

Varje mall är en mapp under `library/templates/`. `LIBRARY.json` pekar på `mall.json` med fältet `"mall": "mall.json"`. Mallar utan det fältet syns inte i dashboarden. Så kan biblioteket ha vanliga mallar (för Claude Code) och dashboardmallar sida vid sida.

`mall.json` (schema `mall/v1`) innehåller:

| Fält | Vad det styr |
| :--- | :--- |
| `schema`, `id`, `version` | Versionen höjs när ett standardvärde eller utseende ändras. Gamla jobb sparar sin version. |
| `titel`, `typ` | Namn i dashboarden; `bild` eller `video`. |
| `sida`, `render` | Filnamn för sidan och renderingsskriptet. |
| `reglage` | Lista med `nyckel`, `typ` (text, tal, färg, val, bild, typsnitt, av/på), `standard`, `min`/`max`/`steg`, `etikett` och `grupp`. Grupp `"Fler inställningar"` fälls ihop. |
| `format` | T.ex. `4x5` = 1080×1350 och `9x16` = 1080×1920. Ett reglage kan ha olika standard per format (fokuspunkt, textstorlek). |
| `utdata` | Vilka filer ett jobb ger, t.ex. `[{typ: "bild", format: ["4x5","9x16"]}]`. |
| `zoner` | Undantag från varumärkets säkra zoner, med namn (se nedan). |

Gränsvärdena finns bara här. Django läser dem för att validera, formuläret för att rita reglagen och sidan får dem via `window.PARAMS`. De tre kopiorna i dag (spec.py, slutmall.html, render.mjs) försvinner.

### Sidkontraktet

Sidan är en vanlig HTML-fil som kan öppnas direkt i webbläsaren. Den följer fyra regler:

1. **In:** `window.PARAMS` sätts innan sidans skript körs (i förhandsvisningen via `postMessage`, vid rendering via Playwright). Utan PARAMS använder sidan standardvärdena, så den går att öppna fristående.
2. **Klar:** sidan sätter `window.KLAR = true` när typsnitt, bilder och video har laddats. Renderaren väntar högst 15 sekunder och avbryter sedan med ett tydligt fel.
3. **Bildruta:** `window.frame(t)` ritar exakt tiden `t` i sekunder. Samma `t` ska alltid ge samma bild. En stillbild anropas med `t = 0`.
4. **Ut:** `window.INFO` talar om längd, bildfrekvens och eventuella varningar, t.ex. att en text gick utanför säker zon.

Python validerar och avvisar felaktiga värden. Sidan klämmer bara värden inom gränserna, för säkerhets skull, och tar inga egna beslut.

`?zoner=1` i adressen ritar de säkra zonerna ovanpå bilden. Det används vid lokal provning och av kontrollen.

### Renderingen

Varje mall behåller sitt eget `render.mjs`. Ett gemensamt skelett (`library/templates/_mall/render-bas.mjs`) gör det som alla delar: starta Playwright, sätta PARAMS, vänta på KLAR, ta bildrutor och skriva JPG/PNG eller skicka bildrutor till ffmpeg. Mallen skriver bara det som är speciellt för den.

`dashboard-worker.mjs` loopar över `utdata × format` från jobbet och laddar upp varje fil för sig via `worker_api`. Ett fel i en fil gör att hela jobbet markeras som misslyckat, med filnamnet i felmeddelandet.

Workflowen checkar ut den commit som står på jobbet. Förhandsvisning och rendering använder då samma kod, och en gammal rendering kan köras om exakt.

### Datamodellen

- **`SmsFilmJob` får fyra fält:** `mall_id`, `mall_version`, `varden` (alla värden, ifyllda med standard vid skapandet) och `render_commit`. `kind` behålls för SMS-filmer.
- **Ny tabell `SmsFilmOutput`:** jobb, typ (bild/video), format, variant, bredd, höjd, längd och fil (`MediaAsset`). `output_asset` på jobbet behålls och pekar på första filen, så befintliga sidor och SMS-filmens slutkoppling fungerar som förut.
- **Migrering av slutmallar:** en datamigrering fyller `varden` för varje gammalt slutmallsjobb med dagens standardvärden plus det som sparats i `form`, sätter `mall_version = 1` och skapar en `SmsFilmOutput` för befintlig fil. Reglaget `mall` döps om till `portal`, eftersom ordet "mall" nu betyder något annat.
- **Storleksgräns:** `OUTPUT_MAX_BYTES` (120 MB) och gränsen i `media.py` (80 MB) ersätts av en enda konstant på 80 MB, så att renderaren och uppladdningen har samma gräns.

### Säkra zoner

En varumärkesfil, `library/brand/zoner.json`, anger zonerna per format, i procent av bilden. För 9:16 gäller topp 14 %, botten 35 %, sidor 6 % och höger 14 %. För 4:5 gäller egna, mindre marginaler. En mall kan ha namngivna undantag i `mall.json`, t.ex. `"bannamn": {"botten": 1600}`, så att banans namn får ligga nere till vänster. Kontrollen och `?zoner=1` läser samma fil.

### Drive

```text
CONTENT/
  01 Publicerat/
    golfare-i-stad/
      golfare-i-stad_linkoping_a_4x5_v01.jpg
      golfare-i-stad_linkoping_a_4x5_v02.jpg
    slutmallar/
  02 Källmaterial/
  03 Arkiv/
```

- CONTENT skapas en gång för hand av Jonas. Dess mapp-id sparas som miljövariabel på Render.
- n8n-flödet tar emot mapp-id och filnamn och ger en uppladdnings-URL tillbaka. Det vägrar alla mappar som inte ligger under CONTENT, och det kan bara skapa filer. Det kan inte ändra, flytta eller radera något.
- **Filen går aldrig genom n8n.** n8n får bara en liten textförfrågan (mapp-id och filnamn, under 1 kB) och svarar med en uppladdnings-URL. Sedan skickar servern själva bilden eller filmen direkt till Google. n8n:s databas på Railway rör aldrig filen. Flödet sparas med `saveDataSuccessExecution=none`, `saveManualExecutions=false` och `saveExecutionProgress=false`, så lyckade körningar lämnar inget spår alls. Bara misslyckade körningar sparas, och de innehåller bara den lilla texten. Inställningarna läses tillbaka efter att flödet skapats.
- **Kontrolleras före steg 5:** att uppladdnings-URL:en från n8n fungerar för servern utan egen Google-inloggning. Det testas med en liten testfil innan Godkänn-knappen byggs. Fungerar det inte är reservplanen att servern laddar upp själv med det befintliga tjänstekontot, fortfarande utan att filen går via n8n.
- Versionsnumret räknas fram i databasen när filen godkänns (se Driftsäkerhet). Godkänns samma bild igen blir den `v02`. Ingen fil skrivs över.
- Godkännandet sparas i `engine/review` med Drive-länken, så dashboarden visar att filen är publicerad.
- **Inget återkommande godkännande.** Uppladdningen använder n8n:s befintliga Google-koppling ("Google account"), samma som flödet "CE – Ny fil i Drive → Discord". Den kopplingen har körts var 5:e minut sedan 2026-10-28 utan ett enda fel, så den löper inte ut varje vecka. Ingen ny inloggning, ingen testläges-app och ingen förnyelse var 7:e dag behövs.

### Verktyg för nya mallar

- **`python library/tools/ny_mall.py work/<film> <mall-id>`** skapar mallmappen, kopierar sidan och resurserna, skriver ett utkast till `mall.json` utifrån värdena i filmens `film.json` och lägger till `"mall"` i `LIBRARY.json`.
- **`python library/tools/build_catalog.py --check`** stoppar om `mall.json` inte följer schemat, om ett reglage aldrig läses av sidan, om KLAR saknas, om samma `t` ger olika bilder eller om text hamnar utanför säker zon.
- **`node library/templates/<mall>/render.mjs --lokal`** renderar lokalt med samma skelett som molnet.
- Skillen `/film` får ett avsnitt "Gör en film till en mall" som beskriver de tre stegen.

## Alternativ som vägdes

### Alternativ A: En gemensam renderare för alla mallar

*   **Fördelar**: All renderingskod finns på ett ställe. En rättning i
    renderaren gäller direkt för alla mallar.
*   **Nackdelar**: Slutmallen är en video med animerad logga, och Golfare i
    stad är en stillbild med foto, etikett och banskylt. En renderare som ska
    klara båda behöver specialfall för varje mall, och de specialfallen växer
    för varje ny mall.
*   **Varför det valdes bort**: Vi valde ett delat skelett
    (`render-bas.mjs`) som sköter det som är lika i alla mallar: starta
    webbläsaren, vänta på KLAR, ta bilder, koda med ffmpeg, ladda upp. Varje
    mall behåller sin egen `render.mjs` för det som skiljer.

### Alternativ B: Bara en delad fil med gränsvärden

*   **Fördelar**: Minsta möjliga ändring. Tar bort dagens tre kopior av
    gränserna i `spec.py`, `slutmall.html` och `render.mjs`.
*   **Nackdelar**: Ger inget generiskt formulär. Varje ny mall kräver
    fortfarande en egen vy, ett eget formulär och egen validering i Django.
*   **Varför det valdes bort**: Målet är att en ny mall ska kunna läggas till
    utan kod i dashboarden. `mall.json` innehåller gränserna och dessutom
    reglage, format och utdata, så samma fil löser båda problemen.

### Alternativ C: Färdigt formulärbibliotek som läser JSON Schema

*   **Fördelar**: Ett beprövat bibliotek bygger formuläret, och JSON Schema
    är en känd standard för validering.
*   **Nackdelar**: Våra reglage är speciella: bild med fokuspunkt, text där
    `*ord*` blir guldmarkerat och standardvärden som beror på ett annat val
    (till exempel skak som beror på effekt). Biblioteket klarar inte dem utan
    lika mycket egen kod som att bygga formuläret själva. Det blir också ett
    nytt beroende i dashboarden.
*   **Varför det valdes bort**: Vi bygger ett litet eget formulär som läser
    `mall.json` och har ett fast antal reglagetyper.

### Alternativ D: Remotion som motor

*   **Fördelar**: Remotion är byggt för video i React och har bra verktyg för
    förhandsvisning och rendering.
*   **Nackdelar**: Båda mallarna vi har i dag är byggda i HTML och renderas
    med Playwright och ffmpeg, och det fungerar. Att byta motor betyder att
    skriva om dem och bygga en ny worker. Remotion kräver också licens för
    företag över en viss storlek.
*   **Varför det valdes bort**: Bytet ger inget för de här mallarna. Sidkontraktet
    (`window.PARAMS`, `KLAR`, `frame(t)`) hindrar inte att en enskild mall
    senare byggs på annat sätt, så länge den följer kontraktet.

### Alternativ E: Ny jobbtabell (`TemplateJob`)

*   **Fördelar**: Ren början utan gamla fält, och mallar hålls helt isär från
    SMS-filmer.
*   **Nackdelar**: SMS-filmer använder slutmallar som avslutning i dag. En ny
    tabell bryter den kopplingen, och kön, dagsgränsen, granskningen och
    versionerna måste byggas om eller dubbleras.
*   **Varför det valdes bort**: Det är säkrare att lägga till fält i
    `SmsFilmJob` (mall_id, mall_version, varden, render_commit) och lägga
    filerna i en ny tabell `SmsFilmOutput`.

### Alternativ F: En fil per format eller variant som eget jobb

*   **Fördelar**: Enkel modell: ett jobb ger en fil. Ett fel i ett format
    stoppar inte de andra.
*   **Nackdelar**: Varje jobb kostar ungefär en minut i GitHub Actions bara
    för att starta. En stad i två format och tre varianter blir sex jobb, och
    dagsgränsen på 30 jobb tar slut efter fem städer.
*   **Varför det valdes bort**: Ett jobb loopar över utdata × format och
    sparar varje fil som en rad i `SmsFilmOutput`. Om en fil misslyckas syns
    det på just den raden.

### Alternativ G: Egen Google-inloggning i appen (`drive.file`)

*   **Fördelar**: Med `drive.file` ser appen bara filer den själv skapat, så
    den kan inte läsa eller ändra presentkortsfilen.
*   **Nackdelar**: Ett nytt lösenord att sköta. Den nya Google-appen skulle
    börja i testläge, där inloggningen löper ut efter 7 dagar tills appen
    granskats av Google. (Det gäller bara det här bortvalda alternativet, inte
    den valda vägen via n8n.) Inloggningsrutan kan inte
    visas i dashboardens ram. Presentkortsfilen blir inte säkrare totalt,
    eftersom n8n:s inloggning med full åtkomst finns kvar. Appen ser inte
    heller mappar eller klipp som Jonas lägger in för hand.
*   **Varför det valdes bort**: Vi använder den befintliga vägen via n8n
    (`scripts/drive_upload.py`), där filen går direkt till Google. Skyddet
    ligger i n8n-flödet: det får bara skapa filer, och bara under
    CONTENT-mappen.

### Alternativ H: Bildbank först

*   **Fördelar**: Jonas väljer bild ur en lista med klubbar i stället för att
    ladda upp. Klubbens namn kan fyllas i automatiskt.
*   **Nackdelar**: Kräver import av cirka 360 klubbars bilder till R2,
    metadata per klubb och ett sökbart väljargränssnitt innan första mallen
    kan användas.
*   **Varför det valdes bort**: Golfare i stad kan starta med ett
    uppladdningsfält och ett fokusreglage. Banken kan läggas till senare som
    en ny reglagetyp utan att mallarna ändras.

### Alternativ I: Delade JS-byggstenar direkt (etikett, banskylt, logga)

*   **Fördelar**: Gul etikett med ÅÄÖ-fix, banskylt med plats-ikon och logga
    skrivs en gång och ser likadana ut i alla mallar.
*   **Nackdelar**: Med bara en mall som använder dem vet vi inte vilka delar
    som verkligen är gemensamma. En ändring i en delad byggsten kan tyst
    ändra utseendet i alla mallar, även i redan godkända.
*   **Varför det valdes bort**: Byggstenar lyfts ut först när en andra mall
    behöver samma sak. Eftersom varje jobb sparar `render_commit` går en
    gammal mall alltid att rendera om exakt som förut.

## Icke-funktionella krav

### Säkerhet och skydd av Drive

- **Gifted-filerna rörs aldrig.** Mappen GIFTED och presentkortsfilen som delas med getgifted.com ligger utanför CONTENT. Flödet i n8n kan bara skapa filer, och bara i mappar under CONTENT. Det kan inte läsa, ändra, flytta, dela eller radera något, varken i CONTENT eller någon annanstans.
- **Mapp-id kontrolleras två gånger.** Servern skickar bara mapp-id som den själv har räknat fram under CONTENT-id:t (en miljövariabel på Render). n8n-flödet kontrollerar sedan att målmappen ligger under CONTENT innan det svarar. Ett okänt mapp-id ger fel, och ingen fil skapas.
- **Inga filer genom n8n.** n8n tar bara emot mapp-id och filnamn. Bilder och filmer går direkt från servern till Google. Flödet sparas med `saveDataSuccessExecution=none`, `saveManualExecutions=false` och `saveExecutionProgress=false`, och inställningarna läses tillbaka efter att flödet skapats. n8n-databasen på Railway växer därför inte av uppladdningarna.
- **Inget återkommande godkännande.** Inloggningen mot Google är den som redan finns i n8n och som har gått var 5:e minut sedan 2026-10-28 utan fel. Ingen ny Google-app, ingen testläge-inloggning och inget att godkänna var 7:e dag.
- **Inga foton i git.** Repot är publikt. Bakgrundsbilder och klipp ligger i R2 eller lokalt i `work/`, aldrig i `library/`. `build_catalog.py --check` stoppar en mall som pekar på en bildfil i repot.
- **Hemligheter ligger på Render.** CONTENT-id, n8n-adressen och dess nyckel är miljövariabler. De skrivs aldrig i `mall.json`, i loggar eller i jobbets `varden`.
- **Bara inloggade får skapa och godkänna.** Mallsidorna och Godkänn-knappen ligger bakom samma inloggning som resten av dashboarden.

### Prestanda och gränser

- **Kön har samma tak som i dag:** högst 3 aktiva jobb och 30 jobb per dygn. En kampanjkörning (till exempel 10 städer i 2 format) räknas som ett jobb med flera utdatafiler, inte som 20 jobb.
- **Väntetid.** En bild tar ungefär 1–2 minuter från klick till färdig fil, eftersom GitHub Actions behöver ungefär en minut för att starta. Förhandsvisningen i dashboarden visas direkt i webbläsaren, utan att vänta på renderingen.
- **Filstorlek.** Varje utdatafil får vara högst 80 MB, den gräns som `media.py` redan har. Renderaren har 120 MB som yttre gräns; den lägre gränsen gäller. En film som blir större stoppas med ett tydligt fel i stället för att laddas upp.
- **Sidan måste bli klar inom 15 sekunder.** Svarar mallsidan inte med KLAR i tid avbryts jobbet med felet "Mallen laddade inte", och vilken mall och vilka värden det gällde sparas.

### Driftsäkerhet

- **Misslyckad Drive-uppladdning går att göra om.** Filen ligger kvar i R2. Jobbet visar "Uppladdning misslyckades" och en knapp för att försöka igen. Ett nytt försök skapar ingen dubblett: servern kontrollerar först om filen redan finns i målmappen.
- **Versionsnummer krockar inte.** Numret i filnamnet (`v01`, `v02` …) räknas fram i databasen när filen godkänns, inte i Drive. Två godkännanden samtidigt kan inte få samma nummer.
- **Gamla jobb fungerar efter flytten.** Ett slutmallsjobb skapat före flytten öppnas, visas och kan köras om med samma resultat (se CUJ 4).

### Felsökning

- **Status syns i dashboarden.** Varje jobb visar steget det står i (köad, renderar, klar, uppladdad, fel) och ett felmeddelande på vanlig svenska.
- **Varje fil går att spåra.** Varje utdatafil sparar mall, mallversion, värden och `render_commit` (den kodversion som renderade den). En fil i Drive går därför att återskapa eller felsöka i efterhand.
- **n8n sparar bara misslyckade körningar,** och de innehåller bara mapp-id och filnamn.

### Utrullning och återgång

- **Ordning.** Slutmallarna flyttas först till den nya strukturen och kontrolleras mot de gamla. Först därefter byggs Golfare-mallen och sist Godkänn och Drive.
- **Migreringen fyller i nya fält** (`mall_id`, `mall_version`, `varden`) för befintliga jobb. Den ändrar inga befintliga värden och kan backas.
- **Återgång.** Varje jobb renderas med den kod som gällde när det skapades (`render_commit`). En trasig ändring i en mall påverkar därför bara nya jobb, och en ändring backas genom att PR:en återställs.
- **Allt går via PR.** `main` är produktion på Render. Ingen ändring går direkt till `main`.

### Underhåll

- **En sanning per mall.** Gränser och standardvärden finns bara i `mall.json`. Dagens tre kopior (i `spec.py`, `slutmall.html` och `render.mjs`) tas bort.
- **Fel upptäcks före produktion.** `build_catalog.py --check` körs i testerna och stoppar en mall vars `mall.json` saknar fält, har värden utanför gränserna eller saknar en sida som uppfyller sidkontraktet.
- **En ny mall rör ingen gemensam kod.** Att lägga till en mall betyder en ny mapp under `library/templates/`. Django, formuläret och kön behöver inte ändras.

## Detaljerad plan

Arbetet delas i fem byggsteg. Varje steg blir en egen PR mot `main` och ska vara färdigt och kontrollerat innan nästa börjar. Ett sjätte steg listar sådant som kan byggas senare.

### Filer som skapas eller ändras

**Nya filer**

| Fil | Vad den gör |
| :--- | :--- |
| `library/templates/_mall/mall.schema.json` | JSON-schemat för `mall/v1`. Används av Django, `build_catalog.py --check` och `ny_mall.py`. |
| `library/templates/_mall/render-bas.mjs` | Det gemensamma skelettet: starta Playwright, sätt PARAMS, vänta på KLAR (högst 15 s), anropa `frame(t)`, skriv JPG/PNG eller skicka bildrutor till ffmpeg, läs `window.INFO`. |
| `library/templates/_mall/zoner.js` | Ritar säkra zoner när adressen har `?zoner=1` och räknar ut om text går utanför. Läses av alla mallsidor. |
| `library/brand/zoner.json` | Säkra zoner per format i procent. |
| `library/templates/golfkuponger-slutmallar/mall.json` | Slutmallarnas reglage och gränser, flyttade från `spec.py`. |
| `library/templates/golfkuponger-golfare-i-stad/` | `mall.json`, `golfare.html`, `render.mjs`, `LIBRARY.json` och `README.md`. |
| `library/tools/ny_mall.py` | Gör en film i `work/` till en mallmapp. |
| `engine/smsfilm/mallar.py` | Läser alla `mall.json`, validerar värden mot gränserna och fyller i standardvärden per format. Ersätter de delar av `spec.py` som handlar om slutmallar. |
| `engine/review/drive.py` | Ber n8n om en uppladdnings-URL, skickar filen till Google, kontrollerar dubbletter och sparar Drive-länken. |
| `engine/migrations/00NN_mallmotor.py` | Nya fält, ny tabell och datamigreringen av gamla slutmallsjobb. |
| `engine/tests/test_mallar.py`, `test_drive.py` | Tester för läsning och validering av mallar, migreringen, flera utdatafiler och Drive-flödet (med n8n och Google ersatta av testsvar). |

**Ändrade filer**

| Fil | Ändring |
| :--- | :--- |
| `engine/smsfilm/models.py` | `SmsFilmJob` får `mall_id`, `mall_version`, `varden`, `render_commit`. Ny modell `SmsFilmOutput`. |
| `engine/smsfilm/spec.py` | Slutmallarnas gränser tas bort. SMS-filmens egna gränser blir kvar. |
| `engine/smsfilm/views.py` | En generisk vy för alla mallar: lista, formulär, förhandsvisning, rendera, godkänn. Den gamla slutmallsvyn pekar dit. |
| `engine/smsfilm/service.py` | `dispatch()` skickar mall-id, värden och `render_commit` till workflowen. |
| `engine/smsfilm/worker_api.py` | Tar emot flera filer per jobb och skapar en `SmsFilmOutput` per fil. |
| `engine/media.py` | En gemensam konstant `MAX_OUTPUT_BYTES = 80 MB`. `OUTPUT_MAX_BYTES` tas bort. |
| `engine/review/…` | Godkännande med kampanjval, versionsräknare i databasen och knappen "Försök igen". |
| `templates/engine/mall_form.html` (ny) och `sms_film.html` | Formuläret ritas från `mall.json`. "Fler inställningar" fälls ihop. Förhandsvisningen är en iframe som får värdena via `postMessage`. |
| `library/templates/golfkuponger-slutmallar/slutmall.html`, `render.mjs`, `LIBRARY.json` | Följer sidkontraktet och använder `render-bas.mjs`. Gränserna i sidan och skriptet tas bort. |
| `library/templates/imessage-samtal/dashboard-worker.mjs` | Loopar över `utdata × format` och laddar upp en fil i taget. |
| `.github/workflows/sms-film-render.yml` | Checkar ut `render_commit` i stället för `main`. |
| `library/tools/build_catalog.py` | Ny flagga `--check` (se Verktyg för nya mallar). |
| `skills/film/SKILL.md` | Nytt avsnitt "Gör en film till en mall". |

**Utanför repot**

- **n8n:** ett nytt flöde "CE – Uppladdnings-URL till CONTENT". Det skapas i steg 5 enligt lagringspolicyn och läses tillbaka efteråt.
- **Render:** miljövariablerna `DRIVE_CONTENT_ID`, `N8N_UPLOAD_URL` och `N8N_UPLOAD_KEY`.
- **Drive:** Jonas skapar mappen CONTENT med undermapparna `01 Publicerat`, `02 Källmaterial` och `03 Arkiv`. Ingen kod skapar eller ändrar något utanför CONTENT.

### Byggsteg

**Steg 1: Mallformatet och renderingsskelettet**

- Skapa `mall.schema.json`, `zoner.json`, `zoner.js` och `render-bas.mjs`.
- Lägg till `--check` i `build_catalog.py`.
- **Klart när:** `build_catalog.py --check` godkänner en liten testmall i `engine/tests/fixtures/` och stoppar fyra trasiga varianter av den (fel i schemat, saknad KLAR, olika bild för samma `t`, text utanför säker zon). Inget i dashboarden ändras ännu.

**Steg 2: Slutmallarna flyttas till den nya strukturen**

- Skriv `mall.json` för slutmallarna. Låt `slutmall.html` och `render.mjs` följa sidkontraktet.
- Behåll de gamla gränserna i `spec.py` tills steg 3, så att dashboarden fungerar under tiden.
- **Klart när:** fem befintliga slutmallsjobb (olika portaler, effekter och format) renderas lokalt med `--lokal` och jämförs bildruta för bildruta mot de filer som redan ligger i R2. Skillnaden ska vara högst 1 % av pixlarna per bildruta, och ingen bildruta får sakna text eller logga. Jämförelsebilderna sparas i `work/mallmotor-jamforelse/` och visas för Jonas.

**Steg 3: Datamodellen och det generiska formuläret**

- Nya fält, `SmsFilmOutput`, migreringen och `mallar.py`.
- Den generiska vyn och formuläret. Slutmallarna visas nu genom den.
- `dashboard-worker.mjs` och workflowen hanterar flera filer och `render_commit`.
- Ta bort slutmallarnas gränser i `spec.py`, `slutmall.html` och `render.mjs`.
- **Klart när:**
  - alla tester går igenom, även de gamla för SMS-filmen,
  - migreringen körs fram och tillbaka på en kopia av produktionsdatabasen utan att något befintligt värde ändras,
  - en slutmall skapas i förhandsvisningen (preview_start) och renderas till både 9:16 och 4:5 i samma jobb, och båda filerna syns i dashboarden,
  - ett gammalt slutmallsjobb öppnas och renderas om med samma resultat (CUJ 4).

**Steg 4: Mallen Golfare i stad**

- `ny_mall.py` skrivs först och provas på den befintliga filmen i `work/`, så att verktyget testas på riktigt.
- Mallen byggs med reglagen i listan nedan.
- **Klart när:** Jonas gör en Golfare-bild för en ny stad i dashboarden och får 4:5 och 9:16 utan att röra koden. Bilden jämförs bredvid originalet (Drive-filen 1bI-8MMpdoMveBpzvJV4MchkqXFJ-Jf7p). `--check` godkänner mallen, och `?zoner=1` visar att etikett, bannamn och logga ligger inom säkra zoner.

**Steg 5: Godkänn och Drive**

1. **Först en kontroll, innan någon kod skrivs.** n8n-flödet skapas och anropas med en testfil på några kB till en testmapp under CONTENT. Det ska visa att uppladdnings-URL:en fungerar för servern utan egen Google-inloggning. Fungerar det inte används reservplanen med det befintliga tjänstekontot, och Jonas får veta det innan något mer byggs.
2. Flödets inställningar läses tillbaka: `saveDataSuccessExecution=none`, `saveManualExecutions=false`, `saveExecutionProgress=false`.
3. `drive.py`, kampanjval, versionsräknaren och "Försök igen".
- **Klart när:**
  - en godkänd fil hamnar i `CONTENT/01 Publicerat/<kampanj>/` med rätt namn och ett Discord-kort med länk,
  - ett andra godkännande av samma bild ger `v02`,
  - ett anrop med ett mapp-id utanför CONTENT stoppas både av servern och av n8n, och ingen fil skapas,
  - en avbruten uppladdning som görs om ger ingen dubblett,
  - n8n:s körningslista visar inga sparade lyckade körningar,
  - GIFTED-mappen och presentkortsfilerna har oförändrat "senast ändrad" efter testet.

**Steg 6: Senare, inte i denna design**

Sparade stilar (förinställningar per mall), kampanjkörning för många städer i ett klick, A/B-varianter och notisen till Nicholas när nytt material läggs i `02 Källmaterial`. Var och en kan byggas ovanpå mallformatet utan att ändra det.

### Reglage för Golfare i stad

**Syns direkt**

| Reglage | Typ | Kommentar |
| :--- | :--- | :--- |
| Bakgrundsbild | bild | Väljs ur bildbanken i R2 (banfoton per klubb). |
| Fokuspunkt och zoom | tal, per format | Egen standard för 4:5 och 9:16, så att samma foto beskärs rätt i båda. |
| Etikettens text | text | Till exempel "Golfare i Linköping?". |
| Bannamn | text | Visas med plats-ikonen nere till vänster. |
| Etikettens storlek | tal | Gränser i `mall.json`. |
| Bannamnets storlek | tal | |
| Mellanrum | tal | Avståndet mellan etikettens rader och till bannamnet. |
| Loggans storlek | tal | |
| Typsnitt | typsnitt | Varumärkets typsnitt som standard, några godkända alternativ. |

**Fler inställningar (fälls ihop)**

| Reglage | Typ |
| :--- | :--- |
| Etikettens färg och textfärg | färg |
| Toning över bilden (styrka och riktning) | tal, val |
| Etikettens läge (höjd i bilden) | tal |
| Loggans läge | val |

Den gula etikettens höjning för Å, Ä och Ö (prickarna ska täckas) sköts av sidan själv och är inget reglage.

### Kontroll av helheten

- **Tester:** `.venv/Scripts/python.exe manage.py test engine --settings=engine.test_settings` efter varje steg.
- **Mallkontroll:** `python library/tools/build_catalog.py --check` i testerna, så att en trasig mall stoppas före `main`.
- **Lokal rendering:** `node library/templates/<mall>/render.mjs --lokal` för varje mall och format.
- **Dashboarden:** formulär, förhandsvisning och godkännande provas i webbläsaren via preview_start, med skärmbild till Jonas.
- **n8n:** inställningarna läses tillbaka efter att flödet skapats och efter varje ändring.
- **Drive:** efter steg 5 kontrolleras att inga filer utanför CONTENT har ändrats.
- **Dokumentation:** när steg 5 är i produktion uppdateras kunskapsnoden i Notion (gren 9), och det manuella Drive-beslutet från 2026-10-28 markeras som Ersatt.

--------------------------------------------------------------------------------

*Drafted with EGM*
