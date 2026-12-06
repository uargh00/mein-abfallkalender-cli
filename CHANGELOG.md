# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-06

### Added

- CLI tool (`app/main.py`, `app/scraper.py`) to query waste collection schedules from any `mein-abfallkalender.online` municipality via `--city` / `CITY` or `--calendar-url` / `CALENDAR_URL`.
- Street search (`--search`), street lookup by `STREET_ID` or `STREET_NAME`, and website period filtering (`--period` / `FILTER_PERIOD`).
- Machine-readable JSON output (`--json` / `OUTPUT_FORMAT=json`) for both schedules and street search, with errors routed to `stderr`.
- Subtle ANSI terminal colors respecting `NO_COLOR`, `--no-color`, `FORCE_COLOR`, and TTY detection.
- Accurate timezone handling via Python `zoneinfo` and `tzdata` (defaulting to `Europe/Berlin`, configurable via `TZ`).
- Hardened multi-stage `Dockerfile` (digest-pinned `python:3.15-slim`, non-root `USER 10001:10001`, read-only `/app` and `/opt/venv`, `pip` removed from runtime, hash-locked `requirements.txt` with `--require-hashes`).
- Hardened `docker-compose.yml` (`read_only`, `cap_drop: [ALL]`, `no-new-privileges`, `pids_limit`, `mem_limit`) and strict allowlist `.dockerignore`.
- CI/CD pipeline (`.github/workflows/ci.yml`) with SHA-pinned GitHub Actions, Ruff lint/format/pydocstyle, Bandit, `pip-audit`, Hadolint, Trivy CVE scan gate with SARIF upload, multi-arch GHCR publishing (`linux/amd64`, `linux/arm64`, `linux/arm/v7`), SPDX SBOM, SLSA provenance, GitHub build attestations, and weekly scheduled security rebuilds.
- Grouped weekly Dependabot updates (`.github/dependabot.yml`) for `pip`, `docker`, and `github-actions`.
- README documentation with animated terminal demo GIF (`docs/demo.gif`), disclaimer, and MIT license (`LICENSE`).

[Unreleased]: https://github.com/uargh00/mein-abfallkalender-cli/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/uargh00/mein-abfallkalender-cli/releases/tag/v0.1.0
