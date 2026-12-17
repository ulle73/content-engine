#!/usr/bin/env python3
"""AI-bilder från Higgsfield med recept: varje bild får en .json bredvid sig med prompt, modell, referensbilder,
inställningar, jobb-id, pris och datum, och en rad i den samlade loggen work/_higgsfield/bilder.jsonl (2026-12-14).

  python scripts/higgsfield_bild.py pris work/<projekt> --modell seedream --prompt "..." [--prompt-fil p.txt]
         --ref in/bild.jpg [--ref ...] [--format 2:3] [--upplosning 2k] [--antal 2] [--namn sko]
      # GRATIS: laddar upp referenserna, frågar Higgsfield om priset, sparar beställningen work/<projekt>/ai/<id>.json
  python scripts/higgsfield_bild.py generera work/<projekt> <id> --godkant-av Jonas
      # BETALT: nytt prisestimat först (stoppar om dyrare än det godkända eller över taket), ETT submit-anrop per bild,
      # aldrig automatiskt nytt försök. Sparar <id>-1.png + <id>-1.json (receptet) och en rad i bilder.jsonl.
  python scripts/higgsfield_bild.py hamta work/<projekt> <id>      # vänta/ladda ner redan startade jobb (gratis)
  python scripts/higgsfield_bild.py visa <bild.png>                # visa receptet för en bild
  python scripts/higgsfield_bild.py igen <bild.png> [--prompt ...] [--format ...] [--antal N] [--namn ...]
      # GRATIS: ny prissatt beställning med samma recept (ändra det du anger), generera sedan som vanligt
  python scripts/higgsfield_bild.py lista work/<projekt>

Modeller: seedream = bytedance/seedream/v5.0/pro/edit (bäst fotorealism 2026-12-14, kräver referensbild),
soul2 = higgsfield-ai/soul/v2/image-to-image (en referensbild). Andra slugs går att ange direkt.
Kostnadstak per beställning: HIGGSFIELD_BILD_MAX_USD (standard 1 USD). Nyckel: HIGGSFIELD_API_KEY_GK (.env).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
import time
import uuid
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import higgsfield_klipp as hk  # noqa: E402  (delar uppladdning, prisläsning och säkra anrop)

ROOT = hk.ROOT
LOGG = ROOT / "work" / "_higgsfield" / "bilder.jsonl"
ALIAS = {"seedream": "bytedance/seedream/v5.0/pro/edit", "soul2": "higgsfield-ai/soul/v2/image-to-image"}


def tak() -> Decimal:
    return Decimal(os.environ.get("HIGGSFIELD_BILD_MAX_USD", "1"))


def nu() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def hitta(ref: str, projekt: Path) -> Path:
    """Referensbild: absolut, relativ till projektet, till repot eller till nuvarande mapp."""
    for kand in (Path(ref), projekt / ref, ROOT / ref):
        if kand.exists():
            return kand.resolve()
    return Path(ref)


def relativ(p: Path) -> str:
    try:
        return str(p.resolve().relative_to(ROOT)).replace("\\", "/")
    except ValueError:
        return str(p)


def bygg_body(modell: str, prompt: str, ref_urls: list[str], fmt: str | None, upplosning: str | None) -> dict:
    body: dict = {"prompt": prompt}
    if modell == ALIAS["seedream"]:
        if not ref_urls:
            sys.exit("Seedream edit kräver minst en referensbild (--ref).")
        body |= {"image_urls": ref_urls, "aspect_ratio": fmt or "2:3", "resolution": (upplosning or "2k").lower()}
    elif modell == ALIAS["soul2"]:
        if len(ref_urls) != 1:
            sys.exit("Soul 2 tar exakt en referensbild (--ref).")
        body["image_url"] = ref_urls[0]
        if fmt:
            body["aspect_ratio"] = fmt
    else:
        if ref_urls:
            body["image_urls"] = ref_urls
        if fmt:
            body["aspect_ratio"] = fmt
        if upplosning:
            body["resolution"] = upplosning
    return body


def bild_url(st: dict) -> str | None:
    """Higgsfields status-svar: images[].url (ibland under payload)."""
    for kalla in (st, st.get("payload") if isinstance(st.get("payload"), dict) else {}):
        imgs = kalla.get("images") or []
        if imgs and isinstance(imgs[0], dict) and isinstance(imgs[0].get("url"), str):
            return imgs[0]["url"]
        img = kalla.get("image")
        if isinstance(img, dict) and isinstance(img.get("url"), str):
            return img["url"]
    return None


def recept_for_bild(data: dict, nr: int, fil: Path) -> dict:
    """Det som sparas bredvid bilden: allt som behövs för att förstå och göra om den."""
    return {"bild": fil.name, "sha256": sha(fil), "projekt": data["projekt"], "bestallning": data["id"], "nr": nr,
            "modell": data["modell"], "prompt": data["prompt"], "referenser": data["referenser"],
            "installningar": {k: v for k, v in data["body"].items() if k not in ("prompt", "image_urls", "image_url")},
            "request_id": data["jobb"][str(nr)]["request_id"], "usd": data["usd_per_bild"],
            "godkant_av": data.get("godkant_av"), "skapad": nu(), "verktyg": "scripts/higgsfield_bild.py"}


def logga(recept: dict, fil: Path) -> None:
    LOGG.parent.mkdir(parents=True, exist_ok=True)
    rad = {"bild": relativ(fil), "modell": recept["modell"], "usd": recept["usd"],
           "skapad": recept["skapad"], "request_id": recept["request_id"], "prompt": recept["prompt"]}
    with LOGG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rad, ensure_ascii=False) + "\n")


def prissatt(projekt: Path, modell: str, prompt: str, refs: list[str], fmt, upplosning, antal: int, namn: str | None) -> int:
    d = hk.ai_mapp(projekt)
    modell = ALIAS.get(modell, modell)
    filer = [hitta(r, projekt) for r in refs]
    for f in filer:
        if not f.exists():
            sys.exit(f"Referensbilden finns inte: {f}")
    mp = hk.django_upp()
    urls = [hk.ladda_upp(mp, f) for f in filer]
    body = bygg_body(modell, prompt, urls, fmt, upplosning)
    usd, kalla = hk.estimera(mp, modell, body)
    total = usd * antal
    nr = len([p for p in d.glob("b[0-9]*.json") if not re.search(r"-\d+\.json$", p.name)]) + 1
    slug = namn or re.sub(r"[^a-z0-9]+", "-", prompt.lower())[:24].strip("-") or "bild"
    bid = f"b{nr:02d}-{slug}"
    data = {"id": bid, "typ": "bild", "status": "prissatt", "projekt": relativ(projekt),
            "modell": modell, "prompt": prompt, "body": body, "antal": antal,
            "referenser": [{"fil": relativ(f), "sha256": sha(f)} for f in filer],
            "usd_per_bild": str(usd), "usd_totalt": str(total), "prisunderlag": kalla, "prissatt": nu(), "tak_usd": str(tak())}
    hk.skriv(d / f"{bid}.json", data)
    print(f"{bid}: {modell}, {antal} bild(er) → {total} USD ({hk.kr(total)})")
    if total > tak():
        print(f"  ÖVER taket {tak()} USD – generering stoppas om inte HIGGSFIELD_BILD_MAX_USD höjs.")
    print(f"Efter Jonas ja: python scripts/higgsfield_bild.py generera {data['projekt']} {bid} --godkant-av Jonas")
    return 0


def cmd_pris(a) -> int:
    prompt = Path(a.prompt_fil).read_text(encoding="utf-8").strip() if a.prompt_fil else a.prompt
    if not prompt:
        sys.exit("Ange --prompt eller --prompt-fil.")
    return prissatt(Path(a.projekt).resolve(), a.modell, prompt, a.ref or [], a.format, a.upplosning, a.antal, a.namn)


def hamta(mp, p: Path, data: dict, max_min: float) -> int:
    d = p.parent
    slut = time.time() + max_min * 60
    kvar = True
    while kvar:
        kvar = False
        for nr, jobb in data["jobb"].items():
            if jobb.get("status") in ("klar", "failed", "nsfw", "canceled"):
                continue
            st = mp.higgs("GET", f"/requests/{uuid.UUID(jobb['request_id'])}/status")
            status = st.get("status")
            if status == "completed" and (url := bild_url(st)):
                fil = d / f"{data['id']}-{nr}.png"
                fil.write_bytes(mp.download_output(url))
                recept = recept_for_bild(data, int(nr), fil)
                hk.skriv(fil.with_suffix(".json"), recept)
                logga(recept, fil)
                jobb |= {"status": "klar", "fil": fil.name}
                print(f"klart: {fil}  (recept: {fil.with_suffix('.json').name})")
            elif status in ("failed", "nsfw", "canceled"):
                jobb["status"] = status
                print(f"bild {nr}: {status}. Inget nytt försök görs automatiskt.")
            else:
                kvar = True
        hk.skriv(p, data)
        if kvar:
            if time.time() > slut:
                print(f"Inte klart än. Fortsätt: python scripts/higgsfield_bild.py hamta {data['projekt']} {data['id']}")
                return 2
            time.sleep(5)
    data["status"] = "klar" if all(j.get("status") == "klar" for j in data["jobb"].values()) else "delvis"
    hk.skriv(p, data)
    return 0 if data["status"] == "klar" else 1


def cmd_generera(a) -> int:
    projekt = Path(a.projekt).resolve()
    p, data = hk.las(projekt, a.id)
    if data.get("jobb"):
        sys.exit("Beställningen är redan startad – ingen ny betald start. Använd: hamta")
    mp = hk.django_upp()
    usd, _ = hk.estimera(mp, data["modell"], data["body"])
    total = usd * data["antal"]
    if usd > Decimal(data["usd_per_bild"]):
        sys.exit(f"Priset har stigit till {usd} USD per bild (godkänt {data['usd_per_bild']}). Fråga Jonas igen.")
    if total > tak():
        sys.exit(f"{total} USD är över taket {tak()} USD (HIGGSFIELD_BILD_MAX_USD).")
    data |= {"godkant_av": a.godkant_av, "startad": nu(), "jobb": {}}
    for nr in range(1, data["antal"] + 1):
        res = mp.higgs("POST", "/" + data["modell"], json=data["body"], billable=True)
        data["jobb"][str(nr)] = {"request_id": str(uuid.UUID(str(res.get("request_id") or res.get("id"))))}
        hk.skriv(p, data)  # spara jobb-id direkt, så att inget betalt jobb kan tappas bort
    data["status"] = "startad"
    hk.skriv(p, data)
    return hamta(mp, p, data, a.max_min)


def cmd_hamta(a) -> int:
    p, data = hk.las(Path(a.projekt).resolve(), a.id)
    if not data.get("jobb"):
        sys.exit("Beställningen är inte startad.")
    return hamta(hk.django_upp(), p, data, a.max_min)


def las_recept(bild: str) -> dict:
    p = Path(bild)
    j = p if p.suffix == ".json" else p.with_suffix(".json")
    if not j.exists():
        sys.exit(f"Inget recept för {p} (väntade {j.name}). Bilden skapades utanför higgsfield_bild.py.")
    return json.loads(j.read_text(encoding="utf-8"))


def cmd_visa(a) -> int:
    r = las_recept(a.bild)
    print(f"{r['bild']}  {r['modell']}  {r.get('usd')} USD  {r.get('skapad')}  jobb {r.get('request_id')}")
    print(f"inställningar: {json.dumps(r.get('installningar', {}), ensure_ascii=False)}")
    for ref in r.get("referenser", []):
        print(f"referens: {ref['fil']}")
    print(f"\n{r['prompt']}")
    return 0


def cmd_igen(a) -> int:
    r = las_recept(a.bild)
    inst = r.get("installningar", {})
    refs = [x["fil"] for x in r.get("referenser", [])]
    return prissatt(ROOT / r["projekt"], r["modell"], a.prompt or r["prompt"], refs, a.format or inst.get("aspect_ratio"),
                    a.upplosning or inst.get("resolution"), a.antal, a.namn)


def cmd_lista(a) -> int:
    d = Path(a.projekt).resolve() / "ai"
    for p in sorted(d.glob("b*.json")):
        data = json.loads(p.read_text(encoding="utf-8"))
        if data.get("typ") == "bild":
            print(f"{data['id']}: {data['status']}, {data['antal']} st, {data['usd_totalt']} USD – {data['prompt'][:70]}")
    return 0


def main(argv=None) -> int:
    for ström in (sys.stdout, sys.stderr):
        if hasattr(ström, "reconfigure"):
            ström.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pris")
    p.add_argument("projekt")
    p.add_argument("--modell", default="seedream")
    p.add_argument("--prompt", default="")
    p.add_argument("--prompt-fil")
    p.add_argument("--ref", action="append")
    p.add_argument("--format")
    p.add_argument("--upplosning")
    p.add_argument("--antal", type=int, default=1)
    p.add_argument("--namn")
    g = sub.add_parser("generera")
    g.add_argument("projekt")
    g.add_argument("id")
    g.add_argument("--godkant-av", required=True)
    g.add_argument("--max-min", type=float, default=6)
    h = sub.add_parser("hamta")
    h.add_argument("projekt")
    h.add_argument("id")
    h.add_argument("--max-min", type=float, default=6)
    sub.add_parser("visa").add_argument("bild")
    i = sub.add_parser("igen")
    i.add_argument("bild")
    i.add_argument("--prompt")
    i.add_argument("--format")
    i.add_argument("--upplosning")
    i.add_argument("--antal", type=int, default=1)
    i.add_argument("--namn")
    sub.add_parser("lista").add_argument("projekt")
    a = ap.parse_args(argv)
    return {"pris": cmd_pris, "generera": cmd_generera, "hamta": cmd_hamta, "visa": cmd_visa, "igen": cmd_igen,
            "lista": cmd_lista}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
