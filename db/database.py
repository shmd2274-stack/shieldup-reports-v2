import sqlite3
import os
from contextlib import contextmanager

# On Railway set DB_PATH=/data/shieldup.db and mount a Volume at /data,
# otherwise the database is wiped on every redeploy.
DB_PATH = os.environ.get("DB_PATH", "shieldup.db")


def get_connection():
    db_dir = os.path.dirname(DB_PATH)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def db_session():
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with db_session() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS predictions (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_email  TEXT    NOT NULL,
                app_name    TEXT    NOT NULL,
                session_id  TEXT    NOT NULL,
                prediction  TEXT    NOT NULL,          -- Low Risk / Medium Risk / High Risk
                confidence  REAL    NOT NULL,
                prob_safe   REAL    NOT NULL,
                prob_suspicious REAL NOT NULL,
                prob_dangerous  REAL NOT NULL,
                recorded_at TEXT    NOT NULL DEFAULT (datetime('now'))
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_user_app_date
            ON predictions (user_email, app_name, recorded_at)
        """)