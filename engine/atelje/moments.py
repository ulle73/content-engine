"""Time-local preferences. A decision about the film is never a label for its scenes."""

import math
import re
from collections import defaultdict

from .local import read, va

TIME = re.compile(r"(?<![\d:])(?:(\d{1,2}):(\d{2})(?![\d:])|(\d+(?:[.,]\d+)?)\s*(?:s|sek|sekunder?)\b)", re.I)
CUES = {
    "landning": r"land(?:ar|ning|ade)|studs|rulla|nedslag|falle[rt]|i koppen",
    "boll": r"boll|golfboll",
    "ljussvep": r"ljus\w* svep|svep\w* (?:ljus|förbi)|dimpl|mörk",
    "telefon": r"telefon|mobil|skärm|iphone",
    "försvinnande": r"försvinn|försvan|tonar bort",
    "kort": r"\bkort(?:et|en)?\b",
    "ljudträff": r"klonk|träff|klick|smäll|synk|slagljud",
    "stoppur": r"tick|stoppur",
    "text": r"text|rubrik|radavstånd|typsnitt",
    "röst": r"röst|berättar|uttal|replik|pratar",
    "humor": r"skämt|humor|poäng|punchline",
    "övergång": r"matchklipp|övergång|förvandl|morf",
}
POS = re.compile(r"gillar|älskar|perfekt|snygg|fantastisk|kanon|klockren|behåll|jättebra|riktigt bra", re.I)
NEG = re.compile(r"gillar inte|inte (?:alls )?(?:bra|snygg|realistisk)|för (?:b\b|snabb|stor|liten)|ful[at]?\b|"
                 r"fejk|overklig|onaturlig|påhittad|ryckig|dålig|krockar|går in i varann|bedrövl|katastrof", re.I)


def tags(text):
    return {k for k, pattern in CUES.items() if re.search(pattern, text, re.I)}


def polarity(text):
    # Abstain when the same clause praises and criticises different elements.
    if re.search(r"\b(?:inte|aldrig)\s+(?:gillar|älskar|perfekt|behåll|jättebra|riktigt bra)\b", text, re.I):
        return 0
    if "?" in text or re.search(r"\binte (?:så )?(?:dålig|ful|fel)|\bom (?:den|det|du)\b", text, re.I):
        return 0
    return int(bool(POS.search(NEG.sub("", text)))) - int(bool(NEG.search(text)))


def scenes(board):
    if not isinstance(board, dict):
        return
    for i, scene in enumerate(board.get("scener") or [], 1):
        if not isinstance(scene, dict):
            continue
        try:
            a, b = map(float, scene["tid"])
            if not 0 <= a < b <= 3600:
                continue
        except (KeyError, ValueError, TypeError):
            continue
        desc = " ".join(str(scene.get(k) or "") for k in ("titel", "i_bild", "rorelse", "ljud", "text"))
        yield i, a, b, desc


def bind(text, at, duration, board):
    timeline = list(scenes(board))
    if at is None:
        times = [int(m[1]) * 60 + int(m[2]) if m[1] else float(m[3].replace(",", ".")) for m in TIME.finditer(text)]
        if len(times) == 1 and not re.search(r"\b(?:i|under|första|sista|längre än)\s+\d+([.,]\d+)?\s*s", text, re.I):
            at = times[0]
        elif not times:
            query = tags(text) - {"text", "boll"}
            hits = [s for s in timeline if query and query <= tags(s[3])]
            if len(hits) == 1 and hits[0][2] <= duration:
                return hits[0][1], hits[0][2], "unik scen", hits[0][3]
            if re.search(r"i början|introt|öppningen", text, re.I) and duration and not hits:
                return 0, min(3, duration), "inledning", ""
    if not isinstance(at, (int, float)) or not 0 <= at < duration:
        return None
    match = next((s for s in timeline if s[1] <= at < s[2]), None)
    a, b = max(0, at - 1.25), min(duration, at + 1.25)
    if match:
        a, b = max(a, match[1]), min(b, match[2])
    return a, b, "tidsmarkering", match[3] if match else ""


def learn(archive, comments):
    rows, seen, verified = [], set(), set()
    for ref, text, at in comments:
        if ref not in archive:
            continue
        folder, items = archive[ref]
        try:
            duration = min(float(f.get("langd") or 0) for f in items)
            if ref not in verified:
                for f in items:
                    path = (folder / f["namn"]).resolve()
                    if path.parent != folder.resolve() or path.suffix.lower() != ".mp4" or va.sha256(path) != f["sha256"]:
                        raise ValueError
                verified.add(ref)
            boardpath = folder / "kalla/film.json"
            board = read(boardpath).get("storyboard") if boardpath.is_file() else {}
        except (OSError, KeyError, ValueError, TypeError, AttributeError):
            continue
        if not math.isfinite(duration) or duration <= 0:
            continue
        clauses = re.split(r"\s+(?:men|däremot|fast)\s+", text, flags=re.I)
        for i, clause in enumerate(clauses):
            value = polarity(clause)
            if not value:
                continue
            interval = bind(clause, at if i == 0 else None, duration, board)
            if not interval:
                continue
            a, b, source, desc = interval
            features = tags(clause)
            if not features and len(tags(desc)) == 1:
                features = tags(desc)
            if not features or any(ref == old and value == y and features & keys and left < b and a < right
                                   for old, left, right, y, keys in seen):
                continue
            seen.add((ref, a, b, value, frozenset(features)))
            rows.append(dict(källa=ref, start=round(a, 3), slut=round(b, 3), bedömning=value,
                             koppling=source, drag=sorted(features), kommentar=clause.strip()[:360],
                             filer=[dict(namn=f["namn"], sha256=f["sha256"]) for f in items]))
    return rows


def match(rows, query, exclude=None):
    """Signed nearest neighbours. Generic nouns alone must not transfer a preference."""
    terms = tags(query)
    matches = []
    for row in rows:
        if row["källa"].split("/")[0] == exclude:
            continue
        features = set(row["drag"])
        common = terms & features
        if not common - {"boll", "text", "kort"}:
            continue
        similarity = len(common) / len(features | terms)
        matches.append((similarity, row))
    matches.sort(key=lambda pair: -pair[0])
    groups = defaultdict(list)
    for weight, row in matches:
        groups[row["källa"].split("/")[0]].append(weight * row["bedömning"])
    score = sum(sum(values) / len(values) for values in groups.values()) / max(1, len(groups))
    # Related positive passages can suggest a different treatment of the same subject.
    alternatives = [r for r in rows if r["bedömning"] > 0 and r["källa"].split("/")[0] != exclude
                    and terms.intersection(r["drag"]) - {"text", "kort"}]
    return dict(stöd=round(score, 3), projekt=len(groups), exempel=[r for _, r in matches[:4]],
                alternativ=alternatives[:3] if any(r["bedömning"] < 0 for _, r in matches) else [])


def select(board, rows, exclude=None):
    candidates = []
    for i, start, end, desc in scenes(board):
        cues = tags(desc)
        risks = cues & {"landning", "försvinnande", "övergång", "humor", "ljudträff", "stoppur", "röst", "telefon"}
        evidence = match(rows, desc, exclude)
        score = len(risks) + 2 * ("landning" in risks) + 4 * max(0, -evidence["stöd"])
        mid = (start + end) / 2
        a = max(0, mid - 1.5)
        candidates.append((score, dict(scen=i, start=round(a, 3), slut=round(a + 3, 3),
                                       risk=sorted(risks), tidigare=evidence)))
    if not candidates:
        return None
    result = max(candidates, key=lambda x: x[0])[1]
    duration = max(s[2] for s in scenes(board))
    result["slut"] = min(duration, result["slut"])
    result["start"] = max(0, round(result["slut"] - 3, 3))
    return result
