"""Beständiga uppdrag på datorn med materialet. En export åt gången skriver i arkivet."""

import logging
import os
import re
import subprocess
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from contextvars import ContextVar
from threading import RLock

from django.core.files import locks

from .local import now, read, root, save, va

WAIT = ContextVar("wait", default=None)
LOCK = RLock()
RENDER = ThreadPoolExecutor(1)
BUILD = ThreadPoolExecutor(2)
PAGES = {
    "smak": "Smak",
    "lokal": "Lokala kampanjer",
    "effekt": "Effekter",
    "ide": "Idétävling",
    "svep": "Svepberättelser",
}
BUSY = ("väntar", "bygger", "exporterar")


def path(key):
    if not re.fullmatch("[a-z0-9-]{1,64}", key):
        raise ValueError("Ogiltigt projekt.")
    return root() / "jobb" / key


@contextmanager
def wait_for_jobs():
    futures = []
    token = WAIT.set(futures)
    try:
        yield
    finally:
        WAIT.reset(token)
        for future in futures:
            future.result()


def get(key):
    job = read(path(key) / "jobb.json")
    if job["status"] in BUSY:
        with (path(key) / "aktiv.lock").open("a+b") as handle:
            if locks.lock(handle, locks.LOCK_EX | locks.LOCK_NB):
                job = read(path(key) / "jobb.json")
                if job["status"] in BUSY:
                    job.update(status="avbruten", error="Körningen avbröts. Du kan fortsätta här.")
    return job


def review(version):
    """Report a missing check separately from a completed review with findings."""
    ai = version.get("ai") or {}
    checks = version.get("qa", [])
    notices = []
    if len(checks) != 2:
        notices.append("Teknisk kontroll saknas för minst ett format.")
    if errors := sum(q.get("fel", 0) for q in checks):
        notices.append(f"Den tekniska kontrollen hittade {errors} fel.")
    if ai.get("status") != "done":
        notices.append("AI-granskningen är ofullständig.")
    return dict(
        kontroll=" ".join(notices),
        qa=[q.get("fel") for q in checks],
        ai=ai.get("summary"),
        beslut=ai.get("kreativt_beslut"),
        uppdrag=ai.get("jonas_gissning"),
        filmprofil=ai.get("filmprofil"),
        rättningar=ai.get("rattningar", []),
    )


def listing():
    return sorted(
        (get(p.parent.name) for p in (root() / "jobb").glob("*/jobb.json")), key=lambda j: j["created"], reverse=True
    )


def store(job):
    save(path(job["id"]) / "jobb.json", job)


def submit(job, action):
    key = job["id"]
    handle = (path(key) / "aktiv.lock").open("a+b")
    try:
        if not locks.lock(handle, locks.LOCK_EX | locks.LOCK_NB):
            raise ValueError("Arbetet är redan startat.")
        if (path(key) / "jobb.json").exists():
            job = read(path(key) / "jobb.json")
            if job["status"] in BUSY:
                job["status"] = "avbruten"
            if job.get("exports"):
                raise ValueError("Arbetet är redan startat.")
            if action == "export":
                if job["status"] != "bildmanus":
                    raise ValueError("Granska bildmanuset först.")
                job["approved"] = now()
            elif job["status"] not in ("fel", "avbruten"):
                raise ValueError("Jobbet är redan färdigt.")
        job.update(status="väntar", error="")
        store(job)
        future = (RENDER if job.get("approved") else BUILD).submit(dispatch, key, handle)
        if WAIT.get() is not None:
            WAIT.get().append(future)
    except BaseException:
        handle.close()
        raise
    return key


def dispatch(key, handle):
    folder = path(key)
    try:
        job = get(key)
        job["status"] = "exporterar" if job.get("approved") else "bygger"
        store(job)
        with (folder / "logg.txt").open("a", encoding="utf-8") as log:
            subprocess.run(
                [sys.executable, "-B", "-m", "engine.atelje.jobs", key],
                cwd=va.REPO,
                check=True,
                stdout=log,
                stderr=log,
                stdin=subprocess.DEVNULL,
                timeout=3600,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
    except Exception:
        logging.exception("Ateljén kunde inte köra %s", key)
        job = get(key)
        job.update(status="fel", error="Körningen avbröts. Kontrollera ledigt utrymme och jobbets lokala logg.")
        store(job)
    finally:
        handle.close()


def create(kind, title, data, uploads=None):
    key = uuid.uuid4().hex[:16]
    folder = path(key)
    folder.mkdir(parents=True)
    for name, file in (uploads or {}).items():
        if file:
            with (folder / name).open("wb") as target:
                for chunk in file.chunks():
                    target.write(chunk)
    return submit(dict(id=key, kind=kind, title=title, created=now(), data=data), "new")


def build(job, folder):
    from . import art, contest, effects, local, production, taste

    kind, data = job["kind"], job["data"]
    if job.get("approved"):
        with (root() / "arkiv.lock").open("a+b") as lock:
            if not locks.lock(lock, locks.LOCK_EX):
                raise ValueError("Kunde inte låsa versionsarkivet.")
            job["exports"] = production.deliver(job, folder)
    elif kind == "ide":
        job["result"] = contest.run(folder, data["brief"])
        costs = [read(f)["usd"] for f in folder.glob("usage-*.json")]
        if costs and None not in costs:
            job["usd"] = round(sum(map(float, costs)), 4)
    elif kind == "effekt":
        job["result"] = effects.prepare(
            folder,
            folder / "original",
            data["impact"],
            data["start"],
            data["end"],
            folder / "audio" if (folder / "audio").exists() else None,
            data["beat"],
            folder / "lager" if (folder / "lager").exists() else None,
            data.get("polygon"),
        )
    elif kind == "smak" and data.get("film"):
        items = [
            taste.segment(folder, data["film"], x["version"], x["start"], data["duration"], x["labels"], i)
            for i, x in enumerate(data["clips"], 1)
        ]
        if items[0]["hash"] == items[1]["hash"]:
            raise ValueError("Klippningarna är identiska. Välj ett annat ögonblick.")
        job["result"] = items
    else:
        count = {"lokal": 5, "helg": 3}.get(data.get("story"), 1)
        rows = local.nearby(local.clubs()["clubs"], data["club"], data["km"], count)
        if kind == "smak":
            job["result"] = art.design_round(folder, rows[0], job["title"], data["sub"])
        else:
            if data.get("effect"):
                production.intro(data["effect"], folder, data["overlay"])
            routes = {
                route: art.panels(
                    folder / route, data["story"], rows, route, data["area"], data["style"], data.get("focus", 0.48)
                )
                for route in data["routes"]
            }
            job.update(result={"courses": rows, "routes": routes}, status="bildmanus")
            return
    job["status"] = "klar"


if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "engine.settings")
    import django

    django.setup()
    folder = path(sys.argv[1])
    job = read(folder / "jobb.json")
    try:
        build(job, folder)
    except Exception as exc:
        logging.exception("Jobbet misslyckades")
        job.update(
            status="fel",
            error=str(exc)
            if isinstance(exc, ValueError)
            else f"{type(exc).__name__}. Kontrollera filerna och anslutningen. Lokala detaljer i {folder.name}/logg.txt.",
        )
    store(job)
