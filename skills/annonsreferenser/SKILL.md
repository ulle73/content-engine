---
name: annonsreferenser
description: Leta upp riktiga annonser (stillbilder) från mindre kända företag som Golfkuponger kan göra egna versioner av, och visa dem på en sida där Jonas trycker Ja eller Nej. Kasserade sparas så att de aldrig kommer tillbaka. Använd ALLTID när Jonas ber om annonser att välja bland ("hitta 20 annonser", "100 till liknande"), klistrar in ett "Annonsval", eller vill bygga en annons han sagt ja till. Samma flöde i Claude och Codex.
---

# Annonsreferenser: leta, visa, välj, kassera

Skriptet `scripts/annonser.py` gör allt som ska bli likadant varje gång: briefen, kontrollerna, numren, sidan och registret.
Bygg aldrig en egen sida, en egen lista eller en egen mapp vid sidan av. Alla kommandon körs från repots rot med
`.venv/Scripts/python.exe` (nedan `python`).

| Vad | Var |
|---|---|
| Registret: allt som setts, med källa, bildavtryck och Jonas val | `library/annonser/omgangar/<omgång>.json` (i git) |
| Sidans mall och briefen till den som letar | `library/annonser/mall.html`, `library/annonser/BRIEF.md` |
| Bilder, kandidater och den färdiga sidan | `work/_annonser/<omgång>/` (bara på datorn) |

Repot är publikt. Checka aldrig in andras annonsbilder.

## 1. Starta en omgång

1. `python scripts/annonser.py status`. Har Jonas ja som inte är byggda: säg det, men leta ändå om han ber om det.
2. Läs Notion och `library/smak/jonas.md` enligt projektets regler. Har Jonas sagt något nytt om smaken sedan sist: uppdatera
   punkterna A–E och NEJ i `library/annonser/BRIEF.md` först, så att alla letar efter rätt sak.
3. Dela upp i områden som inte överlappar, ett per 10–15 annonser. Beprövad uppdelning: förmåner och kostymstilen · sport och golf ·
   Norden · Storbritannien · Benelux och tyskspråkigt · USA, Kanada, Australien · resor och kultur · jättetext plus ett föremål.

```bash
python scripts/annonser.py ny 2027-01-15-golf --omrade a="Sport och golf" --omrade b="Norden" --mal 12
```

Namnet är datum plus ett ord. Kommandot skriver briefen med Jonas smak i bild och listan över redan sedda.

## 2. Leta

Ge varje underagent bara detta: "Läs `work/_annonser/<omgång>/BRIEF.md` och följ den exakt. Din bokstav är **a**."
Det här är en uttrycklig instruktion att använda underagenter när klienten har dem. Kör **högst fyra åt gången**; åtta samtidigt
slog i användningsgränsen 2026-12-16. Saknas underagenter, eller är omgången liten (under 15): ta områdena själv, ett i taget.
Stoppas någon: låt samma agent fortsätta. Det som sparats i `kandidater/<bokstav>/` finns kvar.

## 3. Granska

```bash
python scripts/annonser.py kolla <omgång>      # FEL = måste rättas eller gallras · OBS = samma företag, titta själv
python scripts/annonser.py ark <omgång>        # kontaktark i work/_annonser/<omgång>/ark/
python scripts/annonser.py gallra <omgång> a/03-foretag.jpg "varför"
```

Titta på **varje** ark. Gallra det som inte är tydligt utan loggan, är fult, liknar något i NEJ-listan eller saknar en självklar
golfversion. Stoppas ett nytt motiv bara för att kampanjens text är densamma: sätt `"annat_motiv": true` på den i
`KALLOR.json` (hjälper inte om den förra är kasserad). Läs varje rubrik högt: den ska låta som en svensk copywriter. Rätta rubriker, `underrad` och `bild` direkt i
`kandidater/<bokstav>/KALLOR.json`. Nå inte antalet med svaga; säg hellre hur många som höll.

## 4. Bygg och visa

```bash
python scripts/annonser.py bygg <omgång> --av Claude      # eller --av Codex
```

- **Claude:** publicera `work/_annonser/<omgång>/sida/` (index.html och bilder/) som artefakt, privat. Samma omgång uppdateras på
  samma länk. Jonas trycker Ja/Nej, sedan Kopiera mitt val, och klistrar in det i chatten.
- **Codex, och Claude utan artefakter:** `python scripts/annonser.py visa` i bakgrunden, öppna `http://127.0.0.1:8771/<omgång>/` åt
  Jonas. Ja/Nej sparas direkt i registret, inget behöver klistras in. Startsidan `/` listar alla omgångar.

Det är samma mall i båda. Kontrollera på sidan att bilderna syns och att räknaren stämmer innan Jonas får länken.

## 5. Spara valet

När Jonas klistrar in texten (den börjar med `Annonsval <omgång>`): skicka den oförändrad till `val`. Skriver han fritt, använd flaggorna.

```bash
python scripts/annonser.py val <omgång> < val.txt
python scripts/annonser.py val <omgång> --ja 1,4-9 --nej 2,3         # lägg till --resten nej bara om Jonas säger det
```

- **Nej** = kasserad. Den ligger kvar i registret och under Kasserade på sidan, och skriptet stoppar den i alla kommande omgångar.
- **Bilderna** läggs automatiskt i `REKLAMMATERIAL/06 Inspiration/Annonser/`: `Ja` och `Kasserade`, med omgång, nummer och
  företag i filnamnet och en `LISTA.txt` med deras text, vår version och källan. Ändrar Jonas sig flyttas bilden. Saknas något:
  `python scripts/annonser.py mappar`. Leta i `Ja` när en annons ska byggas. `Kasserade` är bara till för att Jonas ska hitta dem;
  använd dem aldrig som inspiration.
- **Inte vald** är inte nej. Den visas inte igen av sig själv, men fråga hellre än att gissa.
- Skriv i `library/smak/jonas.md` vad ja och nej har gemensamt, om det säger något nytt.
- Checka in registret, `jonas.md` och eventuell ändring i briefen på en branch med PR. Utan det känner den andra datorn inte till valen.

## 6. Bygg våra versioner

Bara för ja, och bara när Jonas ber om det: börja i `/studio` och följ dess obligatoriska materialkontroll före
bildgenerering. Förstå och översätt referensens budskap och bildidé till Golfkupongers erbjudande. Om material saknas,
visa luckorna och erbjud Higgsfield eller en färdig prompt med konkreta referensbilder innan det saknade motivet genereras.
När bilden är godkänd:
`python scripts/annonser.py byggd <omgång> <nr> work/<projekt>`.

## Om något ska ändras

Utseendet ändras i `library/annonser/mall.html`, kraven i `BRIEF.md`, kontrollerna i `scripts/annonser.py` (test:
`engine/test_annonser.py`). Då får både Claude och Codex ändringen. `python scripts/annonser.py sida <omgång>` ritar om en gammal sida.
