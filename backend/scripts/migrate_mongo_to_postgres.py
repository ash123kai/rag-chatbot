"""One-shot migration: copy the semantic layer from MongoDB into PostgreSQL.

Reads the old Mongo database (default `factory_semantic` on localhost:27017) and
upserts every machine / tag / alarm / parameter into Postgres via the normal
semantic-layer write path, so the new schema and column mappings are applied.

Idempotent — safe to re-run. Requires the old MongoDB to be running:

    mongod --dbpath data/mongodb --port 27017

Then, from the backend/ directory:

    ./venv/bin/python scripts/migrate_mongo_to_postgres.py
    ./venv/bin/python scripts/migrate_mongo_to_postgres.py --dry-run   # inspect only
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import settings  # noqa: E402
from app.core import postgres, semantic  # noqa: E402

DEFAULT_MONGO_URI = "mongodb://127.0.0.1:27017"
DEFAULT_MONGO_DB = "factory_semantic"


def main() -> None:
    ap = argparse.ArgumentParser(description="Migrate the semantic layer from MongoDB to PostgreSQL.")
    ap.add_argument("--mongo-uri", default=DEFAULT_MONGO_URI)
    ap.add_argument("--mongo-db", default=DEFAULT_MONGO_DB)
    ap.add_argument("--dry-run", action="store_true", help="report what would be migrated, write nothing")
    args = ap.parse_args()

    try:
        from pymongo import MongoClient
    except ImportError:
        print("ERROR: pymongo is not installed (needed only to read the old data).")
        print("  pip install pymongo")
        sys.exit(1)

    # --- source: MongoDB ---
    try:
        client = MongoClient(args.mongo_uri, serverSelectionTimeoutMS=2000)
        client.admin.command("ping")
    except Exception as exc:
        print(f"ERROR: cannot reach MongoDB at {args.mongo_uri} ({exc}).")
        print("  Start it first, e.g.:  mongod --dbpath data/mongodb --port 27017")
        sys.exit(1)

    mdb = client[args.mongo_db]
    machines = list(mdb.machines.find({}, {"_id": 0}))
    tags = list(mdb.tags.find({}, {"_id": 0}))
    alarms = list(mdb.alarms.find({}, {"_id": 0}))
    parameters = list(mdb.parameters.find({}, {"_id": 0}))

    print(f"source  MongoDB  {args.mongo_uri}/{args.mongo_db}")
    print(f"        machines={len(machines)} tags={len(tags)} "
          f"alarms={len(alarms)} parameters={len(parameters)}")
    print(f"target  Postgres {settings.postgres_uri}")

    if args.dry_run:
        for m in machines:
            print(f"  would migrate machine {m.get('code')} — {m.get('name')}")
        print("dry run — nothing written.")
        return

    # --- target: PostgreSQL ---
    if not postgres.available():
        print("ERROR: PostgreSQL is not reachable. Start it and create the database:")
        print("  brew services start postgresql@17 && createdb factory_semantic")
        sys.exit(1)
    semantic.ensure_indexes()

    # Machines first — tags/alarms/parameters reference them by foreign key.
    for m in machines:
        semantic.upsert_machine(
            m["code"], m.get("name", ""),
            plc=m.get("plc") or {}, aliases=m.get("aliases") or [],
            description=m.get("description", ""),
            program_blocks=m.get("program_blocks") or [],
            data_blocks=m.get("data_blocks") or [],
        )
    known = {m["code"] for m in machines}

    def grouped(rows: list[dict]) -> dict[str, list[dict]]:
        out: dict[str, list[dict]] = {}
        for r in rows:
            out.setdefault(r.get("machine_code", ""), []).append(r)
        return out

    skipped = 0
    n_tags = n_alarms = n_params = 0
    for code, rows in grouped(tags).items():
        if code not in known:
            skipped += len(rows)
            continue
        n_tags += semantic.upsert_tags(code, rows)
    for code, rows in grouped(alarms).items():
        if code not in known:
            skipped += len(rows)
            continue
        n_alarms += semantic.upsert_alarms(code, rows)
    for p in parameters:
        code = p.get("machine_code", "")
        if code not in known:
            skipped += 1
            continue
        semantic.upsert_parameter(
            code, p["name"], p.get("attributes") or [],
            category=p.get("category", ""), description=p.get("description", ""),
            kpis=p.get("kpis") or [],
        )
        n_params += 1

    print(f"migrated  machines={len(machines)} tags={n_tags} "
          f"alarms={n_alarms} parameters={n_params}"
          + (f"  (skipped {skipped} orphaned rows)" if skipped else ""))
    print("postgres stats:", semantic.stats())


if __name__ == "__main__":
    main()
