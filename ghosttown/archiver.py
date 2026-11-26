"""Archive retrieval layer (Internet Archive CDX + Wayback content)."""
import json
import re
import time
from datetime import datetime, timezone
from html import unescape
from urllib.parse import urljoin, urlparse

import requests

from .cache import Cache

CDX_URL = "https://web.archive.org/cdx/search/cdx"
WEB_URL = "https://web.archive.org/web/"

RETRY_BACKOFF_BASE = 1.5


class ArchiverError(Exception):
    pass


class Archiver:
    def __init__(self, cache=None, timeout=15, pause=0.15, retries=2):
        self.cache = cache or Cache()
        self.timeout = timeout
        self.pause = pause
        self.retries = retries

    # -- helpers --------------------------------------------------------
    @staticmethod
    def normalize(domain):
        """Normalize a domain input to a bare hostname."""
        if not domain:
            raise ValueError("Domain is required")
        host = domain.strip().lower()
        host = re.sub(r"^https?://", "", host)
        host = host.split("/")[0].split("?")[0]
        host = re.sub(r"^www\.", "", host)
        if not host:
            raise ValueError("Domain is required")
        return host

    @staticmethod
    def _timestamp_to_date(timestamp):
        try:
            dt = datetime.strptime(timestamp, "%Y%m%d%H%M%S").replace(
                tzinfo=timezone.utc
            )
            return dt.isoformat()
        except (ValueError, TypeError):
            return None

    def _get_json(self, url, params=None):
        """GET a CDX endpoint with retry/backoff; returns list of dicts."""
        attempts = 0
        last_error = None
        while attempts < self.retries:
            attempts += 1
            try:
                resp = requests.get(url, params=params, timeout=self.timeout)
                if resp.status_code == 200:
                    data = resp.json()
                    if not data:
                        return []
                    headers = data[0]
                    return [dict(zip(headers, row)) for row in data[1:]]
                if resp.status_code in (429, 503):
                    time.sleep(RETRY_BACKOFF_BASE * attempts)
                    continue
                return []
            except (requests.RequestException, ValueError) as exc:
                last_error = exc
                time.sleep(RETRY_BACKOFF_BASE * attempts)
        if last_error:
            raise ArchiverError(f"Archive unavailable: {last_error}")
        return []

    # -- public API ------------------------------------------------------
    def snapshots(self, domain, limit=200, match=True):
        """Return chronological CDX snapshots for a domain."""
        host = self.normalize(domain)
        cache_key = f"cdx:{host}:{limit}:{match}"
        cached = self.cache.get(cache_key)
        if cached is not None:
            return cached
        params = {
            "url": host,
            "output": "json",
            "fl": "timestamp,original,statuscode,mimetype",
            "limit": limit,
        }
        try:
            rows = self._get_json(CDX_URL, params=params)
        except ArchiverError:
            rows = []
        seen = set()
        snapshots = []
        for row in rows:
            ts = str(row.get("timestamp", ""))
            if not ts or ts in seen:
                continue
            seen.add(ts)
            snapshots.append(
                {
                    "timestamp": ts,
                    "date": self._timestamp_to_date(ts),
                    "original": row.get("original"),
                    "statuscode": row.get("statuscode"),
                    "mimetype": row.get("mimetype"),
                }
            )
        snapshots.sort(key=lambda s: s["timestamp"])
        self.cache.set(cache_key, snapshots)
        return snapshots

    def snapshot_summary(self, domain, limit=500):
        """Archaeological summary of a domain."""
        host = self.normalize(domain)
        all_snapshots = self.snapshots(host, limit=limit)
        total = len(all_snapshots)
        if not total:
            return {
                "domain": host,
                "total": 0,
                "earliest": None,
                "latest": None,
                "status_codes": {},
                "timeline": [],
                "note": "No snapshots found in the Internet Archive.",
            }
        status_codes = {}
        for snap in all_snapshots:
            code = str(snap.get("statuscode") or "unknown")
            status_codes[code] = status_codes.get(code, 0) + 1
        timeline = []
        for snap in all_snapshots:
            timeline.append(
                {
                    "timestamp": snap["timestamp"],
                    "date": snap["date"],
                    "statuscode": snap.get("statuscode"),
                    "original": snap.get("original"),
                }
            )
        return {
            "domain": host,
            "total": total,
            "earliest": all_snapshots[0],
            "latest": all_snapshots[-1],
            "status_codes": status_codes,
            "timeline": timeline,
            "note": None,
        }

    def _fetch_page(self, url, timestamp, max_bytes=250000):
        """Fetch the archived original page and extract metadata."""
        attempts = 0
        last_error = None
        while attempts < self.retries:
            attempts += 1
            try:
                if self.pause:
                    time.sleep(self.pause)
                resp = requests.get(
                    f"{WEB_URL}{timestamp}id_/{url}",
                    timeout=self.timeout,
                    headers={"User-Agent": "GhostTown/1.0"},
                )
                if resp.status_code == 200 and resp.text:
                    text = resp.text[:max_bytes]
                    return self._parse_page(text, url, timestamp, resp.status_code)
                # retry on transient failures
                time.sleep(RETRY_BACKOFF_BASE * attempts)
            except (requests.RequestException, ValueError) as exc:
                last_error = exc
                time.sleep(RETRY_BACKOFF_BASE * attempts)
        if last_error:
            return {
                "timestamp": timestamp,
                "url": url,
                "error": str(last_error),
                "available": False,
            }
        return {
            "timestamp": timestamp,
            "url": url,
            "error": "Archive returned no content",
            "available": False,
        }

    def _parse_page(self, html, url, timestamp, status=200):
        title_match = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
        title = unescape(title_match.group(1)).strip() if title_match else None
        links = set()
        for match in re.findall(r'href=["\']([^"\']+)["\']', html, re.IGNORECASE):
            link = unescape(match).strip()
            if link and not link.startswith("#") and not link.startswith("mailto:"):
                links.add(link)
        images = set()
        for match in re.findall(r'src=["\']([^"\']+)["\']', html, re.IGNORECASE):
            src = unescape(match).strip()
            if src:
                images.add(src)
        meta = re.findall(r'<meta[^>]+content=["\']([^"\']+)["\']', html, re.IGNORECASE)
        technologies = set()
        for tech in ("generator", "drupal", "wordpress", "joomla", "shopify", "wix", "squarespace", "php", "asp", "asp.net", "html"):
            if tech in html.lower():
                technologies.add(tech)
        return {
            "timestamp": timestamp,
            "url": url,
            "title": title,
            "links": sorted(links),
            "images": sorted(images),
            "meta_descriptions": meta[:10],
            "technologies": sorted(technologies),
            "status": status,
            "available": True,
            "text_length": len(re.sub(r"<[^>]+>", "", html)),
        }

    def sample_snapshots(self, domain, timestamps, max_snapshots=5):
        """Fetch archived page metadata for a selection of timestamps."""
        host = self.normalize(domain)
        picked = []
        timestamps = list(dict.fromkeys(timestamps))
        if len(timestamps) <= max_snapshots:
            picked = timestamps
        else:
            step = (len(timestamps) - 1) / max(max_snapshots - 1, 1)
            picked = [timestamps[int(i * step)] for i in range(max_snapshots)]
        results = []
        for ts in picked:
            url = f"https://{host}/"
            cache_key = f"page:{host}:{ts}"
            cached = self.cache.get(cache_key)
            if cached is not None:
                results.append(cached)
                continue
            page = self._fetch_page(url, ts)
            self.cache.set(cache_key, page)
            results.append(page)
        return results
