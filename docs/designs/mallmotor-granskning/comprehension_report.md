# Steg 6 – Förståelsetest

**Mål:** `docs/designs/mallmotor.md` (FeatureRange 1–364, DetailedRange 365–slut)
**Granskare:** egm-comprehension (ingen dokumentstandard). Granskaren hade ingen åtkomst till Notion.

## Paraphrase: Feature Spec

Designen beskriver en mallmotor för dashboarden. Varje mall är en mapp i `library/templates/<mall>/` med `mall.json` (reglage, gränser, format, säkra zoner), en sida som följer ett kontrakt i fyra regler och en `render.mjs` byggd på en gemensam bas. Django bygger formuläret direkt från `mall.json`. Ett jobb kan ge flera filer. Varje jobb sparar sina värden och vilken commit som renderade det. En Godkänn-knapp skickar filen till Drive `CONTENT/01 Publicerat/<kampanj>/` via en uppladdnings-URL från n8n och postar ett kort i Discord. Slutmallarna flyttas först, därefter Golfare i stad (stillbild).

Dagens system enligt dokumentet: gränser kopierade på tre ställen, jobb som bara sparar värden som skiljer sig från standard, en renderkedja som checkar ut `main`, och `drive_upload.py` som redan finns.

## Paraphrase: Implementation Plan

Fem PR:er:
1. Schema, zoner, renderskelett och `--check`, testat med en fixtur plus fyra trasiga varianter.
2. Flytta slutmallarna; jämför fem jobb mot R2 (högst 1 % pixelskillnad).
3. Datamodell, generiskt formulär, arbetare för flera filer och checkout per `render_commit`; ta bort de gamla gränskopiorna.
4. `ny_mall.py` och Golfare i stad.
5. Godkänn och Drive: n8n-bevis, reserv via tjänstekonto, `drive.py`, versioner, nytt försök.

Senare: sparade stilar, kampanjkörning, A/B-test och notis om källmaterial.

## Fynd

| # | Allvar | Rader | Fynd | Förslag |
|---|---|---|---|---|
| F1 | Blocker | 47, 171, 175, 177, 355–356, 435, CUJ 4 | Flyttade jobb saknar `render_commit`. Vad "rendera igen" betyder är odefinierat: återanvänd sparad commit eller stämpla en ny? | Skriv regeln: null för flyttade jobb, ny rendering stämplar aktuell deploy-commit, nytt försök återanvänder sparad. Säg var värdet kommer ifrån. |
| F2 | Blocker | 325, 342, 452 | Dubblettkontrollen vid nytt försök säger att servern kollar mappen, men inget kan läsa Drive. | Spara fil-id eller sessions-URL i databasen och återuppta, eller tillåt en avgränsad listfråga i n8n. |
| F3 | Major | 466 mot 53, 69, 299–308 | Rad 466 (bildbanken) motsäger uppladdning. | Ändra till "Uppladdning i formuläret". |
| F4 | Major | 27 | Rad 27 lovar fyra filer (stillbild och film) för Golfare; resten levererar två JPG. | Skriv "bara stillbild i v1" eller lägg till video-utdata. |
| F5 | Major | 335, 54, 458 | Rad 335 "kampanjkörning med tio städer som ett jobb" motsäger icke-målen och steg 6. Alt F:s "tre varianter" är odefinierat. | Rätta rad 335 och definiera eller stryk varianterna. |
| F6 | Major | 44, 76, 122, 128, 176 | `variant`, `stad`, `kampanj` i filnamnet, slug-regeln och nyckeln för versionsräknaren är odefinierade. Slutmallar saknar stad och variant. | Lägg till ett avsnitt om namngivning. |
| F7 | Major | 203 m.fl. | Befintligt flöde "CE – Uppladdning till Drive (Claude)" (`GK_DRIVE_UPLOAD_URL/SECRET`) mot nytt "CE – Uppladdnings-URL till CONTENT" (`N8N_UPLOAD_URL/KEY`), plus ett tredje flöde på rad 203. Gifted-garantin håller bara om det gamla flödet, som tar emot valfritt mapp-id, begränsas eller tas bort. | Ett stycke om detta. |
| F8 | Major | 200, 445 | "Befintliga tjänstekontot" är odefinierat. | Definiera eller stryk. |
| F9 | Major | 178, 337, 396 | 120 MB mot 80 MB motsäger varandra. `OUTPUT_MAX_BYTES` finns i `engine/smsfilm/service.py:32` (används i `worker_api.py:120`, `service.py:150,229`), inte i `media.py`; `media.py:45` är en literal. | Rätta hänvisningarna. |
| F10 | Major | zonavsnittet, CUJ 1 | Enheterna för säkra zoner blandas (procent mot `"botten": 1600`). Sidor/höger är tvetydiga, 4:5-värden saknas. Zoner används i CUJ 1 innan de definieras. | En enhet, alla format, definiera före användning. |
| F11 | Major | 70, 111, 156–158, 398 | Hur förhandsvisningen uppdateras är odefinierat: `postMessage` kommer efter att sidans skript körts och det finns ingen krok för ändrade parametrar. Uppspelning av `frame(t)` i förhandsvisningen är ospecificerad. | Definiera kroken och uppspelningen. |
| F12 | Major | – | `mall.json` kan inte uttrycka beroende standardvärden (skak beror på effekt; `SLUTMALL_SKAK` i `spec.py`). | Föreslå `standard_per`. |
| F13 | Major | – | `output_asset` pekar på första filen, men SMS-filmer behöver 9:16 (`spec.py` 268–272). Oklart om format förblir ett reglage eller blir utdata. | Bestäm och skriv. |
| F14 | Major | – | `ny_mall.py` förväntar `film.json`, men `work/golfare-i-stad/` har `film.html`, `rendera.mjs` och `annonser/*.json`. Dokumentet säger aldrig att `work/` är lokalt och inte i git. | Rätta indata och säg det. |
| F15 | Major | 177, 355, 433 | Migreringen byter `mall` → `portal`, men raderna 355 och 433 säger att inga värden ändras. | Välj ett. |
| F16 | Major | – | Indataformatet för `--lokal` är ospecificerat. | Visa ett exempelanrop. |
| F17 | Major | – | Relationen SMS-film/slutmall och `kind` förutsätts kända. | Lägg till ett stycke "Dagens system" och `kind`-värdet för mall-jobb. |
| F18 | Nit | – | Termer används före definition (kontrollen, `KLAR`, steg 5). | Definiera först. |
| F19 | Nit | – | Odefinierade namn: Jonas, Nicholas, Byrån, Gifted, HyperFrames, R2, Railway, Render, `preview_start`, Notion-noden, beslut 2026-10-28, "Duplicera jobb". | Kort ordlista. |
| F20 | Nit | – | "efter nästa publicering" är tvetydigt. | Skriv ut vad som menas. |
| F21 | Nit | – | Alt A säger att skelettet laddar upp, men det gör arbetaren. | Rätta. |
| F22 | Nit | – | "Cirka 20" reglage mot 13 rader; typen för fokuspunkt saknas. | Rätta antal och lägg till typen. |
| F23 | Nit | – | "uppladdad" i jobbstatus, "claimed" saknas; spårningsfält per fil finns inte på `SmsFilmOutput`. | Rätta statuslistan och fälten. |
| F24 | Nit | – | `LIBRARY.json` säger inte var "mall" hamnar. | Ange det. |
| F25 | Nit | – | Antagandet att flyttade jobb får dagens standardvärden. | Skriv ut antagandet. |
| F26 | Nit | – | CUJ 3 mergar till `main` i stället för "via PR". | Skriv "via PR". |
