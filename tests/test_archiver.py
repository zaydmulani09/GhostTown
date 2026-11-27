"""Unit tests for the Archiver layer (network calls mocked)."""
import pytest

from ghosttown.archiver import Archiver


class FakeArchiver(Archiver):
    """Offline archiver for deterministic tests."""

    def __init__(self, cache, snapshots=None):
        super().__init__(cache=cache, pause=0, retries=1)
        self._snapshots = snapshots if snapshots is not None else []

    def snapshots(self, domain, limit=200, match=True):
        return self._snapshots

    def sample_snapshots(self, domain, timestamps, max_snapshots=5):
        pages = []
        for ts in list(dict.fromkeys(timestamps)):
            pages.append(
                {
                    "timestamp": ts,
                    "url": f"https://{domain}/",
                    "title": f"Title for {ts}",
                    "links": ["https://external.example.com/a", "/internal"],
                    "images": ["https://external.example.com/logo.png"],
                    "technologies": ["html"],
                    "status": 200,
                    "available": True,
                    "text_length": 1200,
                }
            )
        return pages


def test_normalize_strips_protocol_and_www(temp_cache):
    archiver = FakeArchiver(temp_cache, [])
    assert archiver.normalize("https://www.Example.com/page?q=1") == "example.com"
    with pytest.raises(ValueError):
        archiver.normalize("")


def test_snapshot_summary_reports_totals(temp_cache):
    archiver = FakeArchiver(
        temp_cache,
        [
            {"timestamp": "20200101000000", "date": "2020-01-01T00:00:00+00:00", "original": "http://a/", "statuscode": "200", "mimetype": "text/html"},
            {"timestamp": "20200102000000", "date": "2020-01-02T00:00:00+00:00", "original": "http://a/", "statuscode": "404", "mimetype": "text/html"},
        ],
    )
    summary = archiver.snapshot_summary("a.example.com")
    assert summary["total"] == 2
    assert summary["earliest"]["timestamp"] == "20200101000000"
    assert summary["latest"]["timestamp"] == "20200102000000"
    assert summary["status_codes"] == {"200": 1, "404": 1}


def test_snapshot_summary_empty_domain(temp_cache):
    archiver = FakeArchiver(temp_cache, [])
    summary = archiver.snapshot_summary("gone.example.com")
    assert summary["total"] == 0
    assert "No snapshots" in summary["note"]
