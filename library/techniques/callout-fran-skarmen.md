# Callout-linje från skärmen till etikett  (`teknik.callout-fran-skarmen`)

**Roll:** struktur · **Medium:** video

En tunn linje ritas från ett element på telefonens riktiga skärm till en kort etikett på färgplatta – en funktion i taget.

## Så går den till
Prick på skärmelementet → linjen ritas (stroke-dashoffset) → lodrät stapel vid plattan → plattan fylls från vänster (clip-path) → undertext tonar in. Linjens startpunkt räknas från 3D-telefonen varje bildruta (T3.projicera) så att den följer driften. Korsar linjen skärmens innehåll: gå runt telefonen i räta vinklar.

## Varför den fungerar
Pekar ut exakt vad tittaren ska se i appen utan voiceover – fungerar ljudlöst och på hemsidor.

## Tajming
Linje 0,3 s, platta 0,35 s, undertext 0,2 s; stå läsregeln för rubrik + undertext tillsammans.

## Så bygger vi den
- **Tecknat:** work/gk-hemsida-loop/anim.html (linje(), visaEtikett()).
- **Filmat:** Läggs på i efterhand över filmad/3D-telefon.

## Idé för Golfkuponger
Hemsidans hero-loop: guldlinje från '3 000 SEK' till 'Välj belopp' på guldplatta.

## Bevis
- källa: https://www.youtube.com/watch?v=WJbm3E0op1E
- kreatör: Epassi (officiell kanal) – Så här fungerar Epassiappen
- likes: None
- kommentarer: None
- visningar: 17310
- datum: 2022-12-19
- lokal_kopia: work/references/youtube-WJbm3E0op1E/
- notering: 60 s, 16:9, musik utan röst (110 BPM). Svävande 3D-iPhone med appens riktiga skärmar på mörkgrått; nedbruten med rea-video 2026-11-27. Vi lånar greppen, aldrig Epassis färger, bilder, formuleringar eller musik.

**Tekniken:** godkänd 2026-11-27 (bevisad – skickad/godkänd av Jonas).
**Vårt eget exempel:** ej byggt än – visa ett utkast och låt beställaren godkänna

Används i: –
