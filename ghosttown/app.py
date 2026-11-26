"""GhostTown Flask application."""
import json
import re
from datetime import datetime, timezone

from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_file

from .analyzer import Analyzer
from .archiver import Archiver, ArchiverError
from .cache import Cache
from .report import Reporter


def create_app(config=None):
    BASE_DIR = Path(__file__).resolve().parent.parent
    app = Flask(__name__, template_folder=str(BASE_DIR / "templates"), static_folder=str(BASE_DIR / "static"))
    app.config["JSON_SORT_KEYS"] = False
    cache = Cache()
    archiver = Archiver(cache=cache)
    analyzer = Analyzer(archiver)
    reporter = Reporter(archiver, analyzer)

    def _domain(value):
        return archiver.normalize(value)

    def _error(message, status=400):
        return jsonify({"error": message, "domain": None}), status

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/archaeology/<path:domain>")
    def archaeology(domain):
        try:
            host = _domain(domain)
        except ValueError as exc:
            return _error(str(exc), 400)
        try:
            summary = archiver.snapshot_summary(host)
        except ArchiverError as exc:
            return _error(str(exc), 502)
        return jsonify(summary)

    @app.get("/api/evolution/<path:domain>")
    def evolution(domain):
        try:
            host = _domain(domain)
        except ValueError as exc:
            return _error(str(exc), 400)
        max_snapshots = int(request.args.get("max_snapshots", 5))
        return jsonify(analyzer.evolution(host, max_snapshots))

    @app.get("/api/fossils/<path:domain>")
    def fossils(domain):
        try:
            host = _domain(domain)
        except ValueError as exc:
            return _error(str(exc), 400)
        max_snapshots = int(request.args.get("max_snapshots", 5))
        return jsonify(analyzer.fossils(host, max_snapshots))

    @app.get("/api/relationships/<path:domain>")
    def relationships(domain):
        try:
            host = _domain(domain)
        except ValueError as exc:
            return _error(str(exc), 400)
        max_snapshots = int(request.args.get("max_snapshots", 5))
        return jsonify(analyzer.relationships(host, max_snapshots))

    @app.get("/api/compare/<path:domain>")
    def compare(domain):
        try:
            host = _domain(domain)
        except ValueError as exc:
            return _error(str(exc), 400)
        raw = request.args.get("timestamps", "")
        timestamps = [t for t in raw.split(",") if t]
        if not timestamps:
            snapshots = archiver.snapshots(host, limit=50)
            timestamps = [s["timestamp"] for s in snapshots[:: max(1, len(snapshots) // 2 or 1)]][:4]
        return jsonify(analyzer.compare(host, timestamps))

    @app.get("/api/report/<path:domain>")
    def report(domain):
        try:
            host = _domain(domain)
        except ValueError as exc:
            return _error(str(exc), 400)
        max_snapshots = int(request.args.get("max_snapshots", 5))
        fmt = request.args.get("format", "both")
        if fmt == "json":
            paths = {"json": str(reporter.save_json(host, max_snapshots=max_snapshots))}
        elif fmt == "html":
            paths = {"html": str(reporter.save_html(host, max_snapshots=max_snapshots))}
        else:
            paths = reporter.save_both(host, max_snapshots)
            return jsonify(
                {
                    "domain": host,
                    "json": paths["json"],
                    "html": paths["html"],
                    "generated_at": datetime.now(timezone.utc).isoformat(),
                }
            )
        return jsonify({"domain": host, **paths})

    @app.get("/api/analyze/<path:domain>")
    def analyze(domain):
        try:
            host = _domain(domain)
        except ValueError as exc:
            return _error(str(exc), 400)
        max_snapshots = int(request.args.get("max_snapshots", 5))
        payload = reporter.build_report_data(host, max_snapshots)
        return jsonify(payload)

    @app.errorhandler(404)
    def not_found(_):
        return jsonify({"error": "Not found"}), 404

    return app


def run_server(host="127.0.0.1", port=5050, debug=False):
    app = create_app()
    app.run(host=host, port=port, debug=debug)


if __name__ == "__main__":
    run_server()
