"""Decides how much each person will like a place, and which place suits a group.

Two ways to predict one person's rating (1 to 5):
  rule_fit   a hand-written formula: the closer the place is to what you asked
             for, the higher the score. Used until there is a trained model.
  Model      a ridge regression trained on real ratings by ml/train.py. Only its
             numbers are loaded here, so the server doesn't need scikit-learn.
"""

import json
from dataclasses import dataclass
from pathlib import Path

TRAITS = ("noise", "crowd", "active")
MODEL_FILE = Path(__file__).parent / "model.json"

# How much the unhappiest person counts, compared with the group's average.
WORST_WEIGHT = 0.6


def rule_fit(person: dict, place: dict) -> float:
    gap = sum(abs(person[t] - place[t]) for t in TRAITS) / (10 * len(TRAITS))
    return 5 - 4 * gap


def features(person: dict, place: dict) -> list[float]:
    """Everything the model sees about one person and one place."""
    row = []
    for t in TRAITS:
        gap = (person[t] - place[t]) / 10
        row += [abs(gap), gap * gap, person[t] / 10, place[t] / 10]
    row += [person["budget"] / 3, place["price"] / 3]
    return row


@dataclass
class Model:
    intercept: float
    weights: list[float]
    means: list[float]
    scales: list[float]
    place_bias: dict[str, float]  # places people like more or less than expected
    report: dict

    @classmethod
    def load(cls, path: Path = MODEL_FILE) -> "Model | None":
        return cls(**json.loads(path.read_text())) if path.exists() else None

    def fit(self, person: dict, place: dict) -> float:
        x = features(person, place)
        score = self.intercept + self.place_bias.get(place["id"], 0.0)
        for value, mean, scale, weight in zip(x, self.means, self.scales, self.weights, strict=True):
            score += weight * (value - mean) / scale
        return min(5.0, max(1.0, score))


def allowed(people: list[dict], place: dict) -> bool:
    """Hard limits. One person under 19 or on a tight budget rules a place out."""
    if place["adults_only"] and not all(p["over_19"] for p in people):
        return False
    return place["price"] <= min(p["budget"] for p in people)


def group_score(fits: list[float]) -> float:
    return WORST_WEIGHT * min(fits) + (1 - WORST_WEIGHT) * sum(fits) / len(fits)


def rank(people: list[dict], places: list[dict], model: Model | None = None) -> list[dict]:
    """Best place for the whole group first."""
    predict = model.fit if model else rule_fit
    results = []
    for place in places:
        if not allowed(people, place):
            continue
        fits = [round(predict(p, place), 2) for p in people]
        results.append({"place": place, "fits": fits, "score": round(group_score(fits), 2)})
    return sorted(results, key=lambda r: (-r["score"], r["place"]["name"]))
