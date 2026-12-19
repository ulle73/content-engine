"""Isolerade verifieringar. Inga betalda anrop eller filer i ägarens arkiv."""

import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from django.http import Http404
from django.test import RequestFactory, SimpleTestCase, override_settings
from PIL import Image

from scripts import atelje

from . import art, contest, effects, jobs, local, production, taste, views


@override_settings(LOCAL_HTTP=True)
class StudioTests(SimpleTestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)
        mock = patch.object(local.va, "WORK", self.work)
        mock.start()
        self.addCleanup(mock.stop)
        self.client_factory = RequestFactory()
        self.owner = SimpleNamespace(is_authenticated=True, is_superuser=True)

    def clubs(self):
        rows = []
        for i in range(6):
            path = self.work / f"test{i}.jpg"
            Image.new("RGB", (1200, 720), (50, 20 + i * 20, 120)).save(path)
            rows.append(
                dict(
                    name=f"Bana {i}",
                    slug=f"klubb-{i}",
                    city="",
                    region="Test",
                    lat=59 + i * 0.01,
                    lon=18,
                    photo=str(path),
                    match=1,
                )
            )
        local.save(local.root() / "klubbar.json", dict(clubs=rows, count=6))
        return rows

    def test_only_unique_active_courses_and_images(self):
        rows = self.clubs()
        groups = {r["name"].casefold(): [Path(r["photo"])] for r in rows}
        places = [*rows, dict(rows[0], slug="annan")]
        good = local.combine(rows[:-1], places, groups)
        self.assertEqual(len(good), 4)
        self.assertNotIn("klubb-0", {c["slug"] for c in good})
        rows[1]["photo"] = rows[0]["photo"]
        nearby = local.nearby(rows, "klubb-0")
        self.assertEqual([x["name"] for x in nearby], ["Bana 0", "Bana 2", "Bana 3", "Bana 4", "Bana 5"])
        with self.assertRaises(ValueError):
            local.nearby(rows, "klubb-0", 1)
        with patch.object(production, "directory", return_value=rows[:-1]), self.assertRaises(ValueError):
            production.approved_clubs(nearby)
        Path(nearby[0]["photo"]).write_bytes(b"other")
        with self.assertRaises(ValueError):
            local.open_photo(nearby[0])

    def test_stories(self):
        rows = local.nearby(self.clubs(), "klubb-0")
        for kind in art.STORIES:
            copy = art.story(kind, rows, "direkt", "Område")
            self.assertEqual(len(copy), 5)
            self.assertEqual(copy[-1][-1], art.CTA["direkt"])
            self.assertEqual(art.story(kind, rows, "portal", "Ort")[-1][-1], art.CTA["portal"])
        self.assertEqual(len(taste.variants()), 20)

    def test_blind_vote_learning_and_no_double_count(self):
        def series(i):
            return [dict(hash=f"{i}-{n}", features=[n] + [0] * (len(taste.FEATURES) - 1)) for n in (0, 1)]

        for n in range(5):
            items = series(n)
            pair = taste.pair(items)
            self.assertEqual(taste.pair(items), pair)
            self.assertEqual(set(pair), {"a", "b", "id"})
            better = "a" if pair["a"]["features"][0] else "b"
            with self.assertRaises(ValueError):
                taste.vote(pair["id"], better, series(99))
            taste.vote(pair["id"], better, items)
            with self.assertRaises(ValueError):
                taste.vote(pair["id"], better, items)
            self.assertIsNone(taste.pair(items))
        self.assertEqual(taste.stats()["correct"], 4)
        self.assertEqual(taste.stats()["eligible"], 5)
        self.assertEqual(taste.rank(series(8))[0]["hash"], "8-1")
        items = [series(0)[0], series(12)[1]]
        taste.vote(taste.pair(items)["id"], "a", items)
        self.assertEqual(taste.stats()["total"], 4)

    def test_cross_jury_and_resume(self):
        calls = []

        def generate(**kw):
            op = kw["operation"]
            calls.append(op)
            payload = kw["payload"]
            i = int(op[-1])
            if kw["schema"] is contest.Jury:
                self.assertEqual(set(payload["forslag"]), set("ABCDE"))
                self.assertNotIn(f"Roll {i}", [r["titel"] for r in payload["forslag"].values()])
                ratings = [
                    dict(
                        kod=c,
                        begriplighet=4,
                        originalitet=4,
                        koplust=5,
                        genomforbarhet=2,
                        invandning="Lång",
                        andring="Korta",
                    )
                    for c in "ABCDE"
                ]
                return contest.Jury(omdomen=ratings), {}
            data = dict(
                titel=f"Roll {i}",
                oppning="Öppning",
                premiss=chr(65 + i) * 22,
                vandning="Slut",
                slutrad="Spela",
                behov="Foto",
            )
            if kw["schema"] is contest.Final:
                data.update(oppning="Ny öppning", manus=["a", "b", "c"], utveckling="Kortare")
            return kw["schema"](**data), {}

        for _ in range(2):
            result = contest.run(self.work / "tavling", "Gör en ny annons", generate)
            self.assertEqual(sum(len(x["kritik"]) for x in result["ranking"]), 30)
            self.assertEqual(sum("final" in x for x in result["ranking"]), 3)
        self.assertEqual(len(calls), 15)

    def test_mask_validation(self):
        Image.new("RGB", (1080, 1920), "green").save(self.work / "traff.png")
        local.save(self.work / "tajming.json", {})
        with self.assertRaises(ValueError):
            effects.cutout(self.work, [[0, 0], [1, 1]])
        effects.cutout(self.work, [[0, 0], [0, 0.25], [0.5, 0.25]])
        with Image.open(self.work / "motiv.png") as im:
            self.assertEqual(im.getchannel("A").getextrema(), (0, 255))

    def test_chat_and_ui_same_records(self):
        self.clubs()
        with patch.object(jobs, "dispatch", side_effect=lambda key, h: h.close()):
            keys = atelje.create("lokal", {"club": ["klubb-0", "klubb-1"], "km": 30})
        self.assertEqual(len(keys), 2)
        j = jobs.get(keys[0])
        self.assertEqual(j["status"], "avbruten")
        self.assertEqual(j["data"]["routes"], ["direkt", "portal"])
        with self.assertRaises(ValueError):
            jobs.submit(j, "export")
        with patch.object(art, "panels", return_value=[]), patch.object(production, "deliver") as render:
            jobs.build(j, jobs.path(j["id"]))
            render.assert_not_called()
        self.assertEqual(j["status"], "bildmanus")
        jobs.store(j)
        with patch.object(jobs, "dispatch", side_effect=lambda key, h: h.close()):
            with jobs.wait_for_jobs():
                jobs.submit(j, "export")
        self.assertIn("approved", jobs.get(j["id"]))

    def test_owner_only_and_file_allowlist(self):
        self.clubs()
        req = self.client_factory.get("/")
        req.user = SimpleNamespace(is_authenticated=True, is_superuser=False)
        with self.assertRaises(Http404):
            views.home(req)
        req.user = self.owner
        with override_settings(LOCAL_HTTP=False), self.assertRaises(Http404):
            views.home(req)
        for k in jobs.PAGES:
            self.assertEqual(views.home(req, k).status_code, 200)
        folder = jobs.path("demo")
        folder.mkdir(parents=True)
        jobs.store(dict(id="demo", kind="effekt", status="klar", data=dict(cost=None), created=local.now()))
        for name in ("../val.sqlite3", "jobb.json", "logg.txt", "direkt/leverans.zip", "original"):
            with self.assertRaises(Http404):
                views.asset(req, "demo", name)
        (folder / "klipp.mp4").write_bytes(b"abcdef")
        req = self.client_factory.get("/", HTTP_RANGE="bytes=2-3")
        req.user = self.owner
        response = views.asset(req, "demo", "klipp.mp4")
        self.assertEqual((response.status_code, response.content), (206, b"cd"))

    def test_swipes_count_distinct_views_and_max_card(self):
        jobs.path("demo").mkdir(parents=True)
        jobs.store(dict(id="demo", kind="svep", status="bildmanus", result={"routes": {"direkt": []}}))
        for card in [1, 4, 2]:
            req = self.client_factory.post("/", {"session": "a" * 36, "card": card})
            req.user = self.owner
            views.swipe(req, "demo", "direkt")
        self.assertEqual(list(taste.selections("svep").values()), ["4"])

    def test_openly_ranked_designs_are_not_blind_trials(self):
        def items(prefix):
            return [{"hash": str(prefix) + str(n), "features": [n] + [0] * (len(taste.FEATURES) - 1)} for n in (0, 1)]

        initial = items("a")
        taste.vote(taste.pair(initial)["id"], "a", initial)
        shown = items("b")
        pair = taste.pair(shown)
        taste.reveal(shown)
        taste.vote(pair["id"], "b", shown)
        self.assertEqual(taste.stats()["eligible"], 1)
        self.assertEqual(taste.stats()["choices"], 2)

    def test_result_from_chat_no_division_by_zero(self):
        jobs.path("demo").mkdir(parents=True)
        jobs.store(dict(id="demo", kind="lokal", status="klar", result={"routes": {"direkt": []}}, exports=["one"]))
        args = atelje.parser().parse_args(
            [
                "utfall",
                "demo",
                "direkt",
                "--goal",
                "köp",
                "--audience",
                "samma område",
                "--period",
                "vecka 4",
                "--variant",
                "500",
                "--variantCount",
                "0",
                "--control",
                "480",
                "--controlCount",
                "10",
            ]
        )
        result = atelje.run(args)
        self.assertIsNone(result["variant"]["cpa"])
        self.assertEqual(result["control"]["cpa"], 48)
        self.assertTrue(taste.selections("utfall").get("demo-direkt"))

    def test_approval_is_required_per_job_and_effect(self):
        self.clubs()
        with self.assertRaises(ValueError):
            atelje.create("lokal", {"club": ["klubb-0"], "km": 10, "effect": "../unsafe"})
        self.assertFalse((self.work / "gk-atelje").exists())
        self.assertFalse(taste.selections("effekt"))

    def test_all_story_stages_produce_distinct_art(self):
        images = [Image.new("RGB", (1370, 1920), "green")]
        for kind in ("slag", "skap", "tee"):
            previous = None
            for i in range(5):
                stage = art.scene(kind, i, images).resize((108, 192)).tobytes()
                if kind != "skap" or i != 4:
                    self.assertNotEqual(stage, previous)
                previous = stage

    def test_incomplete_review_is_visible_in_chat_and_browser(self):
        missing = jobs.review({"qa": [{"fel": 0}], "ai": {"status": "partial"}})
        self.assertIn("saknas", missing["kontroll"])
        self.assertIn("ofullständig", missing["kontroll"])
        ok = {"qa": [{"fel": 0}, {"fel": 0}], "ai": {"status": "done", "kreativt_beslut": "underkänd"}}
        self.assertEqual(jobs.review(ok)["kontroll"], "")
        self.assertEqual(jobs.review(ok)["beslut"], "underkänd")
        ok["qa"][1]["fel"] = 2
        self.assertIn("2 fel", jobs.review(ok)["kontroll"])
