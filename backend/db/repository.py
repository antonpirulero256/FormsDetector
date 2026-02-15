import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List, Optional

from backend.app.config import settings


SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    status TEXT NOT NULL,
    progress REAL NOT NULL,
    prompt_original TEXT NOT NULL,
    prompt_used_json TEXT NOT NULL,
    params_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    finished_at TEXT NULL,
    error TEXT NULL
);
CREATE TABLE IF NOT EXISTS job_items (
    id TEXT PRIMARY KEY,
    job_id TEXT NOT NULL,
    filename TEXT NOT NULL,
    video_path TEXT NOT NULL,
    status TEXT NOT NULL,
    progress REAL NOT NULL,
    duration_sec REAL NULL,
    fps REAL NULL,
    error TEXT NULL,
    created_at TEXT NOT NULL,
    finished_at TEXT NULL,
    FOREIGN KEY(job_id) REFERENCES jobs(id)
);
CREATE TABLE IF NOT EXISTS segments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id TEXT NOT NULL,
    start_sec REAL NOT NULL,
    end_sec REAL NOT NULL,
    score REAL NOT NULL,
    FOREIGN KEY(item_id) REFERENCES job_items(id)
);
"""


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def init_db() -> None:
    os.makedirs(os.path.dirname(settings.db_path), exist_ok=True)
    with sqlite3.connect(settings.db_path) as conn:
        conn.executescript(SCHEMA)


@contextmanager
def db_conn():
    conn = sqlite3.connect(settings.db_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def create_job(job_id: str, prompt_original: str, prompt_used: List[str], params: Dict[str, Any]) -> None:
    created = utcnow()
    with db_conn() as conn:
        conn.execute(
            "INSERT INTO jobs(id,status,progress,prompt_original,prompt_used_json,params_json,created_at,finished_at,error) VALUES(?,?,?,?,?,?,?,?,?)",
            (job_id, "queued", 0.0, prompt_original, json.dumps(prompt_used), json.dumps(params), created, None, None),
        )


def create_item(item_id: str, job_id: str, filename: str, video_path: str) -> None:
    created = utcnow()
    with db_conn() as conn:
        conn.execute(
            "INSERT INTO job_items(id,job_id,filename,video_path,status,progress,duration_sec,fps,error,created_at,finished_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (item_id, job_id, filename, video_path, "queued", 0.0, None, None, None, created, None),
        )


def list_items(job_id: str) -> List[sqlite3.Row]:
    with db_conn() as conn:
        return list(conn.execute("SELECT * FROM job_items WHERE job_id=? ORDER BY created_at", (job_id,)))


def get_item(job_id: str, item_id: str) -> Optional[sqlite3.Row]:
    with db_conn() as conn:
        return conn.execute("SELECT * FROM job_items WHERE job_id=? AND id=?", (job_id, item_id)).fetchone()


def get_job(job_id: str) -> Optional[sqlite3.Row]:
    with db_conn() as conn:
        return conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()


def set_item_state(item_id: str, *, status: Optional[str] = None, progress: Optional[float] = None,
                   duration_sec: Optional[float] = None, fps: Optional[float] = None, error: Optional[str] = None,
                   finished: bool = False) -> None:
    fields = []
    values: List[Any] = []
    for key, value in [("status", status), ("progress", progress), ("duration_sec", duration_sec), ("fps", fps), ("error", error)]:
        if value is not None:
            fields.append(f"{key}=?")
            values.append(value)
    if finished:
        fields.append("finished_at=?")
        values.append(utcnow())
    if not fields:
        return
    values.append(item_id)
    with db_conn() as conn:
        conn.execute(f"UPDATE job_items SET {','.join(fields)} WHERE id=?", values)


def replace_segments(item_id: str, segments: Iterable[Dict[str, float]]) -> None:
    with db_conn() as conn:
        conn.execute("DELETE FROM segments WHERE item_id=?", (item_id,))
        conn.executemany(
            "INSERT INTO segments(item_id,start_sec,end_sec,score) VALUES(?,?,?,?)",
            [(item_id, s["start"], s["end"], s["score"]) for s in segments],
        )


def get_item_segments(item_id: str) -> List[Dict[str, float]]:
    with db_conn() as conn:
        rows = conn.execute("SELECT start_sec,end_sec,score FROM segments WHERE item_id=? ORDER BY start_sec", (item_id,)).fetchall()
    return [{"start": r["start_sec"], "end": r["end_sec"], "score": r["score"]} for r in rows]


def recompute_job(job_id: str) -> None:
    items = list_items(job_id)
    total = len(items)
    if total == 0:
        return
    statuses = [r["status"] for r in items]
    progress = sum(float(r["progress"] or 0.0) for r in items) / total
    if all(s == "done" for s in statuses):
        status = "done"
        finished_at = utcnow()
    elif all(s == "failed" for s in statuses):
        status = "failed"
        finished_at = utcnow()
    elif any(s == "processing" for s in statuses):
        status = "processing"
        finished_at = None
    elif any(s == "done" for s in statuses) and any(s == "failed" for s in statuses):
        status = "partial"
        finished_at = utcnow()
    elif all(s == "queued" for s in statuses):
        status = "queued"
        finished_at = None
    else:
        status = "processing"
        finished_at = None
    with db_conn() as conn:
        conn.execute("UPDATE jobs SET status=?,progress=?,finished_at=? WHERE id=?", (status, progress, finished_at, job_id))
