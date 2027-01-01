"""Uses made-up ratings with a known pattern to check the training code works.
These say nothing about how good the model is on real people."""

import random

from ml import train as t
from senergy.matching import TRAITS, Model


def fake_rows(likes, people=30, places=12, seed=1):
    rng = random.Random(seed)
    spots = [{"id": f"p{i}", "price": 1, **{k: rng.randint(0, 10) for k in TRAITS}} for i in range(places)]
    rows = []
    for w in range(people):
        who = {
            "noise": rng.randint(0, 10),
            "crowd": rng.randint(0, 10),
            "active": rng.randint(0, 10),
            "budget": 3,
        }
        rows += [
            {"who": str(w), "person": who, "place": s, "stars": min(5, max(1, round(likes(who, s, rng))))}
            for s in spots
        ]
    return rows


def only_noise_matters(who, spot, rng):
    return 5 - 0.45 * abs(who["noise"] - spot["noise"]) + rng.gauss(0, 0.3)


def test_model_learns_a_pattern_the_rule_gets_wrong():
    rows = fake_rows(only_noise_matters)
    results = t.evaluate(rows)
    assert results["model"]["error"] < results["rule"]["error"]
    assert results["model"]["order"] > results["average"]["order"]
    assert t.passes(results, 30, len(rows)) == []


def test_random_ratings_do_not_look_like_a_discovery():
    results = t.evaluate(fake_rows(lambda w, s, rng: rng.randint(1, 5)))
    assert 0.4 < results["model"]["order"] < 0.6


def test_small_samples_never_pass():
    good = {"model": {"error": 0.1}, "rule": {"error": 1}, "average": {"error": 1}}
    assert len(t.passes(good, 5, 40)) == 2


def test_nobody_is_in_both_training_and_testing(monkeypatch):
    rows, seen = fake_rows(only_noise_matters, people=10), []
    real = t.train
    monkeypatch.setattr(t, "train", lambda r: seen.append({x["who"] for x in r}) or real(r))
    t.evaluate(rows)
    everyone = {r["who"] for r in rows}
    held_out = [everyone - s for s in seen]
    assert set.union(*held_out) == everyone
    assert sum(map(len, held_out)) == len(everyone)


def test_order_score():
    rows = [{"who": "a", "stars": s} for s in (1, 3, 5)]
    assert t.score(rows, [1, 3, 5])["order"] == 1
    assert t.score(rows, [5, 3, 1])["order"] == 0
    assert t.score(rows, [2, 2, 2])["order"] == 0.5


def test_saved_model_gives_the_same_answers(tmp_path):
    import json

    rows = fake_rows(only_noise_matters)
    model = t.train(rows)
    (tmp_path / "m.json").write_text(json.dumps(model.__dict__))
    again = Model.load(tmp_path / "m.json")
    assert again.fit(rows[0]["person"], rows[0]["place"]) == model.fit(rows[0]["person"], rows[0]["place"])
