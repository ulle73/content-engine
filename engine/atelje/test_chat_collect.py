"""Synthetic session logs in a temporary home. No media or external services."""

import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.test import SimpleTestCase

from . import chat_collect as chats
from . import history, local

NOW = "2026-03-03T17:00:00+00:00"
LINK = "Här är filmen [Öppna](work/gk-reel/versioner/v01/film-9x16.mp4)"


def claude(role, text, **extra):
    return dict(type=role, timestamp=NOW, cwd=str(local.va.REPO), message=dict(role=role, content=text), **extra)


def codex(role, text, **extra):
    return dict(
        type="response_item",
        timestamp=NOW,
        payload=dict(
            type="message",
            role=role,
            content=[dict(type="input_text" if role == "user" else "output_text", text=text)],
            **extra,
        ),
    )


class ChatCollectionTests(SimpleTestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        env = patch.multiple(local.va, WORK=self.home / "work", REPO=self.home / "content-engine")
        env.start()
        self.addCleanup(env.stop)
        self.cl = self.home / ".claude/projects/C--dev-content-engine/abc.jsonl"
        self.cx = self.home / ".codex/sessions/2026/03/03/rollout-xyz.jsonl"
        self.append(self.cx, dict(type="session_meta", payload=dict(cwd=str(local.va.REPO), source="vscode")))
        local.save(local.root() / chats.STATE, dict(start="2026-03-03T00:00:00Z", sessions={}))
        self.version(1, "9x16")
        self.version(2, "4x5")
        self.version(3, "9x16", date="2026-03-04T00:00:00Z")
        for p in (
            patch.object(local.va, "sha256", side_effect=lambda f: str(int(f.parent.name[1:])) * 64),
            patch.object(history, "measure_file", return_value=[1.0] * 5),
        ):
            p.start()
            self.addCleanup(p.stop)

    def version(self, n, fmt, date="2026-03-02T00:00:00Z"):
        v = f"v{n:02d}"
        folder = local.va.WORK / "gk-reel" / "versioner" / v
        folder.mkdir(parents=True)
        local.save(
            folder / "meta.json",
            dict(
                film="gk-reel",
                namn=v,
                nr=n,
                datum=date,
                filer=[dict(namn="film.mp4", format=fmt, kalla=f"resultat/klipp-{fmt}.mp4", sha256=str(n) * 64)],
            ),
        )

    def append(self, path, *rows):
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")

    def test_collection_to_training_and_plan(self):
        self.append(self.cx, codex("assistant", LINK, phase="final_answer"))
        self.append(self.cl, claude("assistant", "Filmen är klar i gk-reel v02"))
        self.assertEqual(chats.collect(self.home)["added"], 0)
        self.append(
            self.cx,
            codex("user", "Godkänd!"),
            dict(type="event_msg", timestamp=NOW, payload=dict(type="user_message", message="Godkänd!")),
        )
        self.append(self.cl, claude("user", "Sänk musiken vid övergången"))
        self.assertEqual(chats.collect(self.home)["added"], 2)
        profile = local.read(local.root() / "historik.json")
        self.assertEqual(profile["filmer"]["chattdetaljer"], 1)
        self.assertEqual(profile["filmer"]["uppmätta"], 1)
        self.assertEqual(profile["mätningar"][0]["version"], "v01")
        self.assertEqual(history.relevant(profile, "musiken")[0]["källa"], "gk-reel/v02")
        self.assertEqual(chats.collect(self.home)["added"], 0)
        self.assertFalse(list(local.va.WORK.glob("*/versioner/*/granskning.json")))

    def test_automatic_creative_training_in_both_clients_and_late_archive_change(self):
        from engine import filmprov
        from . import film_features

        self.append(self.cx, codex("assistant", LINK), codex("user", "Godkänd!"))
        self.append(self.cl, claude("user", "gk-reel/v02 är underkänd"))
        self.assertEqual(chats.collect(self.home)["added"], 2)
        path = local.root() / "historik.json"
        self.assertEqual(local.read(path)["filmer"]["kreativ"]["saknas"], 2)
        for n in ("1", "2"):
            film_features.store(n * 64, dict(version=filmprov.VERSION, drag=dict.fromkeys(filmprov.FilmDrag.model_fields, 4)))
        self.assertEqual(chats.collect(self.home)["added"], 0)
        self.assertEqual(local.read(path)["filmer"]["kreativ"]["omdömen"], 2)
        folder = local.va.WORK / "gk-reel/versioner/v02"
        local.save(folder / "granskning.json", dict(status="godkänd", av="Jonas"))
        chats.collect(self.home)
        self.assertEqual([r["y"] for r in local.read(path)["mätningar"]], [1, 1])
        with patch.object(history, "profile", side_effect=AssertionError):
            self.assertEqual(chats.collect(self.home)["added"], 0)

    def test_conflicting_versions_and_format(self):
        links = LINK + " och work/gk-reel/versioner/v02/film-4x5.mp4"
        self.append(
            self.cl,
            claude("assistant", links),
            claude("user", "Godkänd"),
            claude("assistant", links),
            claude("user", "I 4:5 är texten för liten"),
        )
        status = chats.collect(self.home)
        self.assertEqual(status["unresolved"], 1)
        self.assertEqual(status["added"], 1)
        self.assertEqual(history.profile()["kända"], ["gk-reel/v02"])

    def test_explicit_correction_and_shared_verdict(self):
        links = LINK + " och work/gk-reel/versioner/v02/film-4x5.mp4"
        self.append(self.cx, codex("assistant", links), codex("user", "Båda är godkända"))
        self.assertEqual(chats.collect(self.home)["added"], 1)
        self.assertEqual(len(history.profile()["mätningar"]), 1)
        self.append(self.cl, claude("user", "gk-reel/v01 är underkänd"))
        self.assertEqual(chats.collect(self.home)["added"], 1)
        self.assertEqual(history.profile()["mätningar"], [])

    def test_no_other_project_subagent_or_stale_approval(self):
        self.cx.write_text("", encoding="utf-8")
        self.append(
            self.cx,
            dict(type="session_meta", payload=dict(cwd=str(self.home / "unrelated"))),
            codex("assistant", LINK),
            codex("user", "Godkänd"),
        )
        self.append(
            self.cl,
            claude("assistant", LINK, isSidechain=True),
            claude("user", "Godkänd"),
            claude("assistant", LINK),
            claude("assistant", "Här är bildmanuset. Ska jag bygga?"),
            claude("user", "Godkänd"),
            claude("user", "gk-reel/v03 är underkänd"),
            claude("assistant", LINK),
            claude("user", "Texten är bra. Test@example.com"),
            claude("assistant", LINK),
            claude("user", "Ja, ladda upp"),
            claude("user", [dict(type="tool_result", content="gk-reel/v01 är godkänd")]),
        )
        self.assertEqual(chats.collect(self.home)["collected"], 0)

    def test_confirmed_attachment_beats_older_version(self):
        self.append(
            self.cl,
            claude(
                "assistant",
                [
                    dict(
                        type="tool_use",
                        name="SendUserFile",
                        id="delivery",
                        input=dict(files=["work/gk-reel/resultat/klipp-9x16.mp4"]),
                    )
                ],
            ),
            claude("user", [dict(type="tool_result", tool_use_id="delivery", content="ok")]),
            claude("assistant", "Filmen är klar. Föregående version var v02."),
            claude("user", "Den är riktigt dålig!"),
        )
        self.assertEqual(chats.collect(self.home)["added"], 1)
        self.assertEqual(history.profile()["kända"], ["gk-reel/v01"])
        self.assertEqual(history.profile()["mätningar"][0]["y"], 0)

    def test_cursor_survives_partial_writes_crash_and_retry(self):
        self.append(self.cl, claude("assistant", LINK))
        with self.cl.open("ab") as f:
            f.write(json.dumps(claude("user", "Godkänd")).encode())
        self.assertEqual(chats.collect(self.home)["added"], 0)
        with self.cl.open("ab") as f:
            f.write(b"\n")
        with patch.object(history, "profile", side_effect=RuntimeError), self.assertRaises(RuntimeError):
            chats.collect(self.home)
        self.assertEqual(chats.collect(self.home)["collected"], 1)
        self.assertEqual(history.profile()["filmer"]["chattmeddelanden"], 1)

    def test_opt_in_and_skip_pre_activation_messages(self):
        (local.root() / chats.STATE).unlink()
        self.append(self.cx, codex("assistant", LINK), codex("user", "Godkänd"))
        with self.assertRaises(RuntimeError):
            chats.collect(self.home)
        with patch.object(chats, "datetime") as dt:
            dt.now.return_value.isoformat.return_value = "2026-03-04T00:00:00Z"
            self.assertEqual(chats.collect(self.home, enable=True)["collected"], 0)

    def test_two_locked_films_require_explicit_scope(self):
        second = local.va.WORK / "gk-test2" / "versioner" / "v01"
        second.mkdir(parents=True)
        meta = local.read(local.va.WORK / "gk-reel" / "versioner" / "v01" / "meta.json")
        local.save(second / "meta.json", dict(meta, film="gk-test2"))
        links = LINK + " och work/gk-test2/versioner/v01/film-9x16.mp4"
        self.append(
            self.cx,
            codex("assistant", links),
            codex("user", "Godkänd"),
            codex("assistant", links),
            codex("user", "Båda filmerna är godkända"),
        )
        self.assertEqual(chats.collect(self.home)["added"], 2)
        p = history.profile()
        self.assertEqual(p["filmer"]["chattmeddelanden"], 1)
        self.assertEqual([r["vikt"] for r in p["mätningar"]], [0.5, 0.5])

    def test_non_reviews_and_answers_from_dialog(self):
        self.append(
            self.cx,
            codex("assistant", LINK),
            codex("user", "ja, börja skapa mobilen och visa den när du är klar"),
            codex("assistant", LINK),
            codex("user", "godkänt, bygg"),
            codex("assistant", LINK),
            codex("user", "Är den godkänd?"),
            codex("assistant", LINK),
            codex(
                "user",
                '<send_user_message_question_reply>\n[{"question":"Vad tycker du om filmen?","answer":"Texten är för liten"}]\n</send_user_message_question_reply>',
            ),
        )
        self.append(
            self.cl,
            claude("assistant", LINK),
            claude(
                "user",
                [dict(type="tool_result", content="irrelevant")],
                toolUseResult={"answers": {"Är filmen bra?": "Rösten är bra men texten är för liten"}},
            ),
        )
        self.assertEqual(chats.collect(self.home)["added"], 2)
        p = history.profile()
        self.assertEqual(p["filmer"]["chattdetaljer"], 2)
        self.assertFalse(p["mätningar"])
        self.assertTrue(chats.status()["ok"])

    def test_changed_files_not_used_even_if_chat_was_clear(self):
        self.append(self.cl, claude("assistant", LINK), claude("user", "Godkänd"))
        with patch.object(local.va, "sha256", return_value="changed"):
            self.assertEqual(chats.collect(self.home)["added"], 1)
            p = history.profile()
            self.assertEqual(p["filmer"]["ogiltiga_chattkopplingar"], 1)
            self.assertFalse(p["mätningar"])
