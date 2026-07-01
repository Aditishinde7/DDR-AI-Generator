"""
utils/history_db.py
--------------------
Tiny SQLite wrapper that stores a record of every DDR report that has
been finalized, so the user can revisit and re-download past reports
from the "Report History" page — without needing any external database.
"""

import sqlite3
from datetime import datetime

import config


def init_db() -> None:
    """Create the reports table if it doesn't already exist."""
    conn = sqlite3.connect(config.HISTORY_DB_PATH)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id TEXT NOT NULL,
                summary TEXT,
                docx_filename TEXT,
                pdf_filename TEXT,
                image_count INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def add_report(job_id: str, summary: str, docx_filename: str,
                pdf_filename: str, image_count: int) -> int:
    """Insert a finalized report record. Returns the new row id."""
    conn = sqlite3.connect(config.HISTORY_DB_PATH)
    try:
        cursor = conn.execute(
            """
            INSERT INTO reports (job_id, summary, docx_filename, pdf_filename,
                                  image_count, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                job_id,
                (summary or "")[:200],
                docx_filename,
                pdf_filename,
                image_count,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_all_reports() -> list:
    """Return all report records, newest first, as a list of dicts."""
    conn = sqlite3.connect(config.HISTORY_DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            "SELECT * FROM reports ORDER BY id DESC"
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def get_report_by_job_id(job_id: str):
    """Return the most recent report record for a given job_id, or None."""
    conn = sqlite3.connect(config.HISTORY_DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            "SELECT * FROM reports WHERE job_id = ? ORDER BY id DESC LIMIT 1",
            (job_id,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()
