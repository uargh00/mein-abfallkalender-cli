# mein-abfallkalender-cli

A lightweight Dockerized CLI tool to query upcoming waste collection dates from municipalities using `mein-abfallkalender.online`.

## Features

- Works with any `https://<municipality>.mein-abfallkalender.online/` instance
- Search streets and resolve street IDs directly from the CLI
- Query by `STREET_ID` or `STREET_NAME`
- Filter by next `N` days (default: 7) or any period supported by the website (`next_10`, `next_20`, `days_7`, `days_14`, `all.YYYY`, `MM.YYYY`)

## Quick Start (Docker)

Build the image:

```bash
docker compose build
```

Search for a street ID:

```bash
CALENDAR_URL=https://hochheim.mein-abfallkalender.online/ \
docker compose run --rm abfallkalender --search "Adam"
```

Query upcoming dates by street ID (or configure `.env` based on `.env.example`):

```bash
CALENDAR_URL=https://hochheim.mein-abfallkalender.online/ \
STREET_ID=29766 \
docker compose run --rm abfallkalender
```

Query by street name directly:

```bash
CALENDAR_URL=https://eschwege.mein-abfallkalender.online/ \
STREET_NAME="Bahnhofstraße" \
docker compose run --rm abfallkalender
```

Use a specific website period filter (`next_10`, `next_20`, `days_7`, `days_14`, `all.2026`, `01.2026`..`12.2026`):

```bash
CALENDAR_URL=https://hochheim.mein-abfallkalender.online/ \
STREET_ID=29766 \
FILTER_PERIOD=days_14 \
docker compose run --rm abfallkalender
```

Show all fetched upcoming dates in addition to the 7-day window:

```bash
CALENDAR_URL=https://hochheim.mein-abfallkalender.online/ \
STREET_ID=29766 \
docker compose run --rm abfallkalender --all
```

## Local Usage (without Docker)

Requires Python 3.10+:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python -m app.main --calendar-url https://hochheim.mein-abfallkalender.online/ --street-id 29766
```

You can also search streets or use a period filter directly:

```bash
python -m app.main --calendar-url https://hochheim.mein-abfallkalender.online/ --search "Adam"
python -m app.main --calendar-url https://hochheim.mein-abfallkalender.online/ --street-id 29766 --period days_14
```

## Configuration

Copy `.env.example` to `.env` and adjust to your municipality and street:

| Variable        | Description                                                                 |
| --------------- | --------------------------------------------------------------------------- |
| `CALENDAR_URL`  | Base URL of your municipality (e.g. `https://hochheim.mein-abfallkalender.online/`) |
| `STREET_ID`     | Numeric street ID (optional if `STREET_NAME` is set)                        |
| `STREET_NAME`   | Street name substring (optional if `STREET_ID` is set)                      |
| `FILTER_PERIOD` | Optional website period filter (`next_10`, `next_20`, `days_7`, `days_14`, `all.YYYY`, `MM.YYYY`) |
| `DAYS`          | Day window when `FILTER_PERIOD` is not set (default: `7`)                   |

## Disclaimer

This is an **unofficial, independent open-source project** and is not affiliated with, endorsed by, or connected to `mein-abfallkalender.de`, `mein-abfallkalender.online`, or any municipality.

Please use this tool responsibly: query only on demand or at low intervals (e.g., once per day), avoid automated bulk scraping, and respect the operator's terms of service and `robots.txt`. Because this tool parses public HTML pages, upstream website changes may break it at any time.

