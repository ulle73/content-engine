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

from . import filmgranskare, filmmatning, filmprov
from scripts import filmblindtest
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


def _svar(**args):
    fixes = [{"tid": "0–3", "fix": "Lägg in rörelse."}]
    if args["schema"] is filmprov.Kreativ:
        return filmprov.Kreativ(drag=dict(dramaturgi=3, humor=None, originalitet=3, typografi=4,
                                         tajming=4, effekter=None, samspel=3),
                                budskap="Golf", krok="Grönt", berattelse="Stilla", trovardighet="Ok",
                                ljud="Ljud", tveksamt=[], rattningar=fixes, beslut="godkänd", motiv="Tydlig"), {}
    return filmgranskare.FilmGranskning(summary="Inget händer.", jonas_gissning="underkänd",
                                        jonas_varfor="Död tid", upprepade_fel=["Död tid"], rattat=[],
                                        oklart=[], rattningar=fixes), {"model": "m"}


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
        source = "# Jonas smak\n- Gröna rubriker\n<!-- ANNONSVAL START -->\n- Gröna annonser"
        with mock.patch.object(filmgranskare, "_smakfil", return_value=source):
            u = filmgranskare.underlag(v2)
        self.assertNotIn("Gröna annonser", u["facit"])
        self.assertEqual(u["storyboard"]["titel"], "Gröna")
        self.assertEqual(u["tidigare_versioner"][0]["kommentarer"], ["För mörkt"])
        self.assertEqual(u["tidigare_versioner"][0]["status"], "underkänd")
        self.assertIn("Jonas smak", u["facit"])

    def test_gammal_version_anvander_inte_ny_smakfil(self):
        smak = self.tmp / "smak.md"
        smak.write_text("- Hemligt facit", encoding="utf8")
        meta = {"datum": "2020-01-01T10:00:00+01:00", "git": "123abcd"}
        with mock.patch.object(filmgranskare, "SMAK", smak), \
                mock.patch("subprocess.check_output", return_value=b"- Gammalt exempel") as git:
            self.assertEqual(filmgranskare._smakfil(meta), "- Gammalt exempel")
            self.assertIn("123abcd:library/smak/jonas.md", git.call_args.args[0])
            self.assertEqual(filmgranskare._smakfil({}), "")

    def test_matningar_kan_skilja_luft_fran_overlapp_och_avsta(self):
        rgb = np.zeros((80, 90, 3), dtype="u1")
        rgb[5:30] = rgb[37:68] = (210, 170, 45)
        args = ((0, 5, 90, 30), (0, 37, 90, 68))
        self.assertEqual(filmmatning._gold_gap(rgb, *args), 7)
        rgb[30:37] = (210, 170, 45)
        self.assertEqual(filmmatning._gold_gap(rgb, *args), 0)
        self.assertIsNone(filmmatning._gold_gap(rgb*0, *args))

    def test_tickprofil_skiller_volym_fran_efterklang(self):
        sr = filmmatning.SR
        ref = np.random.default_rng(42).normal(size=6*sr)
        mix = ref.copy() * .2
        self.assertEqual(filmmatning.tickprofil(mix, ref), (24, 0.0))
        for i in range(24):
            pos = round((.6047 + .19919*i)*sr)
            mix[pos+360:pos+930] *= 2
        self.assertEqual(filmmatning.tickprofil(mix, ref), (24, 6.0))
        self.assertIsNone(filmmatning.tickprofil(np.zeros(sr), ref))

    def test_historik_kraver_tidigare_svar_och_hanterar_tidszoner(self):
        g = {"status": "underkänd", "status_datum": "2026-01-01T12:00:00+01:00"}
        with mock.patch.object(filmblindtest, "beslut", return_value=g):
            for time, n in [("10:59:59", 1), ("11:00:00", 0), ("11:00:01", 0)]:
                pred = {"beslut": "osäker", "created_at": "2026-01-01T" + time + "+00:00"}
                data = filmblindtest.utvardera({self.tmp: pred}, historik=True)
                self.assertEqual(data["antal"], n)
                self.assertEqual(data["osäkra"], n)
                self.assertEqual(data["missade_omtag"], 0)

    def test_uppfoljning_haller_isar_bedomningarna(self):
        v1, _ = self._versioner()
        data = {"status": "done", "created_at": "2020-01-01T10:00:00+01:00",
                "kreativt_beslut": "godkänd", "jonas_gissning": "underkänd", "filmprofil": {"prognos": "underkänd"}}
        (v1 / "ai-granskning.json").write_text(json.dumps(data), encoding="utf8")
        res = filmblindtest.folj_upp(self.work)
        self.assertEqual(res["utan_facit"]["missade_omtag"], 1)
        self.assertEqual(res["mot_uppdraget"]["rätt"], 1)
        self.assertEqual(res["filmprofil"]["rätt"], 1)

    def test_utan_nyckel_hoppas_over_och_sparas(self):
        _, v2 = self._versioner()
        with mock.patch.dict("os.environ", {"OPENROUTER_API_KEY": ""}):
            res = filmgranskare.granska(v2)
        self.assertEqual(res["status"], "skipped")
        self.assertTrue((v2 / "ai-granskning.json").is_file())

    def test_granskning_sparas_och_visas(self):
        _, v2 = self._versioner()
        with mock.patch.dict("os.environ", {"OPENROUTER_API_KEY": "x", "GK_AI_GRANSKNING": "1"}), \
                mock.patch("engine.openrouter.structured_analysis", side_effect=_svar) as sa:
            res = filmgranskare.granska(v2)
        self.assertEqual(res["status"], "done")
        self.assertEqual(res["jonas_gissning"], "underkänd")
        self.assertTrue(sa.call_args.kwargs.get("videos"))
        self.assertIn("Lägg in rörelse", filmgranskare.rad(res))
        self.assertEqual(va.version("film-a", 2)["ai"]["kreativt_beslut"], "godkänd")
        self.assertNotIn("score", res)
        self.assertIsNone(res["format"][0]["kreativ"]["ljud"])
        self.assertIsNone(res["format"][0]["kreativ"]["drag"]["samspel"])
        self.assertNotIn("fel", res["filmprofil"])
        self.assertEqual(res["filmprofil"]["prognos"], "osäker")
        blind, taste = [x.kwargs for x in sa.call_args_list]
        self.assertEqual(set(blind["payload"]), {"sekunder", "ljudspar"})
        self.assertNotIn("Jonas", blind["system"])
        self.assertIn("För mörkt", str(taste["payload"]))
        self.assertNotIn("kreativ", taste["payload"])
        (v2.parent / "v01" / "ai-granskning.json").write_text(
            json.dumps({"score": 4, "status": "done"}), encoding="utf-8")
        user = get_user_model().objects.create_user("jonas", password="x")
        self.client.force_login(user)
        r = self.client.get("/versioner/film-a/")
        self.assertContains(r, "AI-granskning 4/10")
        self.assertContains(r, "Död tid")
        self.assertContains(r, "Kreativt omdöme utan facit")
        self.assertContains(r, "Preliminär smakprognos · osäker")
        self.assertContains(r, "Ej bedömt")

    def test_frys_bestallning_uteslut_senare_och_agent(self):
        v1, v2 = self._versioner()
        (v1.parent.parent / "film.json").write_text("{}", encoding="utf8")
        va.kommentera("film-a", 2, "FACIT")
        va.kommentera("film-a", 1, "GISSNING", av="Claude")
        g = json.loads((v1 / "granskning.json").read_text("utf8"))
        g["kommentarer"].append({"av": "Jonas", "text": "SENT", "datum": "2099-01-01T00:00:00+01:00"})
        (v1 / "granskning.json").write_text(json.dumps(g), encoding="utf8")
        self.assertEqual(filmgranskare.underlag(v1)["tidigare_versioner"], [])
        u = filmgranskare.underlag(v2)
        self.assertEqual(u["storyboard"]["titel"], "Gröna")
        self.assertEqual(u["tidigare_versioner"], [{"version": "v01", "status": None, "kommentarer": ["För mörkt"]}])
        self.assertNotIn("FACIT", str(u))
        self.assertIsNone(filmblindtest.beslut(v1))

    def test_blindtest_laser_inte_facit_eller_filnamn(self):
        v1, _ = self._versioner()
        with mock.patch.object(filmblindtest, "beslut", side_effect=AssertionError), \
                mock.patch("engine.openrouter.structured_analysis", side_effect=_svar) as call:
            pred = filmblindtest.blind(v1)
        self.assertEqual(pred["beslut"], "godkänd")
        self.assertNotIn("film-a", str(call.call_args))
        self.assertEqual(filmblindtest.utvardera({v1: pred})["missade_omtag"], 1)
        self.assertEqual(filmblindtest.utvardera({v1: pred}, historik=True)["antal"], 0)

    def test_varje_format_alla_fel_och_delvis_bortfall(self):
        path = self.work / "film-a/resultat"
        files = [_gor_video(path / "a-9x16.mp4"), _gor_video(path / "a-4x5.mp4")]
        v2 = Path(va.spara("film-a", files)["mapp"])
        (v2 / "film-4x5.mp4").chmod(0o666)
        (v2 / "film-4x5.mp4").unlink()
        path = v2 / "qa/film-4x5"
        path.mkdir(parents=True)
        rows = [["varning", "Kontrast: test", str(i)] for i in range(40)] + [["fel", "Sent fel", "8 s"]]
        (path / "qa-video.json").write_text(json.dumps({"resultat": rows}), encoding="utf8")
        with mock.patch.dict("os.environ", {"OPENROUTER_API_KEY": "x", "GK_AI_GRANSKNING": "1"}), \
                mock.patch("engine.openrouter.structured_analysis", side_effect=_svar):
            res = filmgranskare.granska(v2)
        self.assertEqual(res["status"], "partial")
        self.assertEqual(res["kreativt_beslut"], "osäker")
        self.assertEqual(res["antal_fel"], 1)
        self.assertIn("4x5 · Sent fel", res["summary"])
        self.assertEqual(res["format"][1]["qa"]["varningar"][0]["antal"], 40)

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
