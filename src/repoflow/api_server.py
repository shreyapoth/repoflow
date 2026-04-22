"""Simple local HTTP API for UI workflows."""

from __future__ import annotations

import argparse
import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from repoflow.service import (
    build_graph_document_for_file,
    list_functions_for_file,
    list_python_files,
)


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)
        try:
            if parsed.path == "/health":
                self._json(HTTPStatus.OK, {"ok": True})
                return

            if parsed.path == "/files":
                root = _required_path(query, "root")
                files = list_python_files(root)
                self._json(HTTPStatus.OK, {"files": files})
                return

            if parsed.path == "/functions":
                root = _required_path(query, "root")
                file = _required_str(query, "file")
                functions = list_functions_for_file(root, file)
                self._json(
                    HTTPStatus.OK,
                    {
                        "functions": [
                            {"qualname": f.qualname, "file": f.file, "lineno": f.lineno}
                            for f in functions
                        ]
                    },
                )
                return

            if parsed.path == "/analyze":
                root = _required_path(query, "root")
                file = _required_str(query, "file")
                depth = _optional_int(query, "depth")
                doc = build_graph_document_for_file(root, file, depth)
                self._json(HTTPStatus.OK, doc)
                return

            self._json(HTTPStatus.NOT_FOUND, {"error": "not_found"})
        except (ValueError, OSError) as err:
            self._json(HTTPStatus.BAD_REQUEST, {"error": str(err)})
        except Exception as err:  # pragma: no cover - defensive
            self._json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(err)})

    def log_message(self, format: str, *args: object) -> None:  # noqa: A003
        return

    def _json(self, status: HTTPStatus, payload: dict[str, object]) -> None:
        body = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)


def _required_str(query: dict[str, list[str]], key: str) -> str:
    val = query.get(key, [])
    if not val or not val[0].strip():
        raise ValueError(f"Missing query parameter: {key}")
    return val[0].strip()


def _required_path(query: dict[str, list[str]], key: str) -> Path:
    value = _required_str(query, key)
    path = Path(value).expanduser().resolve()
    if not path.is_dir():
        raise ValueError(f"Not a directory: {path}")
    return path


def _optional_int(query: dict[str, list[str]], key: str) -> int | None:
    val = query.get(key, [])
    if not val or not val[0].strip():
        return None
    parsed = int(val[0].strip())
    if parsed < 0:
        raise ValueError(f"{key} must be >= 0")
    return parsed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="repoflow-serve")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    ns = parser.parse_args(argv)

    server = ThreadingHTTPServer((ns.host, ns.port), _Handler)
    print(f"repoflow api listening on http://{ns.host}:{ns.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
