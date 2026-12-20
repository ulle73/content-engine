"""Local training without the owner's files, external calls or media generation."""

import tempfile
from pathlib import Path
from unittest.mock import patch

from django.test import SimpleTestCase

from . import history, local, taste


class HistoryTests(SimpleTestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        env = patch.multiple(local.va, WORK=self.root / "work", REPO=self.root)
        env.start()
        self.addCleanup(env.stop)
        self.library = self.root / "library"
        self.notes = self.library / "smak" / "jonas.md"
        self.notes.parent.mkdir(parents=True)
        self.notes.write_text("- En grön keps\n<!-- ANNONSVAL START -->\n- JA 1\n", encoding="utf-8")

    def version(self, nr, status="utkast", by=None):
        d = local.va.WORK / "film" / "versioner" / f"v{nr:02d}"
        d.mkdir(parents=True)
        local.save(d / "meta.json", {"filer": [{"sha256": str(nr), "namn": "film.mp4"}], "titel": "Ändring"})
        comments = [{"av": by, "text": "Texten är bra"}] if by else []
        local.save(d / "granskning.json", {"status": status, "kommentarer": comments})
        return d

    def test_decisions_not_drafts_or_qa(self):
        self.version(1, "godkänd")
        self.version(2, "underkänd", "Claude")
        self.version(3, by="Jonas")
        self.version(4, "underkänd", "Jonas")
        self.version(5)
        self.version(6)
        with (
            patch.object(history, "approved_files", return_value=[(("film", "5"), "ok")]),
            patch.object(history, "measure_file", return_value=[1] * 5),
        ):
            p = history.profile()
        self.assertEqual(p["filmer"]["direkta"], 2)
        self.assertEqual(p["filmer"]["filmregister"], 1)
        self.assertEqual(p["filmer"]["uppmätta"], 3)
        self.assertEqual(p["kända"], ["film/v01", "film/v03", "film/v04", "film/v05"])
        self.assertEqual(p["anteckningar"], 1)
        self.assertEqual(taste.stats()["choices"], 0)
        self.assertEqual(p["filmer"]["vikt"], [0] * 5)

    def test_automatic_refresh_and_context(self):
        self.assertEqual(history.profile()["anteckningar"], 1)
        self.notes.write_text("- En grön keps\n- Tickljudet ska komma samtidigt som visaren rör sig.", encoding="utf-8")
        new = history.profile()
        self.assertEqual(new["anteckningar"], 2)
        self.assertIn("Tickljudet", history.relevant(new, "Hur ska tickljudet låta?")[0]["text"])

    def test_history_ranks_without_creating_votes(self):
        rows = [dict(x=[y, 0, 0], y=y, company=str(i), batch=str(i % 3)) for i in range(10) for y in (0, 1)]
        report = history.train(rows)
        self.assertEqual(report["company"], 1)
        self.assertEqual(report["batch"], 1)
        items = [dict(hash=str(n), features=[0] * 7 + [n] + [0] * 7) for n in (0, 1)]
        with patch.object(history, "profile", return_value={"annonser": report}):
            self.assertEqual(taste.rank(items)[0]["hash"], "1")
            self.assertEqual(taste.stats()["choices"], 0)
        self.assertEqual(history.train(rows[::2])["vikt"], [0] * 3)

    def test_reviewed_clips_do_not_count_as_blind_or_train_image_preferences(self):
        self.version(1, by="Jonas")
        items = [dict(hash=str(n), film="film", version=n, features=[n] + [0] * 14) for n in (1, 2)]
        pair = taste.pair(items)
        taste.vote(pair["id"], "a", items)
        self.assertEqual(taste.stats()["eligible"], 0)
        with taste.db() as conn:
            self.assertTrue(taste.learn(conn, video=True).any())
            self.assertFalse(taste.learn(conn).any())

    def test_film_excludes_current_project_and_balances_repeated_versions(self):
        samples = [dict(x=[i % 2] * 5, y=i % 2, film=str(i)) for i in range(4)]
        self.assertFalse(history.film_weights(samples, "2").any())
        w = history.film_weights(samples)
        self.assertTrue(w.any())
        self.assertAlmostEqual(w[0], history.film_weights(samples + [samples[0]] * 8)[0])

    def test_duplicate_conflicts_and_unmarked_ads_are_excluded(self):
        p = self.library / "annonser" / "omgangar" / "test.json"
        p.parent.mkdir(parents=True)
        local.save(
            p,
            {
                "annonser": [dict(status=s, avtryck="f" * 64) for s in ("ja", "nej", "sedd")]
                + [dict(status="utgallrad", avtryck="e" * 64)]
            },
        )
        rows, skipped = history.observations([p])
        self.assertFalse(rows)
        self.assertEqual(skipped, {"motstridiga": 1})

    def chat(self, nr, label="detalj", key="a"):
        return dict(
            program="Claude",
            roll="user",
            session="test",
            rad=1,
            meddelande=key * 64,
            versioner={f"film/v{n:02d}": [str(n)] for n in nr},
            typ=label,
            ämne="Rörelse",
            citat="Långsammare rotation",
        )

    def chat_profile(self, rows):
        local.save(local.root() / "chattomdomen.json", rows)
        with (
            patch.object(local.va, "sha256", side_effect=lambda p: str(int(p.parent.name[1:]))),
            patch.object(history, "measure_file", side_effect=lambda folder, item: [float(item["sha256"])] * 5),
        ):
            return history.profile()

    def test_chat_group_is_one_observation_and_details_are_context_only(self):
        for i in range(1, 4):
            self.version(i)
        self.assertEqual(history.profile()["filmer"]["uppmätta"], 0)
        both = self.chat([1, 2], "positiv med förbehåll")
        p = self.chat_profile([both, both, self.chat([3], key="b")])
        self.assertEqual(p["filmer"]["chattmeddelanden"], 2)
        self.assertEqual(p["filmer"]["chattversioner"], 3)
        self.assertEqual(p["filmer"]["chattdetaljer"], 1)
        self.assertEqual(len(p["mätningar"]), 1)
        self.assertEqual(p["mätningar"][0]["x"], [1.5] * 5)
        self.assertEqual(p["mätningar"][0]["vikt"], 0.5)
        self.assertIn("film/v03", p["kända"])
        self.assertIn("rotation", history.relevant(p, "rotation")[0]["text"])
        self.assertEqual(taste.stats()["choices"], 0)

    def test_chat_cannot_override_reviews_or_guess_changed_versions(self):
        self.version(1, "godkänd")
        self.version(2)
        self.version(3)
        stale = self.chat([2, 3], "positiv", "b")
        stale["versioner"]["film/v03"] = ["9"]
        ai = dict(self.chat([2], "negativ", "c"), roll="assistant")
        p = self.chat_profile([self.chat([1], "negativ"), stale, ai, self.chat([4], "positiv", "d")])
        self.assertEqual(p["filmer"]["ogiltiga_chattkopplingar"], 3)
        self.assertEqual(p["filmer"]["chattkonflikter"], 1)
        self.assertEqual(p["kända"], ["film/v01"])
        self.assertEqual([s["y"] for s in p["mätningar"]], [1])
        with patch.object(local.va, "sha256", return_value="changed"):
            local.save(local.root() / "chattomdomen.json", [self.chat([2])])
            self.assertEqual(history.profile()["filmer"]["ogiltiga_chattkopplingar"], 1)

    def test_conflicting_chat_verdicts_do_not_vote(self):
        self.version(1)
        p = self.chat_profile([self.chat([1], "positiv"), self.chat([1], "negativ", "b")])
        self.assertFalse(p["mätningar"])
        self.assertEqual(p["filmer"]["chattkonflikter"], 1)

    def test_shared_feedback_is_split_and_excluded_together(self):
        self.version(1)
        second = local.va.WORK / "other" / "versioner" / "v01"
        second.mkdir(parents=True)
        local.save(second / "meta.json", {"filer": [dict(namn="film.mp4", sha256="1")]})
        a = self.chat([1], "negativ")
        b = dict(a, versioner={"other/v01": ["1"]})
        p = self.chat_profile([a, b])
        self.assertEqual(p["filmer"]["chattmeddelanden"], 1)
        self.assertEqual([r["vikt"] for r in p["mätningar"]], [0.5, 0.5])
        self.assertEqual(p["mätningar"][0]["relaterade"], ["film", "other"])
        samples = [dict(x=[y] * 5, y=y, film=str(i)) for i, y in enumerate([1, 1, 1, 0, 0, 0])]
        samples[0]["relaterade"] = samples[1]["relaterade"] = ["0", "1"]
        self.assertEqual(history.film_test(samples)["projektpar"], 3)

    def test_historical_film_prior_needs_evidence_above_chance(self):
        samples = [dict(x=[y] * 5, y=y, film=str(i)) for i, y in enumerate([1, 1, 1, 0, 0, 0])]
        self.assertEqual(history.film_test(samples)["andel"], 1.0)
        self.assertFalse(history.film_test(samples[:5])["aktiv"])
        data = dict(filmer=dict(blindtest=dict(aktiv=False), vikt=[0.0] * 5), mätningar=samples)
        with taste.db() as conn:
            self.assertFalse(taste.learn(conn, items=[dict(film="new", version=1)], data=data).any())
            self.assertFalse(taste.learn(conn, video=True, data=data).any())
