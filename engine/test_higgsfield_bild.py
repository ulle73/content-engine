"""scripts/higgsfield_bild.py – anropets innehåll, statussvar och receptet bredvid bilden (inga nätanrop, inget betalt)."""
import importlib
import io
import json
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from django.test import SimpleTestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
hb = importlib.import_module("higgsfield_bild")


class HiggsfieldBildTests(SimpleTestCase):
    def test_body_foljer_modellen(self):
        b = hb.bygg_body(hb.ALIAS["seedream"], "sko", ["https://x/1.jpg"], "3:2", "2K")
        self.assertEqual(b, {"prompt": "sko", "image_urls": ["https://x/1.jpg"], "aspect_ratio": "3:2", "resolution": "2k"})
        self.assertEqual(hb.bygg_body(hb.ALIAS["soul2"], "p", ["u"], None, None), {"prompt": "p", "image_url": "u"})
        with self.assertRaises(SystemExit):  # Seedream edit utan referens
            hb.bygg_body(hb.ALIAS["seedream"], "p", [], None, None)
        with self.assertRaises(SystemExit):  # Soul 2 tar exakt en
            hb.bygg_body(hb.ALIAS["soul2"], "p", ["a", "b"], None, None)

    def test_bild_url_ur_status(self):
        self.assertEqual(hb.bild_url({"images": [{"url": "https://a"}]}), "https://a")
        self.assertEqual(hb.bild_url({"payload": {"images": [{"url": "https://b"}]}}), "https://b")
        self.assertIsNone(hb.bild_url({"status": "completed"}))

    def test_recept_sparas_bredvid_bilden_och_loggas(self):
        with tempfile.TemporaryDirectory() as t:
            fil = Path(t) / "b01-sko-1.png"
            fil.write_bytes(b"png")
            data = {"id": "b01-sko", "projekt": "work/x", "modell": hb.ALIAS["seedream"], "prompt": "en golfsko",
                    "referenser": [{"fil": "work/x/in/ref.jpg", "sha256": "abc"}], "usd_per_bild": "0.108",
                    "body": {"prompt": "en golfsko", "image_urls": ["https://tillfallig"], "aspect_ratio": "3:2",
                             "resolution": "2k"}, "jobb": {"1": {"request_id": "01a2767e-bda4-74cb-aeee-947a0303b54a"}},
                    "godkant_av": "Jonas"}
            r = hb.recept_for_bild(data, 1, fil)
            self.assertEqual((r["prompt"], r["modell"], r["usd"], r["godkant_av"]), ("en golfsko", hb.ALIAS["seedream"],
                                                                                       "0.108", "Jonas"))
            self.assertEqual(r["installningar"], {"aspect_ratio": "3:2", "resolution": "2k"})  # inga tillfälliga url:er
            self.assertEqual(r["referenser"][0]["fil"], "work/x/in/ref.jpg")
            hb.hk.skriv(fil.with_suffix(".json"), r)
            logg = Path(t) / "bilder.jsonl"
            with mock.patch.object(hb, "LOGG", logg):
                hb.logga(r, fil)
            rad = json.loads(logg.read_text(encoding="utf-8").splitlines()[0])
            self.assertEqual((rad["prompt"], rad["request_id"]), ("en golfsko", "01a2767e-bda4-74cb-aeee-947a0303b54a"))
            out = io.StringIO()
            with redirect_stdout(out):
                hb.cmd_visa(mock.Mock(bild=str(fil)))
            self.assertIn("en golfsko", out.getvalue())

    def test_bild_utan_recept_sags_tydligt(self):
        with tempfile.TemporaryDirectory() as t, self.assertRaises(SystemExit):
            hb.las_recept(str(Path(t) / "okand.png"))
