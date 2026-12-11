
"""GHOST PAPER | Persistent Security Event Storage."""

import sqlite3

from contextlib import closing
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4


class GhostAuditStore:
    """Persistent SQLite security event repository."""

    RISK_LEVELS = {
        "LOW", "MEDIUM", "HIGH", "CRITICAL"
    }

    STATUSES = {
        "SUCCESS", "DENIED", "FAILED", "PENDING"
    }

    def __init__(self, database_path=None):

        self.path = Path(
            database_path
            or Path.home()
            / ".ghost-paper-demo"
            / "security_events.db"
        )

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.initialize()

    def _connect(self):

        connection = sqlite3.connect(
            self.path,
            timeout=10
        )

        connection.row_factory = sqlite3.Row

        return connection

    def initialize(self):

        with closing(self._connect()) as db, db:

            db.execute("""
                CREATE TABLE IF NOT EXISTS security_events (
                    sequence INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_id TEXT NOT NULL UNIQUE,
                    actor_id TEXT NOT NULL,
                    actor_role TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    risk_level TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    status TEXT NOT NULL
                )
            """)

            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_event_type
                ON security_events(event_type)
            """)

    def record_event(
        self,
        actor_id: str,
        actor_role: str,
        event_type: str,
        risk_level: str,
        reason: str,
        status: str
    ) -> dict:

        if risk_level not in self.RISK_LEVELS:
            raise ValueError("Invalid risk level")

        if status not in self.STATUSES:
            raise ValueError("Invalid event status")

        for value in [
            actor_id,
            actor_role,
            event_type,
            reason
        ]:
            if not isinstance(value, str) or not value.strip():
                raise ValueError("Invalid event field")

        event = {
            "event_id": str(uuid4()),
            "actor_id": actor_id,
            "actor_role": actor_role,
            "event_type": event_type,
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "risk_level": risk_level,
            "reason": reason,
            "status": status
        }

        with closing(self._connect()) as db, db:

            db.execute("""
                INSERT INTO security_events (
                    event_id,
                    actor_id,
                    actor_role,
                    event_type,
                    timestamp,
                    risk_level,
                    reason,
                    status
                )
                VALUES (
                    :event_id,
                    :actor_id,
                    :actor_role,
                    :event_type,
                    :timestamp,
                    :risk_level,
                    :reason,
                    :status
                )
            """, event)

        return event

    def get_events(self, limit: int = 100) -> list[dict]:

        if type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError("Invalid event limit")

        with closing(self._connect()) as db:

            rows = db.execute("""
                SELECT
                    event_id,
                    actor_id,
                    actor_role,
                    event_type,
                    timestamp,
                    risk_level,
                    reason,
                    status
                FROM security_events
                ORDER BY sequence DESC
                LIMIT ?
            """, (limit,)).fetchall()

            return [dict(row) for row in rows]

    def get_summary(self) -> dict:

        with closing(self._connect()) as db:

            row = db.execute("""
                SELECT
                    COUNT(*) AS total_events,

                    COALESCE(SUM(
                        CASE WHEN status = 'DENIED'
                        THEN 1 ELSE 0 END
                    ), 0) AS denied_events,

                    COALESCE(SUM(
                        CASE WHEN risk_level = 'HIGH'
                        THEN 1 ELSE 0 END
                    ), 0) AS high_risk_events,

                    COALESCE(SUM(
                        CASE WHEN risk_level = 'CRITICAL'
                        THEN 1 ELSE 0 END
                    ), 0) AS critical_events

                FROM security_events
            """).fetchone()

        return {
            "protocol": "PHANTOM",
            **dict(row),
            "storage": "SQLITE",
            "status": "OPERATIONAL"
        }


# Local database demonstration

if __name__ == "__main__":

    store = GhostAuditStore()

    store.record_event(
        actor_id="DEMO-C001",
        actor_role="centre_admin",
        event_type="PREMATURE_ACCESS_ATTEMPT",
        risk_level="HIGH",
        reason="Synthetic demonstration event",
        status="DENIED"
    )

    print("=" * 45)
    print(" GHOST PAPER | PERSISTENT AUDIT STORAGE")
    print("=" * 45)

    for key, value in store.get_summary().items():
        print(f"{key}: {value}")

    print("Database:", store.path)
    print("=" * 45)
