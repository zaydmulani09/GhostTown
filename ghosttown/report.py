"""Archaeology report generation (HTML + JSON)."""
import json
from datetime import datetime, timezone
from pathlib import Path

from .archiver import Archiver
from .analyzer import Analyzer


class Reporter:
    def __init__(self, archiver=None, analyzer=None, reports_dir=None):
        self.archiver = archiver or Archiver()
        self.analyzer = analyzer or Analyzer(self.archiver)
        requested = Path(reports_dir) if reports_dir else (
            Path(__file__).resolve().parent.parent / "reports"
        )
        try:
            requested.mkdir(parents=True, exist_ok=True)
            probe = requested / ".write-test"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink()
            self.reports_dir = requested
        except OSError:
            import tempfile
            self.reports_dir = Path(tempfile.gettempdir()) / "ghosttown-reports"
            self.reports_dir.mkdir(parents=True, exist_ok=True)

    def build_report_data(self, domain, max_snapshots=6):
        host = self.archiver.normalize(domain)
        archaeology = self.archiver.snapshot_summary(host)
        evolution = self.analyzer.evolution(host, max_snapshots)
        fossils = self.analyzer.fossils(host, max_snapshots)
        relationships = self.analyzer.relationships(host, max_snapshots)
        return {
            "domain": host,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "archaeology": archaeology,
            "evolution": evolution,
            "fossils": fossils,
            "relationships": relationships,
        }

    def save_json(self, domain, data=None, max_snapshots=6):
        payload = data or self.build_report_data(domain, max_snapshots)
        host = self.archiver.normalize(domain)
        path = self.reports_dir / f"{host.replace('.', '_')}.json"
        try:
            path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
        except OSError:
            # Read-only filesystem (serverless): skip persistence.
            pass
        return path

    def save_html(self, domain, data=None, max_snapshots=6):
        payload = data or self.build_report_data(domain, max_snapshots)
        host = self.archiver.normalize(domain)
        path = self.reports_dir / f"{host.replace('.', '_')}.html"
        archaeology = payload["archaeology"]
        fossils = payload["fossils"]
        relationships = payload["relationships"]
        evolution = payload["evolution"]
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>GhostTown Report — {host}</title>
<style>
  body {{ font-family: Georgia, serif; background:#0d0f14; color:#e8e4d8; max-width: 900px; margin: 0 auto; padding: 2rem; line-height: 1.6; }}
  h1,h2,h3 {{ color:#e9c46a; font-weight:600; }}
  .card {{ background:#171a22; border:1px solid #2a2f3a; border-radius:10px; padding:1.2rem 1.4rem; margin:1rem 0; }}
  table {{ width:100%; border-collapse: collapse; font-size: 0.92rem; }}
  th,td {{ text-align:left; padding:0.45rem 0.5rem; border-bottom:1px solid #262a33; }}
  th {{ color:#e9c46a; text-transform:uppercase; font-size:0.72rem; letter-spacing:0.08em; }}
  .muted {{ color:#9a958a; font-size:0.85rem; }}
</style>
</head>
<body>
  <h1>GhostTown Report — {host}</h1>
  <p class="muted">Generated {payload['generated_at']}</p>
  <div class="card">
    <h2>Archaeology</h2>
    <p><strong>{archaeology['total']}</strong> snapshots on record.</p>
    <p><strong>Earliest:</strong> {archaeology['earliest']['date'] if archaeology['earliest'] else 'n/a'}</p>
    <p><strong>Latest:</strong> {archaeology['latest']['date'] if archaeology['latest'] else 'n/a'}</p>
    <p class="muted">{archaeology.get('note') or 'Data complete where available.'}</p>
  </div>
  <div class="card">
    <h2>Evolution</h2>
    <p class="muted">{evolution.get('note')}</p>
    <ul>{''.join(f'<li>{y["year"]}: {y["samples"]} samples, {y["unique_links"]} links ({y["available"]} available)</li>' for y in evolution['years'])}</ul>
  </div>
  <div class="card">
    <h2>Fossils</h2>
    <p><strong>Missing snapshots:</strong> {fossils['missing_snapshots']}</p>
    <p><strong>Technologies:</strong> {', '.join(fossils['technologies'].keys()) or 'none detected'}</p>
    <p><strong>Formats:</strong> {', '.join(fossils['file_formats'].keys()) or 'none detected'}</p>
    <p><strong>Disappeared links:</strong> {len(fossils['disappeared_links'])}</p>
  </div>
  <div class="card">
    <h2>Relationships</h2>
    <p><strong>External links tracked:</strong> {relationships['total_external_links']}</p>
    <table>
      <thead><tr><th>Domain</th><th>Links</th></tr></thead>
      <tbody>
      {''.join(f'<tr><td>{r["domain"]}</td><td>{r["links"]}</td></tr>' for r in relationships['external_domains'])}
      </tbody>
    </table>
  </div>
  <p class="muted">Report reflects archive data as available; reconstructions may be incomplete.</p>
</body>
</html>"""
        try:
            path.write_text(html, encoding="utf-8")
        except OSError:
            # Read-only filesystem (serverless): skip persistence.
            pass
        return path

    def save_both(self, domain, max_snapshots=6):
        host = self.archiver.normalize(domain)
        data = self.build_report_data(host, max_snapshots)
        json_path = self.save_json(host, data)
        html_path = self.save_html(host, data)
        return {"json": str(json_path), "html": str(html_path), "data": data}
