import os
from dataclasses import dataclass


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).lower() in {"1", "true", "yes", "on"}


@dataclass
class Settings:
    app_port: int = int(os.getenv("PORT", "8080"))
    db_path: str = os.getenv("DB_PATH", "/data/db/app.sqlite")
    upload_dir: str = os.getenv("UPLOAD_DIR", "/data/uploads")
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    max_files_per_job: int = int(os.getenv("MAX_FILES_PER_JOB", "10"))
    max_file_mb: int = int(os.getenv("MAX_FILE_MB", "500"))
    max_total_mb: int = int(os.getenv("MAX_TOTAL_MB", "1500"))
    max_duration_min: int = int(os.getenv("MAX_DURATION_MIN", "60"))

    detector: str = os.getenv("DETECTOR", "mock")
    use_sam2: bool = _bool("USE_SAM2", False)
    allow_user_sam2_toggle: bool = _bool("ALLOW_USER_SAM2_TOGGLE", True)

    sam2_model_path: str = os.getenv("SAM2_MODEL_PATH", "/models/sam2/model.pt")
    sam2_min_mask_area_ratio: float = float(os.getenv("SAM2_MIN_MASK_AREA_RATIO", "0.01"))
    sam2_min_persist_frames: int = int(os.getenv("SAM2_MIN_PERSIST_FRAMES", "2"))
    sam2_max_gap_frames: int = int(os.getenv("SAM2_MAX_GAP_FRAMES", "2"))
    sam2_score_weight: float = float(os.getenv("SAM2_SCORE_WEIGHT", "0.3"))
    task_retries: int = int(os.getenv("TASK_RETRIES", "2"))


settings = Settings()
