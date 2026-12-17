# Schibsted – format och säkerhetsytor

Underlag: Jonas tre skärmbilder från Schibsteds produktspecifikation, 2026-12-16. Specifikationerna gäller de
produkter som visas där. Kontrollera alltid den aktuella bokningens specifikation, eftersom Schibsted har flera format.

## Takeover, mobil

- Leverera PNG eller JPG, 640 × 1000 px, högst 500 kB initial load enligt underlaget.
- Safe area är 536 × 753 px: från x = 52 till 588 och y = 42 till 795. Marginalerna är 52 px på båda sidor,
  42 px upptill och 205 px nedtill. Placera viktiga budskap, logotyper och CTA inom ytan.
- Denna profil finns som `schibsted-takeover` i `edit-renderer/src/safezones.js`. Den måste väljas uttryckligen;
  vanliga Meta-zoner är separata. Formatprofilen är tillgänglig för zonkontroll men väljs inte automatiskt i videons QA.

## Display CPC

- Alla tre bildstorlekar krävs: 320 × 320, 640 × 320 och 250 × 600 px.
- Filformat: PNG, JPG eller GIF. Max 500 kB initial load enligt underlaget.
- Skärmbilden anger ingen safe area för dessa tre storlekar. Någon sådan är därför inte fastställd i projektet;
  kontrollera den aktuella materialspecifikationen innan en zon används eller utlovas.

En annan Schibsted-produkt med namnet Welcome Page har egna mått och får inte blandas ihop med dessa produkter.
