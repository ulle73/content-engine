# Mallmotor för Content Engine

* **Författare:** Claude (för Jonas)
* **Datum:** 2026-11-18
* **Status:** Brainstorm klar, granskad av sex oberoende granskare. Inget är byggt.

## Översikt

Målet är att det innehåll vi gör i Claude Code ska gå att göra i dashboarden, som mallar.
Ett exempel är bilden "Golfare i Linköping" i 4:5.
I mallen ska Jonas kunna styra bakgrund, etikett, bannamn, storlekar, mellanrum, loggstorlek, typsnitt och liknande.
Han ska se resultatet direkt i en förhandsvisning, på samma sätt som för slutmallar under "Generera video".
Det som godkänns ska hamna i Google Drive i en ny mapp, CONTENT.
Presentkortsfilerna som delas med Gifted får inte påverkas.

Det viktigaste kravet är långsiktigt.
När vi gör något nytt i Claude Code som Jonas gillar ska det vara mycket enkelt att göra det till en mall med reglage i dashboarden.

## Analys

Granskarna läste koden och hittade fem saker som förslaget måste lösa. Alla fem pekade på samma ställen.

1. **"En gemensam renderare" passar inte våra mallar.**
   - Slutmallen lägger svinglogga-filmen ovanpå bilden med ffmpeg.
   - Golfare i stad gör mycket mer:
     - räknar fram region och antal klubbar;
     - beskär fotot;
     - kontrollerar säkra zoner;
     - jämför stillbilden med filmens sista bildruta;
     - lägger musiken på rätt takt.
   - Ungefär hälften av biblioteket bygger dessutom på HyperFrames, som fungerar på ett annat sätt.

   **Slutsats:** varje mall behåller sitt eget `render.mjs`. Det delade är "runt omkring": att hämta jobbet, ladda ner bilder, ladda upp resultatet och kontrollera det. Slutmallen fungerar redan så i dag.

2. **Att flytta slutmallarna kan ändra hur gamla jobb ser ut.**
   - Ett sparat jobb har bara de reglage som skiljer sig från standardvärdet.
   - Ändras ett standardvärde ändras alltså alla gamla jobb när de öppnas eller renderas igen.
   - Reglaget "skak" har ett standardvärde som beror på vald effekt.

   **Slutsats:** varje jobb sparar alla värden, plus vilken mall och vilken version av mallen det gjordes med. Gamla jobb fylls i en gång vid flytten.

3. **SMS-filmer pekar på sina slutmallar.**
   - SMS-filmer hittar sitt slut via slutmallens jobb-id och via `kind="slutmall"`.
   - Det hänger ihop på ett tiotal ställen i koden.

   **Slutsats:** befintliga jobb och deras id:n behålls. Vi lägger bara till nya fält, så att allt gammalt fortsätter fungera.

4. **Kedjan tar bara emot en video per jobb.**
   - En stillbild (JPG) avvisas i dag.
   - En Golfare-annons ger flera filer: stillbild och film, i två format.

   **Slutsats:** ett jobb får kunna ha flera färdiga filer, och stillbild blir en vanlig filtyp.

5. **Sidorna pratar olika "språk".**
   - Slutmallen tar sina värden ur adressraden.
   - Golfare-filmen får dem som ett färdigt objekt.
   - Signalerna för att sidan är färdig att fotograferas heter olika saker.

   **Slutsats:** vi skriver ner ett enda kontrakt (beskrivet under Viktiga beslut, punkt 2) som varje mallsida följer.

Granskarna gjorde också dessa mindre fynd:

- **Förhandsvisning och rendering kan köra olika kod.**
  - Förhandsvisningen körs på den version som Render har publicerat.
  - Renderingen hämtar det som ligger på `main` just då.
  - **Lösning:** jobbet sparar exakt vilken version som användes.
- **En befintlig bugg ger onödiga omförsök.**
  - Kedjan godtar filer upp till 120 MB, men lagringen stoppar vid 80 MB.
  - En fil på 90 MB försöker därför om och om igen utan att lyckas.
  - **Lösning:** rättas i samma veva.
- **Drive-delen finns delvis redan.**
  - `scripts/drive_upload.py` laddar upp till Drive via n8n. n8n lämnar bara ut en uppladdningslänk och filen går direkt till Google, inte genom webhooken.
  - Godkänn-knapp, versioner och Discord-kort finns redan i `engine/review`.
  - **Följd:** vi behöver ingen ny Google-inloggning i appen.
- **Den verkliga risken för presentkortsfilen** är n8n:s befintliga Google-inloggning, som troligen ser hela Drive. En ny inloggning i appen skulle inte minska den risken, bara lägga till en till.
- **Dagens gränser stoppar större körningar.**
  - Max 3 jobb åt gången och 30 per dag.
  - En kampanj med 20 städer i två format slår i taket.

## Mål och icke-mål

**Mål:**
- Mallar för bild och video i dashboarden, med reglage, förhandsvisning och rendering.
- Slutmallar och Golfare i stad som de två första mallarna.
- Ett skrivet mallkontrakt: en fil som beskriver reglagen och en sida som följer kontraktet.
- Verktyg som gör det enkelt att göra en film i `work/` till en mall:
  - ett kommando som skapar mallmappen;
  - en kontroll som säger vad som saknas;
  - en lokal provrendering som fungerar exakt som i molnet.
- En Godkänn-knapp som sparar filen i Drive under CONTENT och postar i Discord.
- Ett tydligt skydd för Gifted- och presentkortsfilerna.

**Icke-mål (inte nu):**
- Att bygga eller ändra mallar inifrån dashboarden. Mallar byggs i Claude Code.
- Att flytta SMS-filmen från HyperFrames.
- Att publicera i Meta. Byrån laddar upp under 2026.
- Bildbank med alla klubbfoton. Först räcker uppladdning i formuläret.
- Sparade stilar, A/B och massproduktion av många städer på en gång. "Duplicera jobb" täcker sparade stilar tills vidare.
- Att flytta eller röra befintliga filer i Drive (VIDEOS, GOLFKUPONGER, GIFTED).

## Alternativ som vägdes

| Alternativ | Varför vi valde bort det |
| --- | --- |
| En gemensam renderare för alla mallar | Passar varken slutmallen eller Golfare i stad (se Analys, punkt 1). |
| Bara en delad fil med gränsvärden | Tar bort dubbletterna men ger inget generiskt formulär. Varje ny mall skulle fortfarande kräva kod i dashboarden. |
| Färdigt formulärbibliotek som läser JSON Schema | Klarar inte våra specialreglage utan lika mycket egen kod: bild med fokuspunkt, `*guld*`-markering i text och standardvärden som beror på annat val. |
| Remotion som motor | Vi har redan två fungerande mallar i HTML och Playwright. Att byta motor ger inget för de här mallarna. |
| Ny jobbtabell (`TemplateJob`) | Bryter kopplingen från SMS-filmer till slutmallar. Det är säkrare att lägga till fält i befintlig tabell. |
| En fil per format eller variant som eget jobb | Varje jobb kostar ungefär en minut i GitHub Actions bara för att starta. 30 jobb per dag tar slut fort. |
| Egen Google-inloggning i appen (`drive.file`) | Ger ett nytt lösenord att sköta: inloggningen löper ut efter 7 dagar i testläge och kan inte visas i dashboardens ram. Den gör inte presentkortsfilen säkrare, eftersom n8n:s inloggning finns kvar. Den ser inte heller mappar eller klipp som läggs in för hand. |
| Bildbank först | Golfare kan starta med en uppladdning och ett fokusreglage. Banken är billig att lägga till senare. |
| Delade JS-byggstenar direkt (etikett, pin, logga) | De lyfts ut först när en andra mall använder dem. Annars kan en ändring tyst ändra alla mallar. |

## Viktiga beslut och etapper

Jonas sa "välj du". De här besluten är mina, och kan ändras.

### 1. Mallmappen

Varje mall ligger i `library/templates/<mall>/` med tre delar:

- **`mall.json`** beskriver mallen:
  - id och version;
  - reglagen, med typ, gränser, standardvärde, grupp och om reglaget visas direkt eller under "Fler inställningar";
  - format (`9x16`, `4x5`);
  - vilka filer jobbet ger.

  Filen har formatet `mall/v1`. `LIBRARY.json` pekar på den och `build_catalog --check` kontrollerar den.
- **Sidan** (HTML) följer kontraktet i beslut 2.
- **`render.mjs`** tar emot jobbet och returnerar en lista över färdiga filer.

### 2. Kontraktet för sidan

| Del | Vad den gör |
| --- | --- |
| `window.PARAMS` | Alla värden, kontrollerade och ifyllda av Django. |
| `window.KLAR` | Signal att sidan är redo, med en tidsgräns. |
| `window.frame(t)` | Ritar läget vid tiden `t`. |
| `window.INFO` | Längd, varningar och vid vilken tid stillbilden tas. |

Python kontrollerar värdena. Sidan begränsar dem bara som extra skydd. Det tar bort dagens tre kopior av gränsvärdena.

### 3. Jobben

- Befintlig jobbtabell behålls. Nya fält:
  - mall-id;
  - mallversion;
  - alla värden;
  - vilken kodversion som renderade.
- En ny tabell för färdiga filer: typ, format, variant, bredd och höjd, längd.
- Gamla slutmallsjobb fylls i med alla värden en gång.
- Reglaget `mall` (Alla, Epassi …) döps om till `portal`.

### 4. Golfare i stad i dashboarden

- **Första steget:** stillbild i 4:5 och 9:16, med fotouppladdning och fokusreglage.
- **Sedan:** film. Musik och slutscen flyttas då till R2, eftersom de inte finns i molnet.
- Foton läggs aldrig i git, eftersom repot är publikt.

### 5. Godkänn och Drive

- **Godkänn-knappen:**
  - skapar en godkänd post i `engine/review`;
  - laddar upp filen via `scripts/drive_upload.py` till `CONTENT/01 Publicerat/<kampanj>/`;
  - postar i Discord.
- **Mappstruktur:**
  - `CONTENT/01 Publicerat` — godkända filer;
  - `CONTENT/02 Källmaterial` — klipp som läggs in för hand; n8n meddelar Discord så att Nicholas ser nytt material;
  - `CONTENT/03 Arkiv`.
- **Filnamn:** `<kampanj>_<stad>_<variant>_<format>_v<NN>`. Versionsnumret räknas automatiskt.
- **Skydd för presentkortsfilerna:**
  - n8n-flödet tar bara emot mapp-id:n som ligger under CONTENT;
  - det skapar bara nya filer och ändrar eller raderar aldrig;
  - Gifted- och presentkortsfilerna rörs aldrig.
- **Kontroll före bygget:** vilken behörighet n8n:s Google-inloggning har.
- **Separat flagga:** filen `presentkortkoder_med_batch2.xlsx` i VIDEOS/GOLFKUPONGER kan öppnas av alla med länken. Den ingår inte i det här arbetet. Jonas bör stänga länkdelningen.
- **Gammalt beslut ersätts:** beslutet från 2026-10-28 (Jonas lägger filer i VIDEOS för hand) markeras som Ersatt i Notion när det nya fungerar.

### 6. "Superenkelt" att göra en ny mall

Det här är kärnan, och den byggs tidigt:

- **Ett kommando** som gör en film i `work/<film>` till en mallmapp, med `mall.json` och en sidstomme.
- **En kontroll** som säger:
  - om ett reglage aldrig används;
  - om `KLAR`-signalen saknas;
  - om `frame(t)` inte ger samma bild två gånger.
- **En lokal provrendering** som gör exakt som molnet.
- **Visning av säkra zoner:** `?zoner=1` i förhandsvisningen.
- **Mallar hittas automatiskt.** Ingen ny kod behövs i dashboarden eller i GitHub-flödet för en ny mall.
- **En ny punkt i skillen `/film`:** "Gör filmen till en mall".

### 7. Säkra zoner och läsregel

- Zonerna skrivs som en tabell per format i en varumärkesfil, med namngivna undantag. Bannamnet får till exempel ligga ner till y 1600.
- Renderingen kontrollerar dem och anger för varje regel om den bara varnar eller stoppar.

### Byggordning

1. Skriv `mall.json` på papper för både slutmallar och Golfare, för att bevisa att formatet räcker.
2. Slutmallar styrs av `mall.json`:
   - formuläret i dashboarden byggs från filen;
   - nya fält i jobbtabellen;
   - gamla jobb fylls i;
   - kodversionen låses per jobb;
   - 80/120 MB-buggen rättas.
3. Stillbilder och flera filer per jobb. Golfare som stillbild. Verktygen från beslut 6.
4. Golfare som film.
5. Godkänn, Drive CONTENT och Discord.
6. Senare: bildbank, sparade stilar, massproduktion och notis för klippmappen.

### Öppna frågor till designdokumentet

- Exakt vilka av Golfares cirka 20 inställningar som visas direkt, under "Fler inställningar" eller inte alls.
- Om 30 jobb per dag ska höjas för mallar.
- Vilken behörighet n8n:s Google-inloggning har. Kontrolleras före steg 5.
