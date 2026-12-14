import gzip
import json
from http.client import HTTPConnection
from threading import Thread

import pytest

from bazi.web import Handler, ReusableThreadingHTTPServer

A = dict(birth="1990-05-20 08:30", gender="M", lon=0, lat=0)
B = dict(birth="1992-08-15 10:00", gender="F", lon=121.47)


@pytest.fixture(scope="module")
def post():
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("BAZI_PUBLIC_ORIGIN", "https://taixu.example")
        patch.setenv("BAZI_TRUSTED_PROXY", "127.0.0.1")
        server = ReusableThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def request(data, path="/api", **headers):
            conn = HTTPConnection(*server.server_address, timeout=20)
            try:
                body = data if isinstance(data, bytes) else json.dumps(data)
                opts = {"Content-Type": "application/json",
                        "Origin": f"http://127.0.0.1:{server.server_port}", **headers}
                conn.request("POST", path, body, opts)
                response = conn.getresponse()
                assert "no-store" in response.getheader("Cache-Control")
                return response.status, json.loads(response.read())
            finally:
                conn.close()

        try:
            yield request
        finally:
            server.shutdown()
            thread.join()
            server.server_close()


def test_reports(post):
    status, result = post(A)
    assert status == 200 and result["chart"]["pillars"] and result["html"]
    status, result = post({"a": A, "b": B}, "/api/hepan")
    assert status == 200 and result["dimensions"] and "score" in result


@pytest.mark.parametrize("data", [dict(A, years=0), dict(A, birth="2001-02-29 00:00"),
                                   dict(A, lon=True), dict(A, lat=91), dict(A, name="private"),
                                   b'{"a":1,"a":2}', {}])
def test_validation(post, data):
    status, result = post(data)
    assert status == 400 and "private" not in result["error"]


def test_limits(post):
    assert post(b" " * 8193)[0] == 413
    assert post(A, **{"Content-Type": "text/plain"})[0] == 415
    assert post({"a": A, "b": B, "name_a": "private"}, "/api/hepan")[0] == 400


def test_proxy_contract(post):
    proxy = {"Origin": "https://taixu.example", "Host": "taixu.example"}
    assert post(A, **proxy)[0] == 403
    proxy["X-Forwarded-Proto"] = "https"
    assert post(A, **proxy)[0] == 200
    proxy["Origin"] = "http://taixu.example"
    assert post(A, **proxy)[0] == 403


def test_localhost_and_gzip():
    server = ReusableThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        port = server.server_port
        conn = HTTPConnection("127.0.0.1", port, timeout=20)
        # localhost origin should be accepted on loopback
        conn.request(
            "POST",
            "/api",
            json.dumps(A),
            {
                "Content-Type": "application/json",
                "Host": f"localhost:{port}",
                "Origin": f"http://localhost:{port}",
                "Accept-Encoding": "gzip",
            },
        )
        resp = conn.getresponse()
        raw = resp.read()
        assert resp.status == 200
        assert resp.getheader("Content-Encoding") == "gzip"
        parsed = json.loads(gzip.decompress(raw))
        assert parsed["chart"]["pillars"]
        conn.close()
    finally:
        server.shutdown()
        thread.join()
        server.server_close()
