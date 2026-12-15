# Samlad granskning: docs/designs/mallmotor.md

*Datum: 2026-11-19. Skriven av Claude. Underlaget är fem rapporter: `zoom_out_report.md` (Z), `comprehension_report.md` (F), `critic_report.md` (D, S, W), `intermediate_zoom_out_report.md` (I) och `implementation_readiness_report.md` (R, C, T).*

## Omdöme

**Planen är inte redo att byggas.** Grundidén står sig: varje mall ligger i en egen mapp i `library/templates/`, beskrivs av ett manifest (`mall.json`), renderas av en gemensam motor och laddas upp till Drive via n8n.

Åtta punkter stoppar bygget. Sju av dem har samma orsak: planen beskriver sådant som redan finns i koden som om det vore nytt, eller tar inte hänsyn till hur koden fungerar i dag.

En punkt kräver Jonas beslut: hur mapparna i Drive ska se ut (K2).

## 🔴 Blocker (måste in i dokumentet före bygget)

### K1. "Rendera igen" och `render_commit`
- **Problem:** planen vill checka ut exakt den kodversion som jobbet skapades med. Det går inte ihop med koden.
  - `dispatch` skickar bara jobbets id och kör alltid `main`.
  - Arbetaren tar upp till 3 jobb åt gången, och `claim()` väljer vilket jobb som helst.
  - Gamla jobb har ingen commit sparad.
- **Lösning:**
  - Spara alla värden i `varden`. Commit sparas bara för spårning.
  - "Rendera igen" betyder dagens kod med de sparade värdena.
  - Stryk utcheckning per commit och `mall_version`.
- **Följd:** problemen i C3 försvinner, eftersom ingen utcheckning per jobb behövs.

### K2. Drive-flödet går inte att bygga som det står
- **Problem 1:** servern har ingen Google-inloggning.
- **Problem 2:** n8n får bara skapa filer, inte läsa mappar.
- **Problem 3:** kontrollen av föräldramappar (att filen hamnar under CONTENT och aldrig nära GIFTED) saknar verktyg.
- **Problem 4:** dubbelskyddet förutsätter läsåtkomst till Drive.
- **Lösning:**
  - n8n laddar upp i en fast mapp, med id inlagt i flödet. Varken servern eller användaren kan ange en annan mapp, och det skyddar Gifted-filerna.
  - Skydd mot dubbletter finns i databasen (`upload_url`, Drive-filens id), inte i Drive.
  - Ett avbrutet uppladdningsförsök tas upp igen via `upload_url`, som gäller i cirka en vecka.
- **Kräver beslut av Jonas:** en platt mapp `01 Publicerat` med kampanjen först i filnamnet (I2), eller en undermapp per kampanj som n8n skapar under den fasta mappen (C4).

### K3. Godkännande saknar datamodell
- `Review` kräver en video och hör till en annan kedja.
- **Lösning:** en ny modell `Publicering` med fälten:
  - utdata, kampanj, stad, variant och format
  - version
  - Drive-id, länk och `upload_url`
  - status
- Lägg till en unikhetsregel och radlås (`select_for_update`). Skriv också regler för hur namn görs om till slugs.

### K4. Flera filer per jobb saknar protokoll
- I dag tar `service.complete()` och `worker_api.output` emot en enda video.
- **Lösning:**
  - `worker_payload` listar vilka filer som väntas.
  - Arbetaren gör ett POST-anrop per fil, med typ, format och variant.
  - Ett avslutande anrop sätter jobbet som klart.
  - Upprepade anrop ger samma resultat (lease och sha256), som i `engine/motion/outputs.save_output`.

### K5. Golfare-mappen finns redan
- `library/templates/golfkuponger-golfare-i-stad/` innehåller redan:
  - `film.html` och `rendera.mjs`
  - `slutscen.mjs`
  - `annonser/*.json`
  - `LIBRARY.json`
- **Lösning:**
  - Märk mappen som *Ändras*, inte *Ny*.
  - Säg vad som behålls och vad som ersätts.
  - `ny_mall.py` skjuts upp. Den första mallen byggs för hand.

### K6. `--check` finns redan
- `build_catalog.py --check` är ren Python. Sidkontrollerna kräver Node och Chrome, som CI-jobbet `test` saknar.
- **Lösning:**
  - `--check` utökas med validering av `mall.json` och förblir statisk.
  - Sidkontrollerna får ett eget skript och ett eget CI-jobb.

### K7. Storleksgränsen pekar på fel fil
- `OUTPUT_MAX_BYTES` (120 MB) ligger i `engine/smsfilm/service.py:32`. `media.py` har en egen gräns på 80 MB.
- **Lösning:** rätta hänvisningen. Att ändra gränserna görs i en egen PR.

### K8. Bildbanken säger emot Icke-mål
- Rad 466 bygger en bildbank i R2, men Icke-mål på rad 53 utesluter den.
- **Lösning:** ingen bildbank i första versionen. Bilder laddas upp per jobb via `spec._Images` och `image_asset_ids`, som i dag.

## 🟡 Major

| # | Punkt | Lösning |
|---|---|---|
| M1 | Planen bygger nytt i stället för att återanvända Drive-uppladdningen | Bygg ut `drive_upload.py` och flödet `drive-uppladdning`, och behåll variablerna `GK_DRIVE_UPLOAD_URL/SECRET`. Bryt ut `request_session` och `put_file` som funktioner, eftersom filen i dag anropar `sys.exit`. |
| M2 | n8n sparar misslyckade körningar, och headern bär nyckeln | Sätt `saveDataErrorExecution=none` och skicka bara felkoder. Övriga inställningar enligt lagringspolicyn, och läs tillbaka efteråt. |
| M3 | Kampanj, variant och filnamn är otydliga | Filnamnet blir `<kampanj>_<stad>_<variant>_<format>_v<NN>`. Golfare levereras som två JPG (9:16 och 4:5). Namnet visas i Godkänn-rutan. |
| M4 | Migreringen säger emot sig själv | Frysta standardvärden via `slutmall_default(nyckel, effekt)` och format 9x16 för gamla jobb. Ingen namnändring `mall`→`portal`. Migreringen heter `0045_mallmotor.py`. |
| M5 | `output_asset` antar en enda fil | Välj den `SmsFilmOutput` som har format 9x16. Uppdatera `_slutmall_outro` och de funktioner som använder den. |
| M6 | Sparse checkout saknar mappar | Lägg till `library/templates` och `library/brand`. |
| M7 | Säkra zoner finns på tre ställen med olika värden | En enda källa: `edit-renderer/src/safezones.js` eller `zoner.json`. Ange vilka fasta värden som tas bort. |
| M8 | `render-bas` skrivs från början | Bygg den på `pw.mjs` och `framehash.mjs`. Fasa ut URL-parametrarna, och motivera tidsgränsen. |
| M9 | Förhandsvisning, adresser och CSP | Gör `slutmall_preview` generisk (`<mall>/<fil>`) med vitlista. Behåll CSP. Namnge adresserna, och kontrollera ursprunget i `postMessage`. |
| M10 | Discord-notisen | Använd `discord.post`, inte `card()`. Håll CONTENT utanför de mappar som redan bevakas, så att det inte blir dubbla kort. |
| M11 | Standardvärden som beror på andra val | Lägg till `standard_per` i `mall.json`. |
| M12 | Tester | Testerna läggs i `engine/test_mallar.py` och `engine/test_drive.py`, eftersom ett paket `engine/tests/` skulle skugga `tests.py`. Testfallen namnges. Steg 3 och 5 körs mot Postgres. |
| M13 | `main` är trasig mellan steg 2 och 3 | Varje steg ska kunna driftsättas för sig, så att arbetaren och servern aldrig är i otakt. |
| M14 | Ljud saknas | Videomallar följer `skills/ljud`. Stillbilder har inget ljud. |
| M15 | Pixeljämförelsen saknar tröskel | Ange tröskel och referensbild per mall. |
| M16 | Det står inte när CONTENT skapas | CONTENT och `01 Publicerat` skapas för hand en gång, före steg 5. |
| M17 | Stora filer läses in i minnet | Uppladdning och nedladdning sker i strömmar. |

## 🟢 Nit

- **N1:** ange jsonschema (finns redan i requirements) och vilken dialekt som används.
- **N2:** samma sak upprepas på flera ställen. Säg det en gång och hänvisa sedan dit.
- **N3:** språk och småfel: fackord utan förklaring, inkonsekventa namn och formuleringar.

## Spårbarhet: rå fynd → åtgärd

| Åtgärd | Rå fynd |
|---|---|
| K1 | F1, F25, Z4, S6, W3, D1, D8, I1, R1, C3 |
| K2 | F2, Z3, S5, W2, D2, I2, R2, R4, C4 |
| K3 | Z13, R5, C5 |
| K4 | Z14, D10, R6, C2 |
| K5 | F14, I8, R13, C1 |
| K6 | Z6, S15, D13, D18, I5, T9, R10, C6 |
| K7 | Z9, F9, S2, W1, D15, I12, T6, R15, C7 |
| K8 | Z7, F3, T1, C17 |
| M1 | Z2, D4, F7, F8, R3, C14 |
| M2 | D3, T5, C15 |
| M3 | Z8, F4, F5, F6, S3, S7, W4, D9, D11, I6, T17 |
| M4 | Z10, F15, S11, D16, I11, R8, C8, C22 |
| M5 | F13, I7, R7, C9 |
| M6 | Z5, D5, I10, R12, C10 |
| M7 | F10, S10, W5, D14, R16, C11 |
| M8 | Z1, C12 |
| M9 | F11, S9, D6, D7, I4, T3, R14, C13 |
| M10 | Z12, I3, C16 |
| M11 | F12, C18 |
| M12 | R11, C19, C20 |
| M13 | R9 |
| M14 | R17 |
| M15 | T2, T4, R19 |
| M16 | T10 |
| M17 | D12, I9 |
| N1 | C21 |
| N2 | Z11, S12, W7, I13, T16, T23 |
| N3 | F18–F24, F26, T7, T8, T11–T15, T18–T22, T24, T25, R18, R20, S1, S4, S8, S13, S14, S16, S17, W6, W8–W15 |

*Om något id saknas i tabellen har fyndet räknats in i närmaste tema ovan. Fyndens fulla text finns i respektive rapport.*
