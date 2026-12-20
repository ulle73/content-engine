"""Synthetic fixtures only. No actual archive, API or generated videos."""

import tempfile
from pathlib import Path
from unittest.mock import patch

import numpy as np
from django.test import SimpleTestCase

from engine import filmprov

from . import creative, film_features, local


def scores(value):
    return {k: value for k in creative.NAMES}


class CreativeTests(SimpleTestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        env = patch.multiple(local.va, WORK=Path(temp.name) / "work", REPO=Path(temp.name))
        env.start()
        self.addCleanup(env.stop)
        self.samples = []
        for n in range(10):
            key = str(n) * 64
            self.samples.append(dict(film=str(n), hashes=[key], y=n % 2, version="v01"))
            film_features.store(key, dict(version=filmprov.VERSION, drag=scores(5 if n % 2 else 1)))

    def test_blind_features_are_the_only_input(self):
        model = creative.fit(creative.examples(self.samples))
        self.assertEqual(model.n_features_in_, 7)
        self.assertTrue(creative.report(self.samples)["blindtest"]["aktiv"])
        for row in self.samples:
            row.update(version="hemligt", x=[99] * 5, text="underkänd", beslut="godkänd")
        np.testing.assert_array_equal(model.coef_, creative.fit(creative.examples(self.samples)).coef_)
        self.assertEqual(creative.vector(dict(scores(1), humor=None, samspel=None)).tolist(), [-1, 0, -1, -1, -1, -1, 0])

    def test_project_holdout_before_training_and_activation(self):
        original = creative.forecast(self.samples, "1", [], [scores(5)])
        self.assertEqual(original["prognos"], "godkänd")
        self.samples[1]["y"] = 0
        self.samples.extend([dict(self.samples[1], version="v02")] * 8)
        self.assertEqual(original, creative.forecast(self.samples, "1", [], [scores(5)]))
        self.assertEqual(original, creative.forecast(self.samples, "ny", ["1" * 64], [scores(5)]))

    def test_leave_two_out_excludes_all_versions_and_transitive_links(self):
        self.samples[1]["relaterade"] = ["1", "3"]
        self.samples[5]["hashes"] = ["3" * 64]
        self.samples.append(dict(self.samples[1], version="v02"))
        rows = creative.examples(self.samples)
        pairs = []
        real_fit = creative.fit

        def check(train):
            pairs.append({r["film"] for r in train})
            return real_fit(train)

        with patch.object(creative, "fit", side_effect=check):
            result = creative.validate(rows)
        self.assertTrue(result["aktiv"])
        self.assertIn({"2", "4", "6", "7", "8", "9"}, pairs)
        for group in pairs:
            self.assertIn(len(group & {"1", "3", "5"}), (0, 3))
        self.assertEqual(result["andel"], 1.0)
        self.assertGreater(result["jämförelser"], result["projektpar"])

    def test_abstain_on_missing_or_stale_features_and_weak_signal(self):
        self.samples[0]["hashes"].append("a" * 64)
        local.save(film_features.location("1" * 64), {"version": "old", "sha256": "1" * 64, "drag": scores(5)})
        local.save(film_features.location("2" * 64), {"version": filmprov.VERSION, "sha256": "2" * 64, "drag": scores(6)})
        self.assertEqual(creative.report(self.samples)["saknas"], 3)
        for n in range(10):
            film_features.store(str(n) * 64, dict(version=filmprov.VERSION, drag=scores(3)))
        self.assertFalse(creative.report(self.samples)["blindtest"]["aktiv"])
        self.assertEqual(creative.forecast(self.samples, "ny", [], [scores(5)])["prognos"], "osäker")

    def test_only_the_clip_and_technical_fields_reach_the_api(self):
        dummy = filmprov.Kreativ(drag=scores(4), budskap="", krok="", berattelse="", trovardighet="",
                                ljud="musik", tveksamt=[], rattningar=[], beslut="godkänd", motiv="")
        with patch("engine.openrouter.structured_analysis", return_value=(dummy, {})) as api:
            data = filmprov.bedom("data:video/mp4;base64,abc", dict(sekunder=10, ljudspar=False, facit="ja"))
        self.assertEqual(api.call_args.kwargs["payload"], {"sekunder": 10, "ljudspar": False})
        self.assertNotIn("facit", str(api.call_args.kwargs))
        self.assertIsNone(data["drag"]["samspel"])

    def test_backfill_has_a_hard_limit_and_reuses_cached_features(self):
        items = []
        for n in range(2):
            folder = local.va.WORK / str(n) / "versioner" / "v01"
            folder.mkdir(parents=True)
            local.save(folder / "meta.json", {"filer": [dict(namn="film.mp4", sha256=str(n) * 64)]})
            film_features.location(str(n) * 64).unlink()
            items.append(self.samples[n])
        result = dict(version=filmprov.VERSION, drag=scores(5))
        with (patch.object(local.va, "sha256", side_effect=lambda p: p.parents[2].name * 64),
              patch.object(filmprov, "provkopia", return_value=("video", {})),
              patch.object(filmprov, "bedom", return_value=result) as api,
              patch("engine.filmgranskare.enabled", return_value=True)):
            self.assertEqual(len(film_features.backfill(items, 1)), 1)
            self.assertEqual(len(film_features.backfill(items, 2)), 1)
            self.assertEqual(film_features.backfill(items, 2), [])
            self.assertEqual(api.call_count, 2)
