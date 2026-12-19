"""Ägarens lokala arbetsyta. Inga publiceringsanrop."""

import json
import mimetypes
import re
from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from . import jobs, local
from .local import va
from .orders import field, new, number


def owner(view):
    @never_cache
    @login_required
    @wraps(view)
    def checked(request, *args, **kwargs):
        if not (settings.LOCAL_HTTP and request.user.is_superuser and va.WORK.is_dir()):
            raise Http404
        return view(request, *args, **kwargs)

    return checked


def get(key):
    try:
        return jobs.get(key)
    except (ValueError, FileNotFoundError):
        raise Http404 from None


def metrics(all_jobs):
    from . import taste

    effects = {j["id"]: j["data"]["cost"] for j in all_jobs if j["kind"] == "effekt" and j["status"] == "klar"}
    approved = []
    for job in all_jobs:
        for slug in job.get("exports", []):
            if (va.WORK / slug).is_dir() and any(
                v["granskning"].get("status") == "godkänd" for v in va.versioner(slug)
            ):
                approved.append(job["data"].get("effect"))
    uses = [k for k in approved if k]
    costs = [effects.get(k) for k in set(uses)]
    choices = taste.selections("ide")
    return dict(
        approved=len(approved),
        uses=len(uses),
        reuse=len(uses) - len(set(uses)),
        cost=round(sum(costs) / len(uses), 2) if uses and None not in costs else None,
        yes=list(choices.values()).count("ja"),
        judged=len(choices),
    )


@owner
@require_GET
def home(request, kind="lokal", key=None):
    from . import art, taste

    job = get(key) if key else None
    kind = job["kind"] if job else kind
    if kind not in jobs.PAGES:
        raise Http404
    all_jobs = jobs.listing()
    ctx = dict(
        kind=kind,
        job=job,
        pages=jobs.PAGES,
        title=jobs.PAGES[kind],
        history=[j for j in all_jobs if j["kind"] == kind],
        stats=taste.stats(),
        stories={k: v for k, v in art.STORIES.items() if k != "lokal"},
        metrics=metrics(all_jobs),
    )
    if not job and kind in ("lokal", "svep", "smak"):
        try:
            ctx["catalog"] = local.clubs()
        except (OSError, ValueError, local.httpx.HTTPError):
            ctx["catalog_error"] = True
        ctx["effects"] = [
            j for j in all_jobs if j["kind"] == "effekt" and taste.selections("effekt").get(j["id"]) == "ja"
        ]
        ctx["styles"] = taste.variants()
        ctx["chosen"] = taste.selections("stil").get("aktiv", "")
        if kind == "smak":
            ctx["films"] = [f for f in va.filmer() if f["antal"] > 1]
    if job:
        ctx["busy"] = job["status"] in jobs.BUSY
        if job["status"] == "klar":
            if kind == "smak":
                if request.GET.get("topp") and not job["data"].get("film"):
                    ctx["rank"] = taste.rank(job["result"])[:3]
                    taste.reveal(ctx["rank"])
                else:
                    ctx["pending"] = taste.pair(job["result"])
                    if not ctx["pending"] and job["data"].get("film"):
                        ctx["rank"] = taste.rank(job["result"])
            elif kind == "ide":
                for n, row in enumerate(job["result"]["ranking"], 1):
                    row["picked"] = taste.selections("ide").get(key + "-" + str(n))
            elif kind == "effekt":
                ctx["approved"] = taste.selections("effekt").get(key) == "ja"
        if kind in ("lokal", "svep") and job.get("result"):
            ctx["routes"] = []
            ctx["focus"] = round(job["data"].get("focus", 0.48) * 100)
            for n, route in enumerate(job["result"]["routes"]):
                ref = key + "-" + route
                result = json.loads(taste.selections("utfall").get(ref, "null"))
                visits = [int(x) for k, x in taste.selections("svep").items() if k.startswith(ref + "-")]
                ctx["routes"].append(
                    {
                        "key": route,
                        "label": "Direktköp" if route == "direkt" else "Förmånsportal",
                        "slug": job["exports"][n] if job.get("exports") else None,
                        "copy": local.read(jobs.path(key) / route / "filmtext.json"),
                        "reached": [sum(v >= i for v in visits) for i in range(1, 6)],
                        "outcome": result,
                    }
                )
    return render(request, "atelje/studio.html", ctx)


@owner
@require_POST
def action(request, kind, key=None):
    from . import taste

    p = request.POST
    if kind not in jobs.PAGES:
        raise Http404
    try:
        if not key:
            if p.get("action") == "refresh":
                local.clubs(refresh=True)
                messages.success(request, "Banregistret är uppdaterat.")
            else:
                created = new(kind, p, request.FILES)
                if isinstance(created, list):
                    if len(created) > 1:
                        messages.success(request, f"{len(created)} bildmanus ligger i kön.")
                    key = created[-1]
                else:
                    key = created
        else:
            job = get(key)
            if job["kind"] != kind:
                raise Http404
            act = p.get("action")
            if act == "reframe" and job["status"] == "bildmanus":
                data = dict(job["data"], focus=number(p, "focus", 0, 100) / 100)
                key = jobs.create(kind, job["title"], data)
            elif act == "mask" and kind == "effekt" and job["status"] == "klar":
                from .effects import cutout

                with jobs.LOCK:
                    cutout(jobs.path(key), json.loads(p.get("polygon", "[]")))
                    job["result"]["layer"] = True
                    jobs.store(job)
                messages.success(request, "Friläggningen är sparad.")
            elif act == "retry" or (act == "export" and kind in ("lokal", "svep")):
                jobs.submit(job, act)
            elif job["status"] != "klar":
                raise ValueError("Uppdraget är inte klart.")
            elif kind == "smak" and act == "vote":
                note = taste.vote(number(p, "pair", 1, 10**9, True), p.get("choice"), job["result"])
                messages.success(request, note)
            elif kind == "smak" and act == "style" and not job["data"].get("film"):
                taste.choose("stil", "aktiv", str(number(p, "style", 1, 20, True)))
                messages.success(request, "Vald stil är förvald till nästa bildmanus.")
            elif kind in ("ide", "effekt") and p.get("choice") in ("ja", "nej"):
                item = key + "-" + str(number(p, "index", 1, 3, True)) if kind == "ide" else key
                taste.choose(kind, item, p["choice"])
            elif act == "result" and kind in ("lokal", "svep") and p.get("route") in job["result"]["routes"]:
                outcome = dict(
                    goal=field(p, "goal", 80), audience=field(p, "audience", 150), period=field(p, "period", 80)
                )
                for group in ("variant", "control"):
                    spend = number(p, group, 0.01, 10**8)
                    count = number(p, group + "Count", 0, 10**9, True)
                    outcome[group] = dict(spend=spend, count=count, cpa=round(spend / count, 2) if count else None)
                taste.choose("utfall", key + "-" + p["route"], json.dumps(outcome))
            else:
                raise ValueError("Ogiltigt val.")
    except (ValueError, OSError, local.httpx.HTTPError) as exc:
        messages.error(
            request, str(exc) if isinstance(exc, ValueError) else "Kontrollera anslutningen och lokala filer."
        )
    return redirect("atelje_job", key) if key else redirect("atelje_kind", kind)


@owner
@require_POST
def swipe(request, key, route):
    from . import taste

    job = get(key)
    session = request.POST.get("session", "")
    if (
        job["kind"] not in ("lokal", "svep")
        or route not in job.get("result", {}).get("routes", {})
        or not re.fullmatch("[0-9a-f-]{36}", session)
    ):
        raise Http404
    card = request.POST.get("card")
    if card not in ("1", "2", "3", "4", "5"):
        raise Http404
    with taste.db() as conn:
        conn.execute(
            """INSERT INTO choice VALUES('svep',?,?,?) ON CONFLICT(category,item)
                     DO UPDATE SET vote=max(vote,excluded.vote), at=excluded.at""",
            (key + "-" + route + "-" + session, card, local.now()),
        )
    return JsonResponse({"ok": True})


@owner
@require_GET
def asset(request, key, name):
    job = get(key)
    if not re.fullmatch(
        r"(?:val-\d\d\.jpg|scen-[12]\.mp4|alla\.jpg|(?:intro|klipp)\.mp4|(?:traff|motiv)\.png|"
        r"ljud\.wav|tajming\.json|(?:direkt|portal)/(?:bildmanus\.jpg|slut\.jpg|kort-[1-5]\.jpg|"
        r"annons-(?:4x5|9x16)\.jpg|banor\.pdf|leverans\.zip|film-(?:4x5|9x16)\.mp4))",
        name,
    ):
        raise Http404
    path = jobs.path(key) / name
    if not path.is_file() or not path.resolve().is_relative_to(jobs.path(key).resolve()):
        raise Http404
    if path.name.startswith(("leverans", "film-")) and not job.get("exports"):
        raise Http404
    if name == "alla.jpg" and job["kind"] == "smak":
        from .taste import reveal

        reveal(job["result"])
    size = path.stat().st_size
    match = re.fullmatch(r"bytes=(\d+)-(\d*)", request.headers.get("Range", ""))
    if match:
        start = int(match[1])
        end = min(int(match[2]) if match[2] else size - 1, size - 1, start + 8 * 1024**2 - 1)
        if start > end:
            return HttpResponse(status=416, headers={"Content-Range": f"bytes */{size}"})
        with path.open("rb") as f:
            f.seek(start)
            response = HttpResponse(f.read(end - start + 1), status=206, content_type=mimetypes.guess_type(name)[0])
        response["Content-Range"] = f"bytes {start}-{end}/{size}"
    else:
        response = FileResponse(path.open("rb"), as_attachment=path.suffix in (".zip", ".json"))
    response["Accept-Ranges"] = "bytes"
    return response
