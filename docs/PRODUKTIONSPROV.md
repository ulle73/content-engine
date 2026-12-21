# Ögonblick och rörelseprov

I Ateljén under Smak kan ägaren spela upp tidsavsnitt i låsta versioner. En länk pekar på originalet och tar ingen extra videoplats. Vid en ny beställning söker `python scripts/atelje.py plan "boll som landar på en golfbana i motljus"` efter motiv, liknande omdömen och tidigare uppskattade alternativ. Uppgifterna i `work/` stannar lokalt.

## Från storyboard till prov

`python scripts/storyboard.py work/<film>` väljer ett avsnitt på högst tre sekunder och skriver `out/rorelseprov.json`. Vid godkänd storyboard används projektets `src/film.html` med SCENE.renderAt, #stage och `out/mix.wav`. Det går också att använda en synkroniserad tidslinje från en annan renderare som `out/prov-underlag.mp4` med ljud. En explicit `--provfilm` och eventuell `--provljud` utgår från filmens nollpunkt. Video som bara använts som storyboardreferens blir aldrig automatiskt provfilm.

Saknas underlag för standardvägen vid godkännandet tittar det befintliga lokala insamlingsjobbet efter filerna igen. Detta gäller oförändrad godkänd storyboard i film.json. Kontrollera fältet status i provets JSON. Bara ett färdigt prov har en aktuell länk till `out/rorelseprov.mp4`. Ett prov är inget slutgodkännande.

## När en version sparas

Granskaren mäter förändringar och uppskattar ljudanslag i relation till klipp, stopp och riktningsbyten. Plus betyder att ljudet kommer senare. Vid 24 bilder/s är en bildruta ungefär 42 ms. En matchning kan vara en tillfällighet. Avsiktliga fördröjningar, snabba klipp, kamerarörelse och flera föremål kräver visuell kontroll. Analysen görs på upp till 120 sekunder. Den kreativa bedömningen tittar särskilt på kontakten med underlaget.

Textlager i `lager/9x16/rader/titel-0.png`, `titel-1.png` och motsvarande formatmappar ska ha samma storlek som bilden och genomskinlig bakgrund. Granskaren mäter avstånd i alfakanalen och gör en oberoende uppskattning på exporterade bildrutor där OCR hittat rader. Svårläst bakgrund kan ge okänt.

## Omdömen

En tidsatt kommentar kan påverka en enskild effekt i båda riktningarna. Saknas en tidsmarkering används en entydig scen i sparat bildmanus eller en uttryckligt nämnd inledning. Bedömningen vägs per projekt. Vid automatisk prognos undantas det aktuella projektet och kopior av samma fil.

Ett entydigt svar ”Godkänd” eller ”Underkänd” direkt på en enda verifierad leverans i lokal Claude eller Codex kan sätta ett hittills obestämt versionsbeslut. Ett tidigare manuellt beslut eller en återställning till utkast har företräde. Smak och leverans hålls åtskilda vid detaljkritik. Om underlaget är oklart går det att ange beslut i Versionsarkivet.

## Bildsök, inspiration och affärsresultat

- `python scripts/material.py bildsok "två personer som går i motljus med plats för rubrik" --format 4:5` söker i det lokala materialindexet. Med `--uppdatera` läses källorna om. En lugn yta är en uppskattning. Kontrollera rättigheter och utsnitt före användning.
- `python scripts/annonser.py byggd <omgång> <nummer> work/<projekt> --fil work/<projekt>/resultat/<fil>.jpg --omdome godkänd` kopplar ett uttryckligt slutomdöme till exakt fil. Upprepa --fil för fler bedömda format. Referensens ja/nej är separat.
- Vid import i `library/ideas/resultat.py` kan varje rad innehålla `mal`, `malgrupp`, `kopvag` och `varde` i kronor. I `riktningar.py` och `batch.py planera` väljer `--mal`, `--malgrupp` och `--kopvag` jämförelse. Mål kan vara uppmärksamhet, intresse, köp eller försäljning. Saknade eller svaga jämförelser ger neutral ranking. Försäljning per annonskrona visar intäkter före kostnader och marginal. Ingen publicering görs.
