"""
HTTP API for project-root–scoped analysis with **cached** full analysis.

- Does not modify ``repoflow`` package files.
- Run from repo root: ``PYTHONPATH=src python -m project_api.server``
- Serves JSON only; use the Vite app under ``frontend/`` for the browser UI.

Endpoints (GET, JSON):
  ``/`` — service metadata and endpoint list
  ``/health`` — ``{ok: true}``
  ``/files?root=/abs/path`` — list ``*.py`` paths relative to root
  ``/file-graph?root=/abs/path&file=repoflow/cli.py`` — ``file_graph_v1`` (uses cache)
  ``/invalidate?root=/abs/path`` — drop cached analysis for that root (optional)
"""

from __future__ import annotations

import argparse
import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import project_api._paths  # noqa: F401

from repoflow.discovery import iter_python_files

from project_api.analysis_cache import clear_cache, get_or_analyze, invalidate_root
from project_api.file_graph_from_analysis import file_call_graph_from_analysis


def _require_root(query: dict[str, list[str]]) -> Path:
    vals = query.get("root", [])
    if not vals or not vals[0].strip():
        raise ValueError("Missing query parameter: root")
    p = Path(vals[0].strip()).expanduser().resolve()
    if not p.is_dir():
        raise ValueError(f"Not a directory: {p}")
    return p


def _require_file(query: dict[str, list[str]]) -> str:
    vals = query.get("file", [])
    if not vals or not vals[0].strip():
        raise ValueError("Missing query parameter: file")
    return vals[0].strip()


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)

        if parsed.path == "/health":
            self._json(HTTPStatus.OK, {"ok": True})
            return

        if parsed.path == "/files":
            try:
                root = _require_root(query)
                files = [str(p.relative_to(root)) for p in iter_python_files(root)]
                self._json(HTTPStatus.OK, {"files": sorted(files)})
            except ValueError as e:
                self._json(HTTPStatus.BAD_REQUEST, {"error": str(e)})
            return

        if parsed.path == "/file-graph":
            try:
                root = _require_root(query)
                rel_file = _require_file(query)
                analysis = get_or_analyze(root)
                doc = file_call_graph_from_analysis(
                    analysis, project_root=root, relative_file=rel_file
                )
                self._json(HTTPStatus.OK, doc)
            except ValueError as e:
                self._json(HTTPStatus.BAD_REQUEST, {"error": str(e)})
            return

        if parsed.path == "/invalidate":
            try:
                root = _require_root(query)
                removed = invalidate_root(root)
                self._json(HTTPStatus.OK, {"ok": True, "cleared": removed, "root": str(root)})
            except ValueError as e:
                self._json(HTTPStatus.BAD_REQUEST, {"error": str(e)})
            return

        if parsed.path == "/":
            self._json(
                HTTPStatus.OK,
                {
                    "service": "project_api",
                    "endpoints": ["/health", "/files", "/file-graph", "/invalidate"],
                },
            )
            return

        self._json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    def log_message(self, format: str, *args: object) -> None:  # noqa: A003
        return

    def _json(self, status: HTTPStatus, payload: dict) -> None:
        body = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Cached project graph JSON API")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8788)
    ns = parser.parse_args(argv)

    server = ThreadingHTTPServer((ns.host, ns.port), _Handler)
    print(f"project_api listening on http://{ns.host}:{ns.port}")
    print("  API: /health /files /file-graph /invalidate  (GET / for endpoint list)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        clear_cache()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
