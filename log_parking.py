import json
import csv
import re
import urllib.request

from html.parser import HTMLParser
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path


# ==========================================
# INSTELLINGEN
# ==========================================

BESTAND = Path("historie.csv")
JSON_BESTAND = Path("garages050.json")

TIJDZONE = ZoneInfo("Europe/Amsterdam")

CSV_KOLOMMEN = [
    "timestamp",
    "type",
    "naam",
    "vrije_plekken",
    "capaciteit"
]


# ==========================================
# VASTE CAPACITEITEN
# ==========================================

GARAGE_CAPACITEITEN = {
    "UMCG Zuid": 1500,
    "UMCG Noord": None,
    "Martini Ziekenhuis": 1200,
    "Westerhaven": 724,
    "Forum": 382,
    "Rademarkt": 360,
    "Ossenmarkt": 320,
    "Circus": 300,
    "Oosterpoort": 258,
    "Museum Centrum": 222,
    "Bios": 90,
    "Boterdiep": 940,
    "Damsterdiep": 508,
    "Euroborg": 919,
    "Martiniplaza": 600
}


def bepaal_capaciteit(naam, standaard=None):

    naam_klein = naam.lower()

    for garage, capaciteit in GARAGE_CAPACITEITEN.items():

        if garage.lower() in naam_klein:

            if capaciteit is not None:
                return capaciteit

    return standaard


# ==========================================
# GRONINGEN BEREIKBAAR
# ==========================================

BRONNEN = [
    {
        "type": "P+R",
        "url": "https://kaart.groningenbereikbaar.nl/api/layers/4.json"
    },
    {
        "type": "Garage",
        "url": "https://kaart.groningenbereikbaar.nl/api/layers/3.json"
    }
]


# ==========================================
# EXTRA GARAGES PARKEREN050
# ==========================================

GARAGES_050 = [
    {
        "naam": "Forum",
        "pagina": "parkeergarage-forum"
    },
    {
        "naam": "Damsterdiep",
        "pagina": "parkeergarage-damsterdiep"
    },
    {
        "naam": "Boterdiep",
        "pagina": "parkeergarage-boterdiep"
    },
    {
        "naam": "Circus",
        "pagina": "parkeergarage-circus"

    }
]

BASIS_URL = (
    "https://www.parkeren050.nl/"
    "parkeren-groningen/"
)


# ==========================================
# HTML-PARSER
# ==========================================

class ParkeerParser(HTMLParser):

    def __init__(self):

        super().__init__()

        self.in_element = False
        self.tekst = []
        self.waarden = []

    def handle_starttag(self, tag, attrs):

        if tag != "p":
            return

        attributen = dict(attrs)

        classes = attributen.get(
            "class", ""
        ).split()

        if "available-spaces" in classes:

            self.in_element = True
            self.tekst = []

    def handle_data(self, data):

        if self.in_element:
            self.tekst.append(data)

    def handle_endtag(self, tag):

        if tag == "p" and self.in_element:

            waarde = " ".join(
                self.tekst
            ).strip()

            self.waarden.append(waarde)

            self.in_element = False
            self.tekst = []


# ==========================================
# WEBPAGINA OPHALEN
# ==========================================

def ophalen(url):

    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "WinterWelVaart-ParkeerMonitor/1.0"
            )
        }
    )

    with urllib.request.urlopen(
        request,
        timeout=20
    ) as response:

        return response.read().decode(
            "utf-8"
        )


# ==========================================
# PARKEER050 UITLEZEN
# ==========================================

def lees_garage(url):

    html = ophalen(url)

    parser = ParkeerParser()
    parser.feed(html)

    for tekst in parser.waarden:

        tekst = " ".join(
            tekst.split()
        )

        if tekst.upper() == "VOL":

            return 0, "VOL"

        match = re.search(
            r"(\d[\d.,]*)\s+plaatsen?\s+vrij",
            tekst,
            re.IGNORECASE
        )

        if match:

            getal = match.group(1)

            getal = getal.replace(
                ".", ""
            )

            getal = getal.replace(
                ",", ""
            )

            return (
                int(getal),
                "Beschikbaar"
            )

    return None, "Onbekend"


# ==========================================
# TIJDSTIP
# ==========================================

tijdstip = datetime.now(
    TIJDZONE
).strftime("%Y-%m-%d %H:%M:%S")


# ==========================================
# HISTORIEBESTAND CONTROLEREN
# ==========================================

if not BESTAND.exists():

    with BESTAND.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as f:

        schrijver = csv.writer(f)

        schrijver.writerow(
            CSV_KOLOMMEN
        )

else:

    with BESTAND.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as f:

        lezer = csv.reader(f)
        bestaande_koppen = next(lezer, [])

    if bestaande_koppen != CSV_KOLOMMEN:

        raise ValueError(
            "De kolommen van historie.csv "
            "komen niet overeen met het "
            "verwachte formaat."
        )


# ==========================================
# GEGEVENS VERZAMELEN
# ==========================================

historie_regels = []
extra_garages = []


# ==========================================
# GRONINGEN BEREIKBAAR
# ==========================================

for bron in BRONNEN:

    try:

        data = json.loads(
            ophalen(bron["url"])
        )

        for feature in data["features"]:

            properties = feature["properties"]
            naam = properties["title"]

            # Euroborg en Europapark uitsluiten
            if bron["type"] == "Garage":
                if (
                    "euroborg" in naam.lower()
                    or "europapark" in naam.lower()
                ):
                    continue

            # Gesloten P+R Hoofdstation uitsluiten
            if (
                "hoofdstation" in naam.lower()
                and "p+r" in naam.lower()
            ):
                continue

            vrij = None
            capaciteit = None

            for meta in properties.get("meta", []):

                if meta["key"] == "vacant-spaces":

                    vrij = meta["value"]

                if meta["key"] == "parking-capacity":

                    capaciteit = meta["value"]

            if vrij is None or vrij == "":
                continue

            # Capaciteit van garages corrigeren

            if bron["type"] == "Garage":

                capaciteit = bepaal_capaciteit(
                    naam,
                    capaciteit
                )

            historie_regels.append([
                tijdstip,
                bron["type"],
                naam,
                vrij,
                capaciteit if capaciteit is not None else ""
            ])

        print(
            "Bron verwerkt:",
            bron["type"]
        )

    except Exception as error:

        print(
            "Fout bij Groningen Bereikbaar:",
            bron["url"],
            error
        )


# ==========================================
# EXTRA GARAGES PARKEREN050
# ==========================================

for garage in GARAGES_050:

    naam = garage["naam"]

    url = (
        BASIS_URL +
        garage["pagina"]
    )

    capaciteit = bepaal_capaciteit(
        naam,
        None
    )

    try:

        vrij, status = lees_garage(url)

        print(
            naam,
            "-",
            status,
            "-",
            vrij
        )

    except Exception as error:

        print(
            "Fout bij",
            naam,
            error
        )

        vrij = None
        status = "Onbekend"

    extra_garages.append({
        "naam": naam,
        "vrij": vrij,
        "capaciteit": capaciteit,
        "status": status
    })

    # Alleen geldige metingen loggen

    if vrij is not None:

        historie_regels.append([
            tijdstip,
            "Garage",
            naam,
            vrij,
            capaciteit if capaciteit is not None else ""
        ])


# ==========================================
# HISTORIE OPSLAAN
# ==========================================

if historie_regels:

    with BESTAND.open(
        "a",
        newline="",
        encoding="utf-8"
    ) as f:

        schrijver = csv.writer(f)

        schrijver.writerows(
            historie_regels
        )

print(
    "Aantal historische regels:",
    len(historie_regels)
)


# ==========================================
# JSON VOOR DASHBOARD
# ==========================================

json_data = {
    "timestamp": tijdstip,
    "garages": extra_garages
}

with JSON_BESTAND.open(
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        json_data,
        f,
        ensure_ascii=False,
        indent=2
    )


print(
    "Bestand aangemaakt:",
    JSON_BESTAND
)

print(
    "Klaar:",
    tijdstip
)
