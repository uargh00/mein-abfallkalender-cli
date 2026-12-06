"""CLI entry point for querying waste collection schedules."""

import argparse
import json
import os
import sys
from datetime import date, datetime, timedelta
from urllib.parse import urlparse
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.scraper import WasteEvent, build_calendar_url, fetch_events, find_streets

ANSI_RESET = "\033[0m"
ANSI_BOLD = "\033[1m"
ANSI_DIM = "\033[2m"
ANSI_RED = "\033[31m"
ANSI_GREEN = "\033[32m"
ANSI_YELLOW = "\033[33m"
ANSI_CYAN = "\033[36m"

DEFAULT_TIMEZONE = "Europe/Berlin"


class Style:
    """Minimal ANSI color helper that respects TTY and NO_COLOR."""

    def __init__(self, enabled: bool) -> None:
        """Initialize styling with color output enabled or disabled."""
        self.enabled = enabled

    def wrap(self, text: str, *codes: str) -> str:
        """Wrap `text` with ANSI escape codes if styling is enabled."""
        if not self.enabled or not codes:
            return text
        return f"{''.join(codes)}{text}{ANSI_RESET}"


def should_use_color(no_color_flag: bool) -> bool:
    """Determine whether ANSI color output should be enabled."""
    if no_color_flag or os.getenv("NO_COLOR") is not None:
        return False
    if os.getenv("FORCE_COLOR"):
        return True
    return sys.stdout.isatty()


def get_today() -> date:
    """Return today's date in the configured `TZ` timezone (default: Europe/Berlin)."""
    tz_name = os.getenv("TZ", "").strip() or DEFAULT_TIMEZONE
    try:
        tz = ZoneInfo(tz_name)
    except ZoneInfoNotFoundError as exc:
        raise ValueError(f"Unbekannte Zeitzone TZ='{tz_name}'.") from exc
    return datetime.now(tz).date()


def format_countdown(event_date: date, today: date, style: Style) -> str:
    """Format and subtly highlight the day delta between `today` and `event_date`."""
    delta = (event_date - today).days
    if delta < 0:
        return style.wrap(f"(vor {-delta} Tag(en))", ANSI_DIM)
    if delta == 0:
        return style.wrap("(HEUTE!)", ANSI_BOLD, ANSI_RED)
    if delta == 1:
        return style.wrap("(MORGEN!)", ANSI_BOLD, ANSI_YELLOW)
    return style.wrap(f"(in {delta} Tagen)", ANSI_DIM)


def serialize_event(event: WasteEvent, today: date) -> dict[str, str | int]:
    """Convert a `WasteEvent` into a JSON-serializable dictionary."""
    return {
        "date": event.collection_date.isoformat(),
        "weekday": event.weekday,
        "waste_type": event.waste_type,
        "waste_code": event.waste_code,
        "days_until": (event.collection_date - today).days,
    }


def print_events(
    title: str, events: list[WasteEvent], today: date, style: Style
) -> None:
    """Print a formatted table of waste collection events to stdout."""
    print(f"\n{style.wrap(title, ANSI_BOLD)}")
    print(style.wrap("-" * len(title), ANSI_DIM))
    if not events:
        print(style.wrap("  Keine Termine in diesem Zeitraum.", ANSI_DIM))
        return

    for ev in events:
        date_fmt = ev.collection_date.strftime("%d.%m.%Y")
        countdown = format_countdown(ev.collection_date, today, style)
        sep = style.wrap("|", ANSI_DIM)
        print(f"  {ev.weekday:<10} {date_fmt}  {sep}  {ev.waste_type:<22} {countdown}")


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
    parser.add_argument(
        "--json",
        dest="json_output",
        action="store_true",
        default=os.getenv("OUTPUT_FORMAT", "").strip().lower() == "json",
        help="Ausgabe als maschinenlesbares JSON (oder Env: OUTPUT_FORMAT=json)",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Farbige Terminal-Ausgabe deaktivieren (auch via NO_COLOR)",
    )
    return parser.parse_args()


def main() -> int:
    """Run the CLI and return a process exit code."""
    args = parse_args()
    style = Style(enabled=should_use_color(args.no_color))

    try:
        calendar_url = build_calendar_url(
            city=args.city, calendar_url=args.calendar_url
        )
    except ValueError as exc:
        print(
            f"{exc} Beispiel: --city hochheim oder "
            "--calendar-url https://<kommune>.mein-abfallkalender.online/",
            file=sys.stderr,
        )
        return 1

    if args.search:
        matches = find_streets(args.search, base_url=calendar_url)
        if not matches:
            print(f"Keine Straße gefunden für: '{args.search}'", file=sys.stderr)
            return 1
        if args.json_output:
            payload = {
                "calendar_url": calendar_url,
                "query": args.search,
                "streets": [{"street_id": sid, "name": name} for sid, name in matches],
            }
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            return 0
        print(style.wrap(f"Gefundene Straßen für '{args.search}':", ANSI_BOLD))
        for sid, name in matches:
            id_col = style.wrap(f"ID {sid:<6}", ANSI_GREEN)
            arrow = style.wrap("->", ANSI_DIM)
            print(f"  {id_col} {arrow} {name}")
        return 0

    street_id = args.street_id.strip()
    street_name = args.street.strip()

    if not street_id:
        if not street_name:
            print(
                "Bitte STREET_ID oder STREET_NAME setzen "
                "(oder --search 'Straßenname' nutzen).",
                file=sys.stderr,
            )
            return 1
        matches = find_streets(street_name, base_url=calendar_url)
        if not matches:
            print(f"Keine Straße gefunden für: '{street_name}'", file=sys.stderr)
            return 1
        if len(matches) > 1:
            print(
                f"Mehrere Straßen gefunden für '{street_name}'. "
                "Bitte genauer angeben oder STREET_ID nutzen:",
                file=sys.stderr,
            )
            for sid, name in matches[:20]:
                id_col = style.wrap(f"ID {sid:<6}", ANSI_GREEN)
                arrow = style.wrap("->", ANSI_DIM)
                print(f"  {id_col} {arrow} {name}", file=sys.stderr)
            if len(matches) > 20:
                print(f"  ... und {len(matches) - 20} weitere", file=sys.stderr)
            return 1
        street_id = matches[0][0]

    period = args.period.strip()
    fetch_period = period or "next_10"

    try:
        today = get_today()
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    street_label, events = fetch_events(
        street_id, filter_period=fetch_period, base_url=calendar_url
    )
    end_date = today + timedelta(days=args.days)

    host = urlparse(calendar_url).hostname or calendar_url
    city = host.split(".")[0].capitalize()

    if args.json_output:
        if period:
            selected = events
        elif args.all:
            selected = [e for e in events if e.collection_date >= today]
        else:
            selected = [e for e in events if today <= e.collection_date <= end_date]

        payload = {
            "city": city,
            "calendar_url": calendar_url,
            "street_id": street_id,
            "street": street_label,
            "date": today.isoformat(),
            "period": period or ("all" if args.all else f"days_{args.days}"),
            "events": [serialize_event(ev, today) for ev in selected],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    header = f"Abfallkalender {city} – {street_label or f'Street ID {street_id}'}"
    rule = style.wrap("=" * len(header), ANSI_DIM)
    print(rule)
    print(style.wrap(header, ANSI_BOLD, ANSI_CYAN))
    print(style.wrap(f"Stand: {today.strftime('%d.%m.%Y')}", ANSI_DIM))
    print(rule)

    if period:
        print_events(f"Termine (Zeitraum: {period})", events, today, style)
    else:
        week_events = [e for e in events if today <= e.collection_date <= end_date]
        print_events(
            f"Termine der nächsten {args.days} Tage", week_events, today, style
        )

        if args.all or not week_events:
            upcoming = [e for e in events if e.collection_date >= today]
            print_events("Alle nächsten Termine", upcoming, today, style)

    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
