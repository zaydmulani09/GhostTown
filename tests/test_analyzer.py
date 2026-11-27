"""Unit tests for the analyzer (archiver mocked)."""
from ghosttown.analyzer import Analyzer
from tests.test_archiver import FakeArchiver


def test_evolution_and_fossils_and_relationships(temp_cache):
    archiver = FakeArchiver(
        temp_cache,
        [
            {"timestamp": "20200101000000", "date": "2020-01-01T00:00:00+00:00", "original": "http://example.com/", "statuscode": "200", "mimetype": "text/html"},
            {"timestamp": "20220101000000", "date": "2022-01-01T00:00:00+00:00", "original": "http://example.com/", "statuscode": "200", "mimetype": "text/html"},
        ],
    )
    analyzer = Analyzer(archiver)

    evolution = analyzer.evolution("example.com", max_snapshots=2)
    assert evolution["domain"] == "example.com"
    assert evolution["total_snapshots"] == 2
    assert len(evolution["years"]) == 2

    fossils = analyzer.fossils("example.com", max_snapshots=2)
    assert fossils["snapshots_checked"] == 2
    assert "html" in fossils["technologies"]

    relationships = analyzer.relationships("example.com", max_snapshots=2)
    assert relationships["total_external_links"] >= 2
    assert any(r["domain"] == "external.example.com" for r in relationships["external_domains"])


def test_compare_lists_snapshots(temp_cache):
    archiver = FakeArchiver(temp_cache, [])
    analyzer = Analyzer(archiver)
    result = analyzer.compare("example.com", ["20200101000000", "20210101000000"])
    assert result["available_count"] == 2
    assert result["shared_links"] >= 1
