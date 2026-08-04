"""Tiny local server that answers according to an OpenAPI spec."""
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
    return {"integer": 1, "number": 1.0, "boolean": True}.get(kind, "text")


def respond(spec: dict, path: str) -> tuple[int, object]:
    for template, operations in spec["paths"].items():
        want, got = template.strip("/").split("/"), path.strip("/").split("/")
        if "get" not in operations or len(want) != len(got):
            continue
        if not all(w == g or (w.startswith("{") and g == "1") for w, g in zip(want, got)):
            continue
        content = operations["get"]["responses"]["200"].get("content", {})
        schema = content.get("application/json", {}).get("schema", {"type": "object"})
        return 200, example(schema, spec)
    return 404, {}


@contextmanager
def serve(spec: dict) -> Iterator[str]:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            status, body = respond(spec, self.path.split("?")[0])
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def log_message(self, *args) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
