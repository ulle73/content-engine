# Steg 7 – Kritisk granskning

**Mål:** `docs/designs/mallmotor.md`, FeatureRange rad 1–364
**Granskare:** egm-design och egm-structural (standard: feature-spec-standard.md) samt egm-style (det finns ingen stilstandard, så den följde bara sin persona). Ingen av granskarna hade åtkomst till Notion.

## Design (D)

| # | Allvar | Rader | Fynd | Förslag |
|---|---|---|---|---|
| D1 | Blocker | 117, 171, 356 (34, 46, 175, 355) | `render_commit` sparas per jobb, men utcheckningen sker en gång per körning. `dashboard-worker.mjs:285-286` tar upp till 3 jobb per körning (`SMS_FILM_MAX_JOBS`), och `service.recover()` startar om köade jobb. En gammal commit har ett gammalt workerprotokoll. Det står inte varifrån värdet kommer. Migrerade jobb saknar värdet. | Skicka commit som input och låt workern bara ta jobb med matchande commit (ref måste vara gren eller tagg, inte SHA), versionera protokollet eller checka bara ut mallmappen på jobbets commit. `render_commit` = `RENDER_GIT_COMMIT`. Ange vad jobb utan commit renderas med. |
| D2 | Blocker | 125–126, 198, 201, 325–326, 342 | Godkänn kräver tre läsningar i Drive som ingen får göra: räkna fram mapp-id, kontrollera att mappen ligger under CONTENT, dubblettkontrollen. Det står inte vem som skapar kampanjmappen. | Kampanjmappar skapas för hand eller av ett n8n-steg begränsat till 01 Publicerat; id:t sparas i databasen. Dubblettskydd via databasen (sessions-URL + fil-id, återuppta sessionen). Skriv om rad 325. |
| D3 | Major | 199, 327, 350 | Misslyckade körningar sparar webhookens header med nyckeln. Befintligt flöde (`drive-uppladdning.workflow.ts:12, 120-121`) har `saveDataErrorExecution: 'none'` just därför. | Använd `none` och larma via `errorWorkflow`. Rätta raderna. |
| D4 | Major | 36, 62, 200, 294–295 | "CE – Uppladdning till Drive (Claude)" (`drive_upload.py:3-10`) gör redan detta. Det gamla flödet tar emot vilket mapp-id som helst (bara regex, rad 47) med samma inloggning, så CONTENT-skyddet gäller bara det nya flödet. | Skriv om flödet återanvänds eller ett nytt byggs. Säkerhetspåståenden ska gälla "det nya flödet". Ta ställning till det gamla. |
| D5 | Major | 18, 43, 82, 363 | `sms-film-render.yml:42-46` checkar ut mallmappar en och en; en ny mall checkas inte ut. Beroenden installeras i workflowen. | Checka ut hela `library/templates/`. Inga egna npm-beroenden per mall, eller ange dem i `mall.json` och kontrollera med `--check`. |
| D6 | Major | 156 | `postMessage` är asynkront och kan inte sätta PARAMS före sidans skript. Dagens förhandsvisning skickar värden i adressen och laddar om (`slutmall.html:72`, `sms_film.html:624`). | Sidan väntar på meddelande/promise och ritar om, eller värden i adressen. Kontrollera origin. |
| D7 | Major | 150, 156, 161, 361 | En fristående sida via `file://` kan inte hämta `mall.json`; att kopiera in värden bryter "en sanning per mall". | Öppna via lokal server, eller byggsteg som skriver in standardvärden och kontrolleras av `--check`. |
| D8 | Major | 88, 142, 175 | Formuläret byggs från dagens `mall.json`; gamla jobb kan få andra värden eller avvisas. Regel för hur `mall.json` får ändras saknas. "Duplicera jobb" odefinierat. | Spara kopia av `mall.json` per jobb, eller kräv mappning när versionen höjs och låt `--check` stoppa icke bakåtkompatibla ändringar. |
| D9 | Major | 44, 76, 128, 192 | Filnamnet bygger på fält som saknas (variant, stad för slutmallar). Regel för filnamn och nyckel för versionsräknaren saknas. | Fältet `filnamn` i `mall.json`, regel (Linköping → linkoping), nyckel (kampanj, stad, variant, format). |
| D10 | Major | 168–169 mot 279–281 | Helt-jobb-fel mot fel per fil. Oklart om uppladdade filer behålls och vad nytt försök gör. | Välj en modell och beskriv nytt försök. |
| D11 | Major | 335 mot 54 | Tio städer som ett jobb motsäger icke-målet och datamodellen. | Stryk exemplet; räkna kvoten som en stad med N format. |
| D12 | Major | 125–126, 199, 348 | Det står inte var uppladdningen körs. 80 MB från R2 till Google i webbanropet riskerar gunicorns tidsgräns och minne. | Bakgrundsjobb med strömmande överföring, kopplat till status och "Försök igen". |
| D13 | Major | 70, 159, 208 | CUJ 1 lovar zonkontroll, men `--check` körs bara med testvärden; reglagen kan flytta text utanför zonen och ger bara varning. | Bestäm stopp eller varning; anpassa CUJ 1. |
| D14 | Major | 182 | Procent mot `"botten": 1600`; sidor/höger tvetydigt; 4:5 saknas. | En enhet, fyra kanter för båda formaten, vad ett undantag ersätter. |
| D15 | Nit | 178, 337 | 80 MB gäller redan (`store_asset` → `describe_file`, `media.py:45`). `OUTPUT_MAX_BYTES` i `service.py:32`. | Skriv att 80 MB gäller och att 120 MB städas bort. |
| D16 | Nit | 177, 355 | `mall` → `portal` ändrar sparade värden; `render_commit` och `SmsFilmOutput` saknas på rad 355. | Rätta; nämn omvänd migrering. |
| D17 | Nit | 41, 88, 344 | "Samma bild" mot 1 % pixelskillnad. | Definiera "samma". |
| D18 | Nit | 208, 362 | Renderkontroller kräver Node, Playwright, Chrome och typsnitt som `ci.yml:86` saknar. | Ange vilket CI-steg som kör dem. |

_Utanför området:_ rad 466 ("bildbanken i R2") motsäger icke-målen; tas upp i steg 9.

## Struktur (S)

| # | Allvar | Rader | Fynd | Förslag |
|---|---|---|---|---|
| S1 | Major | 31–34, 321–363 | Det finns ingen sektion om risker och åtgärder. Designens egna risker nämns aldrig som risker, till exempel att hela Gifted-skyddet vilar på n8n-flödets logik eftersom n8n:s inloggning har full åtkomst (292), omrendering mot gamla commits och hur exakt migreringen blir. | Lägg till H2 "Risker och åtgärder" före "Icke-funktionella krav", som en tabell: Risk, Konsekvens, Åtgärd, Kvarvarande risk. |
| S2 | Major | 178 mot 337 | 80 MB (rad 178) mot 120 MB som yttre gräns (rad 337). | Behåll rad 178 och stryk andra meningen på rad 337. |
| S3 | Major | 335 mot 54, 277–278 | "10 städer × 2 format som ett jobb" motsäger icke-målen, alt F (ett jobb per stad) och datamodellen (en uppsättning `varden` per jobb). | Skriv om till en stad i 2 format. |
| S4 | Major | 329, 207 | `--check` ska stoppa mallar som pekar på bildfiler i repot, men slutmallen har `assets/logo-final.png` och `portal-*`. `ny_mall.py` kopierar dessutom resurser in i `library/`. | Skilj varumärkesresurser (loggor, portalbilder – tillåtna) från foton och klipp (förbjudna); ange regeln, t.ex. tillåtna mappar eller storleksgräns. |
| S5 | Major | 342 mot 325, 200 | Dubblettkontrollen kräver att någon kan läsa Drive, men varken servern eller flödet kan det. | Kontrollera i databasen: spara Drive-fil-id efter lyckad uppladdning och använd en idempotensnyckel per godkännande. |
| S6 | Major | 171, 175, 177, 355–356, 88 | `render_commit` för migrerade jobb är odefinierat. En omrendering på en commit från före flytten känner inte till `mall.json`/`varden`. | Bestäm värdet för migrerade jobb och hur "samma bild" verifieras. |
| S7 | Major | 44, 76, 122, 176, 272–278 mot 140–148 | "Variant" används (filnamn, `SmsFilmOutput`, alt F) men definieras aldrig. | Definiera fältet och hur bokstaven sätts, eller stryk det. |
| S8 | Major | 62 mot 292, 203, 200 | Öppna frågan om n8n:s Google-behörighet besvaras redan på rad 292 ("full åtkomst"). Två olika kontroller ska båda göras "före steg 5". | Stäng frågan, flytta konsekvensen till riskdelen, slå ihop kontrollerna. |
| S9 | Major | 156, 110 | Regel 1 (PARAMS före sidans skript) kan inte uppfyllas i förhandsvisningen, där värdena kommer via `postMessage` efter laddning. | Dela regeln: vid rendering sätts PARAMS före skripten; i förhandsvisningen lyssnar sidan på `message` och ritar om. |
| S10 | Major | 182 | Zoner: procent blandas med `"botten": 1600`; "sidor 6 %" och "höger 14 %" överlappar; 4:5-värden saknas. | En enhet, vänster/höger separat, alla 4:5-värden i en tabell. |
| S11 | Major | 177 mot 355 | Omdöpningen `mall` → `portal` mot "ändrar inga befintliga värden". | Skriv att `form` lämnas orört och att `portal` bara finns i `varden` – eller behåll namnet. |
| S12 | Nit | 45, 198–203, 325–328, 350 | Drive-skyddet står på tre ställen och har glidit isär ("ändra, flytta, radera" mot "läsa, ändra, flytta, dela, radera"). | En bindande lista under "Säkerhet och skydd av Drive"; hänvisa dit. |
| S13 | Nit | 60, 62, 200 | "Steg 5" pekar på den detaljerade planen; utrullningen (354) har onumrerade faser. | Numrera faserna eller skriv "Godkänn och Drive-steget". |
| S14 | Nit | 90–94 mot 56 | CUJ 5 är ett icke-mål men står bland användarflödena. | Flytta till "Framtida flöden" eller Icke-mål. |
| S15 | Nit | 82, 208, 362 | Vad `--check` kontrollerar räknas upp tre gånger, olika varje gång; renderkontroller kräver Playwright och kan inte köras "i testerna". | En samlad lista; ange var varje kontroll körs. |
| S16 | Nit | 3–5, 33–34, 175–210, 216–319, 289–291 | Blandade listmarkörer (`*`/`-`), fetstil med kolon olika, hårdradbrytning bara i alternativen. | Enhetlig formatering. |
| S17 | Nit | 4 | "Godkänd för review" kan läsas som att dokumentet är godkänt. | "Utkast – klar för granskning". |

## Stil (W)

| # | Allvar | Rader | Fynd | Förslag |
|---|---|---|---|---|
| W1 | Major | 178, 337 | 120 MB mot 80 MB motsäger varandra. | "Högst 80 MB, samma gräns i renderare och uppladdning." |
| W2 | Major | 45, 62, 198, 203, 292, 325, 328, 342 | Vad n8n får göra i Drive motsäger sig själv; rad 342 (dubblettkontroll) kräver läsrätt. | Skilj "inloggningen" från "flödet"; lista flödets handlingar på ett ställe; gör rad 62 till en riktig fråga. |
| W3 | Major | 177, 355 | Migreringen "ändrar inga värden" men byter `mall` → `portal`; tre fält på 355 mot fyra på 175; `render_commit` saknas. | Rätta och räkna upp samma fält. |
| W4 | Major | 12, 27, 40, 54, 70, 335 | Omfånget är oklart (film eller inte för Golfare); exemplet på 335 bryter mot icke-målen. | Säg uttryckligen vad v1 levererar. |
| W5 | Major | 182 | Zonenheter blandas; sidor mot höger; 4:5 vagt. | Se S10. |
| W6 | Major | 43, 171, 199, 203, 254, 257, 268, 319, 325, 363 | Absoluta eller obelagda påståenden ("exakt", "inget spår alls", "rörs aldrig", "Django behöver inte ändras" mot rad 308). | Skriv som krav, eller som fakta med källa. |
| W7 | Major | flera | Upprepningar: tre kopior, Gifted-skyddet, n8n-flaggorna, återkommande godkännande, `render_commit`, storleksgränsen, 15 s-gränsen. | Säg varje regel en gång och hänvisa. |
| W8 | Major | flera | Fackord för en ägare som inte är utvecklare (CUJ, `main`, Render, `KLAR`, "backas", n8n-flaggnamn, "Workflowen", "loopar", "Skillen", "worker", "checkar ut"). | Vardagliga ord utanför Teknisk plan. |
| W9 | Major | flera | Olika namn på samma sak (Golfare i stad-varianter; "kontrollen" i två betydelser; "Mallen slutmall"; presentkortsfilen/-filerna; dag/dygn). | Ett namn per sak. |
| W10 | Nit | flera | Fyllnadsord. | Stryk. |
| W11 | Nit | 289–290 | Försvarande parentes om ett bortvalt alternativ. | Stryk. |
| W12 | Nit | alternativen | "Varför det valdes bort" säger vad som valdes i stället, inte varför. | Skriv skälet. |
| W13 | Nit | 4 | "Godkänd för review". | Se S17. |
| W14 | Nit | 216–319 | Hårda radbrytningar; blandade `*` och `-`. | Se S16. |
| W15 | Nit | 62 | Öppna frågan är inte formulerad som en fråga. | Se W2. |
