# Security Policy

## Supported Versions

Security fixes are applied to the latest release on the `main` branch (`v4.x`).

## Security Model & Deployment Notes

- By default, `run.py` binds strictly to `127.0.0.1` (loopback only).
- Public deployments must sit behind an HTTPS reverse proxy with `BAZI_PUBLIC_ORIGIN` and `BAZI_TRUSTED_PROXY` configured (see [DEPLOY.md](DEPLOY.md)).
- The HTTP server enforces strict same-origin checks, bounded concurrency (`12` slots), per-IP rate limiting, an `8 KB` JSON body limit, duplicate JSON key rejection, and strict CSP/security headers.
- Personal names/pseudonyms stay strictly in the user's browser; the backend `/api/hepan` endpoint intentionally rejects non-default names to minimize PII in transit.

## Reporting a Vulnerability

If you discover a security vulnerability, please open a **private security advisory** on GitHub (`Security` -> `Advisories` -> `Report a vulnerability`) rather than filing a public issue.
