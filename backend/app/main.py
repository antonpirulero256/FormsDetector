import json
import mimetypes
import uuid
from pathlib import Path
from typing import List

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.app.config import settings
from backend.core.prompts import build_prompt_variants
from backend.core.video import probe_video, sanitize_filename
from backend.db import repository as repo
from backend.worker.queue import get_queue
from backend.worker.tasks import enqueue_items

app = FastAPI(title="Video Segment Finder")

repo.init_db()
Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)


@app.get("/api/health")
def health():
    return {"ok": True}


def _validate_limits(files: List[UploadFile]) -> None:
    if not files:
        raise HTTPException(400, "At least one file is required")
    if len(files) > settings.max_files_per_job:
        raise HTTPException(400, "Too many files")


def _default_params(**kwargs):
    return {
        "threshold": float(kwargs.get("threshold", 0.35)),
        "fps_scan": float(kwargs.get("fps_scan", 3)),
        "fps_refine": float(kwargs.get("fps_refine", 10)),
        "gap_merge_s": float(kwargs.get("gap_merge_s", 1.0)),
        "min_presence_s": float(kwargs.get("min_presence_s", 0.7)),
        "use_sam2": kwargs.get("use_sam2", False),
    }


@app.post("/api/jobs")
async def create_job(
    files: List[UploadFile] = File(...),
    prompt: str = Form(...),
    threshold: float = Form(0.35),
    fps_scan: float = Form(3),
    fps_refine: float = Form(10),
    gap_merge_s: float = Form(1.0),
    min_presence_s: float = Form(0.7),
    use_sam2: bool = Form(False),
):
    _validate_limits(files)
    params = _default_params(
        threshold=threshold,
        fps_scan=fps_scan,
        fps_refine=fps_refine,
        gap_merge_s=gap_merge_s,
        min_presence_s=min_presence_s,
        use_sam2=(use_sam2 if settings.allow_user_sam2_toggle else settings.use_sam2),
    )
    job_id = str(uuid.uuid4())
    prompt_used = build_prompt_variants(prompt)
    repo.create_job(job_id, prompt, prompt_used, params)

    total_size = 0
    item_ids = []
    items = []
    job_folder = Path(settings.upload_dir) / job_id
    job_folder.mkdir(parents=True, exist_ok=True)

    for uf in files:
        filename = sanitize_filename(uf.filename or "upload.mp4")
        mime, _ = mimetypes.guess_type(filename)
        if mime and not mime.startswith("video"):
            raise HTTPException(400, f"Unsupported file type: {filename}")
        raw = await uf.read()
        size_mb = len(raw) / (1024 * 1024)
        total_size += size_mb
        if total_size > settings.max_total_mb:
            raise HTTPException(400, "Total upload size exceeds limit")
        if size_mb > settings.max_file_mb:
            raise HTTPException(400, f"File too large: {filename}")

        item_id = str(uuid.uuid4())
        item_folder = job_folder / item_id
        item_folder.mkdir(parents=True, exist_ok=True)
        path = item_folder / filename
        with open(path, "wb") as f:
            f.write(raw)

        try:
            meta = probe_video(str(path))
        except Exception:
            raise HTTPException(400, f"Invalid video file: {filename}")
        if meta["duration_sec"] > settings.max_duration_min * 60:
            raise HTTPException(400, f"Video duration exceeds limit: {filename}")

        repo.create_item(item_id, job_id, filename, str(path))
        item_ids.append(item_id)
        items.append({"item_id": item_id, "filename": filename, "status": "queued"})

    q = get_queue()
    enqueue_items(q, job_id, item_ids)
    return {"job_id": job_id, "status": "queued", "items": items}


@app.get("/api/jobs/{job_id}")
def job_status(job_id: str):
    job = repo.get_job(job_id)
    if not job:
        raise HTTPException(404, "job not found")
    items = repo.list_items(job_id)
    return {
        "job_id": job_id,
        "status": job["status"],
        "progress": job["progress"],
        "total_items": len(items),
        "queued_items": sum(1 for i in items if i["status"] == "queued"),
        "processing_items": sum(1 for i in items if i["status"] == "processing"),
        "done_items": sum(1 for i in items if i["status"] == "done"),
        "failed_items": sum(1 for i in items if i["status"] == "failed"),
        "created_at": job["created_at"],
        "finished_at": job["finished_at"],
        "error": job["error"],
    }


@app.get("/api/jobs/{job_id}/results")
def job_results(job_id: str):
    job = repo.get_job(job_id)
    if not job:
        raise HTTPException(404, "job not found")
    items = []
    for it in repo.list_items(job_id):
        items.append({
            "item_id": it["id"],
            "filename": it["filename"],
            "status": it["status"],
            "progress": it["progress"],
            "segments": repo.get_item_segments(it["id"]),
            "meta": {
                "duration_sec": it["duration_sec"],
                "fps": it["fps"],
                "use_sam2_effective": json.loads(job["params_json"]).get("use_sam2", False),
            },
            "error": it["error"],
        })
    return {
        "job_id": job_id,
        "prompt_original": job["prompt_original"],
        "prompt_used": json.loads(job["prompt_used_json"]),
        "params": json.loads(job["params_json"]),
        "items": items,
    }


@app.get("/api/jobs/{job_id}/items/{item_id}")
def item_status(job_id: str, item_id: str):
    it = repo.get_item(job_id, item_id)
    if not it:
        raise HTTPException(404, "item not found")
    return {
        "item_id": it["id"], "job_id": it["job_id"], "filename": it["filename"],
        "status": it["status"], "progress": it["progress"], "duration_sec": it["duration_sec"],
        "fps": it["fps"], "error": it["error"], "created_at": it["created_at"], "finished_at": it["finished_at"],
    }


@app.get("/api/jobs/{job_id}/items/{item_id}/results")
def item_results(job_id: str, item_id: str):
    it = repo.get_item(job_id, item_id)
    if not it:
        raise HTTPException(404, "item not found")
    return {"item_id": item_id, "segments": repo.get_item_segments(item_id), "meta": {"duration_sec": it["duration_sec"], "fps": it["fps"]}}


@app.get("/api/jobs/{job_id}/items/{item_id}/download")
def item_download(job_id: str, item_id: str):
    it = repo.get_item(job_id, item_id)
    if not it:
        raise HTTPException(404, "item not found")
    return FileResponse(it["video_path"], filename=it["filename"])


static_dir = Path(__file__).resolve().parents[1] / "static"
assets_dir = static_dir / "assets"
if assets_dir.exists():
    app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")


@app.get("/{path:path}")
def spa(path: str):
    if path.startswith("api/"):
        raise HTTPException(404)
    index = static_dir / "index.html"
    if index.exists():
        return FileResponse(index)
    return {"message": "frontend build not found"}
