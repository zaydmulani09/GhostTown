"""API smoke tests (archiver mocked, no live network calls)."""
import json
import os
import tempfile

import pytest

from ghosttown.app import create_app
from ghosttown.archiver import Archiver
from ghosttown.analyzer import Analyzer
from ghosttown.report import Reporter
from ghosttown.cache import Cache


@pytest.fixture()
def app_client(tmp_path, monkeypatch):
    cache_dir = tmp_path / "cache"

    class FakeArchiver(Archiver):
        def __init__(self):
            super().__init__(cache=Cache(directory=cache_dir, ttl=0), pause=0, retries=1)

        def snapshots(self, domain, limit=200, match=True):
            return [
                {"timestamp": "20200101000000", "date": "2020-01-01T00:00:00+00:00", "original": "http://example.com/", "statuscode": "200", "mimetype": "text/html"},
                {"timestamp": "20210101000000", "date": "2021-01-01T00:00:00+00:00", "original": "http://example.com/", "statuscode": "200", "mimetype": "text/html"},
            ]

        def sample_snapshots(self, domain, timestamps, max_snapshots=5):
            return [
                {
                    "timestamp": ts,
                    "url": f"https://{domain}/",
                    "title": f"Title {ts}",
                    "links": ["https://external.example.com/a"],
                    "images": ["https://external.example.com/logo.png"],
                    "technologies": ["html"],
                    "status": 200,
                    "available": True,
                    "text_length": 900,
                }
                for ts in list(dict.fromkeys(timestamps))
            ]

    # Patch the shared archiver/analyzer/reporter inside create_app.
    from ghosttown import app as app_module

    fake = FakeArchiver()
    analyzer = Analyzer(fake)
    reporter = Reporter(fake, analyzer, reports_dir=tmp_path / "reports")

    import ghosttown.app as app_module_pkg

    original_create = app_module_pkg.create_app

    def patched():
        # Rebuild the app with fake dependencies by monkeypatching module internals.
        app = original_create()
        app.reporter = reporter
        return app

    monkeypatch.setattr(app_module_pkg, "Archiver", lambda **kwargs: fake)
    monkeypatch.setattr(app_module_pkg, "Analyzer", lambda archiver=None: analyzer)
    monkeypatch.setattr(app_module_pkg, "Reporter", lambda archiver=None, analyzer=None: reporter)

    app = original_create()
    app.testing = True
    return app.test_client()


def test_archaeology_endpoint(app_client):
    resp = app_client.get("/api/archaeology/example.com")
    assert resp.status_code == 200
    data = json.loads(resp.data)
    assert data["domain"] == "example.com"
    assert data["total"] == 2


def test_archaeology_invalid_domain(app_client):
    resp = app_client.get("/api/archaeology/%20")
    assert resp.status_code == 400


def test_evolution_fossils_relationships_endpoints(app_client):
    for path in ("evolution", "fossils", "relationships", "compare"):
        resp = app_client.get(f"/api/{path}/example.com")
        assert resp.status_code == 200


def test_report_endpoint(app_client, tmp_path):
    resp = app_client.get("/api/report/example.com")
    assert resp.status_code == 200
    data = json.loads(resp.data)
    assert "json" in data and "html" in data
