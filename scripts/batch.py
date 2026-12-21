#!/usr/bin/env python3
"""Många filmer i ett svep – "gör 20 videor" (Jonas 2026-12-10). Skill: skills/batch-video.

Flödet stannar vid storyboarden: inget renderas och inget betalt genereras förrän Jonas valt vilka filmer som ska byggas.

  python scripts/batch.py planera <namn> --antal 20 [--langd 10] [--bestallning "farsdag, presentkort"] [--format 9:16] [--referenser 8]
      # läser REKLAMMATERIAL (scripts/material.py) och väljer N olika utgångspunkter: hämtade referensfilmer ur
      # 06 Inspiration/länkar.txt (Jonas egna länkar överst först) + idéer ur idébanken i olika genrer.
      # Skapar work/_batch/<namn>/batch.json och en mapp per film, work/<namn>-NN/film.json, med ett tomt
      # "storyboard"-block. Referensfilmer med rea-nedbrytning får storyboard-referens.json som utgångsläge.
  python scripts/batch.py status <namn>               # vilka filmer som har storyboard och vilka som saknas
  python scripts/batch.py ark <namn>                  # alla storyboards på ett översiktsark → work/_batch/<namn>/out/oversikt.png
  python scripts/batch.py godkann <namn> 1,4,7 --av Jonas
      # bara efter Jonas ja: godkänner de valda filmernas storyboards (låser upp ./make.sh bild för dem)
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "library" / "tools"))
sys.path.insert(0, str(ROOT / "library" / "ideas"))
import material as mat  # noqa: E402
import storyboard as sb  # noqa: E402

BATCH = ROOT / "work" / "_batch"
RANG = {"granskad": 0, "nedbruten – granskning saknas": 1, "hämtad": 2}


def slug(s: str) -> str:
    s = s.lower().translate(str.maketrans("åäöé", "aaoe"))
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:40] or "batch"


def ladda(namn: str) -> tuple[Path, dict]:
    p = BATCH / slug(namn) / "batch.json"
    if not p.exists():
        sys.exit(f"Ingen batch som heter {namn} ({p}). Kör planera först.")
    return p, json.loads(p.read_text(encoding="utf-8"))


def spara(p: Path, data: dict) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def referenskandidater() -> tuple[list[dict], list[str]]:
    """Hämtade referenser: Jonas egna länkar först, sedan granskade/nedbrutna, sedan resten i filordning."""
    karta = mat.ref_mappar()
    ut, saknas, sedda = [], [], set()
    for i, post in enumerate(mat.las_lankar()):
        d = mat.hitta_ref(post["lank"], karta)
        status = mat.ref_status(d) if d is not None else "ny"
        if status == "ny":
            saknas.append(post["lank"])
            continue
        if d in sedda:
            continue
        sedda.add(d)
        meta = {}
        if (d / "meta.json").exists():
            meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
        varumarke = post["kommentar"].split("–")[0].strip() if "–" in post["kommentar"] else (meta.get("kreatör") or d.name)
        ut.append({"ordning": i, "egen": post.get("egen", False), "mapp": d, "status": status, "lank": post["lank"], "kommentar": post["kommentar"],
                   "varumarke": varumarke, "langd_s": meta.get("längd_s")})
    # Jonas egna länkar först, sedan de som redan är nedbrutna och granskade (färdiga att skriva om), sedan filordning
    ut.sort(key=lambda r: (not r["egen"], RANG.get(r["status"], 9), r["ordning"]))
    # högst en film per varumärke, så att 20 filmer inte blir fem Uber Eats
    unika, marken = [], set()
    for r in ut:
        if r["varumarke"].lower() in marken:
            continue
        marken.add(r["varumarke"].lower())
        unika.append(r)
    return unika, saknas


def planera(namn: str, antal: int, bestallning: str, fmt: str, n_ref: int | None, bolag: str,
            langd: float | None = None, **market) -> int:
    import riktningar as rk  # läser idébanken + Meta-resultat

    bdir = BATCH / slug(namn)
    if (bdir / "batch.json").exists():
        sys.exit(f"Batchen finns redan: {bdir / 'batch.json'} (välj ett annat namn eller använd status/ark).")
    material = mat.index(tyst=True)
    refs, saknas = referenskandidater()
    n_ref = min(len(refs), antal // 2 if n_ref is None else n_ref)
    ideer = rk.suggest(bestallning or "reklamfilm golfkuponger", bolag, n=antal - n_ref, **market)
    filmer = []
    for r in refs[:n_ref]:
        filmer.append({"vag": "referens", "kalla": r["mapp"].relative_to(ROOT).as_posix(), "titel": f"Som {r['varumarke']}",
                       "lank": r["lank"], "kommentar": r["kommentar"], "referensstatus": r["status"]})
    for idea in ideer:
        d = idea["ide"]
        filmer.append({"vag": "idé", "kalla": idea["id"], "titel": idea["name"], "genre": d.get("genre"),
                       "premiss": d.get("premiss"), "material_ide": d.get("material", [])})
    # varva referens och idé så att översiktsarket inte blir två block
    ref_f = [f for f in filmer if f["vag"] == "referens"]
    ide_f = [f for f in filmer if f["vag"] == "idé"]
    varvat = []
    while ref_f or ide_f:
        if ide_f:
            varvat.append(ide_f.pop(0))
        if ref_f:
            varvat.append(ref_f.pop(0))
    for nr, f in enumerate(varvat, 1):
        mapp = ROOT / "work" / f"{slug(namn)}-{nr:02d}"
        f |= {"nr": nr, "mapp": mapp.relative_to(ROOT).as_posix(), "status": "utkast"}
        if mapp.exists():
            print(f"finns redan, rör den inte: {mapp}")
            continue
        mapp.mkdir(parents=True)
        film = {"titel": f["titel"], "batch": slug(namn), "nr": nr, "format": fmt, "bestallning": bestallning,
                "langd_s": langd,
                "kalla": {k: f[k] for k in ("vag", "kalla", "lank", "kommentar", "genre", "premiss") if f.get(k)},
                "storyboard": {"titel": f"{f['titel']} · {langd:g} s · {fmt}" if langd else f"{f['titel']} · {fmt}",
                               "sammanfattning": "", "format": fmt,
                               "regler": [f"exakt {langd:g} s – sista scenen slutar på {langd:g}"] if langd else [],
                               "tekniker": [], "blender": {}, "material": [], "scener": []}}
        if f["vag"] == "referens":
            film["storyboard"]["referens"] = f"{f['kalla']}/rea/VIDEO.md"
            rea = ROOT / f["kalla"] / "rea"
            if (rea / "breakdown.json").exists():
                utkast = sb.board_from_rea(rea)
                (mapp / "storyboard-referens.json").write_text(json.dumps(utkast, ensure_ascii=False, indent=2) + "\n",
                                                               encoding="utf-8")
        else:
            film["storyboard"]["material"] = [
                {"vad": m.lstrip("✓ ").strip(), "status": "finns" if m.startswith("✓") else "saknas", "kalla": ""}
                for m in f.get("material_ide", [])]
        (mapp / "film.json").write_text(json.dumps(film, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    data = {"namn": slug(namn), "skapad": dt.datetime.now().isoformat(timespec="seconds"), "bestallning": bestallning,
            "format": fmt, "langd_s": langd, "antal": len(varvat), "material": material["uppdaterad"], "filmer": varvat,
            "referenser_ej_hamtade": saknas}
    spara(bdir / "batch.json", data)
    print(f"Batch {slug(namn)}: {len(varvat)} filmer ({sum(f['vag'] == 'referens' for f in varvat)} från referensfilmer, "
          f"{sum(f['vag'] == 'idé' for f in varvat)} från idébanken).")
    for f in varvat:
        print(f"  {f['nr']:2d}. [{f['vag']}] {f['titel']}  → {f['mapp']}")
    if len(varvat) < antal:
        print(f"Bara {len(varvat)} av {antal}: idébanken har inte fler genrer kvar. Lägg fler länkar i länkar.txt "
              "eller fler idéer i library/ideas.")
    if saknas:
        print(f"{len(saknas)} länk(ar) i länkar.txt är inte hämtade än: python scripts/material.py referenser --hamta --rea")
    print(f"Nästa steg: skriv storyboard för varje film (skills/batch-video), sedan python scripts/batch.py ark {slug(namn)}")
    return 0


def film_info(f: dict) -> dict:
    mapp = ROOT / f["mapp"]
    film = json.loads((mapp / "film.json").read_text(encoding="utf-8")) if (mapp / "film.json").exists() else {}
    board = film.get("storyboard") or {}
    png = mapp / "out" / "storyboard.png"
    return {"scener": len(board.get("scener") or []), "ark": png if png.exists() else None,
            "godkand": film.get("storyboard_godkand") or board.get("godkand"),
            "sammanfattning": board.get("sammanfattning") or f.get("premiss") or f.get("kommentar") or "",
            "blender": (board.get("blender") or {}).get("bedomning", ""),
            "saknas": [m["vad"] for m in board.get("material") or [] if m.get("status") == "saknas"]}


def status(namn: str) -> int:
    _, data = ladda(namn)
    for f in data["filmer"]:
        i = film_info(f)
        tillstand = ("GODKÄND " + i["godkand"]) if i["godkand"] else ("ark finns" if i["ark"] else
                                                                   f"{i['scener']} scener" if i["scener"] else "ingen storyboard")
        print(f"{f['nr']:2d}. {f['titel'][:40]:40} [{f['vag']}]  {tillstand}")
    return 0


def ark(namn: str) -> int:
    p, data = ladda(namn)
    out = p.parent / "out"
    out.mkdir(parents=True, exist_ok=True)
    kort = []
    for f in data["filmer"]:
        i = film_info(f)
        bild = (f'<img src="{i["ark"].resolve().as_uri()}">' if i["ark"]
                else '<div class="tom">Storyboard saknas</div>')
        saknas = (f'<div class="saknas">Saknas: {html.escape(", ".join(i["saknas"][:4]))}</div>' if i["saknas"] else "")
        kort.append(f"""<div class="kort{' ok' if i['godkand'] else ''}"><div class="nr">{f['nr']}</div>
<div class="titel">{html.escape(f['titel'])}</div>
<div class="vag">{'Referens: ' + html.escape(f.get('lank', '')) if f['vag'] == 'referens' else 'Idé · ' + html.escape(f.get('genre') or '')}</div>
<div class="text">{html.escape(i['sammanfattning'][:260])}</div>
<div class="fakta">{i['scener']} scener · Blender: {html.escape(i['blender'] or '–')}{' · GODKÄND' if i['godkand'] else ''}</div>
{saknas}{bild}</div>""")
    sida = f"""<!doctype html><meta charset="utf-8"><style>
body{{margin:0;padding:44px;background:#f4f1ea;font:16px/1.35 Inter,Segoe UI,Arial,sans-serif;color:#1b2a22}}
h1{{font-size:40px;margin:0 0 6px}} .sub{{opacity:.7;margin-bottom:28px}}
.grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:20px}}
.kort{{background:#fff;border-radius:14px;padding:16px;box-shadow:0 1px 3px #0002;position:relative}}
.kort.ok{{outline:4px solid #1f7a4d}}
.nr{{position:absolute;top:12px;right:14px;font-size:34px;font-weight:800;color:#1f7a4d}}
.titel{{font-size:21px;font-weight:700;margin-right:50px}} .vag{{font-size:12px;opacity:.6;word-break:break-all;margin:4px 0 8px}}
.text{{font-size:14px;margin-bottom:8px}} .fakta{{font-size:13px;font-weight:600;margin-bottom:6px}}
.saknas{{font-size:13px;color:#b3261e;margin-bottom:6px}}
img{{width:100%;border-radius:8px;border:1px solid #0001}} .tom{{height:160px;border:2px dashed #0002;border-radius:8px;
display:flex;align-items:center;justify-content:center;opacity:.5}}
</style><h1>{html.escape(data['namn'])} – {len(data['filmer'])} filmer</h1>
<div class="sub">{html.escape(data.get('bestallning') or '')} · {html.escape(data['format'])}{f" · {data['langd_s']:g} s" if data.get('langd_s') else ''} · Välj vilka som ska byggas
(t.ex. "1, 4, 7"). Inget är renderat än.</div><div class="grid">{''.join(kort)}</div>"""
    page = out / "oversikt.html"
    page.write_text(sida, encoding="utf-8")
    rader = (len(data["filmer"]) + 3) // 4
    png = out / "oversikt.png"
    sb.screenshot(page, png, 300 + rader * 1100)
    print(f"översikt: {png}")
    utan = [f["nr"] for f in data["filmer"] if not film_info(f)["ark"]]
    if utan:
        print(f"Utan storyboard-ark: {', '.join(map(str, utan))} (kör python scripts/storyboard.py <filmens mapp>)")
    return 0


def godkann(namn: str, nummer: str, av: str) -> int:
    p, data = ladda(namn)
    valda = {int(x) for x in re.findall(r"\d+", nummer)}
    fel = 0
    for f in data["filmer"]:
        if f["nr"] not in valda:
            continue
        rc = sb.main([str(ROOT / f["mapp"]), "--godkann", "--av", av])
        if rc == 0:
            f["status"] = "godkänd"
        else:
            fel += 1
    spara(p, data)
    print(f"Godkända: {sorted(f['nr'] for f in data['filmer'] if f['status'] == 'godkänd')}. "
          "Bygg dem bara när Jonas säger till (skills/batch-video punkt 6).")
    return 1 if fel else 0


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("planera")
    p.add_argument("namn")
    p.add_argument("--antal", type=int, default=20)
    p.add_argument("--bestallning", default="")
    p.add_argument("--format", default="9:16", choices=["9:16", "4:5", "1:1", "16:9"])
    p.add_argument("--langd", type=float, help="filmernas längd i sekunder, t.ex. 10")
    p.add_argument("--referenser", type=int, help="hur många som utgår från referensfilmer (standard hälften)")
    p.add_argument("--bolag", default="golfkuponger")
    p.add_argument("--mal", choices=["köp", "försäljning", "uppmärksamhet", "intresse"], default="köp")
    p.add_argument("--malgrupp")
    p.add_argument("--kopvag")
    for namn in ("status", "ark"):
        sub.add_parser(namn).add_argument("namn")
    g = sub.add_parser("godkann")
    g.add_argument("namn")
    g.add_argument("nummer", help='t.ex. "1,4,7"')
    g.add_argument("--av", required=True, help="vem som godkände (Jonas)")
    a = ap.parse_args(argv)
    if a.cmd == "planera":
        return planera(a.namn, a.antal, a.bestallning, a.format, a.referenser, a.bolag, a.langd, goal=a.mal, audience=a.malgrupp, route=a.kopvag)
    if a.cmd == "status":
        return status(a.namn)
    if a.cmd == "ark":
        return ark(a.namn)
    return godkann(a.namn, a.nummer, a.av)


if __name__ == "__main__":
    raise SystemExit(main())
