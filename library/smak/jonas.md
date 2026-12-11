# Jonas smak – facit för AI-granskaren

Den här filen läses av AI-granskaren (`engine/filmgranskare.py`) när en version sparas, inte av den som bygger filmen.
Den är exempel på hur Jonas faktiskt har bedömt filmer, inte regler. Granskaren jämför den nya versionen mot dem och
säger vad Jonas troligen skulle tycka. Lägg till nya omdömen här (datum, film, citat) när Jonas godkänner eller
underkänner något. Skriv dem inte i skills.

## Underkänt – och varför

- **Billiga effekter.** "Effekterna är så jävla dåliga, storyn är så jävla dålig" (Redan slut). "Effekterna ser för
  jävliga ut … dom rör sig och plötsligt försvinner dom" (hand-banor). Partnerloggor med sju effekter: "alla är fula".
  En överbyggd nedräkning: "du har ju fattat HELT jävla fel" – han ville ha en enkel bild som blinkar.
- **Många premiumhöjare på en gång** (skymning + tracer + stor telefon + guldtext, 2026-11-26) blev sämre, inte bättre.
- **Text som ligger lite fel.** "Det ser så jävla fult ut när det ligger lite off" – 43 px snett (FAIV, 2026-10-24).
  Å/Ä/Ö-prickar som försvinner i bakgrunden, återkommande. "Gör allt lite större så man ser det tydligare."
- **Texten hoppar** mellan topp, mitt och botten. "Texten rör sig väl fort."
- **Död tid.** "Från sekund 7–10 är det helt tyst, inget rör sig och bilden står stilla" (Golfare i stad).
- **Ryckig eller ostadig rörelse.** "Mobilen skakar" (demo-kop), en sned telefon, en zoom som byter tempo tvärt.
  Appfilmer ska vara lugna som Epassis: stilla telefon, få långsamma vändningar.
- **Ogranskat material.** "Du verifierar ju inte ens dina egna bilder, dom ser ju förjävliga ut." Grå platshållare,
  platt telefonram eller systemtypsnitt i ett prov läses som en ful film.
- **Fel tolkning av idén.** Miniatyrfilmen: "hur är denna lik air b&b???". iMessage: "NEJ NEJ!!! det ska inte vara en
  HÅLLARE". En referens (GEICO) som inte gick att göra med vårt material.
- **AI-gräs och konstgjord natur.** Gräset ska vara riktiga foton (2026-11-16, brinnande-serien underkänd 2026-12-03).
- **Syntetiska ljud** och effektljud som tar över.
- **AI-kopior av referensfilmer** (2026-12-10): "dessa var verkligen riktigt dåliga!!" om `gk-ref-krona` (Rolex 'Reach
  for the crown' → fem Higgsfield-klipp ur våra banfoton + en serif-rad per bild) och `gk-ref-svett` (Old Spice-spinning
  → AI-kontorsman på cykel, ny AI-man i närbilden, hårt klipp till AI-golf). Båda kopierade referensens yta (bildtyp,
  textrad, klipp) men inte det som gör den bra; 720p-klipp uppskalade, AI-personer som byter ansikte, ingen berättelse. På frågan vad som var sämst, AI-bilden eller idén/storyn: "bägge sög".

## Godkänt – och varför

- **Golfare i [stad]**: riktigt banfoto, namngiven klubb, en tydlig fråga. Också det som säljer bäst i Meta.
- **Spelat den här? / Chefen / Årsskiftet**: en enkel idé, text mitt i bild, Spotlight-slutbilden sist.
- **Demo-kop (instruktionsfilmen)**: lugn, riktig app i 3D-telefon, en sak i taget.
- **Blinkgrafiken**: platt grönt ↔ guld, texten fyller bilden – "skit i våra regler med marginaler" när texten blev för liten.
- **Portal-slut**: partnerloggor i färg, bara en glans.
- **Riktigt metallguld** med gradient, inte platt gult: "gör riktig guldfärg, snygg gradient … super premium".

- **Berättarröst = en berättelse, inte uppläsning** (2026-12-09): "säger det som står på guldiga badgen hela tiden, det blir inte äkta". Rösten instruerar naturligt ("När det är dags att spela söker du upp klubben …"), texten i bild får vara kortare. Varje replik ska landa exakt på det som händer i bilden – han valde rösten först och videon anpassad efter den. Lugn, svensk kvinnoröst (Alice), inget klämkäckt slut ("Lycka till – och välkommen till Golfkuponger"-andan).
- **Manlig humorröst: ElevenLabs brian** (2026-12-10, Golfprognosen): Seed Hugo med uttalsanvisning lät "förjävlig" i slutrepliken; brian valdes för hela filmen. Varumärket fick vara kvar i rösten – "Lägg bidraget på golf – med Golf-kuponger." (bindestreck i texten, ingen fonetisk stavning) valdes före kortare slut utan varumärke. Han hör enskilda felljud direkt ("Gör" med hårt g underkänt 2026-12-11) – byt hellre ord än stava fonetiskt.
- **Större text, smal TV-nyhetsfont** (2026-12-11, Golfprognosen): Inter 62 px var för litet. Av fyra varianter valde han A – Barlow Condensed 800, rubriker ~100 px, vit med skugga – före SVT-vita rutor, Anton i versaler och Inter Black. Smal (condensed) font ger störst text när ord som "Friskvårdsbidraget" ska rymmas. Plats-ikonen ska alltid stå vid banans namn, även i parodierna.

- **Stillbild 9:16: portalloggorna längst ner** (2026-12-10, adventsbilden `work/gk-advent-peg`): "logos ska ligga undertill på den 9:16" – en rad under motivet, även om det är i Reels nedre zon. Text överst. Inga "Finns i:"/"logga in"-etiketter ("töntigt … det fattar man"). Rubrik och nytta i samma vita, köpraden i platt GK-guld (#E2B65C) – valde det framför allt vitt. Röken får gå lite över loggorna i 4:5.

## Det han säger om och om igen

- Enkelt och proffsigt slår effektfullt.
- Riktigt material (foton, appen, våra figurer) slår genererat.
- Han vill se hela filmen rätt första gången, inte rätta samma sak två gånger.
- TV-väderparodi: gillar SVT-detaljerna – vindpilar med "m/s", H för högtryck och glödande solar med mjuka strålar (inte platta ikonsolar). Text i rutor/banderoller ska stå exakt mitt i höjdled (2026-12-11).
- TV-väder: inget får glida över kartan (en svepande front underkändes) – byten sker som TV:s kartbyten, ikonerna tonar över på plats (2026-12-11).
