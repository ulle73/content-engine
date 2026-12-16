# Content Engine

## Skapa innehåll
För allt som ska skapas (video, reels, annonser, karuseller, animationer, bilder, copy): börja med
skillen **`/studio`** (`skills/studio/SKILL.md`). Den söker i Content Library (`library/`) efter
färdiga, snygga mallar och effekter och utgår från dem. Stilen är fri – brand-skillen är ett
utgångsläge. Fakta i reklam kommer från faktabanken (`skills/golfkuponger-friskvard`).
Arbetsfiler och renderingar läggs i `work/` (gitignorerat).

**Material för Golfkuponger (Jonas 2026-12-10): REKLAMMATERIAL** (`C:\Users\rydqv\REKLAMMATERIAL`, fäst i Utforskaren).
Jonas lägger allt där: `00 Släng in här` (sorteras med `python scripts/material.py sortera --flytta`), `01 Loggor`,
`02 Golfbanor`, `03 Personer`, `04 Klipp`, `05 Bilder`, `06 Inspiration` (`länkar.txt` = referensfilmer, kommentaren efter
`#` är Jonas önskan), `07 Ljud` (godkända ljud ur ljudbanken – `python scripts/material.py ljud`; leta där innan
ett ljud sägs saknas, Jonas 2026-12-11). Mappar som slutar på "(arkiv)" är genvägar till de gamla arkiven i `Downloads\golfkuponger\`
(KLUBBAR, golfbanor, VIDEOS) och appinspelningarna. Allt där får användas i reklam – fråga inte om rättigheterna.
`KLUBBAR/raderade/` används aldrig. Läs `work/_material/MATERIAL.md` (`python scripts/material.py index`) innan en film
planeras och kopiera det en film behöver in i filmens egen mapp under `work/`.

**Annonser att välja bland ("hitta 20 annonser", "100 till liknande"): `/annonsreferenser`** (`skills/annonsreferenser/SKILL.md`) –
samma flöde i Claude och Codex: `scripts/annonser.py` gör briefen, sidan med Ja/Nej och registret (`library/annonser/omgangar/`).
Kasserade sparas där och stoppas i nya sökningar. Klistrar Jonas in ett "Annonsval": spara det med `annonser.py val`.

**Många filmer på en gång ("gör 20 videor"): `/batch-video`** (`skills/batch-video/SKILL.md`) – planerar N olika filmer
ur referenserna och idébanken, en storyboard per film, ett översiktsark där Jonas väljer. Inget renderas eller genereras
förrän Jonas sagt vilka som ska byggas.

**Ny video (Jonas 2026-11-26): börja i `/ny-video`** (`skills/ny-video/SKILL.md`) – fasta frågor, referensfilm
eller tre riktningar ur idébanken (`library/ideas`, olika genrer), alltid Blender-frågan och en lista över material som
saknas, anti-slop-kontroll, sedan storyboard.

**Storyboard först (Jonas 2026-11-26):** varje ny film får ett storyboard-ark – hela filmen på en bild
(`scripts/storyboard.py`, `./make.sh storyboard`) – som Jonas godkänner innan något renderas; `./make.sh bild` är spärrad
tills dess (`skills/video-regler` avsnitt 2). Ber Jonas om kända/etablerade företagsfilmer eller skickar en film han gillar:
följ **`/referens`** (`skills/referens/SKILL.md`) – förslag, hämta, nedbrytning med rea-video, referensens berättelse som
storyboard, vår version.

Inför **varje** video och karusell: välj bevisade tekniker (krok, retention, cta) ur teknikbanken enligt **`/teknik`**
(`skills/teknik/SKILL.md`, `find.py --type technique`). Skickar någon en länk med en bra teknik/metod: lägg in den i
teknikbanken enligt samma skill (`library/techniques/hamta.py`).

## Ändra en befintlig film
Alla filmer ligger som självständiga projekt i `work/<mapp>/` – översikt i `work/FILMER.md`. Följ skillen
**`/film`** (`skills/film/SKILL.md`): ändra i filmens `film.json`, bygg bara det som behövs (`./make.sh del|ljud|bild`),
läs `out/QA.md` och titta på `out/qa-kontakt.png` innan leverans.

## Kvalitet mäts – den läses inte (Jonas 2026-12-09)
Få regler med flit: för många ramar försämrar resultatet. Det som går att mäta kontrolleras när en version sparas –
`scripts/qa_video.py` (säkra zoner, kontrast, läsregel, ryck, ljudnivå på den färdiga mp4:an, alla renderare) och
AI-granskaren `engine/filmgranskare.py` (jämför mot storyboarden, Jonas tidigare kommentarer och `library/smak/jonas.md`).
Läs båda innan Jonas ser en version. Jonas omdömen om smak läggs i `library/smak/jonas.md`, inte som nya regler i skills;
går något att mäta, bygg in det i QA i stället.

## Versioner
Varje film som visas för Jonas sparas som en låst version (`work/<film>/versioner/vNN/`) med `python scripts/versioner.py
spara <film> <video.mp4> -m "vad som ändrats"` (görs automatiskt i `make.sh`). Jonas jämför versioner synkat i Content
Engine → `/versioner/`. Detaljer i skillen `/film`, punkt 7.

## Kod
- Tester: `.venv/Scripts/python.exe manage.py test engine --settings=engine.test_settings`
- `main` deployas till produktion (Render) – jobba på en branch och öppna PR.
- Efter ändringar i `library/`: `python library/tools/build_catalog.py`.
