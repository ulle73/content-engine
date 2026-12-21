import json
import tempfile
from pathlib import Path
from unittest.mock import patch

import numpy as np
from django.test import SimpleTestCase
from PIL import Image

from engine import filmrorelse, filmtext, versionsarkiv as va
from engine.atelje import chat_collect, chat_match, history, local, moments, motion_preview, photo_search
from library.ideas import resultat
from scripts import annonser
from scripts.qa_textrader import luft


class ProductionTests(SimpleTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.board = {"scener": [
            {"tid": [0, 3], "titel": "Mörk boll med ljussvep"},
            {"tid": [3, 6], "titel": "Boll landar i gräset"},
        ]}

    def archive(self):
        path = self.root / "film.mp4"
        path.write_bytes(b"fixture")
        return {"film/v02": (self.root, [{"namn": path.name, "langd": 6, "sha256": va.sha256(path)}])}

    def test_conflicting_moments_and_unseen_project(self):
        archive = self.archive()
        comments = [("film/v02", "Gillar den mörka bollen", 1),
                    ("film/v02", "Bollens landning känns fejk", 4),
                    ("film/v02", "Bollens landning känns fejk", 4),
                    ("film/v02", "Snygg boll", 9)]
        rows = moments.learn(archive, comments)
        self.assertEqual([x["bedömning"] for x in rows], [1, -1])
        plan = moments.select(self.board, rows)
        self.assertEqual((plan["scen"], plan["start"], plan["slut"]), (2, 3, 6))
        self.assertLess(plan["tidigare"]["stöd"], 0)
        self.assertEqual(plan["tidigare"]["alternativ"], rows[:1])
        self.assertEqual(moments.select(self.board, rows, exclude="film")["tidigare"]["projekt"], 0)
        (self.root / "film.mp4").write_bytes(b"changed")
        self.assertFalse(moments.learn(archive, comments))

    def test_ambiguous_feedback_abstains(self):
        self.assertIsNone(moments.bind("Snygg boll efter 1 s och 4 s", None, 6, self.board))
        self.assertIsNone(moments.bind("Gillar bollen i 3 sekunder", None, 6, self.board))
        self.assertIsNone(moments.bind("Snygg boll", None, 6, self.board))
        self.assertEqual(moments.bind("Fejk vid 0:04", None, 6, self.board)[2], "tidsmarkering")
        self.assertEqual(moments.bind("Landningen känns fejk", None, 6, self.board)[:2], (3, 6))
        self.assertEqual(moments.polarity("Gillar du landningen?"), 0)
        self.assertEqual(chat_match.classify("0:04 snygg landning")[0], "detalj")

    @patch.object(history, "profile", return_value={})
    @patch.object(motion_preview, "render")
    def test_approval_and_missing_inputs(self, render, profile):
        prep = motion_preview.prepare
        self.assertFalse(prep(self.root, self.board, False).get("fil"))
        self.assertFalse(prep(self.root, self.board, True).get("fil"))
        render.assert_not_called()
        (self.root / "out/prov-underlag.mp4").touch()
        self.assertEqual(prep(self.root, self.board, True)["status"], "klart")
        render.assert_called_once()
        render.side_effect = ValueError("saknar ljud")
        self.assertFalse(prep(self.root, self.board, True).get("fil"))
        self.assertNotIn("fil", local.read(self.root / "out/rorelseprov.json"))

    @patch.object(motion_preview, "prepare")
    def test_waiting_preview_only_for_unchanged_approved_board(self, prepare):
        folder = self.root / "film"
        (folder / "out").mkdir(parents=True)
        board = dict(self.board, godkand="Jonas")
        conf = folder / "film.json"
        local.save(conf, dict(storyboard=board))
        local.save(folder / "out/rorelseprov.json", dict(status="väntar på bild och ljud", godkänd_film=va.sha256(conf)))
        with patch.object(va, "WORK", self.root):
            motion_preview.resume()
            prepare.assert_not_called()
            (folder / "out/prov-underlag.mp4").touch()
            motion_preview.resume()
            prepare.assert_called_once_with(folder, board, True)
            local.save(conf, dict(storyboard=dict(board, titel="Ändrad")))
            motion_preview.resume()
            prepare.assert_called_once()

    def test_explicit_chat_requires_correct_locked_version(self):
        folder = self.root / "film/versioner/v02"
        folder.mkdir(parents=True)
        path = folder / "film.mp4"
        path.write_bytes(b"version")
        sha = va.sha256(path)
        local.save(folder / "meta.json", dict(nr=2, namn="v02", datum="2026-01-01T10:00:00Z",
                                             filer=[dict(namn=path.name, sha256=sha)]))
        vote = dict(program="Codex", roll="user", leveransrad=1, rad=2, versioner={"film/v02": [sha]},
                    citat="Godkänd!", typ="positiv", ämne="Helhet", tid="2026-01-02T10:00:00Z",
                    session="one", meddelande="a"*64)
        with patch.object(va, "WORK", self.root):
            chat_collect.sync_explicit([dict(vote, citat="Godkänd?"), dict(vote, versioner={"film/v02": ["x"]})])
            self.assertEqual(va.version("film", 2)["granskning"]["status"], "utkast")
            chat_collect.sync_explicit([vote])
            self.assertEqual(va.beslut(va.version("film", 2)["granskning"]), "godkänd")
            va.satt_status("film", 2, "utkast", av="Jonas")
            chat_collect.sync_explicit([vote])
            self.assertIsNone(va.beslut(va.version("film", 2)["granskning"]))

    def test_owner_decision_and_legacy(self):
        g = {"status": "underkänd", "kommentarer": [{"av": "Claude"}]}
        self.assertIsNone(va.beslut(g))
        self.assertEqual(va.beslut(dict(g, status_av="Jonas")), "underkänd")
        self.assertIsNone(va.beslut(dict(g, status_av="Claude")))
        self.assertTrue(va.nollstalld({"status": "utkast", "status_datum": "2026"}))

    def test_business_compares_only_like_for_like(self):
        rows = [dict(ad="A", format="video", vis=4000, v3=800, kr=1000, kv=10, kop=20, varde=5000),
                dict(ad="B", format="video", vis=4000, v3=400, kr=1000, kv=200, kop=40, varde=2000),
                dict(ad="C", format="bild", vis=500, v3=2000, kr=1000, kv=50, kop=0)]
        for row in rows:
            row.update(mal="försäljning", malgrupp="ny", kopvag="direkt")
        with patch.object(resultat, "UT", self.root / "out.json"), patch.object(resultat, "idea_for", side_effect=lambda n, _: n):
            data = resultat.berakna({"period": dict(sasong="host", rows=rows, fran="a", till="b")})
        total = data["konto"]["totalt"]
        self.assertEqual(total["stannar_pct"], 15)
        self.assertIsNone(total["roas"])
        self.assertEqual(total["felmarkta"], 1)
        self.assertGreater(resultat.vikt(data, "A", "host", "försäljning", "ny", "direkt"), 1)
        self.assertEqual(resultat.vikt(data, "A", "host", "försäljning", "ny", "portal"), 1)
        self.assertEqual(resultat.vikt(data, "A", "host", "försäljning", "ny", "direkt", "bild"), 1)
        self.assertEqual(resultat.faktor({"index": .1}), 1)
        group = data["grupper"]["host"][0]
        self.assertLess(resultat.faktor(dict(group, mal="köp")), 1)
        group["egen"]["kop_totalt"] = 2
        self.assertEqual(resultat.faktor(group), 1)

    def test_timing_and_unmatched_audio(self):
        x = np.zeros(48000)
        x[28800:30000] = .5
        sounds = filmrorelse.onsets(x, 24000)
        self.assertEqual(filmrorelse.pairs([1], sounds), [(1, 200)])
        self.assertEqual(filmrorelse.pairs([1.3], sounds), [(1.3, -100)])
        self.assertFalse(filmrorelse.pairs([1, 1.15], sounds))
        self.assertFalse(filmrorelse.pairs([1], []))

    def test_anonymous_tracking_and_disappearance(self):
        frames = np.zeros((32, 90, 160), dtype="u1")
        for i in range(23):
            frames[i, 30:42, 20+3*i:32+3*i] = 220
        rows, _ = filmrorelse.track(frames)
        self.assertTrue(any("spåret upphör mitt i bild" in r["risk"] for r in rows))
        self.assertFalse(filmrorelse.track(frames*0)[0])

    def test_photo_search_deduplicates_but_keeps_origin(self):
        a, b = self.root / "a.jpg", self.root / "b.jpg"
        Image.new("RGB", (240, 160), "blue").save(a)
        b.write_bytes(a.read_bytes())
        labels = self.root / "labels"
        labels.write_text(json.dumps(dict(fil=str(b), motljus=True, manniskor=2)), encoding="utf-8")
        data = {"mapp": str(self.root), "filer": [dict(fil=str(p), kategori="bana", typ="bild") for p in (a, b)]}
        db = photo_search.build(data, labels, self.root / "index.json")
        self.assertEqual(len(db["bilder"]), 1)
        hits = photo_search.rank(db["bilder"], "två personer i motljus med fri himmel för rubrik", "9:16")
        self.assertIn("fri_yta", hits[0]["träffar"])
        self.assertIn("motljus", hits[0]["träffar"])
        self.assertIn("himmel ej bekräftad", hits[0]["saknas"])

    def test_selection_and_result_bound_to_bytes(self):
        with patch.object(annonser, "WORK", self.root / "_annonser"):
            ads = []
            folder = annonser.mapp("omgang") / "sida/bilder"
            folder.mkdir(parents=True)
            for i, style in enumerate("AAAABBCDE", 1):
                (folder / f"{i}.jpg").touch()
                ads.append(dict(nr=i, fil=f"{i}.jpg", typ=style, status="ja", foretag="bolag"))
            own = self.root / "own.jpg"
            own.write_bytes(b"ad")
            annonser.utfall("omgang", 4, [own], "godkänd")
            with patch.object(annonser, "omgangar", return_value=[dict(omgang="omgang", annonser=ads)]):
                choices = annonser.urval("ja", 5)
            self.assertEqual({a["typ"] for a in choices}, set("ABCDE"))
            self.assertEqual(choices[0]["nr"], 4)
            own.write_bytes(b"replacement")
            self.assertEqual(annonser.utfall("omgang", 4), 0)

    def test_text_colour_and_edges(self):
        rgb = np.zeros((100, 160, 3), dtype="u1")
        for i in range(10, 141, 20):
            rgb[10:35, i:i+10] = (195, 40, 100)
            rgb[42:67, i:i+10] = (50, 180, 230)
        self.assertEqual(filmtext.pixel_gap(rgb, (1, 5, 159, 39), (1, 39, 159, 72)), 7)
        self.assertIsNone(filmtext.pixel_gap(rgb*0, (1, 5, 159, 39), (1, 39, 159, 72)))
        upper = np.zeros((25, 50), bool)
        upper[6, 0] = True
        self.assertEqual(luft(upper, upper[:, ::-1]), (None, None))
