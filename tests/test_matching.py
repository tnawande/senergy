import pytest

from senergy.matching import Model, allowed, features, group_score, rank, rule_fit


def person(noise=5, crowd=5, active=5, budget=3, over_19=True):
    return locals()


def place(id="x", noise=5, crowd=5, active=5, price=1, adults_only=False):
    return {**locals(), "name": id}


def test_rule_runs_from_5_for_a_perfect_match_to_1_for_the_opposite():
    assert rule_fit(person(), place()) == 5
    assert rule_fit(person(0, 0, 0), place(noise=10, crowd=10, active=10)) == 1


def test_closer_places_score_higher():
    me = person(noise=2)
    assert rule_fit(me, place(noise=3)) > rule_fit(me, place(noise=8))


def test_one_miserable_person_outweighs_two_happy_ones():
    assert group_score([5, 5, 1]) < group_score([3.5, 3.5, 3.5])


def test_group_gets_the_compromise_not_one_persons_favourite():
    quiet, loud = person(1, 1, 1), person(9, 9, 9)
    places = [place("library", 1, 1, 1), place("club", 9, 9, 9), place("pub", 5, 5, 5)]
    assert rank([quiet, loud], places)[0]["place"]["id"] == "pub"


def test_one_person_under_19_rules_out_19_plus_places():
    club = place(adults_only=True)
    assert allowed([person(), person()], club)
    assert not allowed([person(), person(over_19=False)], club)


def test_the_tightest_budget_wins():
    assert not allowed([person(budget=3), person(budget=0)], place(price=1))
    assert allowed([person(budget=3), person(budget=0)], place(price=0))


def test_fits_come_back_in_the_same_order_as_people():
    fits = rank([person(0, 0, 0), person(10, 10, 10)], [place(noise=0, crowd=0, active=0)])[0]["fits"]
    assert fits == [5, 1]


def model(**changes):
    n = len(features(person(), place()))
    return Model(
        **{
            "intercept": 3.0,
            "weights": [0.0] * n,
            "means": [0.0] * n,
            "scales": [1.0] * n,
            "place_bias": {},
            "report": {},
            **changes,
        }
    )


def test_model_adds_what_it_learned_about_a_place():
    m = model(place_bias={"x": 0.5})
    assert m.fit(person(), place("x")) == 3.5
    assert m.fit(person(), place("new-place")) == 3


@pytest.mark.parametrize("start, shown", [(9.0, 5.0), (-4.0, 1.0)])
def test_model_never_leaves_the_1_to_5_range(start, shown):
    assert model(intercept=start).fit(person(), place()) == shown
