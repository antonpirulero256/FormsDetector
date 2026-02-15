import json
import logging
from typing import List, Tuple

from backend.app.config import settings
from backend.core.detectors import make_detector
from backend.core.sam2 import refine_with_fake_masks
from backend.core.segments import merge_timestamps
from backend.core.video import probe_video, sampled_timestamps
from backend.db import repository as repo

logger = logging.getLogger(__name__)


def process_item(job_id: str, item_id: str) -> None:
    item = repo.get_item(job_id, item_id)
    if not item:
        return
    job = repo.get_job(job_id)
    params = json.loads(job["params_json"])
    prompt_variants = json.loads(job["prompt_used_json"])
    repo.set_item_state(item_id, status="processing", progress=0.05)
    repo.recompute_job(job_id)
    try:
        info = probe_video(item["video_path"])
        repo.set_item_state(item_id, duration_sec=info["duration_sec"], fps=info["fps"], progress=0.1)
        detector = make_detector(settings.detector)

        hits: List[Tuple[float, float]] = []
        for t in sampled_timestamps(info["duration_sec"], params["fps_scan"]):
            detections = detector.detect({"timestamp": t}, prompt_variants, params["threshold"])
            kept = [d for d in detections if (d.box[2] - d.box[0]) * (d.box[3] - d.box[1]) >= 0.01]
            if kept:
                hits.append((t, max(d.score for d in kept)))
        candidates = merge_timestamps(hits, params["gap_merge_s"], params["min_presence_s"])
        repo.set_item_state(item_id, progress=0.6)

        refined = []
        for c in candidates:
            score_series = [c["score"]]
            if params.get("use_sam2", False):
                maybe = refine_with_fake_masks(
                    c,
                    detector_scores=score_series,
                    mask_area_ratios=[0.02, 0.03, 0.02],
                    min_mask_area_ratio=settings.sam2_min_mask_area_ratio,
                    min_persist_frames=settings.sam2_min_persist_frames,
                    score_weight=settings.sam2_score_weight,
                )
                if maybe:
                    refined.append(maybe)
            else:
                refined.append(c)

        repo.replace_segments(item_id, refined)
        repo.set_item_state(item_id, status="done", progress=1.0, finished=True)
    except Exception as exc:
        logger.exception("item processing failed")
        repo.set_item_state(item_id, status="failed", progress=1.0, error=str(exc), finished=True)
    finally:
        repo.recompute_job(job_id)


def enqueue_items(q, job_id: str, item_ids: List[str]) -> None:
    from rq import Retry

    retries = max(0, settings.task_retries)
    retry = Retry(max=retries, interval=[5, 15, 30][:retries]) if retries else None
    for item_id in item_ids:
        q.enqueue(process_item, job_id, item_id, retry=retry)
