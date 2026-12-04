# 3D-golfbollen

Fotorealistisk golfboll i verklig storlek (42,67 mm) i Blender, med Titleist-skriptet och siffran 1 på framsidan och
Golfkupongers logga i guld på sidan. Godkänd av Jonas 2026-12-03 (`work/gk-golfboll-3d`); dimpelmönstret omgjort samma dag efter Jonas krav på ett perfekt mönster (v2).

![förhandsbild](../../previews/golfkuponger.template.golfboll3d.jpg)

`ark-v2.jpg` visar alla tio vinklar.

## Så är den byggd

- **Dimplar:** 388 st i ett tetraedriskt mönster som Pro V1 (samma mönster i fyra sfäriska trianglar, en dimpel i varje
  hörn + 32 banor x 12), tre storlekar (ca 3,3 / 3,9 / 4,4 mm), tätt packade kant i kant med smala åsar. Varje dimpel är en
  sfärisk kalott med avrundad kant, ~0,3 mm djup. Geometrin är riktig (2,6 miljoner hörn). Mönstret ligger i
  `assets/dimplar.json` och görs av `dimplar.py` (seed 7 = godkänt). Titleists exakta koordinater är inte offentliga;
  mönstret är jämfört sida vid sida med produktfoton på Pro V1 (2026-12-03, v2).
- **Tryck:** ligger i materialet, inte i formen. Det projiceras rakt från bollens mitt (som tampongtryck), följer varje
  dimpel och ändrar ingen. Ovanpå ligger klarlack med svag apelsinskalsstruktur.
- **Titleist-trycket** hämtas direkt ur produktfotot (`assets/titleist-ref.webp`), så placering och form blir som
  originalet. Stäng av med `"titleist": false`.
- **GK-loggan** trycks i en enda guldfärg med lätt metallglans, ungefär 20 mm hög, 90° från Titleist-trycket. Loggans
  3D-gradient används inte, eftersom ett tryck på en boll är platt.
- **Ljuset följer kameran**, så varje vinkel får samma produktljus. Skuggan är en skuggfångare: den hamnar i alfakanalen.
  Skuggfångaren ger inget studsljus (annars fylls dimplarnas skuggor och bollen blir platt – den fällan kostade flera
  testrundor).

## Rendera

```bash
"C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup --python-exit-code 1 \
  -P library/templates/golfkuponger-golfboll3d/golfboll.py -- \
  '{"out":"C:/dev/content-engine/work/<projekt>/out","angles":[["min-vinkel",30,20,100]]}'
python library/templates/golfkuponger-golfboll3d/ark.py work/<projekt>/out   # JPG på ljusgrått + kontaktark
```

Utan JSON renderas de tio vinklarna i 1600 px till `work/golfboll3d/out`. Ca 4–5 min per bild.
Testa i låg kvalitet först: `"res":600,"samples":32,"subdiv":9`.

| Nyckel | Standard | Betydelse |
|---|---|---|
| `angles` | tio vinklar | `[namn, azimut, elevation, brännvidd mm, fyllnad 0.8, bländare 22]`. Azimut 0 = Titleist, 90 = GK, 180 = bak. Fyllnad över 1 = närbild (t.ex. `1.9` med `180` mm och bländare `32`). |
| `res`, `samples`, `subdiv` | 1600, 128, 10 | Upplösning, brus, dimpelgeometrins täthet. |
| `titleist` | true | Titleist-skriptet och siffran. |
| `gk_side` | `side` | `side` (90°) eller `back` (180°). |
| `gk_height` | 0.95 | Loggans höjd i bollradier (0,95 ≈ 20 mm). |
| `gk_color_srgb` | `[0.80,0.64,0.30]` | Tryckfärgen. |
| `transparent`, `shadow` | true, true | Alfa och skugga. Skuggan stängs av automatiskt för vinklar underifrån. |
| `blend` | – | Sökväg: sparar scenen som .blend för att öppnas i Blender. |
| `radius_scale`, `depth_ratio`, `fillet` | 1.09, 0.14, 0.15 | Dimplarnas storlek (1 = precis kant i kant), djup/radie och kantrundning. |
| `world`, `key`, `fill`, `rim`, `top`, `key_pos` | godkända värden | Ljusstyrkor och huvudljusets läge. |

## Byta logga

Lägg den nya loggan (PNG/WebP med genomskinlig bakgrund) som `assets/gk-logo.webp` och kör
`.venv/Scripts/python.exe library/templates/golfkuponger-golfboll3d/masker.py`. Det gör om `assets/tryck_gk.png` och
`assets/tryck.json`.

## I film

Golfbollen är byggd för stillbilder. För rörelse: rendera en PNG-sekvens med alfa (keyframes på kameran i en kopia av
skriptet) och lägg in den i filmen enligt `tool-blender` recept 2. Testa rörelsen som kort video först.
