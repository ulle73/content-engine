"""Lokal förträning. Ett annonsval är en observation, aldrig ett påhittat A/B-par."""

import hashlib
import re
import subprocess
from collections import Counter, defaultdict

import numpy as np
from PIL import Image, ImageOps
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

from . import creative
from .chat_collect import AUTO
from .local import read, root, save, va

SCHEMA = 11
MEASUREMENT_VERSION = 2


def inputs():
    """Local sources and isolated blind features, never review reports or A/B votes."""
    bank = va.REPO / "library"
    work = va.WORK
    paths = [bank / "smak/jonas.md", work / "FILMER.md", root() / "chattomdomen.json", root() / AUTO]
    paths.extend(sorted((bank / "annonser/omgangar").glob("*.json")))
    paths.extend(sorted((work / "_annonser").glob("*/sida/bilder/*.jpg")))
    paths.extend(sorted(work.glob("*/versioner/v*/meta.json")))
    paths.extend(sorted(work.glob("*/versioner/v*/granskning.json")))
    paths.extend(sorted(work.glob("*/versioner/v*/kalla/film.json")))
    paths.extend(sorted(work.glob("*/resultat/*.mp4")))
    paths.extend(sorted(work.glob("*/versioner/v*/*.mp4")))
    paths.extend(sorted((root() / "filmdrag").glob("*.json")))
    digest = hashlib.sha256()
    for path in paths:
        if path.is_file():
            info = path.stat()
            digest.update(f"{path}|{info.st_mtime_ns}|{info.st_size}\n".encode())
    return paths, digest.hexdigest()


def observations(files):
    from scripts.annonser import LIKA_BITAR, avtryck

    from .taste import features

    candidates = defaultdict(list)
    for path in files:
        if path.parent.name != "omgangar" or path.suffix != ".json":
            continue
        for ad in read(path)["annonser"]:
            if ad.get("status") not in ("ja", "nej"):
                continue
            key = ad.get("avtryck", "")
            if re.fullmatch("[0-9a-f]{64}", key):
                candidates[key].append((path.stem, ad))
    rows = []
    skipped = Counter()
    for key, group in sorted(candidates.items()):
        if len({r["status"] for _, r in group}) > 1:
            skipped["motstridiga"] += 1
            continue
        for batch, ad in group:
            name = ad.get("fil", "")
            if not re.fullmatch(r"\d+\.jpg", name):
                continue
            path = va.WORK / "_annonser" / batch / "sida/bilder" / name
            try:
                if (int(avtryck(path), 16) ^ int(key, 16)).bit_count() > LIKA_BITAR:
                    continue
                with Image.open(path) as im:
                    rgb = ImageOps.exif_transpose(im).convert("RGB")
                    vec = features(rgb, dict(look="", large=False, center=False))[7:10]
            except (OSError, ValueError):
                continue
            company = re.sub(r"\W+", "", ad.get("foretag", "").casefold())
            rows.append(dict(x=vec, y=int(ad["status"] == "ja"), company=company, batch=batch))
            break
        else:
            skipped["saknad_eller_ändrad_bild"] += 1
    return rows, dict(skipped)


def train(rows):
    x = np.asarray([r["x"] for r in rows])
    y = np.asarray([r["y"] for r in rows])
    report = dict(ja=int(y.sum()), nej=int(len(y) - y.sum()), vikt=[0.0] * 3)
    if len(set(y)) != 2:
        return report
    for group in ("company", "batch"):
        groups = [r[group] for r in rows]
        n = min(5, len(set(groups)))
        if n < 2:
            continue
        # Compare within the held-out fold. Never compare scores from different fits.
        comparisons = correct = 0
        for left, right in GroupKFold(n_splits=n).split(x, y, groups):
            if len(set(y[left])) != 2 or len(set(y[right])) != 2:
                continue
            model = LogisticRegression(class_weight="balanced").fit(x[left], y[left])
            count = int((y[right] == 1).sum() * (y[right] == 0).sum())
            correct += count * roc_auc_score(y[right], model.decision_function(x[right]))
            comparisons += count
        if comparisons:
            report[group] = round(correct / comparisons, 4)
    if min(report.get(k, 0) for k in ("company", "batch")) > 0.5:
        model = LogisticRegression(class_weight="balanced").fit(x, y)
        report["vikt"] = model.coef_[0].round(6).tolist()
    return report


def approved_files(index):
    """Only unqualified film approvals naming exact files. Never transfer project status to all edits."""
    for line in index.splitlines():
        parts = [s.strip() for s in line.split("|")]
        if len(parts) < 6 or not re.match(r"^✅\s+godkänd\b", parts[4], re.I):
            continue
        slug = re.match(r"^\x60([\w.-]+)/\x60", parts[2])
        if not slug or slug[1].startswith("."):
            continue
        for name in re.findall(r"\x60(resultat/[\w .-]+\.mp4)\x60", parts[3]):
            path = va.WORK / slug[1] / name
            if path.is_file():
                yield (slug[1], va.sha256(path)), parts[4]


CHAT_LABELS = {"positiv": 1, "negativ": 0, "positiv med förbehåll": 1}


def checked_refs(row, archive, verified):
    """Match curated local excerpts to immutable versions, never by date or filename alone."""
    if row["roll"] != "user" or row["program"] not in ("Claude", "Codex"):
        raise ValueError
    if row["typ"] not in (*CHAT_LABELS, "detalj") or not re.fullmatch("[0-9a-f]{64}", row["meddelande"]):
        raise ValueError
    if not all(isinstance(row[k], str) and row[k].strip() for k in ("citat", "ämne", "session")):
        raise ValueError
    if not isinstance(row["rad"], int) or row["rad"] < 1:
        raise ValueError
    refs = tuple(sorted(row["versioner"]))
    if len({ref.split("/")[0] for ref in refs}) != 1:
        raise ValueError
    for ref in refs:
        folder, items = archive[ref]
        if not items or [item["sha256"] for item in items] != row["versioner"][ref]:
            raise ValueError
        if ref not in verified:
            for item in items:
                path = (folder / item["namn"]).resolve()
                if (
                    path.parent != folder.resolve()
                    or path.suffix.lower() != ".mp4"
                    or va.sha256(path) != item["sha256"]
                ):
                    raise ValueError
            verified.add(ref)
    return refs


def message_id(row):
    # Short replies such as "Godkänd" can be repeated for different deliveries.
    return row["session"], row["rad"], row["meddelande"]


def add_chats(path, archive, decisions, counts, docs, known, samples):
    rows = []
    for source in (path, path.with_name(AUTO)):
        if not source.is_file():
            continue
        try:
            batch = read(source)
            if not isinstance(batch, list):
                raise ValueError
            rows.extend(batch)
        except (ValueError, OSError):
            counts["oläsbar_chattfil"] += 1

    seen, verified = set(), set()
    groups = defaultdict(list)
    by_ref = defaultdict(set)
    for row in rows:
        try:
            refs = checked_refs(row, archive, verified)
        except (ValueError, TypeError, KeyError, OSError):
            counts["ogiltiga_chattkopplingar"] += 1
            continue
        key = (message_id(row), refs[0].split("/")[0])
        if key in seen:
            continue
        seen.add(key)
        known.update(refs)
        label = row["typ"]
        docs.append(
            dict(källa=", ".join(refs), beslut=label, källa_beslut="chatt", text=row["citat"], ändring=row["ämne"])
        )
        if label == "detalj":
            counts["chattdetaljer"] += 1
            continue
        groups[refs].append(row)
        for ref in refs:
            by_ref[ref].add(refs)

    counts["chattmeddelanden"] = len({key[0] for key in seen})
    counts["chattprojekt"] = len({key[1] for key in seen})
    counts["chattversioner"] = len(verified)
    # One opinion about two films is shared evidence. Keep both out of each other's test fold.
    related = defaultdict(set)
    for refs, group in groups.items():
        for row in group:
            related[message_id(row)].add(refs[0].split("/")[0])
    for refs, group in groups.items():
        labels = {CHAT_LABELS[r["typ"]] for r in group}
        if len(labels) != 1 or any(len(by_ref[ref]) > 1 for ref in refs):
            counts["chattkonflikter"] += 1
            continue
        y = labels.pop()
        if any(ref in decisions for ref in refs):
            conflict = any(ref in decisions and decisions[ref] != y for ref in refs)
            counts["chattkonflikter" if conflict else "redan_bedömda"] += 1
            continue
        try:
            vectors = [measure_file(archive[ref][0], item) for ref in refs for item in archive[ref][1]]
        except (ValueError, KeyError, OSError, subprocess.SubprocessError):
            counts["oläsbara_chattgrupper"] += 1
            continue
        projects = set().union(*(related[message_id(r)] for r in group))
        qualified = all(r["typ"] == "positiv med förbehåll" for r in group)
        samples.append(
            dict(
                film=refs[0].split("/")[0],
                version=",".join(r.split("/")[1] for r in refs),
                hashes=sorted({item["sha256"] for ref in refs for item in archive[ref][1]}),
                x=np.mean(vectors, axis=0).tolist(),
                y=y,
                relaterade=sorted(projects),
                vikt=(0.5 if qualified else 1.0) / len(projects),
            )
        )
        counts["nya_chattomdömen"] += 1
        if qualified:
            counts["med_förbehåll"] += 1


def film_history(files, index, sections=None):
    comments = []
    approved = dict(approved_files(index))
    counts = Counter()
    docs = []
    known = set()
    samples = []
    archive, decisions = {}, {}
    for p in files:
        if p.name != "meta.json":
            continue
        meta = read(p)
        film = p.parents[2].name
        if film.startswith(("_", ".")):
            continue
        counts["versioner"] += 1
        ref = f"{film}/{p.parent.name}"
        archive[ref] = (p.parent, meta.get("filer", []))
        gpath = p.with_name("granskning.json")
        g = read(gpath) if gpath.exists() else {}
        notes = g.get("kommentarer", [])
        own = [c["text"] for c in notes if c.get("av") == "Jonas" and c.get("text")]
        counts["kommentarer"] += len(own)
        comments.extend((ref, c["text"], c.get("tid")) for c in notes if c.get("av") == "Jonas" and c.get("text"))
        status = g.get("status")
        source = ""
        if va.beslut(g) and g.get("status_kalla") != "verifierad chatt":
            source = "granskning.json"
            counts["direkta"] += 1
        elif (
            status in (None, "utkast")
            and not notes
            and not g.get("status_datum")
            and any((film, f.get("sha256")) in approved for f in meta.get("filer", []))
        ):
            status, source = "godkänd", "FILMER.md"
            counts["filmregister"] += 1
        else:
            status = ""
        if va.nollstalld(g):
            decisions[ref] = None
        if status:
            counts[status] += 1
            decisions[ref] = int(status == "godkänd")
            vectors = []
            hashes = []
            for item in meta.get("filer", []):
                if source == "FILMER.md" and (film, item.get("sha256")) not in approved:
                    continue
                try:
                    vectors.append(measure_file(p.parent, item))
                    hashes.append(item["sha256"])
                except (ValueError, KeyError, OSError, subprocess.SubprocessError):
                    counts["oläsbara_filer"] += 1
            if vectors:
                samples.append(
                    dict(
                        film=film,
                        version=p.parent.name,
                        hashes=sorted(set(hashes)),
                        x=np.mean(vectors, axis=0).tolist(),
                        y=int(status == "godkänd"),
                    )
                )
        desc = meta.get("andring") or meta.get("titel") or ""
        # A recorded choice of e.g. a font is contextual, not a verdict on a film.
        if not (status or own or re.search(r"\bJonas(?:[: ]+(?:val|gillar|vill)|:)", desc, re.I)):
            continue
        known.add(ref)
        docs.append(
            dict(
                källa=ref, beslut=status or "detalj", källa_beslut=source, text=" ".join(own)[:600], ändring=desc[:360]
            )
        )
    add_chats(root() / "chattomdomen.json", archive, decisions, counts, docs, known, samples)
    if sections is not None:
        from .moments import learn

        comments.extend((d["källa"], d["text"], None) for d in docs if d["källa_beslut"] == "chatt")
        sections.extend(learn(archive, comments))
        counts["ögonblick"] = len(sections)
    counts["uppmätta"] = len(samples)
    counts["projekt"] = len({row["film"] for row in samples})
    return dict(counts), docs, sorted(known), samples


def measure_file(folder, item):
    from .taste import measure

    path = folder / item["namn"]
    if path.suffix.lower() != ".mp4" or path.resolve().parent != folder.resolve():
        raise ValueError("Fel sökväg i arkivet")
    info = path.stat()
    key = item["sha256"]
    if not re.fullmatch("[0-9a-f]{64}", key):
        raise ValueError("Saknar kontrollsumma")
    directory = root() / "mätningar"
    directory.mkdir(exist_ok=True)
    file = directory / (key + ".json")
    stamp = [MEASUREMENT_VERSION, info.st_size, info.st_mtime_ns]
    if file.exists():
        try:
            cached = read(file)
            if cached["stamp"] == stamp:
                return cached["x"]
        except (ValueError, KeyError, TypeError):
            pass
    if va.sha256(path) != key:
        raise ValueError("Ändrad version")
    x = measure(path)[7:12]
    if not np.isfinite(x).all():
        raise ValueError("Ogiltig mätning")
    save(file, dict(stamp=stamp, x=x))
    return x


def film_weights(samples, exclude=None):
    """Treat versions of one project as a single unit of evidence."""
    rows = [s for s in samples if s["film"] != exclude and exclude not in s.get("relaterade", [])]
    n = Counter(s["film"] for s in rows)
    # Require independent projects in each class. Do not copy the ad model to a film.
    if any(len({s["film"] for s in rows if s["y"] == label}) < 2 for label in (0, 1)):
        return np.zeros(5)
    x = np.asarray([s["x"] for s in rows])
    y = np.asarray([s["y"] for s in rows])
    weights = np.array([s.get("vikt", 1) / n[s["film"]] for s in rows])
    model = LogisticRegression(C=0.5).fit(x, y, sample_weight=weights)
    return model.coef_[0]


def film_test(samples):
    """Compare opposite verdicts with both projects and shared reviews held out."""
    results = defaultdict(list)
    for yes in samples:
        if not yes["y"]:
            continue
        for no in samples:
            if no["y"] or yes["film"] == no["film"]:
                continue
            pair = yes["film"], no["film"]
            held = set(pair)
            train_rows = [s for s in samples if held.isdisjoint(s.get("relaterade", [s["film"]]))]
            weights = film_weights(train_rows)
            if not weights.any():
                continue
            diff = (np.asarray(yes["x"]) - no["x"]) @ weights
            results[pair].append(1.0 if diff > 0 else 0.5 if diff == 0 else 0.0)
    # A project with many exports should not dominate the validation result.
    scores = [np.mean(values) for values in results.values()]
    score = float(np.mean(scores)) if scores else 0
    return dict(
        projektpar=len(scores),
        jämförelser=sum(map(len, results.values())),
        rätt=sum(map(sum, results.values())),
        andel=round(score, 4) if scores else None,
        aktiv=score > 0.5,
    )


def notes(text):
    # Annonsval in the Markdown is an automatic copy of the JSON register.
    body = text.split("<!-- ANNONSVAL START -->", 1)[0]
    docs = []
    for line in body.splitlines():
        if line.startswith("- "):
            docs.append(dict(källa="jonas.md", text=line[2:]))
        elif docs and line.startswith("  "):
            docs[-1]["text"] += " " + line.strip()
    return docs


def profile(refresh=False):
    paths, fingerprint = inputs()
    cache = root() / "historik.json"
    if not refresh and cache.exists():
        try:
            old = read(cache)
            if old.get("schema") == SCHEMA and old.get("signature") == fingerprint:
                return old
        except (ValueError, OSError, AttributeError):
            pass
    ads, skipped = observations(paths)
    text, index = [p.read_text(encoding="utf-8-sig") if p.exists() else "" for p in paths[:2]]
    sections = []
    films, feedback, known, samples = film_history(paths, index, sections)
    films["blindtest"] = film_test(samples)
    films["kreativ"] = creative.report(samples)
    films["vikt"] = film_weights(samples).round(6).tolist() if films["blindtest"]["aktiv"] else [0.0] * 5
    examples = notes(text)
    result = dict(
        schema=SCHEMA,
        signature=fingerprint,
        annonser=train(ads),
        utelämnade=skipped,
        filmer=films,
        anteckningar=len(examples),
        exempel=examples + feedback,
        kända=known,
        mätningar=samples,
        ögonblick=sections,
    )
    save(cache, result)
    return result


def summary(data):
    return {
        "annonser": {k: v for k, v in data["annonser"].items() if k != "vikt"},
        "filmer": {k: v for k, v in data["filmer"].items() if k != "vikt"},
        "anteckningar": data["anteckningar"],
        "utelämnade": data["utelämnade"],
    }


def relevant(data, brief):
    docs = data["exempel"]
    if not docs or not brief:
        return []

    def clean(s):
        return re.sub(
            r"\b(en|ett|till|den|för|om|av|gör|med|och|ska|som|annons|film|golfkuponger)\b", " ", s.casefold()
        )

    corpus = [clean(row["källa"] + " " + row["text"] + " " + row.get("ändring", "")) for row in docs]
    tf = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
    matrix = tf.fit_transform(corpus)
    scores = (matrix @ tf.transform([clean(brief)]).T).toarray().ravel()
    return [docs[n] for n in np.argsort(-scores)[:5] if scores[n] > 0.06]
