"""The web server: a JSON API under /api, and the built React app for the rest."""

import hashlib
import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, StringConstraints

from . import db
from .matching import Model, rank

WEB = Path(os.environ.get("WEB_DIR", Path(__file__).parent.parent / "web" / "dist"))
MAX_SEATS = 10
MAX_MATCHES = 12


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.pool = db.make_pool()
    app.state.pool.open()
    db.migrate(app.state.pool)
    app.state.model = Model.load()
    yield
    app.state.pool.close()


app = FastAPI(title="Senergy", lifespan=lifespan)
app.add_middleware(GZipMiddleware, minimum_size=1000)


# ---------- what the browser sends ----------

Level = Annotated[int, Field(ge=0, le=10)]


def text(longest: int):
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=longest)]


class Answers(BaseModel):
    name: text(24)
    noise: Level
    crowd: Level
    active: Level
    budget: Annotated[int, Field(ge=0, le=3)]
    over_19: bool


class NewPlan(BaseModel):
    title: text(60)
    kind: Literal["any", "food", "activity", "outside"] = "any"


class PlaceChoice(BaseModel):
    place_id: str | None


class Stars(BaseModel):
    stars: Annotated[int, Field(ge=1, le=5)]


# ---------- shared pieces ----------


def connection(request: Request):
    with request.app.state.pool.connection() as conn:
        yield conn


Conn = Annotated[object, Depends(connection)]


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def maybe_me(conn: Conn, authorization: Annotated[str | None, Header()] = None) -> dict | None:
    """There are no passwords. Each browser keeps a long random token, and the
    database only stores its hash."""
    if not authorization or not authorization.startswith("Bearer "):
        return None
    return conn.execute(
        "SELECT * FROM people WHERE token_hash = %s", (hash_token(authorization[7:]),)
    ).fetchone()


def require_me(me: Annotated[dict | None, Depends(maybe_me)]) -> dict:
    if me is None:
        raise HTTPException(401, "Answer the questions first.")
    return me


MaybeMe = Annotated[dict | None, Depends(maybe_me)]
Me = Annotated[dict, Depends(require_me)]


def public_me(p: dict) -> dict:
    return {k: p[k] for k in ("id", "name", "noise", "crowd", "active", "budget", "over_19")}


def get_plan(conn, plan_id: str, lock: bool = False) -> dict:
    plan = conn.execute(
        "SELECT * FROM plans WHERE id = %s" + (" FOR UPDATE" if lock else ""), (plan_id,)
    ).fetchone()
    if plan is None:
        raise HTTPException(404, "That plan doesn't exist. Check the link.")
    return plan


def open_places(conn) -> list[dict]:
    return conn.execute("SELECT * FROM places WHERE is_open ORDER BY name").fetchall()


def plan_view(conn, plan: dict, me: dict | None, model: Model | None) -> dict:
    people = conn.execute(
        """
        SELECT p.*, s.vote FROM seats s JOIN people p ON p.id = s.person_id
        WHERE s.plan_id = %s ORDER BY s.joined_at, p.id
        """,
        (plan["id"],),
    ).fetchall()
    places = open_places(conn)
    wanted = [p for p in places if plan["kind"] in ("any", p["kind"])]
    matches = rank(people, wanted, model) if len(people) >= 2 else []

    # Keep anything already voted for or picked, even if it dropped down the list.
    keep = {p["vote"] for p in people} | {plan["picked_place"]}
    shown = matches[:MAX_MATCHES] + [m for m in matches[MAX_MATCHES:] if m["place"]["id"] in keep]
    picked = next((p for p in places if p["id"] == plan["picked_place"]), None)
    if picked and all(m["place"]["id"] != picked["id"] for m in shown):
        everyone_ok = [{**p, "over_19": True, "budget": 3} for p in people]
        shown += rank(everyone_ok, [picked], model)

    # Answers, ages and budgets stay private. Others see names, votes and fits.
    return {
        "id": plan["id"],
        "title": plan["title"],
        "kind": plan["kind"],
        "picked_place": plan["picked_place"],
        "you_host": bool(me and me["id"] == plan["host_id"]),
        "full": len(people) >= MAX_SEATS,
        "seats": [
            {"name": p["name"], "vote": p["vote"], "you": bool(me and me["id"] == p["id"])} for p in people
        ],
        "matches": shown,
        "matcher": "model" if model else "rule",
    }


# ---------- you ----------


@app.post("/api/me", status_code=201)
def create_me(answers: Answers, conn: Conn) -> dict:
    token = secrets.token_urlsafe(32)
    me = conn.execute(
        """
        INSERT INTO people (token_hash, name, noise, crowd, active, budget, over_19)
        VALUES (%(hash)s, %(name)s, %(noise)s, %(crowd)s, %(active)s, %(budget)s, %(over_19)s)
        RETURNING *
        """,
        {**answers.model_dump(), "hash": hash_token(token)},
    ).fetchone()
    return {"token": token, "me": public_me(me)}


@app.get("/api/me")
def read_me(me: Me) -> dict:
    return public_me(me)


@app.put("/api/me")
def update_me(answers: Answers, me: Me, conn: Conn) -> dict:
    row = conn.execute(
        """
        UPDATE people SET name = %(name)s, noise = %(noise)s, crowd = %(crowd)s,
            active = %(active)s, budget = %(budget)s, over_19 = %(over_19)s
        WHERE id = %(id)s RETURNING *
        """,
        {**answers.model_dump(), "id": me["id"]},
    ).fetchone()
    return public_me(row)


@app.delete("/api/me", status_code=204)
def delete_me(me: Me, conn: Conn) -> None:
    conn.execute("DELETE FROM people WHERE id = %s", (me["id"],))


# ---------- plans ----------


@app.post("/api/plans", status_code=201)
def create_plan(new: NewPlan, me: Me, conn: Conn) -> dict:
    plan_id = secrets.token_urlsafe(9)  # 72 random bits, so links can't be guessed
    conn.execute(
        "INSERT INTO plans (id, title, kind, host_id) VALUES (%s, %s, %s, %s)",
        (plan_id, new.title, new.kind, me["id"]),
    )
    conn.execute("INSERT INTO seats (plan_id, person_id) VALUES (%s, %s)", (plan_id, me["id"]))
    return {"id": plan_id}


@app.get("/api/plans/{plan_id}")
def read_plan(plan_id: str, me: MaybeMe, conn: Conn, request: Request) -> dict:
    return plan_view(conn, get_plan(conn, plan_id), me, request.app.state.model)


@app.put("/api/plans/{plan_id}/seat")
def join_plan(plan_id: str, me: Me, conn: Conn, request: Request) -> dict:
    plan = get_plan(conn, plan_id, lock=True)  # the lock stops an 11th person squeezing in
    seated = conn.execute("SELECT person_id FROM seats WHERE plan_id = %s", (plan_id,)).fetchall()
    if me["id"] not in {s["person_id"] for s in seated}:
        if len(seated) >= MAX_SEATS:
            raise HTTPException(409, f"This table is full. It seats {MAX_SEATS}.")
        conn.execute("INSERT INTO seats (plan_id, person_id) VALUES (%s, %s)", (plan_id, me["id"]))
    return plan_view(conn, plan, me, request.app.state.model)


@app.delete("/api/plans/{plan_id}/seat", status_code=204)
def leave_plan(plan_id: str, me: Me, conn: Conn) -> None:
    conn.execute("DELETE FROM seats WHERE plan_id = %s AND person_id = %s", (plan_id, me["id"]))


@app.put("/api/plans/{plan_id}/vote")
def vote(plan_id: str, choice: PlaceChoice, me: Me, conn: Conn, request: Request) -> dict:
    plan = get_plan(conn, plan_id, lock=True)
    if plan["picked_place"]:
        raise HTTPException(409, "The host already picked a place.")
    view = plan_view(conn, plan, me, request.app.state.model)
    if not any(s["you"] for s in view["seats"]):
        raise HTTPException(403, "Take a seat before you vote.")
    if choice.place_id and choice.place_id not in {m["place"]["id"] for m in view["matches"]}:
        raise HTTPException(422, "That place isn't an option for this group.")
    conn.execute(
        "UPDATE seats SET vote = %s WHERE plan_id = %s AND person_id = %s",
        (choice.place_id, plan_id, me["id"]),
    )
    return plan_view(conn, plan, me, request.app.state.model)


@app.put("/api/plans/{plan_id}/pick")
def pick(plan_id: str, choice: PlaceChoice, me: Me, conn: Conn, request: Request) -> dict:
    """The host settles it. Sending null reopens voting."""
    plan = get_plan(conn, plan_id, lock=True)
    if plan["host_id"] != me["id"]:
        raise HTTPException(403, "Only the person who started the plan can pick.")
    view = plan_view(conn, plan, me, request.app.state.model)
    if choice.place_id and choice.place_id not in {m["place"]["id"] for m in view["matches"]}:
        raise HTTPException(422, "That place isn't an option for this group.")
    conn.execute("UPDATE plans SET picked_place = %s WHERE id = %s", (choice.place_id, plan_id))
    return plan_view(conn, {**plan, "picked_place": choice.place_id}, me, request.app.state.model)


# ---------- ratings, which train the model ----------


@app.get("/api/places")
def read_places(conn: Conn) -> list[dict]:
    return open_places(conn)


@app.get("/api/ratings")
def my_ratings(me: Me, conn: Conn) -> dict[str, int]:
    rows = conn.execute("SELECT place_id, stars FROM ratings WHERE person_id = %s", (me["id"],))
    return {r["place_id"]: r["stars"] for r in rows}


@app.put("/api/ratings/{place_id}", status_code=204)
def rate(place_id: str, rating: Stars, me: Me, conn: Conn) -> None:
    if not conn.execute("SELECT 1 FROM places WHERE id = %s", (place_id,)).fetchone():
        raise HTTPException(404, "That place isn't on the list.")
    conn.execute(
        """
        INSERT INTO ratings (person_id, place_id, stars) VALUES (%s, %s, %s)
        ON CONFLICT (person_id, place_id)
        DO UPDATE SET stars = EXCLUDED.stars, rated_at = now()
        """,
        (me["id"], place_id, rating.stars),
    )


@app.delete("/api/ratings/{place_id}", status_code=204)
def unrate(place_id: str, me: Me, conn: Conn) -> None:
    conn.execute("DELETE FROM ratings WHERE person_id = %s AND place_id = %s", (me["id"], place_id))


@app.get("/api/stats")
def stats(conn: Conn, request: Request) -> dict:
    counts = conn.execute(
        """
        SELECT (SELECT count(*) FROM ratings) AS ratings,
               (SELECT count(DISTINCT person_id) FROM ratings) AS raters,
               (SELECT count(*) FROM places WHERE is_open) AS places
        """
    ).fetchone()
    model = request.app.state.model
    return {**counts, "matcher": "model" if model else "rule", "report": model.report if model else None}


@app.get("/api/health")
def health(conn: Conn) -> dict:
    conn.execute("SELECT 1")
    return {"ok": True}


# ---------- the React app ----------


@app.get("/{path:path}", include_in_schema=False)
def web(path: str):
    if path.startswith("api/"):
        raise HTTPException(404, "Not found.")
    file = (WEB / path).resolve()
    if file.is_file() and file.is_relative_to(WEB.resolve()):
        # Vite puts a hash in asset names, so those can be cached forever.
        forever = path.startswith("assets/")
        cache = "public, max-age=31536000, immutable" if forever else "no-cache"
        return FileResponse(file, headers={"Cache-Control": cache})
    if path.startswith("assets/") or not (WEB / "index.html").is_file():
        raise HTTPException(404, "Not found.")
    return FileResponse(WEB / "index.html", headers={"Cache-Control": "no-cache"})
