"""AI-granskning av en sparad filmversion i work/<film>/versioner/vNN/ – innan Jonas ser den.

Samma modell som molnklippens granskare (engine/edit/critic.py: Gemini via OpenRouter, hela filmen med ljud), men
facit är inte en regellista utan:
  • vad filmen skulle bli: storyboarden i film.json, MANUS.md och versionens ändringsrad
  • Jonas egna omdömen: kommentarer och status på filmens tidigare versioner + library/smak/jonas.md
  • den automatiska QA:n på den färdiga mp4:an (scripts/qa_video.py)

Resultatet sparas som ai-granskning.json i versionsmappen (låses inte) och visas i /versioner/. Fail-open: utan
OPENROUTER_API_KEY, med GK_AI_GRANSKNING=0 eller vid fel skrivs bara en status, och sparandet påverkas aldrig.
"""
from __future__ import annotations

import base64
import json
import os
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, Field

ROT = Path(__file__).resolve().parents[1]
SMAK = ROT / "library" / "smak" / "jonas.md"
VERSION = "film-granskare/1"
VIDEO_MAX_MB = 14.0


class Synpunkt(BaseModel):
    score: int = Field(ge=1, le=10)
    note: str = Field(description="En kort mening på svenska")


class Rattning(BaseModel):
    tid: str = Field(default="", description="Tidpunkt eller intervall i sekunder, t.ex. '3.5' eller '7–10', annars tomt")
    fix: str = Field(description="Konkret ändring på svenska, en mening")


class FilmGranskning(BaseModel):
    observations: str = Field(description="Först: vad du ser och hör, kort och i tidsordning. Max 6 meningar.")
    score: int = Field(ge=1, le=10, description="Helhetsbetyg 1–10 som färdig annons/film för Golfkuponger")
    summary: str = Field(description="En mening: det viktigaste att veta")
    jonas_gissning: str = Field(description="'godkänd', 'underkänd' eller 'osäker' – hur Jonas troligen bedömer den")
    jonas_varfor: str = Field(description="En mening: varför, med stöd i hans tidigare omdömen")
    mot_bestallningen: Synpunkt = Field(description="Levererar filmen det storyboarden/manuset lovade?")
    krok: Synpunkt = Field(description="Första 2 sekunderna: stannar man?")
    lasbarhet: Synpunkt = Field(description="Text: storlek, kontrast, placering, tid på skärm, Å/Ä/Ö")
    rorelse: Synpunkt = Field(description="Jämn, lugn och avsiktlig rörelse – inga ryck, ingen död tid")
    material: Synpunkt = Field(description="Riktigt material och proffsig finish – inga billiga effekter, inget AI-gräs")
    ljud: Synpunkt = Field(description="Musik och ljud; 5 och 'hörs inte' om du inte hör ljudet")
    upprepade_fel: list[str] = Field(default_factory=list, max_length=4,
                                     description="Saker Jonas redan har påpekat (i tidigare versioner eller i facit) "
                                                 "som syns igen i den här versionen. Tom lista om inga.")
    rattningar: list[Rattning] = Field(default_factory=list, max_length=3, description="Max 3, viktigast först")


SYSTEM = (
    "Du granskar en ny version av en kort film för Golfkuponger (golfkuponger för friskvårdsbidrag) innan beställaren, "
    "Jonas, ser den. Du får filmen med ljud (eller bildrutor), vad filmen skulle bli (storyboard, manus, ändringsrad), "
    "Jonas kommentarer på filmens tidigare versioner, en samling av hans tidigare omdömen om andra filmer (facit) och "
    "en automatisk QA av den färdiga filmen. Beskriv först vad du ser och hör. Bedöm sedan filmen som Jonas skulle: "
    "enkelt och proffsigt slår effektfullt, riktigt material slår genererat, text ska sitta exakt och vara lätt att läsa, "
    "rörelse ska vara lugn och jämn. Säg rakt om något han redan påpekat syns igen. Var ärlig och sträng: 7 betyder "
    "bra nog att visa Jonas, 9–10 är en toppannons. QA-varningar är ledtrådar, inte domar – bedöm själv om de syns. "
    "Hitta inte på detaljer du inte ser eller hör. Skriv på svenska."
)


def enabled() -> bool:
    return os.environ.get("GK_AI_GRANSKNING", "1").strip().lower() not in {"0", "false", "off", "nej", ""}


def _las(p: Path, n: int) -> str:
    try:
        return p.read_text(encoding="utf-8")[:n]
    except OSError:
        return ""


def underlag(vmapp: Path) -> dict:
    """Allt granskaren behöver utom själva filmen."""
    meta = json.loads((vmapp / "meta.json").read_text(encoding="utf-8"))
    film = vmapp.parent.parent
    conf = {}
    try:
        conf = json.loads((film / "film.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    tidigare = []
    for d in sorted((film / "versioner").glob("v[0-9][0-9]*")):
        if d == vmapp or not (d / "granskning.json").is_file():
            continue
        try:
            g = json.loads((d / "granskning.json").read_text(encoding="utf-8"))
            m = json.loads((d / "meta.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        komm = [k.get("text", "") for k in g.get("kommentarer", []) if k.get("av", "Jonas") != "AI"]
        if komm or g.get("status") != "utkast":
            tidigare.append({"version": d.name, "andring": m.get("andring", "")[:200], "status": g.get("status"),
                             "kommentarer": komm[-8:]})
    qa = []
    for p in sorted(vmapp.glob("qa/*/qa-video.json")):
        try:
            q = json.loads(p.read_text(encoding="utf-8"))
            qa += [f"{r[0]}: {r[1]}" + (f" – {r[2]}" if r[2] else "") for r in q.get("resultat", []) if r[0] in {"fel", "varning"}]
        except (OSError, ValueError):
            pass
    return {
        "film": meta.get("film"), "version": meta.get("namn"), "andring": meta.get("andring", ""),
        "storyboard": conf.get("storyboard") or {}, "beslut": conf.get("beslut", ""),
        "manus": _las(film / "MANUS.md", 4000), "readme": _las(film / "README.md", 1500),
        "tidigare_versioner": tidigare[-6:], "qa_fynd": qa[:25], "facit": _las(SMAK, 6000),
    }


def _bildrutor(video: Path, antal: int = 10) -> list[str]:
    with tempfile.TemporaryDirectory() as tmp:
        langd = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                      str(video)], capture_output=True, text=True).stdout.strip() or 10)
        subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"fps={antal / max(langd, 1):.4f},scale=512:-2",
                        "-q:v", "4", str(Path(tmp) / "f%02d.jpg")], check=False)
        return ["data:image/jpeg;base64," + base64.b64encode(p.read_bytes()).decode("ascii")
                for p in sorted(Path(tmp).glob("f*.jpg"))[:antal]]


def _django():
    from django.conf import settings

    if not settings.configured:
        settings.configure(USE_TZ=True, TIME_ZONE="Europe/Stockholm")


def granska(vmapp: Path) -> dict:
    """Kör granskningen och skriv ai-granskning.json. Kastar aldrig."""
    vmapp = Path(vmapp)
    nu = datetime.now().astimezone().isoformat(timespec="seconds")
    ut = vmapp / "ai-granskning.json"
    if not enabled():
        res = {"status": "skipped", "reason": "GK_AI_GRANSKNING=0", "created_at": nu}
    elif not os.environ.get("OPENROUTER_API_KEY", "").strip():
        res = {"status": "skipped", "reason": "OPENROUTER_API_KEY saknas", "created_at": nu}
    else:
        try:
            res = _granska(vmapp)
        except Exception as exc:  # noqa: BLE001 – granskningen får aldrig stoppa ett sparande
            res = {"status": "failed", "error": str(exc)[:300], "created_at": nu}
    ut.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    return res


def _granska(vmapp: Path) -> dict:
    _django()
    from engine.openrouter import OpenRouterError, structured_analysis

    meta = json.loads((vmapp / "meta.json").read_text(encoding="utf-8"))
    video = vmapp / meta["filer"][0]["namn"]
    payload = underlag(vmapp)
    result, used, info = None, "bildrutor", {}
    if video.stat().st_size <= VIDEO_MAX_MB * 1024 * 1024:
        try:
            result, info = structured_analysis(
                system=SYSTEM, payload={**payload, "input": "Hela filmen med ljud bifogas."}, schema=FilmGranskning,
                operation="film_granskning", max_tokens=4000,
                videos=["data:video/mp4;base64," + base64.b64encode(video.read_bytes()).decode("ascii")])
            used = "video"
        except OpenRouterError:
            result = None
    if result is None:
        bilder = _bildrutor(video)
        if not bilder:
            raise ValueError("Inga bildrutor kunde läsas ur filmen.")
        result, info = structured_analysis(
            system=SYSTEM, payload={**payload, "input": f"{len(bilder)} bildrutor jämnt över filmen (inget ljud)."},
            schema=FilmGranskning, operation="film_granskning", max_tokens=2500, images=bilder)
    data = result.model_dump()
    data.update({"status": "done", "version": VERSION, "input": used, "fil": video.name, "model": info.get("model"),
                 "cost_usd": info.get("cost_usd"), "created_at": datetime.now().astimezone().isoformat(timespec="seconds")})
    return data


def rad(data: dict | None) -> str:
    """En rad för terminalen."""
    if not isinstance(data, dict):
        return ""
    if data.get("status") != "done":
        return f"AI-granskning: {data.get('status')} ({data.get('reason') or data.get('error', '')})"
    s = f"AI-granskning {data['score']}/10, Jonas troligen: {data['jonas_gissning']} – {data['summary']}"
    if data.get("upprepade_fel"):
        s += "\n  Upprepat: " + "; ".join(data["upprepade_fel"])
    for r in data.get("rattningar", []):
        s += f"\n  • {r['tid'] + ' s: ' if r.get('tid') else ''}{r['fix']}"
    return s
