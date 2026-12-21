"""Annonsreferenser: leta annonser från mindre kända företag, låt Jonas välja Ja/Nej, använd aldrig samma igen.

Samma flöde för Claude och Codex – instruktionen står i skills/annonsreferenser/SKILL.md.

  library/annonser/omgangar/<omgång>.json   registret (i git): alla annonser som setts, med källa, bildavtryck och val
  library/annonser/mall.html, BRIEF.md      sidans mall och briefen till den som letar
  work/_annonser/<omgång>/                  bara på datorn: kandidater/, ark/, sida/ (index.html + bilder/)
  REKLAMMATERIAL/06 Inspiration/Annonser/   bilderna Jonas valt: Ja/ och Kasserade/, fylls automatiskt vid varje val

Andras annonsbilder checkas aldrig in (repot är publikt). Avtrycket i registret räcker för att känna igen dem.

  python scripts/annonser.py ny <omgång> --omrade a="Norden" --omrade b="Sport"   # mapp, brief, smakark, redan sedda
  python scripts/annonser.py kolla <omgång> [bokstav]      # dubbletter, format, fält, förbjudna löften
  python scripts/annonser.py ark <omgång> [bokstav]        # kontaktark för granskning
  python scripts/annonser.py gallra <omgång> a/03-x.jpg "varför"
  python scripts/annonser.py bygg <omgång> --av Codex [--rubrik "100 nya annonser att välja bland"]
  python scripts/annonser.py visa                          # sidan lokalt; Ja/Nej sparas direkt i registret
  python scripts/annonser.py val <omgång> [--ja 1,4-9 --nej 2 --resten nej]   # annars läses det kopierade valet från stdin
  python scripts/annonser.py mappar                        # bygg om bildmapparna Ja och Kasserade
  python scripts/annonser.py byggd <omgång> 4 work/gk-x    # vår version är gjord
  python scripts/annonser.py status
"""
from __future__ import annotations

import argparse
import datetime as dt
import difflib
import html
import hashlib
from collections import Counter
import json
import os
import re
import shutil
import sys
import threading
import unicodedata
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BANK = ROOT / "library" / "annonser"
SMAK = ROOT / "library" / "smak" / "jonas.md"
WORK = Path(os.environ.get("GK_WORK_DIR", ROOT / "work")) / "_annonser"
MAT = Path(os.environ.get("GK_MATERIAL") or Path.home() / "REKLAMMATERIAL")
MAPPAR = {"ja": "Ja", "nej": "Kasserade"}     # Kasserade hoppas över i scripts/material.py, så att den aldrig blir inspiration
PORT = 8771
SCHEMA = "annonser/v1"
NAMN_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,60}$")
# ja/nej = Jonas val · "" = visad men inte vald · utgallrad = bort i granskningen · sedd = från omgångar utan val per bild
VAL = ("ja", "nej", "")
STATUSAR = (*VAL, "utgallrad", "sedd")
# Ordningen på sidan: Jonas favoritstil först (library/smak/jonas.md).
TYPER = "BACDE"
KRAV = ("fil", "foretag", "vad_de_gor", "text_i_annonsen", "varfor", "rubrik", "bild", "kalla")
FALT = ("foretag", "vad_de_gor", "land", "ar", "byra", "text_i_annonsen", "text_pa_svenska", "varfor", "typ", "rubrik",
        "underrad", "bild", "kalla", "bild_url", "osakert")
MIN_SIDA = 600
LIKA_BITAR = 16          # av 256: samma bild i annan storlek eller komprimering (olika bilder ur samma serie: 21+)
LIKA_TEXT = 0.86
# Löften som inte får stå i våra rubriker (Notion och faktabanken).
FORBJUDET = re.compile(r"halva priset|helt godkän|godkän[dt] för friskvård|skattefri|hundratals (golf)?(ban|klubb)"
                       r"|hela (nästa )?säsongen|alla har rätt", re.I)
# å, ä, ö som blivit ? när filen skrevs genom en konsol med fel teckenkodning
TRASIGT = re.compile(r"\w\?(?=\w|[.,])|(?<!\w)\w{1,2}\?(?=\s[a-zåäö])|(?:^|\s)\?\w|\ufffd|Ã[¥¤¶]")
_las = threading.RLock()


class Fel(Exception):
    pass


# ---------- registret ----------
def _omgang(namn: str) -> str:
    if not NAMN_RE.match(namn or ""):
        raise Fel(f"Ogiltigt namn på omgången: {namn!r}. Använd små bokstäver, siffror och bindestreck.")
    return namn


def regfil(omg: str) -> Path:
    return BANK / "omgangar" / f"{_omgang(omg)}.json"


def las(omg: str) -> dict:
    try:
        return json.loads(regfil(omg).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise Fel(f"Omgången {omg} finns inte i registret.") from None


def spara(reg: dict) -> None:
    fil = regfil(reg["omgang"])
    fil.parent.mkdir(parents=True, exist_ok=True)
    tmp = fil.with_suffix(".tmp")
    tmp.write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    tmp.replace(fil)


def omgangar() -> list[dict]:
    ut = [json.loads(f.read_text(encoding="utf-8")) for f in sorted((BANK / "omgangar").glob("*.json"))]
    return sorted(ut, key=lambda r: (r["datum"], r["omgang"]))


def visade(reg: dict) -> list[dict]:
    return sorted((a for a in reg["annonser"] if a.get("nr")), key=lambda a: a["nr"])


# ---------- känna igen en annons ----------
def avtryck(fil: Path) -> str:
    """dHash 16x16 (256 bitar, hex): lika för samma bild i annan storlek, format eller komprimering."""
    from PIL import Image
    with Image.open(fil) as im:
        px = im.convert("L").resize((17, 16), Image.Resampling.LANCZOS).tobytes()
    bitar = "".join("1" if px[r * 17 + k] > px[r * 17 + k + 1] else "0" for r in range(16) for k in range(16))
    return f"{int(bitar, 2):064x}"


def _avstand(a: str, b: str) -> int:
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def _ren(s) -> str:
    s = unicodedata.normalize("NFKD", str(s or "").lower())
    return re.sub(r"[^a-z0-9]+", " ", "".join(c for c in s if not unicodedata.combining(c))).strip()


def _url(u) -> str:
    return re.sub(r"^https?://(www\.)?|#.*$|/+$", "", str(u or "").strip().lower())


def dubblett(a: dict, andra: list[dict]) -> tuple[str, str] | None:
    """('dubblett'|'obs', varför) mot annonser som redan setts. obs = samma företag, titta själv."""
    obs = None
    fa, ta = _ren(a.get("foretag")), _ren(a.get("text_i_annonsen"))
    for b in andra:
        vem = f"{b['foretag']} ({b['var']})"
        if a.get("avtryck") and b.get("avtryck") and _avstand(a["avtryck"], b["avtryck"]) <= LIKA_BITAR:
            return "dubblett", f"samma bild som {vem}"
        if a.get("bild_url") and _url(a["bild_url"]) == _url(b.get("bild_url")):
            return "dubblett", f"samma bildadress som {vem}"
        fb = _ren(b.get("foretag"))
        if not fa or not fb or not (f" {fa} " in f" {fb} " or f" {fb} " in f" {fa} "):
            continue
        tb = _ren(b.get("text_i_annonsen"))
        if ta and tb and difflib.SequenceMatcher(None, ta, tb).ratio() >= LIKA_TEXT:
            if a.get("annat_motiv") and b.get("status") != "nej":      # ny bild ur en kampanj som inte är kasserad
                obs = obs or ("obs", f"annat motiv, samma text som {vem}")
                continue
            return "dubblett", f"samma text som {vem}"
        obs = obs or ("obs", f"samma företag som {vem} – kontrollera att det är en annan annons")
    return obs


def sedda(utom: str = "") -> list[dict]:
    return [{**a, "var": f"{r['omgang']} {a.get('nr') or a['nyckel']}, {a.get('status') or 'inte vald'}"}
            for r in omgangar() if r["omgang"] != utom for a in r["annonser"]]


# ---------- kandidater ----------
def mapp(omg: str) -> Path:
    return WORK / _omgang(omg)


def kandidater(omg: str) -> list[dict]:
    ut = []
    for d in sorted((mapp(omg) / "kandidater").glob("*/KALLOR.json")):
        try:
            rader = json.loads(d.read_text(encoding="utf-8-sig"))
        except json.JSONDecodeError as e:
            raise Fel(f"{d} är inte giltig JSON: {e}") from None
        for x in rader:
            bild = d.parent / (Path(str(x.get("fil") or "")).name or "saknar-filnamn")
            ut.append({**x, "nyckel": f"{d.parent.name}/{bild.name}", "_bild": bild,
                       "varfor": x.get("varfor") or x.get("varfor_snygg") or x.get("varfor_tydlig")})
    return ut


def _gallrade(omg: str) -> dict:
    f = mapp(omg) / "GALLRADE.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def granska(omg: str, bokstav: str = "") -> tuple[list[dict], dict[str, list[str]], dict[str, str]]:
    """(kandidater utan gallrade, fel per nyckel, obs per nyckel). Jämför med registret och inom omgången."""
    from PIL import Image
    gallrade, jamfor = _gallrade(omg), sedda(utom=omg)
    ut, fel, obs, motiveringar = [], {}, {}, {}
    for a in kandidater(omg):
        n = a["nyckel"]
        if n in gallrade:
            continue
        f = [f"saknar {k}" for k in KRAV if not str(a.get(k) or "").strip()]
        if not a["_bild"].is_file():
            f.append("bildfilen saknas")
        else:
            try:
                with Image.open(a["_bild"]) as im:
                    if min(im.size) < MIN_SIDA:
                        f.append(f"för liten bild: {im.width}x{im.height}, kortaste sidan ska vara minst {MIN_SIDA}")
                a["avtryck"] = avtryck(a["_bild"])
            except OSError:
                f.append("bilden går inte att öppna")
        if a.get("kalla") and not str(a["kalla"]).startswith(("http://", "https://")):
            f.append("källan är ingen webbadress")
        if trasiga := [k for k in FALT if k not in ("kalla", "bild_url") and TRASIGT.search(str(a.get(k) or ""))]:
            f.append(f"trasiga bokstäver i {', '.join(trasiga)}: spara KALLOR.json som UTF-8")
        if (v := _ren(a.get("varfor"))) and motiveringar.setdefault(v, n) != n:
            f.append(f"samma varfor som {motiveringar[v]}: skriv varför just den här är bra")
        for k in ("rubrik", "underrad", "bild"):
            if m := FORBJUDET.search(str(a.get(k) or "")):
                f.append(f"förbjudet löfte i {k}: {m[0]!r}")
        d = dubblett(a, jamfor)
        jamfor.append({**a, "foretag": a.get("foretag") or "okänt", "var": f"denna omgång {n}"})
        if d and d[0] == "dubblett":
            f.append(d[1])
        if bokstav and not n.startswith(f"{bokstav}/"):
            continue
        ut.append(a)
        if f:
            fel[n] = f
        elif d:
            obs[n] = d[1]
    return ut, fel, obs


# ---------- steg ----------
def ny(omg: str, omraden: dict[str, str], mal: int = 15) -> Path:
    if regfil(omg).exists() or mapp(omg).exists():
        raise Fel(f"Omgången {omg} finns redan. Välj ett nytt namn.")
    if not omraden or any(not re.fullmatch(r"[a-z]", k) for k in omraden):
        raise Fel('Ange minst ett område: --omrade a="Norden"')
    m = mapp(omg)
    for k in omraden:
        (m / "kandidater" / k).mkdir(parents=True)
    per: dict[str, list[str]] = {}
    for a in sedda():
        per.setdefault(str(a["foretag"]), []).append(" ".join(str(a.get("text_i_annonsen") or a["nyckel"]).split())[:90])
    (m / "SEDDA.md").write_text("# Redan sedda annonser – ta inte med dem igen\n\n" + "".join(
        f"- **{f}**: {' · '.join(t)}\n" for f, t in sorted(per.items(), key=lambda p: p[0].lower())), encoding="utf-8")
    smak = smakark(m / "smak.jpg")
    brief = (BANK / "BRIEF.md").read_text(encoding="utf-8")
    for k, v in {"OMGANG": omg, "MAPP": m.as_posix(), "MAL": str(mal), "ROT": ROOT.as_posix(),
                 "SMAKARK": f"`{smak.as_posix()}` (grönt JA, rött NEJ)" if smak else "(saknas på den här datorn, läs texten)",
                 "OMRADEN": "\n".join(f"- **{k}**: {v}" for k, v in sorted(omraden.items()))}.items():
        brief = brief.replace("{{" + k + "}}", v)
    (m / "BRIEF.md").write_text(brief, encoding="utf-8")
    return m


def _ark(rutor: list[tuple[Path, str, str]], ut: Path, kol: int, b: int, h: int) -> Path:
    from PIL import Image, ImageDraw, ImageFont
    try:
        font = ImageFont.truetype("arial.ttf", 17)
    except OSError:
        font = ImageFont.load_default()
    im = Image.new("RGB", (b * kol, h * -(-len(rutor) // kol)), "white")
    d = ImageDraw.Draw(im)
    for i, (fil, text, farg) in enumerate(rutor):
        x, y = i % kol * b, i // kol * h
        d.text((x + 6, y + 6), text[:b // 9], fill=farg, font=font)
        with Image.open(fil) as bild:
            bild = bild.convert("RGB")
            bild.thumbnail((b - 12, h - 36))
            im.paste(bild, (x + 6, y + 30))
    ut.parent.mkdir(parents=True, exist_ok=True)
    im.save(ut, quality=86)
    return ut


def utfall(omg, nr, paths=None, status=None):
    """Private, version-bound verdicts on our own executions. Never change the reference vote."""
    directory = mapp(omg) / "utfall"
    file = directory / f"{int(nr)}.json"
    rows = json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}
    for path in paths or []:
        path = Path(path).resolve()
        if not path.is_relative_to(WORK.parent.resolve()) or path.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp", ".mp4") or not path.is_file():
            raise Fel("Ange en färdig fil i work/")
        key = hashlib.sha256(path.read_bytes()).hexdigest()
        rows[key] = dict(fil=str(path), status=status or rows.get(key, {}).get("status", "utkast"))
    if paths:
        directory.mkdir(parents=True, exist_ok=True)
        tmp = file.with_suffix(".tmp")
        tmp.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(file)
    votes = set()
    for key, row in rows.items():
        path = Path(row["fil"])
        if (path.resolve().is_relative_to(WORK.parent.resolve()) and path.is_file()
                and hashlib.sha256(path.read_bytes()).hexdigest() == key):
            votes.add(row["status"])
    return int("godkänd" in votes) - int("underkänd" in votes)


def urval(status, count):
    """Spread samples over styles, companies and batches, favour successful adaptations."""
    pool, seen = [], set()
    for r in reversed(omgangar()):
        for a in visade(r):
            fil = mapp(r["omgang"]) / "sida" / "bilder" / a["fil"]
            key = a.get("avtryck") or str(fil)
            if a.get("status") != status or key in seen or not fil.is_file():
                continue
            seen.add(key)
            pool.append(dict(fil=fil, typ=a.get("typ") or "övrig", bolag=a["foretag"].casefold(),
                             omg=r["omgang"], nr=a["nr"], namn=a["foretag"], utfall=utfall(r["omgang"], a["nr"])))
    sizes = Counter(a["typ"] for a in pool)
    used = {k: Counter() for k in ("typ", "bolag", "omg")}
    result = []
    while pool and len(result) < count:
        def cost(a):
            return (used["typ"][a["typ"]] > 0,
                    used["typ"][a["typ"]] / sizes[a["typ"]]**.5 + .4*used["bolag"][a["bolag"]]
                    + .03*used["omg"][a["omg"]] - .2*a["utfall"])
        best = min(pool, key=cost)
        result.append(best)
        for k in used:
            used[k][best[k]] += 1
        pool.remove(best)
    return result


def smakark(ut: Path) -> Path | None:
    alla = []
    for status, n, color in (("ja", 18, "green"), ("nej", 12, "red")):
        for a in urval(status, n):
            label = f"{status.upper()} {a['typ']} #{a['nr']} {a['namn']}"
            alla.append((a["fil"], label, color))
    return _ark(alla, ut, 6, 300, 330) if alla else None


def ark(omg: str, bokstav: str = "") -> list[Path]:
    lista, fel, obs = granska(omg, bokstav)
    lista = [a for a in lista if a.get("avtryck")]
    ut = []
    for i in range(0, len(lista), 8):
        rutor = [(a["_bild"], a["nyckel"], "red" if a["nyckel"] in fel else "orange" if a["nyckel"] in obs else "black")
                 for a in lista[i:i + 8]]
        ut.append(_ark(rutor, mapp(omg) / "ark" / f"ark-{bokstav or 'alla'}-{i // 8 + 1}.jpg", 4, 480, 560))
    return ut


def gallra(omg: str, nyckel: str, skal: str) -> None:
    if nyckel not in {a["nyckel"] for a in kandidater(omg)}:
        raise Fel(f"{nyckel} finns inte bland kandidaterna.")
    if not skal.strip():
        raise Fel("Skriv varför den gallras.")
    g = {**_gallrade(omg), nyckel: skal.strip()}
    (mapp(omg) / "GALLRADE.json").write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8")


def post(a: dict) -> dict:
    """Det som sparas i registret om en annons."""
    return {"nyckel": a["nyckel"], **{k: a[k] for k in (*FALT, "avtryck") if a.get(k) not in (None, "")}}


def _ordning(a: dict):
    typ = str(a.get("typ") or "")[:1].upper()
    betyg = sum(int(a.get(k) or 0) for k in ("betyg_tydlig", "betyg_snygg", "betyg_passar_oss"))
    return (TYPER.index(typ) if typ and typ in TYPER else len(TYPER), -betyg, a["nyckel"])


def sidbild(fran: Path, omg: str, nr: int) -> str:
    from PIL import Image
    ut = mapp(omg) / "sida" / "bilder" / f"{nr:03}.jpg"
    ut.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(fran) as im:
        im = im.convert("RGB")
        im.thumbnail((1300, 1300))
        im.save(ut, quality=84, optimize=True)
    return ut.name


def bygg(omg: str, av: str = "", rubrik: str = "") -> dict:
    lista, fel, _ = granska(omg)
    if fel:
        raise Fel("Rätta eller gallra först:\n" + "\n".join(f"  {k}: {'; '.join(v)}" for k, v in fel.items()))
    if not lista:
        raise Fel("Inga kandidater att bygga av.")
    with _las:
        forra = las(omg) if regfil(omg).exists() else {}
        if not (av or forra.get("av")):
            raise Fel("Ange vem som letat: --av Claude eller --av Codex.")
        kvar = {a["nyckel"]: a for a in forra.get("annonser", [])}
        # Numren Jonas sett ändras aldrig; nya annonser läggs sist.
        nasta = max((a.get("nr") or 0 for a in kvar.values()), default=0) + 1
        poster = []
        for a in sorted(lista, key=_ordning):
            g = kvar.pop(a["nyckel"], {})
            nr = g.get("nr")
            if not nr:
                nr, nasta = nasta, nasta + 1
            poster.append({"nr": nr, "fil": sidbild(a["_bild"], omg, nr), **post(a),
                           "status": g["status"] if g.get("status") in VAL else "",
                           **{k: g[k] for k in ("valt", "byggd") if k in g}})
        gallrade = _gallrade(omg)
        for a in kandidater(omg):
            if a["nyckel"] not in gallrade or kvar.get(a["nyckel"], {}).get("status") in ("ja", "nej"):
                continue                                  # Jonas val går före en gallring (posten behålls nedan)
            kvar.pop(a["nyckel"], None)
            try:
                a["avtryck"] = avtryck(a["_bild"])
            except OSError:
                pass
            poster.append({**post(a), "status": "utgallrad", "skal": gallrade[a["nyckel"]]})
        poster += kvar.values()                           # kandidatfilen är borta: posten finns kvar ändå
        poster.sort(key=lambda p: (p.get("nr") or 10**6, p["nyckel"]))
        reg = {"schema": SCHEMA, "omgang": omg, "datum": forra.get("datum") or dt.date.today().isoformat(),
               "av": av or forra["av"], "rubrik": rubrik or forra.get("rubrik") or "", "annonser": poster}
        reg["rubrik"] = reg["rubrik"] or f"{len(visade(reg))} annonser att välja bland"
        spara(reg)
    sida(omg)
    return reg


# ---------- sidan ----------
def _e(s) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


def _kort(a: dict, matt: tuple[int, int] | None) -> str:
    u = str(a.get("kalla") or "")
    kalla = f' <a href="{_e(u)}" target="_blank" rel="noopener">Källa</a>' if u.startswith(("http://", "https://")) else ""
    om = ", ".join(_e(x) for x in (a.get("vad_de_gor"), a.get("land"), a.get("ar")) if x)
    text, sv = a.get("text_i_annonsen"), a.get("text_pa_svenska")
    namn = " ".join(re.sub(r"[,;:]", " ", str(a["foretag"])).split())   # går att läsa tillbaka ur det kopierade valet
    return (
        f'<article data-n="{a["nr"]}" data-f="{_e(namn)}" data-s="{_e(a.get("status"))}">'
        f'<figure><img src="bilder/{_e(a["fil"])}"' + (f' width="{matt[0]}" height="{matt[1]}"' if matt else "")
        + f' loading="lazy" alt="Annons från {_e(a["foretag"])}: {_e(text)}"></figure>'
        f'<div><h2>{a["nr"]}. {_e(a["foretag"])}</h2><p class="d">{om}.{kalla}</p>'
        + (f"<p><b>På svenska:</b> {_e(sv)}</p>" if sv and _ren(sv) != _ren(text) else "")
        + (f"<p>{_e(a['varfor'])}</p>" if a.get("varfor") else "")
        + f'<div class="v"><p class="l">Vår version</p><p class="r">{_e(a.get("rubrik"))}</p>'
        + (f"<p>{_e(a['underrad'])}</p>" if a.get("underrad") else "")
        + f'<p class="b">Bild: {_e(a.get("bild"))}</p></div>'
        '<div class="k"><button data-v="ja" aria-pressed="false">Ja</button>'
        '<button data-v="nej" aria-pressed="false">Nej</button></div></div></article>')


def rendera(reg: dict, server: bool = False) -> str:
    from PIL import Image
    kort = []
    for a in visade(reg):
        fil, matt = mapp(reg["omgang"]) / "sida" / "bilder" / a["fil"], None
        if fil.is_file():
            with Image.open(fil) as im:
                matt = im.size
        kort.append(_kort(a, matt))
    mall = (BANK / "mall.html").read_text(encoding="utf-8")
    hur = "Valet sparas direkt." if server else "Tryck sedan på Kopiera mitt val och klistra in det i chatten."
    for k, v in {"<!--RUBRIK-->": _e(reg["rubrik"]), "<!--ANTAL-->": str(len(kort)), "<!--HUR-->": hur,
                 "<!--OMGANG-->": reg["omgang"], "/*SERVER*/false": "true" if server else "false",
                 "<!--KORT-->": "\n".join(kort)}.items():   # korten sist, så att annonstext aldrig tolkas som markör
        mall = mall.replace(k, v)
    return mall


def sida(omg: str) -> Path:
    ut = mapp(omg) / "sida" / "index.html"
    ut.parent.mkdir(parents=True, exist_ok=True)
    ut.write_text(rendera(las(omg)), encoding="utf-8", newline="\n")
    return ut


# ---------- Jonas val ----------
def tolka(text: str) -> tuple[str, dict[int, str]]:
    """Texten från knappen Kopiera mitt val → (omgång, {nr: val})."""
    m = re.search(r"^\s*Annonsval\s+(\S+)", text, re.M)
    val: dict[int, str] = {}
    for rad in re.finditer(r"^\s*(Ja|Nej)\s*:(.*)$", text, re.M | re.I):
        for nr in re.findall(r"(?:^|,)\s*(\d+)\b", rad[2]):
            _satt(val, int(nr), rad[1].lower())
    return m[1] if m else "", val


def _satt(val: dict[int, str], nr: int, status: str) -> None:
    if val.setdefault(nr, status) != status:
        raise Fel(f"Nummer {nr} står både som ja och nej.")


def synka_annonsval() -> None:
    """Uppdatera en avgränsad del av smakprofilen utifrån aktuella, faktiska val."""
    start = "<!-- ANNONSVAL START -->"
    slut = "<!-- ANNONSVAL SLUT -->"
    text = SMAK.read_text(encoding="utf-8") if SMAK.exists() else "# Jonas smak\n"
    if (start in text) != (slut in text) or text.count(start) > 1 or text.count(slut) > 1:
        raise Fel("Smakprofilens markörer är felaktiga; rätta dem innan synkning.")
    rader = [start, "## Annonsval – automatiskt från registret", "",
             "Det här är faktiska val, inte en automatisk tolkning av varför de gjordes."]
    for reg in omgangar():
        valda = [a for a in visade(reg) if a.get("status") in ("ja", "nej")]
        if not valda:
            continue
        rader += ["", f"### {reg['omgang']}"]
        for a in valda:
            namn = " ".join(str(a.get("foretag") or "Okänt företag").split())
            typ = str(a.get("typ") or "").strip()
            typtext = f" · stil {typ}" if len(typ) == 1 and typ in TYPER else ""
            kalla = str(a.get("kalla") or "")
            lank = f" · {kalla}" if kalla.startswith(("https://", "http://")) else ""
            rader.append(f"- {a['status'].upper()} {a['nr']}: {namn}{typtext}{lank}")
    rader.append(slut)
    block = "\n".join(rader)
    if start in text:
        i, j = text.index(start), text.index(slut) + len(slut)
        if j < i:
            raise Fel("Smakprofilens markörer ligger i fel ordning.")
        text = text[:i] + block + text[j:]
    else:
        text = text.rstrip() + "\n\n" + block + "\n"
    SMAK.parent.mkdir(parents=True, exist_ok=True)
    tmp = SMAK.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    tmp.replace(SMAK)


def _bildfil(omg: str, a: dict) -> Path | None:
    """Letarens original om det är samma bild, annars sidans mindre version."""
    original = mapp(omg) / "kandidater" / a["nyckel"]
    try:
        if original.is_file() and (not a.get("avtryck") or _avstand(avtryck(original), a["avtryck"]) < LIKA_BITAR):
            return original
    except OSError:
        pass
    liten = mapp(omg) / "sida" / "bilder" / str(a.get("fil") or "")
    return liten if liten.is_file() else None


def synka_mappar() -> dict[str, int]:
    """Lägg bilderna i Ja/ och Kasserade/ i materialmappen. Rör bara filer som skriptet självt har lagt dit."""
    antal = {"ja": 0, "nej": 0, "saknas": 0}
    if not MAT.is_dir() or (MAT == Path.home() / "REKLAMMATERIAL" and WORK != ROOT / "work" / "_annonser"):
        return antal                                      # servern, eller ett test med tillfällig work/
    bas = MAT / "06 Inspiration" / "Annonser"
    listor = {s: [] for s in MAPPAR}
    for namn in MAPPAR.values():
        (bas / namn).mkdir(parents=True, exist_ok=True)
    for reg in omgangar():
        for a in visade(reg):
            foretag = " ".join(re.sub(r'[<>:"/\\|?*\x00-\x1f]', " ", str(a["foretag"])).split())[:60].rstrip(". ")
            namn, status = f"{reg['omgang']} {a['nr']:03} {foretag}.jpg", a.get("status")
            finns = {s: bas / m / namn for s, m in MAPPAR.items() if (bas / m / namn).is_file()}
            if status in MAPPAR and status not in finns:
                if finns:
                    finns.popitem()[1].replace(bas / MAPPAR[status] / namn)      # Jonas har ändrat sig
                elif kalla := _bildfil(reg["omgang"], a):
                    shutil.copyfile(kalla, bas / MAPPAR[status] / namn)
                else:
                    antal["saknas"] += 1
            for s, fil in finns.items():
                if s != status:
                    fil.unlink(missing_ok=True)
            if status in MAPPAR:
                antal[status] += 1
                listor[status].append(f"{namn}\n  Deras text: {a.get('text_pa_svenska') or a.get('text_i_annonsen')}\n"
                                      f"  Vår version: {a.get('rubrik')} {a.get('underrad') or ''}\n"
                                      f"  Vår bild: {a.get('bild')}\n  Källa: {a.get('kalla')}\n")
    for s, m in MAPPAR.items():
        (bas / m / "LISTA.txt").write_text("\n".join(listor[s]), encoding="utf-8-sig")
    return antal


def _nummer(text: str) -> list[int]:
    """"1,4-6" → [1, 4, 5, 6]"""
    ut = []
    for del_ in filter(None, re.split(r"[,\s]+", text.strip())):
        if not (m := re.fullmatch(r"(\d+)(?:-(\d+))?", del_)) or int(m[2] or m[1]) < int(m[1]):
            raise Fel(f"Förstår inte numret {del_!r}. Skriv till exempel 1,4-6,9.")
        ut += range(int(m[1]), int(m[2] or m[1]) + 1)
    return ut


def valj(omg: str, val: dict[int, str], resten: str | None = None) -> dict:
    with _las:
        reg = las(omg)
        annonser = {a["nr"]: a for a in visade(reg)}
        if okanda := sorted(set(val) - set(annonser)):
            raise Fel(f"Numren finns inte i {omg}: {okanda}")
        if resten is not None:
            val = {**{n: resten for n, a in annonser.items() if not a.get("status")}, **val}
        for nr, status in val.items():
            if status not in VAL:
                raise Fel(f"Okänt val: {status}")
            a = annonser[nr]
            if status == a.get("status"):
                continue
            a["status"] = status
            a.pop("valt", None)
            if status:
                a["valt"] = dt.date.today().isoformat()
        spara(reg)
        synka_annonsval()
        try:
            synka_mappar()
        except OSError as e:                              # valet är redan sparat; en öppen bild får inte stoppa det
            print(f"Valet är sparat, men bildmapparna uppdaterades inte: {e}. Kör: annonser.py mappar", file=sys.stderr)
    return reg


def byggd(omg: str, nr: int, var: str, paths=None, status=None) -> None:
    with _las:
        reg = las(omg)
        a = next((a for a in visade(reg) if a["nr"] == nr), None)
        if not a:
            raise Fel(f"Nummer {nr} finns inte i {omg}.")
        if status and not paths:
            raise Fel("Slutomdömet behöver en exakt fil (--fil)")
        if paths:
            utfall(omg, nr, paths, status)
        a["byggd"] = var
        spara(reg)


# ---------- lokal sida som sparar direkt ----------
class _Sida(BaseHTTPRequestHandler):
    def _svar(self, kod, kropp, typ="text/html; charset=utf-8"):
        kropp = kropp.encode("utf-8") if isinstance(kropp, str) else kropp
        self.send_response(kod)
        for k, v in (("Content-Type", typ), ("Content-Length", str(len(kropp))), ("Cache-Control", "no-store")):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(kropp)

    def _lokal(self) -> bool:
        # Bara den egna datorn; stoppar webbplatser som pekar sitt namn hit.
        if re.fullmatch(r"(127\.0\.0\.1|localhost)(:\d+)?", self.headers.get("Host", "")):
            return True
        self._svar(403, "Bara lokalt.")
        return False

    def do_GET(self):
        if not self._lokal():
            return
        vag = self.path.split("?")[0]
        try:
            if vag == "/":
                return self._svar(200, _start())
            if m := re.fullmatch(r"/([a-z0-9-]+)/", vag):
                return self._svar(200, rendera(las(m[1]), server=True))
            if m := re.fullmatch(r"/([a-z0-9-]+)/bilder/(\d{3,4}\.jpg)", vag):
                fil = mapp(m[1]) / "sida" / "bilder" / m[2]
                if fil.is_file():
                    return self._svar(200, fil.read_bytes(), "image/jpeg")
        except Fel as e:
            return self._svar(404, _e(e))
        self._svar(404, "Finns inte.")

    def do_POST(self):
        if not self._lokal():
            return
        m = re.fullmatch(r"/([a-z0-9-]+)/val", self.path)
        # JSON-kravet gör att andra webbplatser inte kan skicka hit utan att webbläsaren stoppar dem.
        if not m or self.headers.get("Content-Type") != "application/json":
            return self._svar(400, "Fel anrop.")
        try:
            d = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 10_000)))
            valj(m[1], {int(d["nr"]): str(d["status"])})
        except (Fel, ValueError, KeyError, TypeError) as e:
            return self._svar(400, _e(e))
        self._svar(200, "{}", "application/json")

    def log_message(self, *a):
        pass


def server(port: int = PORT) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", port), _Sida)


def rakna(r: dict) -> dict[str, int]:
    n = {s: sum((a.get("status") or "") == s for a in r["annonser"]) for s in STATUSAR}
    return {**n, "ogjorda": sum(a.get("status") == "ja" and not a.get("byggd") for a in r["annonser"])}


def _start() -> str:
    rader = []
    for r in reversed(omgangar()):
        if visade(r):
            n = rakna(r)
            rader.append(f'<li><a href="/{r["omgang"]}/">{_e(r["rubrik"])}</a> ({r["datum"]}, {_e(r["av"])}): '
                         f'{n["ja"]} ja, {n["nej"]} nej, {n[""]} kvar</li>')
    return ('<!DOCTYPE html><html lang="sv"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            '<title>Annonser att välja bland</title><style>body{font:18px/1.6 Montserrat,Arial,sans-serif;max-width:760px;'
            'margin:48px auto;padding:0 20px;color:#12261d;background:#fff}a{color:#0f3d2b;font-weight:700}</style>'
            f"<h1>Annonser att välja bland</h1><ul>{''.join(rader)}</ul></html>")


# ---------- kommandon ----------
def _kommandon() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    k = p.add_subparsers(dest="k", required=True)

    def lagg(namn, *arg, **val):
        x = k.add_parser(namn)
        for a in arg:
            x.add_argument(a)
        for a, o in val.items():
            x.add_argument(("--" if o.pop("flagga", True) else "") + a, **o)

    lagg("ny", "omg", omrade={"action": "append", "default": []}, mal={"type": int, "default": 15})
    for namn in ("kolla", "ark"):
        lagg(namn, "omg", bokstav={"flagga": False, "nargs": "?", "default": ""})
    lagg("gallra", "omg", "nyckel", "skal")
    lagg("bygg", "omg", av={"default": ""}, rubrik={"default": ""})
    lagg("sida", "omg")
    lagg("visa", port={"type": int, "default": PORT})
    lagg("val", omg={"flagga": False, "nargs": "?", "default": ""}, ja={"default": ""}, nej={"default": ""},
         resten={"choices": ("ja", "nej")})
    lagg("byggd", "omg", nr={"flagga": False, "type": int}, var={"flagga": False}, fil={"action": "append"}, omdome={"choices": ["godkänd", "underkänd", "utkast"]})
    lagg("mappar")
    lagg("status")
    return p


def _kor(a) -> int:
    if a.k == "ny":
        m = ny(a.omg, dict(o.split("=", 1) for o in a.omrade if "=" in o), a.mal)
        print(f"Klar: {m}\nGe {m / 'BRIEF.md'} och varsin bokstav till dem som letar.")
    elif a.k == "kolla":
        lista, fel, obs = granska(a.omg, a.bokstav)
        for n, v in fel.items():
            print(f"FEL  {n}: {'; '.join(v)}")
        for n, v in obs.items():
            print(f"OBS  {n}: {v}")
        print(f"{len(lista)} kandidater, {len(fel)} med fel, {len(obs)} att titta på")
        return 1 if fel else 0
    elif a.k == "ark":
        print("\n".join(str(f) for f in ark(a.omg, a.bokstav)) or "Inga kandidater.")
    elif a.k == "gallra":
        gallra(a.omg, a.nyckel, a.skal)
        print(f"Gallrad: {a.nyckel}")
    elif a.k == "bygg":
        r = bygg(a.omg, a.av, a.rubrik)
        print(f"{len(visade(r))} annonser i {regfil(a.omg)}\nSida: {mapp(a.omg) / 'sida' / 'index.html'}")
    elif a.k == "sida":
        print(sida(a.omg))
    elif a.k == "visa":
        s = server(a.port)
        print(f"http://127.0.0.1:{a.port}/ (Ctrl+C avslutar)", flush=True)
        s.serve_forever()
    elif a.k == "val":
        omg, v = a.omg, {}
        if a.ja or a.nej or a.resten:
            for status, text in (("ja", a.ja), ("nej", a.nej)):
                for n in _nummer(text):
                    _satt(v, n, status)
        else:
            fran, v = tolka(sys.stdin.read())
            if omg and fran and fran != omg:
                raise Fel(f"Valet gäller {fran}, inte {omg}.")
            omg = omg or fran
            if not v:
                raise Fel("Hittade inga nummer efter Ja: eller Nej:.")
        n = rakna(valj(omg, v, a.resten))
        sida(omg)
        print(f"{omg}: {n['ja']} ja, {n['nej']} nej, {n['']} inte valda")
    elif a.k == "mappar":
        n = synka_mappar()
        print(f"{MAT / '06 Inspiration' / 'Annonser'}: {n['ja']} ja, {n['nej']} kasserade, {n['saknas']} utan bild")
    elif a.k == "byggd":
        byggd(a.omg, a.nr, a.var, a.fil, a.omdome)
        print(f"{a.omg} {a.nr}: byggd i {a.var}")
    else:
        for r in omgangar():
            n = rakna(r)
            print(f"{r['omgang']} ({r['datum']}, {r['av']}): {n['ja']} ja varav {n['ogjorda']} inte byggda, {n['nej']} nej, "
                  f"{n['']} inte valda, {n['utgallrad']} utgallrade, {n['sedd']} bara sedda")
    return 0


def main(argv=None) -> int:
    for s in (sys.stdout, sys.stderr, sys.stdin):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    try:
        return _kor(_kommandon().parse_args(argv))
    except Fel as e:
        print(f"Fel: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
