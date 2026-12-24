"""Holt stündliche DWD-Daten für Erding über Bright Sky und schreibt data.json."""
import json
import urllib.request
from datetime import datetime, timedelta, timezone

LAT, LON = 48.3066, 11.9066  # Erding
DAYS = 7

now = datetime.now(timezone.utc)
url = (
    "https://api.brightsky.dev/weather"
    f"?lat={LAT}&lon={LON}&tz=Europe/Berlin"
    f"&date={(now - timedelta(days=DAYS)).date()}&last_date={now.date()}"
)
with urllib.request.urlopen(url, timeout=30) as r:
    raw = json.load(r)

# Nur Messwerte bis jetzt, keine Prognose
rows = [
    w for w in raw["weather"]
    if datetime.fromisoformat(w["timestamp"]) <= now
]
keys = ["timestamp", "temperature", "precipitation", "wind_speed",
        "pressure_msl", "relative_humidity", "sunshine"]
data = {
    "updated": now.isoformat(timespec="seconds"),
    "stations": sorted({s["station_name"] for s in raw["sources"]}),
    "hours": [{k: w.get(k) for k in keys} for w in rows],
}
with open("data.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False)
print(f"{len(rows)} Stunden gespeichert")
