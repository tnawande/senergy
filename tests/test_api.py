from concurrent.futures import ThreadPoolExecutor

import psycopg

from senergy import db
from senergy.main import app, hash_token

from .conftest import ANSWERS, URL


def start(client, who, **plan):
    r = client.post("/api/plans", json={"title": "Friday", **plan}, headers=who)
    assert r.status_code == 201, r.text
    return f"/api/plans/{r.json()['id']}"


def test_the_whole_way_through(client, person):
    ana, ben = person(name="Ana", noise=2), person(name="Ben", noise=8)
    plan = start(client, ana)
    assert client.get(plan, headers=ana).json()["matches"] == []  # one person isn't a group

    view = client.put(f"{plan}/seat", headers=ben).json()
    assert [s["name"] for s in view["seats"]] == ["Ana", "Ben"]
    top = view["matches"][0]
    assert len(top["fits"]) == 2
    assert view["matches"] == sorted(view["matches"], key=lambda m: -m["score"])

    choice = {"place_id": top["place"]["id"]}
    view = client.put(f"{plan}/vote", json=choice, headers=ben).json()
    assert view["seats"][1]["vote"] == choice["place_id"]

    assert client.put(f"{plan}/pick", json=choice, headers=ben).status_code == 403
    assert client.put(f"{plan}/pick", json=choice, headers=ana).json()["picked_place"] == choice["place_id"]
    assert client.put(f"{plan}/vote", json=choice, headers=ben).status_code == 409


def test_other_people_cannot_see_your_answers(client, person):
    ana, ben = person(name="Ana", over_19=False, budget=0), person(name="Ben")
    plan = start(client, ana)
    view = client.put(f"{plan}/seat", headers=ben).json()
    assert set(view["seats"][0]) == {"name", "vote", "you"}
    for secret in ("token", "over_19", "budget"):
        assert secret not in str(view)


def test_hard_limits_apply_to_the_whole_group(client, person):
    plan = start(client, person())
    view = client.put(f"{plan}/seat", headers=person(over_19=False, budget=1)).json()
    assert view["matches"]
    assert all(not m["place"]["adults_only"] and m["place"]["price"] <= 1 for m in view["matches"])


def test_plan_kind_filters_places(client, person):
    plan = start(client, person(), kind="outside")
    view = client.put(f"{plan}/seat", headers=person()).json()
    assert view["matches"]
    assert {m["place"]["kind"] for m in view["matches"]} == {"outside"}


def test_cannot_vote_for_a_place_that_was_ruled_out(client, person):
    ana = person()
    plan = start(client, ana)
    client.put(f"{plan}/seat", headers=person(over_19=False))
    assert client.put(f"{plan}/vote", json={"place_id": "phils"}, headers=ana).status_code == 422


def test_a_picked_place_stays_when_someone_it_excludes_joins_late(client, person):
    ana = person(noise=10, crowd=10, active=9)
    plan = start(client, ana)
    client.put(f"{plan}/seat", headers=person(noise=10, crowd=10, active=9))
    assert client.put(f"{plan}/pick", json={"place_id": "phils"}, headers=ana).status_code == 200
    view = client.put(f"{plan}/seat", headers=person(over_19=False)).json()
    assert view["picked_place"] == "phils"
    assert len(next(m for m in view["matches"] if m["place"]["id"] == "phils")["fits"]) == 3


def test_strangers_cannot_vote_and_need_a_token_to_join(client, person):
    plan = start(client, person())
    client.put(f"{plan}/seat", headers=person())
    assert client.put(f"{plan}/vote", json={"place_id": None}, headers=person()).status_code == 403
    assert client.put(f"{plan}/seat").status_code == 401
    assert client.put(f"{plan}/seat", headers={"Authorization": "Bearer nope"}).status_code == 401


def test_joining_twice_keeps_one_seat(client, person):
    ana = person()
    plan = start(client, ana)
    assert len(client.put(f"{plan}/seat", headers=ana).json()["seats"]) == 1


def test_only_ten_fit_even_when_everyone_joins_at_once(client, person):
    plan = start(client, person())
    guests = [person() for _ in range(12)]
    with ThreadPoolExecutor(12) as pool:
        codes = list(pool.map(lambda g: client.put(f"{plan}/seat", headers=g).status_code, guests))
    assert codes.count(200) == 9 and codes.count(409) == 3
    assert client.get(plan).json()["full"]


def test_leaving_removes_your_seat(client, person):
    ana, ben = person(), person(name="Ben")
    plan = start(client, ana)
    client.put(f"{plan}/seat", headers=ben)
    assert client.delete(f"{plan}/seat", headers=ben).status_code == 204
    assert len(client.get(plan).json()["seats"]) == 1


def test_changing_answers_changes_the_matches(client, person):
    ana = person(noise=0, crowd=0, active=0)
    plan = start(client, ana)
    before = client.put(f"{plan}/seat", headers=person(noise=0, crowd=0, active=0)).json()
    client.put("/api/me", json={**ANSWERS, "noise": 10, "crowd": 10, "active": 10}, headers=ana)
    assert client.get(plan).json()["matches"][0] != before["matches"][0]


def test_rating_again_replaces_the_old_rating(client, person):
    ana = person()
    for stars in (2, 5):
        assert client.put("/api/ratings/kingpin", json={"stars": stars}, headers=ana).status_code == 204
    assert client.get("/api/ratings", headers=ana).json() == {"kingpin": 5}
    assert client.get("/api/stats").json()["ratings"] == 1
    client.delete("/api/ratings/kingpin", headers=ana)
    assert client.get("/api/ratings", headers=ana).json() == {}


def test_bad_input_is_refused(client, person):
    ana = person()
    assert client.post("/api/me", json={**ANSWERS, "noise": 11}).status_code == 422
    assert client.post("/api/me", json={**ANSWERS, "name": "   "}).status_code == 422
    assert client.put("/api/ratings/kingpin", json={"stars": 6}, headers=ana).status_code == 422
    assert client.put("/api/ratings/nowhere", json={"stars": 3}, headers=ana).status_code == 404
    assert client.get("/api/plans/nope").status_code == 404
    assert client.get("/api/nope").status_code == 404


def test_deleting_yourself_removes_everything_about_you(client, person):
    ana, ben = person(), person(name="Ben")
    plan = start(client, ana)
    client.put(f"{plan}/seat", headers=ben)
    client.put("/api/ratings/kingpin", json={"stars": 4}, headers=ana)
    assert client.delete("/api/me", headers=ana).status_code == 204
    assert client.get("/api/me", headers=ana).status_code == 401
    assert client.get("/api/stats").json()["ratings"] == 0
    assert [s["name"] for s in client.get(plan).json()["seats"]] == ["Ben"]


def test_tokens_are_only_stored_as_hashes(client):
    token = client.post("/api/me", json=ANSWERS).json()["token"]
    with psycopg.connect(URL) as conn:
        assert conn.execute("SELECT token_hash FROM people").fetchone()[0] == hash_token(token) != token


def test_starting_the_server_twice_is_safe(client):
    db.migrate(app.state.pool)
    assert client.get("/api/stats").json()["places"] == 40


def test_server_survives_the_database_dropping_its_connections(client):
    """What a Lambda server sees when it wakes up after a nap."""
    assert client.get("/api/health").status_code == 200
    with psycopg.connect(URL, autocommit=True) as conn:
        conn.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
            "WHERE datname = current_database() AND pid <> pg_backend_pid()"
        )
    assert client.get("/api/health").status_code == 200
