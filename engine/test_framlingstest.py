"""Främlingstestet på storyboarden (engine/framlingstest.py) och stil ur flera filmer (scripts/stil.py)."""
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from unittest import mock

from django.test import SimpleTestCase
from PIL import Image

from . import framlingstest as ft

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import stil  # noqa: E402

BOARD = {"titel": "HEMLIG TITEL", "sammanfattning": "Golfaren hinner inte.", "scener": [
    {"tid": [0, 2], "titel": "Krok", "text": "KVAR {PÅ KONTOT?}", "i_bild": "En boll"},
    {"tid": [2, 5], "titel": "Mer"}, {"tid": [5, 8], "titel": "Slut"}]}


def _svar(**a):
    if a["schema"] is ft.Framling:
        return ft.Framling(handlar_om="Städning.", blicken="Bollen", undrar="inget", otydligt="allt", utan_text="En boll"), {}
    return ft.Dom(forstod=False, nyfiken=False, glapp="Golfen syns inte.", forslag="Visa banan."), {}


class FramlingstestTest(SimpleTestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.bild = self.tmp / "avslojande-namn.png"
        Image.new("RGB", (90, 160), "green").save(self.bild)
        self.cache = self.tmp / "ut" / "f.json"

    def test_framlingen_far_aldrig_malet_och_svaret_sparas(self):
        with mock.patch.dict(os.environ, {"OPENROUTER_API_KEY": "x", "GK_AI_GRANSKNING": "1"}), \
                mock.patch("engine.openrouter.structured_analysis", side_effect=_svar) as anrop:
            data = ft.testa(BOARD, [self.bild] * 3, self.cache)
            ft.testa(BOARD, [self.bild] * 3, self.cache)
        self.assertEqual(anrop.call_count, 2)   # främling + domare, sedan ur cachen
        kall = anrop.call_args_list[0].kwargs
        self.assertEqual(len(kall["images"]), 2)   # bara scenerna som börjar under de första tre sekunderna
        sant = json.dumps(kall["payload"], ensure_ascii=False)
        self.assertIn("KVAR PÅ KONTOT?", sant)
        for hemligt in ("HEMLIG", "hinner", "Krok", "avslojande"):
            self.assertNotIn(hemligt, sant + kall["system"])
        _, niva, text = ft.rad(data)
        self.assertEqual(niva, "varning")
        self.assertIn("Städning", text)

    def test_utan_bild_eller_ai_blir_det_aldrig_godkant(self):
        self.assertEqual(ft.testa(BOARD, [None] * 3, self.cache)["status"], "ej kontrollerat")
        with mock.patch.dict(os.environ, {"GK_AI_GRANSKNING": "0"}):
            data = ft.testa(BOARD, [self.bild] * 3, self.cache)
        self.assertIn("inte kontrollerat", ft.rad(data)[2])
        self.assertFalse(self.cache.exists())


class StilTest(SimpleTestCase):
    def test_skiljer_stil_fran_enstaka_pahitt(self):
        def film(namn, langd, *drag):
            return {"film": namn, "granskad": True, "roller": ["hook"], "drag": set(drag), "berattelse": set(), "steg": [],
                    "tal": {k: None for k, _ in stil.TAL} | {"langd": langd, "bpm": langd ** 2}}
        filmer = [film("a", 10, "har röst"), film("b", 11, "har röst"), film("c", 40, "klippt på takten")]
        ater, enstaka, tal = stil.gemensamt(filmer)
        self.assertEqual(ater, [("har röst", 2)])
        self.assertEqual(enstaka, [("klippt på takten", 1)])
        self.assertEqual(tal["langd"], (11, 2))
        self.assertNotIn("klipp_per_min", tal)

    def test_ogranskade_filmer_raknas_inte_som_att_de_saknar_krok(self):
        tom = {"drag": set(), "tal": {k: None for k, _ in stil.TAL}}
        filmer = [{**tom, "granskad": g, "berattelse": {"har krok"} if g else set()} for g in (True, True, False, False)]
        self.assertEqual(stil.gemensamt(filmer)[0], [("har krok", 2)])
        self.assertEqual(stil.gemensamt(filmer[1:])[:2], ([], []))   # en enda granskad film går inte att jämföra
