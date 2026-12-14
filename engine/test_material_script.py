"""scripts/material.py – sortering av inkorgen och länklistan i REKLAMMATERIAL (inga nätanrop)."""
import contextlib
import importlib
import io
import sys
import tempfile
from pathlib import Path

from django.test import SimpleTestCase

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))


class MaterialScriptTests(SimpleTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.mat = Path(self.tmp.name)
        self.m = importlib.import_module("material")
        self.orig = (self.m.MAT, self.m.UT)
        self.m.MAT, self.m.UT = self.mat, self.mat / "_ut"
        (self.mat / "02 Golfbanor" / "Klubbar scrape (arkiv)" / "Bro Hof Slott").mkdir(parents=True)
        (self.mat / "06 Inspiration").mkdir(parents=True)
        (self.mat / "00 Släng in här").mkdir(parents=True)

    def tearDown(self):
        self.m.MAT, self.m.UT = self.orig
        self.tmp.cleanup()

    def test_gissa_sorterar_pa_filnamn_och_lamnar_osakra_bilder(self):
        klubbar = self.m.kanda_klubbar()
        fall = {
            "Epassi_logo.svg": "01 Loggor/Portaler",
            "golfkuponger-logga.png": "01 Loggor/Golfkuponger",
            "bro-hof-slott drone 2.jpg": "02 Golfbanor/Bro Hof Slott",
            "klipp1.mov": "04 Klipp",
            "titleist boll.png": "05 Bilder/Golfprylar",
            "inspo.txt": "06 Inspiration/dokument",
            "putt-klonk.wav": "07 Ljud/Effekter",
            "IMG_2041.jpg": None,
        }
        for namn, mal in fall.items():
            self.assertEqual(self.m.gissa(Path(namn), klubbar)[0], mal, namn)

    def test_sortera_flyttar_och_for_in_lankar(self):
        ink = self.mat / "00 Släng in här"
        (ink / "lista.txt").write_text("se https://www.youtube.com/watch?v=abcdefghijk nu", encoding="utf-8")
        (ink / "Epassi_logo.svg").write_text("<svg/>", encoding="utf-8")
        (ink / "IMG_1.jpg").write_bytes(b"x")
        with contextlib.redirect_stdout(io.StringIO()):
            self.m.sortera(flytta=True)
        self.assertTrue((self.mat / "01 Loggor/Portaler/Epassi_logo.svg").exists())
        self.assertTrue((ink / "IMG_1.jpg").exists())  # osäker – ligger kvar
        self.assertIn("watch?v=abcdefghijk", (self.mat / "06 Inspiration/länkar.txt").read_text(encoding="utf-8"))

    def test_lanklistan_skiljer_jonas_egna_fran_referensbanken(self):
        (self.mat / "06 Inspiration" / "länkar.txt").write_text(
            "# exempel https://x.se\nhttps://www.youtube.com/watch?v=o4rRBR5gD-A # tänkt till farsdag\n"
            "# ===== Redan hämtade och analyserade =====\nhttps://www.instagram.com/reel/DeKwHHlPu0i/   # Reel\n",
            encoding="utf-8")
        lankar = self.m.las_lankar()
        self.assertEqual([(x["egen"], x["kommentar"]) for x in lankar], [(True, "tänkt till farsdag"), (False, "Reel")])
        self.assertEqual(self.m.lank_id(lankar[0]["lank"]), "o4rRBR5gD-A")
        self.assertEqual(self.m.lank_id(lankar[1]["lank"]), "DeKwHHlPu0i")

    def test_lang_ljudfil_sorteras_som_musik_och_ljud_syns_i_index(self):
        ink = self.mat / "00 Släng in här"
        (ink / "slinga.mp3").write_bytes(b"0" * 2_100_000)
        (ink / "klonk.wav").write_bytes(b"0" * 100)
        with contextlib.redirect_stdout(io.StringIO()):
            self.m.sortera(flytta=True)
            data = self.m.index(tyst=True)
        self.assertTrue((self.mat / "07 Ljud/Musik/slinga.mp3").exists())
        self.assertTrue((self.mat / "07 Ljud/Effekter/klonk.wav").exists())
        self.assertEqual({f["kategori"] for f in data["filer"] if f["typ"] == "ljud"}, {"ljud"})
        self.assertIn("## Ljud (2)", (self.mat / "_ut" / "MATERIAL.md").read_text(encoding="utf-8"))
