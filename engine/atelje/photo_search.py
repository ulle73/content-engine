"""Offline search. Keep source paths and disagreements, match identical files only."""
import json
import re
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from .local import read, save, va

RATIOS = {"9:16": 9/16, "4:5": .8, "1:1": 1, "16:9": 16/9}


def visual(path):
    with Image.open(path) as src:
        src.draft("RGB", (192, 192))
        src.thumbnail((240, 240))
        img = ImageOps.exif_transpose(src).convert("RGB")
    pixels = np.asarray(img, dtype=float)
    light = pixels.mean(2)
    height, width = light.shape
    crops = {}
    for fmt, ratio in RATIOS.items():
        w, h = min(width, round(height*ratio)), min(height, round(width/ratio))
        x, y = (width-w)//2, (height-h)//2
        top = light[y:y+max(2, h//3), x:x+w]
        # Smooth space is evidence for copy placement, not proof of sky or a safe subject crop.
        edges = abs(np.diff(top, axis=1))
        crops[fmt] = dict(fri_yta=bool(edges.size and (edges > 14).mean() < .08 and top.std() < 45),
                          kvar_pct=round(100*w*h/(width*height)), ljus=round(float(top.mean())))
    return dict(utsnitt=crops, ljus=round(float(light.mean())), rgb=pixels.mean((0, 1)).round().astype(int).tolist())


def build(data, labels, cache):
    old = read(cache) if cache.exists() else {}
    hashes, groups, descriptions, errors = {}, defaultdict(list), defaultdict(list), []
    previous = old.get("hashar", {})

    def digest(path):
        st = path.stat()
        key = f"{path}|{st.st_size}|{st.st_mtime_ns}"
        if key not in hashes:
            hashes[key] = previous.get(key) or va.sha256(path)
        return hashes[key]

    allowed = (Path(data["mapp"]).resolve(), (Path.home() / "Downloads/golfkuponger/KLUBBAR").resolve())
    for item in data["filer"]:
        if item["kategori"] != "bana" or item["typ"] != "bild":
            continue
        path = Path(item["fil"])
        if ("raderade" in f"{path} {path.resolve()}".casefold()
                or not any(path.resolve().is_relative_to(root) for root in allowed)):
            continue
        try:
            groups[digest(path)].append(item)
        except OSError:
            errors.append(str(path))
    if labels.is_file():
        for line in labels.read_text(encoding="utf-8-sig").splitlines():
            try:
                row = json.loads(line)
                path = Path(row["fil"])
                if ("raderade" not in f"{path} {path.resolve()}".casefold()
                        and any(path.resolve().is_relative_to(root) for root in allowed)):
                    descriptions[digest(path)].append(row)
            except (OSError, KeyError, ValueError):
                continue
    photos = {}
    for key, sources in groups.items():
        sources.sort(key=lambda r: (r.get("arkiv", False), r.get("under") == "övriga-golfbanor"))
        item = sources[0]
        rows = descriptions[key]
        tags = dict(rows[0]) if rows else {}
        conflicts = [k for k, v in tags.items() if k not in ("fil", "klubb", "kort")
                     and any(r.get(k) != v for r in rows)]
        for k in conflicts:
            tags.pop(k)
        try:
            measurements = old.get("bilder", {}).get(key, {}).get("analys") or visual(Path(item["fil"]))
        except (ValueError, OSError):
            errors.append(item["fil"])
            measurements = {}
        photos[key] = dict(fil=item["fil"], källor=[r["fil"] for r in sources], arkiv=item.get("arkiv"),
                           klubb=tags.get("klubb") or item.get("klubb"), beskrivning=tags,
                           osäkert=conflicts, analys=measurements)
    result = dict(bilder=photos, hashar=hashes, fel=errors)
    save(cache, result)
    return result


def search(query, fmt="9:16", limit=5, refresh=False):
    base = va.WORK / "_material"
    cache = base / "bildsok.json"
    material = base / "material.json"
    labels = va.WORK / "gk-sa-funkar-det/urval/taggar.jsonl"
    if not material.is_file():
        return []
    if not refresh and cache.exists() and all(p.stat().st_mtime_ns <= cache.stat().st_mtime_ns
                                              for p in (material, labels) if p.exists()):
        data = read(cache)
    else:
        data = build(read(material), labels, cache)
    return rank(data["bilder"], query, fmt)[:limit]


def rank(photos, query, fmt):
    q = query.lower()
    wanted = {}
    for term, field in (("motljus", "motljus"), ("hav", "hav_syns"), ("drön", "dronare"),
                        ("klubbhus", "klubbhus"), ("glad", "glad_reaktion")):
        if term in q:
            wanted[field] = not re.search(r"(?:utan|inte|ej) " + term, q)
    if re.search(r"\bgår\b|gående|promener", q):
        wanted["aktivitet"] = "gar_pa_banan"
    if m := re.search(r"\b(utan|inga|en|två|tre|fyra|\d+) (?:person|spelare|golfare|människ)", q):
        wanted["manniskor"] = {"utan": 0, "inga": 0, "en": 1, "två": 2, "tre": 3, "fyra": 4}.get(m[1], int(m[1]) if m[1].isdigit() else 0)
    for term in ("seaside", "links", "park", "skog"):
        if term in q:
            wanted["bantyp"] = term
    if re.search("rubrik|fri yta|fri himmel|textyta", q):
        wanted["fri_yta"] = True
    results = []
    for key, row in photos.items():
        tags = row["beskrivning"]
        crop = row["analys"].get("utsnitt", {}).get(fmt)
        if not crop or tags.get("skrap") or not Path(row["fil"]).is_file():
            continue
        attrs = {**tags, **crop}
        matches = [k for k, v in wanted.items() if attrs.get(k) == v]
        missing = [k for k in wanted if k not in matches]
        if "bort" in q and not re.search("bort|bakifrån|rygg", tags.get("kort", "").lower()):
            missing.append("gångriktning okänd")
        if "himmel" in q and "himmel" not in tags.get("kort", "").lower():
            missing.append("himmel ej bekräftad")
        tokens = set(re.findall(r"\w{4,}", q))
        words = tokens & set(re.findall(r"\w{4,}", f"{row['klubb']} {tags.get('kort','')}".lower()))
        score = 5*len(matches) + 2*len(words) + (tags.get("kvalitet") or 0)/5 + crop["kvar_pct"]/100
        results.append(dict(poäng=round(score, 2), fil=row["fil"], klubb=row["klubb"], sha256=key,
                            träffar=matches + sorted(words - set(matches)), saknas=missing, utsnitt=crop,
                            motiv=tags.get("kort"), arkiv=row["arkiv"], rättigheter="kontrollera före användning"))
    return sorted(results, key=lambda x: (len(x["saknas"]), -x["poäng"]))
