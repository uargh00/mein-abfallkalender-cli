# mein-abfallkalender-cli

A lightweight Dockerized CLI tool to query upcoming waste collection dates from municipalities using `mein-abfallkalender.online`.

![CLI Demo](docs/demo.gif)

## Features

- Works with any `https://<city>.mein-abfallkalender.online/` instance via `--city` / `CITY` (plus `--calendar-url` override for custom domains)
- Search streets and resolve street IDs directly from the CLI
- Query by `STREET_ID` or `STREET_NAME`
- Filter by next `N` days (default: 7) or any period supported by the website (`next_10`, `next_20`, `days_7`, `days_14`, `all.YYYY`, `MM.YYYY`)
- Machine-readable JSON output via `--json` (or `OUTPUT_FORMAT=json`)

## Quick Start (Docker)

Run directly using the pre-built multi-arch image from GitHub Container Registry (`amd64`, `arm64`, `arm/v7`):

```bash
docker run --rm -it -e CITY=hochheim -e STREET_ID=29766 ghcr.io/uargh00/mein-abfallkalender-cli:latest
```

Or build locally with Docker Compose:

```bash
docker compose build
```

Search for a street ID:

```bash
CITY=hochheim docker compose run --rm abfallkalender --search "Adam"
```

Query upcoming dates by street ID (or configure `.env` based on `.env.example`):

```bash
CITY=hochheim STREET_ID=29766 docker compose run --rm abfallkalender
```

Query by street name directly:

```bash
CITY=eschwege STREET_NAME="Bahnhofstraße" docker compose run --rm abfallkalender
```

Use a specific website period filter (`next_10`, `next_20`, `days_7`, `days_14`, `all.2026`, `01.2026`..`12.2026`):

```bash
CITY=hochheim STREET_ID=29766 FILTER_PERIOD=days_14 docker compose run --rm abfallkalender
```

Show all fetched upcoming dates in addition to the 7-day window:

```bash
CITY=hochheim STREET_ID=29766 docker compose run --rm abfallkalender --all
```

Output machine-readable JSON (works for both schedule queries and `--search`):

```bash
CITY=hochheim STREET_ID=29766 docker compose run --rm abfallkalender --json
```

## Example Outputs

### 1. Search for a street ID and list the next 7 days (Hochheim)

```text
$ CITY=hochheim docker compose run --rm abfallkalender --search "Adam"
Gefundene Straßen für 'Adam':
  ID 29766  -> Adam-Treber-Weg, Hochheim

$ CITY=hochheim STREET_ID=29766 docker compose run --rm abfallkalender
===================================================
Abfallkalender Hochheim – Adam-Treber-Weg, Hochheim
Stand: 05.12.2026
===================================================

Termine der nächsten 7 Tage
---------------------------
  Samstag    05.12.2026  |  Sonderabfall           (HEUTE!)
  Dienstag   08.12.2026  |  Sperrmüll (auf Abruf)  (in 3 Tagen)
  Mittwoch   09.12.2026  |  Gelber Sack            (in 4 Tagen)
  Freitag    11.12.2026  |  Hausmüll               (in 6 Tagen)
```

### 2. Query directly by street name (Eschwege)

```text
$ CITY=eschwege STREET_NAME="Bahnhofstraße" docker compose run --rm abfallkalender
=================================================
Abfallkalender Eschwege – Bahnhofstraße, Eschwege
Stand: 05.12.2026
=================================================

Termine der nächsten 7 Tage
---------------------------
  Dienstag   08.12.2026  |  Gelbe Tonne            (in 3 Tagen)
  Dienstag   08.12.2026  |  Restmüll               (in 3 Tagen)
```

## Local Usage (without Docker)

Requires Python 3.10+:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python -m app.main --city hochheim --street-id 29766
```

You can also search streets or use a period filter directly:

```bash
python -m app.main --city hochheim --search "Adam"
python -m app.main --city hochheim --street-id 29766 --period days_14
```

## Configuration

Copy `.env.example` to `.env` and adjust to your municipality and street:

| Variable        | Description                                                                                      |
| --------------- | ------------------------------------------------------------------------------------------------ |
| `CITY`          | Municipality subdomain on `mein-abfallkalender.online` (e.g. `hochheim`, `eschwege`)             |
| `CALENDAR_URL`  | Optional full base URL override if your municipality uses a custom domain                        |
| `STREET_ID`     | Numeric street ID (optional if `STREET_NAME` is set)                                             |
| `STREET_NAME`   | Street name substring (optional if `STREET_ID` is set)                                           |
| `FILTER_PERIOD` | Optional website period filter (`next_10`, `next_20`, `days_7`, `days_14`, `all.YYYY`, `MM.YYYY`) |
| `DAYS`          | Day window when `FILTER_PERIOD` is not set (default: `7`)                                        |
| `OUTPUT_FORMAT` | Set to `json` for machine-readable JSON output (same as `--json`)                                |

## Disclaimer

This is an **unofficial, independent open-source project** and is not affiliated with, endorsed by, or connected to `mein-abfallkalender.de`, `mein-abfallkalender.online`, or any municipality.

Please use this tool responsibly: query only on demand or at low intervals (e.g., once per day), avoid automated bulk scraping, and respect the operator's terms of service and `robots.txt`. Because this tool parses public HTML pages, upstream website changes may break it at any time.

## License

MIT – see [LICENSE](LICENSE).
