import json
import csv
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

SOURCES = [
    {
        "type": "P+R",
        "url": "https://kaart.groningenbereikbaar.nl/api/layers/4.json"
    },
    {
        "type": "Garage",
        "url": "https://kaart.groningenbereikbaar.nl/api/layers/3.json"
    }
]

BESTAND = "historie.csv"

try:
    open(BESTAND, "r", encoding="utf-8")
except FileNotFoundError:
    with open(BESTAND, "w", newline="", encoding="utf-8") as f:
        schrijver = csv.writer(f)

        schrijver.writerow([
            "timestamp",
            "type",
            "naam",
            "vrije_plekken",
            "capaciteit"
        ])

tijdstip = datetime.now(
    ZoneInfo("Europe/Amsterdam")
).strftime("%Y-%m-%d %H:%M:%S")

with open(BESTAND, "a", newline="", encoding="utf-8") as f:

    schrijver = csv.writer(f)

    for source in SOURCES:

        data = json.loads(
            urllib.request.urlopen(
                source["url"]
            ).read()
        )

        for feature in data["features"]:

            naam = feature["properties"]["title"]

            vrij = ""
            capaciteit = ""

            for meta in feature["properties"]["meta"]:

                if meta["key"] == "vacant-spaces":
                    vrij = meta["value"]

                if meta["key"] == "parking-capacity":
                    capaciteit = meta["value"]

            if vrij == "":
                continue

            schrijver.writerow([
                tijdstip,
                source["type"],
                naam,
                vrij,
                capaciteit
            ])
