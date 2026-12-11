---
name: ljud
description: Regler och arbetsgång för ljud i video och annonser – musik, ljudeffekter, mixning, loudness, synk, licenser och ljudkällor. Använd ALLTID när en video får ljud (musik, SFX, voice-over), när ljud ska väljas, bytas eller mixas, och när någon säger att ljudet låter fel.
---

# Ljud i video – regler och arbetsgång

> Bygger på professionella källor (`REFERENS.md`) och på det ägaren sagt om våra egna filmer.
> Siffrorna är startpunkter, men lärdomarna under 0 är hårda regler.

## 0. Hårda regler

1. **AI:n kan inte lyssna.** Mät allt (nivåer, synk, takt), men låt en människa välja med öronen.
   Gör en **ljudprovning** innan ljud spikas: varje kandidat i sitt moment, numrerad i bild
   (t.ex. "HELLJUS H1–H6", "SIKTE S1–S6"), så svarar beställaren med ett nummer. Säg alltid att du inte har lyssnat.
2. **Bara riktiga, producerade ljud** – aldrig ljudeffekter syntetiserade i kod (numpy-pip, sinus-ping, brus-whoosh).
   De lät "konstiga" och oproffsiga (FAIV, 2026-10-12). Kod får klippa, flytta, tonhöjdsjustera och mixa riktiga ljud.
3. **Färre ljud.** Ett hjältljud per moment. Välj det minsta antal effekter som berättar scenen.
   Murchs "lag om två och en halv": fler än ~2,5 likartade lager samtidigt blir gröt.
4. **Filmen ska fungera utan ljud.** Budskapet bärs av bild och text; ljudet förstärker. Många ser utan ljud
   (särskilt i Facebook-flödet), men på TikTok och i Reels är ljud på det normala – så ljudet måste också vara bra.
5. **Ändra aldrig ett ljud som beställaren godkänt** när annat justeras: lås dess fil, tajming, panorering och slutliga nivå i koden med en kommentar.

## 1. Planera ljudet från början

Ljud är en del av berättelsen, inte pålägg i slutet (Randy Thom, *Designing a Movie for Sound*).
Gör en **ljudkarta** per beat innan något väljs: vilken känsla, vad ljudet gör (spänning, lättnad, accent), var det ska vara **tyst**.

Exempel (FAIV "Hitta faran"): stressande puls i 120 BPM under nedräkningen → två bildrutors tystnad →
klick + bas + svep när extraljuset tänds → lugnt och harmoniskt → musiken klingar ut när bilden går över till slutkortet → tyst logga.

## 2. Hierarki och nivåer

Ordning, starkast först: **tal → hjältljudet i huvudmomentet → musik → övriga effekter → ambiens.**

- **Musik under tal:** dra ner musiken 6–12 dB när någon pratar (attack 30–80 ms, release 250–700 ms).
  Motorn gör det med `sidechaincompress` i `edit-renderer/src/finish.js`.
- **Effekter är accenter:** ungefär 3–6 dB över musiken (RMS i 50 ms-fönster), inte mer.
  Bas-impacter 9 dB över musiken i två sekunder dränkte allt och lät amatörmässigt (FAIV v3). Korta impacternas svans (≤ 1,3 s).
- **Huvudmomentet ska vara starkast** (i FAIV-filmen: när ljuset tänds), detaljljud (siktet, tick) tydligt svagare.
- **Kontrast före kraft:** ett ögonblicks tystnad (2 bildrutor) före ett stort moment gör mer än en högre smäll.
- Mät nivån per moment efter mixen och skriv ut den (`REFERENS.md`), så att hierarkin går att kontrollera utan öron.

## 3. Loudness vid leverans

**-14 LUFS och topp ≤ -1 dBTP** (två-pass `loudnorm` med `linear=true`, så att balansen bevaras). Normalisera inte ett
glest spår med bara några effekter. QA på den färdiga filmen kontrollerar nivån. Plattformstabell, mätkommandon och
källor: `skills/ljud/REFERENS.md`.

## 4. Synk

- **Ljud får inte komma före bilden.** Tittare märker ljud som ligger ~45 ms före eller ~125 ms efter bilden
  (ITU-R BT.1359, mätt på tal). Sikta på exakt bildruta; hellre en bildruta sent än tidigt.
- **Placera på ljudets uppmätta ansats eller topp, inte på filens början.** Många filer har 50–300 ms luft eller
  en uppbyggnad före smällen: mät ansatsen och toppen och dra av den (`place(..., t - onset)`).
- Ljud som följer en rörelse (whoosh på en slider) läggs strax efter rörelsens start (~0,15–0,2 s), där rörelsen syns.
- Räkneverk, timer, tick: koppla ljudet till samma kurva som bilden (samma easing), inte till en fast takt.
  Lägg en minsta lucka (~28 ms) så att klicken inte smälter ihop till ett surr, och ett tydligare "lås" när siffran stannar.
- Kontrollera i riktig uppspelning, inte bara på tidslinjen.

## 5. Musik

- **Välj musiken först**; lägg sedan effekterna på dess slag.
- **Följ dramaturgin:** byt karaktär på vändpunkten (stress → lugn när problemet löses). Två spår med en tydlig övergång
  fungerar ofta bättre än ett spår som ska passa allt.
- **Tempo efter de rytmiska elementen** i filmen: tic-tac var 0,5 s = 120 BPM. Mät spårets takt och fas och lägg
  slagen exakt på tick-ljuden.
- **Klipp på slag och fraser**, aldrig mitt i ett slag: lägg klippet i dalen precis före nästa slag.
- **Backtiming:** placera låtens naturliga slut där musiken ska sluta – vid sista bildrutan, eller tidigare om
  slutkortet ska vara tyst. Låt den klinga ut; tona inte bort mitt i en fras.
- **Leverera stems:** musik och effekter som separata filer, så att musiken kan bytas utan att effekterna rörs.
- Premium och mörkt tilltal: minimal filmisk elektronika, piano och stråkar. Undvik glad reklampop och "episk trailer med kör".

## 6. Ljudeffekter

- **Bygg i lager efter jobb:** transient (klick, 4–12 kHz) + kropp (80–500 Hz) + eventuellt sub (20–80 Hz) och svans eller rymd.
  Alla behövs inte. Kropp utan transient låter dovt; transient utan kropp låter som en leksak.
  Exempel, FAIV "ljuset tänds": skarp brytare (transient) + brytare med basstöt (kropp), samtidigt + filmiskt svep vars topp landar 0,3 s senare när ljuset fyller skogen.
- **Mobilen:** telefonhögtalare återger nästan ingen sub. Ett ljud som bara lever under ~100 Hz försvinner där.
  Se till att varje viktigt ljud har energi i mellanregistret; låt basen höras via övertoner (100–250 Hz). Kolla i mono.
- **Inga spel- eller tecknade ljud i premiumfilm** ("gaming lock", "magic sparkle", glada chimes, pip).
- Lätt panorering (±0,1–0,5) ger rörelse; håll basen i mono.
- Ett tic-tac: samma klick, tic några halvtoner upp och tac några halvtoner ner (t.ex. +2 och -6), så att de tydligt skiljer sig.

## 7. Källor och licenser (reklam)

| Källa | Reklam? | Notering |
|---|---|---|
| **Pixabay** (finns lokalt: `~/.claude/skills/media-use/audio/assets/sfx`, ~20 ljud) | Ja, ingen attribution | Får inte säljas eller spridas som lösa ljud |
| **Mixkit** (`assets.mixkit.co/active_storage/sfx/<id>/<id>-preview.mp3`) | Ja – licensen nämner reklam online och sociala medier | **Får inte ligga i mallar eller verktyg** → bara i `work/`, aldrig i `library/` |
| **Sonniss GDC-paketen** (gratis varje år, flera GB) | Ja, royaltyfritt, ingen attribution | Inte för AI-träning; inte vidareförsäljning |
| **Freesound** | Bara **CC0** och CC BY (kräver namn på upphovspersonen) | **Aldrig CC BY-NC** |
| **TikTok Commercial Music Library / Meta Sound Collection** | Ja, inom respektive plattform | Företagskonton får inte använda vanliga topplåtar i annonser |
| **Epidemic Sound / Artlist** | Ja, med företagslicens | Bäst utbud; stems och förlängda versioner |
| **ACE-Step** (lokal musikgenerering, `library/tools/make_music.py`) | Eget material | Generera 2 tagningar, välj med mätning (puls, dynamik, naturligt slut) och lyssning |
| **Seed Audio 1.5 via OpenRouter** (`library/tools/make_audio.py`, även ElevenLabs v4) | Eget genererat – läs modellens villkor före första annonsen | Svensk speaker, effekter, miljö, korta jinglar; ca 0,15 USD/min. Ljud anges i hakparentes: `[driverslag, bollen viner iväg]`. Provat 2026-12-09: bra svenska, läser inte upp hakparenteser; enstaka felsägningar ("Dalfkuponger") – provlyssna alltid. Skriv inga uttalsanvisningar/stavningar i `instructions` ("golf-ku-pång-er" gjorde slutrepliken konstlad, Jonas 2026-12-10) – ta i stället 4–5 tagningar med naturlig ton och låt Jonas välja |
| **Lyria 3 Pro via OpenRouter** (Google, musik, chat completions med `stream: true` + `modalities: ["text","audio"]`) | Eget genererat – läs villkoren före första annonsen | Instrumental bakgrundsmusik ~60 s för 0,08 USD/låt; beskriv syfte, BPM, instrument, "steady energy, no drops" och slutackord. Seed Audio gör också musik men nekar slumpvis med "copyright restrictions" (ca 3 av 4 försök 2026-12-09; nekade anrop kostar inget) – kör om samma prompt tills den lyckas, ange gärna `voice` + `instructions: "Do not speak. Only the background music."`. Provat 2026-12-09 under instruktionsfilmen (`work/gk-demo-kop/ljud/prov-ai/`) |
| BBC Sound Effects | **Nej** (icke-kommersiellt) | Använd inte |

Spara alltid källa, licens och id i en `SOURCES.txt` bredvid ljudfilerna. Läs licensen på källans egen sida innan första användningen.

### Ljudbanken – börja här, spara hit (Jonas 2026-10-13)

`library/sounds/` är banken med **godkända** ljud: roll ("när passar det"), sökord, källa, licens, exakt godkänt
utdrag (`cut`) och nivåtips per ljud. Sök först där: `python library/tools/find.py "<moment>" --type sound` eller
`python library/sounds/sounds.py list`, och hämta med `python library/sounds/sounds.py copy <id> work/<film>/sfx/<namn>.wav [--cut]`.

**Varje ljud beställaren godkänner sparas i banken i samma session** – även musik och ljud hen själv skickat:
lägg till en rad i `library/sounds/make_library.py` (id `sound.<vad-det-är>`, roll, sökord, källa, licens, fil eller url+md5,
utdrag, nivåtips, vilken film) och kör den (skriver `LIBRARY.json` + vågformsbild), sedan `build_catalog.py`.
CC0, Pixabay och eget material läggs i `library/sounds/files/`. **Mixkit läggs aldrig i git** – bara url + md5; `sounds.py`
hämtar till `library/sounds/.cache/` (gitignorerat). Ljud som underkändes sparas inte (nämn dem i filmens `SOURCES.txt`).

## 8. Arbetsgång

1. **Ljudkarta** per beat (känsla, vad ljudet gör, tystnad).
2. **Musik:** välj eller generera, mät takt och fas, bestäm var den börjar, byter karaktär och slutar.
3. **Kandidater** per moment (3–6 st) ur källorna ovan; mät ansats, topp, längd, tonläge och energikurva.
4. **Ljudprovning:** en video med varje kandidat i sitt moment, numrerad i bild. Beställaren väljer.
5. **Mixa:** hjältljudet starkast, effekter 3–6 dB över musiken, tystnad före stora moment. Mät nivån per moment (`REFERENS.md`).
6. **Loudness:** två-pass loudnorm till -14 LUFS, topp ≤ -1 dBTP.
7. **Kontroll:** telefonhögtalare, mono, låg volym, och utan ljud (bär bilden budskapet?).
8. **Leverera:** video + stems (musik, effekter) + `SOURCES.txt`.
