import time
from datetime import datetime

import requests

from config import PersonConfig

API_TIMEOUT = 5
CACHE_TTL = 900  # 15 minutes

_cache: dict[str, tuple[float, str]] = {}


def _cached_fetch(key: str, fetch_fn) -> str | None:
    if key in _cache and (time.time() - _cache[key][0]) < CACHE_TTL:
        return _cache[key][1]
    result = fetch_fn()
    if result:
        _cache[key] = (time.time(), result)
    return result


# --- Weather via Open-Meteo (free, reliable, no API key) ---

# WMO weather codes to plain English
_WMO_DESCRIPTIONS = {
    0: "clear skies", 1: "mostly clear", 2: "partly cloudy", 3: "overcast",
    45: "foggy", 48: "foggy", 51: "light drizzle", 53: "drizzle", 55: "heavy drizzle",
    61: "light rain", 63: "rain", 65: "heavy rain", 66: "freezing rain", 67: "freezing rain",
    71: "light snow", 73: "snow", 75: "heavy snow", 77: "snow flurries",
    80: "light showers", 81: "showers", 82: "heavy showers",
    85: "light snow showers", 86: "heavy snow showers",
    95: "thunderstorms", 96: "thunderstorms with hail", 99: "thunderstorms with heavy hail",
}


def fetch_weather(location: str) -> str | None:
    """Fetch weather. Location format: 'lat,lon' e.g. '37.77,-122.42' for San Francisco."""
    def _fetch():
        try:
            lat, lon = location.split(",")
            resp = requests.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": lat.strip(),
                    "longitude": lon.strip(),
                    "current": "temperature_2m,weather_code",
                    "daily": "temperature_2m_max,weather_code",
                    "temperature_unit": "fahrenheit",
                    "timezone": "auto",
                    "forecast_days": 2,
                },
                timeout=API_TIMEOUT,
            )
            resp.raise_for_status()
            data = resp.json()

            current = data["current"]
            temp = round(current["temperature_2m"])
            code = current["weather_code"]
            desc = _WMO_DESCRIPTIONS.get(code, "mixed conditions")
            result = f"It's {temp} degrees and {desc} right now"

            # Tomorrow's forecast
            daily = data.get("daily", {})
            max_temps = daily.get("temperature_2m_max", [])
            daily_codes = daily.get("weather_code", [])
            if len(max_temps) >= 2 and len(daily_codes) >= 2:
                tom_high = round(max_temps[1])
                tom_desc = _WMO_DESCRIPTIONS.get(daily_codes[1], "mixed conditions")
                result += f", and tomorrow should be {tom_desc} with a high of {tom_high}"

            return result + "."
        except Exception as e:
            print(f"[info_fetcher] Weather API error: {e}")
            return None

    return _cached_fetch(f"weather:{location}", _fetch)


# --- Calendar (ICS parsing) ---

def _parse_ics_events(ics_text: str) -> list[dict]:
    """Parse ICS text and return today's events sorted by start time."""
    today = datetime.now().date()
    events = []
    current_event = {}
    in_event = False

    for line in ics_text.splitlines():
        if line.startswith((" ", "\t")) and current_event:
            continue
        line = line.strip()

        if line == "BEGIN:VEVENT":
            in_event = True
            current_event = {}
        elif line == "END:VEVENT":
            in_event = False
            if current_event.get("summary") and current_event.get("start_date") == today:
                events.append(current_event)
            current_event = {}
        elif in_event:
            if line.startswith("SUMMARY:"):
                current_event["summary"] = line[8:]
            elif "DTSTART" in line:
                dt = _parse_ics_datetime(line)
                if dt:
                    current_event["start_date"] = dt.date()
                    current_event["start_time"] = dt.strftime("%-I:%M %p").lower()

    events.sort(key=lambda e: e.get("start_time", ""))
    return events


def _parse_ics_datetime(line: str) -> datetime | None:
    value = line.split(":")[-1].strip()
    for fmt in ("%Y%m%dT%H%M%SZ", "%Y%m%dT%H%M%S", "%Y%m%d"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    return None


def fetch_calendar(calendar_url: str) -> str | None:
    if not calendar_url:
        return None

    def _fetch():
        try:
            resp = requests.get(
                calendar_url,
                timeout=API_TIMEOUT,
                headers={"User-Agent": "welcome-camera"},
            )
            resp.raise_for_status()
            events = _parse_ics_events(resp.text)

            if not events:
                return None  # Don't mention calendar if nothing's on it

            if len(events) == 1:
                e = events[0]
                time_str = f" at {e['start_time']}" if "start_time" in e else ""
                return f"{e['summary']}{time_str}"

            summaries = []
            for e in events[:3]:
                time_str = f" at {e['start_time']}" if "start_time" in e else ""
                summaries.append(f"{e['summary']}{time_str}")
            count = len(events)
            joined = ", and ".join(summaries)
            return f"{count} things on your calendar: {joined}"
        except Exception as e:
            print(f"[info_fetcher] Calendar error: {e}")
            return None

    return _cached_fetch(f"calendar:{calendar_url[:50]}", _fetch)


# --- Fetch all for a person ---

def fetch_all(person: PersonConfig) -> dict[str, str | None]:
    return {
        "weather": fetch_weather(person.weather_location),
        "calendar": fetch_calendar(person.calendar_url),
    }


if __name__ == "__main__":
    print("Testing weather...")
    print(f"  {fetch_weather('37.77,-122.42')}")  # San Francisco
    print("Done.")
