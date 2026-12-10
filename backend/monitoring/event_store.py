
import sqlite3

from contextlib import closing
from datetime import timezone
from pathlib import Path
from uuid import UUID

from .event_schema import SecurityEvent


class EventStore:

    def __init__(self, db_path: str | Path):

        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.initialize_database()

    def initialize_database(self):

        with closing(
            sqlite3.connect(self.db_path)
        ) as connection, connection:

            connection.execute("""
                CREATE TABLE IF NOT EXISTS student3_security_events (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id TEXT NOT NULL UNIQUE,
                    timestamp TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    actor_id TEXT NOT NULL,
                    event_json TEXT NOT NULL
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_student3_events_actor
                ON student3_security_events(actor_id)
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_student3_events_timestamp
                ON student3_security_events(timestamp)
            """)

    def add_event(self, event: SecurityEvent):

        timestamp = event.timestamp.astimezone(
            timezone.utc
        ).isoformat(timespec="microseconds")

        with closing(
            sqlite3.connect(self.db_path)
        ) as connection, connection:

            connection.execute("""
                INSERT INTO student3_security_events (
                    event_id,
                    timestamp,
                    event_type,
                    actor_id,
                    event_json
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                str(event.event_id),
                timestamp,
                event.event_type.value,
                event.actor_id,
                event.model_dump_json()
            ))

        return event.event_id

    def get_event(self, event_id: UUID):

        with closing(
            sqlite3.connect(self.db_path)
        ) as connection:

            row = connection.execute("""
                SELECT event_json
                FROM student3_security_events
                WHERE event_id = ?
            """, (str(event_id),)).fetchone()

        if row is None:
            return None

        return SecurityEvent.model_validate_json(row[0])

    def list_events(self):

        with closing(
            sqlite3.connect(self.db_path)
        ) as connection:

            rows = connection.execute("""
                SELECT event_json
                FROM student3_security_events
                ORDER BY timestamp ASC, sequence ASC
            """).fetchall()

        return [
            SecurityEvent.model_validate_json(row[0])
            for row in rows
        ]

    def get_events_by_actor(self, actor_id: str):

        with closing(
            sqlite3.connect(self.db_path)
        ) as connection:

            rows = connection.execute("""
                SELECT event_json
                FROM student3_security_events
                WHERE actor_id = ?
                ORDER BY timestamp ASC, sequence ASC
            """, (actor_id,)).fetchall()

        return [
            SecurityEvent.model_validate_json(row[0])
            for row in rows
        ]

    def count_events(self):

        with closing(
            sqlite3.connect(self.db_path)
        ) as connection:

            row = connection.execute("""
                SELECT COUNT(*)
                FROM student3_security_events
            """).fetchone()

        return row[0]
