# Steg 8 – Zoom Out (mellanliggande)

**Mål:** `docs/designs/mallmotor.md` (hela filen)
**Granskare:** egm-zoom-out, standard zoom-out-standard.md. Kontext: zoom_out_report.md, comprehension_report.md, critic_report.md.
Granskaren hade ingen åtkomst till Notion; bedömningen bygger på repot och dokumentet.

**Omdöme: Godkänn efter åtgärd.**

Steg 6 och 7 har fyra Blocker-fynd: F1, F2, D1 och D2. Alla gäller fortfarande, eftersom dokumentet inte har ändrats. Två grundorsaker ligger bakom dem: commit-låsningen per jobb och tanken att servern ska läsa i Drive. Båda löses genom att stryka text, inte genom att bygga mer. Flera förslag i steg 7 gör designen större än nödvändigt: D1:s tre lösningar på commit-problemet, D2:s kampanjmappar med id i databasen, D5:s beroenden per mall, D8:s kopia av `mall.json` per jobb, D9:s filnamnsmall och D12:s bakgrundsjobb. Granskaren föreslår att de avvisas.

**Fynd från steg 5:**
- Gäller fortfarande: Z1, Z5, Z7, Z14.
- Ingår i fynden nedan: Z2, Z3, Z4, Z6, Z8, Z9, Z10, Z12, Z13.

## Fynd

| # | Allvar | Rader | Fynd | Förslag |
|---|---|---|---|---|
| I1 | Blocker | 34, 46, 114, 117, 142, 171, 175, 318–319, 349, 355–356, 401, 429 | En grundorsak bakom Z4, F1, F25, D1, S6, D8 och delar av W6: varje jobb låses till en commit. D1:s tre lösningar och D8:s kopia av `mall.json` gör kön och arbetaren mer invecklade för att skydda mot några minuter mellan merge och deploy. | Ett beslut: `varden` sparar alla värden; arbetaren stämplar den commit den körde, bara för spårning; "Rendera igen" = dagens kod med sparade värden. Regel: en reglagenyckel tas inte bort eller byter namn utan datamigrering; nya nycklar får standardvärdet. Stryk utcheckning per commit, `mall_version` och D8. Då försvinner F1 och S6. |
| I2 | Blocker | 44, 62, 125–128, 197–203, 325–328, 342–343, 383, 407–408, 445–446 | En grundorsak bakom Z2, Z3, F2, F7, F8, D2, D3, D4, S5, S8, W2: designen bygger en ny Drive-väg som kräver läsrätt. Vägen finns redan i `scripts/n8n/drive-uppladdning.workflow.ts` (bara uppladdningssession, filen går inte genom n8n, `saveDataErrorExecution: 'none'` och `errorWorkflow` redan satta). | Kopiera `ce-drive-upload` med `01 Publicerat`-id hårdkodat i flödet (tar inte emot mapp-id). Alla filer i den mappen; kampanjen står först i filnamnet. Dubblettskydd i databasen: `upload_url` och Drive-fil-id på godkännandet (`Review`, Z13). Stryk `DRIVE_CONTENT_ID`, förfaderskontrollen, dubblettkontrollen i Drive, kampanjmappar, öppen fråga 3, steg 5.1 och tjänstekontoreserven. Skriv Gifted-skyddet ärligt: flödet kan bara skapa filer i en fast mapp, men Google-inloggningen har full åtkomst som i dag. |
| I3 | Major | 14, 131, 383, 449; 56, 90–94, 458 | Nytt: designen postar Discord-kortet från `engine/review/discord.py`, men `drive-notis.workflow.ts` ser redan nya filer. Två vägar ger dubbla kort. | Lägg till `01 Publicerat` och `02 Källmaterial` i `drive-notis`. Det ger både Godkänn-kortet och CUJ 5. Stryk Discord-anropet ur `drive.py`. |
| I4 | Major | 110, 154–156, 398 | F11, D6, S9, D7: `postMessage` kräver lyssnare, omritning och origin-kontroll; fristående `file://` skapar problemet med att hämta `mall.json`. I dag: värden i adressen och omladdning (`slutmall.html:72`, `sms_film.html:614–624`). | Behåll dagens sätt. Stryk `postMessage` och kravet på fristående sida. `--lokal` startar en liten lokal server. Hänger ihop med Z1. |
| I5 | Major | 70, 82, 106, 208, 362, 416–417, 490 | Z6, D13, D18, S15: `--check` ska göra renderkontroller, vilket kräver Playwright i CI. | `--check` bara statiskt (schema, reglagenycklar finns i sidan, inga foton i repot). `render-bas` stoppar om KLAR uteblir i 15 s. Zonfel från `window.INFO` blir varningar på jobbet. Stryk "samma `t` ger samma bild" ur v1 (slutmallarna provas med pixeljämförelsen i steg 2). Inget nytt CI-steg. |
| I6 | Major | 27, 44, 76, 122, 128, 147, 176, 272–281, 335 | Z8, F4, F5, F6, D9, D11, S3, S7, W4: oklart omfång. D9:s filnamnsmall i `mall.json` är en ny mekanism. | v1 levererar Golfare som två JPG. Stryk `variant` och `utdata`. Filnamnet sätts i Godkänn-rutan (förifyllt, ändringsbart); servern gör ett säkert namn och lägger till `_<format>_v<NN>`. Räknaren per namn och format. Rätta rad 335 till en stad i flera format. |
| I7 | Major | 176, 434 | Nytt, löser F13: steg 3 kräver att en slutmall renderas i 9:16 och 4:5 i samma jobb, vilket skapar frågan om vilken fil `output_asset` pekar på. | Slutmallarna behåller format som reglage, en fil per jobb, i v1. Bara Golfare ger flera filer per jobb. |
| I8 | Major | 18, 43, 207, 381, 439 | Nytt, täcker delvis F14: `ny_mall.py` ska läsa en `film.json` som inte finns. Bara en film ska göras om; alt I säger själv "lyft ut när en andra mall behöver det". | Gör avsnittet "Gör en film till en mall" i `/film` till kommandot (checklista för Claude). Skriv `ny_mall.py` när den andra filmen görs om. |
| I9 | Major | 125–126 | D12:s bakgrundsjobb är en kö innan problemet finns. v1-filerna är JPG och korta filmer; `drive_upload.py` strömmar redan i delar. | Strömma R2 → Google i anropet med tidsgräns; "Försök igen" vid fel. Bakgrundsjobb först om anropen visar sig ta för lång tid. |
| I10 | Nit | 18, 363, 401 | D5:s npm-beroenden per mall i `mall.json` är YAGNI. | Checka ut hela `library/templates` (Z5); gemensamma beroenden i workflowen; nytt beroende = PR, uttalat undantag på rad 363. |
| I11 | Nit | 177, 355 | Z10, F15, S11, D16, W3 är samma sak. | Behåll `mall`, etikett "Portal" i `mall.json`. Migreringen fyller bara `mall_id`, `varden` och en `SmsFilmOutput` per befintlig fil. |
| I12 | Nit | 178, 337, 396 | Z9, F9, D15, S2, W1 är fem fynd om samma rad. | Stryk storleksgränsen ur designen; egen PR. |
| I13 | Nit | S1, F17, F19, W7, Z11, S12 | Risksektion, ordlista och "Dagens system" gör dokumentet längre; efter I1 och I2 försvinner de flesta upprepningarna. | Kort risktabell (tre rader: full Google-åtkomst, gamla flödet tar valfritt mapp-id, ändrade reglage påverkar gamla jobb). Ordlista bara för nödvändiga namn. Zoner i en tabell i procent med värdena från `work/_verktyg/qa.mjs`. |

Kontrollerat i koden: `scripts/n8n/drive-uppladdning.workflow.ts`, `scripts/n8n/drive-notis.workflow.ts`, `scripts/drive_upload.py`, `engine/review/models.py`, `.github/workflows/sms-film-render.yml`, `library/templates/golfkuponger-slutmallar/slutmall.html`, `templates/engine/sms_film.html`, `work/golfare-i-stad/`.
