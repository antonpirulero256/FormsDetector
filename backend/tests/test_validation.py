from fastapi import HTTPException

from backend.app.main import _validate_limits
from backend.app.config import settings


class F:
    filename = 'a.mp4'


def test_validate_limits_ok():
    _validate_limits([F()])


def test_validate_limits_too_many(monkeypatch):
    monkeypatch.setattr(settings, 'max_files_per_job', 1)
    try:
        _validate_limits([F(), F()])
        assert False
    except HTTPException as e:
        assert e.status_code == 400
