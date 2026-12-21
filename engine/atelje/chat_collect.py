"""Incremental, opt-in local import of Content Engine reviews. No chat clients or APIs."""

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from .chat_match import DELIVERED, MEDIA, MOVIE, NUMBER, OTHER, Archive, classify, timestamp
from .local import read, root, save, va

AUTO = "chatt-auto.json"
STATE = "chattstatus.json"
MAX_LINE = 512 * 1024


def inside_project(cwd):
    canonical = str(cwd).replace("\\", "/").removeprefix("//?/").casefold().rstrip("/")
    repo = va.REPO.as_posix().casefold()
    return (
        canonical == repo
        or canonical.startswith(repo + "/")
        or bool(
            re.search(
                r"/(?:worktrees/[^/]+/content-engine|workspaces/content-engine/worktrees/[^/]+)(?:/|$)", canonical
            )
        )
    )


def sources(home, since):
    accounts = [home / ".t3/accounts", home / ".threadlines/userdata/accounts"]
    claude = [home / ".claude/projects"]
    codex = [home / ".codex"]
    for folder in accounts:
        claude.extend(folder.glob("claude*/projects"))
        codex.extend(folder.glob("codex*"))
    for base in claude:
        for folder in base.glob("*content-engine*"):
            for path in folder.glob("*.jsonl"):
                if path.exists() and path.stat().st_mtime >= since:
                    yield "Claude", path
    for base in codex:
        for sub in ("sessions", "archived_sessions"):
            for path in (base / sub).rglob("*.jsonl"):
                if path.stat().st_mtime >= since:
                    yield "Codex", path


def project_session(program, file):
    """Check only the Codex session header before reading any messages."""
    if program == "Claude":
        return True
    try:
        meta = json.loads(file.readline(MAX_LINE))
        data = meta["payload"]
        return (
            meta["type"] == "session_meta"
            and inside_project(data["cwd"])
            and not isinstance(data.get("source"), dict)
            and not data.get("parent_thread_id")
        )
    except (ValueError, KeyError, TypeError):
        return False


def message(program, record):
    """Restrict text to native dialogue. Ignore tool results, summaries and delegated work."""
    kind = record.get("type")
    cwd = record.get("cwd", "")
    if program == "Claude":
        if kind not in ("assistant", "user") or not inside_project(cwd):
            return
        if any(record.get(k) for k in ("isMeta", "isSidechain", "isCompactSummary")):
            return
        data = record["message"]
        if data.get("role") != kind:
            return
    else:
        data = record.get("payload", {})
        if kind == "event_msg" and data.get("type") in ("user_message", "agent_message"):
            # Some clients also emit this copy of response_item. Deduplicate in process().
            role = "user" if data["type"] == "user_message" else "assistant"
            data = dict(role=role, content=data.get("message", ""), phase=data.get("phase"))
        elif kind != "response_item" or data.get("type") != "message":
            return
        if data.get("phase") == "commentary":
            return
    role = data.get("role")
    if role not in ("user", "assistant"):
        return
    content = data.get("content", "")
    if isinstance(content, list):
        content = " ".join(v.get("text", "") for v in content if v.get("type") in ("text", "input_text", "output_text"))
    if program == "Claude" and role == "user" and not content:
        answers = record.get("toolUseResult") or {}
        if isinstance(answers, dict) and isinstance(answers.get("answers"), dict):
            entries = answers["answers"]
            if len(entries) == 1 and MEDIA.search(next(iter(entries))):
                content = next(iter(entries.values()))
    if role == "user" and program == "Codex" and content.startswith("<send_user_message_question_reply>"):
        answers = json.loads(content.split(">", 1)[1].split("</", 1)[0])
        if len(answers) == 1 and MEDIA.search(answers[0].get("question", "")):
            content = answers[0].get("answer", "")
    text = " ".join(content.split())
    if not text or text.startswith(
        (
            "<",
            "# AGENTS.md",
            "This session is being continued",
            "You are working in a Threadlines room",
            "[Request interrupted",
        )
    ):
        return
    return role, text, cwd


def attachments(record, context, archive, when, line):
    """Claude records delivered files separately from the visible answer."""
    if not inside_project(record.get("cwd", "")) or record.get("isSidechain") or record.get("isMeta"):
        return
    content = record.get("message", {}).get("content")
    if not isinstance(content, list):
        return
    for part in content:
        if part.get("type") == "tool_use" and part.get("name") == "SendUserFile":
            files = part.get("input", {}).get("files", [])
            refs = set()
            for path in files:
                if not str(path).lower().endswith(".mp4"):
                    continue
                matches = archive.resolve(path, when)
                if not matches:
                    refs.clear()
                    break
                refs.update(matches)
            context["sending"] = [part["id"], sorted(refs), when, line]
        if part.get("type") == "tool_result" and "sending" in context:
            ident, refs, sent, source = context["sending"]
            if ident == part.get("tool_use_id"):
                context.pop("sending")
                context.pop("shown", None)
                if not part.get("is_error") and refs:
                    context["attachment"] = {"at": sent, "refs": {r: archive.items[r][1] for r in refs}, "line": source}
                else:
                    context.pop("attachment", None)


def process(archive, context, program, session, line, record):
    if program == "Claude" and record.get("type") in ("assistant", "user"):
        attachments(record, context, archive, timestamp(record["timestamp"]), line)
    turn = message(program, record)
    if not turn:
        return
    role, text, cwd = turn
    when = timestamp(record["timestamp"])
    digest = hashlib.sha256(text.encode()).hexdigest()
    if context.get("last") == [role, digest] and abs(when - context["last_time"]) < 30:
        return
    context["last"] = [role, digest]
    context["last_time"] = when
    projects = archive.projects_in(cwd)
    hint = next(iter(projects)) if len(projects) == 1 else ""
    if role == "assistant":
        context.pop("shown", None)
        sent = context.pop("attachment", None)
        locked = "/versioner/" in text.replace("\\", "/") and MOVIE.search(text)
        if not locked and (
            OTHER.search(text[:120])
            or re.search(
                r"\b(?:jämförelsen|testad på|till vänster|till höger|provklippet|jag ska|jag bygger|jag renderar|jag kommer att)\b",
                text[:200],
                re.I,
            )
        ):
            return
        if not locked and sent and 0 <= when - sent["at"] < 900 and (MEDIA.search(text) or DELIVERED.search(text)):
            context["shown"] = sent
            return
        if not (
            MOVIE.search(text)
            or (
                NUMBER.search(text)
                and DELIVERED.search(text)
                and (MEDIA.search(text) or re.search(r"\bv\d{2,}\b", text, re.I))
            )
        ):
            return
        refs = archive.resolve(text, when, hint)
        if len(refs) > 1 and not MOVIE.search(text):
            start = re.search(r"\bv(\d{2,}) är (?:nu )?(?:klar|färdig)\b", text[:90], re.I)
            if start and not re.search(r"\b(?:jämför|eller|båda|bägge)\b", text[:100], re.I):
                refs = [r for r in refs if r.endswith("/v" + start[1])]
        if MOVIE.search(text) and "/versioner/" not in text.replace("\\", "/"):
            files = " ".join(name for name in MOVIE.findall(text) if not name.startswith("-"))
            by_file = archive.resolve(files, when)
            if by_file and (not NUMBER.search(text) or set(by_file).issubset(refs)):
                refs = by_file
            elif not by_file and not re.search(r"\bv\d{2,}\b", text, re.I):
                return
        if len(refs) > 1 and not locked:
            sample = re.search(r"\b(9:16|4:5|16:9)(?:-filmen)? (?:är skickad|finns ovan|har skickats)", text, re.I)
            if sample:
                refs = [r for r in refs if sample[1].replace(":", "x") in archive.items[r][2]]
        if locked and not refs:
            # Several distinct films must be addressed explicitly or approved together.
            links = re.findall(r"([\w-]+/versioner/v\d{2,})\b", text.replace("\\", "/"), re.I)
            matches = [archive.resolve(link, when) for link in links]
            if links and all(matches):
                refs = sorted({m[0] for m in matches})
        if refs:
            context["shown"] = {"at": when, "refs": {r: archive.items[r][1] for r in refs}, "line": line}
        return

    shown = context.pop("attachment", None) or context.pop("shown", None)
    context.pop("shown", None)
    context.pop("sending", None)
    if shown and (
        not 0 <= when - shown["at"] <= 7 * 86400
        or any(r not in archive.items or archive.items[r][1] != keys for r, keys in shown["refs"].items())
    ):
        shown = None
    explicit = NUMBER.search(text) or MOVIE.search(text)
    if not shown and explicit and not (archive.projects_in(text) or hint or MOVIE.search(text)):
        return
    if not shown and not explicit:
        return
    # Resolve using the original identifiers, but never copy local paths into the profile.
    excerpt = re.sub(r"(?:\S*[\\/])?[\w-]+[\\/](?:versioner[\\/])?v\d+(?:[\\/][\w.-]+\.mp4)?\b", "", text, flags=re.I)
    for project in archive.projects_in(text):
        excerpt = re.sub(rf"\b{re.escape(project)}\b", "", excerpt, flags=re.I)
    excerpt = excerpt.strip(" :–-")
    if explicit and excerpt != text and "?" not in text:
        excerpt = re.sub(r"^är +", "", excerpt, flags=re.I)
    opinion = classify(excerpt)
    if not opinion:
        return
    label, topic = opinion
    refs = archive.choose(text, when, shown["refs"] if shown else {}, "" if shown else hint, detail=label == "detalj")
    if (
        shown
        and not explicit
        and not refs
        and re.fullmatch(r"(?:båda|bägge)(?: filmerna)?(?: är)? godkända[!. ]*", text, re.I)
    ):
        if len(shown["refs"]) == 2 and len({ref.split("/")[0] for ref in shown["refs"]}) == 2:
            refs = shown["refs"]
    if not refs:
        if shown or (explicit and archive.projects_in(text)):
            context["unresolved"] = context.get("unresolved", 0) + 1
        return
    # Consecutive follow-up comments can refer to the same clip, until a new assistant turn.
    if shown and set(refs) == set(shown["refs"]):
        context["shown"] = shown
    return dict(
        program=program,
        roll="user",
        session=session,
        rad=line,
        tid=record["timestamp"],
        meddelande=digest,
        versioner=refs,
        typ=label,
        ämne=topic,
        citat=excerpt[:420],
        leveransrad=shown["line"] if shown else None,
    )


def scan(program, path, cursor, since, archive):
    """Resume at a complete JSONL boundary. No raw lines or assistant text on disk."""
    rows = []
    with path.open("rb") as f:
        if not project_session(program, f):
            return rows
        if path.stat().st_size < cursor.get("offset", 0):
            cursor.clear()
        f.seek(cursor.get("offset", 0))
        session = path.stem[-36:]
        while True:
            raw = f.readline(MAX_LINE)
            if not raw:
                break
            too_big = len(raw) >= MAX_LINE
            while raw and not raw.endswith(b"\n"):
                raw = f.readline(MAX_LINE)
            if not raw:
                break
            cursor["offset"] = f.tell()
            cursor["line"] = cursor.get("line", 0) + 1
            if too_big:
                continue
            try:
                record = json.loads(raw)
                if not record.get("timestamp") or timestamp(record["timestamp"]) < since:
                    continue
                row = process(archive, cursor, program, session, cursor["line"], record)
                if row:
                    groups = {}
                    for ref, keys in row["versioner"].items():
                        groups.setdefault(ref.split("/")[0], {})[ref] = keys
                    rows.extend(dict(row, versioner=group) for group in groups.values())
            except (ValueError, KeyError, TypeError, AttributeError):
                cursor["errors"] = cursor.get("errors", 0) + 1
    return rows


def status():
    """Only show health and counters in Ateljén, never excerpts or session identifiers."""
    path = root() / STATE
    if not path.is_file():
        return None
    try:
        state = read(path)
        checked = datetime.fromisoformat(state["checked"])
        recent = 0 <= (datetime.now(timezone.utc) - checked).total_seconds() < 300
        return dict(
            ok=recent and not state["errors"],
            checked=checked.astimezone().strftime("%Y-%m-%d %H:%M"),
            trained=state.get("trained", 0),
            unresolved=state.get("unresolved", 0),
        )
    except (OSError, ValueError, TypeError, KeyError):
        return dict(ok=False)


def review_stamp():
    """Notice archive decisions and late measurements without loading sklearn on idle ticks."""
    digest = hashlib.sha256()
    files = [root() / AUTO, root() / "chattomdomen.json", va.WORK / "FILMER.md"]
    files.extend(sorted(va.WORK.glob("*/versioner/v*/granskning.json")))
    files.extend(sorted((root() / "filmdrag").glob("*.json")))
    for path in files:
        if path.is_file():
            info = path.stat()
            digest.update(f"{path}|{info.st_mtime_ns}|{info.st_size}\n".encode())
    return digest.hexdigest()


def sync_explicit(rows):
    """Only direct, unqualified responses to one locked delivery can change the archive."""
    from .history import checked_refs

    for row in rows:
        if not row.get("leveransrad") or len(row.get("versioner", {})) != 1:
            continue
        match = re.fullmatch(r"(?:filmen är )?(godkänd|underkänd)[.! ]*", row.get("citat", "").casefold())
        if not match or row.get("typ") != ("positiv" if match[1] == "godkänd" else "negativ"):
            continue
        ref = next(iter(row["versioner"]))
        if not re.fullmatch(r"[\w-]+/v\d{2,}", ref):
            continue
        project, version = ref.split("/")
        try:
            v = va.version(project, version)
            g = v["granskning"]
            if g.get("status", "utkast") != "utkast" or g.get("status_datum"):
                continue
            if timestamp(row["tid"]) < timestamp(v["datum"]):
                continue
            checked_refs(row, {ref: (Path(v["mapp"]), v["filer"])}, set())
        except (va.ArkivFel, ValueError, OSError, TypeError, KeyError):
            continue
        va.satt_status(project, version, match[1], av="Jonas", kalla="verifierad chatt")


def collect(home=None, enable=False, sync=False):
    state_path = root() / STATE
    now = datetime.now(timezone.utc).isoformat()
    if not state_path.exists():
        if not enable:
            raise RuntimeError("Insamling är inte aktiverad")
        save(state_path, dict(start=now, sessions={}))
    state = read(state_path)
    since = timestamp(state["start"])
    output = root() / AUTO
    rows = read(output) if output.is_file() else []
    known = {(r["program"], r["session"], r["tid"], r["meddelande"], tuple(sorted(r["versioner"]))) for r in rows}
    initial = len(rows)
    archive = None
    errors = 0
    for program, path in sources(home or Path.home(), since):
        key = program + "/" + path.stem[-36:]
        cursor = state["sessions"].get(key, {})
        try:
            if cursor.get("offset") == path.stat().st_size:
                continue
            if archive is None:
                archive = Archive()
            for row in scan(program, path, cursor, since, archive):
                ident = (program, row["session"], row["tid"], row["meddelande"], tuple(sorted(row["versioner"])))
                if ident not in known:
                    rows.append(row)
                    known.add(ident)
            if cursor:
                state["sessions"][key] = cursor
        except OSError:
            errors += 1
    if len(rows) != initial:
        save(output, rows)
    # Write the cursor last. If training failed, retry on the next tick even after a crash.
    stamp = review_stamp()
    if len(rows) != state.get("trained", 0) or stamp != state.get("review_stamp"):
        from .history import profile

        if sync:
            sync_explicit(rows[state.get("trained", 0):])
            stamp = review_stamp()
        profile()
        # The local collector also notices decisions written outside the browser.
        if sync and va.WORK.resolve() == (va.REPO / "work").resolve() and home is None:
            from library.tools import omdomen
            from scripts import fardigt

            omdomen.bygg()
            fardigt.synka(tyst=True)
        state["review_stamp"] = stamp
        state["trained"] = len(rows)
        state["trained_at"] = now
    state.update(
        checked=now,
        errors=errors,
        unresolved=sum(s.get("unresolved", 0) for s in state["sessions"].values()),
        malformed=sum(s.get("errors", 0) for s in state["sessions"].values()),
    )
    save(state_path, state)
    return dict(added=len(rows) - initial, collected=len(rows), unresolved=state["unresolved"], errors=errors)
