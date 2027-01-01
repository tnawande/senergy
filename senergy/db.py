"""Postgres connection pool, migrations and the list of places."""

import csv
import os
from pathlib import Path

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

ROOT = Path(__file__).parent
PLACES_CSV = ROOT.parent / "data" / "places.csv"
LOCK_ID = 7_305_119  # any fixed number: stops two servers migrating at once


def make_pool(url: str | None = None) -> ConnectionPool:
    # check_connection matters on Lambda: a sleeping server wakes up holding
    # connections the database has already closed.
    # prepare_threshold=None keeps this working behind Neon's pooler.
    return ConnectionPool(
        url or os.environ["DATABASE_URL"],
        min_size=0,
        max_size=4,
        open=False,
        check=ConnectionPool.check_connection,
        kwargs={"row_factory": dict_row, "prepare_threshold": None},
    )


def migrate(pool: ConnectionPool) -> None:
    """Run any migration files that haven't run yet, then sync places.csv."""
    with pool.connection() as conn:
        conn.execute("SELECT pg_advisory_xact_lock(%s)", (LOCK_ID,))
        conn.execute("CREATE TABLE IF NOT EXISTS migrations (name text PRIMARY KEY)")
        done = {r["name"] for r in conn.execute("SELECT name FROM migrations")}
        for path in sorted((ROOT / "migrations").glob("*.sql")):
            if path.name not in done:
                conn.execute(path.read_text())
                conn.execute("INSERT INTO migrations VALUES (%s)", (path.name,))
        sync_places(conn)


def sync_places(conn) -> None:
    """places.csv is the source of truth. A place removed from it is hidden,
    not deleted, so old plans and ratings still work."""
    with PLACES_CSV.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    with conn.cursor() as cur:
        cur.executemany(
            """
            INSERT INTO places (id, name, category, kind, area, address,
                                noise, crowd, active, price, adults_only, is_open)
            VALUES (%(id)s, %(name)s, %(category)s, %(kind)s, %(area)s, %(address)s,
                    %(noise)s, %(crowd)s, %(active)s, %(price)s, %(adults_only)s, true)
            ON CONFLICT (id) DO UPDATE SET
                name = EXCLUDED.name, category = EXCLUDED.category, kind = EXCLUDED.kind,
                area = EXCLUDED.area, address = EXCLUDED.address, noise = EXCLUDED.noise,
                crowd = EXCLUDED.crowd, active = EXCLUDED.active, price = EXCLUDED.price,
                adults_only = EXCLUDED.adults_only, is_open = true
            """,
            rows,
        )
    conn.execute(
        "UPDATE places SET is_open = false WHERE NOT (id = ANY(%s))",
        ([r["id"] for r in rows],),
    )
