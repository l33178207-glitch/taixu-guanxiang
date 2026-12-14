# Changelog

## v4.1.0 (2026-12-14)
- **Web Server**: Allow `http://localhost:<port>` on loopback (`127.0.0.1` / `::1`) alongside `127.0.0.1:<port>` to prevent 403 errors for local developers.
- **Web Server**: Add automatic `gzip` response compression (for responses >= 1 KB when client supports gzip) and mtime-aware in-memory static file caching (`page.html`, `app.js`, `style.css`).
- **Compatibility API**: Pass `lat` coordinates consistently in `/api/hepan` alongside `/api`.
- **Packaging & Docs**: Add PEP 621 `pyproject.toml` (`taixu-web` and `taixu-cli` entry points), `CONTRIBUTING.md`, `SECURITY.md`, and live UI screenshots in bilingual READMEs.
- **Tests**: Add transport tests covering `localhost` same-origin and `gzip` encoding.

## v4.0.0 (2026-12-14)
- Initial MIT open-source release of Taixu Guanxiang v4 with pure-Python BaZi engine, declarative YAML rule engine, true solar time, solo & compatibility reports, Docker support, and 53 automated `pytest` tests.
