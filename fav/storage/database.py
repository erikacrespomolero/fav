'''
Universidad de La Laguna
Escuela Superior de Ingeniería y Tecnología
Grado en Ingeniería Informática
Sistemas Inteligentes
Curso: 4o
Autores: Candela, Andrés y Érika
'''

import sqlite3
from contextlib import closing
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY,
    password_salt TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS garments (
    garment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    category TEXT NOT NULL,
    garment_type TEXT NOT NULL,
    color TEXT NOT NULL,
    pattern TEXT NOT NULL,
    material TEXT NOT NULL,
    warmth INTEGER NOT NULL,
    formality INTEGER NOT NULL,
    image_path TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS interactions (
    interaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    garment_ids TEXT NOT NULL,
    occasion TEXT NOT NULL,
    temperature REAL NOT NULL,
    action TEXT NOT NULL,
    reward REAL NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS preferences (
    user_id TEXT NOT NULL,
    feature TEXT NOT NULL,
    weight REAL NOT NULL,
    PRIMARY KEY (user_id, feature)
);
"""


class Database:
    """Thin SQLite wrapper that opens one short-lived connection per query."""

    def __init__(self, database_path: Path):
        """Creates the database file and its tables if they do not exist.

        Args:
            database_path: Location of the SQLite file.
        """
        self._database_path = database_path
        database_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(database_path)) as connection:
            connection.executescript(SCHEMA)

    def execute(self, query: str, parameters: tuple = ()) -> int:
        """Runs a write query and commits it.

        Args:
            query: SQL statement with "?" placeholders.
            parameters: Values for the placeholders.

        Returns:
            The id of the last inserted row.
        """
        with closing(sqlite3.connect(self._database_path)) as connection:
            cursor = connection.execute(query, parameters)
            connection.commit()
            return cursor.lastrowid

    def fetch_all(self, query: str, parameters: tuple = ()) -> list:
        """Runs a read query.

        Args:
            query: SQL statement with "?" placeholders.
            parameters: Values for the placeholders.

        Returns:
            A list of dictionaries, one per row.
        """
        with closing(sqlite3.connect(self._database_path)) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(query, parameters).fetchall()
            return [dict(row) for row in rows]
