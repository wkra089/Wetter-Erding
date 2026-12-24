"""Holt stündliche DWD-Daten (30 Tage Rückblick + 7 Tage Vorhersage) für Erding über Bright Sky."""
import json
import urllib.request
from datetime import datetime, timedelta, timezone

LAT, LON = 48.3066, 11.9066  # Erding
PAST_DAYS, FUTURE_DAYS = 30, 7
STEP = 7  # Bright Sky erlaubt max. 10 Tage pro Abfrage

now = datetime.now(timezone.utc)
start = (now - timedelta(days=PAST_DAYS)).date()
end = (now + timedelta(days=FUTURE_DAYS + 1)).date()

rows, stations = {}, set()
day = start
while day < end:
    last = min(day + timedelta(days=STEP + 1), end)
    url = (
        "https://api.brightsky.dev/weather"
        f"?lat={LAT}&lon={LON}&tz=Europe/Berlin&date={day}&last_date={last}"
    )
    with urllib.request.urlopen(url, timeout=60) as r:
        raw = json.load(r)
    for w in raw["weather"]:
        rows[w["timestamp"]] = w  # Duplikate an den Fenstergrenzen entfallen
    stations |= {s.get("station_name") for s in raw["sources"]}
    day += timedelta(days=STEP)

keys = ["timestamp", "temperature", "precipitation", "wind_speed",
        "pressure_msl", "relative_humidity", "sunshine"]
hours = [{k: w.get(k) for k in keys} for _, w in sorted(rows.items())]
data = {
    "updated": now.isoformat(timespec="seconds"),
    "stations": sorted(s for s in stations if s),
    "hours": hours,
}
with open("data.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False)
print(f"{len(hours)} Stunden gespeichert")
