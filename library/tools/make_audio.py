"""Generate speech, sound effects, ambience or a short sung line through OpenRouter's speech API.

Default model: ByteDance Seed Audio 1.5 (`bytedance-seed/seed-audio-1-5`, 0.0025 USD per second of output,
2026-12-09). Seed Audio takes inline cues in brackets, e.g.
  "[morning birds, light wind] Gör ditt friskvårdsbidrag till golf."
ElevenLabs works too (`--model elevenlabs/eleven-v4 --voice sarah --language sv`).

Usage:
  python library/tools/make_audio.py work/<film>/sfx/vo.mp3 "Gör ditt friskvårdsbidrag till golf." --voice Sofia
  python library/tools/make_audio.py --batch work/<film>/ljud.json --out-dir work/<film>/sfx

Batch file: a JSON list of {"id", "input", "model"?, "voice"?, "instructions"?, "language"?, "speed"?}.
Every result is appended to SOURCES.txt next to the files (model, voice, prompt, length, cost, generation id).
Needs OPENROUTER_API_KEY in the environment or in .env. Failed generations are not billed by OpenRouter.
AI can't listen: run an audition (skills/ljud) before a sound is used.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

import httpx

ENDPOINT = "https://openrouter.ai/api/v1/audio/speech"
DEFAULT_MODEL = "bytedance-seed/seed-audio-1-5"
# USD per second of output for Seed Audio; ElevenLabs is billed per character (0.08 USD per 1,000).
USD_PER_SECOND = {"bytedance-seed/seed-audio-1-5": 0.0025}
USD_PER_CHAR = {"elevenlabs/eleven-v4": 0.00008, "elevenlabs/eleven-v4-turbo": 0.00004}


def api_key() -> str:
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    env = Path(__file__).resolve().parents[2] / ".env"
    if not key and env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.startswith("OPENROUTER_API_KEY="):
                key = line.split("=", 1)[1].strip().strip('"')
    if not key:
        sys.exit("OPENROUTER_API_KEY saknas (miljön eller .env).")
    return key


def duration(path: Path) -> float | None:
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                             capture_output=True, text=True, check=True).stdout.strip()
        return float(out)
    except (OSError, subprocess.CalledProcessError, ValueError):
        return None


def generate(item: dict, out: Path, key: str) -> dict:
    model = item.get("model") or DEFAULT_MODEL
    body = {"model": model, "input": item["input"], "response_format": "mp3"}
    for field in ("voice", "instructions", "speed"):
        if item.get(field) is not None:
            body[field] = item[field]
    if item.get("language"):
        body["provider"] = {"options": {"elevenlabs": {"language_code": item["language"]}}}
    response = httpx.post(ENDPOINT, json=body, timeout=300,
                          headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    result = {"id": item.get("id", out.stem), "model": model, "voice": item.get("voice"), "input": item["input"],
              "instructions": item.get("instructions"), "status": response.status_code,
              "generation_id": response.headers.get("x-generation-id")}
    if response.status_code != 200 or "json" in response.headers.get("content-type", ""):
        result["error"] = response.text[:500]
        return result
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(response.content)
    seconds = duration(out)
    result.update(file=out.name, seconds=seconds)
    if model in USD_PER_SECOND and seconds:
        result["usd"] = round(seconds * USD_PER_SECOND[model], 4)
    elif model in USD_PER_CHAR:
        result["usd"] = round(len(item["input"]) * USD_PER_CHAR[model], 4)
    return result


def log(results: list[dict], folder: Path) -> None:
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    with (folder / "SOURCES.txt").open("a", encoding="utf-8") as sources:
        for r in results:
            if "error" in r:
                continue
            sources.write(f"{r['file']}: {r['model']} via OpenRouter, voice={r['voice']}, {r.get('seconds') or 0:.1f} s, "
                          f"~{r.get('usd', '?')} USD, generation {r['generation_id']}, {stamp}. "
                          f"Prompt: {r['input']!r}" + (f" Instructions: {r['instructions']!r}" if r["instructions"] else "")
                          + ". Licens: eget genererat material (kontrollera modellens villkor före reklam).\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", nargs="?")
    parser.add_argument("input", nargs="?")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--voice")
    parser.add_argument("--instructions")
    parser.add_argument("--language")
    parser.add_argument("--speed", type=float)
    parser.add_argument("--batch")
    parser.add_argument("--out-dir")
    args = parser.parse_args()
    key = api_key()
    if args.batch:
        folder = Path(args.out_dir or Path(args.batch).parent)
        jobs = [(item, folder / f"{item['id']}.mp3") for item in json.loads(Path(args.batch).read_text(encoding="utf-8"))]
    elif args.out and args.input:
        item = {"input": args.input, "model": args.model, "voice": args.voice, "instructions": args.instructions,
                "language": args.language, "speed": args.speed}
        jobs = [(item, Path(args.out))]
        folder = Path(args.out).parent
    else:
        parser.error("ange out + input, eller --batch")
    results = []
    for item, out in jobs:
        result = generate(item, out, key)
        results.append(result)
        status = result.get("error") or f"{result['file']} {result.get('seconds') or 0:.1f} s ~{result.get('usd', '?')} USD"
        print(f"{result['id']}: {status}", flush=True)
    folder.mkdir(parents=True, exist_ok=True)
    log(results, folder)
    (folder / "resultat.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    total = sum(r.get("usd", 0) for r in results)
    print(f"Klart: {sum('error' not in r for r in results)}/{len(results)} ok, ca {total:.3f} USD")
    return 0 if all("error" not in r for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
