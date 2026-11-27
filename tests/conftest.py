"""Shared fixtures: in-memory cache + mocked archiver for deterministic tests."""
import pytest

from ghosttown.cache import Cache
from ghosttown.archiver import Archiver


@pytest.fixture()
def temp_cache(tmp_path):
    return Cache(directory=tmp_path / "cache", ttl=0)


@pytest.fixture()
def archiver(temp_cache):
    return Archiver(cache=temp_cache, pause=0, retries=1)


SAMPLE_SNAPSHOTS = [
    {"timestamp": "20200101000000", "date": "2020-01-01T00:00:00+00:00", "original": "http://example.com/", "statuscode": "200", "mimetype": "text/html"},
    {"timestamp": "20210115000000", "date": "2021-01-15T00:00:00+00:00", "original": "http://example.com/about", "statuscode": "200", "mimetype": "text/html"},
    {"timestamp": "20230601000000", "date": "2023-06-01T00:00:00+00:00", "original": "http://example.com/", "statuscode": "404", "mimetype": "text/html"},
]
