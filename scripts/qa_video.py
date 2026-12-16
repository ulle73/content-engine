"""QA på den färdiga filmen – oavsett renderare (HTML, three.js, Blender, ffmpeg, PIL).

    python scripts/qa_video.py <film.mp4> [--ut <mapp>] [--slut-sek 3] [--steg 0.5] [--av safe-zone,kontrast] [--tyst]

Tittar på bildrutorna i mp4:an, inte på koden som gjorde dem:
  • spelbarhet: avkodas utan fel, alla bildrutor finns
  • ljud: -14 LUFS (±1) och toppnivå ≤ -1 dBTP
  • budskapstext (OCR, rapidocr): säkra zoner ur edit-renderer/src/safezones.js för filmens format, kontrast mot
    bakgrunden (WCAG), text som krockar, rader som ligger nästan men inte riktigt i mitten, och läsregeln
    (max(5/6, tecken/12) + 0,9 s) mätt på hur länge texten faktiskt syns
  • rörelse: stillastående partier, ryck (dubbla/tappade bildrutor mitt i en rörelse) och klipprytm

Liten text (appskärmar, banskyltar, bannamnet nere till vänster) räknas som bild, inte budskap, och kontrolleras inte.
Skriver <ut>/QA-video.md, <ut>/qa-video.json och <ut>/qa-video-kontakt.jpg. Avslutar med 1 vid fel (inte vid varningar).
Kontroller som beställaren valt bort: --av eller "qa_av" i filmens film.json (safe-zone, kontrast, centrering, lasregel,
ljud, stillbild, ryck).
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROT = Path(__file__).resolve().parents[1]
SAFEZONES_JS = ROT / "edit-renderer" / "src" / "safezones.js"

TEXT_MIN_H = 0.023      # budskapstext: radhöjd minst 2,3 % av bildhöjden (≈ 44 px i 1920) – mindre räknas som bild
OCR_MIN_SCORE = 0.80
KONTRAST_VARNING = 3.0  # WCAG för stor text
STILL_SEK = 2.5         # stillastående längre än så redovisas
RUBRIK_H = 0.028        # rubrik-/budskapsstorlek (≈ 54 px i 1920): centrering, läsregel och säker zon som fel
SLUTKORT = ("mer golf", "fler upplevelser", "golfkuponger.se")  # Spotlight-slutbilden, godkänd som den är
CENTRUM_SNETT = (14, 90)  # px från mitten: inom ±10 = centrerad, över 90 = medvetet åt sidan


# ---------- hjälp ----------
def _kor(*args, text=True, timeout=600) -> subprocess.CompletedProcess:
    return subprocess.run([str(a) for a in args], capture_output=True, text=text, timeout=timeout,
                          **({"encoding": "utf-8", "errors": "replace"} if text else {}))


def probe(film: Path) -> dict:
    r = _kor("ffprobe", "-v", "error", "-show_entries",
             "stream=codec_type,width,height,r_frame_rate:format=duration", "-of", "json", film)
    data = json.loads(r.stdout or "{}")
    v = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    num, _, den = (v.get("r_frame_rate") or "30/1").partition("/")
    return {"w": int(v.get("width") or 0), "h": int(v.get("height") or 0),
            "fps": float(num) / float(den or 1) if float(den or 1) else 30.0,
            "langd": float((data.get("format") or {}).get("duration") or 0),
            "ljud": any(s.get("codec_type") == "audio" for s in data.get("streams", []))}


def format_for(w: int, h: int) -> str:
    kvot = w / h if h else 0.5625
    return min({"9:16": 9 / 16, "4:5": 4 / 5, "1:1": 1.0, "16:9": 16 / 9}.items(), key=lambda kv: abs(kv[1] - kvot))[0]


def zoner(fmt: str) -> dict:
    """PLATFORM_ZONES ur safezones.js – samma källa som renderaren och storyboarden."""
    txt = SAFEZONES_JS.read_text(encoding="utf-8")
    m = re.search(r"'" + re.escape(fmt) + r"':\s*\{\s*top:\s*([\d.]+),\s*bottom:\s*([\d.]+),\s*left:\s*([\d.]+),"
                  r"\s*right:\s*([\d.]+)", txt)
    if not m:
        raise SystemExit(f"Hittar inte säkra zoner för {fmt} i {SAFEZONES_JS}")
    top, bottom, left, right = map(float, m.groups())
    o = re.search(r"OVRE_BAND = \{[^;]*'" + re.escape(fmt) + r"':\s*\{\s*tillY:\s*([\d.]+),\s*sida:\s*([\d.]+)", txt)
    ovre = {"tillY": float(o.group(1)), "sida": float(o.group(2))} if o else None   # ovanför knappraden: smalare sidzoner
    return {"top": top, "bottom": bottom, "left": left, "right": right, "ovre": ovre}


def _lum(rgb) -> float:
    c = np.asarray(rgb, dtype=float) / 255.0
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return float(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2])


def kontrast(img: np.ndarray, box) -> float:
    """WCAG-kontrast mellan rutans mörkaste och ljusaste tiondel – textens färg mot bakgrundens."""
    x0, y0, x1, y1 = box
    crop = img[max(0, y0):y1, max(0, x0):x1].reshape(-1, 3).astype(float)
    if len(crop) < 20:
        return 21.0
    g = crop @ np.array([0.299, 0.587, 0.114])
    lo, hi = np.percentile(g, 10), np.percentile(g, 90)
    la, lb = _lum(crop[g <= lo].mean(0)), _lum(crop[g >= hi].mean(0))
    return round((max(la, lb) + 0.05) / (min(la, lb) + 0.05), 2)


# ---------- kontroller ----------
def avkodning(film: Path, info: dict) -> list[tuple]:
    r = _kor("ffmpeg", "-v", "error", "-i", film, "-f", "null", "-")
    fel = [x for x in (r.stderr or "").splitlines() if x.strip()]
    ut = [("fel" if fel or r.returncode else "ok", "Filmen spelar – avkodas utan fel",
           f"{len(fel)} fel, t.ex. {fel[0][:120]}" if fel else "")]
    n = _kor("ffprobe", "-v", "error", "-count_frames", "-select_streams", "v", "-show_entries",
             "stream=nb_read_frames", "-of", "csv=p=0", film).stdout.strip()
    vantat = info["langd"] * info["fps"]
    if n.isdigit():
        ut.append(("ok" if abs(int(n) - vantat) <= max(3, vantat * 0.01) else "fel", "Alla bildrutor finns",
                   f"{n} bildrutor, väntat ≈ {round(vantat)}"))
    return ut


def ljud(film: Path, info: dict) -> list[tuple]:
    if not info["ljud"]:
        return [("varning", "Filmen saknar ljudspår", "medvetet? (loop utan ljud)")]
    err = _kor("ffmpeg", "-hide_banner", "-nostats", "-i", film, "-af", "ebur128=peak=true:framelog=quiet",
               "-f", "null", "-").stderr or ""
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", err)
    p = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", err)
    ut = []
    if i:
        v = float(i[-1])
        ut.append(("ok" if -15 <= v <= -13 else "fel", "Ljudnivå -14 LUFS (±1)", f"{v} LUFS"))
    if p:
        v = float(p[-1])
        ut.append(("ok" if v <= -1.0 else "varning", "Toppnivå ≤ -1 dBTP", f"{v} dBTP (hela filmen inkl. slutbild)"))
    return ut


def rorelse(film: Path, info: dict, slut_sek: float) -> tuple[list[tuple], dict]:
    """Skillnad mellan på varandra följande bildrutor (gråskala 72 px bred) → stillbilder, ryck och klipp."""
    w = 72
    h = max(2, round(w * info["h"] / max(1, info["w"]) / 2) * 2)
    raw = _kor("ffmpeg", "-v", "error", "-i", film, "-vf", f"scale={w}:{h},format=gray", "-f", "rawvideo", "-",
               text=False).stdout
    n = len(raw) // (w * h)
    if n < 3:
        return [], {}
    f = np.frombuffer(raw[: n * w * h], dtype=np.uint8).reshape(n, h, w).astype(np.int16)
    d = np.abs(np.diff(f, axis=0)).mean(axis=(1, 2))      # d[i] = skillnad ruta i → i+1
    fps = info["fps"] or 30.0
    slut = info["langd"] - slut_sek if slut_sek else info["langd"]
    klipp = [i for i in range(len(d)) if d[i] > 18 and d[i] > 4 * np.median(d[max(0, i - 6): i + 7])]
    ut, fynd = [], {}

    # stillastående: långa serier där inget rör sig
    still, start = [], None
    for i, x in enumerate(list(d) + [99]):
        if x < 0.25 and start is None:
            start = i
        elif x >= 0.25 and start is not None:
            if (i - start) / fps >= STILL_SEK and start / fps < slut:
                still.append((round(start / fps, 2), round(min(i, slut * fps) / fps, 2)))
            start = None
    fynd["stillbilder"] = still
    ut.append(("info" if still else "ok", f"Stillastående partier över {STILL_SEK} s" if still else
               f"Inga stillastående partier över {STILL_SEK} s",
               ", ".join(f"{a}–{b} s" for a, b in still)))

    # ryck: mitt i en jämn rörelse en ruta som står still (dubblett) eller hoppar dubbelt – inte vid klipp
    ryck = []
    for i in range(3, len(d) - 3):
        if i / fps >= slut or any(abs(i - k) <= 2 for k in klipp):
            continue
        grann = np.median(np.r_[d[i - 3:i], d[i + 1:i + 4]])
        if grann < 1.2:
            continue
        if d[i] < 0.2 * grann or (d[i] > 2.6 * grann and d[i] < 18):
            ryck.append(round(i / fps, 2))
    # slå ihop ryck som ligger tätt
    kluster = []
    for t in ryck:
        if kluster and t - kluster[-1][-1] < 0.4:
            kluster[-1].append(t)
        else:
            kluster.append([t])
    fynd["ryck"] = [k[0] for k in kluster]
    ut.append(("varning" if kluster else "ok", "Jämn rörelse – inga ryck eller tappade bildrutor",
               ", ".join(f"{k[0]} s ({len(k)} st)" for k in kluster[:8]) + (" …" if len(kluster) > 8 else "")))

    fynd["klipp"] = [round((k + 1) / fps, 2) for k in klipp]
    if klipp:
        snitt = info["langd"] / (len(klipp) + 1)
        ut.append(("info", "Klipprytm", f"{len(klipp)} klipp, snitt {snitt:.1f} s per bild; första klipp "
                                        f"{fynd['klipp'][0]} s"))
    return ut, fynd


def _ocr_motor():
    try:
        from rapidocr import LangRec, ModelType, OCRVersion, RapidOCR
    except ImportError:
        return None
    return RapidOCR(params={"Global.log_level": "error", "Rec.lang_type": LangRec.LATIN,
                            "Rec.ocr_version": OCRVersion.PPOCRV5, "Rec.model_type": ModelType.MOBILE})


def _frames(film: Path, info: dict, steg: float):
    """Alla sampel i ett enda ffmpeg-pass (fps-filter) i stället för en sökning per bildruta."""
    W, H = info["w"], info["h"]
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(film), "-vf", f"fps=1/{steg}:round=near",
                             "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    i, n = 0, W * H * 3
    while True:
        raw = proc.stdout.read(n)
        if len(raw) < n:
            break
        yield round(i * steg, 2), np.frombuffer(raw, dtype=np.uint8).reshape(H, W, 3)
        i += 1
    proc.stdout.close()
    proc.wait()


def _sparning(bilder, steg: float) -> list[dict]:
    """Samma text i följd av sampel blir ett spår (start, slut, rutor). Text som skrivs fram bokstav för bokstav
    slås ihop med sin färdiga form."""
    spar: list[dict] = []
    for t, _, hittade in bilder:
        for r in hittade:
            low = r["text"].lower()
            s = next((s for s in spar if s["slut"] >= t - steg * 3.5 and (
                difflib.SequenceMatcher(None, s["text"].lower(), low).ratio() > 0.8
                or (len(s["text"]) >= 3 and low.startswith(s["text"].lower()[:max(3, len(s["text"]) - 2)])))), None)
            if s:
                s["slut"] = t
                s["rutor"].append(r)
                if len(r["text"]) > len(s["text"]):
                    s["text"] = r["text"]
            else:
                spar.append({"text": r["text"], "start": t, "slut": t, "rutor": [r]})
    return spar


def text(film: Path, info: dict, fmt: str, steg: float, slut_sek: float, av: set):
    motor = _ocr_motor()
    if motor is None:
        return [("varning", "Textkontroll hoppades över",
                 "installera OCR: .venv/Scripts/python.exe -m pip install rapidocr onnxruntime")], [], [], []
    W, H = info["w"], info["h"]
    z = zoner(fmt)
    sakra = (W * z["left"], H * z["top"], W * (1 - z["right"]), H * (1 - z["bottom"]))
    slut = info["langd"] - slut_sek if slut_sek else info["langd"]
    rutor, bilder = [], []
    for t, img in _frames(film, info, steg):
        if t >= slut:
            continue
        r = motor(np.ascontiguousarray(img[:, :, ::-1]))
        hittade = []
        for b, txt, sc in zip(r.boxes if r.boxes is not None else [], r.txts or [], r.scores or []):
            xs, ys = [p[0] for p in b], [p[1] for p in b]
            x0, y0, x1, y1 = int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys))
            if sc < OCR_MIN_SCORE or (y1 - y0) < TEXT_MIN_H * H or len(txt.strip()) < 2:
                continue
            hittade.append({"t": t, "text": txt.strip(), "box": [x0, y0, x1, y1], "h": y1 - y0,
                            "kontrast": kontrast(img, (x0, y0, x1, y1))})
        rutor.extend(hittade)
        bilder.append((t, img, hittade))

    spar = _sparning(bilder, steg)
    ut, fel_rutor = [], []
    rubrik = RUBRIK_H * H   # brott mot säker zon är fel för rubriker; mindre text (t.ex. i en appskärm) varnas bara
    for s in spar:
        if s["start"] >= info["langd"] - 4.5 and any(k in s["text"].lower() for k in SLUTKORT):
            continue
        stor = max(r["h"] for r in s["rutor"]) >= rubrik
        namn, tid = f"\"{s['text'][:40]}\"", f"{s['start']}–{s['slut'] + steg:.1f} s"
        def zon(r):   # ovanför knappraden (OVRE_BAND i safezones.js) får texten gå närmare sidorna
            o = z.get("ovre")
            if o and r["box"][3] <= o["tillY"] * H:
                return (W * o["sida"], sakra[1], W * (1 - o["sida"]), sakra[3])
            return sakra
        utanfor = [r for r in s["rutor"] if not (r["box"][0] >= zon(r)[0] - 6 and r["box"][1] >= zon(r)[1] - 6
                                                and r["box"][2] <= zon(r)[2] + 6 and r["box"][3] <= zon(r)[3] + 6)]
        if utanfor and "safe-zone" not in av:
            r = utanfor[0]
            # fel bara för rubriktext (stor och bred); liten eller smal text är oftast en del av bilden (appskärm, skylt)
            niva = "fel" if any(x["h"] >= rubrik and x["box"][2] - x["box"][0] >= 0.3 * W for x in utanfor) else "varning"
            ut.append((niva, f"Säker zon: {namn} ({tid})",
                       f"x {r['box'][0]}–{r['box'][2]}, y {r['box'][1]}–{r['box'][3]}; tillåtet x {zon(r)[0]:.0f}–"
                       f"{zon(r)[2]:.0f}, y {sakra[1]:.0f}–{sakra[3]:.0f}"
                       + ("" if niva == "fel" else " (liten text – del av bilden eller budskap?)")))
            if niva == "fel":
                fel_rutor += utanfor
        k = min(r["kontrast"] for r in s["rutor"])
        if stor and k < KONTRAST_VARNING and "kontrast" not in av:
            ut.append(("varning", f"Svag kontrast: {namn} ({tid})", f"{k}:1 (stor text bör vara ≥ 3:1)"))
        r = max(s["rutor"], key=lambda x: x["box"][2] - x["box"][0])
        mitt = (r["box"][0] + r["box"][2]) / 2 - W / 2
        if stor and CENTRUM_SNETT[0] < abs(mitt) <= CENTRUM_SNETT[1] and (r["box"][2] - r["box"][0]) > 0.35 * W \
                and "centrering" not in av:
            ut.append(("varning", f"Nästan centrerad: {namn} ({tid})",
                       f"{abs(mitt):.0f} px {'vänster' if mitt < 0 else 'höger'} om bildens mitt"))
        if stor and "lasregel" not in av and len(s["text"].split()) >= 2 and len(s["text"]) >= 8 and s["start"] > 0.3 \
                and s["slut"] + steg < slut:
            syns = s["slut"] - s["start"] + steg
            behov = max(5 / 6, len(s["text"]) / 12) + 0.9
            if syns + steg < behov:
                ut.append(("varning", f"Läsregel: {namn}",
                           f"syns ≈ {syns:.1f} s, behöver {behov:.1f} s (mätt var {steg} s)"))
    # krockar: två textrader som täcker varandra till minst 30 % (av den mindre)
    krock = {}
    for t, _, hittade in bilder:
        for i, a in enumerate(hittade):
            for b in hittade[i + 1:]:
                ix = min(a["box"][2], b["box"][2]) - max(a["box"][0], b["box"][0])
                iy = min(a["box"][3], b["box"][3]) - max(a["box"][1], b["box"][1])
                yta = min((a["box"][2] - a["box"][0]) * a["h"], (b["box"][2] - b["box"][0]) * b["h"]) or 1
                if ix > 0 and iy > 0 and ix * iy / yta >= 0.3 and min(len(a["text"]), len(b["text"])) >= 3:
                    krock.setdefault((a["text"][:25], b["text"][:25]), []).append(t)
    for (a, b), ts in krock.items():
        ut.append(("varning", f"Text krockar: \"{a}\" och \"{b}\"", f"{ts[0]}–{ts[-1]} s"))
    if not any(x[0] == "fel" for x in ut):
        ut.append(("ok", "Budskapstexten ligger inom säkra zoner", f"{len(bilder)} bildrutor, {len(spar)} texter"))
    return ut, rutor, bilder, fel_rutor


def kontaktark(bilder, info, fmt, ut: Path, fel_rutor: list) -> None:
    if not bilder:
        return
    z = zoner(fmt)
    W, H = info["w"], info["h"]
    valda = [b for b in bilder if b[2]] or bilder
    if len(valda) > 10:
        valda = [valda[round(i * (len(valda) - 1) / 9)] for i in range(10)]
    bw = 270
    bh = round(bw * H / W)
    ark = Image.new("RGB", (bw * min(5, len(valda)), bh * ((len(valda) + 4) // 5)), "black")
    feltider = {(r["t"], tuple(r["box"])) for r in fel_rutor if r}
    for i, (t, img, hittade) in enumerate(valda):
        im = Image.fromarray(img).convert("RGB")
        d = ImageDraw.Draw(im, "RGBA")
        s = (W * z["left"], H * z["top"], W * (1 - z["right"]), H * (1 - z["bottom"]))
        d.rectangle([0, 0, W, s[1]], fill=(255, 0, 0, 40))
        d.rectangle([0, s[3], W, H], fill=(255, 0, 0, 40))
        d.rectangle([0, s[1], s[0], s[3]], fill=(255, 0, 0, 40))
        d.rectangle([s[2], s[1], W, s[3]], fill=(255, 0, 0, 40))
        d.line([W / 2, 0, W / 2, H], fill=(255, 220, 0, 160), width=2)
        for r in hittade:
            farg = (255, 40, 40, 255) if (t, tuple(r["box"])) in feltider else (40, 220, 90, 255)
            d.rectangle(r["box"], outline=farg, width=5)
        d.rectangle([0, 0, 260, 70], fill=(0, 0, 0, 170))
        d.text((14, 14), f"{t:.1f} s", fill="white", font_size=44)
        ark.paste(im.resize((bw, bh)), ((i % 5) * bw, (i // 5) * bh))
    ark.save(ut / "qa-video-kontakt.jpg", quality=82)


def kor(film: Path, ut: Path, steg: float = 0.5, slut_sek: float = 0.0, av: set | None = None) -> dict:
    av = set(av or ())
    info = probe(film)
    if not info["w"]:
        return {"film": str(film), "resultat": [("fel", "Filmen kan inte läsas", "")], "fel": 1, "varningar": 0}
    fmt = format_for(info["w"], info["h"])
    res = avkodning(film, info)
    if "ljud" not in av:
        res += ljud(film, info)
    rr, fynd = rorelse(film, info, slut_sek)
    res += [x for x in rr if not (("stillbild" in av and "tillastående" in x[1]) or ("ryck" in av and "ryck" in x[1]))]
    tr, rutor, bilder, fel_rutor = text(film, info, fmt, steg, slut_sek, av)
    res += tr
    ut.mkdir(parents=True, exist_ok=True)
    kontaktark(bilder, info, fmt, ut, fel_rutor)
    data = {"film": str(film), "format": fmt, "langd": round(info["langd"], 2), "resultat": res, "rorelse": fynd,
            "texter": [{k: r[k] for k in ("t", "text", "box", "kontrast")} for r in rutor],
            "fel": sum(1 for r in res if r[0] == "fel"), "varningar": sum(1 for r in res if r[0] == "varning"),
            "avstangt": sorted(av)}
    (ut / "qa-video.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    ikon = {"ok": "✅", "fel": "❌", "varning": "⚠️", "info": "ℹ️"}
    md = [f"# QA på färdig film – {film.name}", "",
          f"Format {fmt}, {info['langd']:.1f} s. " + (f"**{data['fel']} fel**" if data["fel"] else "**Inga fel.**")
          + (f" {data['varningar']} varningar att titta på." if data["varningar"] else ""), ""]
    if av:
        md += [f"Avstängt (beställarens beslut): {', '.join(sorted(av))}", ""]
    md += [f"- {ikon[r[0]]} {r[1]}" + (f" – {r[2]}" if r[2] else "") for r in res]
    md += ["", "Kontaktark: qa-video-kontakt.jpg (röda fält = plattformens knappar och text, gul linje = bildens "
           "mitt, grön/röd ram = budskapstext som hittades)."]
    (ut / "QA-video.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    data["md"] = "\n".join(md)
    return data


def avstangda(film: Path) -> set:
    """qa_av ur film.json i filmens mapp (work/<film>/film.json), om filmen ligger där."""
    for d in [film.parent, *film.parents][:4]:
        p = d / "film.json"
        if p.is_file():
            try:
                return set(json.loads(p.read_text(encoding="utf-8")).get("qa_av") or [])
            except (ValueError, OSError):
                return set()
    return set()


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("film")
    ap.add_argument("--ut", help="mapp för rapporten (standard: out/ bredvid filmen, annars filmens mapp)")
    ap.add_argument("--steg", type=float, default=0.5, help="sekunder mellan textkontrollerna")
    ap.add_argument("--slut-sek", type=float, default=0.0, help="sista sekunderna är slutbilden och kontrolleras inte")
    ap.add_argument("--av", default="", help="kommaseparerade kontroller att hoppa över")
    ap.add_argument("--tyst", action="store_true", help="skriv bara sammanfattningen")
    a = ap.parse_args(argv)
    film = Path(a.film).resolve()
    ut = Path(a.ut) if a.ut else (film.parent.parent / "out" if film.parent.name == "resultat" else film.parent)
    av = {x.strip() for x in a.av.split(",") if x.strip()} | avstangda(film)
    data = kor(film, ut, steg=a.steg, slut_sek=a.slut_sek, av=av)
    print(data["md"].splitlines()[2] if a.tyst else data["md"])
    print(f"rapport: {ut / 'QA-video.md'}")
    return 1 if data["fel"] else 0


if __name__ == "__main__":
    sys.exit(main())
