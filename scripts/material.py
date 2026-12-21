#!/usr/bin/env python3
"""REKLAMMATERIAL – den gemensamma materialmappen som Content Engine läser (Jonas 2026-12-10).

Jonas lägger allt material i en mapp (standard C:\\Users\\<du>\\REKLAMMATERIAL, annars miljövariabeln GK_MATERIAL):

  00 Släng in här   inkorg – sorteras av `sortera`
  01 Loggor         Portaler / Golfkuponger / Övriga
  02 Golfbanor      nya banbilder + genvägar "(arkiv)" till klubbarkivet
  03 Personer       en undermapp per person (bara personer som sagt ja)
  04 Klipp          egna klipp + genvägar till stockklipp och appinspelningar
  05 Bilder         produkter, presentkort, golfprylar, miljöer
  06 Inspiration    länkar.txt (en länk per rad, kommentar efter #) och videofiler
  07 Ljud           godkända ljud: Effekter / Musik / Musik – bara organiskt (topplåtar, aldrig annons)
  08 Färdigt        genvägar till allt färdigt (scripts/fardigt.py); indexet tar bara med "Utan text och logga"

  python scripts/material.py index              # läser hela mappen → work/_material/material.json + MATERIAL.md
  python scripts/material.py sortera            # visar var varje fil i inkorgen hamnar (flyttar inget)
  python scripts/material.py sortera --flytta   # flyttar dem; osäkra filer ligger kvar och listas
  python scripts/material.py flytta <fil> <mapp>   # flytta en fil själv, t.ex. "03 Personer/Anna"
  python scripts/material.py ljud               # lägger ljudbankens godkända ljud i 07 Ljud (+ LJUD.txt)
  python scripts/material.py referenser         # status för varje länk/videofil i 06 Inspiration (hämtar inget)
  python scripts/material.py referenser --hamta [--rea]
      # hämtar nya länkar med library/techniques/hamta.py (gratis, yt-dlp) och kör med --rea även rea-videos
      # lokala nedbrytning (gratis, ~2 min/film). Granskningen per klipp (skills/referens 3) görs sedan av agenten.

Inget här genererar video eller kostar pengar. Mappen `KLUBBAR/raderade` används aldrig.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAT = Path(os.environ.get("GK_MATERIAL") or Path.home() / "REKLAMMATERIAL")
UT = ROOT / "work" / "_material"
REFS = ROOT / "work" / "references"

INKORG = "00 Släng in här"
MAPPAR = {  # mappnamn → kategori
    "01 Loggor": "logga", "02 Golfbanor": "bana", "03 Personer": "person",
    "04 Klipp": "klipp", "05 Bilder": "bild", "06 Inspiration": "inspiration", "07 Ljud": "ljud",
}
FARDIGT, RENA = "08 Färdigt", "Utan text och logga"   # egna färdiga bilder; bara de rena är material
LJUDMAPP = "07 Ljud"
TOPPLAT = "Musik – bara organiskt (aldrig annons)"
BILD = {".jpg", ".jpeg", ".png", ".webp", ".avif", ".heic", ".tif", ".tiff", ".bmp", ".gif"}
VEKTOR = {".svg", ".ai", ".eps", ".pdf"}
VIDEO = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi"}
LJUD = {".mp3", ".wav", ".m4a", ".aac", ".flac"}
DOK = {".txt", ".md", ".csv", ".url", ".docx", ".rtf", ".html", ".htm", ".json"}
HOPPA = {"raderade", "kasserade", "__pycache__", ".git", "_arkiv"}
PORTALER = ["benifex", "benify", "epassi", "edenred", "wellnet", "soderberg", "söderberg", "actiwell", "falck",
            "flexpay", "e-passi", "sodexo", "pluxee"]
URL = re.compile(r"https?://[^\s<>\"')\]]+")


def kategori_for(p: Path) -> tuple[str, str]:
    """(kategori, underkategori) utifrån var filen ligger i materialmappen."""
    delar = p.relative_to(MAT).parts
    if not delar:
        return "okand", ""
    if delar[0] == INKORG:
        return "osorterat", ""
    if delar[0] == FARDIGT:
        return "eget", delar[2] if len(delar) > 3 else ""
    kat = MAPPAR.get(delar[0], "okand")
    under = delar[1] if len(delar) > 2 else ""
    return kat, under


def typ_for(ext: str) -> str:
    ext = ext.lower()
    for namn, mangd in (("bild", BILD), ("vektor", VEKTOR), ("video", VIDEO), ("ljud", LJUD), ("dokument", DOK)):
        if ext in mangd:
            return namn
    return "annat"


def bildmatt(p: Path) -> dict:
    try:
        from PIL import Image
        with Image.open(p) as im:
            alfa = im.mode in ("RGBA", "LA") or "transparency" in im.info
            return {"bredd": im.width, "hojd": im.height, "alfa": alfa}
    except Exception:
        return {}


def videomatt(p: Path) -> dict:
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height:format=duration", "-of", "json", str(p)],
                           capture_output=True, text=True, timeout=60)
        d = json.loads(r.stdout or "{}")
        s = (d.get("streams") or [{}])[0]
        return {"bredd": s.get("width"), "hojd": s.get("height"),
                "langd_s": round(float((d.get("format") or {}).get("duration") or 0), 2)}
    except Exception:
        return {}


def orientering(m: dict) -> str:
    b, h = m.get("bredd") or 0, m.get("hojd") or 0
    if not b or not h:
        return ""
    return "staende" if h > b * 1.05 else "liggande" if b > h * 1.05 else "kvadrat"


def gang_filer():
    """Alla filer i materialmappen, genvägar (arkiv) följs, raderade hoppas över."""
    for dirpath, dirnames, filenames in os.walk(MAT, followlinks=True):
        dirnames[:] = sorted(d for d in dirnames if d.lower() not in HOPPA and not d.startswith("."))
        if Path(dirpath) == MAT / FARDIGT:
            dirnames[:] = [d for d in dirnames if d == RENA]
            continue
        for f in sorted(filenames):
            if f.startswith(("~$", ".")) or f.lower() in ("desktop.ini", "thumbs.db"):
                continue
            yield Path(dirpath) / f


def index(tyst: bool = False) -> dict:
    if not MAT.exists():
        sys.exit(f"Materialmappen finns inte: {MAT} (sätt GK_MATERIAL)")
    UT.mkdir(parents=True, exist_ok=True)
    if MAT == Path(os.environ.get("GK_MATERIAL") or Path.home() / "REKLAMMATERIAL"):
        import fardigt
        fardigt.synka(tyst=True)
    gammal = {}
    if (UT / "material.json").exists():
        gammal = {f["sokvag"]: f for f in json.loads((UT / "material.json").read_text(encoding="utf-8"))["filer"]}
    filer = []
    for p in gang_filer():
        try:
            st = p.stat()
        except OSError:
            continue
        rel = p.relative_to(MAT).as_posix()
        g = gammal.get(rel)
        if g and g.get("storlek") == st.st_size and g.get("andrad") == int(st.st_mtime):
            filer.append(g)
            continue
        kat, under = kategori_for(p)
        typ = typ_for(p.suffix)
        delar = p.relative_to(MAT).parts
        post = {"sokvag": rel, "fil": str(p), "kategori": kat, "under": under, "typ": typ,
                "arkiv": any("(arkiv)" in d for d in delar), "storlek": st.st_size, "andrad": int(st.st_mtime)}
        if kat == "person" and len(delar) > 2:
            post["person"] = delar[1]
        if kat == "bana":
            # klubb = klubbmappen ("Klubbar scrape (arkiv)/<klubb>/…" eller "02 Golfbanor/<klubb>/…"),
            # annars filnamnet ("Bro Hof 1.jpg" → Bro Hof). "Golfbanor (arkiv)" är generella banbilder utan klubb.
            if delar[1].endswith("(arkiv)"):
                klubb = delar[2] if len(delar) > 3 and "Klubbar" in delar[1] else ""
            elif len(delar) > 2:
                klubb = delar[1]
            else:
                klubb = re.sub(r"[\s_-]*\d+$", "", p.stem).strip()
            if klubb:
                post["klubb"] = klubb
        if typ == "bild" and not post["arkiv"]:
            post |= bildmatt(p)
        elif typ == "ljud":
            post["langd_s"] = videomatt(p).get("langd_s")
        elif typ == "video":
            post |= videomatt(p)
        if post.get("bredd"):
            post["orientering"] = orientering(post)
        filer.append(post)
    data = {"mapp": str(MAT), "uppdaterad": dt.datetime.now().isoformat(timespec="seconds"), "filer": filer}
    (UT / "material.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (UT / "MATERIAL.md").write_text(sammanfattning(data), encoding="utf-8")
    if not tyst:
        print(sammanfattning(data, kort=True))
        print(f"→ {UT / 'MATERIAL.md'}")
    return data


def sammanfattning(data: dict, kort: bool = False) -> str:
    filer = data["filer"]
    per = {}
    for f in filer:
        per.setdefault(f["kategori"], []).append(f)
    rad = [f"# Reklammaterial – {data['mapp']}", "",
           f"Uppdaterad {data['uppdaterad']}. Läs detta innan en film planeras; allt här får användas i reklam.",
           "Genvägar som slutar på \"(arkiv)\" pekar på befintliga arkiv. Loggor, appskärmar och kvitton ritas aldrig av AI –",
           "de riktiga filerna härifrån läggs ovanpå.", ""]
    namn = {"logga": "Loggor", "bana": "Golfbanor", "person": "Personer", "klipp": "Klipp", "bild": "Bilder",
            "inspiration": "Inspiration", "ljud": "Ljud", "eget": "Egna bilder utan text och logga – återanvänd i nya annonser", "osorterat": "Osorterat i inkorgen", "okand": "Utanför mapparna"}
    for kat in ["osorterat", "logga", "bana", "person", "klipp", "bild", "eget", "ljud", "inspiration", "okand"]:
        lista = per.get(kat, [])
        if not lista:
            continue
        rad.append(f"## {namn[kat]} ({len(lista)})")
        if kat == "logga":
            for f in lista:
                rad.append(f"- {f['under'] or '–'}: `{f['sokvag']}`" + (" (genomskinlig)" if f.get("alfa") else ""))
        elif kat == "bana":
            klubbar = sorted({f.get("klubb", "") for f in lista if f.get("klubb")})
            nya = [f for f in lista if not f["arkiv"]]
            rad.append(f"- {len(klubbar)} klubbar/banor, {len(nya)} nya bilder utanför arkiven.")
            mappar = {}
            for f in nya:
                mappar.setdefault(f.get("klubb") or "(lösa bilder)", []).append(f)
            rad += [f"- ny: {k} – {len(v)} bilder (`{Path(v[0]['sokvag']).parent.as_posix()}/`)" for k, v in sorted(mappar.items())]
            if not kort:
                rad.append("- Klubbar: " + ", ".join(klubbar))
        elif kat == "person":
            personer = {}
            for f in lista:
                personer.setdefault(f.get("person") or "(ej namngiven – lägg i en mapp per person)", []).append(f)
            rad += [f"- {p}: {len(v)} filer" for p, v in sorted(personer.items())]
        elif kat == "ljud":
            grupper = {}
            for f in lista:
                if f["typ"] == "ljud":
                    grupper.setdefault(f["under"] or "lösa", []).append(f)
            for g, v in grupper.items():
                rad.append(f"- {g}: {len(v)} ljud" + (" – bara organiska inlägg, aldrig annons" if g == TOPPLAT else ""))
                if not kort:
                    rad += [f"  - `{f['sokvag']}` {f.get('langd_s', '?')} s" for f in v]
            rad.append(f"- Vad varje ljud är till och hur det nivåsätts: `{LJUDMAPP}/LJUD.txt`")
        elif kat == "klipp":
            grupper = {}
            for f in lista:
                grupper.setdefault(f["under"] or "egna", []).append(f)
            for g, v in grupper.items():
                rad.append(f"- {g}: {len(v)} klipp")
                if not kort:
                    rad += [f"  - `{f['sokvag']}` {f.get('langd_s', '?')} s, {f.get('orientering', '')}" for f in v]
        elif kat == "eget":
            import fardigt
            grupper = {}
            for f in (x for x in lista if x["typ"] == "bild"):
                d = Path(f["sokvag"])
                grupper.setdefault((d.parts[2], fardigt.bildnamn(Path(*d.parts[3:]).as_posix())), []).append(f)
            for (mapp, bild), v in sorted(grupper.items(), reverse=True):
                motiv = fardigt.las_motiv(MAT / FARDIGT / RENA / mapp).get(bild, "motiv ej beskrivet")
                rad.append(f"- **{motiv}**: " + ", ".join(f"`{x['sokvag']}`" for x in v))
        else:
            rad += [f"- `{f['sokvag']}`" for f in (lista if not kort else lista[:15])]
            if kort and len(lista) > 15:
                rad.append(f"- … och {len(lista) - 15} till")
        rad.append("")
    return "\n".join(rad) + "\n"


# ---------- sortering av inkorgen ----------

def kanda_klubbar() -> list[str]:
    namn = set()
    for f in ("02 Golfbanor/Klubbar scrape (arkiv)", "02 Golfbanor/Klubbar godkända (arkiv)"):
        d = MAT / f
        if d.exists():
            namn |= {x.name for x in d.iterdir() if x.is_dir()}
    return sorted((n for n in namn if len(normalisera(n)) >= 4), key=len, reverse=True)


def normalisera(s: str) -> str:
    return re.sub(r"[^a-zåäö0-9]+", " ", s.lower()).strip()


def gissa(p: Path, klubbar: list[str]) -> tuple[str | None, str]:
    """(målmapp relativt MAT eller None, varför). None = osäker → agenten tittar på filen och använder `flytta`."""
    namn = normalisera(p.stem)
    ext = p.suffix.lower()
    typ = typ_for(ext)
    if typ == "dokument":
        return "06 Inspiration/dokument", "dokument – länkarna förs in i länkar.txt"
    if any(k in namn for k in ("inspo", "inspiration", "referens", "reference")):
        return "06 Inspiration", "namnet säger inspiration"
    if typ == "ljud":
        storlek = p.stat().st_size if p.exists() else 0
        return f"{LJUDMAPP}/Effekter" if storlek < 2_000_000 else f"{LJUDMAPP}/Musik", \
            "ljudfil – kort = effekt, lång = musik"
    if any(k in namn.replace(" ", "") for k in PORTALER):
        return "01 Loggor/Portaler", "portalnamn i filnamnet"
    if "golfkuponger" in namn.replace(" ", "") and (typ == "vektor" or "logo" in namn or "logga" in namn):
        return "01 Loggor/Golfkuponger", "vår logga"
    if any(w in namn.split() for w in ("logo", "logga", "logotyp", "logotype")) or "logo" in namn:
        return "01 Loggor/Övriga", "logga i filnamnet"
    if typ == "vektor":
        return "01 Loggor/Övriga", "vektorfil – oftast en logga"
    if typ == "video":
        return "04 Klipp", "videofil"
    if typ == "bild":
        for k in klubbar:
            if normalisera(k) and normalisera(k) in namn:
                return f"02 Golfbanor/{k}", f"klubbnamn i filnamnet ({k})"
        if any(w in namn for w in ("golfbana", "bana", "course", "fairway", "green", "hole", "hål", "tee")):
            return "02 Golfbanor", "bana i filnamnet"
        if any(w in namn for w in ("person", "portratt", "porträtt", "ansikte", "face", "profil", "headshot", "golfare")):
            return "03 Personer", "person i filnamnet – lägg i en mapp per person"
        if any(w in namn for w in ("boll", "ball", "klubba", "club", "bag", "handske", "glove", "tee", "presentkort",
                                   "kort", "produkt", "product")):
            return "05 Bilder/Golfprylar" if not ("presentkort" in namn or "kort" in namn.split()) else "05 Bilder", \
                "produkt i filnamnet"
        return None, "bild – titta på den och välj golfbana/person/bild/logga"
    return None, "okänd filtyp"


def lankar_ur(p: Path) -> list[str]:
    try:
        if p.suffix.lower() == ".docx":
            import zipfile
            text = zipfile.ZipFile(p).read("word/document.xml").decode("utf-8", "ignore")
            text = re.sub(r"<[^>]+>", " ", text)
        else:
            text = p.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return []
    return [u.rstrip(".,;") for u in URL.findall(text)]


def lagg_till_lankar(urls: list[str], kalla: str) -> int:
    lf = MAT / "06 Inspiration" / "länkar.txt"
    befintligt = lf.read_text(encoding="utf-8") if lf.exists() else ""
    nya = [u for u in dict.fromkeys(urls) if u not in befintligt]
    if nya:
        with lf.open("a", encoding="utf-8") as f:
            f.write(f"\n# Från {kalla} ({dt.date.today()})\n" + "".join(f"{u}\n" for u in nya))
    return len(nya)


def unik(mal: Path) -> Path:
    if not mal.exists():
        return mal
    i = 2
    while (mal.with_name(f"{mal.stem} ({i}){mal.suffix}")).exists():
        i += 1
    return mal.with_name(f"{mal.stem} ({i}){mal.suffix}")


def flytta_fil(p: Path, mapp: str) -> Path:
    mal = MAT / mapp
    mal.mkdir(parents=True, exist_ok=True)
    ny = unik(mal / p.name)
    shutil.move(str(p), str(ny))
    with (UT / "sortering.log").open("a", encoding="utf-8") as f:
        f.write(f"{dt.datetime.now().isoformat(timespec='seconds')}\t{p.name}\t→ {ny.relative_to(MAT).as_posix()}\n")
    return ny


def sortera(flytta: bool) -> int:
    ink = MAT / INKORG
    filer = [p for p in sorted(ink.rglob("*")) if p.is_file() and p.name.lower() not in ("desktop.ini", "thumbs.db")]
    if not filer:
        print("Inkorgen är tom.")
        return 0
    UT.mkdir(parents=True, exist_ok=True)
    klubbar = kanda_klubbar()
    osakra = []
    for p in filer:
        mal, varfor = gissa(p, klubbar)
        if typ_for(p.suffix) == "dokument":
            urls = lankar_ur(p)
            varfor += f" ({len(urls)} länkar)"
            if flytta and urls:
                lagg_till_lankar(urls, p.name)
        if mal is None:
            osakra.append((p, varfor))
            continue
        print(f"{'flyttad' if flytta else 'flyttas'}: {p.relative_to(ink)} → {mal}   ({varfor})")
        if flytta:
            flytta_fil(p, mal)
    for p, varfor in osakra:
        print(f"OSÄKER: {p}   ({varfor})")
    if osakra:
        print(f"\n{len(osakra)} fil(er) ligger kvar. Titta på dem och kör: python scripts/material.py flytta <fil> <mapp>")
    if not flytta:
        print("\nInget flyttat. Kör med --flytta för att sortera.")
    else:
        index(tyst=True)
    return 0


# ---------- referenser i 06 Inspiration ----------

def las_lankar() -> list[dict]:
    lf = MAT / "06 Inspiration" / "länkar.txt"
    ut = []
    if not lf.exists():
        return ut
    egen = True  # Jonas egna länkar står överst; referensbankens lista under rubriken "Redan hämtade"
    for rad in lf.read_text(encoding="utf-8").splitlines():
        s = rad.strip()
        if s.startswith("#") and "Redan hämtade" in s:
            egen = False
        if not s or s.startswith("#"):
            continue
        m = URL.search(s)
        if not m:
            continue
        kommentar = s[m.end():].split("#", 1)[1].strip() if "#" in s[m.end():] else ""
        ut.append({"lank": m.group(0), "kommentar": kommentar, "egen": egen})
    return ut


def lank_id(url: str) -> str:
    for rx in (r"[?&]v=([A-Za-z0-9_-]{6,})", r"youtu\.be/([A-Za-z0-9_-]{6,})", r"/shorts/([A-Za-z0-9_-]{6,})",
               r"instagram\.com/(?:reel|p|tv)/([A-Za-z0-9_-]+)", r"tiktok\.com/.*/video/(\d+)", r"[?&]id=(\d+)",
               r"vimeo\.com/(\d+)"):
        m = re.search(rx, url)
        if m:
            return m.group(1)
    return re.sub(r"[^A-Za-z0-9]", "", url.rsplit("/", 1)[-1])[:40]


RANG = {"ny": 0, "hämtad": 1, "nedbruten – granskning saknas": 2, "granskad": 3}


def ref_mappar() -> dict[str, Path]:
    """länk eller id → mapp i work/references (finns flera mappar för samma länk vinner den mest färdiga)."""
    karta = {}

    def satt(nyckel, d):
        if nyckel not in karta or RANG[ref_status(d)] > RANG[ref_status(karta[nyckel])]:
            karta[nyckel] = d
    if not REFS.exists():
        return karta
    for d in REFS.iterdir():
        if not d.is_dir():
            continue
        karta[d.name] = d
        m = d / "meta.json"
        if m.exists():
            try:
                meta = json.loads(m.read_text(encoding="utf-8"))
                for k in ("länk", "lank", "webpage_url", "url"):
                    if meta.get(k):
                        satt(meta[k].rstrip("/"), d)
            except Exception:
                pass
    idx = REFS / "INDEX.md"
    if idx.exists():
        for rad in idx.read_text(encoding="utf-8").splitlines():
            m = re.search(r"`([^`/]+)/`.*?(https?://\S+?)\s*\|?\s*$", rad)
            if m and (REFS / m.group(1)).exists():
                satt(m.group(2).rstrip("/"), REFS / m.group(1))
    return karta


def hitta_ref(url: str, karta: dict[str, Path]) -> Path | None:
    vid = lank_id(url)
    kandidater = [karta[url.rstrip("/")]] if url.rstrip("/") in karta else []
    kandidater += [d for namn, d in karta.items() if not namn.startswith("http") and namn.endswith("-" + vid)]
    return max(kandidater, key=lambda d: RANG[ref_status(d)], default=None)


def ref_status(d: Path | None) -> str:
    if d is None or not (d / "video.mp4").exists() and not any(d.glob("slide-*.mp4")):
        return "ny"
    rea = d / "rea"
    if not (rea / "breakdown.json").exists():
        return "hämtad"
    svar = rea / "review_answers.json"
    if (rea / "VIDEO.md").exists() and svar.exists():
        # rea-video skriver en tom mall; granskad = någon har fyllt i den (by eller minst en berättelsepunkt)
        try:
            svaren = json.loads(svar.read_text(encoding="utf-8"))
        except ValueError:
            svaren = {}
        if svaren.get("by") or any((s.get("narrative") or {}).get("point") for s in svaren.get("shots", [])):
            return "granskad"
    return "nedbruten – granskning saknas"


def referenser(hamta: bool, rea: bool) -> int:
    karta = ref_mappar()
    poster = las_lankar()
    # videofiler som Jonas lagt direkt i 06 Inspiration
    insp = MAT / "06 Inspiration"
    for v in sorted(insp.glob("*")) if insp.exists() else []:
        if v.suffix.lower() in VIDEO:
            poster.append({"lank": "", "fil": v, "kommentar": ""})
    rader, nya = [], 0
    for post in poster:
        if post.get("fil"):
            slug = "fil-" + re.sub(r"[^A-Za-z0-9_-]+", "-", post["fil"].stem).strip("-")[:40]
            d = REFS / slug
            if hamta and not (d / "video.mp4").exists():
                d.mkdir(parents=True, exist_ok=True)
                shutil.copy2(post["fil"], d / "video.mp4")
                (d / "meta.json").write_text(json.dumps({"länk": "", "fil": str(post["fil"]), "plattform": "fil",
                                                         "id": slug}, ensure_ascii=False, indent=2), encoding="utf-8")
        else:
            d = hitta_ref(post["lank"], karta)
            if d is None and hamta:
                r = subprocess.run([sys.executable, "-I", str(ROOT / "library/techniques/hamta.py"), post["lank"]],
                                   capture_output=True, text=True, encoding="utf-8", errors="replace")
                m = re.search(r"mapp:\s*(.+)", r.stdout)
                if r.returncode or not m:
                    print(f"KUNDE INTE HÄMTA {post['lank']}: {(r.stderr or r.stdout).strip()[-300:]}")
                else:
                    d = Path(m.group(1).strip())
                    nya += 1
        if d is not None and ref_status(d) != "ny" and post.get("kommentar"):
            mp = d / "meta.json"
            meta = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {}
            if meta.get("kommentar") != post["kommentar"]:
                meta["kommentar"] = post["kommentar"]  # från länkar.txt
                mp.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        if rea and d is not None and ref_status(d) == "hämtad" and (d / "video.mp4").exists():
            kor_rea(d)
        rader.append((ref_status(d if d is not None and d.exists() else None), post, d))
    UT.mkdir(parents=True, exist_ok=True)
    data = [{"status": s, "lank": p.get("lank") or str(p.get("fil")), "kommentar": p.get("kommentar", ""),
             "mapp": d.relative_to(ROOT).as_posix() if d is not None and d.exists() else None} for s, p, d in rader]
    (UT / "referenser.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    per = {}
    for s, p, d in rader:
        per.setdefault(s, []).append(p.get("lank") or str(p.get("fil")))
    for s in ("granskad", "nedbruten – granskning saknas", "hämtad", "ny"):
        if per.get(s):
            print(f"{s}: {len(per[s])}")
            if s != "granskad":
                print("".join(f"  {x}\n" for x in per[s][:30]), end="")
    if nya:
        print(f"{nya} nya hämtade.")
    if not hamta and per.get("ny"):
        print("\nInget hämtat. Kör med --hamta (och --rea för nedbrytning).")
    if per.get("nedbruten – granskning saknas"):
        print("Granska klippen enligt skills/referens punkt 3 innan de används.")
    return 0


def kor_rea(d: Path) -> None:
    exe = ROOT / "work/_verktyg/rea-video/.venv/Scripts/rea-video.exe"
    if not exe.exists():
        print(f"rea-video saknas ({exe}) – se skills/referens punkt 3.")
        return
    env = os.environ | {"PYTHONIOENCODING": "utf-8", "REA_VIDEO_LANG": "en"}
    print(f"rea-video: {d.name} …")
    for args in (["decompose", "video.mp4", "-o", "rea", "--lang", "en"], ["review", "rea"]):
        r = subprocess.run([str(exe), *args], cwd=d, env=env, capture_output=True, text=True, encoding="utf-8",
                           errors="replace")
        if r.returncode:
            print(f"  fel i {args[0]}: {(r.stderr or r.stdout).strip()[-300:]}")
            return


# ---------- ljud ----------

def ljud() -> int:
    """Lägger ljudbankens godkända ljud (library/sounds, alla verified) i 07 Ljud, i den form de används
    (klippta där banken har en klippning), och skriver LJUD.txt med roll, nivå och licens.
    Topplåtar hamnar i en egen mapp: bara organiska inlägg, aldrig annons. Befintliga filer skrivs inte över."""
    sys.path.insert(0, str(ROOT / "library" / "sounds"))
    import sounds  # noqa: E402
    mal = MAT / LJUDMAPP
    rader, nya, fel = [], 0, []
    for sid, it in sorted(sounds.items().items()):
        if it.get("status") != "verified":
            continue
        b = it["bank"]
        if "topplåt" in b.get("license", "").lower():
            under = TOPPLAT
        else:
            under = "Musik" if sid.startswith("music.") else "Effekter"
        try:
            src = sounds.get(sid, cut=bool(b.get("cut")))
        except Exception as e:  # nätverk/ffmpeg – fortsätt med resten
            fel.append(f"{sid}: {e}")
            continue
        namn = re.sub(r'[<>:"/\\|?*]', "", it["name"]).strip()
        dest = mal / under / f"{namn} ({sid}){src.suffix}"
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            shutil.copyfile(src, dest)
            nya += 1
        rader.append(f"{under}/{dest.name}\n  id: {sid}\n  roll: {b.get('role', '')}\n  nivå: {b.get('level', '')}\n"
                     f"  licens: {b.get('license', '')}\n  använd i: {b.get('used_in', '')}\n")
    hu = ("LJUD – godkända ljud för Golfkupongers filmer (synkas från ljudbanken: python scripts/material.py ljud)\n"
          "Effekter och Musik får användas i annonser. \"" + TOPPLAT + "\": bara organiska inlägg, aldrig annons.\n"
          "Nya ljud du godkänt: lägg dem i Effekter eller Musik, så tar Claude in dem i ljudbanken.\n\n")
    (mal / "LJUD.txt").write_text(hu + "\n".join(rader), encoding="utf-8")
    print(f"{len(rader)} godkända ljud i {mal} ({nya} nya)")
    for f in fel:
        print("  kunde inte hämtas:", f)
    UT.mkdir(parents=True, exist_ok=True)
    index(tyst=True)
    return 1 if fel else 0


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("index")
    b = sub.add_parser("bildsok", help="Sök motiv, personer, ljus och plats för text i banbilder")
    b.add_argument("fraga")
    b.add_argument("--format", default="9:16", choices=["9:16", "4:5", "1:1", "16:9"])
    b.add_argument("--uppdatera", action="store_true")
    sub.add_parser("ljud")
    s = sub.add_parser("sortera")
    s.add_argument("--flytta", action="store_true")
    f = sub.add_parser("flytta")
    f.add_argument("fil", type=Path)
    f.add_argument("mapp")
    r = sub.add_parser("referenser")
    r.add_argument("--hamta", action="store_true")
    r.add_argument("--rea", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "bildsok":
        sys.path.insert(0, str(ROOT))
        from engine.atelje.photo_search import search
        print(json.dumps(search(a.fraga, a.format, refresh=a.uppdatera), ensure_ascii=False, indent=2))
        return 0
    if a.cmd == "index":
        index()
        return 0
    if a.cmd == "sortera":
        return sortera(a.flytta)
    if a.cmd == "ljud":
        return ljud()
    if a.cmd == "flytta":
        p = a.fil if a.fil.is_absolute() else (MAT / INKORG / a.fil if (MAT / INKORG / a.fil).exists() else a.fil)
        if not p.exists():
            sys.exit(f"finns inte: {p}")
        if a.mapp.split("/")[0] not in MAPPAR:
            sys.exit(f"okänd mapp: {a.mapp} (börja med en av {', '.join(MAPPAR)})")
        UT.mkdir(parents=True, exist_ok=True)
        print("flyttad →", flytta_fil(p, a.mapp).relative_to(MAT).as_posix())
        index(tyst=True)
        return 0
    return referenser(a.hamta, a.rea)


if __name__ == "__main__":
    raise SystemExit(main())
