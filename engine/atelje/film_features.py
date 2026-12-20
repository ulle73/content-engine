"""Only an anonymous film and its soundtrack reach the independent reviewer."""

import re
from concurrent.futures import ThreadPoolExecutor

from engine import filmprov

from .local import read, root, save, va


def location(key):
    if not re.fullmatch("[0-9a-f]{64}", key):
        raise ValueError("Felaktigt filavtryck")
    return root() / "filmdrag" / (key + ".json")


def load(key):
    try:
        row = read(location(key))
        if row["sha256"] == key and row["version"] == filmprov.VERSION:
            return filmprov.FilmDrag.model_validate(row["drag"]).model_dump()
    except (OSError, KeyError, TypeError, ValueError):
        pass
    return None


def store(key, result):
    if result["version"] != filmprov.VERSION:
        raise ValueError("Fel analysversion")
    dest = location(key)
    dest.parent.mkdir(exist_ok=True)
    save(dest, dict(sha256=key, version=filmprov.VERSION, model=result.get("model"),
                    cost_usd=result.get("cost_usd"), drag=filmprov.FilmDrag.model_validate(result["drag"]).model_dump()))


def backfill(samples, limit):
    """Explicit, capped catch-up for old versions. Never called by chat collection."""
    from engine import filmgranskare

    if not filmgranskare.enabled() or limit < 1:
        raise ValueError("Aktivera AI-granskning och ange en positiv anropsgräns.")
    filmgranskare._django()
    work = va.WORK.resolve()
    pending = {}
    for row in samples:
        for version in row["version"].split(","):
            folder = (work / row["film"] / "versioner" / version).resolve()
            if not folder.is_relative_to(work):
                raise ValueError("Fel arkivsökväg")
            for item in read(folder / "meta.json")["filer"]:
                key = item["sha256"]
                if key not in row["hashes"] or load(key) is not None:
                    continue
                path = (folder / item["namn"]).resolve()
                if path.parent != folder or path.suffix.lower() != ".mp4" or va.sha256(path) != key:
                    raise ValueError("Fel film i versionsarkivet")
                pending[key] = path

    def extract(key):
        try:
            result = filmprov.bedom(*filmprov.provkopia(pending[key]))
            store(key, result)
            return {"cost_usd": result.get("cost_usd")}
        except Exception as exc:
            return {"fel": type(exc).__name__, "id": key[:10]}

    with ThreadPoolExecutor(max_workers=3) as pool:
        return list(pool.map(extract, sorted(pending)[:limit]))
