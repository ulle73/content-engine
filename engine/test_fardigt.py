"""scripts/fardigt.py – genvägarna i REKLAMMATERIAL/08 Färdigt och kontrollen av versioner utan text och logga."""
import datetime as dt
import importlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from unittest import mock

from django.test import SimpleTestCase

from . import versionsarkiv as va

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))


class FardigtTests(SimpleTestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.f = importlib.import_module("fardigt")
        self.work, self.mat = self.tmp / "work", self.tmp / "mat"
        self.res = self.work / "annons-a" / "resultat"
        self.res.mkdir(parents=True)
        self.mat.mkdir()
        self.bild = self.res / "a-9x16.jpg"
        self.bild.write_bytes(b"x")
        for mal, namn, varde in ((va, "WORK", self.work), (self.f, "MAT", self.mat)):
            p = mock.patch.object(mal, namn, varde)
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self._stada)

    def _stada(self):
        # genvägarna först, så att städningen aldrig följer dem
        for d in (self.mat / self.f.MAPP / self.f.RENA, self.mat / self.f.MAPP):
            for p in d.iterdir() if d.is_dir() else []:
                self.f._ta_bort_genvag(p)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _satt_dag(self, fil, dag):
        t = dt.datetime.fromisoformat(dag + "T12:00").timestamp()
        os.utime(fil, (t, t))

    def test_genvag_skapas_och_byter_datum_utan_att_rora_originalet(self):
        self._satt_dag(self.bild, "2026-12-16")
        self.f.synka(tyst=True)
        rot = self.mat / self.f.MAPP
        self.assertEqual((rot / "2026-12-16 annons-a" / "a-9x16.jpg").read_bytes(), b"x")
        self.assertEqual(self.f.synka(tyst=True), 0)                       # inget nytt → inga ändringar
        self._satt_dag(self.bild, "2026-12-20")
        self.f.synka(tyst=True)
        self.assertEqual(sorted(p.name for p in rot.iterdir()), [self.f.ALLT, "2026-12-20 annons-a", self.f.RENA])
        self.assertTrue(self.bild.exists())

    def test_riktig_mapp_i_fardigt_tas_aldrig_bort(self):
        egen = self.mat / self.f.MAPP / "2026-01-01 min egen"
        egen.mkdir(parents=True)
        (egen / "viktig.jpg").write_bytes(b"x")
        self.f.synka(tyst=True)
        self.assertTrue((egen / "viktig.jpg").exists())

    def test_kontrollen_hittar_fil_utan_ren_version(self):
        self._satt_dag(self.bild, "2026-12-16")
        self.assertEqual(self.f.saknar_ren(), [("annons-a", "a-9x16.jpg")])
        ren = self.f.ren_vag(self.bild)
        self.assertEqual(ren, self.res / "utan-text" / "a-9x16.jpg")
        ren.parent.mkdir()
        (ren.parent / "UNDANTAG.txt").write_text("a-9x16.jpg: bara text", encoding="utf-8")
        self.assertEqual(self.f.saknar_ren(), [])
        (ren.parent / "UNDANTAG.txt").unlink()
        ren.write_bytes(b"r")
        self.assertEqual(self.f.saknar_ren(), [])
        self.f.synka(tyst=True)
        self.assertTrue((self.mat / self.f.MAPP / self.f.RENA / "2026-12-16 annons-a" / "a-9x16.jpg").exists())

    def test_gamla_filer_och_arbetsfiler_kravs_inte(self):
        self._satt_dag(self.bild, "2026-12-01")
        (self.res / "_oversikt-9x16.jpg").write_bytes(b"x")
        (self.res / "kontroll-x.jpg").write_bytes(b"x")
        self.assertEqual(self.f.saknar_ren(), [])

    def test_filmer_och_deras_omslag_behover_ingen_ren_version(self):
        self.bild.unlink()
        (self.res / "f-9x16.mp4").write_bytes(b"y")
        (self.res / "f-9x16.jpg").write_bytes(b"y")
        self.assertEqual(self.f.saknar_ren(), [])

    def test_motiv_galler_alla_format_och_saknade_listas(self):
        ren = self.res / "utan-text"
        ren.mkdir()
        for n in ("a-9x16.jpg", "a-4x5.jpg", "b-9x16.jpg"):
            (ren / n).write_bytes(b"r")
        (ren / "MOTIV.txt").write_text("a: man i golfbil", encoding="utf-8")
        self.assertEqual(self.f.las_motiv(ren), {"a": "man i golfbil"})
        self.assertEqual(self.f.saknar_motiv(), [("annons-a", "b")])

    def _platt(self, mapp):
        return sorted(p.name for p in (self.mat / self.f.MAPP / mapp).iterdir())

    def test_bilder_och_filmer_ligger_direkt_i_en_mapp(self):
        for d in ("under", "utan-text", "arkiv-gamla"):
            (self.res / d).mkdir()
        for n in ("a-9x16.png", "under/a-9x16.jpg", "f.mp4", "f.jpg", "utan-text/a-9x16.jpg", "arkiv-gamla/f.mp4"):
            (self.res / n).write_bytes(b"y")
        for f in self.res.rglob("*.*"):
            self._satt_dag(f, "2026-12-16")
        self.f.synka(tyst=True)
        self.assertEqual(self._platt(self.f.ALLT), ["2026-12-16 annons-a – a-9x16.jpg", "2026-12-16 annons-a – f.mp4",
                                                    "2026-12-16 annons-a – under – a-9x16.jpg"])
        self.assertEqual(self.f.synka(tyst=True), 0)

    def _version(self, namn, data, status):
        d = self.work / "annons-a" / "versioner" / namn
        d.mkdir(parents=True)
        f = d / "film-9x16.mp4"
        f.write_bytes(data)
        self._satt_dag(f, "2026-12-16")
        f.chmod(0o444)
        self.addCleanup(lambda: f.exists() and f.chmod(0o666))
        (d / "meta.json").write_text(json.dumps({"nr": int(namn[1:]), "namn": namn, "filer": [
            {"namn": f.name, "sha256": va.sha256(f), "bytes": len(data)}]}), encoding="utf-8")
        (d / "granskning.json").write_text(json.dumps({"status": status}), encoding="utf-8")
        return f

    def test_underkand_film_ar_inte_med_men_godkand_version_ar_det(self):
        self.bild.unlink()
        for n, data in (("dalig.mp4", b"dalig"), ("bra.mp4", b"brabra")):
            (self.res / n).write_bytes(data)
            self._satt_dag(self.res / n, "2026-12-16")
        self._version("v01", b"dalig", "underkänd")
        self._version("v02", b"brabra", "godkänd")                          # finns redan i resultat/ → en gång
        last = self._version("v03", b"bara i arkivet", "godkänd")
        self.f.synka(tyst=True)
        self.assertEqual(self._platt(self.f.ALLT), ["2026-12-16 annons-a – bra.mp4", "2026-12-16 annons-a – v03 – film-9x16.mp4"])
        self.assertFalse(last.stat().st_mode & 0o200)
        (last.parent / "granskning.json").write_text('{"status": "underkänd"}', encoding="utf-8")
        self.f.synka(tyst=True)
        self.assertEqual(self._platt(self.f.ALLT), ["2026-12-16 annons-a – bra.mp4"])

    def test_tester_med_tillfallig_work_ror_aldrig_den_riktiga_mappen(self):
        riktig = self.tmp / "REKLAMMATERIAL"
        riktig.mkdir()
        with mock.patch.object(Path, "home", return_value=self.tmp), mock.patch.object(self.f, "MAT", riktig):
            self.assertEqual(self.f.synka(tyst=True), 0)
        self.assertEqual(list(riktig.iterdir()), [])

    def test_lagg_kopierar_godkand_fil_till_resultat(self):
        fil = self.work / "annons-b" / "drive" / "b.jpg"
        fil.parent.mkdir(parents=True)
        fil.write_bytes(b"b")
        utanfor = self.tmp / "c.jpg"
        utanfor.write_bytes(b"c")
        self.assertEqual(self.f.lagg([fil, utanfor, self.bild]), [self.work / "annons-b" / "resultat" / "b.jpg"])

    def test_mappen_foljer_originalet_men_ror_inte_egna_filer(self):
        self._satt_dag(self.bild, "2026-12-16")
        self.f.synka(tyst=True)
        mapp = self.mat / self.f.MAPP / self.f.ALLT
        (mapp / "min egen.jpg").write_bytes(b"m")
        self.bild.unlink()                                                  # ny fil med samma namn = ny version
        self.bild.write_bytes(b"ny version")
        self._satt_dag(self.bild, "2026-12-16")
        self.f.synka(tyst=True)
        self.assertEqual((mapp / "2026-12-16 annons-a – a-9x16.jpg").read_bytes(), b"ny version")
        self.bild.unlink()
        self.f.synka(tyst=True)
        self.assertEqual(self._platt(self.f.ALLT), ["min egen.jpg"])
