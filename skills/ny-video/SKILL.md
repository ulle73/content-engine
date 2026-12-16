---
name: ny-video
description: Det fasta flödet när en ny video ska göras från en beställning ("jag vill göra en instruktionsvideo…", "gör en reel om…") – fasta frågor, väg A (referensfilm från kända företag → rea-video) eller väg B (tre riktningar ur idébanken i olika genrer), Blender-frågan och materiallistan, anti-slop-kontroll, storyboard, bygg och lärande tillbaka till banken. Använd ALLTID först när en ny video eller reel ska skapas; för ändringar i en befintlig film gäller skills/film.
---

# Ny video – från beställning till godkänd storyboard

Beslut Jonas 2026-11-26. Målet: aldrig generisk AI-slop. Därför börjar varje film på **idénivån** (idébanken
`library/ideas`), inte i en mall eller effekt, och Jonas väljer mellan **hela riktningar** – aldrig effekt för effekt.

## 1. Fasta frågor – ett meddelande, med förslag

Läs först bolagets brand- och faktaskill (`skills/golfkuponger-brand` + `golfkuponger-friskvard`, `faiv-*`). Ställ
sedan dessa fyra i **ett** meddelande, var och en med ett förslag. Svarar Jonas "kör" gäller förslagen.

1. **Var visas den?** (hemsida → 16:9, ofta utan ljud; Reels → 9:16; båda?)
2. **Längd?** (förslag utifrån innehållet och läsregeln)
3. **Vilket material finns?** Kör först `python scripts/material.py index` och läs `work/_material/MATERIAL.md` (allt i
   REKLAMMATERIAL: loggor, banor, personer, klipp, bilder) – fråga bara om det som saknas där.
4. **Ska jag leta riktiga, kända företagsfilmer som inspiration?** Ja → väg A. Nej → väg B.

Fakta (köpflöde, siffror) tas ur faktabanken – fråga aldrig om sådant som står där.

## 2A. Väg A – referensfilm (Jonas sa ja)

Följ `skills/referens`: 3–5 riktiga filmer från kända företag som löser **samma problem** (inte samma bransch) →
Jonas väljer → `hamta.py` → rea-video + egen granskning → `storyboard.py --fran-rea` → skriv om varje scen till
vårt innehåll. Banken fyller på utförandet (effekter, text, ljud) som matchar referensens grepp. Gå sedan till 3.

## 2B. Väg B – tre riktningar ur banken (Jonas sa nej)

```bash
python scripts/riktningar.py work/<film> --forslag "<beställningen i ord>"   # 3 idéer i olika genrer → riktningar.json
```
Förslaget väljer idéer i **olika genrer**, lägger nyligen använda och 👎 längre ner och tar med minst en oprövad
idé för bredd. Byt gärna en idé för hand (`python library/tools/find.py "<ord>" --type idea`), men behåll tre genrer.

Fyll i varje riktning som en **helhet**: formspråk, bärande effekt/övergång (ur banken: `--type transition|effect`),
textbehandling (`--type text`), ljud (`skills/ljud`), en **stillbild** och helst ett **rörelsetest på ~3 s** av det
bärande ögonblicket – med riktigt material och rätt typsnitt, aldrig grå platshållare eller platt ram (då hellre bara
stillbilden). Rendera och visa:

```bash
python scripts/riktningar.py work/<film>        # → out/riktningar.png (stoppar om Blender-frågan/materialet saknas)
```
Jonas väljer en riktning och får låna en sak från en annan ("A men med texten från C").

## Våra egna byggblock – återanvänd alltid, bygg aldrig om

Innan en riktning eller storyboard skrivs: kolla vad vi redan har gjort och godkänt (`find.py "<ord>" --kit golfkuponger`).
Det här ska användas när motsvarande sak syns i filmen – en egen, sämre variant underkänns:
- **Telefon eller appen i bild → 3D-telefonen** `golfkuponger.template.telefon3d`
  (`library/templates/golfkuponger-telefon3d`, iPhone 18 Pro i three.js med appens riktiga skärmar). **Aldrig en platt
  telefonram** (Jonas 2026-11-27, efter att startsidesfilmen fick en platt telefon trots att 3D-modellen fanns).
- **Golfboll med vår logga i bild → 3D-golfbollen** `golfkuponger.template.golfboll3d`
  (`library/templates/golfkuponger-golfboll3d`, Blender: riktiga dimplar, GK-loggan i guld som fabrikstryck, valfri
  vinkel med alfa). Godkänd av Jonas 2026-12-03.
- **En person i tecknat → Tourleif** (`golfkuponger.character.tourleif`), chef → Chefen (`library/templates/golfkuponger-chefen`).
- **Slutet → Spotlight-slutbilden** (`edit-renderer/outros/golfkuponger/spotlight-<format>.mp4`).
- **Chatt → iMessage-mallen** (`library/templates/imessage-samtal`), **stad + bana → golfare-i-stad**.
- Allt material: REKLAMMATERIAL (`work/_material/MATERIAL.md`) – appinspelningar, banfoton per klubb, stockklipp, loggor och
  personer. Ber Jonas om flera filmer på en gång: `skills/batch-video`.
Skriv i riktningen och storyboarden vilket byggblock som används (bank-id). Arken varnar när en telefon nämns utan 3D.

## Blender-frågan – ställ den alltid

För **varje** riktning och i storyboarden: *hade det blivit mer premium med Blender?* Svara ja / delvis / nej, varför
och vilka scener. Tumregler (`tool-blender`):
- **Ja** när något fysiskt ska kännas äkta: telefon, kort/kupong, golfboll, logga i 3D, miniatyrvärld, makro,
  kamerafärd genom en värld, ljus och reflexer.
- **Delvis** när en enstaka hero-scen lyfts (renderas med alfa och läggs in i HTML-filmen).
- **Nej** när poängen är att det är äkta (POV, filmat, intervju) eller platt grafik/text bär filmen.
Blender renderas headless (Eevee ~1–1,5 s/bildruta i 1080×1920): testa i låg upplösning först. Brand-färger med
`view_transform = 'Standard'`. Safe zones och läsregeln gäller även här.

## Materiallistan – vad behövs för att den ska bli perfekt?

Lista allt filmen behöver, markera **finns** (med var) eller **saknas** (med hur vi skaffar det): skärminspelningar,
foton per bana, filmade klipp, poser för Tourleif/Chefen, ljud, röst, fakta, slutbild i rätt format. Det som saknas
visas i rött på arken. Fråga Jonas om det saknade **innan** bygget – bygg aldrig på gissningar
(jfr "be om underlag per bana").

## Anti-slop – underkänn innan Jonas ser det

En riktning eller storyboard underkänns om den bärs av något av detta:
- stockmontage + kinetisk text ("Upptäck mer", "Ta kontroll", "Det är dags")
- en **platt telefonram** eller påhittat app-gränssnitt (använd 3D-telefonen med riktiga skärmar)
- svävande telefon på gradient utan berättelse, centrerad gradienttitel, glasmorfism utan anledning
- samma whoosh på varje rörelse, syntade ljud, generisk "corporate"-musik
- "I en värld där…", rubriker som kan stå på vilket företags film som helst
- en idé som inte går att säga i en mening, eller som inte hade kunnat vara någon annans film med logga utbytt
Fråga: *kunde den här filmen ha haft en annan logga i slutet?* Om ja – inte klar.

## 3. Storyboard – samma för båda vägarna

Valet blir ett `"storyboard"`-block i `work/<film>/film.json` (`skills/video-regler` avsnitt 1). Arket → Jonas
godkänner → bygg. Varje version som sparas får automatiskt QA och AI-granskning (`skills/video-regler` avsnitt 3).

## 4. Publikens resultat (Meta)

`riktningar.py --forslag` väger idéerna med Meta-resultat per säsong (`work/_idebank/resultat.json`). Är resultaten
äldre än 30 dagar: uppdatera enligt `docs/meta-resultat-i-idebanken.md` innan förslagsrundan.

## 5. Lärande tillbaka till banken

När Jonas valt eller underkänt: lägg ett omdöme på idén i `library/ideas/make_ideas.py` (`omdome`: datum, Jonas,
👍/👎, kommentar; `anvand` när en film görs) och kör `python library/ideas/make_ideas.py && python
library/tools/build_catalog.py`. Godkänd film på en oprövad idé → `status="verified"` med filmen som bevis. Ny bra
idé som inte fanns → ny post. Sätt status på versionen i `/versioner/` och i `work/FILMER.md` – det styr vilka mallar
och effekter som rankas högst nästa gång (`library/tools/omdomen.py`). Omdömen om smak: `library/smak/jonas.md`.
