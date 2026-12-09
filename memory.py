

import json
import sqlite3
from pathlib import Path


class Memory:

    def __init__(self, path):
        self.path = str(path)

        Path(self.path).parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with sqlite3.connect(self.path) as db:
            db.execute(
                """
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY,
                    vehicle TEXT,
                    kind TEXT,
                    payload TEXT
                )
                """
            )

    def add(self, vehicle, kind, payload):
        with sqlite3.connect(self.path) as db:
            db.execute(
                """
                INSERT INTO events(vehicle, kind, payload)
                VALUES (?, ?, ?)
                """,
                (
                    vehicle,
                    kind,
                    json.dumps(payload, allow_nan=False)
                )
            )

    def read(self, vehicle, kind=None):
        sql = """
            SELECT kind, payload
            FROM events
            WHERE vehicle=?
        """

        args = [vehicle]

        if kind is not None:
            sql += " AND kind=?"
            args.append(kind)

        with sqlite3.connect(self.path) as db:
            rows = db.execute(
                sql + " ORDER BY id",
                args
            ).fetchall()

        return [
            {
                "kind": k,
                "data": json.loads(p)
            }
            for k, p in rows
        ]
