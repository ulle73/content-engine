# Ateljén i Claude, Codex och Content Engine

Arbeta från repots rot på datorn med materialet. I exemplen nedan betyder `atelje`
`.venv/Scripts/python.exe scripts/atelje.py`. Inget serverprogram krävs för chatten.
Samma underlag och beslut används i den lokala ägarvyn `/atelje/` i Content Engine.

## Från en vanlig beställning till material

1. Kör `atelje plan "Jonas beställning"`. Det ger aktuella preferenser, tidigare valda idéer,
   effekter och banträffar utan betald generering. Läs också den relevanta delen av
   `library/smak/jonas.md` och använd biblioteket som vanligt.
2. Tolka uppdraget i samtalet. Välj direkt det verktyg som hör till uppgiften nedan.
   Kombinera dem när det hjälper. För en friare film kan en finalist, den valda stilen
   och en verklig effekt användas i det vanliga filmprojektet.
3. Svaren är JSON med jobb-id och lokala filer. Visa bilder, filmklipp och förslag direkt i
   chatten. Låt Jonas svara med vanliga ord. Använd samma id för att registrera hans faktiska
   val. `atelje visa ID` hämtar jobbet. `atelje fortsatt ID` återupptar en avbruten körning.
   Vid fel finns loggen under `work/_atelje/jobb/ID/logg.txt`.

### Lokala kampanjer och svepberättelser

- ”Gör lokala annonser runt Ullna” → `atelje banor Ullna`, sedan
  `atelje lokal --bana ullna-gc --ort Stockholm`. Båda köpvägarna ingår. Ange
  `--kopvag direkt` eller `--kopvag portal` för enbart en. Upprepa `--bana` för
  flera områden och utelämna då ort. `--km 65` är standardradie fågelvägen.
  Kontrollera bilder och faktiska resmöjligheter, särskilt vid vatten. `banor --uppdatera`
  förnyar lokala registret. Alla valda klubbar kontrolleras mot sajten igen vid export.
- ”Gör en Gissa banan-karusell och en reel” → `atelje svep gissa --bana ullna-gc`.
  Andra berättelser är `slag`, `skap`, `tee` och `helg`. Standard är direktköp.
- Visa arket per köpväg, filmtext, eventuell inledning och portalens slutbild.
  `atelje utsnitt ID 40` skapar ett nytt bildmanus med annan slutbild.
  Efter att Jonas godkänt just det bildmanuset kör `atelje export ID --godkant-bildmanus`.
  Kontrollera filerna och omdömena i den returnerade versionen. Originalen ligger i
  `work/<film>/resultat/` och en zip per köpväg i jobbets mapp. Inget skickas till Meta.
  Lokal svepstatistik avser provvisningar. Registrera jämförbara annonsutfall i arbetsytan eller
  via `atelje utfall ID direkt --goal "köp" --audience "område och erbjudande" --period "datum" --variant KR --variantCount ANTAL --control KR --controlCount ANTAL`
  med faktiska kostnader och antal för varianten respektive den nationella annonsen.

### Kreativa val

- ”Ge mig helt olika idéer” → `atelje ide "målgrupp, produkt, mål och ramar"`.
  Använd för ett beställt idéarbete. Briefen går till OpenRouter i normalt 15 betalda anrop.
  Visa tre finalister och vad kritiken ändrade. `atelje val ID ja --nummer 2` markerar
  andra finalisten för produktion. `nej` avstår. Använd det valda manuset i /ny-video.
- ”Visa alternativ för bilden” → `atelje smak --bana ullna-gc --rubrik "Ut efter jobbet?" --rad "Ta med en vän."`.
  `atelje topp ID` ger tre av 20. `atelje val ID stil --nummer 8` sparar stilens
  faktiska nummer för kommande jobb. `--stil 0` väljer originalet för ett enskilt jobb.
- ”Jämför början i version 13 och 14” → `atelje smak --film gk-humor-01 --v1 13 --s1 0 --v2 14 --s2 0 --langd 3`.
  Synka samma händelse med respektive starttid. Valfria `--drag1 humor --drag2 voice`
  anger humor, berättarröst eller praktisk effekt (`real`) vid kända skillnader.
  Visa bara A och B inför ett blindval. För svaret ”B” kör `atelje val ID b --nummer PARNUMMER`
  med parets nummer från svaret, eller `skip` vid inget val. En prognos sparas före valet.
  Ett nytt par kräver två tidigare osedda filer för att ingå i träffsäkerheten.
- ”Lägg till min tagning” → `atelje effekt --video FIL --namn "Putt" --kamera "Följer åt höger" --traff 1.8 --start 30 --slut 62 --anvandningsratt`.
  Ange separat inspelning med `--ljud WAV --ljudtraff 0.3`, frilagd PNG med `--lager PNG`
  och känd kostnad i kronor med `--kostnad 300`. Använd material med reklamrätt.
  Visa klippet. För att frilägga en del av frysbilden går det också att ange konturen med
  `atelje frilagg ID '[[0.2,0.3],[0.8,0.3],[0.6,0.8]]'` med x och y som andelar av bilden.
  Efter Jonas ja, `atelje val ID ja`. Välj med `--effekt ID --text "Där satt den!"`
  till lokal eller svep. Till egen film eller 3D finns klipp, frysbild, eventuellt motiv
  och ljud samt `tajming.json` i effektmappen. `atelje val ID nej` tar effekten ur bruk.

## Drift

Lokala jobb och råmaterial ligger under gitignorerade `work/`. Spara även
`work/_atelje/val.sqlite3` och jobbmapparna vid datorbyte. Servern startas med
`.venv/Scripts/python.exe server.py` på localhost med projektets befintliga miljö.
Krav är FFmpeg och ffprobe på PATH, repots Pythonmiljö, materialindex, klubbpositioner
och lokala original. Render saknar dessa privata filer. Testerna körs med
`.venv/Scripts/python.exe manage.py test engine.atelje --settings=engine.test_settings`.

## Tidigare omdömen

Planeringen och smakvyn uppdaterar automatiskt den lokala profilen när källorna ändras.
`atelje historik` räknar om profilen på begäran. Träningsdata och mätningar sparas bara i
`work/_atelje/`. En körning behöver inga betalda anrop och skapar inga mediefiler.

- Annonsbilder hämtas ur `work/_annonser` för uttryckliga ja och nej i `library/annonser/omgangar`.
  Bildavtrycket kontrolleras. Dubbletter räknas en gång och motsägande svar hoppas över.
  Modellen mäter färgmättnad, kontrast och ljus. Den prövas med hela företag respektive
  annonsomgångar undanhållna. `company` och `batch` anger andelen ja–nej-kombinationer
  där ja fick högre poäng inom en undanhållen grupp av exempel. Lika poäng ger en halv träff.
  Båda resultaten ska vara bättre än slumpen för att startvikterna ska användas.
- Filmer får en separat modell med även rörelse och ljudnivå. Beslut i
  `granskning.json` och godkännanden med exakt filmatchning i `work/FILMER.md` har företräde.
  Varje projekt har en sammanlagd vikt på högst ett. Det jämförda projektet och andra filmer
  med samma gemensamma chattomdöme undantas från den historiska skattningen.
  Blindtestet undantar båda projekten i varje par med olika helhetsomdömen. Varje projektpar
  väger lika i andelen rätt. Historiska filmvikter används bara vid ett resultat över 50 %.
  Små underlag kan ge osäkra samband. Höj till exempel aldrig ljudnivån på grund av en modellvikt.
- `work/_atelje/chattomdomen.json` är ett privat urval av manuellt kontrollerade användarsvar.
  Ta med filen vid datorbyte. Varje svar anger källa,
  meddelandeavtryck, citat, ämne och versionsreferenser med filavtryck. Alla filer måste stämma.
  Ett gemensamt omdöme om flera format ger en observation. Delar två filmer på ett omdöme
  delas vikten. Positiva helhetsintryck med förbehåll får halv vikt. Motsägelser mellan
  chattsvar ger ingen ny träningsröst. Detaljer används enbart som exempel i planeringen.
  Inga chattomdömen ändrar godkännanden i arkivet.
- Planeringen söker också i `library/smak/jonas.md` och i versionskommentarer och dokumenterade
  detaljval. Använd relevanta exempel i beställningen. Utgå från vad Jonas faktiskt sade.
  Ett omdöme om en del gäller bara den delen. Utkast, versionsordning och AI-betyg ger inga röster.
- Historiken väger lättare efter hand som jämförbara A/B-val kommer in. Nya jämförelser av
  stillbild respektive film tränas var för sig. Tidigare omdömen räknas aldrig in som nya blindtest.

## Nya filmomdömen i chatten

På Jonas Windows-dator körs `ContentEngine-Filmomdomen` varje minut när kontot är
inloggat. Den behöver ingen öppen webbläsare eller Django-server. Vid installation på
en ny dator körs `./scripts/installera_chattomdomen.ps1` en gång från repot.
Pausa med `Disable-ScheduledTask -TaskName ContentEngine-Filmomdomen` och återuppta
med `Enable-ScheduledTask -TaskName ContentEngine-Filmomdomen`. Jobbet läser ikapp
sparade meddelanden vid nästa körning. Det finns ingen automatisk läsning från molnet.

- `scripts/chattomdomen.py` läser nya lokala JSONL-poster från Claude Code och Codex
  i Content Engine, även kontomappar i T3 och Threadlines. Codex-projekt identifieras via
  sessionshuvudet. Bara svar från användaren kan ge omdömen. Automatiken bygger på
  klienternas loggformat och svensk text. Uppdateringar av klienterna kan kräva anpassning.
- En länk till den låsta mp4-filen i svaret är säkrast. Det går också att känna igen
  levererade filer, versionsnummer och tydliga hänvisningar från användaren.
  Ett kort svar behöver en visad version i samma tråd inom sju dagar. Oklara val,
  underagenter, andra projekt och order om uppladdning ger inga röster.
- `work/_atelje/chatt-auto.json` innehåller lokala utdrag med källrad och filavtryck.
  `chattstatus.json` håller läspositioner och senaste kontroll. Inga nya chattdata
  checkas in. Smakvyn visar jobbets status och räknare. En otydlig versionskoppling
  kan ge en räknad avvikelse men inget träningsunderlag. Alla formuleringar känns inte igen.
- Vid nya kopplingar byggs profilen om och blindtestet körs före eventuell rangordning.
  En versions officiella beslut har fortsatt företräde. Filmer flyttas, ändras eller
  publiceras aldrig av insamlingen.
