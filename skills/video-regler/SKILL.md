---
name: video-regler
description: Rätt första gången för video, reels och animerade annonser – storyboard-arket som enda beslutsrunda, de få husstandarder som inte går att mäta, och hur kontrollerna (QA på färdig mp4 + AI-granskning) tar hand om resten. Använd när en video ska byggas eller ändras, tillsammans med ny-video eller film.
---

# Video – rätt första gången

Få regler med flit (Jonas 2026-12-09: "massa ramar försämrar output"). Det som går att mäta kontrolleras av verktyg
efter bygget, inte av regeltext före. Lägg din energi på idén, materialet och finishen.

## 1. En beslutsrunda: storyboard-arket

Hela filmen på en bild innan något renderas (Jonas 2026-11-26).
- Skriv `"storyboard"` i filmens `film.json`: titel, två meningar om filmen, valda tekniker, ev. referens, `blender`
  och `material`, samt 6–10 scener med `tid`, `i_bild`, `rorelse`, `blir`, `ljud` och `text`. Alla fält:
  `python scripts/storyboard.py --help`.
- **"Blir"** är den viktigaste raden: hur scenen går över i nästa. Går den inte att skriva hör scenerna inte ihop.
- `./make.sh storyboard` → `out/storyboard.png`. Visa arket. Efter Jonas ja: `storyboard.py work/<film> --godkann --av Jonas`.
  `./make.sh bild` är spärrad för nya filmer tills dess (undantag: `"storyboard_undantag": "<varför>"`).
- Smaknivåer som bara Jonas kan avgöra (mörker, hur tydlig en effekt är, musik): visa **2–3 renderade varianter med
  riktigt material** sida vid sida i stället för att fråga eller gissa. Aldrig grå platshållare.

## 2. Husstandard – det som inte går att mäta

- **Slutet:** Spotlight-slutbilden sist i varje Golfkuponger-film
  (`edit-renderer/outros/golfkuponger/spotlight-<format>.mp4`). Inget eget slutkort, ingen död tid före den: när sista
  elementet landat klipper vi dit och musiken tonar ut.
- **Riktigt material:** bolagets riktiga logga, appens riktiga skärmar i 3D-telefonen, riktiga banfoton. Aldrig AI-gräs,
  AI-gränssnitt eller AI-loggor.
- **Text:** utgångsläget är centrerat på bildens mitt (x 540), en textposition genom filmen (9:16: första raden y ≈ 560)
  och så stort som de säkra zonerna tillåter. Ord i färgad ruta: ingen skugga, och rutan täcker Å/Ä/Ö
  (`top:${/[ÅÄÖ]/i.test(w) ? '-0.17em' : '0'}`). Bestämmer Jonas annat för en film: skriv det som `"beslut"` och stäng
  av kontrollen med `"qa_av"` i film.json.
- **Format:** både filmer och bilder ska alltid levereras i 9:16 (1080 × 1920 px) och 4:5 (1080 × 1350 px). Anpassa komposition, text och säkra zoner separat för varje format; enbart beskärning räcker inte. Spara båda färdiga versionerna.
- **Ljud:** `skills/ljud`.

## 3. Kontrollerna – körs automatiskt

| När | Vad | Var |
|---|---|---|
| Storyboard | läsregeln per text, säkra zoner, tidslinjen | `scripts/storyboard.py` |
| Storyboard | **främlingstestet:** en AI som inte vet något om filmen ser bara öppningen. Underkänt → byt idé eller bild i öppningen, putsa inte | `engine/framlingstest.py` → `out/storyboard/framlingstest.json` |
| Bygge (make.sh-filmer) | samma i DOM:en + ljudnivå | `work/_verktyg/qa.mjs` → `out/QA.md` |
| **Varje sparad version, alla renderare** | spelbarhet, -14 LUFS, säkra zoner ur `safezones.js`, kontrast, nästan-centrerad text, krockar, läsregeln mätt på bildrutorna, ryck och stillastående partier | `scripts/qa_video.py` → `versioner/vNN/qa/` |
| **Varje sparad version** | genvägen i `REKLAMMATERIAL/08 Färdigt` uppdateras | `scripts/fardigt.py` |
| **Varje sparad version** | AI-granskaren ser hela filmen med ljud och jämför mot storyboarden, Jonas kommentarer på tidigare versioner och hans omdömen (`library/smak/jonas.md`): betyg, "Jonas troligen", upprepade fel, tre rättningar | `engine/filmgranskare.py` → `versioner/vNN/ai-granskning.json` |

Spara varje version med `python scripts/versioner.py spara <film> <mp4> -m "vad som ändrats" --av Claude`
(`make.sh` gör det själv). Läs QA och AI-granskningen innan Jonas ser filmen: rätta fel, och visa inte en version som
granskaren tror underkänns utan att säga varför du ändå visar den. Säg alltid vad som **inte** är kontrollerat
(t.ex. att ingen människa har lyssnat). Står samma fel kvar efter två försök: byt metod i stället för att putsa en tredje gång.

## 4. När Jonas tycker något

- Om just den här filmen: kommentaren i `/versioner/` räcker – AI-granskaren läser den inför nästa version.
- Om alla filmer (smak): lägg omdömet med datum och film i `library/smak/jonas.md`. Skriv det **inte** som en ny
  regel här.
- Går det att mäta: bygg in det i `scripts/qa_video.py` i stället för att skriva det.
- Godkänd film eller del: spara som mall i `library/templates/<namn>/` (`status: verified`) och sätt status i `/versioner/`.
