import json
import csv
import urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

URL = "https://kaart.groningenbereikbaar.nl/api/layers/4.json"

data = json.loads(
    urllib.request.urlopen(URL).read()
)

bestand = "historie.csv"

try:
    open(bestand, "r", encoding="utf-8")
except FileNotFoundError:
    with open(bestand, "w", newline="", encoding="utf-8") as f:
        schrijver = csv.writer(f)
        schrijver.writerow([
            "timestamp",
            "naam",
            "vrije_plekken",
            "capaciteit"
        ])

tijdstip = datetime.now(
    ZoneInfo("Europe/Amsterdam")
).strftime("%Y-%m-%d %H:%M:%S")


with open(bestand, "a", newline="", encoding="utf-8") as f:

    schrijver = csv.writer(f)

    for feature in data["features"]:

        naam = feature["properties"]["title"]

        vrij = ""
        capaciteit = ""

        for meta in feature["properties"]["meta"]:

            if meta["key"] == "vacant-spaces":
                vrij = meta["value"]

            if meta["key"] == "parking-capacity":
                capaciteit = meta["value"]

        schrijver.writerow([
            tijdstip,
            naam,
            vrij,
            capaciteit
        ])
