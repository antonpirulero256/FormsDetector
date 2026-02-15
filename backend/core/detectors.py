from dataclasses import dataclass
from typing import List


@dataclass
class Detection:
    box: tuple[float, float, float, float]
    score: float
    prompt: str


class Detector:
    def detect(self, frame_bgr, prompts: List[str], threshold: float) -> List[Detection]:
        raise NotImplementedError


class MockDetector(Detector):
    def detect(self, frame_bgr, prompts: List[str], threshold: float) -> List[Detection]:
        ts = frame_bgr.get("timestamp", 0.0)
        if int(ts) % 7 in (1, 2, 3):
            score = 0.55 + (ts % 1) * 0.2
            if score >= threshold:
                return [Detection(box=(0.1, 0.1, 0.5, 0.5), score=score, prompt=prompts[0] if prompts else "obj")]
        return []


class GroundingDinoDetector(Detector):
    def __init__(self) -> None:
        raise RuntimeError("GroundingDINO unavailable in this MVP image")


class YoloWorldDetector(Detector):
    def __init__(self) -> None:
        raise RuntimeError("YOLO-World unavailable in this MVP image")


def make_detector(name: str) -> Detector:
    if name == "mock":
        return MockDetector()
    if name == "groundingdino":
        return GroundingDinoDetector()
    if name == "yoloworld":
        return YoloWorldDetector()
    return MockDetector()
