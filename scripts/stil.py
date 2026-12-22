#!/usr/bin/env python3
"""Stil ur flera filmer: vad har 3–20 referensfilmer gemensamt, och vad är bara en enskild films påhitt?

  python scripts/stil.py <namn> work/references/<slug> work/references/<slug> ...

Varje film måste redan vara nedbruten med rea-video (skills/referens avsnitt 3). Skriver i work/references/_stilar/<namn>/:
  matt.md   uppmätta drag, film för film, och vilka som återkommer i minst två av tre filmer
  ark.jpg   en rad per film med en bild per berättelsesteg
Reglerna skrivs sedan för hand i STIL.md i samma mapp (skriptet rör aldrig den filen).
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from pathlib import Path

ROT = Path(__file__).resolve().parents[1]
UT = ROT / "work" / "references" / "_stilar"
ANDEL, SPRIDNING = 2 / 3, 0.35   # gemensamt = minst två av tre filmer, tal inom ±35 % av medianen
ROLLER = {"hook": "krok", "context": "bakgrund", "info": "information", "proof": "bevis", "turn": "vändning",
          "payoff": "slutsats", "cta": "uppmaning", "mood": "stämning"}
TAL = [("langd", "Längd (s)"), ("klipp_per_min", "Klipp per minut"), ("medianklipp", "Medianlängd på klipp (s)"),
       ("forsta_klippet", "Första klippet kommer efter (s)"), ("sista_klippet", "Sista klippets längd (s)"),
       ("krok", "Krokens längd (s)"), ("forsta_text", "Första texten efter (s)"), ("bpm", "Musikens tempo (BPM)")]


def matt(rea: Path) -> dict:
    b = json.loads((rea / "breakdown.json").read_text(encoding="utf-8"))
    shots, steg, ljud = b["shots"], b.get("narrative") or [], b.get("audio") or {}
    langd = float(b["source"]["duration"])
    text = [c["t0"] for c in (b.get("packaging") or {}).get("text_cues") or []
            if c.get("kind") != "scene" and c["t1"] - c["t0"] >= .3]
    roller = [s["role"] for s in steg if s.get("role")]
    musik = ljud.get("music") or {}
    mix = (b.get("summary") or {}).get("production_mix") or []
    # Berättelse och tillverkning är pålitliga först efter rea-video review
    granskad = bool(b.get("review_story")) and bool(roller)
    drag, berattelse = set(), set()
    if granskad:
        berattelse = {f"har {ROLLER.get(r, r)}" for r in roller} | {f"börjar med {ROLLER.get(roller[0], roller[0])}", f"slutar med {ROLLER.get(roller[-1], roller[-1])}"}
    drag.add("har röst" if (ljud.get("voice") or {}).get("present") else "saknar röst")
    drag.add("har musik" if musik.get("present") else "saknar musik")
    drag.add("har pålagd text" if text else "saknar pålagd text")
    if ljud.get("beat_synced_edit"):
        drag.add("klippt på takten")
    if mix and granskad:
        berattelse.add(f"mest {mix[0].get('label_zh') or mix[0]['label']}")
    return {
        "film": rea.parent.name, "granskad": granskad, "drag": drag, "berattelse": berattelse, "roller": roller,
        "steg": [(ROLLER.get(s.get("role"), s.get("role") or ""), rea / "shots" / f"shot_{s['shots'][0]:03d}_first.jpg")
                 for s in steg if s.get("shots")],
        "tal": {"langd": langd, "klipp_per_min": (len(shots) - 1) / langd * 60,
                "medianklipp": statistics.median(s["duration"] for s in shots),
                "forsta_klippet": shots[0]["end"] if len(shots) > 1 else None, "sista_klippet": shots[-1]["duration"],
                "krok": steg[0]["end"] if steg and steg[0].get("role") == "hook" else None,
                "forsta_text": min(text) if text else None,
                "bpm": musik.get("tempo_bpm") if musik.get("present") else None},
    }


def gemensamt(filmer: list[dict]) -> tuple[list[tuple[str, int]], list[tuple[str, int]], dict]:
    """(återkommande drag, enstaka drag, tal som håller ihop: nyckel → (median, antal filmer))."""
    n = len(filmer)
    ater, enstaka = [], []
    for falt, urval in (("drag", filmer), ("berattelse", [f for f in filmer if f["granskad"]])):
        if len(urval) < 2:
            continue
        antal = {d: sum(d in f[falt] for f in urval) for d in set().union(*(f[falt] for f in urval))}
        for drag, c in sorted(antal.items(), key=lambda x: (-x[1], x[0])):
            if c >= 2 and c / len(urval) >= ANDEL:
                ater.append((drag, c))
            elif c == 1:
                enstaka.append((drag, c))
    tal = {}
    for key, _ in TAL:
        v = [f["tal"][key] for f in filmer if f["tal"][key] is not None]
        if not v:
            continue
        med = statistics.median(v)
        nara = sum(abs(x - med) <= SPRIDNING * med for x in v)
        if nara >= 2 and nara / n >= ANDEL:
            tal[key] = (med, nara)
    return ater, enstaka, tal


def rapport(namn: str, filmer: list[dict]) -> str:
    n = len(filmer)
    ater, enstaka, tal = gemensamt(filmer)
    rubrik = dict(TAL)
    ut = [f"# Stil: {namn}", "", f"{n} filmer. Gemensamt = minst två av tre filmer; tal inom ±35 % av medianen.", ""]
    if n < 3:
        ut += ["**Under tre filmer: det här är en jämförelse, inte en stil.**", ""]
    ut += ["## Återkommer – kandidater till regler", ""]
    ut += [f"- {rubrik[k]}: omkring {m:.1f} ({c} av {n})" for k, (m, c) in tal.items()]
    g = sum(f["granskad"] for f in filmer)
    ut += [f"- {d} ({c} av {g if any(d in f['berattelse'] for f in filmer) else n})" for d, c in ater]
    ut += ["", "## Bara i en film – kopiera inte som stil", ""] + [f"- {d}" for d, _ in enstaka]
    ut += ["", "## Film för film", "", "| Film | " + " | ".join(r for _, r in TAL) + " | Berättelse |",
           "|" + "---|" * (len(TAL) + 2)]
    for f in filmer:
        varden = " | ".join("–" if f["tal"][k] is None else f"{f['tal'][k]:.1f}" for k, _ in TAL)
        ut.append(f"| {f['film']} | {varden} | {' → '.join(ROLLER.get(r, r) for r in f['roller']) or '–'} |")
    ej = [f["film"] for f in filmer if not f["granskad"]]
    if ej:
        ut += ["", f"**Inte granskade för ögat, berättelsen räknas inte (kör rea-video review, skills/referens avsnitt 3):** {', '.join(ej)}"]
    return "\n".join(ut) + "\n"


def ark(filmer: list[dict], dest: Path) -> None:
    from PIL import Image, ImageDraw, ImageFont

    try:
        font = ImageFont.truetype("arial.ttf", 18)
    except OSError:
        font = ImageFont.load_default()
    bredd, hojd, topp, max_steg = 230, 250, 30, 8
    kol = max(min(len(f["steg"]), max_steg) for f in filmer) or 1
    im = Image.new("RGB", (kol * bredd + 10, len(filmer) * (hojd + topp + 28)), "#f4f1ea")
    d = ImageDraw.Draw(im)
    for r, f in enumerate(filmer):
        y = r * (hojd + topp + 28)
        d.text((10, y + 5), f["film"], fill="#16201b", font=font)
        steg = f["steg"]
        if len(steg) > max_steg:   # behåll början och slutet
            steg = [steg[round(i * (len(steg) - 1) / (max_steg - 1))] for i in range(max_steg)]
        for k, (roll, bild) in enumerate(steg):
            if bild.exists():
                with Image.open(bild) as src:
                    t = src.convert("RGB")
                t.thumbnail((bredd - 10, hojd))
                im.paste(t, (10 + k * bredd, y + topp))
                d.text((10 + k * bredd, y + topp + t.height + 2), roll, fill="#5d6660", font=font)
    im.save(dest, quality=88)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("namn", help="kort namn på stilen, t.ex. snabb-appdemo")
    ap.add_argument("referenser", nargs="+", type=Path)
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    if not re.fullmatch(r"[a-z0-9åäö][a-z0-9åäö-]*", a.namn):
        ap.error("namnet får bara ha små bokstäver, siffror och bindestreck")
    mappar = list(dict.fromkeys(p.resolve() for p in a.referenser))
    saknas = [p.name for p in mappar if not (p / "rea" / "breakdown.json").is_file()]
    if saknas:
        sys.exit(f"Inte nedbrutna med rea-video än: {', '.join(saknas)} (skills/referens avsnitt 3)")
    if len(mappar) < 2:
        sys.exit("Minst två olika filmer behövs, helst tre eller fler. En film är en kopia, inte en stil.")
    filmer = [matt(p / "rea") for p in mappar]
    ut = UT / a.namn
    ut.mkdir(parents=True, exist_ok=True)
    text = rapport(a.namn, filmer)
    (ut / "matt.md").write_text(text, encoding="utf-8")
    ark(filmer, ut / "ark.jpg")
    print(text)
    print(f"→ {ut / 'matt.md'}\n→ {ut / 'ark.jpg'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
