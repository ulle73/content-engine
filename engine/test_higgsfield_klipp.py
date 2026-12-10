"""scripts/higgsfield_klipp.py – prisläsning och anropets innehåll (inga nätanrop, inget betalt)."""
import importlib
import sys
from decimal import Decimal
from pathlib import Path

from django.test import SimpleTestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
hk = importlib.import_module("higgsfield_klipp")

KLING3 = ("Standard self-serve rates in USD per second of output video at 720p: audio off (sound=off): $0.0714; "
          "audio on (sound=on): $0.1071. Total price = selected rate × output duration in seconds.")
SEEDANCE = ("Standard self-serve rates in USD per video second: 480p: $0.1177; 720p: $0.2647; 1080p: $0.6518. "
            "Total price = selected rate × output duration in seconds.")


class HiggsfieldKlippTests(SimpleTestCase):
    def test_pris_valjer_ratt_rad_for_installningarna(self):
        d = {"type": "description"}
        self.assertEqual(hk.pris_ur_estimat(d | {"pricing_description": KLING3}, {"duration": 5, "sound": "off"})[0],
                         Decimal("0.3570"))
        self.assertEqual(hk.pris_ur_estimat(d | {"pricing_description": KLING3}, {"duration": 5, "sound": "on"})[0],
                         Decimal("0.5355"))
        self.assertEqual(hk.pris_ur_estimat(d | {"pricing_description": SEEDANCE},
                                            {"duration": 5, "resolution": "1080p"})[0], Decimal("3.2590"))
        enkel = "Standard self-serve rates in USD per video second: 1080p: $0.0525. Total price = rate × seconds."
        self.assertEqual(hk.pris_ur_estimat(d | {"pricing_description": enkel}, {"duration": 10})[0], Decimal("0.5250"))
        self.assertEqual(hk.pris_ur_estimat({"usd": "0.42"}, {"duration": 5})[0], Decimal("0.42"))

    def test_tvetydigt_eller_okant_pris_stoppar(self):
        with self.assertRaises(ValueError):  # flera priser och inget som avgör vilket
            hk.pris_ur_estimat({"pricing_description": SEEDANCE}, {"duration": 5})
        with self.assertRaises(ValueError):
            hk.pris_ur_estimat({"pricing_description": "Contact sales"}, {"duration": 5})
        with self.assertRaises(ValueError):
            hk.pris_ur_estimat({}, {"duration": 5})

    def test_body_foljer_modellens_kontrakt(self):
        _, k = hk.kontrakt("kling3", med_start=True)
        body = hk.bygg_body(k, "push-in", 5, None, "9:16", ljud=False)
        self.assertEqual(body["sound"], "off")
        self.assertNotIn("aspect_ratio", body)  # bild-till-video tar formatet från bilden
        _, k = hk.kontrakt("seedance", med_start=False)
        body = hk.bygg_body(k, "push-in", 5, "1080p", "9:16", ljud=False)
        self.assertEqual((body["resolution"], body["aspect_ratio"], body["generate_audio"]), ("1080p", "9:16", False))
        _, k = hk.kontrakt("kling25", med_start=True)
        with self.assertRaises(SystemExit):  # Kling 2.5 tar bara 5 eller 10 s
            hk.bygg_body(k, "x", 7, None, "9:16", ljud=False)
