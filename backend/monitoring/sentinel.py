
import sqlite3

from contextlib import closing
from datetime import timedelta, timezone
from pathlib import Path
from uuid import UUID

from .event_schema import (
    SecurityEvent,
    SecurityAlert,
    RiskLevel,
    InvestigationStatus,
)

from .event_store import EventStore
from .risk_engine import RiskEngine


class SentinelService:

    def __init__(self, db_path: str | Path):

        self.store = EventStore(db_path)
        self.db_path = self.store.db_path
        self.risk_engine = RiskEngine()

        self.initialize_alerts()


    def initialize_alerts(self):

        with closing(
            sqlite3.connect(self.db_path)
        ) as connection, connection:

            connection.execute("""
                CREATE TABLE IF NOT EXISTS
                student3_security_alerts (
                    alert_id TEXT PRIMARY KEY,
                    event_id TEXT NOT NULL UNIQUE,
                    risk_level TEXT NOT NULL,
                    status TEXT NOT NULL,
                    alert_json TEXT NOT NULL
                )
            """)


    def record_event(
        self,
        event: SecurityEvent
    ) -> SecurityAlert:

        timestamp = event.timestamp.astimezone(
            timezone.utc
        ).isoformat(timespec="microseconds")

        window_start = (
            event.timestamp - timedelta(
                minutes=self.risk_engine.WINDOW_MINUTES
            )
        ).astimezone(
            timezone.utc
        ).isoformat(timespec="microseconds")

        with closing(
            sqlite3.connect(self.db_path)
        ) as connection, connection:

            connection.execute("BEGIN IMMEDIATE")

            rows = connection.execute("""
                SELECT event_json
                FROM student3_security_events
                WHERE actor_id = ?
                AND timestamp >= ?
                AND timestamp <= ?
                ORDER BY timestamp, sequence
            """, (
                event.actor_id,
                window_start,
                timestamp
            )).fetchall()

            history = [
                SecurityEvent.model_validate_json(row[0])
                for row in rows
            ]

            alert = self.risk_engine.classify(
                event,
                history
            )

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

            connection.execute("""
                INSERT INTO student3_security_alerts (
                    alert_id,
                    event_id,
                    risk_level,
                    status,
                    alert_json
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                str(alert.alert_id),
                str(alert.event_id),
                alert.risk_level.value,
                alert.status.value,
                alert.model_dump_json()
            ))

        return alert


    def get_alert(
        self,
        alert_id: UUID
    ) -> SecurityAlert | None:

        with closing(
            sqlite3.connect(self.db_path)
        ) as connection:

            row = connection.execute("""
                SELECT alert_json
                FROM student3_security_alerts
                WHERE alert_id = ?
            """, (
                str(alert_id),
            )).fetchone()

        if row is None:
            return None

        return SecurityAlert.model_validate_json(
            row[0]
        )


    def list_alerts(
        self,
        risk_level: RiskLevel | None = None
    ) -> list[SecurityAlert]:

        with closing(
            sqlite3.connect(self.db_path)
        ) as connection:

            if risk_level is None:

                rows = connection.execute("""
                    SELECT alert_json
                    FROM student3_security_alerts
                    ORDER BY rowid DESC
                """).fetchall()

            else:

                rows = connection.execute("""
                    SELECT alert_json
                    FROM student3_security_alerts
                    WHERE risk_level = ?
                    ORDER BY rowid DESC
                """, (
                    risk_level.value,
                )).fetchall()

        return [
            SecurityAlert.model_validate_json(row[0])
            for row in rows
        ]


    def update_alert_status(
        self,
        alert_id: UUID,
        status: InvestigationStatus
    ) -> SecurityAlert | None:

        status = InvestigationStatus(status)

        with closing(
            sqlite3.connect(self.db_path)
        ) as connection, connection:

            connection.execute("BEGIN IMMEDIATE")

            row = connection.execute("""
                SELECT alert_json
                FROM student3_security_alerts
                WHERE alert_id = ?
            """, (
                str(alert_id),
            )).fetchone()

            if row is None:
                return None

            alert = SecurityAlert.model_validate_json(
                row[0]
            )

            alert.status = status

            connection.execute("""
                UPDATE student3_security_alerts
                SET status = ?, alert_json = ?
                WHERE alert_id = ?
            """, (
                status.value,
                alert.model_dump_json(),
                str(alert_id)
            ))

        return alert


    def get_summary(self) -> dict:

        with closing(
            sqlite3.connect(self.db_path)
        ) as connection:

            rows = connection.execute("""
                SELECT risk_level, COUNT(*)
                FROM student3_security_alerts
                GROUP BY risk_level
            """).fetchall()

        summary = {
            "total_alerts": 0,
            "LOW": 0,
            "MEDIUM": 0,
            "HIGH": 0
        }

        for risk_level, count in rows:

            summary[risk_level] = count
            summary["total_alerts"] += count

        return summary
