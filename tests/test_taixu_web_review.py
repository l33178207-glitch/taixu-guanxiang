"""在太虚观象源码根目录运行 python -m pytest -q -s 此文件路径。

只使用合成输入及本机随机端口，测试静态缓存时只读写 pytest 的临时文件。
"""
import gzip
import json
import os
from http.client import HTTPConnection
from threading import Thread
from unittest.mock import patch

import pytest

from bazi import web


@pytest.fixture(scope="module")
def request_local():
    with web.ReusableThreadingHTTPServer(("127.0.0.1", 0), web.Handler) as srv:
        worker = Thread(target=srv.serve_forever, daemon=True)
        worker.start()

        def send(path, encoding, data=None):
            conn = HTTPConnection(*srv.server_address, timeout=15)
            host = f"localhost:{srv.server_port}"
            headers = {"Host": host, "Origin": f"http://{host}",
                       "Accept-Encoding": encoding, "Content-Type": "application/json"}
            try:
                body = json.dumps(data) if data is not None else None
                conn.request("POST" if body else "GET", path, body, headers)
                response = conn.getresponse()
                raw = response.read()
                assert response.status == 200
                assert int(response.getheader("Content-Length")) == len(raw)
                return response.headers, raw
            finally:
                conn.close()
        try:
            yield send
        finally:
            srv.shutdown()
            worker.join()


A = dict(birth="1990-05-20 08:30", gender="M", lon=116.4, lat=39.9)
B = dict(birth="1992-08-15 10:00", gender="F", lon=121.47, lat=31.2)


@pytest.mark.parametrize("path", ["/", "/static/app.js?v=4", "/static/style.css?v=4",
                                  "/cities.json", "/api"])
def test_compression_roundtrip(request_local, path):
    data = A if path == "/api" else None
    _, plain = request_local(path, "identity", data)
    headers, packed = request_local(path, "gzip", data)
    assert headers["Content-Encoding"] == "gzip"
    assert gzip.decompress(packed) == plain
    print(f"{path}  {len(plain)} -> {len(packed)} bytes  saved {1-len(packed)/len(plain):.1%}")


def test_gzip_opt_out(request_local):
    headers, _ = request_local("/static/app.js?v=4", "gzip;q=0, identity;q=1")
    assert headers.get("Content-Encoding", "identity") == "identity"


def test_vary_on_both_versions(request_local):
    for encoding in ("gzip", "identity"):
        headers, _ = request_local("/static/style.css?v=4", encoding)
        vary = [v.strip().lower() for v in headers.get("Vary", "").split(",")]
        assert "accept-encoding" in vary, (encoding, vary)


def test_static_cache_refresh(tmp_path):
    asset = tmp_path / "sample.css"
    asset.write_bytes(b"first")
    stamp = asset.stat().st_mtime
    try:
        first = web.get_file_bytes(str(asset))
        assert web.get_file_bytes(str(asset)) is first
        asset.write_bytes(b"second")
        os.utime(asset, (stamp + 2, stamp + 2))
        assert web.get_file_bytes(str(asset)) == b"second"
    finally:
        web._STATIC_CACHE.pop(str(asset), None)


def test_hepan_latitude_forwarding(request_local):
    with patch.object(web, "analyze", wraps=web.analyze) as analyze:
        _, raw = request_local("/api/hepan", "identity", {"a": A, "b": B})
        assert json.loads(raw)["dimensions"]
        assert [call.kwargs.get("lat") for call in analyze.call_args_list] == [39.9, 31.2]


@pytest.mark.parametrize("values,size,expected", [
    ([], 4096, "identity"),
    (["gzip"], 512, "identity"),
    (["gzip, identity;q=0"], 512, "gzip"),
    (["gzip;q=0.3, identity;q=0.9"], 4096, "identity"),
    (["*", "gzip;q=0"], 4096, "identity"),
    (["gzip;q=0, identity;q=0"], 4096, None),
])
def test_encoding_preference(values, size, expected):
    assert web._response_encoding(values, size) == expected
