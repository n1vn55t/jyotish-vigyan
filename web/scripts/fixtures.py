"""Regenerate web/test-fixtures/*.json from the API (run from the repo root):  backend/.venv/bin/python web/scripts/fixtures.py
The web view test renders every screen against these, so they must come from the real endpoints."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # repo root, so `v2` imports

from fastapi.testclient import TestClient

from v2.api.app import app

OUT = Path(__file__).resolve().parent.parent / "test-fixtures"
BODY = {"birth": {"date": "1990-01-15", "time": "10:30:00", "tz": "Asia/Kolkata", "lat": 25.4358, "lon": 81.8463},
        "query_time": "2026-11-30T06:00:00Z", "judgment_place": {"lat": 28.6139, "lon": 77.209, "tz": "Asia/Kolkata"}}
C = TestClient(app)
for name, path, extra in [("chart", "/chart", {}), ("kp", "/kp", {}), ("lal-kitab", "/lal-kitab", {}),
                          ("predict", "/predict", {"years_ahead": 5, "past_years": 15}),
                          ("timing", "/timing", {"event": "wealth", "window_days": 365})]:
    r = C.post(path, json=BODY | extra)
    assert r.status_code == 200, (path, r.text)
    (OUT / f"{name}.json").write_text(json.dumps(r.json(), ensure_ascii=False))
print("wrote", sorted(p.name for p in OUT.iterdir()))
