"""生产级轻量 Web 服务：多线程并发、内存缓存、静态资源托管、限流与双人合盘接口。"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import re
import ipaddress
from datetime import datetime
import os
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from .pipeline import analyze
from .rules.engine import load_rules, evaluate
from .core.suiyun import scan, scan_dayun_liunian
from .core.fortune import synthesize
from .core.hepan import compare as hepan_compare
from .data.knowledge import day_pillar, shensha_note
from .report.render import render, GLOSSARY
from .report.md2html import convert as md2html

HERE = os.path.dirname(os.path.abspath(__file__))
RULE_DIR = os.path.join(HERE, "rules")
PAGE_PATH = os.path.join(HERE, "report", "page.html")
STATIC_DIR = os.path.join(HERE, "report", "static")
GEO_PATH = os.path.join(HERE, "data", "china_geo.json")

MAX_BODY_BYTES = 8192
RATE_LIMIT_PER_MIN = int(os.environ.get("BAZI_RATE_LIMIT", "120"))

MIME_TYPES = {
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".ico": "image/x-icon",
    ".json": "application/json; charset=utf-8",
    ".html": "text/html; charset=utf-8",
}

SHENSHA_PLAIN_OVERRIDE = {
    "空亡": "这一格暂时使不上力，代表某方面容易落空或延后，不代表凶。",
    "桃花": "代表吸引力、人缘、异性缘，也代表审美和表达。",
    "寡宿": "偏独立、不爱依赖人，感情上晚熟或宁缺毋滥。",
    "孤辰": "性格偏独，喜欢一个人待着，不太爱凑热闹。",
    "将星": "有统御力，适合带团队、管事情。",
    "华盖": "偏孤高，喜欢艺术、玄思，不太合群。",
    "羊刃": "一股刚猛之气，主竞争心强，也要防磕碰。",
    "驿马": "走动多，容易离家、出差、搬迁。",
    "魁罡": "性子刚、有主见，不太服管。",
    "文昌": "读书、写作、考试这类事比较有优势。",
    "天乙贵人": "关键时刻容易遇到帮你的长辈或贵人。",
    "太极贵人": "爱琢磨、好学，对道理类的东西感兴趣。",
    "禄神": "代表稳定的收入和福气，也代表人脉。",
    "金舆": "与配偶或家庭的助力有关。",
    "红鸾": "感情机会多，容易有喜事。",
    "天喜": "心情容易轻快，也主喜事。",
}

_CACHE_LOCK = threading.Lock()
_RULES_CACHE: list[dict] | None = None
_GEO_CACHE: bytes | None = None
_STATIC_CACHE: dict[str, tuple[float, bytes]] = {}
_RATE_LOCK = threading.Lock()
_RATE_BUCKETS: dict[str, deque[float]] = {}


def get_rules() -> list[dict]:
    global _RULES_CACHE
    if _RULES_CACHE is None:
        with _CACHE_LOCK:
            if _RULES_CACHE is None:
                _RULES_CACHE = load_rules(RULE_DIR)
    return _RULES_CACHE


def get_geo_bytes() -> bytes:
    global _GEO_CACHE
    if _GEO_CACHE is None:
        with _CACHE_LOCK:
            if _GEO_CACHE is None:
                with open(GEO_PATH, "rb") as f:
                    _GEO_CACHE = f.read()
    return _GEO_CACHE


def get_file_bytes(fp: str) -> bytes:
    mtime = os.path.getmtime(fp)
    cached = _STATIC_CACHE.get(fp)
    if cached and cached[0] == mtime:
        return cached[1]
    with _CACHE_LOCK:
        cached = _STATIC_CACHE.get(fp)
        if cached and cached[0] == mtime:
            return cached[1]
        with open(fp, "rb") as f:
            data = f.read()
        _STATIC_CACHE[fp] = (mtime, data)
        return data


def _check_rate_limit(ip: str) -> bool:
    if RATE_LIMIT_PER_MIN <= 0:
        return True
    now = time.monotonic()
    cutoff = now - 60.0
    with _RATE_LOCK:
        if ip not in _RATE_BUCKETS and len(_RATE_BUCKETS) >= 4096:
            for key, events in list(_RATE_BUCKETS.items()):
                if not events or events[-1] < cutoff:
                    _RATE_BUCKETS.pop(key, None)
            if len(_RATE_BUCKETS) >= 4096:
                return False
        q = _RATE_BUCKETS.setdefault(ip, deque())
        while q and q[0] < cutoff:
            q.popleft()
        if len(q) >= RATE_LIMIT_PER_MIN:
            return False
        q.append(now)
    return True


def _run_analysis(req: dict) -> dict:
    years = max(1, min(20, int(req.get("years", 5))))
    chart = analyze(
        req.get("birth", "1990-05-20 08:30"),
        req.get("gender", "M"),
        lon=float(req.get("lon", 116.41)),
        lat=float(req["lat"]) if req.get("lat") is not None else None,
        place_name=req.get("place", ""),
        liunian_years=years,
        calendar=req.get("calendar", "solar"),
        leap_month=bool(req.get("leap", False)),
    )
    rules = get_rules()
    chart["suiyun"] = scan(chart, years)
    claims = evaluate(chart, rules)
    fortune = synthesize(chart, claims, chart["suiyun"])
    chart["fortune"] = fortune

    use_wx = set((fortune.get("yongshen") or {}).get("use") or [])
    avoid_wx = set((fortune.get("yongshen") or {}).get("avoid") or [])
    dayun_detail = scan_dayun_liunian(chart, use_wx, avoid_wx)

    day_gz = chart["pillars"]["day"]["gan"] + chart["pillars"]["day"]["zhi"]
    dp_raw = day_pillar(day_gz)
    day_pillar_info = (
        {"gz": day_gz, "level": dp_raw.get("level", ""), "brief": dp_raw.get("brief", "")}
        if dp_raw else None
    )

    shensha_notes: dict[str, str] = {}
    for item in chart.get("shensha") or []:
        name = item["name"]
        if name not in shensha_notes:
            note = SHENSHA_PLAIN_OVERRIDE.get(name) or shensha_note(name)
            if note:
                shensha_notes[name] = note

    md = render(
        chart, claims, chart["suiyun"],
        title=f"八字命盘解读 · {req.get('place', '')}".rstrip(" ·"),
        fortune=fortune,
    )
    return {
        "markdown": md,
        "html": md2html(md),
        "chart": chart,
        "claims": claims,
        "suiyun": chart["suiyun"],
        "fortune": fortune,
        "dayun_detail": dayun_detail,
        "day_pillar_info": day_pillar_info,
        "shensha_notes": shensha_notes,
        "glossary": GLOSSARY,
    }


def _require(ok):
    if not ok:
        raise ValueError("请求格式不合规")


def _unique(pairs):
    obj = {}
    for key, val in pairs:
        _require(key not in obj)
        obj[key] = val
    return obj


def _coordinate(value, limit):
    _require(type(value) in (int, float) and -limit <= value <= limit and math.isfinite(value))


def _validate_person(person):
    _require(type(person) is dict and {"birth", "gender", "lon"} <= person.keys())
    _require(set(person) <= {"birth", "gender", "lon", "lat", "place", "years", "calendar", "leap"})
    birth = person["birth"]
    _require(type(birth) is str and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}", birth))
    y, mo, d, h, mi = map(int, re.findall("[0-9]+", birth))
    _require(1901 <= y <= 2030 and 1 <= mo <= 12 and 1 <= d <= 31 and h < 24 and mi < 60)
    cal = person.get("calendar", "solar")
    leap = person.get("leap", False)
    _require(cal in ("solar", "lunar") and type(leap) is bool)
    if cal == "solar":
        _require(not leap)
        datetime(y, mo, d, h, mi)
    else:
        _require(d <= 30)
    _require(person["gender"] in ("M", "F"))
    _coordinate(person["lon"], 180)
    if person.get("lat") is not None:
        _coordinate(person["lat"], 90)
    place = person.get("place", "")
    _require(type(place) is str and re.fullmatch(r"[\u3400-\u9fff A-Za-z0-9·()（）-]{0,80}", place))
    years = person.get("years", 5)
    _require(type(years) is int and 1 <= years <= 20)


class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 24

    def __init__(self, *args, **kwargs):
        self.slots = threading.BoundedSemaphore(12)
        self.public_origin = os.environ.get("BAZI_PUBLIC_ORIGIN", "").strip()
        if self.public_origin:
            _require(re.fullmatch(r"https://[a-zA-Z0-9.-]+(?::[0-9]{1,5})?", self.public_origin))
        self.trusted_proxy = os.environ.get("BAZI_TRUSTED_PROXY", "").strip()
        if self.trusted_proxy:
            self.trusted_proxy = str(ipaddress.ip_address(self.trusted_proxy))
        super().__init__(*args, **kwargs)

    def process_request(self, request, client_address):
        if not self.slots.acquire(False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()

    def handle_error(self, request, client_address):
        # Do not let a broken connection log client addresses or a traceback.
        pass


def _response_encoding(values: list[str], size: int) -> str | None:
    """按 RFC 9110 §12.5.3 选择 gzip 或原文。两者都被排除时返回 None。"""
    weights = {}
    for item in ",".join(values).lower().split(","):
        name, sep, params = item.partition(";")
        name = name.strip()
        if name not in ("gzip", "identity", "*"):
            continue
        if not sep:
            weights[name] = 1.0
        else:
            match = re.fullmatch(r"q\s*=\s*(0(?:\.[0-9]{0,3})?|1(?:\.0{0,3})?)", params.strip())
            weights[name] = float(match[1]) if match else 0.0
    gzip_q = weights.get("gzip", weights.get("*", 0.0))
    identity_q = weights.get("identity", 0.0 if weights.get("*") == 0 else 1.0)
    if identity_q == 0:
        return "gzip" if gzip_q > 0 else None
    if size >= 1024 and gzip_q > 0 and gzip_q >= weights.get("identity", 0.0):
        return "gzip"
    return "identity"


class Handler(BaseHTTPRequestHandler):
    server_version = "Taixu"
    sys_version = ""

    def setup(self):
        self.request.settimeout(8)
        super().setup()

    def _client_ip(self) -> str:
        peer = self.client_address[0]
        if self.server.trusted_proxy and peer == self.server.trusted_proxy:
            real = self.headers.get_all("X-Real-IP", [])
            if len(real) == 1:
                try:
                    return str(ipaddress.ip_address(real[0]))
                except ValueError:
                    pass
        return peer

    def _same_origin(self):
        host = self.headers.get_all("Host", [])
        origin = self.headers.get_all("Origin", [])
        if len(host) != 1 or len(origin) != 1:
            return False
        peer = self.client_address[0]
        port = self.server.server_port
        if peer in ("127.0.0.1", "::1"):
            for local_host in (f"127.0.0.1:{port}", f"localhost:{port}"):
                if host == [local_host] and origin == ["http://" + local_host]:
                    return True
        configured = self.server.public_origin
        return bool(configured and host == [urlparse(configured).netloc]
                    and origin == [configured] and self.server.trusted_proxy == peer
                    and self.headers.get_all("X-Forwarded-Proto") == ["https"])

    def _send(self, code: int, body: bytes, ctype: str, cache_control: str | None = None):
        headers = getattr(self, "headers", None)
        values = headers.get_all("Accept-Encoding", []) if headers else []
        encoding = _response_encoding(values, len(body))
        if encoding is None:
            code, body, cache_control = 406, b"", "no-store"
        use_gzip = encoding == "gzip"
        payload = gzip.compress(body, compresslevel=6) if use_gzip else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(payload)))
        if use_gzip:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Vary", "Accept-Encoding")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; object-src 'none'; base-uri 'none'; frame-ancestors 'self'; connect-src 'self'; form-action 'self'")
        self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if cache_control:
            self.send_header("Cache-Control", cache_control)
        self.end_headers()
        self.wfile.write(payload)

    def _send_json(self, code: int, data: dict):
        payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self._send(code, payload, "application/json; charset=utf-8", cache_control="no-store")

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            self._send(200, get_file_bytes(PAGE_PATH), "text/html; charset=utf-8", cache_control="no-cache")
        elif path in ("/healthz", "/health"):
            self._send_json(200, {"ok": True, "rules": len(get_rules())})
        elif path == "/cities.json":
            self._send(200, get_geo_bytes(), "application/json; charset=utf-8",
                       cache_control="public, max-age=86400")
        elif path.startswith("/static/"):
            rel = path[len("/static/"):]
            if rel not in ("app.js", "style.css"):
                self._send(404, b"not found", "text/plain")
                return
            fp = os.path.join(STATIC_DIR, rel)
            if not os.path.isfile(fp):
                self._send(404, b"not found", "text/plain")
                return
            ext = os.path.splitext(rel)[1].lower()
            ctype = MIME_TYPES.get(ext, "application/octet-stream")
            self._send(200, get_file_bytes(fp), ctype, cache_control="public, max-age=3600")
        else:
            self._send(404, b"not found", "text/plain")

    def do_POST(self):
        path = urlparse(self.path).path
        if path not in ("/api", "/api/hepan"):
            self._send(404, b"not found", "text/plain")
            return
        if not self._same_origin():
            self._send_json(403, {"error": "请从受信任的安全网址或本机页面打开"})
            return
        if not _check_rate_limit(self._client_ip()):
            self._send_json(429, {"error": "请求过于频繁，请稍后再试"})
            return
        lengths = self.headers.get_all("Content-Length", [])
        if (self.headers.get_all("Transfer-Encoding") or len(lengths) != 1
            or not re.fullmatch("[0-9]{1,5}", lengths[0]) or not 0 < int(lengths[0]) <= MAX_BODY_BYTES):
            self._send_json(413, {"error": "请求长度不符"})
            return
        if (len(self.headers.get_all("Content-Type", [])) != 1
            or self.headers.get_content_type() != "application/json"):
            self._send_json(415, {"error": "仅支持 JSON"})
            return
        try:
            n = int(lengths[0])
            raw = self.rfile.read(n)
            _require(len(raw) == n)
            req = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique, parse_constant=lambda _: _require(False))
            if path == "/api":
                _validate_person(req)
            else:
                _require(type(req) is dict and {"a", "b"} <= req.keys()
                         and set(req) <= {"a", "b", "name_a", "name_b"})
                _require(req.get("name_a", "甲方") == "甲方" and req.get("name_b", "乙方") == "乙方")
                _validate_person(req["a"])
                _validate_person(req["b"])
            if path == "/api":
                res = _run_analysis(req)
                self._send_json(200, res)
            else:
                req_a = req.get("a") or {}
                req_b = req.get("b") or {}
                name_a = (req.get("name_a") or "甲方").strip()[:16] or "甲方"
                name_b = (req.get("name_b") or "乙方").strip()[:16] or "乙方"
                rules = get_rules()
                ca = analyze(
                    req_a.get("birth", "1990-05-20 08:30"),
                    req_a.get("gender", "M"),
                    lon=float(req_a.get("lon", 116.41)),
                    lat=float(req_a["lat"]) if req_a.get("lat") is not None else None,
                    place_name=req_a.get("place", ""),
                    liunian_years=1,
                    calendar=req_a.get("calendar", "solar"),
                    leap_month=bool(req_a.get("leap", False)),
                )
                cb = analyze(
                    req_b.get("birth", "1992-08-15 10:00"),
                    req_b.get("gender", "F"),
                    lon=float(req_b.get("lon", 116.41)),
                    lat=float(req_b["lat"]) if req_b.get("lat") is not None else None,
                    place_name=req_b.get("place", ""),
                    liunian_years=1,
                    calendar=req_b.get("calendar", "solar"),
                    leap_month=bool(req_b.get("leap", False)),
                )
                claims_a = evaluate(ca, rules)
                claims_b = evaluate(cb, rules)
                res = hepan_compare(ca, claims_a, cb, claims_b, name_a=name_a, name_b=name_b)
                self._send_json(200, res)
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            return
        except Exception:
            self._send_json(400, {"error": "未能完成计算，请核对历法、日期、坐标与输入格式"})

    def log_message(self, fmt, *args):
        pass


def serve(host: str | None = None, port: int | None = None):
    host = host or os.environ.get("BAZI_HOST", "127.0.0.1")
    port = int(port or os.environ.get("BAZI_PORT") or os.environ.get("PORT") or 8765)
    # 启动预热规则与地区缓存
    rules = get_rules()
    get_geo_bytes()
    try:
        srv = ReusableThreadingHTTPServer((host, port), Handler)
    except OSError as e:
        if getattr(e, "errno", None) in (48, 98, 10048):
            print(f"端口 {port} 已被占用——可能已有一个窗口在运行。")
            print(f"直接打开：http://{host}:{port}")
            print("若打不开，请先关闭之前的终端窗口，或换一个端口（--port 8080）。")
        else:
            print(f"启动失败：{e}")
        return
    shown = "127.0.0.1" if host in ("0.0.0.0", "") else host
    print(f"八字命盘解读服务已启动（已加载 {len(rules)} 条规则）：", flush=True)
    print(f"  本机访问  http://{shown}:{port}", flush=True)
    print(f"  监听地址  {host}:{port}", flush=True)
    if host == "0.0.0.0":
        print("  （已监听所有网卡；请限制入口，仅通过受信任的 HTTPS 代理转发）", flush=True)
    srv.serve_forever()


def main(argv: list[str] | None = None) -> None:
    """供源码启动脚本和安装后的 taixu-web 共用。"""
    ap = argparse.ArgumentParser(description="八字命盘解读 · Web 服务")
    ap.add_argument("--host", default=os.environ.get("BAZI_HOST", "127.0.0.1"),
                    help="监听地址，默认 127.0.0.1；容器可显式设置公开监听并由宿主限制端口")
    ap.add_argument("--port", type=int,
                    default=os.environ.get("BAZI_PORT") or os.environ.get("PORT") or 8000,
                    help="端口，默认 8000")
    args = ap.parse_args(argv)
    if not 1 <= args.port <= 65535:
        ap.error("端口应在 1 到 65535 之间")
    serve(args.host, args.port)


if __name__ == "__main__":
    main()
