# Steg 9 – Implementation Readiness

**Mål:** `docs/designs/mallmotor.md`, DetailedRange (rad 365–slut, "Detaljerad plan")
**Granskare:** egm-implementation-readiness (R), egm-codebase-details (C), egm-style (T). Ingen dokumentstandard för stil. Granskarna hade ingen åtkomst till Notion.

## Genomförbarhet (egm-implementation-readiness)

**Omdöme: Inte redo för implementering.** Planen delar upp arbetet i rimliga steg med tydliga "Klart när", men lämnar flera designbeslut åt den som bygger, och några påståenden stämmer inte med koden. Två Blocker (hur `render_commit` fungerar, kampanjmappen i Drive) och ett tiotal Major-luckor i API-kontrakt, datamodell och migrering.

| # | Allvar | Rader | Fynd | Förslag |
|---|---|---|---|---|
| R1 | Blocker | 394, 400–401, 429 | Hur `render_commit` fungerar står inte. `dispatch()` skickar bara job_id mot `GITHUB_DISPATCH_REF=main`. Med `SMS_FILM_MAX_JOBS: '3'` tar en körning andra köade jobb med andra commits. En gammal commit har gammal `dashboard-worker.mjs`. Gamla jobb saknar commit. Källan i Django (RENDER_GIT_COMMIT) anges inte. | Bestäm: workflow-input, filtrering per commit i arbetaren, utcheckning av bara mallen, värde för gamla jobb, miljövariabel som källa. |
| R2 | Blocker | 383, 407, 409, 445–451 | Det står inte hur `01 Publicerat/<kampanj>/` hittas eller skapas. Servern har ingen Drive-åtkomst, n8n "får bara skapa", men förfaderskontrollen kräver att `parents` läses och en ny kampanj kräver en ny mapp. | Säg vem som skapar mappen, var id:t sparas och n8n-algoritmen. |
| R3 | Major | 407–408, 446 | n8n-kontraktet saknas. Det finns redan `drive-uppladdning.workflow.ts`, `content-engine-drive-session`, headern `x-gk-drive` och `GK_DRIVE_UPLOAD_URL/SECRET`; planen inför i stället `N8N_UPLOAD_URL/KEY`. Befintligt flöde har `saveDataErrorExecution: 'none'` eftersom headern bär nyckeln. | Återanvänd eller kopiera flödet, skriv ut anrop och svar, använd befintliga variabelnamn, error=none. |
| R4 | Major | 383, 452 | Dubblettkontrollen kräver listning i Drive. | Återuppta sparad session (giltig cirka en vecka) eller spara fil-id i databasen, eller lägg till ett sökanrop. |
| R5 | Major | 397, 383 | `engine/review/…` är vagt. `Review` är byggd för video. Saknas: modell och fält för godkännandet, villkor för versionsräknaren, varifrån kampanj, slug, stad och variant kommer, och Discord-anropet. | T.ex. `Publicering(output FK, kampanj, version, drive_file_id, status)` + UniqueConstraint + select_for_update. |
| R6 | Major | 394–395, 400, 169 mot 279–281 | Arbetarprotokollet för flera filer saknas. Felmodellen motsäger sig själv. `complete()` tar bara video. `kind` (KINDS, max_length=10) definieras inte. Generisk payload saknas, liksom hur bildparametrar når `image_asset_ids`. | Exempel på payload och API, en felmodell, ett `kind`-värde eller `mall_id` i stället. |
| R7 | Major | 391, 434 | 9:16 och 4:5 i samma jobb: `_slutmall_outro()` använder `output_asset`, som pekar på första filen. | SMS-filmen slår upp `SmsFilmOutput(format="9x16", typ="video")`; ändra `finished_slutmallar` och serialiseringen. |
| R8 | Major | 384, 427, 433 | Datamigreringen är tvetydig: `skak` beror på `SLUTMALL_SKAK`, oklart om `mall.json` läses eller värden fryses, `mall_id` anges inte, `mall`→`portal` oklart, inget bakåtsteg. Nästa migrering: 0045. | Skriv framåt- och bakåtfunktion med frysta standardvärden, `mall_id="golfkuponger-slutmallar"`, rör inte `form`. |
| R9 | Major | 419–423 | `main` är trasig mellan steg 2 och 3: sidkontraktet ändras men Django och arbetaren anropar fortfarande `--mall/--stil` och skickar `s_`-parametrar. | Behåll en adapter i steg 2 eller slå ihop steg 2 och 3. |
| R10 | Major | 402, 416–417, 490 | `--check` finns redan i `build_catalog.py`. Webbläsarkontroller kräver Node och Playwright, som `ci.yml` saknar. Fixturens sökväg anges inte. | Utöka befintlig flagga och säg var webbläsarkontrollerna körs. |
| R11 | Major | 385, 417 | `engine/tests/` skulle skugga `engine/tests.py`; repots mönster är `engine/test_*.py`. | `engine/test_mallar.py`, `engine/test_drive.py`, `engine/fixtures/mallar/`. |
| R12 | Major | 401 | Sparse checkout saknar `_mall/`, `library/brand` och `golfare-i-stad`. | Checka ut hela `library/templates` och `library/brand`; ersätt hårdkodade `SLUTMALL_RENDER`. |
| R13 | Major | 439, 466–483 | Bildbanken motsäger Icke-mål. Reglagen saknar nycklar, standardvärden, min/max, `val`-alternativ och typsnitt. `film.json` saknas i `work/golfare-i-stad` (där finns `film.html`, `rendera.mjs`, `slutscen.mjs`). | Uppladdningsfält, full reglagetabell, rätt källa för `ny_mall.py`. |
| R14 | Major | 393, 398 | Saknas: URL:er (`engine/urls.py`), JSON för rendera och godkänn, vitlista (`SLUTMALL_FILE_RE`) och `postMessage`-formatet, som krockar med att `PARAMS` sätts innan sidans skript körs. | Lista vägar och payloads, generisk vitlista, definiera meddelandet. |
| R15 | Major | 396, 178 | `OUTPUT_MAX_BYTES` finns i `service.py` och `worker_api.py`, inte i `media.py`. `describe_file` stoppar bilder över 8 MB. | Lägg båda filerna i fillistan, säg var konstanten ligger, kontrollera 8 MB-gränsen. |
| R16 | Major | 375–378, 182 | Innehållet i `mall.schema.json` och `zoner.json` saknas; enheterna är oklara (`"botten": 1600`); 4:5-värden saknas. | Schema eller fullt exempel plus 4:5-siffror. |
| R17 | Major | 376, 158 | `render-bas.mjs` hanterar inte ljud, men slutmallen har swing-loggans ljud. | Deklarera ljud i `mall.json` eller `INFO.ljud` och mixa med ffmpeg. |
| R18 | Nit | 136, 399 | Oklart på vilken nivå `"mall"` ligger i `LIBRARY.json`. | Ange nivån och lägg till validering. |
| R19 | Nit | 423 | Jämförelsen i steg 2: verktyg, tröskel och vilka fem jobb anges inte. | Skript och kommando. |
| R20 | Nit | 58–62 | Öppna frågor kvar trots status "Godkänd för review". | Stäng eller markera. |

Kontrollerat i koden: `engine/smsfilm/{service,spec,worker_api,models}.py`, `engine/media.py`, `engine/review/models.py`, `.github/workflows/{sms-film-render,ci}.yml`, `scripts/n8n/{drive-uppladdning,drive-notis}.workflow.ts`, `scripts/drive_upload.py`, `library/tools/build_catalog.py`, `library/templates/golfkuponger-slutmallar/LIBRARY.json`.

## Kodbas (egm-codebase-details)

**Omdöme: Underkänd.** Sju Blocker. Planen beskriver sådant som redan finns som om det vore nytt (mappen för Golfare-mallen och flaggan `--check`), pekar på fel fil för en konstant och saknar ett protokoll för flera filer per jobb. `render_commit` fungerar inte med en arbetare som tar 3 jobb åt gången. Drive-delen kräver Google-åtkomst som servern inte har, och det finns ingen datamodell för godkännanden. Planen återanvänder också för lite av det som redan finns: `safezones.js`, `pw.mjs`, `drive_upload.py` och n8n-flödet.

| # | Allvar | Rader | Fynd | Förslag |
|---|---|---|---|---|
| C1 | Blocker | 380, 439–441 | `library/templates/golfkuponger-golfare-i-stad/` finns redan, med `film.html`, `rendera.mjs`, `slutscen.mjs`, `annonser/*.json` och en `LIBRARY.json` med 2 verifierade poster. Det finns ingen `work/golfare*`. | Märk mappen som Ändras. Säg vad som ersätts och vad som behålls, vilken post som får `"mall"` och vilken källa `ny_mall.py` testas mot. |
| C2 | Blocker | 395, 400, 427–429 | Protokoll för flera filer saknas. `service.complete()` avvisar allt som inte är video och sätter done vid första uppladdningen. `worker_api.output` tar en enda fil. `processJob` avkodar MP4. | Lista förväntade utdata i `worker_payload`, ett POST per fil med typ, format och variant, plus ett avslutande anrop. Gör det idempotent som `engine/motion/outputs.save_output` (samma lease och sha256). Lägg `service.complete` i fillistan. |
| C3 | Blocker | 394, 401, 429 | Utcheckning av `render_commit` krockar med koden. `dispatch` skickar bara job_id med ref=main. Arbetaren tar upp till 3 jobb och `claim()` väljer vilket som helst. Inget läser `RENDER_GIT_COMMIT`. Gamla jobb har ingen commit. Gammal arbetarkod skulle prata med ny `worker_api`. | Lägg till workflow-input plus checkout-ref, och antingen ett jobb per körning eller claim med samma commit. Ange källan för commit och en regel för tom commit. |
| C4 | Blocker | 383, 397, 445–454 | Drive går inte att bygga som det står. Servern har ingen Google-inloggning, n8n "får bara skapa filer" och förfaderskontrollen saknas. | Låt n8n hämta eller skapa kampanjmappen under en fast förälder och kontrollera föräldrakedjan. Återuppta via databasen: `upload_url` gäller cirka en vecka; återuppta med `PUT Content-Range: bytes */storlek`. |
| C5 | Blocker | 383, 397, 447 | Datamodellen för godkännande saknas. `Review` kräver video, dess version hör till föräldrakedjan, det finns ingen kampanjmodell, och stad och variant har ingen källa. | En modell `Publicering` med fälten output, kampanj-slug, stad, variant, format, version, drive-id, länk, `upload_url` och status, plus UniqueConstraint, `select_for_update` och slugregler. |
| C6 | Blocker | 402, 416, 490 | `--check` finns redan i `build_catalog.py` och är ren Python. Sidkontrollerna kräver Node och Chrome, som jobbet `test` i `ci.yml` saknar. Det är oklart på vilken nivå `"mall"` ligger i `LIBRARY.json`. | Utöka `--check` med validering av `mall.json`. Lägg sidkontrollerna i ett eget skript och ett eget CI-jobb. Ladda tester med importlib, som `test_recipes.py` gör. |
| C7 | Blocker | 396 | `OUTPUT_MAX_BYTES` ligger i `engine/smsfilm/service.py:32` och används i `service.py:150,229` och `worker_api.py:120`, med texten "120 MB". `media.py` har bara siffran 80 MB skriven direkt i koden. `store_asset` stoppar redan vid 80 MB, bilder vid 8 MB. | Rätta hänvisningen och lägg båda filerna i fillistan. |
| C8 | Major | 384, 427, 433 | Migreringen säger emot sig själv. `mall`→`portal` bryter `worker_payload`, `views.py:47` och `test_smsfilm.py`. `skak` beror på `effekt` (`SLUTMALL_SKAK`). Gamla formulär saknar format. | Frysta standardvärden via `slutmall_default(nyckel, effekt)`, format 9x16, en bakåtfunktion, `0045_mallmotor.py`, rör inte `form`. |
| C9 | Major | 391, 434 | `_slutmall_outro` läser `output_asset` och `slutmall_format(job.form)`. Det går sönder när det finns flera format. | Välj den `SmsFilmOutput` som har format 9x16. Uppdatera `_slutmall_outro`, `outro_asset_id`, `worker_api.asset_bytes`, `finished_slutmallar` och serialiseringen. |
| C10 | Major | 401 | Sparse checkout listar bara `imessage-samtal` och `golfkuponger-slutmallar`. Det säger emot CUJ 3. | Lägg till `library/templates` och `library/brand`. |
| C11 | Major | 377–378, 415 | Säkra zoner finns redan i `edit-renderer/src/safezones.js` (9:16: 14/35/6/14 %, 4:5: 5/7/6/6 %, `checkSafeZones`). `slutmall.html` har `?zoner=1` och fasta pixelvärden (269, 1240, 778). `qa.mjs` använder andra värden (x 65–929, y 270–1250). | Gör `zoner.json` till enda källan, eller lyft ut `safezones.js`. Ange vilka fasta värden som tas bort. |
| C12 | Major | 376, 415 | `render.mjs` och `rendera.mjs` använder `.claude/skills/animate/tools/pw.mjs`, och `framehash.mjs` jämför redan pixlar. I dag skickas värden i URL:en (`s_<nyckel>`, `mall`, `r1`) och renderaren väntar 30 s på `INFO`. Golfares `film.html` använder löftet `window.klar` och `frame(null)` som stillbild. | Bygg `render-bas` på `pw.mjs` och använd `framehash`. Fasa ut URL-parametrarna, även `smUrl` i `sms_film.html`. Bestäm regeln för stillbilden. Motivera 15 s mot dagens 30 s. |
| C13 | Major | 393, 398 | Det finns ingen separat vy för slutmallar. Den är en gren i `_sms_film` (`views.py:44–49`). `slutmall_preview` har fasta `SLUTMALL_DIR` och `SLUTMALL_FILE_RE`, CSP frame-ancestors och ett undantag för X-Frame-Options. Sidan bäddas in via `sms_film_embed`. `postMessage` kontrollerar inte avsändarens ursprung. | Gör `slutmall_preview` generisk som `<mall>/<fil>` med en vitlista. Behåll CSP. Namnge URL:erna (`engine:sms_film_slutmall`, som används i `sms_film.html:576`). |
| C14 | Major | 383, 407–408, 445 | `drive_upload.py` och `drive-uppladdning.workflow.ts` gör redan detta (`{mapp, namn, mime, storlek}` → `upload_url`, i drift sedan 2026-11-05). Planen inför `N8N_UPLOAD_*` i stället för `GK_DRIVE_UPLOAD_URL/SECRET`. `drive_upload.py` anropar `sys.exit` och kan inte importeras. | Bygg ut det befintliga flödet. Bryt ut `request_session` och `put_file` som funktioner. Behåll variabelnamnen. Steg 5.1 behöver bara testa att Render når Google. |
| C15 | Major | 446, 493 | Det befintliga flödet har `saveDataErrorExecution: 'none'` eftersom headern bär nyckeln. Planen sparar misslyckade körningar, vilket skulle lägga nyckeln i n8n:s databas. | Sätt `saveDataErrorExecution=none` och skicka bara felkoder. |
| C16 | Major | 449 | `discord.card()` är ett granskningskort: det kräver en `Review`, har knapparna Godkänn/Nej och en `.mp4`-bilaga. Flödet "CE – Ny fil i Drive → Discord" kan ge dubbla kort. | Använd `discord.post(payload, company)` med ett nytt kort, eller Drive-flödet. Håll CONTENT utanför de bevakade mapparna. |
| C17 | Major | 466 | Bildbanken säger emot Icke-mål (rad 53) och alternativ H. | Ladda upp via `spec._Images`, `image_asset_ids`, listan `assets` och `worker_api.asset_bytes`. `safeJoin` tar bara emot `assets/upload/<uuid>.<ext>`. |
| C18 | Major | 382, 392, 430 | `mall.json` kan inte uttrycka standardvärden som beror på andra värden (`skak` beror på `effekt`). | `standard_per: {"effekt": {...}}` |
| C19 | Major | 385, 417, 432 | Ett paket `engine/tests/` skulle skugga `engine/tests.py`. `test_smsfilm.py` saknas i fillistan. Testfallen är vaga. | `engine/test_mallar.py`, `engine/test_drive.py`, fixturer utanför `engine/tests`, namngivna testfall. |
| C20 | Nit | 489 | `engine.test_settings` använder SQLite, medan CI använder `postgres_test_settings`. `skip_locked` och versionskontrollen går inte att verifiera på SQLite. | Kör steg 3 och 5 med `engine.postgres_test_settings`. |
| C21 | Nit | 375 | Schemabiblioteket namnges inte. `jsonschema>=4.23` finns redan i requirements, och det finns ett mönster för schemaexport i `scripts/export-motion-schema.py`. | Ange jsonschema och dialekt, eller återanvänd exportmönstret. |
| C22 | Nit | 384 | Numret `00NN` är inte bestämt. | `0045_mallmotor.py` (den senaste är `0044_sms_film_kind.py`). |

Kontrollerat i koden: `engine/smsfilm/{service,worker_api,spec,views}.py`, `dashboard-worker.mjs`, `sms-film-render.yml`, `build_catalog.py`, `golfkuponger-golfare-i-stad/`, `edit-renderer/src/safezones.js`, `pw.mjs`, `drive_upload.py`, `drive-uppladdning.workflow.ts`, `engine/review/{discord,service}.py`, `engine/motion/outputs.py`.

## Stil (egm-style)

**Omdöme:** Språket är sakligt och kort, utan överdrifter eller säljande ton. Problemen gäller precision: några begrepp är odefinierade eller krockar med andra delar av dokumentet, och några "Klart när"-krav går inte att bocka av. Rad 466 (bildbanken) säger emot Icke-mål. Verbformen växlar mellan stegen, och några engelska ord står oförklarade.

| # | Allvar | Rader | Fynd | Förslag |
|---|---|---|---|---|
| T1 | Blocker | 466 (mot 53) | "Väljs ur bildbanken i R2" säger emot Icke-mål på rad 53, där uppladdning i formuläret räcker. | Skriv "Laddas upp i formuläret". |
| T2 | Major | 423, 435 (mot 41, 88) | Steg 2 tillåter högst 1 % pixelskillnad, medan steg 3 och CUJ 4 kräver "samma bild". Det står inte vad som räknas som en avvikande pixel. | Definiera "samma bild" en gång och använd begreppet överallt. |
| T3 | Major | 434, 492 | "förhandsvisningen (preview_start)" krockar med förhandsvisningen i iframen (rad 398). | "provas lokalt med Claude Codes verktyg preview_start". Reservera "förhandsvisning" för iframen. |
| T4 | Major | 441 | "Bilden jämförs bredvid originalet" anger inte vem som bedömer eller vad som ska stämma. | "Jonas godkänner att typsnitt, placering och färger stämmer med originalet." |
| T5 | Major | 407 | "enligt lagringspolicyn" definieras inte. | Hänvisa till inställningarna under Driftsäkerhet. |
| T6 | Major | 396 | `MAX_OUTPUT_BYTES` och `OUTPUT_MAX_BYTES` skiljer sig bara i ordföljd, och det står inte vad konstanten ersätter. | Ange filen och vad som händer med gränsen på 120 MB. |
| T7 | Major | 397 | `engine/review/…` är ingen fil. | Lista filerna. |
| T8 | Major | 474, 483 | "några godkända alternativ" (typsnitt) och "val" (loggans läge) räknar inte upp alternativen. | Lista dem, eller skriv "listas i `mall.json`". |
| T9 | Major | 417 (mot 208, 362) | "Klart när" i steg 1 räknar upp fyra trasiga varianter, men kontrollen ska stoppa fler fall. | En trasig variant per fall. |
| T10 | Major | 409, 445 | "Jonas skapar mappen CONTENT" saknar tidpunkt. | "Före steg 5 skapar Jonas …". |
| T11 | Nit | 367, 456 | Planen säger fem steg men innehåller ett "Steg 6". | Döp om till "Senare (ingår inte)". |
| T12 | Nit | 413–447 | Verbformen och listtypen växlar mellan stegen. | Imperativ och samma listtyp i alla steg. |
| T13 | Nit | 398 | `mall_form.html` står under Ändrade filer men är ny. | Flytta den till Nya filer. |
| T14 | Nit | 380 | Kolumnen "Vad den gör" räknar upp filer. | Beskriv vad den gör och lista filerna efteråt. |
| T15 | Nit | 394, 400, 401, 417 | Engelska lånord, och "flöde" används både för n8n och GitHub. | "Flöde" bara för n8n och svenska verb. |
| T16 | Nit | 407, 446, 493, 327 | Att n8n-inställningarna "läses tillbaka" står fyra gånger. | Beskriv det en gång. |
| T17 | Nit | 449 | "med rätt namn" går inte att kontrollera. | Hänvisa till namnregeln. |
| T18 | Nit | 454 mot 325 | "presentkortsfilerna" mot "presentkortsfilen". | Samma form. |
| T19 | Nit | 439, 445 | Utfyllnad och dubbla uttryck. | Stryk. |
| T20 | Nit | 485 | Det är oklart om ÅÄÖ-höjningen ska täcka prickarna eller ge plats för dem. | "Etiketten blir högre så att prickarna ryms." |
| T21 | Nit | 470, 472, 480 | Gränsnoten står på en rad men gäller alla, "Mellanrum" är tvetydigt, och det framgår inte vems textfärg som avses. | Förtydliga. |
| T22 | Nit | 489–490 | Två olika Python-tolkar. | Använd samma tolk. |
| T23 | Nit | 494 mot 454 | Drive-kontrollen står två gånger. | Behåll den i steg 5. |
| T24 | Nit | 495 | Notion-noden och beslutet från 2026-10-28 går inte att hitta. | Ange sidans namn eller länk. |
| T25 | Nit | 458 | "utan att ändra det" är oprövat. | Stryk eller mildra. |
