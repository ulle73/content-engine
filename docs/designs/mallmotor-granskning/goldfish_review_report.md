# Goldfish Annotated Review Report

**Target:** `docs/designs/mallmotor.md` (`full file`)

*Underlag: `consolidated_review_report.md` (K1–K8, M1–M17, N1–N3). Allvarlighetsgraden är oförändrad: Blocker → High, Major → Medium, Nit → Low. Radnumren gäller den ändrade filen som den ser ut 2026-11-19.*

**Sammanfattning:** 28 fynd. 24 PROPOSE FIX, 1 ESCALATE (K2, Drive-mapparna), 3 DECLINE (nits), 0 CONTEST.

## Prioritized Findings & AI Suggestions

### [Issue 1] [`egm-implementation-readiness`] - Severity: High
* **Affected Scope:** [Lines 394-429](docs/designs/mallmotor.md#L394-L429) (Detaljerad plan: Rendera igen)
* **Discrepancy Description:** Planen vill checka ut exakt den commit som ett jobb skapades med. Men `dispatch` skickar bara jobbets id och kör alltid `main`, arbetaren tar upp till 3 jobb åt gången via `claim()`, och gamla jobb har ingen sparad commit.
* **Rationale:** Det går inte att bygga utan att arbetaren skrivs om. Utcheckning per jobb skapar också problemen i C3.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:*** Koden (`service.dispatch`, `claim()`) visar att körningen alltid sker på `main`. Det som behövs för att rendera igen är värdena, inte koden.
* ***Proposed Edit:***
  * **Location:** rad 394, 401 och 429.
  * **Change:** Ersätt med: "Alla värden sparas i `varden`. `render_commit` sparas bara för spårning. 'Rendera igen' betyder dagens kod med de sparade värdena." Stryk utcheckning per commit och fältet `mall_version`.

### [Issue 2] [`egm-codebase-details`] - Severity: High
* **Affected Scope:** [Lines 445-454](docs/designs/mallmotor.md#L445-L454) (Detaljerad plan: Drive), även rad 44, 128, 197–199 och 383
* **Discrepancy Description:** Drive-flödet går inte att bygga som det står. Servern har ingen Google-inloggning. n8n får bara skapa filer, inte läsa mappar. Kontrollen av föräldramappar saknar verktyg, och dubbelskyddet förutsätter läsåtkomst till Drive.
* **Rationale:** Det här är skyddet för Gifted-filerna, så det måste stämma innan något byggs.
* ***AI Suggestion:*** ESCALATE
* ***Justification:*** Den tekniska lösningen är klar: n8n laddar upp i en fast mapp vars id ligger i flödet, så varken servern eller användaren kan välja en annan mapp. Dubblettskyddet ligger i databasen (`upload_url`, Drive-filens id). Ett avbrutet försök tas upp igen via `upload_url`, som gäller i cirka en vecka. Men hur mapparna ska se ut är Jonas val och kan inte avgöras ur koden: (a) en platt mapp `01 Publicerat` med kampanjen först i filnamnet, eller (b) en undermapp per kampanj som n8n skapar under den fasta mappen.
* ***Proposed Edit:***
  * **Location:** rad 445–454, plus 44, 128, 197–199 och 383.
  * **Change:** Skrivs när Jonas har valt (a) eller (b). Oavsett val ersätts kontrollen av föräldramappar och läsåtkomsten med "fast mapp-id i n8n-flödet + dubblettskydd i databasen".

### [Issue 3] [`egm-codebase-details`] - Severity: High
* **Affected Scope:** [Lines 383-397](docs/designs/mallmotor.md#L383-L397) (Detaljerad plan: Godkänn), även rad 447
* **Discrepancy Description:** Godkännandet har ingen datamodell. `Review` kräver en video och hör till en annan kedja.
* **Rationale:** Utan en egen modell finns ingen plats för version, Drive-id eller status, och två klick kan ge två uppladdningar.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:*** Fälten i `Review` visar att modellen är knuten till video.
* ***Proposed Edit:***
  * **Location:** rad 383, 397 och 447.
  * **Change:** Lägg till: "Ny modell `Publicering`: utdata, kampanj, stad, variant, format, version, Drive-id, länk, `upload_url` och status. Unikhetsregel på (kampanj, stad, variant, format, version). Radlås med `select_for_update` vid godkännande. Slugs: små bokstäver, å/ä→a, ö→o, mellanslag→bindestreck, bara [a-z0-9-]."

### [Issue 4] [`egm-codebase-details`] - Severity: High
* **Affected Scope:** [Lines 395-429](docs/designs/mallmotor.md#L395-L429) (Detaljerad plan: Utdata), även rad 169
* **Discrepancy Description:** Planen vill ha flera filer per jobb, men `service.complete()` och `worker_api.output` tar emot en enda video. Det saknas ett protokoll.
* **Rationale:** Golfare-mallen ger två JPG per jobb, så det här krävs redan för den första mallen.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:*** Signaturerna i `service.complete()` och `worker_api.output` tar en fil.
* ***Proposed Edit:***
  * **Location:** rad 169, 395, 400 och 427–429.
  * **Change:** Lägg till: "`worker_payload` listar de filer som väntas. Arbetaren gör ett POST-anrop per fil med typ, format och variant. Ett avslutande anrop sätter jobbet som klart. Upprepade anrop ger samma resultat (lease och sha256), som i `engine/motion/outputs.save_output`."

### [Issue 5] [`egm-codebase-details`] - Severity: High
* **Affected Scope:** [Lines 380-441](docs/designs/mallmotor.md#L380-L441) (Detaljerad plan: Golfare i stad)
* **Discrepancy Description:** `library/templates/golfkuponger-golfare-i-stad/` finns redan, med `film.html`, `rendera.mjs`, `slutscen.mjs`, `annonser/*.json` och `LIBRARY.json`. Planen märker mappen som ny.
* **Rationale:** Den som bygger kan skriva över fungerande filer.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:*** Filerna finns i repot.
* ***Proposed Edit:***
  * **Location:** rad 380 och 439–441.
  * **Change:** Märk mappen *Ändras*, inte *Ny*. Lista vad som behålls (`annonser/*.json`, `LIBRARY.json`, `slutscen.mjs`) och vad som ersätts (`rendera.mjs` av den gemensamma renderaren). Skjut upp `ny_mall.py`. Den första mallen byggs för hand.

### [Issue 6] [`egm-codebase-details`] - Severity: High
* **Affected Scope:** [Lines 402-416](docs/designs/mallmotor.md#L402-L416) (Detaljerad plan: Kontroller), även rad 490
* **Discrepancy Description:** `build_catalog.py --check` finns redan och är ren Python. Planen lägger sidkontroller där, men de kräver Node och Chrome, som CI-jobbet `test` saknar.
* **Rationale:** CI går sönder.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:*** `build_catalog.py` och CI-filen visar det.
* ***Proposed Edit:***
  * **Location:** rad 402, 416 och 490.
  * **Change:** "`--check` utökas med validering av `mall.json` och förblir statisk. Sidkontrollerna får ett eget skript (`library/tools/kontrollera_mallar.mjs`) och ett eget CI-jobb med Node och Chrome."

### [Issue 7] [`egm-codebase-details`] - Severity: High
* **Affected Scope:** [Line 396](docs/designs/mallmotor.md#L396) (Detaljerad plan: Storleksgräns)
* **Discrepancy Description:** `OUTPUT_MAX_BYTES` (120 MB) ligger i `engine/smsfilm/service.py:32`, inte i den fil planen anger. `media.py` har en egen gräns på 80 MB.
* **Rationale:** Den som bygger ändrar fel fil.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:*** `engine/smsfilm/service.py:32`.
* ***Proposed Edit:***
  * **Location:** rad 396.
  * **Change:** "Gränsen är `OUTPUT_MAX_BYTES` i `engine/smsfilm/service.py:32` (120 MB). `media.py` har en egen gräns (80 MB). Gränserna ändras inte här; det görs i en egen PR."

### [Issue 8] [`egm-style`] - Severity: High
* **Affected Scope:** [Line 466](docs/designs/mallmotor.md#L466) (Detaljerad plan), i konflikt med [Line 53](docs/designs/mallmotor.md#L53) (Icke-mål)
* **Discrepancy Description:** Rad 466 bygger en bildbank i R2, men Icke-mål på rad 53 utesluter den.
* **Rationale:** Dokumentet säger emot sig självt om omfattningen.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:*** De två raderna i dokumentet.
* ***Proposed Edit:***
  * **Location:** rad 466.
  * **Change:** Stryk bildbanken. Skriv: "Ingen bildbank i första versionen. Bilder laddas upp per jobb via `spec._Images` och `image_asset_ids`, som i dag."

### [Issue 9] [`egm-codebase-details`] - Severity: Medium
* **Affected Scope:** [Lines 407-445](docs/designs/mallmotor.md#L407-L445) (Detaljerad plan: Drive), även rad 383
* **Discrepancy Description:** Planen bygger en ny uppladdning i stället för att återanvända `drive_upload.py` och flödet `drive-uppladdning`.
* **Rationale:** Två uppladdningsvägar betyder dubbelt underhåll och dubbla nycklar.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:*** `drive_upload.py` och variablerna `GK_DRIVE_UPLOAD_URL/SECRET` finns.
* ***Proposed Edit:***
  * **Location:** rad 383, 407–408 och 445.
  * **Change:** "Bygg ut `drive_upload.py` och flödet `drive-uppladdning`, och behåll `GK_DRIVE_UPLOAD_URL/SECRET`. Bryt ut `request_session` och `put_file` till funktioner, eftersom filen i dag anropar `sys.exit`."

### [Issue 10] [`egm-design`] - Severity: Medium
* **Affected Scope:** [Lines 327-350](docs/designs/mallmotor.md#L327-L350) (n8n), även rad 446 och 493
* **Discrepancy Description:** n8n sparar misslyckade körningar, och headern bär nyckeln, så nyckeln kan hamna i databasen.
* **Rationale:** Det strider mot lagringspolicyn.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:*** Lagringspolicyn (Notion) och n8n:s standardinställningar.
* ***Proposed Edit:***
  * **Location:** rad 327, 350, 446 och 493.
  * **Change:** "`saveDataSuccessExecution=none`, `saveDataErrorExecution=none`, `saveManualExecutions=false`, `saveExecutionProgress=false`. Läs tillbaka inställningarna efter varje sparning. Flödet svarar bara med felkoder, aldrig med headers eller filinnehåll."

### [Issue 11] [`egm-zoom-out`] - Severity: Medium
* **Affected Scope:** [Lines 44, 128, 343](docs/designs/mallmotor.md#L44) (Filnamn och kampanj)
* **Discrepancy Description:** Kampanj, variant och filnamn är otydliga, och det står inte hur många filer Golfare ger.
* **Rationale:** Filnamnet är det Jonas och byrån ser i Drive.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:*** Raderna beskriver namnet på tre olika sätt.
* ***Proposed Edit:***
  * **Location:** rad 44, 128 och 343.
  * **Change:** "Filnamn: `<kampanj>_<stad>_<variant>_<format>_v<NN>`. Golfare levereras som två JPG (9:16 och 4:5). Namnet visas i Godkänn-rutan innan uppladdning."

### [Issue 12] [`egm-codebase-details`] - Severity: Medium
* **Affected Scope:** [Lines 384-433](docs/designs/mallmotor.md#L384-L433) (Detaljerad plan: Migrering)
* **Discrepancy Description:** Migreringen säger emot sig själv om standardvärden och namnändringen `mall`→`portal`.
* **Rationale:** Gamla jobb kan få andra värden än de hade.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:*** Rad 384, 427 och 433 ger olika besked.
* ***Proposed Edit:***
  * **Location:** rad 384, 427 och 433.
  * **Change:** "Migreringen `0045_mallmotor.py` fryser standardvärden via `slutmall_default(nyckel, effekt)` och sätter format 9x16 på gamla jobb. Ingen namnändring `mall`→`portal`."

### [Issue 13] [`egm-codebase-details`] - Severity: Medium
* **Affected Scope:** [Lines 391, 434](docs/designs/mallmotor.md#L391) (output_asset)
* **Discrepancy Description:** `output_asset` antar en enda fil.
* **Rationale:** Med flera filer per jobb väljs fel fil som slut på SMS-filmen.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:*** `output_asset` och `_slutmall_outro` i koden.
* ***Proposed Edit:***
  * **Location:** rad 391 och 434.
  * **Change:** "`output_asset` väljer den `SmsFilmOutput` som har format 9x16. `_slutmall_outro` och de funktioner som använder den uppdateras."

### [Issue 14] [`egm-codebase-details`] - Severity: Medium
* **Affected Scope:** [Line 401](docs/designs/mallmotor.md#L401) (Sparse checkout)
* **Discrepancy Description:** Sparse checkout i arbetsflödet saknar `library/templates` och `library/brand`.
* **Rationale:** Arbetaren hittar inte mallarna.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:*** `sms-film-render.yml`.
* ***Proposed Edit:***
  * **Location:** rad 401.
  * **Change:** Lägg till `library/templates` och `library/brand` i sparse checkout.

### [Issue 15] [`egm-comprehension`] - Severity: Medium
* **Affected Scope:** [Lines 377-415](docs/designs/mallmotor.md#L377-L415) (Säkra zoner)
* **Discrepancy Description:** Säkra zoner finns på tre ställen med olika värden.
* **Rationale:** Text kan hamna under Instagrams knappar i en mall men inte i en annan.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:*** Rad 377–378 och 415 ger olika värden.
* ***Proposed Edit:***
  * **Location:** rad 377–378 och 415.
  * **Change:** "En enda källa: `edit-renderer/src/safezones.js` (topp 14 %, botten 35 %, sidor 6 %, höger 14 %). De fasta värdena i `slutmall.html` och `render.mjs` tas bort."

### [Issue 16] [`egm-zoom-out`] - Severity: Medium
* **Affected Scope:** [Lines 376, 415](docs/designs/mallmotor.md#L376) (render-bas), även rad 338
* **Discrepancy Description:** `render-bas` skrivs från början, fast `pw.mjs` och `framehash.mjs` redan gör jobbet. Tidsgränsen på 15 s är inte motiverad.
* **Rationale:** Ny kod där fungerande kod finns.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:*** `pw.mjs` och `framehash.mjs` finns.
* ***Proposed Edit:***
  * **Location:** rad 338, 376 och 415.
  * **Change:** "`render-bas` byggs på `pw.mjs` och `framehash.mjs`. URL-parametrarna fasas ut. Tidsgränsen 15 s per bildruta gäller eftersom [ange mätt värde]."

### [Issue 17] [`egm-codebase-details`] - Severity: Medium
* **Affected Scope:** [Lines 393-398](docs/designs/mallmotor.md#L393-L398) (Förhandsvisning)
* **Discrepancy Description:** Förhandsvisningen är bunden till slutmallar. Adresserna saknar namn, och `postMessage` kontrollerar inte ursprunget.
* **Rationale:** En annan sida kan skicka meddelanden till förhandsvisningen.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:*** `slutmall_preview` i views.
* ***Proposed Edit:***
  * **Location:** rad 393 och 398.
  * **Change:** "`slutmall_preview` görs generisk (`<mall>/<fil>`) med vitlista på mallar och filer. CSP behålls. Adresserna namnges, och `postMessage` kontrollerar `event.origin`."

### [Issue 18] [`egm-zoom-out`] - Severity: Medium
* **Affected Scope:** [Line 449](docs/designs/mallmotor.md#L449) (Discord)
* **Discrepancy Description:** Notisen använder `card()` i stället för `discord.post`, och CONTENT kan hamna i en mapp som redan bevakas.
* **Rationale:** Dubbla kort i #google-drive.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:*** `discord.post` finns, och n8n bevakar redan VIDEOS.
* ***Proposed Edit:***
  * **Location:** rad 449.
  * **Change:** "Notisen skickas med `discord.post`. CONTENT ligger utanför de mappar som redan bevakas, så att det inte blir dubbla kort."

### [Issue 19] [`egm-comprehension`] - Severity: Medium
* **Affected Scope:** [Lines 382, 392, 430](docs/designs/mallmotor.md#L382) (standard_per)
* **Discrepancy Description:** Standardvärden som beror på andra val (t.ex. format) saknar plats i `mall.json`.
* **Rationale:** Rätt textstorlek i 4:5 och 9:16 kräver olika standardvärden.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:*** Rad 382, 392 och 430.
* ***Proposed Edit:***
  * **Location:** rad 382, 392 och 430.
  * **Change:** Lägg till fältet `standard_per` i `mall.json`, till exempel `{"format": {"4x5": {...}, "9x16": {...}}}`.

### [Issue 20] [`egm-codebase-details`] - Severity: Medium
* **Affected Scope:** [Lines 385, 417, 432, 489](docs/designs/mallmotor.md#L385) (Tester)
* **Discrepancy Description:** Ett paket `engine/tests/` skulle skugga `tests.py`. Testfallen saknar namn, och det står inte vilka steg som körs mot Postgres.
* **Rationale:** Befintliga tester slutar köras.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:*** `engine/tests.py` finns.
* ***Proposed Edit:***
  * **Location:** rad 385, 417, 432 och 489.
  * **Change:** "Testerna läggs i `engine/test_mallar.py` och `engine/test_drive.py`. Testfallen namnges per steg. Steg 3 och 5 körs mot Postgres (radlås)."

### [Issue 21] [`egm-implementation-readiness`] - Severity: Medium
* **Affected Scope:** [Lines 427-433](docs/designs/mallmotor.md#L427-L433) (Byggordning)
* **Discrepancy Description:** `main` är trasig mellan steg 2 och 3.
* **Rationale:** `main` driftsätts till Render direkt.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:*** CLAUDE.md: `main` deployas till produktion.
* ***Proposed Edit:***
  * **Location:** stycket om byggordning.
  * **Change:** "Varje steg ska kunna driftsättas för sig. Arbetaren och servern får aldrig vara i otakt: servern tar emot både gammalt och nytt format innan arbetaren byts."

### [Issue 22] [`egm-implementation-readiness`] - Severity: Medium
* **Affected Scope:** Videomallar (hela dokumentet)
* **Discrepancy Description:** Ljud nämns inte.
* **Rationale:** Videomallar utan ljudregler bryter mot `skills/ljud`.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:*** `skills/ljud`.
* ***Proposed Edit:***
  * **Location:** avsnittet om utdata.
  * **Change:** "Videomallar följer `skills/ljud`. Stillbilder har inget ljud."

### [Issue 23] [`egm-style`] - Severity: Medium
* **Affected Scope:** Pixeljämförelse (kontroller)
* **Discrepancy Description:** Pixeljämförelsen saknar tröskel och referensbild.
* **Rationale:** Kontrollen kan inte avgöra om något gick fel.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:*** Ingen tröskel anges i dokumentet.
* ***Proposed Edit:***
  * **Location:** avsnittet om kontroller.
  * **Change:** "Varje mall har en referensbild per format i `<mall>/referens/`. Tröskel: högst 0,5 % ändrade pixlar."

### [Issue 24] [`egm-style`] - Severity: Medium
* **Affected Scope:** [Line 197](docs/designs/mallmotor.md#L197) (CONTENT)
* **Discrepancy Description:** Det står inte när CONTENT skapas.
* **Rationale:** Steg 5 förutsätter att mappen finns.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:*** Rad 197.
* ***Proposed Edit:***
  * **Location:** rad 197.
  * **Change:** "CONTENT och `01 Publicerat` skapas för hand en gång, före steg 5."

### [Issue 25] [`egm-design`] - Severity: Medium
* **Affected Scope:** Uppladdning och nedladdning
* **Discrepancy Description:** Stora filer läses in i minnet.
* **Rationale:** Render-instansen har begränsat minne.
* ***AI Suggestion:*** PROPOSE FIX
* ***Justification:*** Filstorlekar upp till 120 MB.
* ***Proposed Edit:***
  * **Location:** avsnittet om Drive och R2.
  * **Change:** "Uppladdning och nedladdning sker i strömmar."

### [Issue 26] [`egm-codebase-details`] - Severity: Low
* **Affected Scope:** [Line 375](docs/designs/mallmotor.md#L375) (Schema)
* **Discrepancy Description:** Det står inte att jsonschema redan finns eller vilken dialekt som används.
* **Rationale:** Liten oklarhet.
* ***AI Suggestion:*** DECLINE
* ***Justification:*** Nit. Kan läggas till när steg 1 byggs.
* ***Proposed Edit:*** Ingen.

### [Issue 27] [`egm-style`] - Severity: Low
* **Affected Scope:** Hela dokumentet
* **Discrepancy Description:** Samma sak upprepas på flera ställen.
* **Rationale:** Läsbarhet.
* ***AI Suggestion:*** DECLINE
* ***Justification:*** Nit. Många av upprepningarna försvinner med fixarna ovan.
* ***Proposed Edit:*** Ingen.

### [Issue 28] [`egm-style`] - Severity: Low
* **Affected Scope:** Hela dokumentet
* **Discrepancy Description:** Fackord utan förklaring, inkonsekventa namn och småfel.
* **Rationale:** Läsbarhet.
* ***AI Suggestion:*** DECLINE
* ***Justification:*** Nit. Rättas i samband med fixarna.
* ***Proposed Edit:*** Ingen.
