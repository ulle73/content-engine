"""Stillbild ur en HTML-sida – alltid i två versioner (Jonas 2026-12-16):

  resultat/<namn>.jpg              annonsen
  resultat/utan-text/<namn>.jpg    samma bild utan text och loggor, att återanvända

  python scripts/rendera_bild.py <sida.html> work/<projekt>/resultat/<namn>-9x16.jpg
      [--dolj ".ruta,svg"]   plattor, linjer och toningar som hör till texten (se scripts/utan_text.js)
      [--behall "#telefon"]  text som hör till motivet
      [--bara-ren]           rör inte annonsen, gör bara versionen utan text
      [--storlek 1080x1920]  annars ur filnamnet (9x16, 4x5, 1x1, 16x9)

Från ett byggskript:  from rendera_bild import rendera, webblasare
Sidan är klar när typsnitt och bilder laddats, och <body data-klar> satts om sidan använder det. Mappen "08 Färdigt" i
REKLAMMATERIAL uppdateras efteråt (scripts/fardigt.py). Kräver playwright (systemets python).
"""
from __future__ import annotations

import argparse
import contextlib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fardigt  # noqa: E402

STORLEK = {"9x16": (1080, 1920), "4x5": (1080, 1350), "1x1": (1080, 1080), "16x9": (1920, 1080)}


@contextlib.contextmanager
def webblasare():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        try:
            yield b
        finally:
            b.close()


def storlek_ur(namn: str) -> tuple[int, int]:
    m = re.search("|".join(STORLEK), namn)
    if not m:
        raise SystemExit(f"Inget format i filnamnet {namn} – ange --storlek 1080x1920")
    return STORLEK[m.group(0)]


def _foto(sida, ut: Path) -> None:
    ut.parent.mkdir(parents=True, exist_ok=True)
    jpg = ut.suffix.lower() in (".jpg", ".jpeg")
    sida.screenshot(path=str(ut), **({"type": "jpeg", "quality": 95} if jpg else {"type": "png"}))


def rendera(b, html: Path, ut: Path, storlek: tuple[int, int] | None = None, dolj=(), behall=(), bara_ren=False) -> Path:
    """Renderar annonsen och versionen utan text. Returnerar sökvägen till den rena versionen."""
    html, ut = Path(html).resolve(), Path(ut).resolve()
    w, h = storlek or storlek_ur(ut.name)
    sida = b.new_page(viewport={"width": w, "height": h})
    fel = []
    sida.on("pageerror", lambda e: fel.append(str(e)))
    sida.goto(html.as_uri(), wait_until="networkidle")
    if "data-klar" in html.read_text(encoding="utf-8") or "dataset.klar" in html.read_text(encoding="utf-8"):
        sida.wait_for_selector("body[data-klar]", state="attached", timeout=20000)
    sida.evaluate("document.fonts.ready.then(() => Promise.all([...document.images].map(i => i.decode().catch(() => {}))))")
    if fel:
        raise SystemExit(f"{html.name}: {fel[0]}")
    if not bara_ren:
        _foto(sida, ut)
    sida.add_script_tag(path=str(HERE / "utan_text.js"))
    sida.evaluate("v => window.utanText(v)", {"dolj": list(dolj), "behall": list(behall)})
    ren = fardigt.ren_vag(ut)
    _foto(sida, ren)
    sida.close()
    return ren


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("html", type=Path)
    ap.add_argument("ut", type=Path)
    ap.add_argument("--dolj", default="")
    ap.add_argument("--behall", default="")
    ap.add_argument("--bara-ren", action="store_true")
    ap.add_argument("--storlek")
    a = ap.parse_args(argv)
    delar = lambda s: [x.strip() for x in s.split(",") if x.strip()]  # noqa: E731
    storlek = tuple(int(x) for x in a.storlek.split("x")) if a.storlek else None
    with webblasare() as b:
        ren = rendera(b, a.html, a.ut, storlek, delar(a.dolj), delar(a.behall), a.bara_ren)
    if not a.bara_ren:
        print("annons:    ", a.ut)
    print("utan text: ", ren)
    fardigt.synka(tyst=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
