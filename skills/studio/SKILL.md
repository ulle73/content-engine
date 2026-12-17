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

### Materialkontroll före ny bildgenerering – alltid

Gäller alla nya AI-bilder, även motiv till video och egna versioner av inspirationsannonser, oavsett bildverktyg.
Förstå först referensens bildidé och budskap och vad vår version faktiskt behöver visa. Kör
`python scripts/material.py index` och läs `work/_material/MATERIAL.md`. Sök även i Content Library efter lämpliga
mallar och byggdelar. Leta sedan i `REKLAMMATERIAL/02 Golfbanor`, `03 Personer`, `05 Bilder` och
`08 Färdigt/Utan text och logga` efter lämpliga motiv och referensbilder; använd `01 Loggor` för original-loggor
och `06 Inspiration` för annonsreferensen. Titta på de relevanta bilderna och kontrollera att de verkligen visar
det som behövs. Ett filnamn eller en rad i indexet bevisar inte att bilden passar. Använd aldrig `KLUBBAR/raderade`.

Redovisa kort vad som finns med filvägar och vad som saknas för varje motiv. Om det som behövs redan finns, använd
det och fortsätt utan att generera en ny bild. Om något nödvändigt saknas, säg det till Jonas **innan** någon ny
bildgenerering och ge båda alternativen:

1. **Higgsfield:** föreslå modell, motiv och de befintliga referensbildernas filvägar och roll. Förbered en
   prissättning med `scripts/higgsfield_bild.py pris`; visa pris och antal innan betald generering. Följ skriptets
   pris → godkännande → generera-flöde. Skicka inte betalda anrop eller ladda upp referenser utan att Jonas redan
   valt Higgsfield-vägen eller bett om den.
2. **Egen bild-AI:** ge en färdig prompt som går att kopiera direkt, och en numrerad lista med exakta filvägar till
   de bilder som ska bifogas, i rekommenderad ordning. Ange vad varje bild ska styra (t.ex. person, golfbag, miljö
   eller annonsens komposition) och vad den inte ska kopiera. Anpassa prompten till de referenser som verkligen finns;
   saknas en viktig referens, säg det. Be om själva resultatbilden för att fortsätta arbetet med annonsen.

Beskriv motiv, komposition, format och nödvändiga detaljer i prompten. Låt annonsens text och logotyper vara separata
lager om inte Jonas uttryckligen önskar annat. Låna inspirationsannonsens grepp och budskapets funktion och formulera
en egen version med verifierade Golfkuponger-fakta. Hitta inte på kundcitat eller påståenden.

Invänta Jonas val av väg innan det saknade motivet genereras, om han inte redan valt i beställningen. Fortsätt under
tiden med oberoende arbete. Flera annonser: redovisa material, luckor och referensbilder per annons, och samla eventuella
Higgsfield-priser så att Jonas kan ta ställning samlat. Markera inte material som hittat utan att ha kontrollerat det.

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
