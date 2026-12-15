# Text tonar med oskärpa och glesare bokstäver  (`teknik.text-oskarpa-och-sparring`)

**Roll:** text · **Medium:** video

Rubriker kommer in med rörelseoskärpa i läsriktningen och går ut genom att bokstäverna glider isär och tonar bort.

## Så går den till
In: texten glider in 40–80 px från vänster med horisontell oskärpa som skärps, ord för ord. Ut: bokstavsavståndet ökar (letter-spacing +0,3 em) medan texten tonar till 0 – eller svischar ut åt sidan med oskärpa. Nyckelordet i accentfärg.

## Varför den fungerar
Mjuka, filmiska textbyten utan hårda klipp; glesnandet signalerar 'nu tar det slut' och ger plats åt nästa rad.

## Tajming
In 0,4–0,5 s, ut 0,4–0,6 s; stå minst läsregeln (max(5/6, tecken/12) + 0,9 s).

## Så bygger vi den
- **Tecknat:** GSAP: filter blur + x in; letterSpacing + opacity ut. Nära släkting: nextphase.motiongraphics.device-blur-swap.
- **Filmat:** Läggs på i redigeringen.

## Idé för Golfkuponger
'Introducerar…' → glesnar bort → 'Nya Golfkuponger-appen'. Fungerar i alla lugna, premiumkänsliga filmer.

## Bevis
- källa: https://storage.googleapis.com/pr-newsroom-wp/1/2023/03/New-Home-Feed_FTR-Sizzle-Video.mp4
- kreatör: Spotify (officiell sizzle-film, Stream On 2023 – 'New Home Feed')
- likes: None
- kommentarer: None
- datum: 2023-03-08
- lokal_kopia: work/references/spotify-new-app-reveal/
- notering: 55 s, 16:9, inga hårda klipp – bara mjuka övergångar. Publicerad i Spotifys pressrum (https://newsroom.spotify.com/2023-03-08/new-home-page-scroll-clips-previews/); länken återfunnen 2026-12-02 och verifierad mot filen (samma storlek och längd). Siffror saknas (ingen social post). Inspo för app-lanseringar. Vi lånar greppen, aldrig Spotifys färger, bilder, formuleringar, ljud eller logga.

**Tekniken:** godkänd 2026-11-11 (bevisad – skickad/godkänd av Jonas).
**Vårt eget exempel:** ej byggt än – visa ett utkast och låt beställaren godkänna

Används i: –
