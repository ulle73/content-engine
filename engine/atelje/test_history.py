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
        local.save(d / "meta.json", {"filer": [{"sha256": str(nr)}], "titel": "Ändring"})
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
