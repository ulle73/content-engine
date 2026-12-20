"""Local film preferences. Never fit on text, project names, version numbers or AI verdicts."""

from collections import Counter, defaultdict
from itertools import combinations

import numpy as np
from sklearn.linear_model import LogisticRegression

from engine.filmprov import FilmDrag

from . import film_features

NAMES = tuple(FilmDrag.model_fields)
TITLES = ("dramaturgi", "humor", "originalitet", "typografi", "tajming", "effekternas trovärdighet", "ljud och bild")


def vector(drag):
    # Not attempting a joke, for example, is neither a good nor a bad joke.
    return np.array([0.0 if drag[k] is None else (drag[k] - 3) / 2 for k in NAMES])


def examples(samples):
    """Keep connected components together, even across a chain of shared answers or files."""
    links = defaultdict(set)
    for row in samples:
        group = {row["film"], *row.get("relaterade", []), *("sha:" + h for h in row["hashes"])}
        for member in group:
            links[member].update(group)
    groups = {}
    for key in links:
        if key in groups:
            continue
        component, todo = set(), {key}
        while todo:
            member = todo.pop()
            component.add(member)
            todo.update(links[member] - component)
        for member in component:
            groups[member] = component

    rows = []
    for row in samples:
        features = [film_features.load(h) for h in row["hashes"]]
        if not features or None in features:
            continue
        rows.append(dict(film=row["film"], group=groups[row["film"]], y=row["y"], weight=row.get("vikt", 1),
                         x=np.mean([vector(d) for d in features], axis=0)))
    return rows


def fit(rows):
    for label in (0, 1):
        if len({frozenset(r["group"]) for r in rows if r["y"] == label}) < 2:
            return None
    counts = Counter(r["film"] for r in rows)
    # Equal weight for each class and at most one vote per project before class balancing.
    y = np.array([r["y"] for r in rows])
    weights = np.array([float(r["weight"]) / counts[r["film"]] for r in rows])
    total = weights.sum()
    for label in (0, 1):
        weights[y == label] *= total / (2 * weights[y == label].sum())
    return LogisticRegression(C=0.5).fit(np.stack([r["x"] for r in rows]), y, sample_weight=weights)


def predict(model, x):
    return float(model.intercept_[0] + x @ model.coef_[0])


def validate(rows):
    """Hold out both entire projects before ranking. Compare to the untrained mean on the same pairs."""
    by_project = defaultdict(list)
    for row in rows:
        by_project[row["film"]].append(row)
    results, baseline = defaultdict(list), defaultdict(list)
    singles = []
    for film, held in by_project.items():
        model = fit([r for r in rows if film not in r["group"]])
        if model is not None:
            for r in held:
                score = predict(model, r["x"])
                singles.append((int(score > 0) if score else None, r["y"]))

    for a, b in combinations(sorted(by_project), 2):
        if b in by_project[a][0]["group"]:
            continue
        model = fit([r for r in rows if r["group"].isdisjoint((a, b))])
        if model is None:
            continue
        for left in by_project[a]:
            for right in by_project[b]:
                diff = predict(model, left["x"]) - predict(model, right["x"])
                generic = left["x"].mean() - right["x"].mean()
                direction = left["y"] - right["y"]
                if direction:
                    for table, delta in ((results, diff), (baseline, generic)):
                        table[a, b].append(0.5 if abs(delta) < 1e-10 else float(delta * direction > 0))

    def average(table):
        return round(float(np.mean([np.mean(pair) for pair in table.values()])), 4) if table else None

    score = average(results)
    return dict(projektpar=len(results), jämförelser=sum(map(len, results.values())),
                rätt=sum(map(sum, results.values())), oavgjorda=sum(v.count(0.5) for v in results.values()),
                andel=score, utan_inlärning=average(baseline),
                enskilda=len(singles), enskilda_rätt=sum(g == y for g, y in singles),
                ja_rätt=sum(g == y == 1 for g, y in singles), ja=sum(y for _, y in singles),
                aktiv=score is not None and score > 0.5)


def reasons(contrib):
    top = sorted(range(len(TITLES)), key=lambda i: -abs(contrib[i]))
    return [("+" if contrib[i] > 0 else "−") + TITLES[i] for i in top[:3] if abs(contrib[i]) > 0.015]


def report(samples):
    rows = examples(samples)
    test = validate(rows)
    model = fit(rows) if test["aktiv"] else None
    return dict(omdömen=len(rows), saknas=len(samples) - len(rows), projekt=len({r["film"] for r in rows}),
                blindtest=test, samband=reasons(model.coef_[0]) if model else [])


def forecast(samples, film, hashes, scores):
    """New film. Withhold its whole group from both the activation test and the final fit."""
    excluded = {film, *("sha:" + h for h in hashes)}
    rows = [r for r in examples(samples) if r["group"].isdisjoint(excluded)]
    test = validate(rows)
    model = fit(rows) if test["aktiv"] else None
    if model is None:
        return {"prognos": "osäker", "blindtest": test}
    x = np.mean([vector(s) for s in scores], axis=0)
    score = predict(model, x)
    return dict(prognos="godkänd" if score > 0 else "underkänd" if score < 0 else "osäker",
                bidrag=reasons(x * model.coef_[0]), blindtest=test, omdömen=len(rows))
