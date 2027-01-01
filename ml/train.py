"""Train the matching model on real ratings, and only keep it if it earns it.

    python -m ml.train            test the model and print the results
    python -m ml.train --save     also write senergy/model.json, if it passes

The question being tested: for a person the model has NEVER seen, how well does
it predict their ratings from their answers alone? So people are split into
groups, and nobody is ever in both the training and the testing half.

It has to beat two simple methods on the same people:
  rule     the hand-written formula in senergy/matching.py
  average  give everyone the place's average rating
"""

import argparse
import json
import os
from collections import defaultdict
from datetime import date
from itertools import combinations

import numpy as np
import psycopg
from psycopg.rows import dict_row
from sklearn.linear_model import Ridge
from sklearn.model_selection import GridSearchCV, GroupKFold
from sklearn.preprocessing import StandardScaler

from senergy.matching import MODEL_FILE, Model, features, rule_fit

MIN_RATERS = 20
MIN_RATINGS = 150
ALPHAS = [1, 3, 10, 30, 100]
PLACE_SHRINK = 5  # a place needs several ratings before its bias counts for much

QUERY = """
SELECT r.stars, r.person_id::text AS person_id,
       p.noise AS p_noise, p.crowd AS p_crowd, p.active AS p_active, p.budget,
       l.id, l.noise, l.crowd, l.active, l.price
FROM ratings r
JOIN people p ON p.id = r.person_id
JOIN places l ON l.id = r.place_id
ORDER BY r.person_id, l.id
"""


def load(url: str) -> list[dict]:
    with psycopg.connect(url, row_factory=dict_row) as conn:
        rows = conn.execute(QUERY).fetchall()
    return [
        {
            "stars": r["stars"],
            "who": r["person_id"],
            "person": {
                "noise": r["p_noise"],
                "crowd": r["p_crowd"],
                "active": r["p_active"],
                "budget": r["budget"],
            },
            "place": {k: r[k] for k in ("id", "noise", "crowd", "active", "price")},
        }
        for r in rows
    ]


def train(rows: list[dict]) -> Model:
    x = np.array([features(r["person"], r["place"]) for r in rows])
    y = np.array([r["stars"] for r in rows], dtype=float)
    groups = [r["who"] for r in rows]

    scaler = StandardScaler().fit(x)
    search = GridSearchCV(
        Ridge(),
        {"alpha": ALPHAS},
        scoring="neg_mean_absolute_error",
        cv=GroupKFold(min(5, len(set(groups)))),
    ).fit(scaler.transform(x), y, groups=groups)
    ridge = search.best_estimator_

    left_over = defaultdict(list)
    for r, error in zip(rows, y - ridge.predict(scaler.transform(x)), strict=True):
        left_over[r["place"]["id"]].append(error)
    bias = {k: float(sum(v) / (len(v) + PLACE_SHRINK)) for k, v in left_over.items()}

    return Model(
        intercept=float(ridge.intercept_),
        weights=ridge.coef_.tolist(),
        means=scaler.mean_.tolist(),
        scales=scaler.scale_.tolist(),
        place_bias=bias,
        report={},
    )


def place_average(rows: list[dict]):
    overall = sum(r["stars"] for r in rows) / len(rows)
    stars = defaultdict(list)
    for r in rows:
        stars[r["place"]["id"]].append(r["stars"])
    means = {k: sum(v) / len(v) for k, v in stars.items()}
    return lambda person, place: means.get(place["id"], overall)


def score(rows: list[dict], guesses: list[float]) -> dict:
    """error: how many stars off, on average.
    order: when someone rated two places differently, how often the better one
    was put first. A coin flip gets 0.5."""
    by_person = defaultdict(list)
    for r, g in zip(rows, guesses, strict=True):
        by_person[r["who"]].append((r["stars"], g))
    right = pairs = 0.0
    for rated in by_person.values():
        for (s1, g1), (s2, g2) in combinations(rated, 2):
            if s1 != s2:
                pairs += 1
                right += 0.5 if g1 == g2 else float((s1 > s2) == (g1 > g2))
    error = sum(abs(r["stars"] - g) for r, g in zip(rows, guesses, strict=True)) / len(rows)
    return {"error": round(error, 3), "order": round(right / pairs, 3) if pairs else None}


def evaluate(rows: list[dict]) -> dict:
    groups = [r["who"] for r in rows]
    guesses = {name: [0.0] * len(rows) for name in ("model", "rule", "average")}
    for train_i, test_i in GroupKFold(min(5, len(set(groups)))).split(rows, groups=groups):
        seen = [rows[i] for i in train_i]
        predict = {"model": train(seen).fit, "rule": rule_fit, "average": place_average(seen)}
        for i in test_i:
            for name, fn in predict.items():
                guesses[name][i] = fn(rows[i]["person"], rows[i]["place"])
    return {name: score(rows, g) for name, g in guesses.items()}


def passes(results: dict, raters: int, ratings: int) -> list[str]:
    """Reasons not to use the model. An empty list means it's good to go."""
    problems = []
    if raters < MIN_RATERS:
        problems.append(f"only {raters} raters, need {MIN_RATERS}")
    if ratings < MIN_RATINGS:
        problems.append(f"only {ratings} ratings, need {MIN_RATINGS}")
    for other in ("rule", "average"):
        if results["model"]["error"] >= results[other]["error"]:
            problems.append(f"doesn't beat '{other}' on error")
    return problems


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("--save", action="store_true")
    save = args.parse_args().save

    rows = load(os.environ["DATABASE_URL"])
    raters = len({r["who"] for r in rows})
    print(f"{len(rows)} ratings from {raters} people\n")
    if raters < 6:
        raise SystemExit("Not enough people to test anything yet. Get at least 6.")

    results = evaluate(rows)
    print(f"{'':10}{'stars off':>10}{'right order':>13}")
    for name, r in results.items():
        order = "n/a" if r["order"] is None else f"{r['order']:.0%}"
        print(f"{name:10}{r['error']:>10.2f}{order:>13}")

    problems = passes(results, raters, len(rows))
    if problems:
        print("\nNot using the model yet: " + "; ".join(problems) + ".")
    elif not save:
        print("\nThe model passes. Run again with --save to use it.")
    else:
        model = train(rows)
        model.report = {
            "raters": raters,
            "ratings": len(rows),
            "trained": date.today().isoformat(),
            "results": results,
        }
        MODEL_FILE.write_text(json.dumps(model.__dict__, indent=1) + "\n")
        print(f"\nSaved {MODEL_FILE.name}. Commit and push it to go live.")


if __name__ == "__main__":
    main()
