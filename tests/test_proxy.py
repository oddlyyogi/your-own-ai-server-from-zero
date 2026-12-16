import http.client
import json
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from server import keygen, proxy

KEY = keygen.new_key()


class FakeModel(BaseHTTPRequestHandler):
    """Stands in for Ollama or llama-server: no model, canned replies."""

    protocol_version = "HTTP/1.1"
    gate = threading.Event()  # the stream test opens it
    seen = []

    def do_GET(self):
        self.seen.append(dict(self.headers))
        if self.path != "/v1/models":
            self.reply(404, b'{"error": "not found"}')
            return
        self.reply(200, b'{"data": [{"id": "fake"}]}')

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        if self.path in ("/stream", "/long"):
            self.stream()
            return
        self.reply(200, b'{"echo": ' + body + b"}")

    def reply(self, status, body):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def stream(self):
        self.send_response(200)
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        self.chunk(b"data: one\n\n")
        self.gate.wait(5)  # hold the rest until the client saw "one"
        self.chunk(b"data: two\n\n")
        if self.path == "/long":  # a long answer nobody reads any more
            for _ in range(2000):
                self.chunk(b"data: more\n\n" * 100)
        self.chunk(b"")

    def chunk(self, data):
        self.wfile.write(b"%x\r\n%s\r\n" % (len(data), data))
        self.wfile.flush()

    def handle(self):
        try:
            super().handle()
        except OSError:
            pass  # the proxy closed the connection: fine for a fake

    def log_message(self, *args):
        pass


def start(server):
    run = threading.Thread(target=server.serve_forever, args=(0.05,))
    run.daemon = True
    run.start()
    return server


@pytest.fixture
def upstream():
    server = start(ThreadingHTTPServer(("127.0.0.1", 0), FakeModel))
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture
def port(upstream):
    server = start(proxy.make_server(KEY, upstream, port=0))
    yield server.server_port
    server.shutdown()


def call(port, method, path, key=None, body=None):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    headers = {"Authorization": f"Bearer {key}"} if key else {}
    conn.request(method, path, body, headers)
    return conn.getresponse()


def test_missing_key_is_401(port):
    reply = call(port, "GET", "/v1/models")
    assert reply.status == 401
    assert b"missing or wrong API key" in reply.read()


def test_wrong_key_is_401(port):
    wrong = keygen.new_key()
    reply = call(port, "GET", "/v1/models", key=wrong)
    assert reply.status == 401


def test_key_without_bearer_is_401(port):
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    conn.request("GET", "/v1/models", headers={"Authorization": KEY})
    assert conn.getresponse().status == 401


def test_refused_request_never_reaches_the_model(port):
    FakeModel.seen.clear()
    call(port, "GET", "/v1/models").read()
    assert FakeModel.seen == []


def test_right_key_passes_through(port):
    reply = call(port, "GET", "/v1/models", key=KEY)
    assert reply.status == 200
    assert json.loads(reply.read()) == {"data": [{"id": "fake"}]}


def test_post_body_passes_through(port):
    body = json.dumps({"model": "fake", "messages": []})
    reply = call(port, "POST", "/v1/chat/completions", KEY, body)
    assert json.loads(reply.read()) == {"echo": json.loads(body)}


def test_upstream_status_passes_through(port):
    assert call(port, "GET", "/nothing", key=KEY).status == 404


def test_streaming_passes_through(port):
    FakeModel.gate.clear()
    reply = call(port, "POST", "/stream", KEY, b"{}")
    first = reply.read1()  # arrives while the model still holds "two"
    assert first == b"data: one\n\n"
    FakeModel.gate.set()
    assert reply.read() == b"data: two\n\n"


def test_client_hanging_up_is_quiet(port, capsys):
    FakeModel.gate.clear()
    client = socket.create_connection(("127.0.0.1", port))
    client.sendall(b"POST /long HTTP/1.1\r\nContent-Length: 0\r\n"
                   b"Authorization: Bearer " + KEY.encode() + b"\r\n\r\n")
    seen = b""
    while b"data: one" not in seen:
        seen += client.recv(4096)
    client.close()  # like `| head -3`: the client stops reading
    FakeModel.gate.set()
    time.sleep(0.5)
    assert call(port, "GET", "/v1/models", key=KEY).status == 200
    assert "Traceback" not in capsys.readouterr().err


def test_model_server_down_is_502():
    server = start(proxy.make_server(KEY, "http://127.0.0.1:9", 0))
    reply = call(server.server_port, "GET", "/v1/models", key=KEY)
    server.shutdown()
    assert reply.status == 502
    assert KEY.encode() not in reply.read()


def test_key_never_echoed(port, capsys):
    near = KEY[:-1] + ("a" if KEY[-1] != "a" else "b")
    bodies = [call(port, "GET", "/v1/models", key=near).read(),
              call(port, "GET", "/v1/models").read(),
              call(port, "GET", "/v1/models", key=KEY).read()]
    logs = capsys.readouterr()
    for text in bodies + [logs.out.encode(), logs.err.encode()]:
        assert KEY.encode() not in text
        assert near.encode() not in text
    assert '"GET /v1/models HTTP/1.1" 401' in logs.out


def test_load_key(tmp_path):
    env = tmp_path / ".env"
    env.write_text(f"OTHER=1\nHUSH_API_KEY={KEY}\n")
    assert proxy.load_key(env) == KEY


def test_load_key_rejects_the_placeholder(tmp_path):
    env = tmp_path / ".env"
    env.write_text("HUSH_API_KEY=put-your-key-here\n")
    with pytest.raises(SystemExit) as error:
        proxy.load_key(env)
    assert "put-your" not in str(error.value)
