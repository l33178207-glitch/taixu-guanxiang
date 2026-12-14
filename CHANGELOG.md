# Changelog

## v4.1.1 (2026-12-14)
- **Lunar Calendar Input**: Parse lunar dates directly without Gregorian `datetime.fromisoformat` pre-parsing, fixing 177 valid lunar February boundary dates (including Feb 30 and leap Feb 29).
- **Historical China DST (1986–1991)**: Align `CHINA_DST` rules with IANA `Asia/Shanghai` (fixing 1988 start date to April 17 and hour-level 02:00 transition, rejecting nonexistent 02:00–02:59 and supporting `fold` on repeated 01:00–01:59).
- **Frontend Localhost & History Restore**: Allow `http://localhost:<port>` in `app.js` alongside `127.0.0.1`; await `geoReady` before restoring saved province/city/area, `years`, and manual coordinates from history.
- **CLI Entry Point**: Share `bazi.web:main()` with `argparse` port validation between `run.py` and the installed `taixu-web` console script.
- **Cross-Day Report Clarity & Performance**: Clearly separate clock time, standard time, true solar time, and effective chart date in Markdown/Web reports; cache annual Gan-Zhi (`year_ganzhi`) via `lru_cache` (~36x warm report speedup); implement RFC 9110 `Accept-Encoding` negotiation with `Vary: Accept-Encoding`.
- **Tests**: Add comprehensive regression suites (`test_calendar_regression.py`, `test_taixu_web_review.py`, `test_web_entry.py`).

## v4.1.0 (2026-12-14)
- **Web Server**: Allow `http://localhost:<port>` on loopback (`127.0.0.1` / `::1`) alongside `127.0.0.1:<port>` to prevent 403 errors for local developers.
- **Web Server**: Add automatic `gzip` response compression (for responses >= 1 KB when client supports gzip) and mtime-aware in-memory static file caching (`page.html`, `app.js`, `style.css`).
- **Compatibility API**: Pass `lat` coordinates consistently in `/api/hepan` alongside `/api`.
- **Packaging & Docs**: Add PEP 621 `pyproject.toml` (`taixu-web` and `taixu-cli` entry points), `CONTRIBUTING.md`, `SECURITY.md`, and live UI screenshots in bilingual READMEs.
- **Tests**: Add transport tests covering `localhost` same-origin and `gzip` encoding.

## v4.0.0 (2026-12-14)
- Initial MIT open-source release of Taixu Guanxiang v4 with pure-Python BaZi engine, declarative YAML rule engine, true solar time, solo & compatibility reports, Docker support, and 53 automated `pytest` tests.
