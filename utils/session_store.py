"""
utils/session_store.py
-----------------------
Very small helper for persisting the "in progress" state of a job (the
AI-generated DDR data + the list of extracted images) between the
/generate step and the /review + /finalize steps, so the user can edit
the AI's output and manage images before the final Word/PDF report is
built.

We simply store one JSON file per job under sessions/<job_id>.json —
no database needed for this short-lived, single-user data.
"""

import json
import os
from typing import Optional

import config


def _session_path(job_id: str) -> str:
    safe_id = "".join(ch for ch in job_id if ch.isalnum())
    return os.path.join(config.SESSIONS_FOLDER, f"{safe_id}.json")


def save_job(job_id: str, data: dict) -> None:
    """Save (or overwrite) the session data for a job."""
    with open(_session_path(job_id), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def load_job(job_id: str) -> Optional[dict]:
    """Load session data for a job, or None if it doesn't exist / is invalid."""
    path = _session_path(job_id)
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return None


def delete_job(job_id: str) -> None:
    """Remove a job's session file once it's no longer needed."""
    path = _session_path(job_id)
    if os.path.exists(path):
        try:
            os.remove(path)
        except OSError:
            pass
