"""Jonas omdömen per biblioteksobjekt: vilka mallar, ljud, tekniker och effekter som ingått i filmer han godkänt
eller underkänt. Skriver library/.omdomen.json (lokalt, ur work/), som find.py rankar efter.

    python library/tools/omdomen.py [--visa]

Källor:
  • work/FILMER.md – statuskolumnen (✅ godkänd / ❌ underkänd / ⏳ väntar) per filmmapp
  • work/<film>/versioner/vNN/granskning.json – status satt i /versioner/ (senaste beslutet vinner)
  • filmens egna filer (film.json, *.mjs, *.js, *.py, *.html, *.sh, MANUS.md, README.md) – vilka biblioteks-id och
    library/<typ>/<mapp>-sökvägar som används
Körs automatiskt av scripts/versioner.py när en version sparas och av build_catalog.py.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROT))
from engine import versionsarkiv as va  # noqa: E402

WORK = va.WORK
UT = ROT / "library" / ".omdomen.json"
KALLOR = ("film*.json", "*.mjs", "*.js", "*.py", "*.html", "*.sh", "MANUS.md", "README.md", "src/*.js", "src/*.html")
MAX_BYTES = 400_000


def filmstatus() -> dict[str, str]:
    """mapp → godkänd | underkänd | väntar."""
    status: dict[str, str] = {}
    filmer = WORK / "FILMER.md"
    if filmer.is_file():
        for rad in filmer.read_text(encoding="utf-8").splitlines():
            delar = [d.strip() for d in rad.split("|")]
            if len(delar) < 5:
                continue
            m = re.match(r"`([\w.-]+)/`", delar[2])
            if not m:
                continue
            s = delar[4].lower()
            ny = "godkänd" if "✅" in s or "godkän" in s else "underkänd" if "❌" in s or "underkän" in s else "väntar"
            # flera rader per mapp: godkänt vinner över väntar, underkänt bara om inget godkänts
            if status.get(m[1]) != "godkänd":
                status[m[1]] = ny if ny != "väntar" or m[1] not in status else status[m[1]]
    for g in sorted(WORK.glob("*/versioner/v*/granskning.json")):
        try:
            review = json.loads(g.read_text(encoding="utf-8"))
            s = va.beslut(review)
            if va.nollstalld(review):
                status[g.parents[2].name] = "väntar"
        except (OSError, ValueError):
            continue
        if s in {"godkänd", "underkänd"}:
            status[g.parents[2].name] = s
    return status


def anvanda(film: Path, katalog: list[dict]) -> set[str]:
    text = []
    for monster in KALLOR:
        for p in film.glob(monster):
            if p.is_file() and p.stat().st_size <= MAX_BYTES:
                try:
                    text.append(p.read_text(encoding="utf-8", errors="ignore"))
                except OSError:
                    pass
    allt = "\n".join(text)
    hittat = set()
    for item in katalog:
        iid, path = item.get("id", ""), (item.get("path") or "").replace("\\", "/")
        if iid.startswith("tools."):
            continue
        if iid and iid in allt:
            hittat.add(iid)
            continue
        # mallar och kit refereras som mapp (library/templates/golfkuponger-blink), ljud som fil
        if path.startswith("library/") and path.count("/") >= 2:
            mapp = "/".join(path.split("/")[:3])
            if re.search(re.escape(mapp) + r"(?![\w-])", allt):
                hittat.add(iid)
    return hittat


def bygg() -> dict:
    katalog = json.loads((ROT / "library" / "catalog.json").read_text(encoding="utf-8"))
    items = katalog["items"] if isinstance(katalog, dict) else katalog
    status = filmstatus()
    ut: dict[str, dict] = {}
    for film in sorted(p for p in WORK.iterdir() if p.is_dir() and not p.name.startswith(("_", "."))):
        s = status.get(film.name, "väntar")
        versions = sorted(film.glob("versioner/v*/granskning.json"), key=lambda p: int(p.parent.name[1:]) if p.parent.name[1:].isdigit() else -1)
        source = film
        for review in reversed(versions):
            record = json.loads(review.read_text(encoding="utf-8"))
            if va.beslut(record) or va.nollstalld(record):
                source = review.parent / "kalla"
                s = va.beslut(record) or "väntar"
                break
        for iid in anvanda(source, items):
            o = ut.setdefault(iid, {"godkand": [], "underkand": [], "vantar": []})
            o[{"godkänd": "godkand", "underkänd": "underkand"}.get(s, "vantar")].append(film.name)
    UT.write_text(json.dumps(ut, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    return ut


def las() -> dict:
    try:
        return json.loads(UT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def faktor(o: dict | None) -> float:
    """Rankningsfaktor för find.py: godkända filmer lyfter, underkända sänker."""
    if not o:
        return 1.0
    g, u = len(o.get("godkand", [])), len(o.get("underkand", []))
    return max(0.5, min(2.0, 1.0 + 0.25 * g - 0.3 * u))


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not WORK.is_dir():
        print("work/ saknas – inga omdömen att räkna")
        return 0
    ut = bygg()
    print(f"omdömen: {len(ut)} biblioteksobjekt används i filmer → {UT.relative_to(ROT)}")
    if "--visa" in sys.argv:
        for iid, o in sorted(ut.items(), key=lambda kv: -faktor(kv[1])):
            print(f"  {faktor(o):.2f}  {iid}  ✓{len(o['godkand'])} ✗{len(o['underkand'])} ⏳{len(o['vantar'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
