"""Teknikbanken: bevisade tekniker/metoder för video och karuseller (krokar, retention, vändningar, CTA, struktur …).
Skriver library/techniques/LIBRARY.json + en beskrivning per teknik (library/techniques/<id>.md).

Lägg till en teknik: en ny rad i TEKNIKER nedan (se skills/teknik), kör
  python library/techniques/make_library.py && python library/tools/build_catalog.py

Fält: id (teknik.<slug>), namn, roll (krok/retention/vändning/bevis/cta/struktur/övergång/text), medium (video/carousel),
kort (en mening), hur (vad som händer, steg), varför (psykologin), tajming, tecknat (så bygger vi det i kod), filmat
(så spelar vi in det), golfkuponger (konkret idé för oss), taggar, bevis (källa: länk/kreatör/likes/datum eller egen
godkänd film), preview (bara egen bild – aldrig kreatörens video/bilder), exempel (våra mallar/filmer som använder den),
tillagd (datum, standard TILLAGD).

Status: varje teknik som läggs in är godkänd (verified) – Jonas skickar bara bevisade tekniker. Vårt eget utförande
(video/bilder) är en annan sak: `eget_exempel` säger "ej byggt än" tills en egen film med tekniken godkänts
(lägg då filmen som bevis med "godkänd" och gärna en preview ur den).
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MAVITA = {"källa": "https://www.instagram.com/reel/DeKwHHlPu0i/", "kreatör": "Maria Valeria Simonelli (@mavasimonellis)",
          "likes": 7921, "kommentarer": 79, "datum": "2026-10-06", "lokal_kopia": "work/references/instagram-DeKwHHlPu0i/",
          "notering": "Utbildande reel om hooks – 6 klipp, snitt 3,1 s per klipp. Vi lånar greppen, aldrig bilder/formuleringar/ljud."}
YST = {"källa": "https://www.instagram.com/p/Dd6b1iSEWbC/", "kreatör": "Your Social Team | Manu Muraro (@yoursocialteam)",
       "likes": 2020, "kommentarer": 1405, "datum": "2026-09-30", "lokal_kopia": "work/references/instagram-Dd6b1iSEWbC/",
       "notering": "Karusell (8 slides, 2 med video) om visuella karusell-trender oktober 2026. Kommentarerna (1405 på 2020 "
                   "likes) kommer från 'kommentera DROPS'. Vi lånar greppen, aldrig bilder/formuleringar."}
SPOTIFY = {"källa": "https://storage.googleapis.com/pr-newsroom-wp/1/2023/03/New-Home-Feed_FTR-Sizzle-Video.mp4",
           "kreatör": "Spotify (officiell sizzle-film, Stream On 2023 – 'New Home Feed')", "likes": None, "kommentarer": None,
           "datum": "2023-03-08", "lokal_kopia": "work/references/spotify-new-app-reveal/",
           "notering": "55 s, 16:9, inga hårda klipp – bara mjuka övergångar. Publicerad i Spotifys pressrum "
                       "(https://newsroom.spotify.com/2023-03-08/new-home-page-scroll-clips-previews/); länken återfunnen "
                       "2026-12-02 och verifierad mot filen (samma storlek och längd). Siffror saknas (ingen social post). "
                       "Inspo för app-lanseringar. Vi lånar greppen, aldrig Spotifys färger, bilder, formuleringar, ljud eller logga."}
EPASSI = {"källa": "https://www.youtube.com/watch?v=WJbm3E0op1E", "kreatör": "Epassi (officiell kanal) – Så här fungerar Epassiappen",
          "likes": None, "kommentarer": None, "visningar": 17310, "datum": "2022-12-19",
          "lokal_kopia": "work/references/youtube-WJbm3E0op1E/",
          "notering": "60 s, 16:9, musik utan röst (110 BPM). Svävande 3D-iPhone med appens riktiga skärmar på mörkgrått; "
                      "nedbruten med rea-video 2026-11-27. Vi lånar greppen, aldrig Epassis färger, bilder, formuleringar eller musik."}
EGEN = lambda film, datum="2026-10-14": {"källa": film, "kreatör": "Golfkuponger (egen film)", "godkänd": f"Jonas {datum}"}
TILLAGD = "2026-10-14"

TEKNIKER = [
    # ---------- från referenser ----------
    dict(id="teknik.ord-knapps-bort", namn="Ett ord knäpps bort och vänder budskapet", roll="krok", medium=["video", "carousel"],
         kort="En rad med ett negerande ord ('INTE') står i bild – en gest knäpper bort ordet och budskapet vänder.",
         hur="1) Raden visas komplett ('This is NOT a hook'). 2) Personen/figuren knäpper, pekar eller sveper på ordet. "
             "3) Ordet flyger ut ur bild (rotation + rörelseoskärpa), de andra orden glider ihop. Karusell: slide 1 med ordet, slide 2 utan.",
         varför="Tittaren hinner läsa påståendet och blir överraskad när det ändras – en mikroförvåning de första 2 sekunderna "
                "som skapar nyfikenhet. Fysisk interaktion med text känns 'gjord för dig'.",
         tajming="Raden ≥ läsregeln (~2 s) innan ordet åker; bortknäppet 0,2–0,3 s; ny rad står 1–1,5 s.",
         tecknat="Tourleif (expr 'lurig') knäpper med fingret; ordet = eget <span> som animeras ut; övriga ord flyttas med samma easing.",
         filmat="Personen gör en tydlig knäppgest mot tomrummet bredvid huvudet; texten läggs efteråt synkad till bildrutan där fingret träffar.",
         golfkuponger="'FRISKVÅRD ÄR INTE GOLF' → INTE knäpps bort → 'FRISKVÅRD ÄR GOLF'. Eller 'GOLF ÄR INTE FÖR ALLA' → 'GOLF ÄR FÖR ALLA'.",
         taggar=["hook", "krok", "text", "gest", "negation", "överraskning", "kinetisk typografi"], bevis=MAVITA),
    dict(id="teknik.text-poppar-pa-gest", namn="Text poppar upp på en gest", roll="krok", medium=["video"],
         kort="Texten dyker upp exakt när personen knäpper/pekar/klappar – som om gesten skapade den.",
         hur="Personen gör en gest mot en tom yta; texten skalar in med studs på gestens bildruta, med ett kort pop-ljud.",
         varför="Orsak–verkan fångar ögat; tittaren förstår direkt vart den ska titta och att videon är 'gjord'.",
         tajming="Texten in inom 1–2 bildrutor efter gesten; studs 0,25 s; ljud på samma bildruta (aldrig före).",
         tecknat="Tourleif pekar (expr 'glad'/'blinkar'); text in med eBack vid exakt tid.", filmat="Spela in gesten mot en lugn bakgrund med luft bredvid personen för texten.",
         golfkuponger="Hook: knäpp → '3 SAKER OM FRISKVÅRDSBIDRAGET'. Eller pekar → 'VISSTE DU DET HÄR?'",
         taggar=["hook", "krok", "text", "gest", "pop", "studs"], bevis=MAVITA),
    dict(id="teknik.bilden-trycks-isar", namn="Bilden trycks isär med händerna", roll="retention", medium=["video"],
         kort="Personen 'trycker' bildens kanter inåt/utåt med händerna – svarta kanter kommer in och texten står mellan händerna.",
         hur="1) Personen höjer händerna mot bildens kanter. 2) Bilden beskärs (svart in från sidorna) i takt med händerna. "
             "3) Texten centreras i det kvarvarande fönstret.",
         varför="Bryter bildens 'fjärde vägg' – oväntad formändring som återställer uppmärksamheten mitt i videon (retention).",
         tajming="Rörelsen 0,4–0,6 s; håll 1,5–2 s; släpp tillbaka.", tecknat="Tourleif med händerna utåt; maska/beskär scenen med två svarta rektanglar som följer händerna.",
         filmat="Händerna mot kamerans kanter, stilla kamera (stativ) så att maskningen blir ren.",
         golfkuponger="Mitt i en tipsfilm: händerna trycker isär → 'DETTA MISSAR ALLA'.",
         taggar=["retention", "övergång", "fjärde väggen", "beskärning", "gest"], bevis=MAVITA),
    dict(id="teknik.text-foljer-personen", namn="Texten följer med personen", roll="retention", medium=["video"],
         kort="Texten sitter fast vid personen (bröstet, bredvid huvudet) och följer med när hen går in i bild eller rör sig.",
         hur="Personen går in i bild framför en lugn vägg; texten glider med i samma fart (spårning) eller sitter på kroppen.",
         varför="Texten blir en del av scenen i stället för ett lager ovanpå – ser påkostat ut och håller blicken på personen.",
         tajming="Hela promenaden 2–4 s; texten läsbar hela tiden (läsregeln).",
         tecknat="Text i samma <g>-transform som figuren.", filmat="Lugn bakgrund, personen rör sig i sidled; spåra med verktyget för rörelse/embedded-captions (text bakom/vid motivet).",
         golfkuponger="Golfare går över green, texten 'FÖRSTA RUNDAN = FRISKVÅRD' följer med.",
         taggar=["retention", "tracking", "spårning", "text", "rörelse", "embedded captions"], bevis=MAVITA),
    dict(id="teknik.cirkel-cta-redigeringsvy", namn="Avslutning: cirkel + CTA i redigeringsvy", roll="cta", medium=["video"],
         kort="Bilden krymper till en cirkel med ansiktet; CTA:n ('spara & följ') skrivs fram i en textruta med markeringshandtag och muspekare.",
         hur="1) Helbild → cirkelmask som krymper mot centrum (svart runt). 2) En textruta med streckad markering ritas, "
             "texten skrivs fram, muspekaren klickar.",
         varför="Ser ut som att man tittar in i redigeringen – ärligt/'creator'-känsla som gör CTA:n mindre säljig; cirkeln personifierar avsändaren.",
         tajming="Krympning 0,5 s; CTA ≥ läsregeln; klick sist.", tecknat="Tourleif i cirkel; textruta + pekare i SVG.",
         filmat="Avslutningsbild av personen; resten grafik.", golfkuponger="Cirkel med Tourleif: 'SPARA & FÖLJ FÖR FLER GOLFTIPS' – före slutbilden.",
         taggar=["cta", "avslutning", "follow", "spara", "redigering", "muspekare", "cirkel"], bevis=MAVITA),
    dict(id="teknik.samma-rad-ny-lek", namn="Samma rad – ny visuell lek var 2–3 s", roll="struktur", medium=["video"],
         kort="Hela videon upprepar samma korta rad, men varje klipp visar ett nytt sätt att animera den.",
         hur="Välj en rad (t.ex. 'This is a hook'). Klipp 1–6: ny miljö/vinkel + ny textlek (gest, bortknäpp, tryck isär, följ person, cirkel).",
         varför="Tittaren vill se 'nästa trick' – tydlig mönsterbrytning var 2–3 s utan att budskapet blir rörigt. Bra för sparningar (lärande).",
         tajming="6 klipp à 2–4 s (snitt ~3 s); samma textstil genom hela.", tecknat="Tourleif i olika poser/miljöer, samma rad.",
         filmat="En inspelningsdag: 5–6 korta tagningar med olika gester mot samma tomma yta.",
         golfkuponger="'GOLF FÖR FRISKVÅRDSBIDRAGET' i sex varianter (dörr, mobil, green, chefen, kupong, cirkel-CTA).",
         taggar=["struktur", "retention", "lista", "lärande", "mönsterbrytning", "sparningar"], bevis=MAVITA),
    # ---------- @yoursocialteam: visuella karusell-trender (2026-09-30) ----------
    dict(id="teknik.trendlista-karusell", namn="Numrerad lista-karusell: 'X saker – spara detta'", roll="struktur",
         medium=["carousel"],
         kort="Slide 1 lovar en lista och ber om sparning; en sak per slide med stor nummer-etikett, exempelbild och två rader varför; sista slide = CTA.",
         hur="1) Krok: stor rubrik ('De här … går viralt just nu') + handskriven rad 'spara detta om du …' + en hand som pekar. "
             "2) Slide 2–7: rosa pill-etikett ('ETT', 'TVÅ' …), stor rubrik, en solfjäder av 3–5 exempelkort, 2–4 rader förklaring. "
             "3) Sista slide: erbjudandet + 'kommentera ORDET'.",
         varför="Löftet om en lista gör att man sveper till slutet (svep = tid i inlägget); 'spara detta' ger sparningar, "
                "som algoritmen väger tungt. Samma layout på varje slide gör den lätt att läsa.",
         tajming="Karusell: 6–8 slides. Som video: ~2,5–3 s per punkt (läsregeln).",
         tecknat="Layout i HTML/SVG: pill-etikett, serif-rubrik, kort i solfjäder (rotation -8°…+8°), förklaring i sans. Tourleif kan peka på slide 1.",
         filmat="Exempelkorten kan vara foton ur mediabanken/klubbilderna.",
         golfkuponger="'6 banor du måste spela i höst – spara detta om du har friskvårdsbidrag kvar'. Eller '5 sätt att använda friskvårdsbidraget på golf'.",
         taggar=["struktur", "lista", "listicle", "spara", "sparningar", "karusell", "nummer", "save this"], bevis=YST),
    dict(id="teknik.kommentera-ordet", namn="CTA: 'Kommentera ORDET så skickar vi …'", roll="cta", medium=["carousel", "video"],
         kort="Sista slide/sista sekunderna: 'kommentera GOLF så skickar vi X' – en automatisk DM skickar länken till alla som kommenterar.",
         hur="Ett kort, versalt ord inom citattecken som CTA + vad man får (lista, mall, rabattkod). Kräver auto-DM "
             "(Meta: automatiska svar/kommentarstrigger eller verktyg som ManyChat).",
         varför="Kommentarer är den starkaste signalen till algoritmen, och tröskeln är bara ett ord. Beviset: 1405 kommentarer på "
                "2020 likes (normalt ~3–5 %).",
         tajming="Sista slide eller sista 2–3 s före slutbilden; ordet stort och i färgruta.",
         tecknat="Ordet i färgad ruta (samma som {ord} i våra texter); Tourleif håller upp en skylt.",
         filmat="Avslutningsbild med ordet stort.",
         golfkuponger="'Kommentera GOLF så skickar vi listan med alla 300+ banor.' Sätt upp auto-DM innan inlägget publiceras.",
         taggar=["cta", "kommentarer", "engagemang", "dm", "nyckelord", "comment to get", "manychat", "lead"], bevis=YST),
    dict(id="teknik.sten-sax-pase", namn="Sten, sax, påse – två val", roll="krok", medium=["carousel", "video"],
         kort="Två händer från var sin sida spelar sten-sax-påse; över varje hand står ett val ('[gör så här]' vs '[gör så här]').",
         hur="Ljus bakgrund, en hand in från vänster och en från höger, valen som två korta rader ovanför. Nästa slide/sekund: vinnaren.",
         varför="Alla förstår sten-sax-påse direkt (stark visuell referens) – jämförelsen blir en lek i stället för en reklamtabell.",
         tajming="Video: hand-in 0,4 s, 'sten, sax …' 3 slag à 0,3 s, resultat ≥ läsregeln.",
         tecknat="Tourleif-händer (handskar) i tecknad stil; eller Tourleif vs Chefen.",
         filmat="Två riktiga händer mot en färgad vägg, stativ.",
         golfkuponger="'[Betala golfen själv]' (sax) vs '[Låt chefen betala]' (sten) – chefens hand vinner.",
         taggar=["krok", "jämförelse", "val", "händer", "hand core", "sten sax påse", "versus"], bevis=YST),
    dict(id="teknik.malningsmeme-zoom", namn="Målningsmeme – zooma i en klassisk målning", roll="struktur", medium=["carousel", "video"],
         kort="En klassisk målning; varje slide zoomar in på en person med en rad som följer blickarna ('I den här bilden …', 'han tittar på …') – sista slide visar produkten.",
         hur="1) Hela målningen + 'I den här bilden …'. 2–4) Utsnitt på personerna, texten följer vem som tittar på vem. "
             "5) Produkten i målningen + 'kommentera ORDET'.",
         varför="Oväntat och lekfullt sätt att visa vad man säljer; igenkänd meme-form + nyfikenhet på vem som tittar på vad.",
         tajming="5 slides; video: 2–2,5 s per utsnitt med mjuk zoom.",
         tecknat="Måla om ett verk i public domain i kod eller använd en fri reproduktion (upphovsman död > 70 år) – aldrig en bild med upphovsrätt.",
         filmat="–", golfkuponger="'I den här bilden … han tittar på henne … hon tittar på greenen … och alla tittar på friskvårdsbidraget som brinner inne 31 dec.' Se även teknik.konstverk-hyllning.",
         taggar=["struktur", "meme", "konst", "målning", "zoom", "humor", "public domain", "vintage art"], bevis=YST),
    dict(id="teknik.story-grab", namn="Story Grab – någon tar sig ur Instagram-gränssnittet", roll="krok", medium=["carousel", "video"],
         kort="Bilden ser ut som Instagram (story-cirklar, användarnamn, låtrad) – personen i bilden sträcker sig upp och tar tag i en story-cirkel.",
         hur="Rita en story-rad ovanpå ett foto; personens arm/hand ligger ovanpå gränssnittet (maskad) så att hen 'håller' en cirkel.",
         varför="Ser ut som appen själv men något är fel – stör scrollen och får folk att stanna. Välgjord ser den påkostad ut.",
         tajming="Karusell: en slide. Video: armen sträcks upp 0,6 s, cirkeln dras ner.",
         tecknat="Tourleif sträcker sig upp och plockar en story-cirkel med en golfbana. Neutral iOS-känsla, inte pixelkopia.",
         filmat="Foto där personen sträcker upp armen (frilagd arm ovanpå gränssnittet).",
         golfkuponger="Story-raden visar fyra banor (Ullna, Bro Hof …); golfaren tar ner Bro Hof-cirkeln: 'Nästa runda?'.",
         taggar=["krok", "ios core", "gränssnitt", "ui", "story", "fjärde väggen", "scrollstopp"], bevis=YST),
    dict(id="teknik.folj-linjen", namn="Välj och följ linjen", roll="retention", medium=["carousel", "video"],
         kort="'Välj en emoji och följ linjen' – trassliga linjer från 3–4 val leder till varsitt svar.",
         hur="Vänster: emojis/val. Linjer som korsar varandra. Höger: svaren. Kan löpa över två slides.",
         varför="Tittaren gör något (följer linjen med blicken/fingret) = mer tid på inlägget, som algoritmen belönar; personligt svar.",
         tajming="Video: varje linje ritas 1–1,5 s, svaret poppar när linjen når fram.",
         tecknat="SVG-banor med stroke-dashoffset; tre färger.", filmat="–",
         golfkuponger="'Välj en klubba och följ linjen – där spelar du nästa gång' → tre banor.",
         taggar=["retention", "interaktiv", "spel", "följ linjen", "labyrint", "tid i inlägget", "interactive carousel"], bevis=YST),
    dict(id="teknik.svep-for-att-avsloja", namn="Svep för att avslöja", roll="retention", medium=["carousel"],
         kort="En slide uppmanar 'öppna den!' eller 'håll prickarna och dra' – svaret/belöningen syns först på nästa slide (lyckokaka som öppnas).",
         hur="Slide A: stängt föremål (lyckokaka, kuvert, present) + 'Svep för att öppna'. Slide B: föremålet öppet + budskapet. "
             "Variant: en prickad linje som går över kanten till nästa slide.",
         varför="Nyfikenhet (öppen loop) driver svepet; varje svep räknas som interaktion och tid.",
         tajming="2 slides; det öppna föremålet på exakt samma plats som det stängda.",
         tecknat="Samma objekt i två lägen; prickad linje som korsar slidekanten.", filmat="Foto av föremålet stängt/öppet.",
         golfkuponger="Lyckokaka 'Öppna den!' → lappen: 'Ditt friskvårdsbidrag räcker till golf. Före 31 dec.'",
         taggar=["retention", "interaktiv", "avslöja", "reveal", "nyfikenhet", "svep", "swipe", "lyckokaka"], bevis=YST),
    dict(id="teknik.panorama-over-slides", namn="Panorama – någon går genom slidesen", roll="retention", medium=["carousel"],
         kort="En sammanhängande panoramabild delad i slides; en person/ett föremål vandrar från slide till slide och texten byts.",
         hur="En bred bild (n × 1080 px) skärs i n slides; motivet placeras så att det korsar skarvarna. Text per slide.",
         varför="'Hur gjorde de det här?' – sömlöst svep håller kvar tittaren längre (algoritmen gillar det).",
         tajming="4–6 slides; motivet ska aldrig ha ansiktet exakt på en skarv.",
         tecknat="Bred SVG-scen som exporteras i bitar.", filmat="Panoramafoto av banan, frilagd golfare.",
         golfkuponger="Golfaren slår ut på slide 1, bollen flyger över alla slides och landar i koppen på sista (logga + CTA).",
         taggar=["retention", "panorama", "sömlös", "seamless carousel", "slide crossing", "svep"], bevis=YST),
    dict(id="teknik.sa-har-nara", namn="'Du är SÅ HÄR nära …'", roll="krok", medium=["carousel", "video"],
         kort="En hand som nyper ihop tummen och pekfingret, 'Du är SÅ HÄR nära …' – med liten text mellan fingrarna.",
         hur="Stor rubrik + hand i nypgest från kanten; mellan fingrarna en liten rad som avslutar meningen.",
         varför="Igenkänd 'hand core'-trend; nära mål = motivation att agera nu.",
         tajming="Video: handen glider in 0,5 s, fingrarna nyper ihop 0,3 s.",
         tecknat="Tourleif-hand (handske) som nyper.", filmat="Riktig hand mot pastellbakgrund.",
         golfkuponger="'Du är SÅ HÄR nära gratis golf' – mellan fingrarna: 'friskvårdsbidraget gäller till 31 dec'.",
         taggar=["krok", "hand core", "händer", "nära", "fomo", "this close"], bevis=YST),
    dict(id="teknik.zooma-for-ett-tecken", namn="'Zooma in för ett tecken'", roll="retention", medium=["carousel"],
         kort="'Zooma in för ett tecken att …' – svaret står pyttelitet (i handen/bollen), så man nyper in för att läsa.",
         hur="Rubriken uppmanar till zoom; en mycket liten text i bilden ('Gör det!').",
         varför="Tittaren interagerar fysiskt (zoomar) = längre tid och en liten belöning; delas för att det är kul.",
         tajming="En slide.", tecknat="Liten text inuti golfbollen/kupongen.", filmat="Foto av hand som håller något litet.",
         golfkuponger="'Zooma in för ett tecken att boka höstrundan' – i golfbollen: 'Boka nu ⛳'.",
         taggar=["retention", "zoom", "interaktiv", "dold text", "hand core", "zoom in for a sign"], bevis=YST),
    # ---------- våra egna godkända filmer ----------
    dict(id="teknik.spola-tillbaka-andra-chans", namn="Fel utfall → paus → spola tillbaka → rätt utfall", roll="struktur", medium=["video"],
         kort="Visa först vad som händer om man inte agerar, pausa, spola tillbaka filmen och visa samma situation med rätt val.",
         hur="1) Varv 1 slutar dåligt (förbudsmärke, gråt). 2) ❚❚ + 'Det här behöver inte hända dig'. 3) ◀◀ hela filmen baklänges. "
             "4) ▶ markera var vi landar, 2–3 lugna steg, rätt utfall.",
         varför="Förlustaversion först (känslan), sedan lösningen – tittaren upplever konsekvensen och lättnaden. Spolningen är ett visuellt wow.",
         tajming="Varv 1 ~10 s, paus 3,5 s (läsregeln), spolning 2 s, markera landningen ~1 s.",
         tecknat="Mall golfkuponger.template.arsskifte-spola (partPause/partRewind/partPlay).", filmat="Spela in två slut på samma scen; spolning i efterhand.",
         golfkuponger="Använd i Årsskiftet – spola tillbaka; fungerar för alla 'gör det i tid'-budskap.",
         taggar=["struktur", "spola tillbaka", "rewind", "andra chansen", "före/efter", "förlustaversion"],
         bevis=EGEN("work/gk-arsskifte (spola)", "2026-10-13"), preview="library/previews/golfkuponger.transition.spola-tillbaka.jpg",
         exempel=["golfkuponger.template.arsskifte-spola", "golfkuponger.transition.spola-tillbaka"]),
    dict(id="teknik.las-golf-tas-ifran", namn="Ge det goda – ta det ifrån en", roll="vändning", medium=["video"],
         kort="Låt tittaren känna det goda (golfbanan, 2–3 s, 'ååh golf') innan det tas ifrån hen med ett hårt stopp.",
         hur="Lugn vacker bild + glad musik → förbudsmärke/stopp slår ner, musiken tvärdör, rött larm.",
         varför="Kontrasten gör förlusten fysisk; utan den sköna stunden först blir stoppet bara ett stopp.",
         tajming="Det goda ≥ 2,5–3 s (Jonas: 'ååh golf'), stoppet slår ner på 0,25 s.",
         tecknat="golfkuponger.effect.forbud-larm.", filmat="Vacker banbild + grafiskt stopp ovanpå.",
         golfkuponger="Allt som brinner inne/tar slut: årsskiftet, kampanjslut.",
         taggar=["vändning", "förlust", "stopp", "förbud", "kontrast", "för sent"],
         bevis=EGEN("work/gk-arsskifte (spola)"), preview="library/previews/golfkuponger.effect.forbud-larm.jpg",
         exempel=["golfkuponger.effect.forbud-larm"]),
    dict(id="teknik.dorr-till-ingenting", namn="Dörren till ingenting", roll="krok", medium=["video", "carousel"],
         kort="En dörr/knapp märkt med det tittaren väntar sig ('FÖRMÅNSPORTAL') öppnas – bakom finns bara en tegelvägg och syrsor.",
         hur="Figuren öppnar dörren, dammpuff, tegelvägg + spindelnät, figuren blir förvånad, tystnad med syrsor – sedan lösningen.",
         varför="Igenkänd frustration som humor; tystnaden (syrsor) är skämtet och gör lösningen efteråt välkommen.",
         tajming="Öppning 0,6 s, tom vägg + syrsor ~2 s, sedan lösningen.", tecknat="partDoor i golfkuponger.template.chefen-betalar.",
         filmat="Riktig dörr som öppnas mot en vägg/garderob.", golfkuponger="'Ingen förmånsportal på jobbet?' (godkänd).",
         taggar=["krok", "humor", "tomt", "syrsor", "frustration", "problem"], bevis=EGEN("work/gk-chefen"),
         preview="library/previews/teknik.dorr-till-ingenting.jpg", exempel=["golfkuponger.template.chefen-betalar"]),
    dict(id="teknik.riktigt-flode-i-mobil", namn="Riktigt köpflöde i en tecknad mobil", roll="bevis", medium=["video"],
         kort="Visa det riktiga flödet (sajtens skärmar) i en tecknad mobil – kameran följer fingret, zoomar när något skrivs.",
         hur="Riktiga helsidesbilder från sajten; tryck med krusning, mjuk scroll, sidbyte, inzoomning på fältet, grön bock, mejlnotis med pdf.",
         varför="Bevisar att det är enkelt ('så här gör du') utan att hitta på gränssnitt; tecknad ram håller ihop stilen.",
         tajming="Ett steg per 0,6–1,2 s; tryck alltid inom safe zones.", tecknat="golfkuponger.scene.mobilflode-riktig-sajt.",
         filmat="Skärminspelning i stående format (riktig mobil).", golfkuponger="Köp direkt på golfkuponger.se (godkänd).",
         taggar=["bevis", "så gör du", "ui", "mobil", "köpflöde", "enkelt"], bevis=EGEN("work/gk-chefen"),
         preview="library/previews/golfkuponger.scene.mobilflode-riktig-sajt.jpg", exempel=["golfkuponger.scene.mobilflode-riktig-sajt"]),
    dict(id="teknik.vagg-av-allt", namn="Från en till alla – väggen", roll="bevis", medium=["video", "carousel"],
         kort="Börja på ett exempel, bläddra allt snabbare, zooma ut till en vägg av ALLA (banor/produkter) som bildar loggan.",
         hur="3 hjältebilder med frågor → accelererande bläddring → utzoom från sista bilden till väggen → bockar poppar → logga.",
         varför="Mängd visad i stället för påstådd ('300+') – överväldigande på ett bra sätt, och loggan knyter ihop allt.",
         tajming="Hjältar ~2 s/st, bläddring 3 s (0,3 s → 1 bildruta), utzoom 1,75 s.", tecknat="work/gk-banor (banor.js, prep.py, mosaik_alla.py).",
         filmat="Riktiga bilder krävs (alla klubbars bilder i work/_material/klubbar).", golfkuponger="'Spelat den här?' (godkänd).",
         taggar=["bevis", "mängd", "mosaik", "vägg", "utzoom", "alla", "logga"], bevis=EGEN("work/gk-banor"),
         preview="library/previews/teknik.vagg-av-allt.jpg"),
    dict(id="teknik.fragor-som-krok", namn="'Spelat den här? Eller den här?'", roll="krok", medium=["video", "carousel"],
         kort="Direkta ja/nej-frågor över starka bilder, en per 2 s – tittaren svarar tyst i huvudet och fastnar.",
         hur="Fråga 1 över bild 1, snabb panorering, 'ELLER DEN HÄR?' över bild 2 … plats-etikett under texten.",
         varför="Frågor aktiverar tittaren (självtest); igenkänning ('den har jag spelat!') ger kommentarer.",
         tajming="Läsregeln per fråga (~2 s); panorering 0,24 s.", tecknat="Fungerar även tecknat.", filmat="Starka banbilder.",
         golfkuponger="'Spelat den här?' (godkänd).", taggar=["krok", "fråga", "engagemang", "kommentarer", "igenkänning"],
         bevis=EGEN("work/gk-banor"), preview="library/previews/teknik.spelat-den-har-fragor.jpg"),
    dict(id="teknik.konstverk-hyllning", namn="Hyllning till ett känt konstverk", roll="krok", medium=["video", "carousel"],
         kort="Återskapa ett känt (fritt) konstverk med vår figur – igenkänningen stoppar scrollen, sedan bryts verket upp till verkligheten.",
         hur="Verket ritas i kod (aldrig nedladdat), figuren i verkets pose, verket rivs/öppnas till riktiga bilder.",
         varför="Omedelbar igenkänning + överraskning (vår figur i verket); delbart.",
         tajming="Verket 5–6 s med text, rivningen på ett ljudslag.", tecknat="work/gk-konstverk (Skriet).",
         filmat="–", golfkuponger="Skriet den 31 december (godkänd). Bara verk där konstnären dog för >70 år sedan.",
         taggar=["krok", "konst", "parodi", "igenkänning", "delbart", "public domain"], bevis=EGEN("work/gk-konstverk"),
         preview="library/previews/teknik.konstverk-hyllning.jpg"),
    # ---------- Spotify app-reveal (lokal fil, 2026-11-11) ----------
    dict(id="teknik.app-reveal-trailer", namn="App-reveal: en funktion per takt med mobilen i bild", roll="struktur", medium=["video"],
         kort="Lanseringstrailer: 'Möt nya …' → 'Introducerar …' → en funktion per 2–4 s (rubrik + mobilskärm) → 'Snart i din app' → logga.",
         hur="1) Varumärkesrad på svart. 2) Kort energistöt (bildvägg). 3) 'Möt nya …' i en glödande ring. 4) 'Introducerar…' ensamt. "
             "5) Kapitel: vänsterställd rubrik på 2–3 rader med nyckelordet i accentfärg, mobilen glider upp bredvid/under; "
             "mobilskärmen byts medan rubriken står. Meningen fortsätter över korten ('En ny start' → 'där du kan …'). "
             "Bakgrundens färgton skiftar per kapitel. 6) Avrundning ('Allt kommer snart till din app') → logga som krymper till en prick.",
         varför="Förväntan byggs som en filmtrailer; en funktion i taget går att läsa och komma ihåg; mobilen visar att det är på riktigt; "
                "den fortsatta meningen drar tittaren vidare till nästa kort; färgskiftet markerar nytt kapitel utan hårda klipp.",
         tajming="Referensen: 55 s – krok 4 s, 'Möt nya' 2,5 s, 'Introducerar' 2 s, funktionskort 3–6 s vardera (läsregeln), "
                 "slutrad 3,5 s, logga 5 s. I 9:16 för sociala medier: korta till 20–30 s, 4–5 funktioner.",
         tecknat="Riktiga skärmdumpar från appen i en mobilram (som golfkuponger.scene.mobilflode-riktig-sajt). 9:16: rubriken "
                 "överst i safe zone, mobilen under, centrerad. Bakgrunder = mjuka gradienter i våra färger. Kapitelbyte med "
                 "teknik.ringportal-kapitelbyte.",
         filmat="Skärminspelningar av appen (stående) i en mobilram; resten grafik.",
         golfkuponger="Lansering/uppdatering av Golfkuponger-appen: 'Möt nya Golfkuponger-appen' → 'Aktivera kupongen' → 'Se ditt saldo' "
                      "→ 'Greenfee. Range. Lektioner. Simulator.' → 'Ladda ner appen'. Påståenden enligt faktabanken (skills/golfkuponger-friskvard).",
         taggar=["struktur", "app", "lansering", "launch", "reveal", "trailer", "mobil", "mockup", "funktioner", "features",
                 "produktvideo", "uppdatering", "nyhet"],
         bevis=SPOTIFY, tillagd="2026-11-11"),
    dict(id="teknik.ringportal-kapitelbyte", namn="Ringportal – kameran dyker genom en glödande cirkel", roll="övergång", medium=["video"],
         kort="Glödande ringbågar snurrar in runt mitten, sluts till en cirkel och kameran dyker genom den – på andra sidan väntar nästa kapitel.",
         hur="1) Tunna, glödande ringbågar (olika radier, olika hastighet) roterar in. 2) De sluts till en ring som ramar in texten eller tomrummet. "
             "3) Ringen skalar upp förbi kameran (eller en liten cirkel i mitten växer) och avslöjar nästa scen/bakgrund. "
             "Variant: ringen krymper till en punkt → loggan.",
         varför="Samma övergång varje gång blir filmens 'leitmotiv' – tittaren lär sig att ett nytt kapitel börjar. "
                "Rörelse mot mitten drar blicken dit nästa text kommer. Känns premium utan bilder.",
         tajming="Bågarna in 0,8–1,2 s, genomdyket 0,4–0,6 s med ease-in. Referensen använder den 5 gånger på 55 s (var ~10:e s).",
         tecknat="HyperFrames/GSAP: SVG-cirklar med stroke-dasharray + rotation + glow (filter drop-shadow); scale 1→8 med clip-path "
                 "circle() för nästa scen. Färdig nära släkting: hf-skeletons.shader.sdf-iris (cirkulär iris-wipe med glödande ring).",
         filmat="Fungerar inte filmat – läggs som grafik över/mellan klipp.",
         golfkuponger="Ringen = golfhålet: bågarna sluts till koppen, kameran dyker ner i hålet → nästa kapitel. Eller golfbollen sedd uppifrån.",
         taggar=["övergång", "transition", "ring", "cirkel", "portal", "iris", "glöd", "glow", "kapitel", "premium", "loop"],
         bevis=SPOTIFY, tillagd="2026-11-11"),
    dict(id="teknik.ljudvag-runt-mobilen", namn="Ljudvågen pulsar runt mobilen medan ordet byts", roll="retention", medium=["video"],
         kort="Mobilen står still i mitten, ljudvågsstaplar på båda sidor pulsar i takt med musiken – ett ord ovanför byts per takt ('Musik' → 'Poddar' → 'Ljudböcker').",
         hur="1) Mobilen i mitten, stora staplar på båda sidor som speglar musikens nivå. 2) Ett kort ord ovanför byts på taktslag; "
             "mobilskärmen byts samtidigt. 3) Bakgrundens färg glider mot nästa ton för varje ord.",
         varför="Bilden rör sig hela tiden (staplarna) fast innehållet är stilla – ögat har något att följa; byten på taktslag "
                "ger rytm och känsla av 'mycket på kort tid'. Uppräkning av bredd i 3 ord.",
         tajming="Ett ord per 2,5–3 s (läsregeln för korta ord), byte exakt på taktslag; staplarna följer ljudet bildruta för bildruta.",
         tecknat="Staplarna från ljudfilens amplitud (ffmpeg/numpy → JSON per bildruta) eller audio-reactive i HyperFrames "
                 "(hyperframes-creative: audio-reactive visuals). Ordbyte med blur swap (nextphase.motiongraphics.device-blur-swap).",
         filmat="Mobilen filmad på stativ mot ren bakgrund; staplar och ord läggs på efteråt.",
         golfkuponger="'Greenfee' → 'Range' → 'Lektioner' → 'Simulator' ovanför mobilen med kupongen i appen; staplarna kan vara golfsvingens rytm.",
         taggar=["retention", "ljudvåg", "waveform", "audio-reactive", "takt", "beat", "uppräkning", "mobil", "app", "ordbyte"],
         bevis=SPOTIFY, tillagd="2026-11-11"),
    dict(id="teknik.bildvagg-energistot", namn="Bildvägg som energistöt", roll="retention", medium=["video"],
         kort="1–1,5 s där en vägg av stående bilder/klipp glider förbi i parallax – en kort energistöt i början och mitt i filmen.",
         hur="Ett rutnät av stående rutor (olika storlek, lite isär) rör sig snabbt diagonalt/uppåt i olika hastighet (parallax); "
             "rutorna bläddrar bild var 0,2 s. Sedan klipps det tillbaka till lugn grafik.",
         varför="Kontrasten mellan lugna grafikkort och en plötslig mängd människor/miljöer återställer uppmärksamheten och visar "
                "bredd ('för alla') utan att säga det.",
         tajming="1–1,5 s per gång, 2 gånger per film (efter kroken och mitt i). Skiljer sig från teknik.vagg-av-allt som bygger mot loggan som bevis.",
         tecknat="Parallaxrutnät i HyperFrames (släkt: nextphase.short.parallax-zoom / hyperframes.registry.parallax-unzoom) med våra bilder.",
         filmat="Korta stående klipp från bildarkivet (golfare, banor, range, simulator).",
         golfkuponger="Banor, golfare i olika åldrar, range och simulator från bildarkivet glider förbi i 1,2 s → 'Golf för alla. Via friskvården.'",
         taggar=["retention", "mosaik", "bildvägg", "parallax", "energi", "montage", "bredd", "människor"],
         bevis=SPOTIFY, tillagd="2026-11-11"),
    dict(id="teknik.text-oskarpa-och-sparring", namn="Text tonar med oskärpa och glesare bokstäver", roll="text", medium=["video"],
         kort="Rubriker kommer in med rörelseoskärpa i läsriktningen och går ut genom att bokstäverna glider isär och tonar bort.",
         hur="In: texten glider in 40–80 px från vänster med horisontell oskärpa som skärps, ord för ord. Ut: bokstavsavståndet ökar "
             "(letter-spacing +0,3 em) medan texten tonar till 0 – eller svischar ut åt sidan med oskärpa. Nyckelordet i accentfärg.",
         varför="Mjuka, filmiska textbyten utan hårda klipp; glesnandet signalerar 'nu tar det slut' och ger plats åt nästa rad.",
         tajming="In 0,4–0,5 s, ut 0,4–0,6 s; stå minst läsregeln (max(5/6, tecken/12) + 0,9 s).",
         tecknat="GSAP: filter blur + x in; letterSpacing + opacity ut. Nära släkting: nextphase.motiongraphics.device-blur-swap.",
         filmat="Läggs på i redigeringen.",
         golfkuponger="'Introducerar…' → glesnar bort → 'Nya Golfkuponger-appen'. Fungerar i alla lugna, premiumkänsliga filmer.",
         taggar=["text", "typografi", "oskärpa", "blur", "letter-spacing", "tracking", "premium", "kinetisk typografi"],
         bevis=SPOTIFY, tillagd="2026-11-11"),
    dict(id="teknik.callout-fran-skarmen", namn="Callout-linje från skärmen till etikett", roll="struktur", medium=["video"],
         kort="En tunn linje ritas från ett element på telefonens riktiga skärm till en kort etikett på färgplatta – en funktion i taget.",
         hur="Prick på skärmelementet → linjen ritas (stroke-dashoffset) → lodrät stapel vid plattan → plattan fylls från vänster "
             "(clip-path) → undertext tonar in. Linjens startpunkt räknas från 3D-telefonen varje bildruta (T3.projicera) så att den "
             "följer driften. Korsar linjen skärmens innehåll: gå runt telefonen i räta vinklar.",
         varför="Pekar ut exakt vad tittaren ska se i appen utan voiceover – fungerar ljudlöst och på hemsidor.",
         tajming="Linje 0,3 s, platta 0,35 s, undertext 0,2 s; stå läsregeln för rubrik + undertext tillsammans.",
         tecknat="work/gk-hemsida-loop/anim.html (linje(), visaEtikett()).", filmat="Läggs på i efterhand över filmad/3D-telefon.",
         golfkuponger="Hemsidans hero-loop: guldlinje från '3 000 SEK' till 'Välj belopp' på guldplatta.",
         taggar=["callout", "etikett", "linje", "pekare", "ui", "app", "3d-telefon", "så funkar det", "explainer", "ljudlös"],
         bevis=EPASSI, tillagd="2026-11-27"),
    dict(id="teknik.etikett-byter-sida", namn="Telefonen vänder – etiketten byter sida", roll="retention", medium=["video"],
         kort="Telefonen gör ett varv runt längdaxeln och landar på andra sidan av bilden; nästa etikett kommer in från motsatt håll.",
         hur="Varv 0,9 s (ease-in-out, skala +5 % mitt i) medan telefonen flyttas i sidled; skärmen byts när baksidan är vänd mot "
             "kameran. Förra etiketten tonar ut innan telefonen passerar den; nästa glider in 60 px från sin sida.",
         varför="Varje funktion får en ny komposition utan hårda klipp – ögat flyttar sig och vilar aldrig på samma ställe.",
         tajming="Varv 0,9 s; etikett ut 0,25 s före, in 0,3–0,4 s efter.", tecknat="golfkuponger.template.telefon3d + work/gk-hemsida-loop/anim.html (telefon()).",
         filmat="–", golfkuponger="Steg 1 → steg 2 i hemsidans hero-loop (köpvyn → 'Klart! 3000 kr har lagts till').",
         taggar=["övergång", "varv", "rotation", "3d-telefon", "skärmbyte", "komposition", "transition"],
         bevis=EPASSI, tillagd="2026-11-27"),
    dict(id="teknik.kladnypa-rad", namn="Klädnypa-rad med foton runt telefonen", roll="bevis", medium=["video", "carousel"],
         kort="En streckad lina med fotokort (klädnypor) hänger bakom telefonen och gungar in från sidorna – utbudet blir fysiskt.",
         hur="Lina som kvadratisk kurva bakom telefonen, 4–6 polaroidkort med liten rotation, dämpad pendel (sin × exp) när de "
             "kommer in; varje kort har namnet under bilden.",
         varför="Visar bredden i utbudet varmt och konkret i stället för en siffra – och ramar in appens skärm i mitten.",
         tajming="In 0,6 s per kort med 0,06 s förskjutning; pendeln klingar av på ~1 s.",
         tecknat="work/gk-hemsida-loop/anim.html (.pol).", filmat="Riktiga foton krävs.",
         golfkuponger="Steg 3 i hero-loopen: sex banfoton med banans namn runt Ullnas klubbsida.",
         taggar=["bevis", "utbud", "foton", "polaroid", "klädnypa", "lina", "banor", "mängd"],
         bevis=EPASSI, tillagd="2026-11-27"),
    dict(id="teknik.hand-kretsande-kort", namn="Hand med mobilen och kretsande kort", roll="bevis", medium=["video"],
         kort="En hand håller mobilen med produkten; runt handen och telefonen svävar små kort (loggor, banor) som tonar in, "
              "driver och tonar ut – bakom handleden och framför skärmen. Rubriken står still hela filmen.",
         hur="Frilagd hand + telefon i mitten, statisk rubrik + underrad med siffran (440+ / 300+). 6–10 kort åt gången i "
             "två lager (bakom handen och framför), de bakre lätt oskarpa; nya kort dyker upp hela tiden så att ögat letar "
             "efter sitt eget. Ingen klippning – all rörelse ligger i korten. Avslutas med logga.",
         varför="Mängden blir synlig och igenkännbar ('där är ju min bank/min bana') utan ett enda klipp, och handen gör "
                "produkten personlig: allt detta får plats i din hand. Stillastående text hinner läsas hela filmen.",
         tajming="Referensen: 17 s en enda bild, korten tonar in/ut löpande (~1–2 s livslängd), musik 120 BPM.",
         tecknat="Korten i three.js/HTML med perspektiv (work/gk-hand-banor).",
         filmat="Handen filmas på stativ mot enfärgad vägg och friläggs lokalt (hyperframes remove-background).",
         golfkuponger="'Hela Golfsverige. I handen.' – banfoton med klubbnamn kretsar runt appens klubblista (work/gk-hand-banor).",
         taggar=["bevis", "utbud", "hand", "mobil", "loggor", "kort", "banor", "mängd", "siffra", "integrationer"],
         bevis={"källa": "https://www.facebook.com/ads/library/?id=1842372220133953",
                "kreatör": "Spiris Visma – 'Byt till Spiris – behåll dina verktyg' (Meta-annons, SE)",
                "likes": None, "kommentarer": None, "visningar": None, "datum": "2026-11",
                "lokal_kopia": "work/references/signal-hand-banor/",
                "notering": "Jonas skickade en skärminspelning 2026-12-03; nedbruten med rea-video 2026-12-04. "
                            "Vi lånar greppet, aldrig Spiris färger, hand, formuleringar eller musik."},
         tillagd="2026-12-04"),
]


def bevis(t):
    """bevis är en dict eller en lista med dicts (flera reels med samma teknik)."""
    return t["bevis"] if isinstance(t["bevis"], list) else [t["bevis"]]


def md(t):
    bev = "\n\n".join("\n".join(f"- {k}: {v}" for k, v in b.items()) for b in bevis(t))
    ex = ", ".join(f"`{e}`" for e in t.get("exempel", [])) or "–"
    return f"""# {t['namn']}  (`{t['id']}`)

**Roll:** {t['roll']} · **Medium:** {', '.join(t['medium'])}

{t['kort']}

## Så går den till
{t['hur']}

## Varför den fungerar
{t['varför']}

## Tajming
{t['tajming']}

## Så bygger vi den
- **Tecknat:** {t['tecknat']}
- **Filmat:** {t['filmat']}

## Idé för Golfkuponger
{t['golfkuponger']}

## Bevis
{bev}

**Tekniken:** godkänd {t.get('tillagd', TILLAGD)} (bevisad – skickad/godkänd av Jonas).
**Vårt eget exempel:** {eget(t)}

Används i: {ex}
"""


def eget(t):
    """Tekniken är godkänd när den läggs in; vårt eget utförande (video/bilder) godkänns separat."""
    g = [b for b in bevis(t) if "godkänd" in b]
    return f"godkänt – {g[0]['källa']} ({g[0]['godkänd']})" if g else "ej byggt än – visa ett utkast och låt beställaren godkänna"


def main():
    items = []
    for t in TEKNIKER:
        slug = t["id"].split(".", 1)[1]
        (HERE / f"{slug}.md").write_text(md(t), encoding="utf-8")
        prev = t.get("preview")
        items.append({
            "id": t["id"], "name": t["namn"], "type": "technique", "medium": t["medium"][0],
            "formats": ["9:16", "4:5", "1:1"] if "carousel" in t["medium"] else ["9:16", "any"], "engine": "none",
            "description": f"[{t['roll']}] {t['kort']} Varför: {t['varför']}",
            "tags": ["teknik", t["roll"]] + t["medium"] + t["taggar"], "path": f"library/techniques/{slug}.md",
            "use": f"Läs library/techniques/{slug}.md. Golfkuponger: {t['golfkuponger']}",
            "requires": [], "cost": "free", "status": "verified", "verified_at": t.get("tillagd", TILLAGD),
            "preview": {"video": None, "still": prev} if prev else None,
            "notes": f"Tekniken är godkänd. Vårt eget exempel: {eget(t)}.",
            "teknik": {"roll": t["roll"], "medium": t["medium"], "tajming": t["tajming"], "bevis": t["bevis"],
                       "eget_exempel": eget(t), "exempel": t.get("exempel", [])},
        })
    data = {"kit": "techniques", "title": "Teknikbanken – bevisade tekniker och metoder",
            "source": {"name": "Content Engine", "url": "", "license": "Egen beskrivning; referensvideor bara lokalt (work/references)"},
            "items": items}
    (HERE / "LIBRARY.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(items)} tekniker -> library/techniques/LIBRARY.json")


if __name__ == "__main__":
    main()
