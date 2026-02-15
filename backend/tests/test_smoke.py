import io
import os
import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient

os.environ['DB_PATH'] = '/tmp/formsdetector_test.sqlite'
os.environ['UPLOAD_DIR'] = '/tmp/formsdetector_uploads'

from backend.app.main import app
from backend.worker import tasks


def fake_probe(path: str):
    return {'duration_sec': 8.0, 'fps': 30.0, 'width': 1920.0, 'height': 1080.0}


def test_api_two_videos(monkeypatch):
    monkeypatch.setattr('backend.app.main.probe_video', fake_probe)
    monkeypatch.setattr(tasks, 'probe_video', fake_probe)

    class DummyQ:
        def enqueue(self, fn, job_id, item_id, retry=None):
            fn(job_id, item_id)

    monkeypatch.setattr('backend.app.main.get_queue', lambda: DummyQ())

    c = TestClient(app)
    files = [
        ('files', ('a.mp4', io.BytesIO(b'1'), 'video/mp4')),
        ('files', ('b.mp4', io.BytesIO(b'2'), 'video/mp4')),
    ]
    r = c.post('/api/jobs', data={'prompt': 'car'}, files=files)
    assert r.status_code == 200
    job = r.json()
    rr = c.get(f"/api/jobs/{job['job_id']}/results")
    assert rr.status_code == 200
    assert len(rr.json()['items']) == 2
