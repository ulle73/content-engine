"""REKLAMMATERIAL/08 Färdigt – allt färdigt på ett ställe (Jonas 2026-12-16).

  08 Färdigt/
    00 Allt färdigt/                 ALLA färdiga bilder och filmer direkt i en enda mapp, för bildspel och snabb bläddring
    2026-12-16 gk-sex-annonser/      genväg till work/gk-sex-annonser/resultat (datum = senaste färdiga fil)
    Utan text och logga/
      2026-12-16 gk-sex-annonser/    genväg till work/gk-sex-annonser/resultat/utan-text – bilder att återanvända

Filerna ligger kvar i work/, mappen är bara genvägar. I "00 Allt färdigt" är varje fil en hård länk (tar ingen extra plats) med
namnet "<filens datum> <projekt> – <fil>". Finns samma bild som jpg, png och webp visas en av dem, och en films
omslagsbild visas bara som film. Filmversioner som Jonas underkänt (/versioner/) är inte med, godkända är alltid med. Tas originalet bort försvinner den också här; egna filer i mapparna rörs inte. Mappen uppdateras av sig själv när en film sparas (scripts/versioner.py),
en stillbild renderas (scripts/rendera_bild.py) och materialet indexeras (scripts/material.py index).

  python scripts/fardigt.py              # uppdatera genvägarna
  python scripts/fardigt.py lagg <fil> [<fil> ...] [--projekt <namn>]   # godkänd fil som inte ligger i resultat/: lägg den där
  python scripts/fardigt.py kontroll     # färdiga bilder (från 2026-12-16) som saknar en version utan text och logga

Bara bilder sparas rena, inte filmer (Jonas 2026-12-16). Den rena versionen heter likadant som originalet och ligger i resultat/utan-text/. Finns det inget att återanvända (bilden
är bara text): skriv varför i resultat/utan-text/UNDANTAG.txt, en rad per fil: "<filnamn>: <varför>".
Vad bilderna föreställer står i resultat/utan-text/MOTIV.txt, en rad per bild: "<filnamn utan format>: <motiv>". Motiven
visas i work/_material/MATERIAL.md, så att rätt bild hittas när någon vill återanvända den.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import stat
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine import versionsarkiv as va  # noqa: E402

MAT = Path(os.environ.get("GK_MATERIAL") or Path.home() / "REKLAMMATERIAL")
MAPP = "08 Färdigt"
RENA = "Utan text och logga"
REN = "utan-text"
ALLT = "00 Allt färdigt"
FRAN = dt.date(2026, 12, 16)            # kravet på ren version gäller filer från och med nu
BILD = {".jpg", ".jpeg", ".png", ".webp"}
MEDIA = BILD | {".gif", ".mp4", ".mov", ".webm"}
# arbetsfiler i resultat/ som inte är något färdigt
ARBETSFIL = ("_", ".", "kontroll", "jamforelse", "oversikt", "kontakt", "platta", "utkast")


def ren_vag(fil: Path) -> Path:
    """resultat/a.jpg → resultat/utan-text/a.jpg (undermappar i resultat/ behålls)."""
    fil = Path(fil)
    for p in fil.parents:
        if p.name == "resultat":
            return p / REN / fil.relative_to(p)
    return fil.parent / REN / fil.name


def fardiga(res: Path) -> list[Path]:
    ut = []
    for f in res.rglob("*"):
        rel = f.relative_to(res)
        if f.suffix.lower() in MEDIA and f.is_file() and rel.parts[0] != REN \
                and not any(d.lower().startswith(ARBETSFIL) for d in rel.parts) and "ljudprovning" not in rel.parts:
            ut.append(f)
    return sorted(ut)


def projekt() -> list[tuple[str, Path]]:
    if not va.WORK.is_dir():
        return []
    return [(d.name, d / "resultat") for d in sorted(va.WORK.iterdir())
            if not d.name.startswith(("_", ".")) and (d / "resultat").is_dir()]


# ---------- genvägar ----------
def _genvag(lank: Path, mal: Path) -> None:
    if os.name == "nt":
        import _winapi
        _winapi.CreateJunction(str(mal), str(lank))
    else:
        lank.symlink_to(mal, target_is_directory=True)


def _ar_genvag(p: Path) -> bool:
    return p.is_symlink() or (hasattr(os.path, "isjunction") and os.path.isjunction(p))


def _mal(p: Path) -> Path:
    return Path(str(os.readlink(p)).removeprefix("\\\\?\\"))


def _ta_bort_genvag(p: Path) -> None:
    """Tar bara bort själva genvägen. os.rmdir/unlink följer aldrig länken, och en riktig mapp rörs inte."""
    if not _ar_genvag(p):
        return
    p.unlink() if p.is_symlink() else os.rmdir(p)


def _synka_mapp(mapp: Path, onskade: dict[str, Path]) -> int:
    mapp.mkdir(parents=True, exist_ok=True)
    andrade, work = 0, va.WORK.resolve()
    for p in list(mapp.iterdir()):
        if not _ar_genvag(p):
            continue
        mal = _mal(p)
        if onskade.get(p.name) == mal:
            onskade = {k: v for k, v in onskade.items() if k != p.name}
        elif not mal.exists() or work in mal.parents:   # inaktuell, eller projektet har fått ett nyare datum
            try:
                _ta_bort_genvag(p)
                andrade += 1
            except OSError as e:
                print(f"  kunde inte uppdatera {p.name} (öppen i ett fönster?): {e}", file=sys.stderr)
    for namn, mal in onskade.items():
        if not (mapp / namn).exists():
            _genvag(mapp / namn, mal)
            andrade += 1
    return andrade


# ---------- alla filer i en enda mapp ----------
def _platt_namn(proj: str, f: Path, delar: tuple[str, ...]) -> str:
    dag = dt.date.fromtimestamp(f.stat().st_mtime).isoformat()
    return f"{dag} {proj} – {' – '.join(delar)}"


def _omdomen(proj: str) -> tuple[dict[str, str], dict[str, tuple[Path, str]]]:
    """Jonas omdömen ur versionsarkivet: ({sha256: status}, {sha256: (fil, version)} för godkända). Senaste versionen gäller."""
    status, filer = {}, {}
    for v in va.versioner(proj):
        for x in v.get("filer", []):
            g = v["granskning"]
            decision = va.beslut(g)
            if not decision and not va.nollstalld(g) and x["sha256"] in status:
                continue
            status[x["sha256"]] = decision or "utkast"
            filer[x["sha256"]] = (Path(v["mapp"]) / x["namn"], v["namn"])
    return status, {sha: f for sha, f in filer.items() if status[sha] == "godkänd" and f[0].is_file() and va.sha256(f[0]) == sha}


def platta() -> dict[str, Path]:
    """Allt färdigt, bilder och filmer, som {namn i den platta mappen: original}. Underkänt är inte med; godkända
    versioner är alltid med, även när de inte ligger i resultat/."""
    ut = {}
    ordning = [".jpg", ".jpeg", ".png", ".webp"]
    res_mapp = dict(projekt())
    for d in sorted(va.WORK.iterdir()) if va.WORK.is_dir() else []:
        if not d.is_dir() or d.name.startswith(("_", ".")):
            continue
        proj, res = d.name, res_mapp.get(d.name)
        status, godkanda = _omdomen(proj)
        bedomda = {sha for sha, st in status.items() if st != "utkast"}
        storlekar = {x["bytes"] for v in va.versioner(proj) for x in v.get("filer", []) if x["sha256"] in bedomda}
        bilder: dict[Path, Path] = {}
        for f in fardiga(res) if res else []:
            delar = f.relative_to(res).parts
            if any(x.lower().startswith("arkiv") for x in delar[:-1]):      # ersatta filer
                continue
            format_ = f.suffix.lower()
            if format_ in BILD:
                nu = bilder.get(f.with_suffix(""))
                if not f.with_suffix(".mp4").exists() and \
                        (nu is None or ordning.index(format_) < ordning.index(nu.suffix.lower())):
                    bilder[f.with_suffix("")] = f
                continue
            if f.stat().st_size in storlekar:
                sha = va.sha256(f)
                godkanda.pop(sha, None)
                if status.get(sha) == "underkänd":
                    continue
            ut[_platt_namn(proj, f, delar)] = f
        ut |= {_platt_namn(proj, f, f.relative_to(res).parts): f for f in bilder.values()}
        ut |= {_platt_namn(proj, f, (v, f.name)): f for f, v in godkanda.values()}
    return ut


def _samma(a: Path, b: Path) -> bool:
    if os.path.samefile(a, b):
        return True
    x, y = a.stat(), b.stat()
    return x.st_size == y.st_size and abs(x.st_mtime - y.st_mtime) < 2


def _synka_platt(mapp: Path, onskade: dict[str, Path], egna: set[str]) -> tuple[int, set[str]]:
    """Speglar filerna till mappen. Bara filer vi själva lagt dit (egna) tas bort eller byts ut."""
    mapp.mkdir(parents=True, exist_ok=True)
    andrade, kvar = 0, set()
    for namn in sorted(egna | set(onskade)):
        lank, mal = mapp / namn, onskade.get(namn)
        try:
            if lank.exists():
                if mal and _samma(lank, mal):
                    kvar.add(namn)
                    continue
                if namn not in egna:            # Jonas egen fil
                    continue
                kvar.add(namn)                  # vår tills den faktiskt är borta
                lank.unlink()
                kvar.discard(namn)
                andrade += 1
            if mal:
                try:
                    if not mal.stat().st_mode & stat.S_IWRITE:     # låst version: kopia, så att originalet förblir låst
                        raise PermissionError
                    os.link(mal, lank)
                except OSError:                         # även annan disk
                    shutil.copyfile(mal, lank)
                    os.utime(lank, (mal.stat().st_atime, mal.stat().st_mtime))
                kvar.add(namn)
                andrade += 1
        except OSError as e:
            print(f"  kunde inte uppdatera {namn} (öppen i ett fönster?): {e}", file=sys.stderr)
    return andrade, kvar


def synka_platta() -> tuple[int, int, int]:
    """Uppdaterar 00 Allt färdigt: (ändringar, antal bilder, antal filmer)."""
    lista = va.WORK / "_material" / "fardigt-platt.json"      # vilka filer som är våra
    egna = json.loads(lista.read_text(encoding="utf-8")) if lista.exists() else {}
    onskade = platta()
    n, kvar = _synka_platt(MAT / MAPP / ALLT, onskade, set(egna.get(ALLT, [])))
    ny = {ALLT: sorted(kvar)}
    for namn in set(egna) - {ALLT}:                           # mappar som inte används längre
        m, kvar = _synka_platt(MAT / MAPP / namn, {}, set(egna[namn]))
        n += m
        if kvar:
            ny[namn] = sorted(kvar)
        elif not any((MAT / MAPP / namn).iterdir()):
            try:
                (MAT / MAPP / namn).rmdir()
            except OSError as e:
                print(f"  kunde inte ta bort tomma mappen {namn}: {e}", file=sys.stderr)
    if ny != egna:
        lista.parent.mkdir(parents=True, exist_ok=True)
        lista.write_text(json.dumps(ny, ensure_ascii=False, indent=1), encoding="utf-8")
    bilder = sum(f.suffix.lower() in BILD for f in onskade.values())
    return n, bilder, len(onskade) - bilder


# ---------- lägga till ----------
def lagg(filer: list[Path], proj: str | None = None) -> list[Path]:
    """Kopierar godkända filer i work/<projekt>/ till resultat/, så att de syns i 08 Färdigt. Filer utanför work/ kräver proj."""
    ut, work = [], va.WORK.resolve()
    for f in (Path(x).resolve() for x in filer):
        delar = f.relative_to(work).parts if work in f.parents else ()
        p = proj or (delar[0] if len(delar) > 1 and not delar[0].startswith(("_", ".")) else None)
        if not p or f.suffix.lower() not in MEDIA or "resultat" in delar:
            continue
        mal = work / p / "resultat" / f.name
        mal.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, mal)
        ut.append(mal)
    return ut


def synka(tyst: bool = False) -> int:
    """Uppdaterar 08 Färdigt. Gör ingenting om materialmappen inte finns (t.ex. på servern). Returnerar antal ändringar."""
    if not MAT.is_dir():
        return 0
    riktig_work = Path(os.environ.get("GK_WORK_DIR", va.REPO / "work"))
    if MAT == Path.home() / "REKLAMMATERIAL" and va.WORK != riktig_work:      # tester med tillfällig work/ rör aldrig Jonas mapp
        return 0
    alla, rena = {}, {}
    for namn, res in projekt():
        res = res.resolve()
        filer = fardiga(res)
        if not filer:
            continue
        dag = dt.date.fromtimestamp(max(f.stat().st_mtime for f in filer)).isoformat()
        alla[f"{dag} {namn}"] = res
        if any(f.suffix.lower() in MEDIA and not f.name.startswith(".") for f in (res / REN).rglob("*")):
            rena[f"{dag} {namn}"] = res / REN
    n = _synka_mapp(MAT / MAPP, alla) + _synka_mapp(MAT / MAPP / RENA, rena)
    m, bilder, filmer = synka_platta()
    n += m
    if not tyst:
        print(f"{MAT / MAPP}: {len(alla)} projekt, {len(rena)} med versioner utan text och logga, "
              f"{bilder} bilder och {filmer} filmer i {ALLT} ({n} ändringar)")
    return n


# ---------- motiv ----------
def bildnamn(rel: str) -> str:
    """a-9x16.jpg och a-4x5.jpg är samma motiv: a."""
    return re.sub(r"[-_](9x16|4x5|1x1|16x9)$", "", str(Path(rel).with_suffix("")).replace("\\", "/"))


def las_motiv(ren: Path) -> dict[str, str]:
    f = ren / "MOTIV.txt"
    rader = f.read_text(encoding="utf-8").splitlines() if f.exists() else []
    return {k.strip(): v.strip() for k, _, v in (r.partition(":") for r in rader) if v.strip()}


# ---------- kontroll ----------
def saknar_ren(namn: str | None = None, fran: dt.date = FRAN) -> list[tuple[str, str]]:
    """Färdiga bilder som saknar version utan text och logga: [(projekt, fil relativt resultat/)]."""
    ut = []
    for proj, res in projekt():
        if namn and proj != namn:
            continue
        undantag = res / REN / "UNDANTAG.txt"
        text = undantag.read_text(encoding="utf-8") if undantag.exists() else ""
        for f in fardiga(res):
            if f.suffix.lower() not in BILD or f.with_suffix(".mp4").exists():   # filmer och deras omslagsbilder
                continue
            if dt.date.fromtimestamp(f.stat().st_mtime) < fran:
                continue
            ren = ren_vag(f)
            if not any(ren.parent.glob(ren.stem + ".*")) and f.name not in text:
                ut.append((proj, f.relative_to(res).as_posix()))
    return ut


def saknar_motiv() -> list[tuple[str, str]]:
    """Rena bilder utan beskrivning i MOTIV.txt: [(projekt, bildnamn)]."""
    ut = []
    for proj, res in projekt():
        ren = res / REN
        motiv = las_motiv(ren)
        namn = {bildnamn(f.relative_to(ren).as_posix()) for f in ren.rglob("*") if f.suffix.lower() in BILD}
        ut += [(proj, n) for n in sorted(namn - set(motiv))]
    return ut


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["kontroll"]:
        saknas = saknar_ren(argv[1] if len(argv) > 1 else None)
        for proj, f in saknas:
            print(f"SAKNAR VERSION UTAN TEXT: work/{proj}/resultat/{f}")
        print(f"{len(saknas)} bild(er) saknar ren version." if saknas else "Alla färdiga bilder har en ren version.")
        utan = saknar_motiv()
        for proj, n in utan:
            print(f"SAKNAR MOTIV: skriv raden \"{n}: <vad bilden visar>\" i work/{proj}/resultat/{REN}/MOTIV.txt")
        return 1 if saknas or utan else 0
    if argv[:1] == ["lagg"] and len(argv) > 1:
        proj = None
        if "--projekt" in argv:
            i = argv.index("--projekt")
            proj = argv[i + 1]
            argv = argv[:i] + argv[i + 2:]
        for f in lagg([Path(x) for x in argv[1:]], proj):
            print(f"färdig: {f}")
        argv = []
    if argv:
        print(__doc__)
        return 2
    synka()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
