"""Mäter att textrader inte går in i varandra – på de renderade textlagren, en PNG per rad.

  python scripts/qa_textrader.py <mapp>            # filer <lager>-<radnr>.png, t.ex. cta-0.png, cta-1.png
  python scripts/qa_textrader.py a.png b.png ...   # rader uppifrån och ned
  --min 12                                         # minsta luft i px mellan två rader (standard 20)

Varför egen kontroll: OCR-rutorna i qa_video.py är för generösa för att se när en Å-ring eller Ä-prickar når upp i
raden ovanför ("ÅRETS SISTA/DAGAR." och "LÄGG DET/PÅ GOLF." gav nästan samma överlapp). Här mäts bläcket självt:
för varje kolumn avståndet mellan nedersta pixeln i raden ovanför och översta pixeln i raden under (±10 px i
sidled, så en ring snett under en bokstav också räknas). Jonas 2026-12-11, gk-arets-sista-dagar v02:
"texten bryts och går in i varann". Avslutar med kod 1 om någon rad har för lite luft.
"""
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

SIDLED = 10


def black(fil):
    a = np.asarray(Image.open(fil).convert("RGBA"))[:, :, 3]
    return a > 128                                   # själva glyfen, inte skuggan


def luft(ovan, under):
    """Minsta lodräta luft (px) mellan bläcket i två rader; negativ = de överlappar."""
    h, w = ovan.shape
    rader = np.arange(h)[:, None]
    nederst = np.where(ovan.any(0), np.where(ovan, rader, -1).max(0), -10**6)
    overst = np.where(under.any(0), np.where(under, rader, 10**6).min(0), 10**6)
    # sprid i sidled: raden ovanför "når" ±SIDLED px
    ned = np.full(w, -10**6)
    padded = np.pad(nederst, SIDLED, constant_values=-10**6)
    for d in range(2 * SIDLED + 1):
        ned = np.maximum(ned, padded[d:d+w])
    gap = overst - ned
    ok = (ned > -10**6) & (overst < 10**6)
    if not ok.any():
        return None, None
    x = int(np.argmin(np.where(ok, gap, 10**9)))
    return int(gap[x]) - 1, x


def grupper(args):
    if len(args) == 1 and Path(args[0]).is_dir():
        g = {}
        for f in Path(args[0]).glob("*.png"):
            m = re.match(r"(.+)-(\d+)$", f.stem)
            if m:
                g.setdefault(m.group(1), []).append((int(m.group(2)), f))
        return {k: [f for _, f in sorted(v)] for k, v in g.items()}
    return {"rader": [Path(a) for a in args]}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    minsta = 20
    if "--min" in a:
        i = a.index("--min"); minsta = int(a[i + 1]); del a[i:i + 2]
    fel = 0
    for namn, filer in sorted(grupper(a).items()):
        for f1, f2 in zip(filer, filer[1:]):
            g, x = luft(black(f1), black(f2))
            if g is None:
                continue
            ok = g >= minsta
            fel += not ok
            print(f"{'✅' if ok else '❌'} {namn}: {f1.stem} → {f2.stem}: {g} px luft (minst {minsta}) vid x {x}")
    sys.exit(1 if fel else 0)


if __name__ == "__main__":
    main()
