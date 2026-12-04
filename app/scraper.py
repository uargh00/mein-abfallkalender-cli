"""HTTP client and HTML parser for mein-abfallkalender.online instances."""

import re
from dataclasses import dataclass
from datetime import date, datetime

import requests
from bs4 import BeautifulSoup

USER_AGENT = "mein-abfallkalender-cli/0.1"
DOMAIN_SUFFIX = "mein-abfallkalender.online"
_CITY_RE = re.compile(r"^[a-z0-9-]+$")


@dataclass
class WasteEvent:
    """Single waste collection event parsed from the schedule table."""

    collection_date: date
    weekday: str
    waste_type: str
    waste_code: str


def _session() -> requests.Session:
    """Create a configured HTTP session with a custom User-Agent."""
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT})
    return session


def build_calendar_url(city: str = "", calendar_url: str = "") -> str:
    """Resolve the municipality base URL from `calendar_url` or `city`.

    Args:
        city: Municipality subdomain slug (e.g. ``hochheim``).
        calendar_url: Optional full URL override for custom domains.

    Returns:
        Normalized base URL with trailing slash.

    Raises:
        ValueError: If neither value is set or `city` is not a valid subdomain.
    """
    explicit = (calendar_url or "").strip()
    if explicit:
        return _normalize_url(explicit)

    slug = (city or "").strip().lower()
    if not slug:
        raise ValueError("CITY oder CALENDAR_URL muss gesetzt sein.")
    if not _CITY_RE.match(slug):
        raise ValueError(
            f"Ungültiger Stadt-Slug '{city}': erlaubt sind nur a-z, 0-9 und '-'."
        )
    return f"https://{slug}.{DOMAIN_SUFFIX}/"


def _normalize_url(base_url: str) -> str:
    """Validate and ensure a trailing slash on the municipality base URL."""
    url = (base_url or "").strip()
    if not url:
        raise ValueError("CALENDAR_URL darf nicht leer sein.")
    if not url.endswith("/"):
        url += "/"
    return url


def fetch_streets(base_url: str) -> list[tuple[str, str]]:
    """Fetch all available `(street_id, street_name)` pairs for a municipality."""
    url = _normalize_url(base_url)
    with _session() as session:
        resp = session.get(url, timeout=15)
        resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    select = soup.find("select", id="street_id")
    if not select:
        raise RuntimeError("Straßenliste konnte auf der Seite nicht gefunden werden.")

    streets: list[tuple[str, str]] = []
    for option in select.find_all("option"):
        street_id = (option.get("value") or "").strip()
        name = option.get_text(strip=True)
        if street_id and name:
            streets.append((street_id, name))
    return streets


def find_streets(query: str, base_url: str) -> list[tuple[str, str]]:
    """Perform a case-insensitive substring search across all streets."""
    q = query.strip().lower()
    return [(sid, name) for sid, name in fetch_streets(base_url) if q in name.lower()]


def fetch_events(
    street_id: str,
    base_url: str,
    filter_period: str = "next_10",
) -> tuple[str | None, list[WasteEvent]]:
    """Fetch upcoming waste collection events for a given `street_id`."""
    url = _normalize_url(base_url)
    with _session() as session:
        resp = session.post(
            url,
            data={"street_id": street_id, "filter_period": filter_period},
            timeout=15,
        )
        resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")

    street_label: str | None = None
    month_header = soup.select_one("tr.month h3")
    if month_header:
        match = re.search(r'"(.+)"', month_header.get_text(strip=True))
        if match:
            street_label = match.group(1)

    events: list[WasteEvent] = []
    for row in soup.select("table#dates_table tr.dates"):
        cells = row.find_all("td")
        if len(cells) < 4:
            continue

        code_div = cells[0].find("div")
        waste_code = ""
        if code_div and code_div.get("class"):
            waste_code = " ".join(code_div.get("class"))

        waste_type = cells[1].get_text(strip=True)
        weekday = cells[2].get_text(strip=True)
        date_str = cells[3].get_text(strip=True)

        try:
            collection_date = datetime.strptime(date_str, "%d.%m.%Y").date()
        except ValueError:
            continue

        events.append(
            WasteEvent(
                collection_date=collection_date,
                weekday=weekday,
                waste_type=waste_type,
                waste_code=waste_code,
            )
        )

    events.sort(key=lambda e: (e.collection_date, e.waste_type))
    return street_label, events
