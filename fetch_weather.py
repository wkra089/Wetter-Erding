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
        "pressure_msl", "relative_humidity", "sunshine",
        "cloud_cover", "condition", "icon", "visibility", "wind_gust_speed"]
hours = [{k: w.get(k) for k in keys} for _, w in sorted(rows.items())]
# Aktuelle Messung (aus SYNOP-Meldungen der letzten ~1,5 Stunden)
current = None
try:
    url = f"https://api.brightsky.dev/current_weather?lat={LAT}&lon={LON}&tz=Europe/Berlin"
    with urllib.request.urlopen(url, timeout=60) as r:
        cw = json.load(r)
    w = cw["weather"]
    current = {
        "timestamp": w.get("timestamp"),
        "temperature": w.get("temperature"),
        "relative_humidity": w.get("relative_humidity"),
        "pressure_msl": w.get("pressure_msl"),
        "wind_speed": w.get("wind_speed_60") or w.get("wind_speed_30") or w.get("wind_speed_10"),
        "precipitation": w.get("precipitation_60"),
        "sunshine": w.get("sunshine_60"),
        "cloud_cover": w.get("cloud_cover"),
        "condition": w.get("condition"),
        "icon": w.get("icon"),
        "visibility": w.get("visibility"),
        "wind_gust_speed": w.get("wind_gust_speed_60") or w.get("wind_gust_speed_30") or w.get("wind_gust_speed_10"),
    }
    stations |= {x.get("station_name") for x in cw.get("sources", [])}
except Exception as e:
    print("Aktuelle Messung nicht verfügbar:", e)

data = {
    "current": current,
    "updated": now.isoformat(timespec="seconds"),
    "stations": sorted(s for s in stations if s),
    "hours": hours,
}
with open("data.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False)
print(f"{len(hours)} Stunden gespeichert")
