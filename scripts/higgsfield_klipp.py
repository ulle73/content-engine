#!/usr/bin/env python3
"""AI-klipp från Higgsfield direkt till en films mapp – pris först, generering bara efter Jonas ja (2026-12-10).

  python scripts/higgsfield_klipp.py modeller
  python scripts/higgsfield_klipp.py pris work/<film> --modell kling3 --start "<REKLAMMATERIAL>/02 Golfbanor/Bro Hof/3.jpg" \\
         --prompt "slow aerial push-in over the fairway at golden hour" --sek 5 [--slut bild] [--upplosning 720p] [--format 9:16] [--ljud]
      # GRATIS: laddar upp startbilden, frågar Higgsfield om priset och sparar beställningen i work/<film>/ai/<id>.json
  python scripts/higgsfield_klipp.py generera work/<film> <id> --godkant-av Jonas
      # BETALT: bara efter att Jonas sagt ja till priset. Nytt prisestimat först – är det dyrare än det Jonas
      # godkände stoppas allt. Ett enda submit-anrop (aldrig automatiskt nytt försök), väntar och laddar ner
      # work/<film>/ai/<id>.mp4
  python scripts/higgsfield_klipp.py hamta work/<film> <id>     # bara vänta/ladda ner ett redan startat jobb (gratis)
  python scripts/higgsfield_klipp.py lista work/<film>

Använder Golfkupongers nyckel HIGGSFIELD_API_KEY_GK (.env) och motorns säkra Higgsfield-anrop (engine/media_providers).
Kostnadstak per klipp: HIGGSFIELD_MAX_USD (standard 2 USD). Loggor, appskärmar och kvitton genereras aldrig – de läggs
på som riktiga filer i bygget.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import mimetypes
import os
import re
import sys
import time
import uuid
from decimal import ROUND_CEILING, Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "engine.settings")
KR_PER_USD = Decimal("11")  # ungefärlig omräkning för visning; priset som godkänns är alltid USD-beloppet

# Modeller utöver de granskade profilerna i engine/higgsfield_video_profiles.json (fält enligt engine/creative_registry.py).
EXTRA = {
    "kling-video/v2.5-turbo/pro": {"label": "Kling 2.5 Turbo Pro", "contracts": [
        {"mode": "text-to-video", "endpoint": "kling-video/v2.5-turbo/pro/text-to-video", "start_field": "",
         "end_field": "", "durations": [5, 10], "duration_range": [], "resolutions": [], "aspect_ratios": [],
         "audio_parameter": "", "request_fields": ["prompt", "duration"]},
        {"mode": "image-to-video", "endpoint": "kling-video/v2.5-turbo/pro/image-to-video", "start_field": "image_url",
         "end_field": "", "durations": [5, 10], "duration_range": [], "resolutions": [], "aspect_ratios": [],
         "audio_parameter": "", "request_fields": ["prompt", "duration", "image_url"]}]},
    "bytedance/seedance-2.5": {"label": "Seedance 2.5", "contracts": [
        {"mode": "text-to-video", "endpoint": "bytedance/seedance-2.5/text-to-video", "start_field": "", "end_field": "",
         "durations": [], "duration_range": [4, 30], "resolutions": ["480p", "720p", "1080p"],
         "aspect_ratios": ["9:16", "16:9", "1:1", "4:3", "3:4", "21:9"], "audio_parameter": "generate_audio",
         "audio_type": "boolean", "request_fields": ["prompt", "duration", "resolution", "aspect_ratio", "generate_audio"]},
        {"mode": "image-to-video", "endpoint": "bytedance/seedance-2.5/image-to-video", "start_field": "image_url",
         "end_field": "end_image_url", "durations": [], "duration_range": [4, 30], "resolutions": ["480p", "720p", "1080p"],
         "aspect_ratios": [], "audio_parameter": "generate_audio", "audio_type": "boolean",
         "request_fields": ["prompt", "duration", "resolution", "generate_audio", "image_url", "end_image_url"]}]},
}
ALIAS = {"kling25": "kling-video/v2.5-turbo/pro", "kling3": "kling-video/v3.0/std", "kling3-pro": "kling-video/v3.0/pro",
         "kling3-4k": "kling-video/v3.0/4k", "kling26": "kling-video/v2.6/pro", "seedance": "bytedance/seedance-2.5",
         "wan3": "alibaba/wan-3.0", "wan3-prime": "alibaba/wan-3.0-prime", "ltx": "lightricks/ltx-2.5/pro",
         "ltx-fast": "lightricks/ltx-2.5/fast", "minimax": "minimax/h3"}


def modeller() -> dict:
    data = json.loads((ROOT / "engine" / "higgsfield_video_profiles.json").read_text(encoding="utf-8"))
    out = {m["id"]: {"label": m.get("label", m["id"]), "contracts": m["contracts"]} for m in data["models"]}
    out.update(EXTRA)
    return out


def kontrakt(modell: str, med_start: bool) -> tuple[str, dict]:
    alla = modeller()
    mid = ALIAS.get(modell, modell)
    if mid not in alla:
        sys.exit(f"Okänd modell {modell}. Kör: python scripts/higgsfield_klipp.py modeller")
    mode = "image-to-video" if med_start else "text-to-video"
    k = next((c for c in alla[mid]["contracts"] if c["mode"] == mode), None)
    if not k:
        sys.exit(f"{mid} saknar {mode}.")
    return mid, k


def bygg_body(k: dict, prompt: str, sek: int, upplosning: str | None, fmt: str, ljud: bool) -> dict:
    falt = set(k.get("request_fields") or [])
    if k.get("durations") and sek not in k["durations"]:
        sys.exit(f"Längden måste vara en av {k['durations']} s för den här modellen.")
    if k.get("duration_range") and not (k["duration_range"][0] <= sek <= k["duration_range"][1]):
        sys.exit(f"Längden måste vara {k['duration_range'][0]}–{k['duration_range'][1]} s för den här modellen.")
    body = {"prompt": prompt, "duration": int(sek)}
    if k.get("resolutions"):
        res = upplosning or ("720p" if "720p" in k["resolutions"] else k["resolutions"][0])
        if res not in k["resolutions"]:
            sys.exit(f"Upplösningen måste vara en av {k['resolutions']}.")
        body["resolution"] = res
    elif upplosning:
        print(f"(modellen har ingen upplösningsparameter – {upplosning} ignoreras)")
    if "aspect_ratio" in falt and k.get("aspect_ratios"):
        if fmt not in k["aspect_ratios"]:
            sys.exit(f"Formatet måste vara ett av {k['aspect_ratios']}.")
        body["aspect_ratio"] = fmt
    ap = k.get("audio_parameter")
    if ap:  # standard: inget ljud – filmens ljud läggs i bygget
        body[ap] = ljud if k.get("audio_type") == "boolean" else ("on" if ljud else "off")
    for nyckel, varde in (k.get("defaults") or {}).items():
        if nyckel in falt:
            body.setdefault(nyckel, varde)
    return body


def pris_ur_estimat(est: dict, body: dict) -> tuple[Decimal, str]:
    """USD-pris för just dessa inställningar ur Higgsfields svar. Tvetydigt → stopp (fail closed), högsta tolkning används."""
    if "usd" in est:
        return Decimal(str(est["usd"])), "usd i svaret"
    text = " ".join(str(est.get("pricing_description") or "").split())
    if not text:
        raise ValueError(f"Higgsfield gav inget pris: {str(est)[:300]}")
    sek = Decimal(int(body["duration"]))
    m = re.fullmatch(r"\$([0-9]+(?:\.[0-9]+)?)\s*/\s*(generation|second)", text)
    if m:
        p = Decimal(m.group(1))
        return (p * sek if m.group(2) == "second" else p), text
    per_sekund = "second" in text.lower()
    kandidater = []
    res = body.get("resolution")
    if res:
        kandidater = [Decimal(x) for x in re.findall(rf"{re.escape(res)}[^$;]*?:\s*\$([0-9]+(?:\.[0-9]+)?)", text)]
    ljud = body.get("sound", body.get("generate_audio"))
    if not kandidater and ljud is not None:
        pa = ljud in (True, "on")
        kandidater = [Decimal(x) for x in re.findall(rf"sound={'on' if pa else 'off'}\)?:\s*\$([0-9]+(?:\.[0-9]+)?)", text)]
        if not kandidater:
            kandidater = [Decimal(x) for x in re.findall(rf"audio {'on' if pa else 'off'}[^$;]*?:\s*\$([0-9]+(?:\.[0-9]+)?)", text)]
    if not kandidater:
        alla = [Decimal(x) for x in re.findall(r"\$([0-9]+(?:\.[0-9]+)?)", text)]
        if len(alla) == 1:
            kandidater = alla
        elif alla and len(set(alla)) > 1:
            raise ValueError(f"Priset beror på inställningar som inte gick att avgöra: {text}")
    if not kandidater or not per_sekund:
        raise ValueError(f"Priset gick inte att tolka säkert: {text}")
    return max(kandidater) * sek, text


def django_upp():
    import django
    django.setup()
    from engine import media_providers as mp
    if not mp.higgsfield_configured():
        sys.exit("HIGGSFIELD_API_KEY_GK saknas i .env – inget anrop gjordes.")
    return mp


def ladda_upp(mp, fil: Path) -> str:
    mime = mimetypes.guess_type(fil.name)[0] or "image/jpeg"
    if not mime.startswith("image/"):
        sys.exit(f"Start-/slutbilden måste vara en bild: {fil}")
    res = mp.higgs("POST", "/files/generate-upload-url", json={"content_type": mime})
    if not all(isinstance(res.get(k), str) for k in ("upload_url", "public_url")) or not isinstance(res.get("upload_headers"), dict):
        sys.exit("Higgsfield kunde inte förbereda uppladdningen.")
    with mp.public_stream("PUT", res["upload_url"], content=fil.read_bytes(), headers=res["upload_headers"], timeout=90) as r:
        r.raise_for_status()
    return mp.public_url(res["public_url"])


def tak() -> Decimal:
    return Decimal(os.environ.get("HIGGSFIELD_MAX_USD", "2"))


def estimera(mp, endpoint: str, body: dict) -> tuple[Decimal, str]:
    est = mp.higgs("POST", "/estimate/" + endpoint, json=body)
    usd, kalla = pris_ur_estimat(est, body)
    return usd.quantize(Decimal("0.0001"), rounding=ROUND_CEILING), kalla


def ai_mapp(film: Path) -> Path:
    if not film.is_dir():
        sys.exit(f"Filmens mapp finns inte: {film}")
    d = film / "ai"
    d.mkdir(exist_ok=True)
    return d


def las(film: Path, kid: str) -> tuple[Path, dict]:
    p = film / "ai" / f"{kid}.json"
    if not p.exists():
        sys.exit(f"Ingen beställning {kid} i {film / 'ai'}")
    return p, json.loads(p.read_text(encoding="utf-8"))


def skriv(p: Path, data: dict) -> None:
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def kr(usd: Decimal) -> str:
    return f"≈ {(usd * KR_PER_USD).quantize(Decimal('0.1'))} kr"


def cmd_pris(a) -> int:
    film = Path(a.film).resolve()
    d = ai_mapp(film)
    mid, k = kontrakt(a.modell, bool(a.start))
    if a.slut and not k.get("end_field"):
        sys.exit(f"{mid} tar ingen slutbild.")
    body = bygg_body(k, a.prompt, a.sek, a.upplosning, a.format, a.ljud)
    mp = django_upp()
    for falt, fil in ((k.get("start_field"), a.start), (k.get("end_field"), a.slut)):
        if fil:
            f = Path(fil)
            if not f.exists():
                sys.exit(f"Bilden finns inte: {f}")
            body[falt] = ladda_upp(mp, f)
    usd, kalla = estimera(mp, k["endpoint"], body)
    nr = len(list(d.glob("*.json"))) + 1
    slug = re.sub(r"[^a-z0-9]+", "-", a.prompt.lower())[:28].strip("-") or "klipp"
    kid = f"{nr:02d}-{slug}"
    data = {"id": kid, "status": "prissatt", "modell": mid, "endpoint": k["endpoint"], "body": body,
            "start": a.start, "slut": a.slut, "usd": str(usd), "prisunderlag": kalla,
            "prissatt": dt.datetime.now().isoformat(timespec="seconds"), "tak_usd": str(tak())}
    skriv(d / f"{kid}.json", data)
    print(f"{kid}: {mid} {k['mode']}, {a.sek} s → {usd} USD ({kr(usd)})")
    print(f"  underlag: {kalla}")
    if usd > tak():
        print(f"  ÖVER kostnadstaket {tak()} USD per klipp – generering stoppas om inte taket höjs (HIGGSFIELD_MAX_USD).")
    print(f"Fråga Jonas. Efter hans ja: python scripts/higgsfield_klipp.py generera {a.film} {kid} --godkant-av Jonas")
    return 0


def vanta_och_hamta(mp, p: Path, data: dict, max_min: float) -> int:
    rid = str(uuid.UUID(data["request_id"]))
    slut = time.time() + max_min * 60
    while True:
        st = mp.higgs("GET", f"/requests/{rid}/status")
        status = st.get("status")
        if status == "completed":
            payload = st.get("payload") if isinstance(st.get("payload"), dict) else {}
            video = st.get("video") or payload.get("video") or {}
            url = video.get("url") if isinstance(video, dict) else None
            if not url:
                data["status"] = "klar-utan-lank"
                skriv(p, data)
                print("Higgsfield sa klart men gav ingen länk. Kör hamta igen om en stund.")
                return 1
            mp4 = p.with_suffix(".mp4")
            mp4.write_bytes(mp.download_output(url))
            data |= {"status": "klar", "fil": mp4.name, "klar": dt.datetime.now().isoformat(timespec="seconds")}
            skriv(p, data)
            print(f"klart: {mp4}")
            return 0
        if status in ("failed", "nsfw", "canceled"):
            data["status"] = status
            skriv(p, data)
            print(f"Higgsfield: {status}. Inget nytt försök görs automatiskt.")
            return 1
        if time.time() > slut:
            data["status"] = "startad"
            skriv(p, data)
            print(f"Inte klart än ({status}). Fortsätt senare: python scripts/higgsfield_klipp.py hamta <film> {data['id']}")
            return 2
        time.sleep(10)


def cmd_generera(a) -> int:
    film = Path(a.film).resolve()
    p, data = las(film, a.id)
    if data.get("request_id"):
        sys.exit("Klippet är redan startat – ingen ny betald start. Använd: hamta")
    mp = django_upp()
    godkant = Decimal(data["usd"])
    usd, kalla = estimera(mp, data["endpoint"], data["body"])
    if usd > godkant:
        print(f"Priset har ökat: {usd} USD mot godkända {godkant} USD. Inget startat – fråga Jonas igen (kör pris på nytt).")
        return 1
    if usd > tak():
        print(f"{usd} USD är över kostnadstaket {tak()} USD. Inget startat.")
        return 1
    data |= {"godkant_av": a.godkant_av, "godkant_usd": str(godkant), "startpris_usd": str(usd)}
    skriv(p, data)
    try:
        res = mp.higgs("POST", "/" + data["endpoint"], json=data["body"], billable=True)
    except mp.UncertainGeneration:
        data["status"] = "osaker-start"
        skriv(p, data)
        print("Startanropet kunde inte bekräftas. Kolla i Higgsfield innan något görs igen – inget nytt försök.")
        return 1
    data |= {"request_id": str(uuid.UUID(res["request_id"])), "status": "startad",
             "startad": dt.datetime.now().isoformat(timespec="seconds")}
    skriv(p, data)
    print(f"startad ({usd} USD, {kr(usd)}). Väntar …")
    return vanta_och_hamta(mp, p, data, a.max_min)


def cmd_hamta(a) -> int:
    p, data = las(Path(a.film).resolve(), a.id)
    if not data.get("request_id"):
        sys.exit("Klippet är inte startat.")
    return vanta_och_hamta(django_upp(), p, data, a.max_min)


def cmd_lista(a) -> int:
    d = Path(a.film).resolve() / "ai"
    filer = sorted(d.glob("*.json")) if d.exists() else []
    if not filer:
        print("Inga AI-klipp beställda.")
    for f in filer:
        x = json.loads(f.read_text(encoding="utf-8"))
        print(f"{x['id']:34} {x['status']:12} {x['modell']:28} {x['body'].get('duration')} s  {x['usd']} USD"
              + (f"  → {x['fil']}" if x.get("fil") else ""))
    return 0


def cmd_modeller(_a) -> int:
    namn = {v: k for k, v in ALIAS.items()}
    for mid, m in modeller().items():
        lagen = ", ".join(c["mode"] for c in m["contracts"])
        print(f"{namn.get(mid, ''):11} {mid:30} {m['label']} ({lagen})")
    return 0


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("modeller")
    p = sub.add_parser("pris")
    p.add_argument("film")
    p.add_argument("--modell", required=True)
    p.add_argument("--prompt", required=True)
    p.add_argument("--start", help="startbild (riktigt foto ur REKLAMMATERIAL)")
    p.add_argument("--slut", help="slutbild (om modellen tar en)")
    p.add_argument("--sek", type=int, default=5)
    p.add_argument("--upplosning")
    p.add_argument("--format", default="9:16")
    p.add_argument("--ljud", action="store_true", help="låt modellen göra ljud (standard av)")
    g = sub.add_parser("generera")
    g.add_argument("film")
    g.add_argument("id")
    g.add_argument("--godkant-av", required=True, help="vem som sa ja till priset (Jonas)")
    g.add_argument("--max-min", type=float, default=15)
    h = sub.add_parser("hamta")
    h.add_argument("film")
    h.add_argument("id")
    h.add_argument("--max-min", type=float, default=15)
    sub.add_parser("lista").add_argument("film")
    a = ap.parse_args(argv)
    return {"modeller": cmd_modeller, "pris": cmd_pris, "generera": cmd_generera, "hamta": cmd_hamta,
            "lista": cmd_lista}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
