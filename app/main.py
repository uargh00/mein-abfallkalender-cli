"""CLI entry point for querying waste collection schedules."""

import argparse
import os
import sys
from datetime import date, timedelta
from urllib.parse import urlparse

from app.scraper import WasteEvent, build_calendar_url, fetch_events, find_streets


def format_countdown(event_date: date, today: date) -> str:
    """Format the relative day delta between `today` and `event_date`."""
    delta = (event_date - today).days
    if delta < 0:
        return f"vor {-delta} Tag(en)"
    if delta == 0:
        return "HEUTE!"
    if delta == 1:
        return "MORGEN!"
    return f"in {delta} Tagen"


def print_events(title: str, events: list[WasteEvent], today: date) -> None:
    """Print a formatted table of waste collection events to stdout."""
    print(f"\n{title}")
    print("-" * len(title))
    if not events:
        print("  Keine Termine in diesem Zeitraum.")
        return

    for ev in events:
        date_fmt = ev.collection_date.strftime("%d.%m.%Y")
        countdown = format_countdown(ev.collection_date, today)
        print(f"  {ev.weekday:<10} {date_fmt}  |  {ev.waste_type:<22} ({countdown})")


def parse_args() -> argparse.Namespace:
    """Parse CLI arguments with environment variable fallbacks."""
    parser = argparse.ArgumentParser(
        description="Müllabfuhr-Termine für mein-abfallkalender.online"
    )
    parser.add_argument(
        "--city",
        default=os.getenv("CITY", ""),
        help=(
            "Stadt-/Kommunen-Subdomain auf mein-abfallkalender.online, "
            "z. B. hochheim oder eschwege (Env: CITY)"
        ),
    )
    parser.add_argument(
        "--calendar-url",
        default=os.getenv("CALENDAR_URL", ""),
        help=(
            "Optionaler URL-Override für eigene Domains, "
            "z. B. https://<kommune>.mein-abfallkalender.online/ (Env: CALENDAR_URL)"
        ),
    )
    parser.add_argument(
        "--street-id",
        default=os.getenv("STREET_ID", ""),
        help="Straßen-ID aus mein-abfallkalender.online (Env: STREET_ID)",
    )
    parser.add_argument(
        "--street",
        default=os.getenv("STREET_NAME", ""),
        help="Straßenname (Teilstring reicht, Env: STREET_NAME)",
    )
    parser.add_argument(
        "--search",
        default="",
        help="Nach Straßen suchen und passende IDs anzeigen",
    )
    parser.add_argument(
        "--period",
        default=os.getenv("FILTER_PERIOD", ""),
        help=(
            "Zeitraum-Filter der Website, z. B. next_10, next_20, days_7, "
            "days_14, all.2026, 01.2026..12.2026 (Env: FILTER_PERIOD)"
        ),
    )
    parser.add_argument(
        "--days",
        type=int,
        default=int(os.getenv("DAYS", "7")),
        help=(
            "Zeitraum in Tagen für die Wochenansicht, "
            "wenn kein --period gesetzt ist (Standard: 7)"
        ),
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Alle geladenen nächsten Termine anzeigen",
    )
    return parser.parse_args()


def main() -> int:
    """Run the CLI and return a process exit code."""
    args = parse_args()
    try:
        calendar_url = build_calendar_url(
            city=args.city, calendar_url=args.calendar_url
        )
    except ValueError as exc:
        print(
            f"{exc} Beispiel: --city hochheim oder "
            "--calendar-url https://<kommune>.mein-abfallkalender.online/"
        )
        return 1

    if args.search:
        matches = find_streets(args.search, base_url=calendar_url)
        if not matches:
            print(f"Keine Straße gefunden für: '{args.search}'")
            return 1
        print(f"Gefundene Straßen für '{args.search}':")
        for sid, name in matches:
            print(f"  ID {sid:<6} -> {name}")
        return 0

    street_id = args.street_id.strip()
    street_name = args.street.strip()

    if not street_id:
        if not street_name:
            print(
                "Bitte STREET_ID oder STREET_NAME setzen "
                "(oder --search 'Straßenname' nutzen)."
            )
            return 1
        matches = find_streets(street_name, base_url=calendar_url)
        if not matches:
            print(f"Keine Straße gefunden für: '{street_name}'")
            return 1
        if len(matches) > 1:
            print(
                f"Mehrere Straßen gefunden für '{street_name}'. "
                "Bitte genauer angeben oder STREET_ID nutzen:"
            )
            for sid, name in matches[:20]:
                print(f"  ID {sid:<6} -> {name}")
            if len(matches) > 20:
                print(f"  ... und {len(matches) - 20} weitere")
            return 1
        street_id = matches[0][0]

    period = args.period.strip()
    fetch_period = period or "next_10"

    street_label, events = fetch_events(
        street_id, filter_period=fetch_period, base_url=calendar_url
    )
    today = date.today()
    end_date = today + timedelta(days=args.days)

    host = urlparse(calendar_url).hostname or calendar_url
    city = host.split(".")[0].capitalize()
    header = f"Abfallkalender {city} – {street_label or f'Street ID {street_id}'}"
    print("=" * len(header))
    print(header)
    print(f"Stand: {today.strftime('%d.%m.%Y')}")
    print("=" * len(header))

    if period:
        print_events(f"Termine (Zeitraum: {period})", events, today)
    else:
        week_events = [e for e in events if today <= e.collection_date <= end_date]
        print_events(f"Termine der nächsten {args.days} Tage", week_events, today)

        if args.all or not week_events:
            upcoming = [e for e in events if e.collection_date >= today]
            print_events("Alle nächsten Termine", upcoming, today)

    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
