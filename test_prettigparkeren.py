import urllib.request
import re
from html.parser import HTMLParser


URL = "https://www.prettigparkeren.nl/kaart/"


class TekstParser(HTMLParser):

    def __init__(self):
        super().__init__()
        self.tekst = []

    def handle_data(self, data):
        tekst = data.strip()

        if tekst:
            self.tekst.append(tekst)


request = urllib.request.Request(
    URL,
    headers={
        "User-Agent": "Mozilla/5.0"
    }
)

with urllib.request.urlopen(
    request,
    timeout=20
) as response:

    html = response.read().decode(
        "utf-8",
        errors="replace"
    )


parser = TekstParser()
parser.feed(html)

tekst = " ".join(parser.tekst)

garages = [
    "Westerhaven",
    "Rademarkt",
    "Ossenmarkt",
    "Oosterpoort",
    "Museum Centrum"
]

print("TEST PRETTIG PARKEREN")
print("=====================")

for garage in garages:

    patroon = (
        re.escape(garage)
        + r".{0,200}?nu:\s*(\d+)\s*vrij"
    )

    match = re.search(
        patroon,
        tekst,
        re.IGNORECASE
    )

    if match:

        print(
            garage,
            ":",
            match.group(1),
            "plaatsen vrij"
        )

    else:

        print(
            garage,
            ": geen waarde gevonden"
        )
