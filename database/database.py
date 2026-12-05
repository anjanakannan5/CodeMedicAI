import os
import sqlite3
from datetime import datetime
from typing import Dict, List


DB_PATH = os.getenv("CODEMEDIC_DB_PATH", "codemedic.db")


def _connect():
    return sqlite3.connect(DB_PATH)


def create_database():
    conn = _connect()
    curr = conn.cursor()
    try:
        curr.execute(
            """
            CREATE TABLE IF NOT EXISTS error_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                exception_type TEXT,
                error_message TEXT,
                line_number TEXT,
                file_name TEXT,
                source_code TEXT,
                full_source_code TEXT,
                repaired_code TEXT,
                root_cause TEXT,
                repaired INTEGER DEFAULT 0,
                attempts_used INTEGER DEFAULT 0,
                duration_ms REAL DEFAULT 0,
                secrets_redacted INTEGER DEFAULT 0,
                traceback TEXT,
                timestamp TEXT
            );
            """
        )

        # Anonymous aggregate metrics (never stores source code or tracebacks)
        curr.execute(
            """
            CREATE TABLE IF NOT EXISTS anonymous_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                exception_type TEXT,
                repaired INTEGER DEFAULT 0,
                attempts_used INTEGER DEFAULT 0,
                duration_ms REAL DEFAULT 0,
                confidential_mode INTEGER DEFAULT 1,
                timestamp TEXT
            );
            """
        )

        # Ensure new columns exist if upgrading an older codemedic.db
        curr.execute("PRAGMA table_info(error_logs)")
        existing_cols = {row[1] for row in curr.fetchall()}
        migrations = {
            "repaired_code": "TEXT",
            "root_cause": "TEXT",
            "repaired": "INTEGER DEFAULT 0",
            "attempts_used": "INTEGER DEFAULT 0",
            "duration_ms": "REAL DEFAULT 0",
            "secrets_redacted": "INTEGER DEFAULT 0",
        }
        for col, col_type in migrations.items():
            if col not in existing_cols:
                curr.execute(f"ALTER TABLE error_logs ADD COLUMN {col} {col_type}")

        conn.commit()
    except sqlite3.Error as err:
        print(f"Database init error: {err}")
    finally:
        conn.close()


def save_error(analysis: Dict):
    """Backward-compatible helper for CLI error logging."""
    save_diagnosis_record(analysis=analysis, confidential_mode=False)


def save_anonymous_metric(
    exception_type: str,
    repaired: bool,
    attempts_used: int,
    duration_ms: float,
    confidential_mode: bool = True,
):
    conn = _connect()
    curr = conn.cursor()
    try:
        curr.execute(
            """
            INSERT INTO anonymous_metrics (
                exception_type, repaired, attempts_used, duration_ms, confidential_mode, timestamp
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                exception_type,
                1 if repaired else 0,
                attempts_used,
                duration_ms,
                1 if confidential_mode else 0,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ),
        )
        conn.commit()
    except sqlite3.Error as err:
        print(f"Anonymous metric save error: {err}")
    finally:
        conn.close()


def save_diagnosis_record(
    analysis: Dict,
    repaired_code: str = "",
    root_cause: str = "",
    repaired: bool = False,
    attempts_used: int = 0,
    duration_ms: float = 0.0,
    secrets_redacted: int = 0,
    confidential_mode: bool = True,
):
    """
    When confidential_mode=True (zero-retention), user source code, tracebacks,
    and repaired code are NEVER persisted to SQLite. Only anonymous aggregate
    counts (exception type + success flag) are recorded.
    """
    save_anonymous_metric(
        exception_type=analysis.get("exception_type", "None"),
        repaired=repaired,
        attempts_used=attempts_used,
        duration_ms=duration_ms,
        confidential_mode=confidential_mode,
    )

    if confidential_mode:
        return

    conn = _connect()
    curr = conn.cursor()
    try:
        curr.execute(
            """
            INSERT INTO error_logs (
                exception_type, error_message, line_number, file_name,
                source_code, full_source_code, repaired_code, root_cause,
                repaired, attempts_used, duration_ms, secrets_redacted,
                traceback, timestamp
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                analysis.get("exception_type", ""),
                analysis.get("error_message", ""),
                str(analysis.get("line_number", "")),
                analysis.get("file_name", "snippet.py"),
                analysis.get("source_code", ""),
                analysis.get("full_source_code", ""),
                repaired_code,
                root_cause,
                1 if repaired else 0,
                attempts_used,
                duration_ms,
                secrets_redacted,
                analysis.get("traceback", ""),
                analysis.get("timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
            ),
        )
        conn.commit()
    except sqlite3.Error as err:
        print(f"History save error: {err}")
    finally:
        conn.close()


def get_history(limit: int = 30) -> List[Dict]:
    conn = _connect()
    conn.row_factory = sqlite3.Row
    curr = conn.cursor()
    try:
        curr.execute(
            """
            SELECT id, exception_type, error_message, line_number, file_name,
                   source_code, full_source_code, repaired_code, root_cause,
                   repaired, attempts_used, duration_ms, secrets_redacted, timestamp
            FROM error_logs
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        )
        rows = curr.fetchall()
        return [
            {
                **dict(row),
                "repaired": bool(row["repaired"]),
            }
            for row in rows
        ]
    except sqlite3.Error as err:
        print(f"History read error: {err}")
        return []
    finally:
        conn.close()


def clear_history() -> int:
    conn = _connect()
    curr = conn.cursor()
    try:
        curr.execute("DELETE FROM error_logs")
        deleted = curr.rowcount
        conn.commit()
        return deleted
    except sqlite3.Error as err:
        print(f"History clear error: {err}")
        return 0
    finally:
        conn.close()


def get_stats() -> Dict:
    conn = _connect()
    conn.row_factory = sqlite3.Row
    curr = conn.cursor()
    try:
        curr.execute(
            """
            SELECT
                COUNT(*) AS total_runs,
                SUM(CASE WHEN repaired = 1 THEN 1 ELSE 0 END) AS total_repaired,
                AVG(duration_ms) AS avg_duration_ms,
                SUM(CASE WHEN confidential_mode = 1 THEN 1 ELSE 0 END) AS confidential_runs
            FROM anonymous_metrics
            """
        )
        summary = dict(curr.fetchone() or {})
        curr.execute(
            """
            SELECT exception_type, COUNT(*) AS count,
                   SUM(CASE WHEN repaired = 1 THEN 1 ELSE 0 END) AS repaired_count
            FROM anonymous_metrics
            GROUP BY exception_type
            ORDER BY count DESC
            LIMIT 8
            """
        )
        breakdown = [dict(r) for r in curr.fetchall()]
        total_runs = summary.get("total_runs") or 0
        total_repaired = summary.get("total_repaired") or 0
        return {
            "total_runs": total_runs,
            "total_repaired": total_repaired,
            "success_rate": round((total_repaired / total_runs) * 100, 1) if total_runs else 0.0,
            "avg_duration_ms": round(summary.get("avg_duration_ms") or 0.0, 1),
            "confidential_runs": summary.get("confidential_runs") or 0,
            "breakdown": breakdown,
        }
    except sqlite3.Error as err:
        print(f"Stats read error: {err}")
        return {
            "total_runs": 0,
            "total_repaired": 0,
            "success_rate": 0.0,
            "avg_duration_ms": 0.0,
            "confidential_runs": 0,
            "breakdown": [],
        }
    finally:
        conn.close()
