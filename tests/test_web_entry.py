import pytest
from bazi import web


@pytest.mark.parametrize("env_port,argv,expected", [
    (None, [], 8000),
    ("8090", [], 8090),
    ("8090", ["--port", "9077"], 9077),
])
def test_web_entry(monkeypatch, env_port, argv, expected):
    for name in ("BAZI_HOST", "BAZI_PORT", "PORT"):
        monkeypatch.delenv(name, raising=False)
    if env_port:
        monkeypatch.setenv("BAZI_PORT", env_port)
    calls = []
    monkeypatch.setattr(web, "serve", lambda host, port: calls.append((host, port)))
    web.main(argv)
    assert calls == [("127.0.0.1", expected)]
