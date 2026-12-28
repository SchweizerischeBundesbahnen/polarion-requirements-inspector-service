import socket
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from app import healthcheck_probe


@pytest.fixture
def serve(monkeypatch):
    """Serve one status on a free port and point the probe at it. Yields the requested paths."""
    servers = []

    def start(status: int) -> list[str]:
        paths = []

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                paths.append(self.path)
                self.send_response(status)
                self.end_headers()

        server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append(server)
        monkeypatch.setenv("PORT", str(server.server_port))
        return paths

    yield start
    for server in servers:
        server.shutdown()
        server.server_close()


def test_healthy(serve):
    paths = serve(200)
    assert healthcheck_probe.main() == 0
    assert paths == ["/version"]


def test_proxy_is_not_used(serve, monkeypatch):
    serve(200)
    monkeypatch.setenv("http_proxy", "http://127.0.0.1:1")
    assert healthcheck_probe.main() == 0


def test_error_status(serve, capsys):
    serve(500)
    assert healthcheck_probe.main() == 1
    assert "500" in capsys.readouterr().err


def test_nothing_listens(monkeypatch):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        monkeypatch.setenv("PORT", str(sock.getsockname()[1]))
        assert healthcheck_probe.main() == 1


def test_invalid_port(monkeypatch):
    monkeypatch.setenv("PORT", "abc")
    assert healthcheck_probe.main() == 1
