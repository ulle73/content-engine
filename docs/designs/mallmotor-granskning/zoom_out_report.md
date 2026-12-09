# Steg 5 – Zoom Out (första)

**Mål:** `docs/designs/mallmotor.md` (hela filen)
**Granskare:** egm-zoom-out, standard zoom-out-standard.md
**Omdöme:** Godkänn efter att Major-fynden åtgärdats. Inga Blocker.

**Kontextkoll: godkänd.** Målet och skälet är tydliga (rad 11–18, 22–34). Generiskt formulär från `mall.json` är motiverat (rad 18). Att utöka `SmsFilmJob` (alt E) är rätt återanvändning.
Granskaren hade ingen åtkomst till Notion; bedömningen bygger på repot och dokumentet.

Huvudproblem: designen känner inte till befintlig kod som redan gör mycket av det som planeras.

## Fynd

| # | Allvar | Rader | Fynd | Förslag |
|---|---|---|---|---|
| Z1 | Major | 152–163, 167, 182, 207–208, 376–377 | Sidkontraktet (`PARAMS`/`KLAR`/`frame(t)`/`INFO`) blir ett fjärde kontrakt. Finns redan: `work/`-filmer (`window.FILM`, `SCENE.ready/duration/renderAt(t)`, `work/_verktyg/qa.mjs` med samma säkra zoner), slutmall (`frame(t)`/`INFO`), animate-verktygen `pw.mjs`, `framehash.mjs`, `textcheck.mjs`, `still.mjs`. Nytt kontrakt gör att `ny_mall.py` måste skriva om varje films sida. | Bygg på `work/`-kontraktet eller beskriv mappningen; flytta zonlogiken från `qa.mjs` till `library/`; bygg `render-bas.mjs` på `pw.mjs`; lägg till avsnittet "Befintligt som återanvänds". |
| Z2 | Major | 62, 198–200, 407, 445 | Drive-uppladdning finns redan (`scripts/n8n/drive-uppladdning.workflow.ts` + `scripts/drive_upload.py`, resumable `upload_url`, samma Google-credential). Designen bygger nytt och gör det till öppen fråga. "Befintliga tjänstekontot" finns inte i repot. Befintligt flöde har `saveDataErrorExecution: 'none'`, vilket motsäger rad 199 och 350. | Utöka/klona `ce-drive-upload` med CONTENT-spärr; stryk öppen fråga 3, steg 5.1 och tjänstekontoreserven; behåll flödets lagringsinställningar. |
| Z3 | Major | 44, 198, 325–326, 342, 408 | Mapp-id:n, kontroll av att mappen ligger under CONTENT, att skapa kampanjmappar och dubblettkontroll kräver läsrätt i Drive som varken servern eller flödet har. Mappnamnet `<kampanj>` upprepar filnamnets prefix. | Servern skickar `{kampanj, namn, mime, storlek}`; n8n har `01 Publicerat`-id som konstant och hittar/skapar kampanjmappen direkt under; inga mapp-id:n i Django, ingen förfaderskontroll, inget `DRIVE_CONTENT_ID`. Idempotens från databasen: spara `upload_url` och Drive-fil-id på godkännanderaden. Alternativt en platt mapp tills vidare. |
| Z4 | Major | 34, 46, 114, 117, 142, 171, 318–319, 356, 401 | Låsning per jobb till commit passar inte arbetaren: en checkout per körning, upp till 3 jobb per körning (`SMS_FILM_MAX_JOBS`). Gamla commits har gammal worker och gammalt protokoll. Risken (minuter mellan merge och deploy) är liten. `varden`, `mall_version` och `render_commit` överlappar. | v1 sparar `varden`; logga commiten arbetaren faktiskt använde, bara för spårning; stryk checkout-per-commit och `mall_version`. |
| Z5 | Major | 42, CUJ 3 (82), 363, 400–401 | `.github/workflows/sms-film-render.yml:42–46` listar varje mallmapp. En ny mall checkas inte ut, så CUJ 3 misslyckas. Den generiska renderloopen skulle ligga kvar i `imessage-samtal/dashboard-worker.mjs`. | Sparse-checkout av hela `library/templates`; ange var den generiska arbetaren ligger (t.ex. bredvid `render-bas.mjs`). |
| Z6 | Major | 106, 208, 362, 402, 416–417, 490 | `build_catalog.py --check` finns redan (snabb, ren Python). Att lägga renderkontroller där kräver Chrome/Playwright/ffmpeg och gör Django-testerna långsamma. | Statiska kontroller i `--check`; renderkontroller i ett separat mall-QA-kommando (återanvänd `qa.mjs`, `framehash.mjs`) i renderflödet eller CI-jobbet som redan har Playwright; "Ny flagga" → "utöka". |
| Z7 | Major | 466 mot 53, 299–308 | Reglagetabellen säger att bakgrunden "väljs ur bildbanken i R2" – bildbanken är ett icke-mål och alt H valdes bort. | Ändra till "uppladdning + fokuspunkt". |
| Z8 | Nit | 44, 122, 147, 176, 335; CUJ 2 | `variant` trots att A/B är icke-mål; `utdata` dubblerar `typ` + `format`; rad 335 beskriver kampanjkörning (ej byggd) som ett jobb; problemet nämner fyra filer men målet levererar två stillbilder. | Stryk `variant` och `utdata`; rätta rad 335; säg om Golfare-film ingår. |
| Z9 | Nit | 178, 337, 396 | Storleksgränsen motsäger sig själv (120 MB "yttre gräns" vs borttagen); `media.py:45` är en literal; `engine/edit/service.py:36` har egen 80 MB. | Lyft ut till egen PR eller stryk. |
| Z10 | Nit | 177 | Byte `mall` → `portal` ger migreringsrisk utan vinst. | Behåll nyckeln, sätt etiketten "Portal" i `mall.json`. |
| Z11 | Nit | 199, 203, 289–290, 327–328, 446, 493 | n8n-lagringsflaggorna står fyra gånger; "inget återkommande godkännande" två; rad 289–290 försvarar ett bortvalt alternativ. | Skriv en gång under Säkerhet och hänvisa. |
| Z12 | Nit | 56, 90–94, 458 | `scripts/n8n/drive-notis.workflow.ts` bevakar redan mapp-id:n och postar till Discord. | Notera att CUJ 5 bara är att lägga till `02 Källmaterial` där. |
| Z13 | Nit | 202, 397 | `engine/review/models.py` `Review` har redan `asset`, `version`, `parent`, status `approved`. | Säg om godkännande är en `Review`-rad; använd den i stället för nya tabeller. |
| Z14 | Nit | 169 mot 280–281 | Rad 169: hela jobbet fallerar om en fil fallerar; alt F: felet syns på filens rad. | Behåll helt-jobb-fel och rätta alt F. |
