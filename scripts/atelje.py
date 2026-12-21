"""Claude och Codex använder samma jobb, bildmanus, val och granskare som /atelje/."""

import argparse
import json
import os
import sys
from contextlib import ExitStack
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from django.core.files import File
from django.utils.datastructures import MultiValueDict

from engine.atelje import jobs, local, orders


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    plan = sub.add_parser("plan", help="Lokala val, effekter, banor och verktyg för uppdraget")
    plan.add_argument("brief", nargs="?", default="")
    sub.add_parser("historik", help="Läs om historiken och träna om den lokala profilen")
    enrich = sub.add_parser("filmdrag", help="Analysera äldre bedömda filmer via betalda videoanrop")
    enrich.add_argument("--max-anrop", type=int, required=True)
    places = sub.add_parser("banor")
    places.add_argument("sok", nargs="?", default="")
    places.add_argument("--uppdatera", action="store_true")
    for kind in jobs.PAGES:
        cmd = sub.add_parser(kind, help=jobs.PAGES[kind])
        if kind == "ide":
            cmd.add_argument("brief", help="Sex perspektiv via OpenRouter, normalt 15 betalda anrop.")
        if kind in ("lokal", "svep", "smak"):
            cmd.add_argument("--bana", dest="club", action="append", help="Slug från banor. Upprepa för flera orter.")
        if kind in ("lokal", "svep"):
            cmd.add_argument("--ort", dest="area")
            cmd.add_argument("--km", default=65, type=int)
            cmd.add_argument("--kopvag", dest="route", action="append", choices=["direkt", "portal"])
            cmd.add_argument(
                "--stil", dest="style", type=int, help="1–20, eller 0 för original. Standard är sparad stil."
            )
            cmd.add_argument("--effekt", dest="effect", help="Godkänt effekt-id")
            cmd.add_argument("--text", dest="overlay")
        if kind == "svep":
            cmd.add_argument("story", choices=["slag", "skap", "helg", "tee", "gissa"])
        if kind == "smak":
            cmd.add_argument("--rubrik", dest="title")
            cmd.add_argument("--rad", dest="sub")
            cmd.add_argument("--film")
            cmd.add_argument("--langd", dest="duration", type=float, default=3)
            for i in ("1", "2"):
                cmd.add_argument("--v" + i, type=int)
                cmd.add_argument("--s" + i, type=float, default=0)
                cmd.add_argument("--drag" + i, dest="labels" + i, action="append", choices=["humor", "voice", "real"])
        if kind == "effekt":
            cmd.add_argument("--video", required=True)
            cmd.add_argument("--namn", dest="title", required=True)
            cmd.add_argument("--kamera", dest="camera", required=True)
            cmd.add_argument("--traff", dest="impact", type=float, required=True)
            cmd.add_argument("--start", type=float, default=50)
            cmd.add_argument("--slut", dest="end", type=float, default=50)
            cmd.add_argument("--ljud", dest="audio")
            cmd.add_argument("--ljudtraff", dest="beat", type=float, default=0)
            cmd.add_argument("--lager", dest="layer")
            cmd.add_argument("--kostnad", dest="cost", type=float)
            cmd.add_argument("--anvandningsratt", dest="rights", action="store_true", required=True)
    for action in ("visa", "fortsatt", "export", "val", "topp", "utsnitt"):
        cmd = sub.add_parser(action)
        cmd.add_argument("id")
        if action == "export":
            cmd.add_argument("--godkant-bildmanus", action="store_true", required=True)
        if action == "utsnitt":
            cmd.add_argument("procent", type=int, choices=range(101), metavar="0–100")
        if action == "val":
            cmd.add_argument("choice", choices=["a", "b", "skip", "ja", "nej", "stil"])
            cmd.add_argument("--nummer", type=int, help="Visat parnummer, finalist 1–3 eller stil 1–20.")
    outcome = sub.add_parser("utfall", help="Registrera jämförelse mot nationell annons")
    outcome.add_argument("id")
    outcome.add_argument("route", choices=("direkt", "portal"))
    for name in ("goal", "audience", "period", "variant", "variantCount", "control", "controlCount"):
        outcome.add_argument("--" + name, required=True)
    mask = sub.add_parser("frilagg", help="Frilägg motiv på fryst bild med normaliserade xy-punkter")
    mask.add_argument("id")
    mask.add_argument("points")
    return cli


def plan(brief):
    from engine.atelje import history, moments, taste

    prior = history.profile()
    picked = taste.selections("effekt")
    selected = taste.selections("ide")
    all_jobs = jobs.listing()
    with taste.db() as conn:
        profile = taste.explain(taste.learn(conn, data=prior))
        video = taste.explain(taste.learn(conn, data=prior, video=True))
    result = {
        "smak": profile,
        "ögonblick": moments.match(prior.get("ögonblick", []), brief),
        "filmsmak_preliminär": video,
        "kreativ_filmsmak": prior["filmer"]["kreativ"],
        "tolkning": "Svaga samband för rangordning, inte instruktioner för utformning eller ljudnivå. Prioritera konkreta omdömen.",
        "historik": history.summary(prior),
        "relevanta_omdömen": history.relevant(prior, brief),
        "underlag": taste.stats(),
        "vald_stil": taste.selections("stil").get("aktiv"),
        "effekter": [
            {"id": j["id"], "namn": j["title"], "mapp": str(jobs.path(j["id"])), "tajming": j["result"]}
            for j in all_jobs
            if j["kind"] == "effekt" and picked.get(j["id"]) == "ja"
        ],
        "valda_ideer": [
            {"id": j["id"], "nummer": i, "titel": row["final"]["titel"], "premiss": row["final"]["premiss"]}
            for j in all_jobs
            if j["kind"] == "ide" and j.get("result")
            for i, row in enumerate(j["result"]["ranking"][:3], 1)
            if selected.get(f"{j['id']}-{i}") == "ja"
        ][:10],
        "kommandon": {
            "ide": "sex förslag och tre finalister, betalda AI-anrop",
            "lokal": "lokala bildmanus per klubb, direktköp och portal",
            "svep": "slag, skap, helg, tee eller gissa. Karusell och film",
            "smak": "20 behandlingar av ett foto eller två klipp ur versionsarkivet",
            "effekt": "en verklig tagning, träff, kamera, friläggning och separat ljud",
        },
    }
    from engine.atelje.photo_search import search
    if brief:
        try:
            result["banbilder"] = search(brief, "4:5" if "4:5" in brief else "9:16")
        except (ValueError, OSError, KeyError) as exc:
            result["bildsökning_saknas"] = type(exc).__name__
    cache = local.root() / "klubbar.json"
    if cache.exists():
        found = local.read(cache)["clubs"]
        import re

        words = re.findall(r"\w{4,}", brief.casefold())
        result["banor"] = [
            c["slug"]
            for c in found
            if any(
                word in (c["name"] + " " + c["slug"] + " " + c["region"] + " " + (c.get("city") or "")).casefold()
                for word in words
                if word not in ("golf", "klubb", "bana", "banor", "golfklubb")
            )
        ][:20]
    return result


def create(kind, fields):
    from engine.atelje import taste

    if kind in ("lokal", "svep"):
        fields["route"] = fields.get("route") or (["direkt", "portal"] if kind == "lokal" else ["direkt"])
        if fields.get("style") is None:
            fields["style"] = taste.selections("stil").get("aktiv")
        elif fields["style"] == 0:
            fields.pop("style")
    with ExitStack() as stack:
        uploads = {}
        for name in ("video", "audio", "layer"):
            if file := fields.pop(name, None):
                path = Path(file).resolve(strict=True)
                if "raderade" in str(path).casefold():
                    raise ValueError("Materialet är markerat som raderat.")
                uploads[name] = File(stack.enter_context(path.open("rb")), name=path.name)
        params = MultiValueDict({k: v if isinstance(v, list) else [str(v)] for k, v in fields.items() if v is not None})
        return orders.new(kind, params, uploads)


def show(key, top=False):
    from engine.atelje import taste

    j = jobs.get(key)
    folder = jobs.path(key)
    kind = j["kind"]
    data = {k: j.get(k) for k in ("id", "kind", "title", "status")}
    data["mapp"] = str(folder)
    if j.get("error"):
        data["fel"] = j["error"]
    elif j.get("exports"):
        data["filmer"] = []
        for slug in j["exports"]:
            v = local.va.versioner(slug)[-1]
            data["filmer"].append(
                dict(
                    resultat=str(local.va.WORK / slug / "resultat"),
                    version=v["mapp"],
                    **jobs.review(v),
                )
            )
    elif j.get("result"):
        result = j["result"]
        if kind == "smak":
            if top:
                best = taste.rank(result)[:3]
                taste.reveal(best)
                data["topp"] = [
                    dict(nummer=x["id"], fil=str(folder / x["file"]), skäl=x["reason"], poäng=x["score"]) for x in best
                ]
            else:
                pair = taste.pair(result)
                data["par"] = (
                    dict(nummer=pair["id"], a=str(folder / pair["a"]["file"]), b=str(folder / pair["b"]["file"]))
                    if pair
                    else None
                )
        elif kind == "ide":
            data["finalister"] = [v["final"] for v in result["ranking"][:3]]
            data["kostnad_usd"] = j.get("usd")
        elif kind == "effekt":
            data.update(klipp=str(folder / "klipp.mp4"), tajming=result)
        else:
            data["bildmanus"] = {
                r: dict(ark=str(folder / r / "bildmanus.jpg"), filmtext=local.read(folder / r / "filmtext.json"))
                for r in result["routes"]
            }
            if "portal" in result["routes"]:
                data["portalslut"] = str(folder / "portal" / "slut.jpg")
            if j["data"].get("effect"):
                data["intro"] = str(folder / "intro.mp4")
    return data


def run(args):
    from engine.atelje import taste

    action = args.action
    if action == "filmdrag":
        from engine.atelje import film_features, history
        from scripts import versioner  # noqa: F401 – samma lokala .env som vid sparande

        if not os.environ.get("OPENROUTER_API_KEY", "").strip():
            raise ValueError("OPENROUTER_API_KEY saknas")
        results = film_features.backfill(history.profile()["mätningar"], args.max_anrop)
        history.profile(refresh=True)
        return results
    if action == "historik":
        from engine.atelje import history

        return history.summary(history.profile(refresh=True))
    if action == "plan":
        return plan(args.brief)
    if action == "banor":
        return [
            {k: c[k] for k in ("slug", "name", "city", "region")}
            for c in local.clubs(args.uppdatera)["clubs"]
            if args.sok.casefold() in " ".join(str(c[k]) for k in ("slug", "name", "city", "region")).casefold()
        ]
    if action in jobs.PAGES:
        with jobs.wait_for_jobs():
            keys = create(action, vars(args).copy())
        return [show(k) for k in keys] if isinstance(keys, list) else show(keys)
    j = jobs.get(args.id)
    if action == "utfall":
        return orders.record_result(j, vars(args))
    if action == "frilagg":
        from engine.atelje.effects import cutout

        if j["kind"] != "effekt" or j["status"] != "klar":
            raise ValueError("Välj en färdig tagning.")
        folder = jobs.path(args.id)
        cutout(folder, json.loads(args.points))
        j["result"]["layer"] = True
        jobs.store(j)
        return {"motiv": str(folder / "motiv.png")}
    if action == "val":
        if j["status"] != "klar":
            raise ValueError("Uppdraget är inte klart.")
        n = args.nummer
        if j["kind"] == "smak":
            if args.choice == "stil" and n in range(1, 21) and not j["data"].get("film"):
                taste.choose("stil", "aktiv", str(n))
            else:
                return {"besked": taste.vote(n, args.choice, j["result"]), "statistik": taste.stats()}
        elif j["kind"] in ("effekt", "ide") and args.choice in ("ja", "nej"):
            if j["kind"] == "ide" and n not in (1, 2, 3):
                raise ValueError("Välj finalist 1–3.")
            taste.choose(j["kind"], args.id if j["kind"] == "effekt" else f"{args.id}-{n}", args.choice)
        else:
            raise ValueError("Valet gäller inte detta uppdrag.")
        return {"sparat": args.choice, "id": args.id}
    if action == "utsnitt":
        if j["status"] != "bildmanus":
            raise ValueError("Välj ett bildmanus före export.")
        with jobs.wait_for_jobs():
            key = jobs.create(j["kind"], j["title"], dict(j["data"], focus=args.procent / 100))
        return show(key)
    if action in ("export", "fortsatt"):
        with jobs.wait_for_jobs():
            jobs.submit(j, "export" if action == "export" else "retry")
    return show(args.id, action == "topp")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = parser().parse_args()
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "engine.settings")
    try:
        result = run(args)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return int(any("fel" in r for r in (result if isinstance(result, list) else [result])))
    except (ValueError, OSError, local.httpx.HTTPError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
