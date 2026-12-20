"""Fristående blindtest. Ingen rapport skrivs i versionsarkivet.

python scripts/filmblindtest.py --blind work/<film>/versioner/v01 ...  (OpenRouter, kostar)
python scripts/filmblindtest.py --historik                               (enbart lokal läsning)
Bara uttryckliga beslut i granskning.json räknas automatiskt. Bedöm övriga källor separat.
"""
import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

ROT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROT))

from engine import filmprov  # noqa: E402


def blind(path):
    results = []
    for p in sorted(path.glob("*.mp4")):
        try:
            video, info = filmprov.provkopia(p)
            result = filmprov.bedom(video, info)
            results.append({"fil": p.name, **result})
        except Exception as exc:
            results.append({"fil": p.name, "beslut": "osäker", "fel": type(exc).__name__})
    if not results:
        raise ValueError(f"Inga mp4-filer i {path}")
    return {"beslut": filmprov.sammanvag([r["beslut"] for r in results]), "format": results}


def las(p):
    try:
        data = json.loads(p.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def beslut(path):
    g = las(path / "granskning.json")
    if g.get("status") not in {"godkänd", "underkänd"}:
        return None
    authors = {k.get("av") for k in g.get("kommentarer", [])}
    if authors - {"Jonas"} or g.get("av", "Jonas") != "Jonas":
        return None
    return g


def utvardera(predictions, historik=False):
    """Kör först efter sista bedömningen. Utkast, senare omgranskningar och agenter ger inget facit."""
    rows = []
    for path, pred in predictions.items():
        g = beslut(path)
        if not g:
            continue
        if historik:
            try:
                if datetime.fromisoformat(pred["created_at"]) >= datetime.fromisoformat(g["status_datum"]):
                    continue
            except (TypeError, KeyError, ValueError):
                continue
        rows.append({"film": path.parent.parent.name, "version": path.name, "beslut": pred["beslut"],
                     "facit": g["status"], "träff": pred["beslut"] == g["status"]})
    return {"antal": len(rows), "rätt": sum(x["träff"] for x in rows),
            "osäkra": sum(x["beslut"] == "osäker" for x in rows),
            "missade_omtag": sum(x["facit"] == "underkänd" and x["beslut"] == "godkänd" for x in rows),
            "falsklarm": sum(x["facit"] == "godkänd" and x["beslut"] == "underkänd" for x in rows), "fall": rows}


def folj_upp(work):
    """Följ upp varje bedömning separat, utan nya API-anrop."""
    creative, context, personal = {}, {}, {}
    for report in sorted(work.glob("*/versioner/v*/ai-granskning.json")):
        data = las(report)
        prediction = (data.get("filmprofil") or {}).get("prognos")
        if prediction in ("godkänd", "underkänd"):
            personal[report.parent] = {"beslut": prediction, "created_at": data.get("created_at")}
        if data.get("status") != "done" or not data.get("kreativt_beslut") or not data.get("jonas_gissning"):
            continue
        for group, key in [(creative, "kreativt_beslut"), (context, "jonas_gissning")]:
            group[report.parent] = {"beslut": data[key], "created_at": data.get("created_at")}
    return {"utan_facit": utvardera(creative, True), "mot_uppdraget": utvardera(context, True),
            "filmprofil": utvardera(personal, True)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--blind", nargs="+", type=Path)
    mode.add_argument("--historik", action="store_true")
    args = parser.parse_args()
    predictions = {}
    if args.blind:
        from scripts import versioner  # noqa: F401 – samma lokala .env som vid sparande
        from engine import filmgranskare
        if not filmgranskare.enabled() or not os.getenv("OPENROUTER_API_KEY", "").strip():
            parser.error("AI-granskningen är avstängd eller saknar nyckel")
        filmgranskare._django()
        for path in dict.fromkeys(p.resolve() for p in args.blind):
            pred = predictions[path] = blind(path)
            print(json.dumps({"mapp": str(path), **pred}, ensure_ascii=False), flush=True)
        print(json.dumps(utvardera(predictions), ensure_ascii=False))
    else:
        print(json.dumps(folj_upp(ROT / "work"), ensure_ascii=False))
    if any("fel" in r for pred in predictions.values() for r in pred.get("format", [])):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
