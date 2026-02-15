import json
import subprocess
from pathlib import Path
from typing import Dict, Generator, Tuple


def probe_video(path: str) -> Dict[str, float]:
    cmd = [
        "ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", path,
    ]
    out = subprocess.check_output(cmd, text=True)
    data = json.loads(out)
    streams = [s for s in data.get("streams", []) if s.get("codec_type") == "video"]
    if not streams:
        raise ValueError("No video stream")
    st = streams[0]
    fps_text = st.get("avg_frame_rate", "0/1")
    n, d = fps_text.split("/")
    fps = float(n) / float(d) if float(d) else 0.0
    duration = float(st.get("duration") or data.get("format", {}).get("duration") or 0.0)
    return {"duration_sec": duration, "fps": fps, "width": float(st.get("width", 0)), "height": float(st.get("height", 0))}


def sampled_timestamps(duration_sec: float, fps: float) -> Generator[float, None, None]:
    if duration_sec <= 0:
        return
    step = 1.0 / max(0.1, fps)
    t = 0.0
    while t <= duration_sec:
        yield round(t, 3)
        t += step


def sanitize_filename(name: str) -> str:
    keep = "._-"
    base = Path(name).name
    return "".join(c for c in base if c.isalnum() or c in keep) or "upload.mp4"
