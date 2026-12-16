"""scripts/annonser.py – registret över annonsreferenser, sidan och Jonas val. Samma flöde för Claude och Codex."""
import http.client
import importlib
import json
import re
import shutil
import sys
import tempfile
import threading
from pathlib import Path
from unittest import mock

from django.test import SimpleTestCase
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))


def _bild(fil: Path, fro: int, storlek=(800, 1000)):
    """Ett eget mönster per frö, så att avtrycken skiljer sig."""
    im = Image.new("L", (17, 16))
    im.putdata([(i * i * (fro * 7 + 3) + i * fro * 31) % 256 for i in range(17 * 16)])
    fil.parent.mkdir(parents=True, exist_ok=True)
    im.resize(storlek, Image.Resampling.BICUBIC).convert("RGB").save(fil, quality=92)


class AnnonserTests(SimpleTestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.a = importlib.import_module("annonser")
        bank = self.tmp / "bank"
        bank.mkdir()
        for f in ("mall.html", "BRIEF.md"):
            shutil.copy(ROOT / "library" / "annonser" / f, bank / f)
        for namn, varde in (("BANK", bank), ("WORK", self.tmp / "work"), ("SMAK", self.tmp / "smak" / "jonas.md"),
                            ("MAT", self.tmp / "mat")):
            p = mock.patch.object(self.a, namn, varde)
            p.start()
            self.addCleanup(p.stop)

    def kandidat(self, omg, nyckel, fro, **falt):
        bokstav, fil = nyckel.split("/")
        mapp = self.a.mapp(omg) / "kandidater" / bokstav
        _bild(mapp / fil, fro)
        kallor = mapp / "KALLOR.json"
        rader = json.loads(kallor.read_text("utf8")) if kallor.exists() else []
        rader.append({"fil": fil, "foretag": f"Bolag {fro}", "vad_de_gor": "Säljer något", "text_i_annonsen": f"Text {fro}",
                      "rubrik": f"Rubrik {fro}", "bild": "En golfare", "kalla": f"https://example.com/{fro}", "typ": "A",
                      "varfor": f"Skäl {fro}", **falt})
        kallor.write_text(json.dumps(rader, ensure_ascii=False), "utf8")

    def omgang(self, omg="test-1", antal=3):
        self.a.ny(omg, {"a": "Sport"})
        for i in range(1, antal + 1):
            self.kandidat(omg, f"a/{i:02}-bolag.jpg", i)
        return self.a.bygg(omg, av="Codex")

    def test_hela_flodet_kasserad_kommer_aldrig_tillbaka(self):
        self.omgang()
        self.a.valj("test-1", {1: "ja", 2: "nej"})
        n = self.a.rakna(self.a.las("test-1"))
        self.assertEqual((n["ja"], n["nej"], n[""], n["ogjorda"]), (1, 1, 1, 1))
        # nästa omgång hittar samma bild igen: annan storlek, annat namn, annan källa
        self.a.ny("test-2", {"b": "Norden"})
        self.assertIn("Bolag 2", (self.a.mapp("test-2") / "SEDDA.md").read_text("utf8"))
        self.kandidat("test-2", "b/09-helt-annat.jpg", 9, foretag="Helt Annat")
        _bild(self.a.mapp("test-2") / "kandidater" / "b" / "09-helt-annat.jpg", 2, (700, 875))
        _, fel, _ = self.a.granska("test-2")
        self.assertIn("samma bild som Bolag 2 (test-1 2, nej)", fel["b/09-helt-annat.jpg"][0])
        with self.assertRaises(self.a.Fel):
            self.a.bygg("test-2", av="Claude")

    def test_samma_text_stoppas_och_samma_foretag_flaggas(self):
        self.omgang()
        self.a.ny("test-2", {"a": "Norden"})
        self.kandidat("test-2", "a/01-foto.jpg", 21, foretag="Bolag 1", text_i_annonsen="TEXT 1!")
        self.kandidat("test-2", "a/02-ny.jpg", 22, foretag="Bolag 1", text_i_annonsen="Något helt annat")
        _, fel, obs = self.a.granska("test-2")
        self.assertIn("samma text", fel["a/01-foto.jpg"][0])
        self.assertIn("samma företag", obs["a/02-ny.jpg"])

    def test_annat_motiv_slapps_fram_men_inte_ur_kasserad_kampanj(self):
        self.omgang()
        self.a.valj("test-1", {1: "ja", 2: "nej"})
        self.a.ny("test-2", {"a": "Norden"})
        self.kandidat("test-2", "a/01-ja.jpg", 21, foretag="Bolag 1", text_i_annonsen="Text 1", annat_motiv=True)
        self.kandidat("test-2", "a/02-nej.jpg", 22, foretag="Bolag 2", text_i_annonsen="Text 2", annat_motiv=True)
        _, fel, obs = self.a.granska("test-2")
        self.assertIn("annat motiv", obs["a/01-ja.jpg"])
        self.assertIn("samma text", fel["a/02-nej.jpg"][0])

    def test_kontrollerna(self):
        self.a.ny("test-1", {"a": "Sport"})
        self.kandidat("test-1", "a/01-x.jpg", 1, rubrik="Golf till halva priset", kalla="")
        _bild(self.a.mapp("test-1") / "kandidater" / "a" / "01-x.jpg", 1, (500, 900))
        _, fel, _ = self.a.granska("test-1")
        text = "; ".join(fel["a/01-x.jpg"])
        for del_ in ("saknar kalla", "för liten bild: 500x900", "halva priset"):
            self.assertIn(del_, text)

    def test_trasiga_bokstaver_och_utfyllnad_stoppas(self):
        self.a.ny("test-1", {"a": "Sport"})
        self.kandidat("test-1", "a/01-x.jpg", 1, rubrik="L?t inte soffan vinna.", varfor="Tydlig.")
        self.kandidat("test-1", "a/02-y.jpg", 2, rubrik="Friskvårdsbidrag kvar?", varfor="Tydlig.")
        _, fel, _ = self.a.granska("test-1")
        self.assertIn("trasiga bokstäver i rubrik", fel["a/01-x.jpg"][0])
        self.assertTrue(self.a.TRASIGT.search("Tv? golfare står p? banan"))
        self.assertFalse(self.a.TRASIGT.search("Vil du ta tida tilbake sammen med oss? www.bodo.no"))
        self.assertEqual(fel["a/02-y.jpg"], ["samma varfor som a/01-x.jpg: skriv varför just den här är bra"])

    def test_nummer_och_val_overlever_nytt_bygge(self):
        self.omgang()
        self.a.valj("test-1", {2: "nej"})
        self.kandidat("test-1", "a/00-forst-i-alfabetet.jpg", 8, betyg_snygg=5, typ="B")
        fore = {x["nyckel"]: x["nr"] for x in self.a.visade(self.a.las("test-1"))}
        self.a.gallra("test-1", "a/03-bolag.jpg", "för otydlig")
        self.a.gallra("test-1", "a/02-bolag.jpg", "också otydlig")
        reg = self.a.bygg("test-1")
        efter = {x["nyckel"]: x for x in reg["annonser"]}
        self.assertEqual(efter["a/00-forst-i-alfabetet.jpg"]["nr"], 4)
        self.assertEqual(efter["a/01-bolag.jpg"]["nr"], fore["a/01-bolag.jpg"])
        self.assertEqual(efter["a/02-bolag.jpg"]["status"], "nej")          # Jonas val går före gallringen
        self.assertEqual(efter["a/03-bolag.jpg"]["status"], "utgallrad")
        self.assertEqual(reg["av"], "Codex")

    def test_kopierat_val_lases_tillbaka(self):
        omg, val = self.a.tolka("Annonsval test-1\nJa: 1 Bolag 24, 3 7 Eleven\nNej: 2 Bolag 2\n")
        self.assertEqual((omg, val), ("test-1", {1: "ja", 3: "ja", 2: "nej"}))
        self.assertEqual(self.a.tolka("Ja: inga\nNej: 4 X")[1], {4: "nej"})
        with self.assertRaises(self.a.Fel):
            self.a.tolka("Ja: 1 A\nNej: 1 A")
        self.omgang()
        with self.assertRaises(self.a.Fel):
            self.a.valj("test-1", {99: "ja"})
        self.a.valj("test-1", {1: "ja"}, resten="nej")
        self.assertEqual([x["status"] for x in self.a.visade(self.a.las("test-1"))], ["ja", "nej", "nej"])

    def test_sidan_visar_annonstext_som_text(self):
        self.a.ny("test-1", {"a": "Sport"})
        self.kandidat("test-1", "a/01-x.jpg", 1, foretag='Ont, "Bolag"', rubrik="<script>alert(1)</script> <!--KORT-->")
        self.a.bygg("test-1", av="Claude")
        sida = (self.a.mapp("test-1") / "sida" / "index.html").read_text("utf8")
        self.assertNotIn("<script>alert", sida)
        self.assertIn('data-f="Ont &quot;Bolag&quot;"', sida)
        self.assertEqual(re.findall(r"<!--[A-Z]+-->", sida), [])
        self.assertIn("SERVER=false", sida)

    def test_lokala_sidan_sparar_direkt(self):
        self.omgang()
        s = self.a.server(0)
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)
        threading.Thread(target=s.serve_forever, daemon=True).start()

        def anrop(metod, vag, kropp=None, **huvud):
            c = http.client.HTTPConnection("127.0.0.1", s.server_port, timeout=10)
            c.request(metod, vag, kropp, huvud)
            r = c.getresponse()
            data = r.read()
            c.close()
            return r.status, data

        self.assertIn(b"SERVER=true", anrop("GET", "/test-1/")[1])
        self.assertEqual(anrop("GET", "/test-1/bilder/001.jpg")[0], 200)
        self.assertEqual(anrop("GET", "/test-1/bilder/../../KALLOR.json")[0], 404)
        val = json.dumps({"nr": 3, "status": "nej"})
        self.assertEqual(anrop("POST", "/test-1/val", val)[0], 400)                                   # inte JSON
        self.assertEqual(anrop("POST", "/test-1/val", val, **{"Content-Type": "application/json", "Host": "ond.se"})[0], 403)
        self.assertEqual(anrop("POST", "/test-1/val", val, **{"Content-Type": "application/json"})[0], 200)
        self.assertEqual(self.a.visade(self.a.las("test-1"))[2]["status"], "nej")
        self.assertIn("NEJ 3: Bolag 3", self.a.SMAK.read_text("utf8"))

    def test_bilderna_hamnar_i_ja_och_kasserade(self):
        self.omgang()
        bas = self.tmp / "mat" / "06 Inspiration" / "Annonser"
        self.a.valj("test-1", {1: "ja"})                       # utan materialmapp: valet sparas ändå
        self.assertFalse(bas.exists())
        (self.tmp / "mat").mkdir()
        egen = bas / "Ja" / "min egen bild.jpg"
        egen.parent.mkdir(parents=True)
        egen.write_bytes(b"x")
        self.a.valj("test-1", {1: "ja", 2: "nej"})
        bilder = lambda m: sorted(f.name for f in (bas / m).glob("*.jpg"))
        self.assertEqual(bilder("Ja"), ["min egen bild.jpg", "test-1 001 Bolag 1.jpg"])
        self.assertEqual(bilder("Kasserade"), ["test-1 002 Bolag 2.jpg"])
        self.assertIn("Vår version", (bas / "Ja" / "LISTA.txt").read_text("utf-8-sig"))
        self.a.valj("test-1", {1: "nej", 2: ""})
        self.assertEqual(bilder("Ja"), ["min egen bild.jpg"])
        self.assertEqual(bilder("Kasserade"), ["test-1 001 Bolag 1.jpg"])

    def test_nummer_med_intervall(self):
        self.assertEqual(self.a._nummer("1,4-6, 9"), [1, 4, 5, 6, 9])
        for fel in ("1-", "a", "6-4"):
            with self.assertRaises(self.a.Fel):
                self.a._nummer(fel)

    def test_smakprofil_foljer_andrade_och_aterkallade_val(self):
        self.a.SMAK.parent.mkdir(parents=True)
        self.a.SMAK.write_text("# Egna anteckningar\nBehåll mig.\n", encoding="utf8")
        self.omgang()
        self.a.valj("test-1", {1: "ja", 2: "nej"})
        profil = self.a.SMAK.read_text("utf8")
        self.assertIn("Behåll mig.", profil)
        self.assertIn("JA 1: Bolag 1", profil)
        self.assertIn("NEJ 2: Bolag 2", profil)
        self.assertNotIn("Bolag 3", profil)
        self.a.valj("test-1", {1: "nej", 2: ""})
        profil = self.a.SMAK.read_text("utf8")
        self.assertIn("NEJ 1: Bolag 1", profil)
        self.assertNotIn("JA 1: Bolag 1", profil)
        self.assertNotIn("Bolag 2", profil)
        self.assertEqual(profil.count("<!-- ANNONSVAL START -->"), 1)


class RegistretTests(SimpleTestCase):
    def test_det_riktiga_registret(self):
        a = importlib.import_module("annonser")
        regs = a.omgangar()
        self.assertTrue(regs)
        for r in regs:
            with self.subTest(r["omgang"]):
                self.assertEqual(r["schema"], a.SCHEMA)
                self.assertEqual(a.regfil(r["omgang"]).name, f"{r['omgang']}.json")
                nr = [x["nr"] for x in a.visade(r)]
                self.assertEqual(len(nr), len(set(nr)))
                for x in r["annonser"]:
                    self.assertIn(x["status"], a.STATUSAR)
                    self.assertRegex(x["avtryck"], r"^[0-9a-f]{64}$")
                    for falt in ("foretag", "text_pa_svenska", "varfor", "rubrik", "underrad", "bild"):
                        self.assertNotRegex(x.get(falt) or "", a.TRASIGT)

    def test_inga_annonsbilder_i_git(self):
        bilder = [f for f in (ROOT / "library" / "annonser").rglob("*") if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")]
        self.assertEqual(bilder, [])
