---
name: studio
description: Ingången för allt innehåll som ska skapas – video, reels, annonser, karuseller, animationer, motion graphics, explainers, musikvideor, bilder och copy. Använd ALLTID först, innan något byggs från noll. Söker i Content Library (library/catalog.json) efter färdiga, snygga och verifierade mallar, effekter, övergångar, textbehandlingar, karusellstilar, skills och prompts, föreslår 2–3 kombinationer med förhandsvisning och anpassar sedan det valda till det användaren vill ha.
---

# Studio – börja alltid från något snyggt

Allt nytt innehåll börjar i biblioteket – vi bygger aldrig från noll när det finns en färdig mall, effekt eller stil.
**Stilen är fri.** Brand-skillen (`golfkuponger-brand`, `faiv-brand`) är ett utgångsläge, inte en spärr. Det som är
fast är få saker (`skills/video-regler` avsnitt 2) och det som kontrollerna mäter efter bygget.

**Ny video eller reel → `skills/ny-video`.** Ändra en befintlig film → `skills/film`. Den här skillen gäller allt
annat (bilder, karuseller, copy) och utförandet inne i en vald riktning.

## 1. Förstå beställningen

Fråga bara det som saknas, högst tre frågor, alltid med förslag: vad, var den ska gå (format), känsla eller en
referens, och vilket material som finns. **En referens lyfter resultatet mest – be om en.** Har Jonas en videolänk
eller vill se kända företags filmer: `skills/referens`. Fakta i reklam kommer bara ur faktabanken
(`skills/golfkuponger-friskvard`); säg till om något är overifierat.

## 2. Sök i biblioteket

```bash
python library/tools/find.py "<ord från beställningen>" --format 9:16 --limit 20
python library/tools/find.py "<ord>" --type template --verified
python library/tools/find.py "<idé> krok" --type technique    # bevisade grepp: krok, retention, cta (skills/teknik)
```
Typer: `template`, `carousel`, `effect`, `transition`, `text`, `sound`, `prompt`, `recipe`, `model`, `idea`,
`technique`. Rankningen lyfter verifierade poster, poster med förhandsvisning och **sådant som ingått i filmer Jonas
godkänt** (`Jonas ✓/✗` i listan; `library/tools/omdomen.py`). Bläddra visuellt i `library/gallery.html`.
Kör `python library/tools/build_catalog.py` om katalogen är gammal.

## 3. Föreslå 2–3 kombinationer

Varje förslag: ett grepp ur teknikbanken (krok/struktur/cta) + basmall + 2–4 effekter/övergångar + textbehandling +
ljud, med id:n och förhandsvisningar och en mening om varför. Variera stil på riktigt mellan förslagen.

## 4. Bygg från det valda

Postens `use` säger hur den körs: en skill (`/live-carousel`, `/animate`, `/motiongraphics`, `/carousel-kit`,
`/hyperframes` …), ett komponentblock att kopiera eller en prompt. Arbetsfiler i `work/` (inte i git). Ljud:
`skills/ljud`.

**Alltid två versioner:** annonsen i `work/<projekt>/resultat/` och samma bild utan text och loggor i
`resultat/utan-text/`. Stillbilder och karuseller ur HTML: `python scripts/rendera_bild.py <sida.html> <ut.jpg>` (eller
`rendera()` därifrån i ett byggskript) gör båda. Lägg därför text och logga som egna lager, aldrig inbrända i fotot eller
i AI-bilden. Skriv motivet på en rad i
`resultat/utan-text/MOTIV.txt`. Färdigt syns för Jonas i `REKLAMMATERIAL/08 Färdigt`,
allt samlat i en enda mapp, `00 Allt färdigt` (bilder och videor) – hänvisa dit. Godkänd fil utanför `resultat/`:
`python scripts/fardigt.py lagg <fil>`.
**Återanvänd först:** egna rena bilder står med motiv i `work/_material/MATERIAL.md` ("Egna bilder utan text och logga").

## 5. Granska innan Jonas ser det

Film: spara som version – QA på mp4:an och AI-granskningen körs då automatiskt (`skills/video-regler` avsnitt 3).
Bild och karusell: titta på varje bild i full storlek och i mobilstorlek, och rätta det sämsta innan du visar.
Kör `python scripts/fardigt.py kontroll` – inget färdigt får sakna sin version utan text – och titta även på den.

## 6. Låt biblioteket växa

Blev det bra: spara som mall i `library/templates/<namn>/` med förhandsvisning och `LIBRARY.json` (`status: verified`),
återanvändbara delar som egna poster, godkända ljud i `library/sounds/` (`skills/ljud`), och kör `build_catalog.py`.
Jonas omdömen om smak läggs i `library/smak/jonas.md` – inte som nya regler i skills.
