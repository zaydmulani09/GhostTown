"""Analytical layer: evolution, fossils, relationships, comparison."""
import re
from urllib.parse import urlparse

from .archiver import Archiver


def _host_of(url):
    if not url:
        return None
    if url.startswith("//"):
        url = "https:" + url
    if not re.match(r"^https?://", url):
        url = "https://" + url
    try:
        host = urlparse(url).netloc.lower()
        return re.sub(r"^www\.", "", host) if host else None
    except ValueError:
        return None


class Analyzer:
    def __init__(self, archiver=None):
        self.archiver = archiver or Archiver()

    def evolution(self, domain, max_snapshots=5):
        """Compare archived snapshots across years (titles, links, structure)."""
        host = self.archiver.normalize(domain)
        snapshots = self.archiver.snapshots(host, limit=300)
        timestamps = [s["timestamp"] for s in snapshots]
        pages = self.archiver.sample_snapshots(host, timestamps, max_snapshots)
        by_year = {}
        for page in pages:
            year = None
            if page.get("timestamp"):
                try:
                    year = int(page["timestamp"][:4])
                except ValueError:
                    year = None
            by_year.setdefault(year, []).append(page)
        years = []
        for year, entries in sorted(by_year.items(), key=lambda kv: (kv[0] or 0)):
            titles = [e.get("title") for e in entries if e.get("title")]
            link_count = sum(len(e.get("links", [])) for e in entries)
            years.append(
                {
                    "year": year,
                    "samples": len(entries),
                    "titles": titles[:5],
                    "unique_links": link_count,
                    "available": sum(1 for e in entries if e.get("available")),
                }
            )
        return {
            "domain": host,
            "total_snapshots": len(snapshots),
            "years": years,
            "pages": pages,
            "note": (
                "Evolution reconstructed from available archive data."
                if pages
                else "No archived pages available for this domain."
            ),
        }

    def fossils(self, domain, max_snapshots=6):
        """Digital fossils: technologies, formats, missing pages, disappeared pages."""
        host = self.archiver.normalize(domain)
        snapshots = self.archiver.snapshots(host, limit=200)
        timestamps = [s["timestamp"] for s in snapshots]
        pages = self.archiver.sample_snapshots(host, timestamps, max_snapshots)
        techs = {}
        formats = {}
        missing = 0
        for page in pages:
            if not page.get("available"):
                missing += 1
            for tech in page.get("technologies", []):
                techs[tech] = techs.get(tech, 0) + 1
            for link in page.get("links", []) + page.get("images", []):
                ext = None
                if link:
                    match = re.search(r"\.([a-z0-9]{2,5})(?:[?#]|$)", link.lower())
                    if match:
                        ext = match.group(1)
                if ext:
                    formats[ext] = formats.get(ext, 0) + 1
        disappeared = []
        if len(pages) >= 2:
            first_links = set()
            last_links = set()
            for page in pages:
                first_links.update(page.get("links", []))
            for page in pages:
                last_links.update(page.get("links", []))
            # Compare earliest vs latest available snapshot
            earliest = pages[0]
            latest = pages[-1]
            if earliest.get("links"):
                disappeared = sorted(set(earliest.get("links", [])) - set(latest.get("links", [])))
        return {
            "domain": host,
            "snapshots_checked": len(pages),
            "missing_snapshots": missing,
            "technologies": dict(sorted(techs.items(), key=lambda kv: -kv[1])),
            "file_formats": dict(sorted(formats.items(), key=lambda kv: -kv[1])),
            "disappeared_links": disappeared[:25],
            "note": "Findings reflect available archive data only.",
        }

    def relationships(self, domain, max_snapshots=6):
        """Build an outgoing-link graph between domains."""
        host = self.archiver.normalize(domain)
        snapshots = self.archiver.snapshots(host, limit=120)
        timestamps = [s["timestamp"] for s in snapshots]
        pages = self.archiver.sample_snapshots(host, timestamps, max_snapshots)
        domain_counts = {}
        total_links = 0
        for page in pages:
            for link in page.get("links", []):
                target = _host_of(link)
                if target and target != host:
                    domain_counts[target] = domain_counts.get(target, 0) + 1
                    total_links += 1
        ranked = sorted(domain_counts.items(), key=lambda kv: -kv[1])[:20]
        return {
            "domain": host,
            "pages_checked": len(pages),
            "total_external_links": total_links,
            "external_domains": [
                {"domain": d, "links": count} for d, count in ranked
            ],
            "note": "External domains referenced from archived pages.",
        }

    def compare(self, domain, timestamps, max_snapshots=None):
        """Side-by-side comparison of two or more archived snapshots."""
        host = self.archiver.normalize(domain)
        if not timestamps:
            return {"domain": host, "snapshots": [], "note": "No snapshots provided."}
        pages = self.archiver.sample_snapshots(host, timestamps, max_snapshots or len(timestamps))
        available = [p for p in pages if p.get("available")]
        links_union = set()
        for page in available:
            links_union.update(page.get("links", []))
        details = []
        for page in pages:
            details.append(
                {
                    "timestamp": page.get("timestamp"),
                    "date": (
                        self.archiver._timestamp_to_date(page.get("timestamp"))
                        if page.get("timestamp")
                        else None
                    ),
                    "title": page.get("title"),
                    "available": bool(page.get("available")),
                    "links": len(page.get("links", [])),
                    "images": len(page.get("images", [])),
                    "text_length": page.get("text_length", 0),
                }
            )
        titles = [p.get("title") for p in available]
        return {
            "domain": host,
            "snapshots": details,
            "available_count": len(available),
            "unique_titles": len({t for t in titles if t}),
            "shared_links": len(links_union),
            "note": "Comparison across available archive snapshots.",
        }
