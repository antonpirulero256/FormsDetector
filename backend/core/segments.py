from typing import Dict, List, Tuple


def merge_timestamps(hits: List[Tuple[float, float]], gap_merge_s: float, min_presence_s: float) -> List[Dict[str, float]]:
    if not hits:
        return []
    hits = sorted(hits, key=lambda x: x[0])
    out: List[Dict[str, float]] = []
    start, prev, scores = hits[0][0], hits[0][0], [hits[0][1]]
    for t, score in hits[1:]:
        if t - prev <= gap_merge_s:
            prev = t
            scores.append(score)
        else:
            if prev - start >= min_presence_s:
                out.append({"start": start, "end": prev, "score": max(scores)})
            start, prev, scores = t, t, [score]
    if prev - start >= min_presence_s:
        out.append({"start": start, "end": prev, "score": max(scores)})
    return out
