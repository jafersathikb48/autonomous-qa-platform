"""Local stub server built from an OpenAPI spec: the offline fallback for test validation.

It answers GET operations with example bodies derived from the response schemas.
"""
import json
import threading
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def example(schema: dict, spec: dict):
    if "$ref" in schema:
        return example(spec["components"]["schemas"][schema["$ref"].split("/")[-1]], spec)
    kind = schema.get("type")
    if kind == "object":
        return {k: example(v, spec) for k, v in schema.get("properties", {}).items()}
    if kind == "array":
        return [example(schema["items"], spec)]
    return {"integer": 1, "number": 1.0, "boolean": True}.get(str(kind), "text")


def respond(spec: dict, path: str) -> tuple[int, object]:
    for template, operations in spec["paths"].items():
        want, got = template.strip("/").split("/"), path.strip("/").split("/")
        if "get" not in operations or len(want) != len(got):
            continue
        pairs = zip(want, got, strict=True)
        if not all(w == g or (w.startswith("{") and g == "1") for w, g in pairs):
            continue
        ok = operations["get"].get("responses", {}).get("200")
        if ok is None:
            continue
        content = ok.get("content", {})
        schema = content.get("application/json", {}).get("schema", {"type": "object"})
        return 200, example(schema, spec)
    return 404, {}


@contextmanager
def serve(spec: dict) -> Iterator[str]:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            status, body = respond(spec, self.path.split("?")[0])
            payload = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *args) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
