import sqlite3
from contextlib import closing

from backend.config import DATABASE_PATH, RUNTIME_DIR


def get_connection():
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=5
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def check_database() -> bool:
    try:
        with closing(get_connection()) as connection:
            result = connection.execute(
                "SELECT 1"
            ).fetchone()

            return result[0] == 1

    except (sqlite3.Error, OSError):
        return False