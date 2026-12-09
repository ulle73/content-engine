"""Skriver library/sounds/LIBRARY.json från listan nedan och ritar en vågformsbild per ljud (library/previews/).
Lägg till nya godkända ljud här och kör: python library/sounds/make_library.py
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import sounds  # noqa: E402

MIXKIT = "Mixkit Sound Effects Free License (reklam ok; får inte ligga i mallar/verktyg – hämtas)"
MIXKIT_MUSIC = "Mixkit Stock Music Free License (reklam ok; får inte ligga i mallar/verktyg – hämtas)"
CC0 = "CC0 (Freesound) – fri användning, ingen attribution"
PIXABAY = "Pixabay Content License – reklam ok, ingen attribution; sprid inte som lösa ljud"
FILM = "GK Årsskiftet (spola tillbaka), godkänd av Jonas 2026-10-13"
FILM2 = "GK Chefen betalar (ingen portal), godkänd av Jonas 2026-10-14"
FILM3 = "GK Spelat den här? (alla banor), godkänd av Jonas 2026-10-14"
FILM5 = "GK Så funkar Golfkuponger (musikbädd under berättarröst, utzoomning, konfetti i appen), godkänd av Jonas 2026-10-23"
NEW5 = {"sound.svep-mjukt", "sound.success-gitarr", "music.close-up"}
FILM4 = "GK Skriet, 31 december (Munch-hyllning), godkänd av Jonas 2026-10-14"
NEW4 = {"sound.skrik-man", "sound.eldsus", "sound.svep-luftigt", "sound.svep-snabbt"}
FILM6 = "GK Golfare i <stad>? (mallen golfkuponger-golfare-i-stad, test 01), skickat av Jonas 2026-10-28"
NEW6 = {"music.hallelujah-handel-1916", "sound.hallelujah-kor"}
FILM7 = "Topplåt godkänd av Jonas 2026-11-13 för våra videos (ingen film än)"
TOPPLAT = ("Upphovsrättsskyddad topplåt (fil från Jonas) – godkänd av Jonas 2026-11-13 för våra videos. Ingen egen synk-licens: "
           "aldrig i annonser (Meta/Google/TikTok-ads); i organiska inlägg helst lägga på låten via TikTok/IG-appens "
           "musikbibliotek vid publicering. Filen checkas inte in i git")
PD = "Public domain (Wikimedia Commons: Public Domain Mark 1.0; Edison-inspelning 1916 via Internet Archive EDIS-SRP-0195-06)"
# Ljud som används i flera filmer eller bara i en senare film (id -> användning)
USED_IN = {k: FILM + "; " + FILM2 for k in ("sound.smack-dov-trumma", "sound.klocktick", "sound.papper-glid", "sound.bollsus", "music.under-the-sun")}
USED_IN.update({k: USED_IN.get(k, FILM) + "; GK Skriet" for k in ("sound.papper-riv", "sound.golftraff", "sound.bollsus", "sound.eld-sprak", "music.running-out-of-time", "music.under-the-sun")})
FILM8 = "GK Så köper du golf i appen (instruktionsfilm, work/gk-demo-kop v06), godkänd av Jonas 2026-12-03"
APPLE = ("Apples systemljud (iOS UISounds via github.com/extratone/iOSSystemSounds, fast commit) – Jonas beslut 2026-11-12: "
         "Apples ljud exakt i våra filmer (som mallen imessage-samtal). Filen checkas inte in i git – hämtas")
USED_IN.update({"music.close-up": FILM5 + "; " + FILM8, "sound.mobiltryck": FILM2 + "; " + FILM8 + " (svagt, bara på viktiga tryck)",
                "sound.iphone-tangentklick": FILM8})
NEW2 = {"music.comical", "sound.bekraftelse", "sound.dorr-knarr", "sound.syrsor", "sound.mejlnotis", "sound.mobiltryck", "sound.tangenter"}

# id, namn, roll (när det passar), sökord, källa, licens, file|url, md5, cut, nivåtips
USED_IN["sound.banmiljo-eftermiddag"] = "Ljudtest Seed Audio 1.5 (work/ljudtest-seed-audio, 4B) – godkänd av Jonas 2026-12-09, ingen film än"
S = [
    ("sound.spola-tillbaka", "Spola tillbaka (bandspelare)", "Spola tillbaka / rewind-övergång, VHS, tillbakablick",
     ["spola tillbaka", "rewind", "vhs", "kassett", "band", "övergång", "baklänges"],
     "Mixkit 1088 – Tape rewind cinematic transition", MIXKIT, None, "https://assets.mixkit.co/active_storage/sfx/1088/1088-preview.mp3",
     "b0bc07cba750cc0854178dd2466191f2", {"start": 0.0, "dur": 2.05, "fade_in": 0.03, "fade_out": 0.15},
     "Byggs upp 0,5 s, jämn till 4 s. 2 s-utdraget täcker en spolning. Nivå ~-9 dB RMS (mitt i)."),
    ("sound.larm-anlaggning", "Larm – anläggning (Tjernobyl)", "Larm/varning när något går fel: förbud, för sent, katastrof",
     ["larm", "alarm", "varning", "tjernobyl", "kontrollrum", "siren", "för sent", "förbud"],
     "Mixkit 999 – Facility alarm sound", MIXKIT, None, "https://assets.mixkit.co/active_storage/sfx/999/999-preview.mp3",
     "e79d0df00656856e7bffe31fcb19bf6e", {"start": "onset", "dur": 4.0, "fade_out": 0.4},
     "Loopa utdraget. ~-12 dB under smällen; sänk 18 dB när något annat ska höras (t.ex. gråt)."),
    ("sound.smack-dov-trumma", "Smäll – dov trumma", "Något tungt slår ner (förbudsmärke, GODKÄNT-stämpel, dom)",
     ["smäll", "impact", "slår ner", "trumma", "förbudsmärke", "stämpel", "hit"],
     "Mixkit 565 – Hard horror hit drum", MIXKIT, None, "https://assets.mixkit.co/active_storage/sfx/565/565-preview.mp3",
     "37a7a7369adca9ccb13be5d672bbc9af", {"start": "onset", "pre": 0.005, "dur": 1.4, "fade_out": 0.3},
     "Hjältljud: filmens starkaste (~-3 dB RMS). Musiken tvärdör samtidigt."),
    ("sound.kassettknapp", "Kassettknapp (paus/play)", "Paus och play, knapptryck, bandspelare",
     ["kassett", "knapp", "paus", "play", "klick", "bandspelare", "vhs"],
     "Freesound 423870 – Cassette Tape Button", CC0, "library/sounds/files/kassettknapp_freesound-423870.wav", None, None,
     "Redan utklippt (0,46 s). ~-8 dB RMS."),
    ("sound.boll-i-hal", "Golfboll i hålet", "Bollen trillar i koppen (putt), mål, lyckat",
     ["golf", "putt", "boll i hål", "kopp", "hole in", "green"],
     "Freesound 21878 (inbeeld) – golf_putting.wav", CC0, "library/sounds/files/boll-i-hal_freesound-21878.wav", None, None,
     "Mycket tyst original (-39 dB): placera på ansatsen (~0,4 s in) och nivåsätt ~6 dB över musiken."),
    ("sound.banmiljo-eftermiddag", "Banmiljö, sommareftermiddag", "Lugn eftermiddag på golfbanan: fåglar, ett avlägset slag, svagt sorl utan ord (10 s, bädd under bild)",
     ["golf", "bana", "miljö", "ambience", "fåglar", "sommar", "bakgrund", "ai-genererat"],
     "Seed Audio 1.5 via OpenRouter (library/tools/make_audio.py), prompt i work/ljudtest-seed-audio/ljud.json (4B)",
     "Eget AI-genererat ljud (ByteDance Seed Audio 1.5 via OpenRouter) – godkänt av Jonas 2026-12-09; läs modellens villkor före första annonsen",
     "library/sounds/files/banmiljo-eftermiddag_seed-audio.mp3", None, None,
     "-18,8 LUFS original. Lägg som bädd ~10 dB under musiken; loopa med korsövertoning om scenen är längre än 10 s."),
    ("sound.golftraff", "Golfträff", "Klubba träffar bollen, kort skarp träff (även svagt under andra smällar)",
     ["golf", "slag", "träff", "drive", "klubba", "hit"],
     "Pixabay – golf 14 (freesound_community 94167)", PIXABAY, "library/sounds/files/golftraff_pixabay-94167.mp3", None, None,
     "Skarp transient: lägg ett lågpass ~15,5 kHz före limitern, annars toppar AAC över 0 dB."),
    ("sound.papper-riv", "Papper rivs isär", "Något slås igenom/rivs sönder, papper som rivs",
     ["papper", "riva", "rip", "tear", "kalender", "smäll igenom"],
     "Freesound 342541 – Fast Paper Rip", CC0, "library/sounds/files/papper-riv_freesound-342541.wav", None, None,
     "Utklipp 0,33 s. Ersatte en skarp golfträff som smäll ('för oskönt'). ~-11 dB RMS."),
    ("sound.grat-man", "Man gråter", "Gråt, sorg, ledsen figur (tecknat)",
     ["gråt", "gråter", "ledsen", "sorg", "tårar", "crying", "figur"],
     "Pixabay – Crying man effect (peterpiotr, 450354)", PIXABAY, "library/sounds/files/grat-man_pixabay-450354.mp3", None,
     {"start": 0.45, "dur": 2.0, "fade_in": 0.04, "fade_out": 0.03},
     "23 s med flera attacker: 0,45 s (gråten bryter ut), 12,2 s (kraftigast), 18,4 s (snyftande). ~-8 dB RMS."),
    ("sound.bollsus", "Sus – boll mot kameran", "Kort sus före en träff (topp ~0,17 s in)",
     ["sus", "whoosh", "boll", "flyger", "övergång"],
     "Pixabay – whoosh-short", PIXABAY, "library/sounds/files/bollsus_pixabay-whoosh-short.mp3", None, None,
     "Lägg starten där föremålet syns, toppen landar ~0,17 s senare. Svagare än smällen (~-14 dB)."),
    ("sound.kalenderblad", "Kalenderblad vänds", "Ett blad/sida vänds lugnt",
     ["papper", "blad", "sida", "kalender", "vänd"], "Mixkit 1104 – Page turn single", MIXKIT, None,
     "https://assets.mixkit.co/active_storage/sfx/1104/1104-preview.mp3", "44d69cb5bbf8eb789255e9972d58ebff", None, "~3 dB över musiken."),
    ("sound.bladdring", "Snabb bläddring", "Många blad i följd (tiden rusar)",
     ["bläddring", "papper", "kalender", "tid", "snabbt"], "Mixkit 1102 – Fast browsing book paging", MIXKIT, None,
     "https://assets.mixkit.co/active_storage/sfx/1102/1102-preview.mp3", "b0ba9431ce674950678ee16c04c11ada", None, "Bädd ~-4 dB, tona in/ut 0,4/0,8 s."),
    ("sound.papper-snabbriv", "Blad rivs av", "Ett kalenderblad rivs av (de sista dagarna)",
     ["riva", "blad", "kalender", "papper"], "Mixkit 2384 – Paper quick slice", MIXKIT, None,
     "https://assets.mixkit.co/active_storage/sfx/2384/2384-preview.mp3", "ffc673f08ad2154b9a4f465953160a24", None, "Par med klocktick, 1–3 dB över musiken."),
    ("sound.klocktick", "Klocktick", "Tiden går, nedräkning (ett tick per händelse)",
     ["klocka", "tick", "tid", "nedräkning"], "Mixkit 1061 – Clock ticker single", MIXKIT, None,
     "https://assets.mixkit.co/active_storage/sfx/1061/1061-preview.mp3", "2e88a77537a7e2f41db906b0da95c121",
     {"start": "onset", "dur": 0.3, "fade_out": 0.08}, "Kort svans (0,3 s) så det blir tyst när det ska."),
    ("sound.tandsticka", "Tändsticka", "Något tänds/börjar brinna",
     ["eld", "tänd", "tändsticka", "brinner"], "Mixkit 2590 – Fire match lighting", MIXKIT, None,
     "https://assets.mixkit.co/active_storage/sfx/2590/2590-preview.mp3", "31121d5fe4a46b48c98a8a3bd3680c4d",
     {"start": 0.0, "dur": 1.6, "fade_out": 0.5}, ""),
    ("sound.eld-sprak", "Eld som sprakar", "Något brinner (bädd som växer med elden)",
     ["eld", "sprak", "brinner", "brinner inne"], "Mixkit 1330 – Campfire crackles", MIXKIT, None,
     "https://assets.mixkit.co/active_storage/sfx/1330/1330-preview.mp3", "f8bd237ac6f1ad56943836409e495518", None, "Ramp -12 → -2 dB i takt med elden."),
    ("sound.boll-studs", "Bollstuds", "Boll som studsar på gräs",
     ["boll", "studs", "golf", "bounce"], "Mixkit 2073 – Game ball tap", MIXKIT, None,
     "https://assets.mixkit.co/active_storage/sfx/2073/2073-preview.mp3", "df27a3e66ecf2f0b74bf90a4b702c0ce", None, "Andra studsen 2 dB svagare."),
    ("sound.papper-glid", "Papper glider/vänds", "Kort/kupong vänds eller glider",
     ["papper", "kort", "kupong", "vänd", "glid"], "Mixkit 1530 – Paper slide", MIXKIT, None,
     "https://assets.mixkit.co/active_storage/sfx/1530/1530-preview.mp3", "7bb8baa5d61a2a6ae97e63572fc03b01", None, "I nivå med musiken."),
    ("music.running-out-of-time", "Musik: Running Out of Time (130 BPM)", "Spänning/brådska, tiden rinner ut",
     ["musik", "spänning", "brådska", "deadline", "tid", "130 bpm"], "Mixkit musik 77 – Running Out of Time (Ahjay Stelino)", MIXKIT_MUSIC, None,
     "https://assets.mixkit.co/music/77/77.mp3", "a4de927c43ca7609fa91a7655c702bc0", None,
     "Starka slag från 2,299 s (lägg den på första texten). Hårt stopp + 0,1 s tystnad före vändpunkten."),
    ("music.comical", "Musik: Comical (140 BPM)", "Lekfull, smygande, humor – fräcka/roliga filmer",
     ["musik", "rolig", "humor", "fräck", "smyg", "lekfull", "140 bpm"], "Mixkit musik 2 – Comical (Ahjay Stelino)", MIXKIT_MUSIC, None,
     "https://assets.mixkit.co/music/2/2.mp3", "ab405ddcf2a9fa42d2e6e1e1a8e48783", None,
     "Taktstart 0,244 s. Hårt stopp + tick-tack före en vändpunkt (stämpeln), sedan glad musik."),
    ("sound.bekraftelse", "Bekräftelse – klart/köpt", "Något lyckas: köp genomfört, grön bock, godkänt i mobilen",
     ["bekräftelse", "klart", "köpt", "bock", "checkmark", "lyckat", "ui"], "Mixkit 2867 – Confirmation tone", MIXKIT, None,
     "https://assets.mixkit.co/active_storage/sfx/2867/2867-preview.mp3", "38c2f8a1123edfdde20382437cf1c32f", None,
     "Lägg på när bocken ritas klart. ~3 dB över musiken."),
    ("sound.dorr-knarr", "Dörr som knarrar upp", "En dörr öppnas (gärna till något tomt/oväntat)",
     ["dörr", "knarr", "öppnar", "creak", "tomt"], "Mixkit 195 – Creaky door open", MIXKIT, None,
     "https://assets.mixkit.co/active_storage/sfx/195/195-preview.mp3", "3fe48c3ef4fa47b500c140535d6b5f6c", None,
     "Utan musik under – tystnaden efteråt är poängen. ~-12 dB RMS."),
    ("sound.syrsor", "Syrsor – pinsam tystnad", "Komisk tystnad: ingenting här, ingen svarar",
     ["syrsor", "tystnad", "pinsamt", "tomt", "humor", "crickets"], "Mixkit 1788 – Summer crickets loop", MIXKIT, None,
     "https://assets.mixkit.co/active_storage/sfx/1788/1788-preview.mp3", "11a22e229a0a2a8188e9324a0f030ed0",
     {"start": 1.0, "dur": 2.3, "fade_in": 0.25, "fade_out": 0.4}, "Svagt (~-16 dB RMS), direkt efter en dörr eller en fråga."),
    ("sound.mejlnotis", "Mejlnotis", "Ett mejl/meddelande kommer (kvitto, bekräftelse)",
     ["mejl", "notis", "meddelande", "kvitto", "pdf", "mobil"], "Mixkit 2354 – Message pop alert", MIXKIT, None,
     "https://assets.mixkit.co/active_storage/sfx/2354/2354-preview.mp3", "189686648f6f0f20c5dbb1b342d00b09", None, "~1 dB över musiken."),
    ("sound.mobiltryck", "Tryck på mobilskärm", "Fingret trycker på en knapp i mobilen",
     ["tryck", "tap", "klick", "mobil", "knapp", "ui"], "Pixabay – click-soft", PIXABAY, "library/sounds/files/mobiltryck_pixabay-click-soft.mp3", None, None,
     "Lägg på varje tryck, ~2 dB över musiken."),
    ("sound.tangenter", "Skriver på mobilen", "Någon skriver (namn, sökord) – ~1 s",
     ["skriver", "tangenter", "typing", "mobil", "formulär"], "Pixabay – typing", PIXABAY, "library/sounds/files/tangenter_pixabay-typing.mp3", None,
     {"start": "onset", "dur": 1.0, "fade_in": 0.01, "fade_out": 0.08}, "I nivå med musiken."),
    ("music.lifes-a-movie", "Musik: Life's a Movie (episk uppbyggnad)", "Episk uppbyggnad med stort lyft – avslöjande, \"alla banor\", final",
     ["musik", "episk", "uppbyggnad", "lyft", "filmisk", "trailer", "final"], "Mixkit musik 322 – Life's a Movie (Arulo)", MIXKIT_MUSIC, None,
     "https://assets.mixkit.co/music/322/322.mp3", "0332df41ce154529a58c8f04fa1920cc", None,
     "Starta 35,0 s in i spåret: tyst del 37–44 s, lyftet vid ~45 s – lägg lyftet på filmens stora avslöjande."),
    ("sound.skrik-man", "Man skriker (Skriet)", "Ett skrik av skräck/panik – komiskt överdrivet, \"för sent\", Skriet-hyllning",
     ["skrik", "skräck", "panik", "för sent", "munch", "skriet"], "Mixkit 391 – Falling male scream", MIXKIT, None,
     "https://assets.mixkit.co/active_storage/sfx/391/391-preview.mp3", "9681ebf6cd21be60dc19975949e6648b", {"start": 0.0, "dur": 1.30, "fade_out": 0.35},
     "Lägg starten när munnen öppnas. ~-12,5 dB RMS, under musiken A."),
    ("sound.eldsus", "Eldsus (kort)", "Eld blossar upp – text eller himmel som börjar brinna",
     ["eld", "brinner", "brinner inne", "fire whoosh", "flamma"], "Mixkit 1345 – Short fire whoosh", MIXKIT, None,
     "https://assets.mixkit.co/active_storage/sfx/1345/1345-preview.mp3", "a323c6382097169addbdf74e2283f8cd", {"start": 0.0, "dur": 0.9, "fade_out": 0.4},
     "~-12,5 dB RMS när texten om att det brinner slår upp."),
    ("sound.svep-luftigt", "Svep – luftigt (kameran backar)", "Långsamt luftigt svep när kameran backar/zoomar ut",
     ["svep", "whoosh", "övergång", "zoom ut", "luftigt"], "Mixkit 1474 – Transition windy swoosh", MIXKIT, None,
     "https://assets.mixkit.co/active_storage/sfx/1474/1474-preview.mp3", "aa02d9e3365bfe7cb3b84a6e7bb1cdf3", {"start": 0.0, "dur": 1.6, "fade_out": 0.6},
     "Toppen på rörelsens mitt, ~3,5 dB över musiken."),
    ("sound.svep-mjukt", "Svep – mjukt, långt luftdrag (diskret utzoomning)", "Diskret, långsamt luftdrag under en lugn utzoomning när rösten pratar",
     ["svep", "whoosh", "luft", "zoom ut", "mjukt", "diskret", "kollage", "övergång"], "Mixkit 167 – Long sweeping air swoosh", MIXKIT, None,
     "https://assets.mixkit.co/active_storage/sfx/167/167-preview.mp3", "e39b50990b8d7e89ce0e7a6a59bab519", None,
     "Toppen (0,80 s in) mitt i zoomen. Mycket diskret: topp ~12 dB UNDER musikbädden (Jonas sänkte i tre steg: -3, -7, -12; svep-luftigt på +3,5 dB var för överdrivet)."),
    ("sound.success-gitarr", "Success – akustisk gitarr (varm)", "Något lyckas i appen: saldo laddat, konfetti, köp klart – varmt och premium, inte spel",
     ["success", "lyckat", "klart", "konfetti", "saldo", "gitarr", "notis", "app", "bekräftelse"], "Mixkit 2320 – Guitar notification alert", MIXKIT, None,
     "https://assets.mixkit.co/active_storage/sfx/2320/2320-preview.mp3", "54425bf2f13e930d24f7a6d221f3bc27", None,
     "Lägg ansatsen (0,06 s in) när konfettin börjar; toppen kommer ~1 s in. Starkaste 50 ms ~3 dB UNDER musikbädden (Jonas halverade volymen från +3)."),
    ("sound.svep-snabbt", "Svep – snabbt (zoom in)", "Snabbt svep när kameran zoomar in mot något",
     ["svep", "whoosh", "zoom in", "snabb", "övergång"], "Mixkit 1490 – Fast whoosh transition", MIXKIT, None,
     "https://assets.mixkit.co/active_storage/sfx/1490/1490-preview.mp3", "63676fdad508b6c600dc89266ba431a0", None,
     "Toppen ~0,5 s efter rörelsens start, ~3 dB över musiken."),
    ("sound.iphone-tangentklick", "iPhones tangentklick (key_press_click)", "En siffra eller bokstav skrivs på iPhones tangentbord – ett klick per tecken",
     ["tangent", "tangentbord", "iphone", "apple", "klick", "skriva", "siffra", "key press"],
     "iOS key_press_click (Apple) via extratone/iOSSystemSounds 04048879", APPLE, None,
     "https://raw.githubusercontent.com/extratone/iOSSystemSounds/04048879c4b16f2372009e1a1d75207647ce16da/caf/key_press_click.caf",
     "c594c8516ba82b4914732758d7739aad", None,
     "4,5 ms, ansats direkt. Ett per tecken på rutan där tecknet syns; ~-9 dB (svagare än knappklick) under en musikbädd."),
    ("music.close-up", "Musik: Close Up (105 BPM, corporate)", "Bädd under berättarröst i förklarings-/produktfilm – lätt, modern, inte glad reklampop",
     ["musik", "corporate", "bädd", "berättarröst", "explainer", "så funkar", "105 bpm"], "Mixkit musik 1167 – Close Up (Michael Ramir C.)", MIXKIT_MUSIC, None,
     "https://assets.mixkit.co/music/1167/1167.mp3", "624504b8c9f8340b6729d62b711c734d", None,
     "Naturligt slut 91,50 s i spåret (taktstart, bandet slutar): lägg det på sista klippet. ~-21 LUFS ensam, duckad 8 dB under rösten."),
    ("music.under-the-sun", "Musik: Under the Sun (120 BPM)", "Lättnad, sol, golf, glatt slut",
     ["musik", "glad", "sol", "golf", "vår", "120 bpm"], "Mixkit musik 859 – Under the Sun (Michael Ramir C.)", MIXKIT_MUSIC, None,
     "https://assets.mixkit.co/music/859/859.mp3", "376303e4efe79bc98da66e425aabf306", None,
     "Taktstart 24,232 s i spåret. Tona ut 0,55 s vid irisen/slutbilden."),
    ("music.hallelujah-handel-1916", "Musik: Händel – Halleluja (Oratorio Chorus, 1916)", "Halleluja-kör: uppenbarelse, äntligen, segermoment med glimten i ögat",
     ["musik", "halleluja", "hallelujah", "händel", "messias", "kör", "klassisk", "äntligen", "seger", "humor", "public domain"],
     "Oratorio Chorus – Hallelujah (Händel, Messiah), Edison 1916, Internet Archive EDIS-SRP-0195-06 / Wikimedia Commons", PD,
     "library/sounds/files/hallelujah-handel-1916_archive-edis-srp-0195-06.ogg", None, None,
     "Mono, akustisk inspelning från 1916 (brus och knaster hör till). Orkesterintro först; kören sätter in 6,61 s i spåret – "
     "lägg den på avslöjandet (golfkuponger-golfare-i-stad: --traff 6.61). Loudnorm till -16 LUFS under bild, -14 totalt."),
    ("sound.hallelujah-kor", "Halleluja-kör (kort, 8,7 s)", "Kort skrikig halleluja-kör för humoristiska segermoment: något landar, äntligen, bingo",
     ["halleluja", "hallelujah", "kör", "seger", "äntligen", "humor", "meme", "jingel", "stinger"],
     "Pixabay – Hallelujah (freesound_community 88495)", PIXABAY, "library/sounds/files/hallelujah-kor_pixabay-88495.mp3", None, None,
     "8,7 s, mono 11 kHz (lite dovt). Två fraser: första 0,08–2,0 s, tyst 2,0–2,48 s, andra frasen slår an 2,48 s (tydligaste anslaget). "
     "golfkuponger-golfare-i-stad: --traff 2.48 (första frasen under rullen, pausen precis före, andra frasen slår när stadsnamnet landar)."),

]

# Topplåtar som Jonas lagt i files/ och godkänt 2026-11-13. Mätt med ffmpeg (ebur128); BPM uppskattat, None = osäkert.
# (slug, artist, titel, filnamn, bpm, stämning, roll, sökord, längd s, LUFS)
TOPP = [
    ("abba-money-money-money", "ABBA", "Money, Money, Money", "ABBA - Money, Money, Money.mp3", 120, "disco, pengar",
     "Pengar, pris, spara – med glimten i ögat om vad golfen kostar", ["pengar", "spara", "pris", "rabatt", "kostnad", "humor", "disco", "70-tal"], 186.9, -10.7),
    ("alex-warren-ordinary", "Alex Warren", "Ordinary", "Alex Warren - Ordinary.mp3", None, "känslosam ballad",
     "Känslosamt och stort – kärlek till spelet, vacker bana, långsam kamerafärd", ["känslosam", "ballad", "vacker", "kärlek", "långsam", "stämning"], 187.0, -6.4),
    ("avicii-the-nights", "Avicii", "The Nights", "Avicii - The Nights.mp3", 126, "euforisk EDM",
     "Euforisk energi – minnen, sommar, vänner på banan, montage", ["euforisk", "sommar", "minnen", "vänner", "montage", "edm", "energi", "svensk"], 176.7, -7.3),
    ("benson-boone-beautiful-things", "Benson Boone", "Beautiful Things", "Benson Boone - Beautiful Things.mp3", None, "känslosam, crescendo",
     "Tacksamhet för det vackra – lugn start som byggs upp till stort crescendo", ["känslosam", "tacksamhet", "vacker", "crescendo", "uppbyggnad", "drama"], 180.4, -6.9),
    ("black-eyed-peas-i-gotta-feeling", "Black Eyed Peas", "I Gotta Feeling", "Black Eyed Peas - I Gotta Feeling.mp3", 128, "fest, feel-good",
     "Feel-good inför helgen eller rundan – fest, uppladdning, 'good night'", ["fest", "helg", "glad", "feel-good", "uppladdning", "party", "energi"], 289.2, -9.8),
    ("black-eyed-peas-pump-it", "Black Eyed Peas", "Pump It", "Black Eyed Peas - Pump It.mp3", 154, "hård energi",
     "Pumpa upp – träning, drive på rangen, snabba klipp, action", ["energi", "träning", "pumpa", "hård", "snabb", "range", "drive", "action"], 213.1, -7.3),
    ("chappell-roan-hot-to-go", "Chappell Roan", "HOT TO GO!", "Chappell Roan - HOT TO GO!.mp3", None, "lekfull pop",
     "Lekfull pop med ramsa – trend, dans, TikTok-känsla", ["pop", "lekfull", "dans", "trend", "tiktok", "ramsa", "glad"], 184.9, -7.8),
    ("coldplay-viva-la-vida", "Coldplay", "Viva La Vida", "Coldplay - Viva La Vida.mp3", 138, "episk, stråkar",
     "Episkt och storslaget – segrar, legender, stora ögonblick", ["episk", "storslaget", "seger", "stråkar", "hymn", "drama"], 242.4, -9.2),
    ("dr-dre-snoop-dogg-the-next-episode", "Dr. Dre, Snoop Dogg", "The Next Episode", "Dr. Dre, Snoop Dogg - The Next Episode.mp3", 96, "cool hiphop",
     "Cool attityd – entré, 'nästa nivå', swing i slow motion", ["cool", "hiphop", "attityd", "entré", "slow motion", "kaxig", "west coast"], 161.5, -7.8),
    ("earth-wind-fire-september", "Earth, Wind & Fire", "September", "Earth, Wind & Fire - September.mp3", 124, "glad funk",
     "Glad funk – säsongsstart, september, dansant feel-good", ["funk", "glad", "september", "höst", "säsong", "dans", "feel-good", "70-tal"], 217.2, -9.8),
    ("katy-perry-the-one-that-got-away", "Katy Perry", "The One That Got Away", "Katy Perry - The One That Got Away.mp3", 134, "pop, nostalgi",
     "Den som kom undan – missad putt, missad chans, nostalgi med glimt", ["nostalgi", "missad chans", "miss", "putt", "pop", "längtan", "humor"], 227.4, -8.1),
    ("natasha-bedingfield-unwritten", "Natasha Bedingfield", "Unwritten", "Natasha Bedingfield - Unwritten.mp3", 100, "feel-good, ny start",
     "Ny start, oskriven säsong – nyår, första rundan, möjligheter", ["ny start", "nyår", "möjligheter", "feel-good", "säsongsstart", "inspiration"], 259.4, -9.6),
    ("rose-bruno-mars-apt", "ROSÉ, Bruno Mars", "APT.", "ROSÉ, Bruno Mars - APT..mp3", None, "catchig k-pop",
     "Catchig trendpop – lekfullt, snabba klipp, TikTok-trend", ["kpop", "k-pop", "trend", "catchig", "lekfull", "tiktok", "snabb", "rose"], 170.0, -7.4),
    ("sabrina-carpenter-espresso", "Sabrina Carpenter", "Espresso", "Sabrina Carpenter - Espresso.mp3", 104, "kaxig pop",
     "Kaxig, lättsam pop – självsäker stil, sommar, trend", ["pop", "kaxig", "självsäker", "trend", "sommar", "lättsam", "kaffe"], 175.5, -7.3),
    ("shaboozey-a-bar-song", "Shaboozey", "A Bar Song (Tipsy)", "Shaboozey - A Bar Song (Tipsy).mp3", None, "country-fest",
     "Country-fest – 19:e hålet, afterwork i klubbhuset, skål", ["country", "fest", "19:e hålet", "klubbhus", "skål", "afterwork", "bar", "tipsy"], 171.3, -7.6),
    ("slayyyter-dance", "Slayyyter", "DANCE...", "Slayyyter - DANCE....mp3", None, "electropop, dans",
     "Dansgolvsenergi – snabba klipp, fest, glitter", ["dans", "electro", "fest", "energi", "klubb", "glitter", "pop"], 287.1, -8.0),
    ("sophie-ellis-bextor-murder-on-the-dancefloor", "Sophie Ellis-Bextor", "Murder On The Dancefloor", "Sophie Ellis-Bextor - Murder On The Dancefloor.mp3", 118, "retrodisco",
     "Retrodisco med glimten – tävlingsinstinkt, 'mord' på greenen, Saltburn-trend", ["disco", "retro", "dans", "humor", "tävling", "trend", "2000-tal"], 230.1, -9.0),
    ("wham-last-christmas", "Wham!", "Last Christmas", "Wham! - Last Christmas.mp3", 108, "jul",
     "Jul – julkampanj, presentkort som julklapp", ["jul", "julklapp", "presentkort", "vinter", "december", "80-tal", "jullåt"], 263.0, -15.5),
    ("zara-larsson-lush-life", "Zara Larsson", "Lush Life", "Zara Larsson - Lush Life.mp3", 98, "sommarpop",
     "Sommar och sol – svensk sommarpop, bästa livet på banan", ["sommar", "sol", "glad", "svensk", "lyx", "pop", "feel-good"], 200.7, -8.0),
]


def _kr(x):
    return f"{x:.1f}".replace(".", ",")


for _slug, _artist, _titel, _fil, _bpm, _mood, _role, _tags, _dur, _lufs in TOPP:
    _gain = -14 - _lufs
    _tips = (f"Hel låt {_kr(_dur)} s, {_kr(_lufs)} LUFS integrerat: normalisera till -14 LUFS före mix ({'+' if _gain > 0 else ''}{_kr(_gain)} dB)"
             + (" – tyst master, ~7 dB svagare än de andra topplåtarna" if _lufs < -12 else "")
             + ". Välj utdraget själv (refräng/drop) och tona in/ut. "
             + (f"BPM ca {_bpm} (uppskattat). " if _bpm else "BPM osäkert – räkna takten själv. ")
             + "Topplåt: bara organiska inlägg, aldrig annons; helst lägga på låten i appen vid publicering.")
    S.append((f"music.{_slug}", f"Musik: {_artist} – {_titel} ({f'ca {_bpm} BPM, ' if _bpm else ''}{_mood})", _role,
              ["musik", "topplåt", "låt", "känd låt", _artist.lower(), _titel.lower()] + _tags + ([f"{_bpm} bpm"] if _bpm else []),
              f"{_artist} – {_titel} (fil från Jonas)", TOPPLAT, f"library/sounds/files/{_fil}", None, None, _tips))
NEW7 = {f"music.{t[0]}" for t in TOPP}


def main():
    out = []
    prev = ROOT / "library" / "previews"
    for row in S:
        if len(row) == 10:  # lokal fil: (..., file, None, cut, tips)
            row = row[:7] + (None, None) + row[8:]
        sid, name, role, tags, source, lic, file, url, md5, cut, tips = row
        used = USED_IN.get(sid, FILM7 if sid in NEW7 else FILM6 if sid in NEW6 else FILM5 if sid in NEW5 else FILM4 if sid in NEW4 else FILM3 if sid == "music.lifes-a-movie" else FILM2 if sid in NEW2 else FILM)
        bank = {"role": role, "source": source, "license": lic, "used_in": used, "level": tips}
        if file:
            bank["file"] = file
        else:
            bank["url"], bank["md5"] = url, md5
        if cut:
            bank["cut"] = cut
        still = f"library/previews/{sid}.png"
        item = {
            "id": sid, "name": name, "type": "sound", "medium": "audio", "formats": ["any"], "engine": "python",
            "description": f"{role}. Källa: {source}.", "tags": ["ljud", "godkänt", "ljudbank"] + tags,
            "path": file or "library/sounds/sounds.py",
            "use": f"python library/sounds/sounds.py copy {sid} work/<film>/sfx/{sid.split('.')[-1]}.wav" + (" --cut" if cut else ""),
            "requires": ["ffmpeg", "python"], "cost": "free", "status": "verified", "verified_at": "2026-11-13" if sid in NEW7 else "2026-10-28" if sid in NEW6 else "2026-10-23" if sid in NEW5 else "2026-10-14" if sid in NEW2 or sid in NEW4 or sid == "music.lifes-a-movie" else "2026-10-13",
            "preview": {"video": None, "still": still}, "notes": tips, "bank": bank,
        }
        if sid in NEW7:  # topplåtarna är gitignorerade och finns bara på Jonas dator
            item["local_only"] = True
        out.append(item)
    data = {"kit": "sounds", "title": "Ljudbanken – godkända ljud", "source": {"name": "Content Engine", "url": "",
            "license": "Per ljud, se bank.license"}, "items": out}
    (HERE / "LIBRARY.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for item in out:  # vågformsbild från exakt det godkända utdraget
        src = sounds.get(item["id"], cut=bool(item["bank"].get("cut")))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-filter_complex",
                        "aformat=channel_layouts=mono,showwavespic=s=640x160:colors=0xD6A536", "-frames:v", "1",
                        str(ROOT / item["preview"]["still"])], check=True)
    print(f"{len(out)} ljud -> library/sounds/LIBRARY.json + vågformer i {prev}")


if __name__ == "__main__":
    main()
