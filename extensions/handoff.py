"""Local, project-scoped exchange of operator-authored ticket notes."""
import json
import sqlite3
from contextlib import closing


def exchange(db, project, ticket, packet=None):
    if not all(isinstance(s, str) and s.strip() for s in (project, ticket)):
        raise ValueError("Project and ticket required")
    if packet is not None:
        required = {"source", "destination", "evidence", "next_action"}
        if not isinstance(packet, dict) or set(packet) != required or not all(
            isinstance(v, str) and v.strip() for v in packet.values()
        ):
            raise ValueError("Expected four text fields: " + ", ".join(sorted(required)))
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY, project TEXT, ticket TEXT, body TEXT,
            created TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(project,ticket,body))""")
        if packet is not None:
            conn.execute("INSERT OR IGNORE INTO notes(project,ticket,body) VALUES (?,?,?)",
                         (project, ticket, json.dumps(packet, sort_keys=True)))
        rows = conn.execute("SELECT id,created,body FROM notes WHERE project=? AND ticket=? ORDER BY id",
                            (project, ticket))
        return [dict(id=i, utc=t, **json.loads(body)) for i, t, body in rows]
