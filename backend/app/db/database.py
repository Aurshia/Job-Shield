"""Local SQLite storage for saved analyses and user feedback.

Nothing is written unless the user explicitly saves or sends feedback.
Schema changes go through MIGRATIONS (tracked with PRAGMA user_version).
"""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from app.core.config import settings

MIGRATIONS = [
    """
    CREATE TABLE analyses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        created_at TEXT NOT NULL,
        title TEXT,
        company_profile TEXT,
        description TEXT,
        requirements TEXT,
        benefits TEXT,
        status TEXT NOT NULL,
        model_version TEXT,
        analysis_json TEXT NOT NULL,
        explanation_json TEXT
    );
    CREATE TABLE feedback (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        analysis_id INTEGER REFERENCES analyses(id) ON DELETE CASCADE,
        created_at TEXT NOT NULL,
        shown_status TEXT,
        opinion TEXT NOT NULL CHECK (opinion IN ('looks_legitimate', 'looks_fraudulent', 'unsure')),
        note TEXT
    );
    """,
]


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def migrate(conn):
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    for i in range(version, len(MIGRATIONS)):
        conn.executescript(MIGRATIONS[i])
        conn.execute(f"PRAGMA user_version = {i + 1}")


@contextmanager
def connection():
    path = Path(settings.db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        migrate(conn)
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def save_analysis(conn, fields, analysis, explanation):
    created = _now()
    cur = conn.execute(
        """INSERT INTO analyses (created_at, title, company_profile, description, requirements, benefits,
                                 status, model_version, analysis_json, explanation_json)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            created,
            fields.get("title"), fields.get("company_profile"), fields.get("description"),
            fields.get("requirements"), fields.get("benefits"),
            analysis["status"],
            (analysis.get("model") or {}).get("version"),
            json.dumps(analysis),
            json.dumps(explanation) if explanation is not None else None,
        ),
    )
    return cur.lastrowid, created


def _summary(row):
    text = (row["title"] or "").strip() or (row["description"] or "").strip() or "(no text)"
    return {"id": row["id"], "created_at": row["created_at"], "title": text[:80], "status": row["status"]}


def list_analyses(conn, limit, offset):
    total = conn.execute("SELECT COUNT(*) FROM analyses").fetchone()[0]
    rows = conn.execute("SELECT * FROM analyses ORDER BY id DESC LIMIT ? OFFSET ?", (limit, offset)).fetchall()
    return total, [_summary(r) for r in rows]


def get_analysis(conn, analysis_id):
    row = conn.execute("SELECT * FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
    if row is None:
        return None
    return {
        "id": row["id"],
        "created_at": row["created_at"],
        "fields": {k: row[k] for k in ("title", "company_profile", "description", "requirements", "benefits")},
        "analysis": json.loads(row["analysis_json"]),
        "explanation": json.loads(row["explanation_json"]) if row["explanation_json"] else None,
    }


def delete_analysis(conn, analysis_id):
    return conn.execute("DELETE FROM analyses WHERE id = ?", (analysis_id,)).rowcount > 0


def analysis_status(conn, analysis_id):
    row = conn.execute("SELECT status FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
    return None if row is None else row["status"]


def add_feedback(conn, analysis_id, shown_status, opinion, note):
    cur = conn.execute(
        "INSERT INTO feedback (analysis_id, created_at, shown_status, opinion, note) VALUES (?, ?, ?, ?, ?)",
        (analysis_id, _now(), shown_status, opinion, note),
    )
    return cur.lastrowid
