import sqlite3
from pathlib import Path

from ports.memory_store import MemoryStore


class SQLiteMemoryStore(MemoryStore):
    def __init__(self, database_path="study_planning.db", request_id=None):
        self.database_path = Path(database_path)
        self.request_id = request_id

    def _connect(self):
        connection = sqlite3.connect(self.database_path)
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def load(self):
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT message FROM memory_events WHERE event_type = ? ORDER BY memory_event_id",
                ("agent_memory",),
            ).fetchall()
        return [row[0] for row in rows]

    def append(self, event):
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO memory_events (request_id, event_type, message)
                VALUES (?, ?, ?)
                """,
                (self.request_id, "agent_memory", str(event)),
            )
