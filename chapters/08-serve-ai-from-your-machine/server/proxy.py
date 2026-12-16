"""Hush: a tiny auth proxy. Only requests with our key reach the model."""
import argparse
import hmac
import http.client
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

HOST = "127.0.0.1"  # this machine only; never 0.0.0.0 without a firewall
PORT = 9438
UPSTREAM = "http://127.0.0.1:11434"
ENV_FILE = Path(__file__).parent.parent / ".env"
# Headers about one connection, not about the request itself.
SKIP = {"connection", "keep-alive", "transfer-encoding", "host",
        "content-length", "server", "date"}


def load_key(path=ENV_FILE, name="HUSH_API_KEY"):
    for line in Path(path).read_text().splitlines():
        if line.startswith(name + "="):
            key = line.split("=", 1)[1].strip()
            if len(key) >= 32:
                return key
    raise SystemExit(f"no usable {name} in {Path(path).name}")


def key_ok(header, key):
    expected = f"Bearer {key}".encode()
    given = (header or "").encode()
    return hmac.compare_digest(given, expected)  # no early exit


class Proxy(BaseHTTPRequestHandler):
    key = None
    upstream = urlsplit(UPSTREAM)

    def do_GET(self):
        self.forward()

    def do_POST(self):
        self.forward()

    def refuse(self, status, message):
        body = json.dumps({"error": {"message": message}}).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def forward(self):
        if not key_ok(self.headers.get("Authorization"), self.key):
            self.refuse(401, "missing or wrong API key")
            return
        size = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(size)
        headers = {k: v for k, v in self.headers.items()
                   if k.lower() not in SKIP}
        up = http.client.HTTPConnection(
            self.upstream.hostname, self.upstream.port, timeout=600)
        try:
            up.request(self.command, self.path, body, headers)
            reply = up.getresponse()
        except OSError:
            self.refuse(502, "the model server is not answering")
            return
        self.send_response(reply.status)
        for name, value in reply.getheaders():
            if name.lower() not in SKIP:
                self.send_header(name, value)
        self.end_headers()
        try:
            while chunk := reply.read1():  # pass each piece on at once
                self.wfile.write(chunk)
                self.wfile.flush()
        except ConnectionError:
            pass  # the client hung up: stop passing the answer on
        up.close()

    def log_message(self, form, *args):
        print(form % args, flush=True)  # request line + status, no headers


def make_server(key, upstream=UPSTREAM, port=PORT):
    fields = {"key": key, "upstream": urlsplit(upstream)}
    handler = type("Handler", (Proxy,), fields)
    return ThreadingHTTPServer((HOST, port), handler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", default=UPSTREAM)
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args()
    server = make_server(load_key(), args.upstream, args.port)
    print(f"Hush proxy on http://{HOST}:{args.port} -> {args.upstream}")
    server.serve_forever()


if __name__ == "__main__":
    main()
