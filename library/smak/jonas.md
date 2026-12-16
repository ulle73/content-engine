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
- JA 1: Cineville · https://kesselskramer.com/project/cineville-cards-come-to-life
- JA 2: Museumkaart · https://kesselskramer.com/project/museumkaart-tastbare-voordelen
- NEJ 3: Museumkaart · https://kesselskramer.com/project/museumpass
- NEJ 4: National Art Pass · https://www.thedrum.com/creative-works/mullenlowe-art-fund-uk-new-year-new-you
- JA 7: BusinessBike · https://www.horizont.net/marketing/nachrichten/jung-von-matt-sports-dieser-charmante-radfahrer-bewirbt-dienstradleasing-fuer-business-bike-232761
- JA 8: BusinessBike · https://www.horizont.net/marketing/nachrichten/jung-von-matt-sports-dieser-charmante-radfahrer-bewirbt-dienstradleasing-fuer-business-bike-232761
- NEJ 9: GetYourGuide · https://www.adsoftheworld.com/campaigns/ooh-campaign
- JA 11: Cineville · https://kesselskramer.com/project/theres-more-to-see-with-cineville
- JA 12: Five Iron Golf · https://www.adsoftheworld.com/campaigns/it-s-all-good-form
- JA 13: Vinterior · https://www.10days.london/vinterior
- NEJ 14: Vinterior · https://www.10days.london/vinterior
- JA 15: HURR · https://www.marketing-beat.co.uk/2023/05/11/fashion-rental-hurr-ooh/
- NEJ 16: MOSH · https://generalben.com/index.php/portfolio/not-your-dads-hair-loss/
- JA 17: Headspace · https://www.davidcharlesrodrigues.com/work-portfolio/headspace
- NEJ 18: Buenos Aires lånecyklar · https://www.commarts.com/project/23925/never-stop-riding
- JA 19: Genèves stad · https://fontsinuse.com/uses/42823/geneve-ville-de-sport-campaign
- JA 20: Padel Social Club · https://www.creativeboom.com/news/thisaway-incorporates-shapes-of-the-sport-into-padel-social-clubs-identity-/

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

### 2026-12-16-hundra
- JA 1: Tennis Australia · stil B · https://campaignbrief.com/tennis-australia-encourages-aussies-to-get-your-racquet-on-in-new-campaign-via-landor/
- JA 2: Holey Moley Golf Club · stil B · https://campaignbrief.com/holey-moley-launches-fun-way-to-test-friendships-campaign-via-dentsu-creative/
- JA 3: Indy · stil B · https://jai-un-pote-dans-la.com/indy-premiere-campagne-publicitaire/
- JA 4: Galaxus · stil B · https://www.horizont.net/galerien/Das-sind-die-besten-Sujets-aus-der-Galaxus-Kampagne-4626
- JA 5: Tennis Australia · stil B · https://campaignbrief.com/tennis-australia-encourages-aussies-to-get-your-racquet-on-in-new-campaign-via-landor/
- JA 6: Perk (tidigare TravelPerk) · stil B · https://www.famouscampaigns.com/?p=44446
- JA 7: Stadt Biel / Ville de Bienne · stil B · https://www.horizont.net/marketing/arbeiten-la-biennoise-487336
- JA 8: Galaxus · stil B · https://www.horizont.net/galerien/Das-sind-die-besten-Sujets-aus-der-Galaxus-Kampagne-4626
- JA 9: The Padel Club · stil B · https://www.adsoftheworld.com/campaigns/can-play-padel-too
- NEJ 10: Cineville · stil A · https://kesselskramer.com/project/theres-more-to-see-with-cineville
- JA 11: Cineville · stil A · https://kesselskramer.com/project/theres-more-to-see-with-cineville
- JA 12: VBZ (Zürichs spårvagnar och bussar) · stil A · https://www.ruflanz.ch/clients/verkehrsbetriebe-zurich/
- NEJ 13: Triodos Bank · stil A · https://kesselskramer.com/project/triodos
- JA 14: Evi van Lanschot · stil A · https://kesselskramer.com/project/evi
- NEJ 15: ScotRail · stil A · https://www.marketing-beat.co.uk/2025/01/14/scotrail-train-campaign/
- JA 16: Australian Bananas · stil C · https://campaignbrief.com/australian-bananas-turns-a-banana-into-a-gym-pass-for-two-in-new-campaign-via-thinkerbell/
- JA 17: Interaceituna (La Aceituna de Carta) · stil C · https://fontsinuse.com/uses/61071/la-aceituna-de-carta-campaign
- JA 18: Alpine Resorts Victoria · stil C · https://campaignbrief.com/alpine-resorts-victoria-launches-new-statewide-campaign-let-winter-in-via-disegno/
- JA 19: Cityscoot · stil C · https://jai-un-pote-dans-la.com/cityscoot-promeut-offres-flexibles-dans-campagne-coloree/
- JA 20: New Zealand Police (rekrytering) · stil C · https://creapills.com/police-nouvelle-zelande-recrutement-bureau-20261215
- JA 21: Interaceituna (La Aceituna de Carta) · stil C · https://fontsinuse.com/uses/61071/la-aceituna-de-carta-campaign
- JA 22: Check · stil C · https://fontsinuse.com/uses/49160/check-scooter-rental
- JA 23: Dash Water · stil C · https://www.thegrocer.co.uk/marketing/dash-launches-love-wonky-out-of-home-marketing-push-across-london/669288.article
- JA 24: Karls Erdbeeren · stil C · https://fontsinuse.com/uses/54729/karls-erdbeeren-campaign
- JA 25: Laka · stil C · https://www.creativeboom.com/inspiration/ragged-edges-clubbed-together-rebrand-of-laka-a-community-based-insurer-of-cyclists/
- JA 26: PayFit · stil C · https://jai-un-pote-dans-la.com/payfit-steve-campagne-virer-print/
- JA 27: KBC Bank Ireland · stil D · https://kesselskramer.com/project/the-bank-of-you
- JA 28: Bever · stil D · https://kesselskramer.com/project/bever-outside-is-for-everyone
- NEJ 29: Anytime Fitness · stil D · https://campaignbrief.com/anytime-fitness-welcomes-anybody-to-the-gym-in-new-find-your-fit-campaign-via-the-hallway/
- JA 30: EatClub · stil E · https://campaignbrief.com/eatclub-launches-first-major-brand-campaign-dining-out-done-smart-via-its-friday/
- JA 31: Treatwell · stil E · https://fontsinuse.com/uses/37509/treatwell-brand-identity
- NEJ 32: VBZ (Zürichs spårvagnar och bussar) · stil E · https://www.ruflanz.ch/clients/verkehrsbetriebe-zurich/
- JA 33: MVG (Münchens kollektivtrafik) · stil E · https://www.ruflanz.ch/clients/mvg-muenchner-verkehrsgesellschaft/
- JA 34: citizenM · stil E · https://kesselskramer.com/project/citizenm-hotel
- NEJ 35: Enterprise Dunedin · stil E · https://campaignbrief.com/enterprise-dunedin-encourages-city-weary-folk-to-move-south-in-new-campaign-via-strategy-creative/
- JA 36: Stadt Biel / Ville de Bienne · stil E · https://www.horizont.net/marketing/arbeiten-la-biennoise-487336
- JA 37: Stoov · stil E · https://fontsinuse.com/uses/43509/stoov-brand-identity
- JA 38: Taxfix · stil E · https://www.horizont.net/marketing/nachrichten/taxfix-kampagne-von-jung-von-matt-so-schnell-und-einfach-geht-die-steuklaerung-per-app-196807
- JA 39: Tecovas · stil E · https://fontsinuse.com/uses/58152/tecovas-holiday-campaign
- JA 40: Granite Links · stil E · https://www.adsoftheworld.com/campaigns/golf-etiquette
- JA 41: StreetEasy · stil A · https://streeteasy.com/blog/streeteasy-brand-campaign-warns-against-becoming-former-new-yorker/
- JA 42: Denver Water · stil A · https://sukle.com/work/denver-water
- NEJ 43: HUNT · stil A · https://guldagget.se/bidrag/stockholmarnas-jaktbutik/
- JA 44: StorBergen · stil A · https://www.kreativtforum.no/arbeider/golf-og-pingvin-for-storbergen
- NEJ 45: Nordisk Kontorforsikring · stil A · https://www.kreativtforum.no/arbeider/ypper-til-priskrig
- NEJ 46: Flytoget · stil A · https://www.kreativtforum.no/arbeider/dachs-og-esel-2
- NEJ 47: Barwon Coast Caravan Parks · stil A · https://campaignbrief.com/barwon-coast-caravan-parks-unveils-who-dares-winters-off-peak-campaign-via-goodproper/
- JA 48: Bodø i vinden · stil A · https://www.kreativtforum.no/arbeider/la-ma-ta-da-med-til-byen-min
- JA 49: Rumpl · stil A · https://www.diko.co/work/rumpl
- JA 50: Artotel Group · stil A · https://fontsinuse.com/uses/59404/artotel-group-loyalty-program-campaign
- NEJ 51: Hans Brinker Budget Hotel · https://kesselskramer.com/project/worse
- JA 52: Re-turn · stil A · https://www.boysandgirls.ie/case-post/re-turn-it-right
- JA 53: Balettakademien · stil C · https://guldagget.se/bidrag/tuggummit/
- JA 54: Pavarotti Bar & Restaurant · stil C · https://www.kreativtforum.no/arbeider/musikk-suppe-2
- JA 55: ManyPets · stil C · https://www.creativeboom.com/inspiration/insure-your-happiness/
- JA 56: MOJU · stil C · https://marcommnews.com/moju-unveils-new-brand-platform-bring-on-the-boom/
- NEJ 57: Craft Sportswear · stil C · https://guldagget.se/bidrag/the-right-shoe/
- JA 58: Truvia (Silver Spoon) · stil C · https://www.marketing-beat.co.uk/2023/08/29/silver-spoon-truvia-witty-ooh/
- NEJ 59: A&Til · stil C · https://creativecircle.dk/arbejder/a-og-til-har-du-brug-for-en-a-kasse/
- NEJ 60: Negotia · stil C · https://www.kreativtforum.no/arbeider/du-trenger-ikke-fagforening
- NEJ 61: Maja · stil C · https://www.kreativtforum.no/arbeider/utendors-med-utestemme
- NEJ 62: Denver Water · stil C · https://sukle.com/work/denver-water
- JA 63: Plum Guide · stil C · https://creativebloq.com/news/terrifying-holiday-ads
- NEJ 64: Deutsche Bundesbahn · stil C · https://fontsinuse.com/uses/36506/deutsche-bundesbahn-ads-1974-1975
- NEJ 65: Meela · stil C · https://guldagget.se/bidrag/find-the-one/
- NEJ 66: Network Norway · stil D · https://www.kreativtforum.no/arbeider/100-prosent-dekning-pa-kontoret
- NEJ 67: StreetEasy · stil D · https://gdusa.com/mother-and-streeteasy-capture-downsides-of-leaving-nyc/
- NEJ 68: Whitefish Credit Union · stil D · https://oaaa.org/creative-library/new-to-missoula/
- NEJ 69: BBC Philharmonic Orchestra · stil D · https://fontsinuse.com/uses/79294/bbc-philharmonic-orchestra-2025-26
- JA 70: Treatwell · stil E · https://www.marketing-beat.co.uk/2025/03/12/treatwell-encourages-londoners-to-boost-their-confidence-with-self-care/
- JA 71: Butternut Box · stil E · https://oneday.agency/out-of-home-cases/butternut-box-ooh-campaign
- JA 72: Trøndelag Reiseliv · stil E · https://www.kreativtforum.no/arbeider/ny-profil-og-lanseringskampanje-for-trondelag-reiseliv
- JA 73: Daniel Stowe Conservancy · stil E · https://oaaa.org/creative-library/daniel-stowe-conservancy-rebrand-campaign/
- JA 74: Snowbird · stil E · https://buildbetterwebsites.substack.com/p/2-brands-that-turned-bad-situations
- NEJ 75: Tourism Tasmania · stil E · https://campaignbrief.com/tourism-tasmania-builds-on-success-of-come-down-for-air-platform-in-new-work-via-bmf/
- JA 76: ITCH · stil E · https://marcommnews.com/itch-debuts-first-advertising-campaign-from-now/
- JA 77: Lucky Saint · stil E · https://www.marketing-beat.co.uk/2024/01/18/lucky-saint-dry-january/
- NEJ 78: Air Transat · stil E · https://www.famouscampaigns.com/2026/12/the-45-best-billboards-of-2026/
- JA 79: ITCH · stil E · https://marcommnews.com/itch-debuts-first-advertising-campaign-from-now/
- JA 80: Pip & Nut · stil E · https://www.marketing-beat.co.uk/2025/01/06/pip-and-nut-who-wot-why/
- NEJ 81: Tourism Tasmania · stil E · https://campaignbrief.com/tourism-tasmania-builds-on-success-of-come-down-for-air-platform-in-new-work-via-bmf/
- JA 82: Nebraska Tourism Commission · stil E · https://thepointsguy.com/news/nebraska-tourism-campaign
<!-- ANNONSVAL SLUT -->
