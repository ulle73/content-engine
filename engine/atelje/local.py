"""Välj anslutna golfbanor med lokalt material och entydiga koordinater."""

import json
import re
import uuid
from collections import Counter, defaultdict
from datetime import datetime, timezone
from math import asin, cos, radians, sin, sqrt
from pathlib import Path

import httpx
from PIL import Image, ImageOps

from engine import versionsarkiv as va

SOURCE = "https://golfkuponger.se/pages/golfbanor?view=gk-clubs-data"


def root():
    folder = va.WORK / "_atelje"
    folder.mkdir(exist_ok=True, parents=True)
    return folder


def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def save(p, data):
    tmp = p.with_suffix("." + uuid.uuid4().hex + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    tmp.replace(p)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def directory():
    with httpx.Client(timeout=20, follow_redirects=True) as client:
        first = client.get(SOURCE).raise_for_status().json()
        rows = list(first["clubs"])
        for n in range(2, first["pages"] + 1):
            page = client.get(SOURCE + f"&{first['param']}={n}").raise_for_status().json()
            if page["page"] != n or page["total"] != first["total"]:
                raise ValueError("Klubblistan ändrades medan den hämtades. Försök igen.")
            rows.extend(page["clubs"])
    if not rows or len(rows) != first["total"] or len({c["slug"] for c in rows}) != len(rows):
        raise ValueError("Klubbregistret är ofullständigt.")
    return [c for c in rows if c["active"] is True and c["anlaggningstyp"] == "golfbana"]


def photos():
    index = read(va.WORK / "_material/material.json")
    groups = defaultdict(list)
    base = Path(index["mapp"])
    # The material bank intentionally links to the original club archive.
    allowed = (base.resolve(), (Path.home() / "Downloads/golfkuponger/KLUBBAR").resolve())
    for item in index["filer"]:
        if item.get("kategori") != "bana" or item.get("typ") != "bild" or not item.get("klubb"):
            continue
        p = Path(item["fil"])
        resolved = p.resolve()
        if (
            not p.is_relative_to(base)
            or not any(resolved.is_relative_to(d) for d in allowed)
            or "raderade" in f"{p} {resolved}".casefold()
        ):
            continue
        if p.is_file():
            groups[item["klubb"].casefold()].append(p)
    return groups


def point(row):
    return row["lat"], row["lon"]


def combine(current, locations, groups):
    slugs = {c["slug"]: c for c in current}
    counts = Counter(point(c) for c in locations if c.get("match") == 1)
    result = []
    for pos in locations:
        c = slugs.get(pos["slug"])
        if not c or pos["name"] != c["name"] or pos.get("match") != 1 or counts[point(pos)] != 1:
            continue
        if not (54 < pos["lat"] < 70 and 10 < pos["lon"] < 25):
            continue
        if not re.fullmatch(r"[a-z0-9-]+", c["slug"]):
            continue
        candidates = groups.get(c["name"].casefold(), [])
        for path in sorted(candidates, key=lambda p: -p.stat().st_size):
            try:
                with Image.open(path) as im:
                    if min(im.size) < 720 or max(im.size) < 1200:
                        continue
                    im.verify()
            except (OSError, ValueError, SyntaxError):
                continue
            result.append({**c, "lat": pos["lat"], "lon": pos["lon"], "photo": str(path)})
            break
    return sorted(result, key=lambda v: v["name"])


def clubs(refresh=False):
    cache = root() / "klubbar.json"
    if not refresh and cache.exists():
        return read(cache)
    rows = directory()
    places = read(va.WORK / "gk-sa-funkar-det/karta/klubbar-pos.json")
    valid = combine(rows, places, photos())
    if not valid:
        raise ValueError("Saknar säkra bildmatchningar. Uppdatera materialbanken.")
    result = {"source": SOURCE, "updated": now(), "count": len(rows), "clubs": valid}
    save(cache, result)
    return result


def distance(a, b):
    lat, lon = map(radians, point(a))
    lat2, lon2 = map(radians, point(b))
    return 12742 * asin(sqrt(sin((lat2 - lat) / 2) ** 2 + cos(lat) * cos(lat2) * sin((lon2 - lon) / 2) ** 2))


def nearby(items, slug, km=65, count=5):
    center = next((c for c in items if c["slug"] == slug), None)
    if not center:
        raise ValueError("Banan saknar aktuell anslutning, verifierbar position eller bild.")
    if not 1 <= km <= 200:
        raise ValueError("Välj 1–200 km.")
    found = sorted(((distance(center, c), c) for c in items), key=lambda t: t[0])
    selected = []
    seen = set()
    for dist, c in found:
        if dist > km:
            break
        key = va.sha256(Path(c["photo"]))
        if key in seen:
            continue
        selected.append({**c, "km": round(dist, 1), "sha256": key})
        seen.add(key)
        if len(selected) == count:
            return selected
    raise ValueError(f"Bara {len(selected)} av {count} banor med egna bilder inom {km} km. Välj större radie.")


def open_photo(row):
    path = Path(row["photo"])
    if va.sha256(path) != row["sha256"]:
        raise ValueError("Banfotot har ändrats. Skapa ett nytt bildmanus.")
    with Image.open(path) as im:
        return ImageOps.exif_transpose(im).convert("RGB")
