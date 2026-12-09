"""QA på färdig film (scripts/qa_video.py), AI-granskningen av versioner (engine/filmgranskare.py) och Jonas omdömen
per biblioteksobjekt (library/tools/omdomen.py)."""
import json
import shutil
import sys
import tempfile
from pathlib import Path
from unittest import mock

import numpy as np
from django.contrib.auth import get_user_model
from django.test import TestCase

from . import filmgranskare
from . import versionsarkiv as va
from .test_versioner import _gor_video

ROT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROT / "scripts"))
sys.path.insert(0, str(ROT / "library" / "tools"))
import omdomen  # noqa: E402
import qa_video  # noqa: E402


class QaVideoTest(TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_zoner_kommer_ur_safezones_och_ar_symmetriska(self):
        z = qa_video.zoner("9:16")
        self.assertEqual((z["top"], z["bottom"]), (0.14, 0.35))
        self.assertEqual(z["left"], z["right"])   # aldrig asymmetriskt igen (65 px gav text 43 px snett)
        self.assertEqual(qa_video.format_for(1080, 1920), "9:16")
        self.assertEqual(qa_video.format_for(1080, 1350), "4:5")

    def test_kontrast(self):
        img = np.full((40, 200, 3), 255, dtype=np.uint8)
        img[15:25, 20:180] = 0
        self.assertGreater(qa_video.kontrast(img, (0, 0, 200, 40)), 15)
        gra = np.full((40, 200, 3), 120, dtype=np.uint8)
        gra[15:25, 20:180] = 140
        self.assertLess(qa_video.kontrast(gra, (0, 0, 200, 40)), 1.5)

    def test_kor_utan_ocr_hittar_stillbild_och_skriver_rapport(self):
        film = _gor_video(self.tmp / "still.mp4", "green", sek=3.5)
        with mock.patch.object(qa_video, "_ocr_motor", return_value=None):
            data = qa_video.kor(film, self.tmp / "ut")
        rubriker = [r[1] for r in data["resultat"]]
        self.assertIn("Filmen spelar – avkodas utan fel", rubriker)
        self.assertTrue(any("Stillastående" in r for r in rubriker))
        self.assertTrue(any("Textkontroll hoppades över" in r for r in rubriker))
        self.assertEqual(data["fel"], 0)
        self.assertTrue((self.tmp / "ut" / "QA-video.md").is_file())
        self.assertEqual(json.loads((self.tmp / "ut" / "qa-video.json").read_text(encoding="utf-8"))["format"], "9:16")

    def test_avstangda_kontroller_ur_film_json(self):
        (self.tmp / "film.json").write_text('{"qa_av": ["centrering"]}', encoding="utf-8")
        self.assertEqual(qa_video.avstangda(self.tmp / "film.json"), {"centrering"})


def _svar(**extra):
    s = {"score": 6, "note": "ok"}
    data = {"observations": "Grön bild.", "score": 4, "summary": "Inget händer.", "jonas_gissning": "underkänd",
            "jonas_varfor": "Död tid, som i Golfare i stad.", "mot_bestallningen": s, "krok": s, "lasbarhet": s,
            "rorelse": s, "material": s, "ljud": s, "upprepade_fel": ["Död tid"],
            "rattningar": [{"tid": "0–3", "fix": "Lägg in rörelse."}]}
    data.update(extra)
    return filmgranskare.FilmGranskning(**data)


class FilmgranskareTest(TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.work = self.tmp / "work"
        (self.work / "film-a" / "resultat").mkdir(parents=True)
        (self.work / "film-a" / "film.json").write_text(
            json.dumps({"storyboard": {"titel": "Gröna"}, "qa_av": []}), encoding="utf-8")
        self.p = mock.patch.object(va, "WORK", self.work)
        self.p.start()

    def tearDown(self):
        self.p.stop()
        for f in self.tmp.rglob("*"):
            try:
                f.chmod(0o666)
            except OSError:
                pass
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _versioner(self):
        v1 = va.spara("film-a", [_gor_video(self.work / "film-a" / "resultat" / "a-9x16.mp4", "red")], andring="röd")
        va.kommentera("film-a", 1, "För mörkt", tid=1.0)
        va.satt_status("film-a", 1, "underkänd")
        v2 = va.spara("film-a", [_gor_video(self.work / "film-a" / "resultat" / "a-9x16.mp4", "green")], andring="grön")
        return Path(v1["mapp"]), Path(v2["mapp"])

    def test_underlag_har_storyboard_och_tidigare_kommentarer(self):
        _, v2 = self._versioner()
        u = filmgranskare.underlag(v2)
        self.assertEqual(u["storyboard"]["titel"], "Gröna")
        self.assertEqual(u["tidigare_versioner"][0]["kommentarer"], ["För mörkt"])
        self.assertEqual(u["tidigare_versioner"][0]["status"], "underkänd")
        self.assertIn("Jonas smak", u["facit"])

    def test_utan_nyckel_hoppas_over_och_sparas(self):
        _, v2 = self._versioner()
        with mock.patch.dict("os.environ", {"OPENROUTER_API_KEY": ""}):
            res = filmgranskare.granska(v2)
        self.assertEqual(res["status"], "skipped")
        self.assertTrue((v2 / "ai-granskning.json").is_file())

    def test_granskning_sparas_och_visas(self):
        _, v2 = self._versioner()
        with mock.patch.dict("os.environ", {"OPENROUTER_API_KEY": "x", "GK_AI_GRANSKNING": "1"}), \
                mock.patch("engine.openrouter.structured_analysis", return_value=(_svar(), {"model": "m"})) as sa:
            res = filmgranskare.granska(v2)
        self.assertEqual(res["status"], "done")
        self.assertEqual(res["jonas_gissning"], "underkänd")
        self.assertTrue(sa.call_args.kwargs.get("videos"))
        self.assertIn("Lägg in rörelse", filmgranskare.rad(res))
        self.assertEqual(va.version("film-a", 2)["ai"]["score"], 4)
        user = get_user_model().objects.create_user("jonas", password="x")
        self.client.force_login(user)
        r = self.client.get("/versioner/film-a/")
        self.assertContains(r, "AI-granskning 4/10")
        self.assertContains(r, "Död tid")

    def test_fel_stoppar_aldrig(self):
        _, v2 = self._versioner()
        with mock.patch.dict("os.environ", {"OPENROUTER_API_KEY": "x"}), \
                mock.patch("engine.openrouter.structured_analysis", side_effect=RuntimeError("nere")):
            self.assertEqual(filmgranskare.granska(v2)["status"], "failed")


class OmdomenTest(TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_faktor(self):
        self.assertEqual(omdomen.faktor(None), 1.0)
        self.assertGreater(omdomen.faktor({"godkand": ["a"], "underkand": []}), 1.0)
        self.assertLess(omdomen.faktor({"godkand": [], "underkand": ["a", "b"]}), 1.0)
        self.assertEqual(omdomen.faktor({"godkand": list("abcdefgh"), "underkand": []}), 2.0)

    def test_filmstatus_ur_filmer_md_och_granskning(self):
        (self.tmp / "film-x" / "versioner" / "v01").mkdir(parents=True)
        (self.tmp / "FILMER.md").write_text(
            "| Film | Mapp | Fil | Status |\n|---|---|---|---|\n"
            "| A | `film-a/` | x | ✅ godkänd |\n| B | `film-b/` | x | ❌ underkänd 2026-12-02 |\n"
            "| X | `film-x/` | x | ⏳ väntar |\n", encoding="utf-8")
        (self.tmp / "film-x" / "versioner" / "v01" / "granskning.json").write_text('{"status": "godkänd"}', encoding="utf-8")
        with mock.patch.object(omdomen, "WORK", self.tmp):
            s = omdomen.filmstatus()
        self.assertEqual(s, {"film-a": "godkänd", "film-b": "underkänd", "film-x": "godkänd"})
