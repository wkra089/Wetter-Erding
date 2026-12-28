"""Tagesmitteltemperaturen seit 1. Januar (Erding, Bright Sky) für die Grünlandtemperatursumme.

Bereits bekannte Tage bleiben in gts.json gespeichert, pro Lauf wird nur Fehlendes nachgeladen.
"""
import json
import os
import time
import urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

LAT, LON = 48.3066, 11.9066  # Erding
FILE = "gts.json"
STEP = 7            # Bright Sky erlaubt max. 10 Tage pro Abfrage
MIN_HOURS = 12      # Mindestzahl Stundenwerte für ein Tagesmittel

today = datetime.now(ZoneInfo("Europe/Berlin")).date()
year = today.year
data = {"year": year, "days": {}}
if os.path.exists(FILE):
    try:
        with open(FILE, encoding="utf-8") as f:
            old = json.load(f)
        if old.get("year") == year:
            data = old
    except Exception as e:
        print("gts.json nicht lesbar, beginne neu:", e)
days = data["days"]

start, end = today.replace(month=1, day=1), today - timedelta(days=1)
missing = []
d = start
while d <= end:
    if d.isoformat() not in days:
        missing.append(d)
    d += timedelta(days=1)

while missing:
    s = missing[0]
    e = min(s + timedelta(days=STEP), end)
    url = (
        "https://api.brightsky.dev/weather"
        f"?lat={LAT}&lon={LON}&tz=Europe/Berlin&date={s}&last_date={e + timedelta(days=1)}"
    )
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            raw = json.load(r)
    except Exception as ex:
        print("Abruf fehlgeschlagen, später weiter:", ex)
        break
    by = {}
    for w in raw["weather"]:
        day = w["timestamp"][:10]
        if s.isoformat() <= day <= e.isoformat() and w.get("temperature") is not None:
            by.setdefault(day, []).append(w["temperature"])
    for day in sorted(by):
        if len(by[day]) >= MIN_HOURS:
            days[day] = round(sum(by[day]) / len(by[day]), 2)
        elif day != end.isoformat():
            days[day] = None  # dauerhaft lückenhaft, nicht ständig neu abfragen
    missing = [m for m in missing if m > e]
    time.sleep(0.3)

data["days"] = dict(sorted(days.items()))
data["updated"] = datetime.now(ZoneInfo("Europe/Berlin")).isoformat(timespec="seconds")
with open(FILE, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False)
print(f"{sum(1 for v in days.values() if v is not None)} Tagesmittel gespeichert")
