from typing import Dict, List


def refine_with_fake_masks(
    candidate: Dict[str, float],
    detector_scores: List[float],
    mask_area_ratios: List[float],
    min_mask_area_ratio: float,
    min_persist_frames: int,
    score_weight: float,
) -> Dict[str, float] | None:
    presence = [m >= min_mask_area_ratio for m in mask_area_ratios]
    if sum(presence) < min_persist_frames:
        return None
    base = max(detector_scores) if detector_scores else candidate["score"]
    quality = min(1.0, max(0.0, sum(mask_area_ratios) / max(1, len(mask_area_ratios))))
    final = (1 - score_weight) * base + score_weight * quality
    return {"start": candidate["start"], "end": candidate["end"], "score": round(final, 4)}
