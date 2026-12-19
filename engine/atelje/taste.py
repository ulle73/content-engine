"""Parvisa val. Frys prognosen före röstning och utvärdera bara första exponeringen."""

import hashlib
import itertools
import json
import random
import sqlite3
from contextlib import contextmanager

import numpy as np
from sklearn.linear_model import LogisticRegression

from .local import now, root

LOOKS = ("Natur", "Film", "Svartvitt", "Skymning", "Guld")
FEATURES = (
    *LOOKS,
    "Stor text",
    "Centrerad text",
    "Stark kontrast",
    "Färgmättnad",
    "Ljus bild",
    "Rörelse",
    "Ljudstyrka",
    "Humor",
    "Berättarröst",
    "Praktisk effekt",
)


def variants():
    return [
        {"look": look, "large": large, "center": center}
        for look, large, center in itertools.product(LOOKS, (False, True), (False, True))
    ]


def features(image, style):
    rgb = np.asarray(image.resize((96, 120)), dtype=float) / 255
    gray = rgb @ [0.21, 0.72, 0.07]
    return (
        [int(style["look"] == v) for v in LOOKS]
        + [
            int(style["large"]),
            int(style["center"]),
            round(float(gray.std() * 3), 4),
            round(float(np.ptp(rgb, axis=2).mean()), 4),
            round(float(gray.mean()), 4),
        ]
        + [0.0] * 5
    )


@contextmanager
def db():
    conn = sqlite3.connect(root() / "val.sqlite3", timeout=15)
    conn.row_factory = sqlite3.Row
    try:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS pair(
            id INTEGER PRIMARY KEY, series TEXT NOT NULL, a TEXT NOT NULL, b TEXT NOT NULL,
            prediction TEXT, reason TEXT, winner TEXT, delta TEXT, created TEXT, voted TEXT,
            UNIQUE(series,a,b));
        CREATE TABLE IF NOT EXISTS exposed(hash TEXT PRIMARY KEY, after_pair INTEGER);
        CREATE TABLE IF NOT EXISTS choice(
            category TEXT, item TEXT, vote TEXT, at TEXT, PRIMARY KEY(category,item));
        """)
        conn.execute("BEGIN IMMEDIATE")
        yield conn
        conn.commit()
    finally:
        conn.close()


def learn(conn):
    rows = conn.execute("SELECT delta, a=winner FROM pair WHERE winner IN (a,b) ORDER BY id").fetchall()
    if not rows:
        return np.zeros(len(FEATURES))
    x = np.array([json.loads(r[0]) for r in rows])
    y = np.array([r[1] for r in rows])
    # Mirror each observation to remove left/right intercept bias.
    model = LogisticRegression(fit_intercept=False, C=0.5, max_iter=500)
    model.fit(np.vstack([x, -x]), np.r_[y, 1 - y])
    return model.coef_[0]


def explain(contrib):
    order = np.argsort(-abs(contrib))
    parts = [("+" if contrib[i] > 0 else "−") + FEATURES[i] for i in order[:3] if abs(contrib[i]) > 0.015]
    return ", ".join(parts) or "För få jämförbara val ännu"


def rank(items):
    with db() as conn:
        w = learn(conn)
    matrix = np.array([x["features"] for x in items])
    centered = (matrix - matrix.mean(axis=0)) * w
    ranked = [dict(x, score=round(float(row.sum()), 4), reason=explain(row)) for x, row in zip(items, centered)]
    return sorted(ranked, key=lambda x: -x["score"])


def reveal(items):
    """Öppen visning får aldrig räknas som ett senare blindtest."""
    with db() as conn:
        for item in items:
            conn.execute(
                """INSERT OR IGNORE INTO exposed
                SELECT ?,COALESCE(MAX(id),0) FROM pair WHERE voted IS NOT NULL""",
                (item["hash"],),
            )


def series_key(items):
    return hashlib.sha256("|".join(sorted(x["hash"] for x in items)).encode()).hexdigest()


def pair(items):
    series = series_key(items)
    choices = {x["hash"]: x for x in items}
    with db() as conn:
        history = [dict(x) for x in conn.execute("SELECT * FROM pair WHERE series=?", (series,))]
        pending = next((x for x in history if not x["voted"]), None)
        if not pending:
            used = {frozenset((x["a"], x["b"])) for x in history}
            exposed = {k for pair in used for k in pair}
            pairs = [(a, b) for a, b in itertools.combinations(choices, 2) if frozenset((a, b)) not in used]
            if not pairs:
                return None
            w = learn(conn)

            def diff(a, b):
                return np.subtract(choices[a]["features"], choices[b]["features"])

            random.SystemRandom().shuffle(pairs)
            a, b = min(pairs, key=lambda p: (sum(k in exposed for k in p), abs(diff(*p) @ w)))
            if random.SystemRandom().randrange(2):
                a, b = b, a
            delta = diff(a, b)
            score = delta @ w
            pred = None if abs(score) < 0.02 else a if score > 0 else b
            cursor = conn.execute(
                "INSERT INTO pair(series,a,b,prediction,reason,delta,created) VALUES(?,?,?,?,?,?,?)",
                (series, a, b, pred, explain(delta * w * np.sign(score)), json.dumps(delta.tolist()), now()),
            )
            pending = dict(conn.execute("SELECT * FROM pair WHERE id=?", (cursor.lastrowid,)).fetchone())
        return {"id": pending["id"], "a": choices[pending["a"]], "b": choices[pending["b"]]}


def vote(number, answer, items):
    if answer not in ("a", "b", "skip"):
        raise ValueError("Ogiltigt val.")
    with db() as conn:
        row = conn.execute("SELECT * FROM pair WHERE id=? AND voted IS NULL", (number,)).fetchone()
        if not row or row["series"] != series_key(items):
            raise ValueError("Jämförelsen är redan avgjord.")
        winner = row[answer] if answer != "skip" else "skip"
        conn.execute("UPDATE pair SET winner=?, voted=? WHERE id=?", (winner, now(), number))
        if answer == "skip" or not row["prediction"]:
            return "Ingen prognos räknades."
        return ("Rätt förutsagt. " if winner == row["prediction"] else "Fel förutsagt. ") + row["reason"]


def stats():
    with db() as conn:
        history = conn.execute("SELECT * FROM pair ORDER BY id").fetchall()
        exposed = dict(conn.execute("SELECT hash,after_pair FROM exposed"))
    seen, correct, total, choices, eligible = set(), 0, 0, 0, 0
    for row in history:
        new = all(k not in seen and exposed.get(k, row["id"]) >= row["id"] for k in (row["a"], row["b"]))
        seen.update((row["a"], row["b"]))
        if row["winner"] in (row["a"], row["b"]):
            choices += 1
            if new:
                eligible += 1
                if row["prediction"]:
                    total += 1
                    correct += row["prediction"] == row["winner"]
    return {
        "choices": choices,
        "correct": correct,
        "total": total,
        "eligible": eligible,
        "accuracy": f"{correct / total:.0%}" if total else "–",
    }


def choose(category, item, value):
    with db() as conn:
        conn.execute("INSERT OR REPLACE INTO choice VALUES(?,?,?,?)", (category, item, value, now()))


def selections(category):
    with db() as conn:
        return dict(conn.execute("SELECT item,vote FROM choice WHERE category=?", (category,)))


def segment(folder, film, version, start, duration, labels, index):
    """Samma händelse kan infalla olika sent i två klippningar."""
    import subprocess
    from pathlib import Path

    from PIL import Image

    from . import effects
    from .local import va

    meta = va.version(film, version)
    video = meta["filer"][0]
    source = Path(meta["mapp"]) / video["namn"]
    if not 0 <= start <= video["langd"] - duration + 0.01 or not 1 <= duration <= 12:
        raise ValueError("Händelsen måste rymmas i båda versionerna.")
    clip = folder / f"scen-{index}.mp4"
    effects.ff(
        "-ss",
        start,
        "-i",
        source,
        "-t",
        duration,
        "-vf",
        "scale=540:-2,fps=30",
        "-c:v",
        "libx264",
        "-threads",
        2,
        "-c:a",
        "aac",
        "-movflags",
        "+faststart",
        clip,
    )
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(clip),
            "-vf",
            "fps=8,scale=96:120",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ],
        timeout=60,
    )
    frames = np.frombuffer(raw, dtype=np.uint8).reshape((-1, 120, 96, 3))
    vec = features(Image.fromarray(frames[len(frames) // 2]), dict(look="", large=False, center=False))
    vec[-5] = float(np.mean(np.abs(np.diff(frames.astype(float), axis=0)))) / 32
    if any(s["codec_type"] == "audio" for s in effects.probe(clip)["streams"]):
        audio = subprocess.check_output(
            ["ffmpeg", "-v", "error", "-i", str(clip), "-ac", "1", "-f", "f32le", "-"], timeout=60
        )
        if audio:
            vec[-4] = float(np.mean(np.frombuffer(audio, dtype="<f4") ** 2) ** 0.5) * 5
    vec[-3:] = [int(x in labels) for x in ("humor", "voice", "real")]
    return {"id": index, "file": clip.name, "version": version, "hash": va.sha256(clip), "features": vec}
