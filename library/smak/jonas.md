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
- **AI som ritar om en bild han redan gillar** (2026-12-15, golfskon med Sverige i sulan): "ingen dög, helt plötsligt blev sula alldeles för bred". Han ville ha första bilden orörd och "alla saker … exakt kopia och verkliga". Slottet tog "alldeles för mycket plats" – den mest kända saken ska vara lite större än de andra, inte dominera. Samma bild, v2: Visby ringmur "sitter bara mitt i allt" – en sak utan golfkoppling mitt i motivet ska bort, och det ska synas direkt att det är golf (fler hål, flaggor). Text, portalloggor och knapp läggs på samma ljusblå himmel – byt inte till en mörk botten under dem (2026-12-15). Platt ljusblått räckte inte: han ville ha vit-blå gradient och Montserrat (som i "Pegga upp vart du vill") i stället för Playfair. Gradienten får inte sluta i helt vitt under motivet ("för mycket vitt"): klarblå överst, ljusblå bakom skon, blå igen nederst.

## Godkänt – och varför

- **Golfare i [stad]**: riktigt banfoto, namngiven klubb, en tydlig fråga. Också det som säljer bäst i Meta.
- **Spelat den här? / Chefen / Årsskiftet**: en enkel idé, text mitt i bild, Spotlight-slutbilden sist.
- **Demo-kop (instruktionsfilmen)**: lugn, riktig app i 3D-telefon, en sak i taget.
- **Blinkgrafiken**: platt grönt ↔ guld, texten fyller bilden – "skit i våra regler med marginaler" när texten blev för liten.
- **Portal-slut**: partnerloggor i färg, bara en glans.
- **Sverige i sulan** (2026-12-15): en enkel bildidé med riktiga, igenkännbara platser och tydliga golfhål, klarblå-ljusblå gradient, fet Montserrat i mörkgrönt, samma blå bakgrund hela vägen ner.
- **Riktigt metallguld** med gradient, inte platt gult: "gör riktig guldfärg, snygg gradient … super premium".

- **Berättarröst = en berättelse, inte uppläsning** (2026-12-09): "säger det som står på guldiga badgen hela tiden, det blir inte äkta". Rösten instruerar naturligt ("När det är dags att spela söker du upp klubben …"), texten i bild får vara kortare. Varje replik ska landa exakt på det som händer i bilden – han valde rösten först och videon anpassad efter den. Lugn, svensk kvinnoröst (Alice), inget klämkäckt slut ("Lycka till – och välkommen till Golfkuponger"-andan).
- **Manlig humorröst: ElevenLabs brian** (2026-12-10, Golfprognosen): Seed Hugo med uttalsanvisning lät "förjävlig" i slutrepliken; brian valdes för hela filmen. Varumärket fick vara kvar i rösten – "Lägg bidraget på golf – med Golf-kuponger." (bindestreck i texten, ingen fonetisk stavning) valdes före kortare slut utan varumärke. Han hör enskilda felljud direkt ("Gör" med hårt g underkänt 2026-12-11) – byt hellre ord än stava fonetiskt.
- **Större text, smal TV-nyhetsfont** (2026-12-11, Golfprognosen): Inter 62 px var för litet. Av fyra varianter valde han A – Barlow Condensed 800, rubriker ~100 px, vit med skugga – före SVT-vita rutor, Anton i versaler och Inter Black. Smal (condensed) font ger störst text när ord som "Friskvårdsbidraget" ska rymmas. Plats-ikonen ska alltid stå vid banans namn, även i parodierna.

- **Stillbild 9:16: portalloggorna längst ner** (2026-12-10, adventsbilden `work/gk-advent-peg`): "logos ska ligga undertill på den 9:16" – en rad under motivet, även om det är i Reels nedre zon. Text överst. Inga "Finns i:"/"logga in"-etiketter ("töntigt … det fattar man"). Rubrik och nytta i samma vita, köpraden i platt GK-guld (#E2B65C) – valde det framför allt vitt. Röken får gå lite över loggorna i 4:5. **Gäller inte Meta-annonser (feedback 2026-12-16): "Läs mer" täckte loggorna i Stories/Reels – i annons-9:16 ska köprad och loggor ligga inom y 269–1248, se raden "Meta 9:16" nedan.**
- **AI-fall och ljud som inte följer bilden underkänns** (2026-12-11, "Bollen på kanten" v02, `work/gk-arets-sista-dagar`): "bedrövligt". Higgsfields boll som trillar i hålet såg overklig ut (smetiga mellanrutor), boll-i-hål-ljudet skramlade nästan en sekund medan bollen låg stilla, och Å-ringen i "PÅ" gick upp i raden ovanför. Ljud ska följa varje rörelse som syns, inget mer. Tickljudet ska vara psst-filmens stoppur (`work/gk-psst/sfx/stoppur-tickande.mp3`), inte ett annat tick. AI-granskarens 8/10 sade "troligen godkänd" – den bedömningen är inget kvalitetsbevis. v04 (samma stoppurfil men hårt ihoptryckt för att höras över mixen) var "fel ljud igen" – filmen skrotades. Ett godkänt ljud används som det låter i filmen där det godkändes: samma fil, samma behandling, ingen komprimering.

- **Stillbildsreferenser han valde** (2026-12-15, 11 av 20, `work/_research/annonser-prov20/VAL.md`): en riktig person i en enkel, lite udda situation med få ord (Cineville, BusinessBike, Museumkaart, Headspace, HURR), eller jättetext med ett enda föremål eller en kropp (Vinterior "Put to shame", Genève, Padel Social Club). Nej till tecknat (gurkorna, lånecyklarna), jättepotatisen, biljett-på-lapp, ren textlista och gammalt familjefoto.

## Det han säger om och om igen

- Enkelt och proffsigt slår effektfullt.
- Riktigt material (foton, appen, våra figurer) slår genererat.
- Han vill se hela filmen rätt första gången, inte rätta samma sak två gånger.
- TV-väderparodi: gillar SVT-detaljerna – vindpilar med "m/s", H för högtryck och glödande solar med mjuka strålar (inte platta ikonsolar). Text i rutor/banderoller ska stå exakt mitt i höjdled (2026-12-11).
- TV-väder: inget får glida över kartan (en svepande front underkändes) – byten sker som TV:s kartbyten, ikonerna tonar över på plats (2026-12-11).
- **Annonsrubrik på ljus botten: Playfair Display Black 900** (2026-12-12, Schibsted Takeover `work/gk-klocka-lutar`): valde Black före Bold 700 och ExtraBold 800 vid samma bredd. Två typsnitt (Playfair + Inter), mörkgrön text och guld bara på en rad; den kursiva guldraden fick göras fetare och mörkare (ljust guld på beige syntes inte). Liten rad i gemener, minst ~23 px på 640 bred bild. Han såg själv att guldtexten var avklippt – kontrollera nedstaplar (g, p) vid gradienttext.
- **Stillbild 9:16 för Meta ska fylla bilden** (2026-12-12, friskvård-klockan `work/gk-klocka-lutar`): med 35 %-botten blev motivet litet med stora tomma ytor – "allt måste förstoras … kan inte vara så mycket yta ovan o under". Motivet får gå y 270–1560 med 108 px sidor (som blinkgrafiken), inte bara 270–1250; "allt kan vara ännu större" → skala varje version så stort det går (k 1,66–1,78 av 640-originalet), golfaren får gå till ~75 px från högerkanten ovanför Reels-knapparna.
- **Meta 9:16: ingen inbyggd CTA-knapp, bilden får gå ut i zonerna** (2026-12-13, v10 i `work/gk-klocka-lutar`, Jonas valde efter tips): Meta har egen klickbar CTA. Rubrik, portalloggor och datum (31 DEC) inom Metas Reels-yta y 269–1248, x 65–1015; motivet (klocka, golfare) görs stort och får gå ned i bottenzonen. Portalloggorna på beige med de ljusa färgversionerna. Ersätter "fyll y 270–1560"-raden ovan för text och loggor.
- **Ändra inte bilden för att få plats med loggor** (2026-12-15, Sverigepeggen `work/gk-sverigepeg`): gräset mörkades under peggen så att portalloggorna skulle synas – "varför har du gjort den undre delen så mörk … ha det som det var". Att krympa och flytta upp motivet för att ge plats underkändes också ("du har flyttat om?!"): loggorna flyttades i stället upp ovanför bollen, på orörd originalbild. Behåll bildens ljus, färg och beskärning; lös läsbarheten med loggorna (t.ex. vita), och fråga före varje ändring av själva bilden.
- **Banan i bakgrunden ska synas direkt** (2026-12-16, GOLF-annonsen `work/gk-fem-annonser`): flygbilden över Ullna med vatten och skog var "lite spretig", han ville "tydligare se att det är en golfbana". Bakom stor text: en närmare vy med en stor bunker och en green, lugn himmel (ullna-15 i stället för ullna-25).
- **Kostymannonserna är favoriter** (2026-12-16, `work/gk-sex-annonser`, "älskar dessa"): mannen med mustasch i helfärgad kostym mot samma färg, en kontorssak som krockar med golf, kort rubrik i versaler (Barlow Condensed) med en ordvits och en vit sned etikett. Utgå från den stilen när han vill ha fler stillbildsannonser.

<!-- ANNONSVAL START -->
## Annonsval – automatiskt från registret

Det här är faktiska val, inte en automatisk tolkning av varför de gjordes.

### prov-20
- JA 1: Cineville · stil  · https://kesselskramer.com/project/cineville-cards-come-to-life
- JA 2: Museumkaart · stil  · https://kesselskramer.com/project/museumkaart-tastbare-voordelen
- NEJ 3: Museumkaart · stil  · https://kesselskramer.com/project/museumpass
- NEJ 4: National Art Pass · stil  · https://www.thedrum.com/creative-works/mullenlowe-art-fund-uk-new-year-new-you
- JA 7: BusinessBike · stil  · https://www.horizont.net/marketing/nachrichten/jung-von-matt-sports-dieser-charmante-radfahrer-bewirbt-dienstradleasing-fuer-business-bike-232761
- JA 8: BusinessBike · stil  · https://www.horizont.net/marketing/nachrichten/jung-von-matt-sports-dieser-charmante-radfahrer-bewirbt-dienstradleasing-fuer-business-bike-232761
- NEJ 9: GetYourGuide · stil  · https://www.adsoftheworld.com/campaigns/ooh-campaign
- JA 11: Cineville · stil  · https://kesselskramer.com/project/theres-more-to-see-with-cineville
- JA 12: Five Iron Golf · stil  · https://www.adsoftheworld.com/campaigns/it-s-all-good-form
- JA 13: Vinterior · stil  · https://www.10days.london/vinterior
- NEJ 14: Vinterior · stil  · https://www.10days.london/vinterior
- JA 15: HURR · stil  · https://www.marketing-beat.co.uk/2023/05/11/fashion-rental-hurr-ooh/
- NEJ 16: MOSH · stil  · https://generalben.com/index.php/portfolio/not-your-dads-hair-loss/
- JA 17: Headspace · stil  · https://www.davidcharlesrodrigues.com/work-portfolio/headspace
- NEJ 18: Buenos Aires lånecyklar · stil  · https://www.commarts.com/project/23925/never-stop-riding
- JA 19: Genèves stad · stil  · https://fontsinuse.com/uses/42823/geneve-ville-de-sport-campaign
- JA 20: Padel Social Club · stil  · https://www.creativeboom.com/news/thisaway-incorporates-shapes-of-the-sport-into-padel-social-clubs-identity-/

### 2026-12-16-femtio
- JA 1: MyFitness · stil A · https://www.adsoftheworld.com/campaigns/don-t-let-the-sofa-stop-you
- JA 2: Longborough Festival Opera · stil C · https://www.creativeboom.com/news/from-chicken-shed-to-opera-house-longbororugh-festival-opera-launches-eccentrically-english-campaign-/
- JA 3: National Art Pass · stil A · https://www.lizworkman.co.uk/projects/national-art-pass
- JA 4: Queer Britain · stil C · https://www.creativeboom.com/news/we-are-queer-britain/
- NEJ 5: Good Company Golf Club · stil E · https://www.saucy-creative.com/work/good-company
- JA 6: Bumble · stil E · https://www.creativeboom.com/news/female-first-dating-app-bumble-unveils-bold-new-look-and-useful-new-feature/
- JA 7: The Gym Group · stil E · https://paulfarthing.com/gym-group.html
- JA 8: The Gym Group · stil E · https://paulfarthing.com/gym-group.html
- JA 9: Gymbox · stil E · https://www.zipdesign.co.uk/project/gymbox-3/
- NEJ 10: Gymbox · stil E · https://www.zipdesign.co.uk/project/gymbox-3/
- NEJ 11: Anytime Fitness · stil E · https://www.media4growth.com/showcase/campaigns/anytime-fitness-brutally-honest-ooh-campaign-80682
- JA 12: SKY express · stil E · https://www.adsoftheworld.com/campaigns/make-it-up-to-her
- JA 13: Trainline · stil E · https://www.creativeboom.com/news/trainlines-bums-on-board-campaign-encourages-brits-to-take-the-train/
- JA 14: Trainline · stil E · https://www.creativeboom.com/news/trainline-launches-new-brand-platform-with-wk-amsterdam-as-rail-disruption-rises-across-the-uk/
<!-- ANNONSVAL SLUT -->
