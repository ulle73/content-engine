"""Samma beställning i chatten och webbgränssnittet."""

from . import jobs, local
from .local import va


def number(post, key, low, high, integer=False):
    try:
        value = (int if integer else float)(post.get(key, ""))
        if low <= value <= high:
            return value
    except ValueError:
        pass
    raise ValueError(f"Välj ett värde mellan {low} och {high} för {key}.")


def field(post, key, limit):
    value = " ".join(post.get(key, "").split())
    if not value or len(value) > limit:
        raise ValueError(f"Fyll i {key} med 1–{limit} tecken.")
    return value


def new(kind, p, files):
    from . import art, taste

    if kind == "ide":
        brief = field(p, "brief", 1500)
        if len(brief) < 8:
            raise ValueError("Beskriv affärsmålet med 8–1 500 tecken.")
        return jobs.create(kind, brief[:72], {"brief": brief})
    if kind == "effekt":
        if not files.get("video") or not p.get("rights") or any(f.size > 500 * 1024**2 for f in files.values()):
            raise ValueError("Välj ett eget klipp, högst 500 MB per fil, och bekräfta rättigheterna.")
        data = dict(
            camera=field(p, "camera", 140),
            source=files["video"].name,
            start=number(p, "start", 0, 100) / 100,
            end=number(p, "end", 0, 100) / 100,
            impact=number(p, "impact", 0, 180),
            beat=number(p, "beat", 0, 180),
            cost=number(p, "cost", 0, 1000000) if p.get("cost") else None,
            rights=local.now(),
        )
        return jobs.create(
            kind,
            field(p, "title", 70),
            data,
            {"original": files["video"], "audio": files.get("audio"), "lager": files.get("layer")},
        )
    if kind == "smak" and p.get("film"):
        film = field(p, "film", 150)
        if film not in {f["film"] for f in va.filmer()}:
            raise ValueError("Välj en arkiverad film.")
        clips = [
            dict(
                version=number(p, "v" + x, 1, 9999, True),
                start=number(p, "s" + x, 0, 3600),
                labels=p.getlist("labels" + x),
            )
            for x in ("1", "2")
        ]
        available = {v["nr"] for v in va.versioner(film)}
        if not {c["version"] for c in clips} <= available:
            raise ValueError("Versionen saknas i arkivet.")
        return jobs.create(kind, film, dict(film=film, clips=clips, duration=number(p, "duration", 1, 12)))
    clubs = {x["slug"]: x for x in local.clubs()["clubs"]}
    selected = list(dict.fromkeys(p.getlist("club")))
    if not selected or not set(selected) <= clubs.keys():
        raise ValueError("Välj en bana med foto.")
    if kind == "smak":
        return jobs.create(kind, field(p, "title", 60), dict(club=selected[0], km=1, sub=field(p, "sub", 70)))
    story = "lokal" if kind == "lokal" else p.get("story")
    if story not in art.STORIES or kind not in ("lokal", "svep"):
        raise ValueError("Välj en berättelse.")
    effect = p.get("effect", "")
    if effect and (jobs.get(effect)["kind"] != "effekt" or taste.selections("effekt").get(effect) != "ja"):
        raise ValueError("Godkänn effekten först.")
    style = None
    if p.get("style"):
        style = art.taste.variants()[number(p, "style", 1, 20, True) - 1]
    routes = p.getlist("route")
    if not routes or not set(routes) <= art.CTA.keys():
        raise ValueError("Välj minst en köpväg.")
    data = dict(
        story=story,
        km=number(p, "km", 1, 200, True),
        style=style,
        routes=list(dict.fromkeys(routes)),
        effect=effect,
        overlay=field(p, "overlay", 22) if effect else "",
    )
    if kind == "lokal" and len(selected) > 1 and p.get("area"):
        raise ValueError("Lämna orten tom vid flera banor. Varje kampanj får då sin egen region.")
    keys = []
    for slug in selected:
        area = field(p, "area", 32) if p.get("area") else clubs[slug]["region"]
        key = jobs.create(kind, art.STORIES[story] + " · " + clubs[slug]["name"], dict(data, club=slug, area=area))
        keys.append(key)
    return keys


def record_result(job, p):
    import json

    from . import taste

    if not job.get("exports") or p.get("route") not in job["result"]["routes"]:
        raise ValueError("Välj en exporterad kampanj och rätt köpväg.")
    key = job["id"]
    outcome = dict(goal=field(p, "goal", 80), audience=field(p, "audience", 150), period=field(p, "period", 80))
    for group in ("variant", "control"):
        spend = number(p, group, 0.01, 10**8)
        count = number(p, group + "Count", 0, 10**9, True)
        outcome[group] = dict(spend=spend, count=count, cpa=round(spend / count, 2) if count else None)
    taste.choose("utfall", key + "-" + p["route"], json.dumps(outcome))
    return outcome
