"""Versioner för filmer i work/ (se engine/versionsarkiv.py).

  python scripts/versioner.py spara <film> <video.mp4> [<video2.mp4> ...] -m "vad som ändrats" [--av Claude]
  python scripts/versioner.py lista [<film>]
  python scripts/versioner.py kontroll                  # färdiga filmer i resultat/ som saknar version
  python scripts/versioner.py samla                     # arkivera alla sådana (formatvarianter blir en version)
  python scripts/versioner.py importera <film>          # arkivera befintliga resultat/*.mp4 (äldst först)
  python scripts/versioner.py aterstall <film> v03      # byggunderlaget till work/<film>/fran-v03/
  python scripts/versioner.py uppdrag <film> v03        # öppna kommentarer som uppdrag för nästa version
  python scripts/versioner.py backup [<film>] --mapp <drive-mapp-id>   # granskade versioner till Drive
  python scripts/versioner.py granska <film> [v03]      # kör QA på mp4:an + AI-granskningen igen (senaste om ingen anges)

`spara` kör automatiskt QA på den färdiga mp4:an (scripts/qa_video.py → vNN/qa/) och AI-granskningen
(engine/filmgranskare.py → vNN/ai-granskning.json) så att varje version är kontrollerad innan Jonas ser den.
Stäng av med --utan-kontroll, GK_QA_VIDEO=0 eller GK_AI_GRANSKNING=0.

Renderare anropar `spara` sist (make-mall.sh gör det automatiskt). Visaren: Content Engine → /versioner/.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROT))
from engine import versionsarkiv as va  # noqa: E402


def _las_env() -> None:
    """GK_DRIVE_VERSIONER_ID m.m. ur .env (som drive_upload.py)."""
    env = ROT / ".env"
    if env.exists():
        for rad in env.read_text(encoding="utf-8").splitlines():
            if "=" in rad and not rad.lstrip().startswith("#"):
                k, v = rad.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_las_env()


def kontrollera(vmapp: Path) -> None:
    """QA på varje mp4 i versionen och sedan AI-granskningen. Stoppar aldrig sparandet."""
    meta = json.loads((vmapp / "meta.json").read_text(encoding="utf-8"))
    if os.environ.get("GK_QA_VIDEO", "1").strip().lower() not in {"0", "off", "nej"}:
        sys.path.insert(0, str(ROT / "scripts"))
        try:
            import qa_video
        except ImportError as exc:  # numpy/Pillow saknas i den här pythonmiljön
            print(f"qa: hoppades över ({exc})")
        else:
            film_dir = vmapp.parent.parent
            for f in meta["filer"]:
                try:
                    data = qa_video.kor(vmapp / f["namn"], vmapp / "qa" / Path(f["namn"]).stem,
                                        av=qa_video.avstangda(film_dir / "film.json"))
                    print(f"qa {f['namn']}: " + data["md"].splitlines()[2])
                except Exception as exc:  # noqa: BLE001
                    print(f"qa {f['namn']}: misslyckades ({exc})")
    from engine import filmgranskare
    print(filmgranskare.rad(filmgranskare.granska(vmapp)))
    try:  # Jonas omdömen per biblioteksobjekt (rankningen i find.py)
        sys.path.insert(0, str(ROT / "library" / "tools"))
        import omdomen
        omdomen.bygg()
    except Exception as exc:  # noqa: BLE001
        print(f"omdömen: hoppades över ({exc})")


def uppdatera_fardigt() -> None:
    """Genvägarna i REKLAMMATERIAL/08 Färdigt."""
    sys.path.insert(0, str(ROT / "scripts"))
    import fardigt
    try:
        fardigt.synka(tyst=True)
    except OSError as exc:
        print(f"08 Färdigt: kunde inte uppdateras ({exc})")


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("spara"); s.add_argument("film"); s.add_argument("video", nargs="+")
    s.add_argument("-m", "--andring", default=""); s.add_argument("--titel", default=""); s.add_argument("--av", default=os.environ.get("GK_AGENT", ""))
    s.add_argument("--kalla", nargs="*"); s.add_argument("--tvinga", action="store_true")
    s.add_argument("--tyst", action="store_true", help="avsluta med 0 även om arkivet inte kunde skrivas (för renderare)")
    s.add_argument("--utan-kontroll", action="store_true", help="hoppa över QA på mp4:an och AI-granskningen")
    gr = sub.add_parser("granska"); gr.add_argument("film"); gr.add_argument("version", nargs="?")
    li = sub.add_parser("lista"); li.add_argument("film", nargs="?")
    sub.add_parser("kontroll")
    sa = sub.add_parser("samla"); sa.add_argument("--av", default=os.environ.get("GK_AGENT", ""))
    im = sub.add_parser("importera"); im.add_argument("film")
    at = sub.add_parser("aterstall"); at.add_argument("film"); at.add_argument("version")
    up = sub.add_parser("uppdrag"); up.add_argument("film"); up.add_argument("version")
    bk = sub.add_parser("backup"); bk.add_argument("film", nargs="?"); bk.add_argument("--mapp", default=os.environ.get("GK_DRIVE_VERSIONER_ID", ""))
    a = ap.parse_args(argv)

    try:
        if a.cmd == "spara":
            meta = va.spara(a.film, a.video, andring=a.andring, kalla=a.kalla, titel=a.titel, av=a.av, tvinga=a.tvinga)
            print(f"version: {meta['film']} {meta['namn']} sparad" if meta else "version: oförändrad film – ingen ny version")
            if meta and not a.utan_kontroll:
                kontrollera(Path(meta["mapp"]))
            uppdatera_fardigt()
        elif a.cmd == "granska":
            vs = va.versioner(a.film)
            v = va.version(a.film, a.version) if a.version else (vs[-1] if vs else None)
            if not v:
                raise va.ArkivFel("filmen har inga versioner")
            kontrollera(Path(v["mapp"]))
        elif a.cmd == "lista":
            if a.film:
                for v in va.versioner(a.film):
                    g = v["granskning"]
                    print(f"{v['namn']}  {v['datum'][:16]}  {g.get('status'):9}  {len(g.get('kommentarer', []))} komm.  {v['titel']}")
            else:
                for f in va.filmer():
                    print(f"{f['film']:28} {f['antal']:3} versioner  senaste {f['senaste']['namn']}  öppna komm. {f['oppna']}")
        elif a.cmd == "kontroll":
            saknas = va.kontroll()
            for s_ in saknas:
                print(f"saknar version: {s_['film']}/{s_['fil']}  ({s_['datum']})")
            print(f"{len(saknas)} färdiga filmer saknar version" if saknas else "alla färdiga filmer har en version")
            return 1 if saknas else 0
        elif a.cmd == "samla":
            nya = va.samla(av=a.av)
            for m in nya:
                print(f"version: {m['film']} {m['namn']} – {m['titel']}")
            print(f"{len(nya)} nya versioner")
            uppdatera_fardigt()
        elif a.cmd == "importera":
            mapp = va.filmmapp(a.film)
            filer = sorted((mapp / "resultat").rglob("*.mp4"), key=lambda p: p.stat().st_mtime)
            for f in filer:
                meta = va.spara(mapp, [f], andring=f"Importerad från resultat/{f.relative_to(mapp / 'resultat').as_posix()}",
                                titel=f.stem, kalla=[])
                print(f"{f.name}: {meta['namn'] if meta else 'fanns redan'}")
        elif a.cmd == "aterstall":
            print(f"byggunderlaget ligger i {va.aterstall(a.film, a.version)}")
        elif a.cmd == "uppdrag":
            print(va.uppdrag(a.film, a.version))
        elif a.cmd == "backup":
            if not a.mapp:
                print("ange --mapp <drive-mapp-id> eller GK_DRIVE_VERSIONER_ID", file=sys.stderr); return 2
            lista = [f for f in va.filmer() if not a.film or f["film"] == a.film]
            for f in lista:
                for v in va.versioner(f["film"]):
                    g = v["granskning"]
                    if g.get("status") == "utkast" and not g.get("kommentarer"):
                        continue  # ogranskad
                    if g.get("backup"):
                        continue
                    mapp = Path(v["mapp"])
                    filer = [mapp / x["namn"] for x in v["filer"]]
                    # filnamn i Drive: <film>__vNN__film-9x16.mp4
                    import shutil, tempfile
                    for p in filer:
                        # kopian ligger i en tillfällig mapp så att namnet i Drive blir rent och arkivet inte ser den
                        tmpdir = Path(tempfile.mkdtemp(prefix="versioner-"))
                        namn = tmpdir / f"{f['film']}__{v['namn']}__{p.name}"
                        shutil.copyfile(p, namn)
                        r = subprocess.run([sys.executable, str(ROT / "scripts" / "drive_upload.py"), a.mapp, str(namn)])
                        os.chmod(namn, 0o666); shutil.rmtree(tmpdir, ignore_errors=True)
                        if r.returncode:
                            raise va.ArkivFel(f"uppladdningen misslyckades: {p}")
                    gp = mapp / "granskning.json"
                    data = json.loads(gp.read_text(encoding="utf-8")); data["backup"] = va._nu()
                    gp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
                    print(f"backup: {f['film']} {v['namn']}")
    except va.ArkivFel as e:
        print(f"versioner: {e}", file=sys.stderr)
        return 0 if getattr(a, "tyst", False) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
