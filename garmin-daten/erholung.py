"""Schlaf, HRV, Body Battery und Tageswerte (Ruhepuls, Stress) über die Garmin Personal API holen.

Endpunkte aus Garmins Beispiel-Client github.com/garmin/connect-personal-api-python
(client.py: get_daily_sleep_summaries, get_daily_hrv_summaries, get_daily_body_battery,
get_daily_summaries, get_heart_rate_zones). Der Schlüssel kommt nur aus GARMIN_API_KEY
und wird nie ausgegeben.

Aufruf: python3 erholung.py [tage]  (Standard: 14)
"""

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

from holen import BASIS, FEHLER, TIMEOUT, TOKEN_PFAD, anfrage


def holen_oder_none(pfad, token, parameter=None):
    # Ein fehlender Endpunkt (403/404) soll die anderen nicht verhindern; 401 und 429 brechen ab.
    url = BASIS + pfad + ("?" + urllib.parse.urlencode(parameter) if parameter else "")
    req = urllib.request.Request(url, headers={"Accept": "application/json", "Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as antwort:
            inhalt = antwort.read()
            return json.loads(inhalt) if inhalt else None
    except urllib.error.HTTPError as fehler:
        if fehler.code in (401, 429):
            print(FEHLER[fehler.code], file=sys.stderr)
            sys.exit(1)
        print(f"HTTP {fehler.code} bei {pfad} – übersprungen", file=sys.stderr)
        return None


def main():
    schluessel = os.environ.get("GARMIN_API_KEY", "").strip()
    if not schluessel:
        sys.exit("GARMIN_API_KEY ist nicht gesetzt.")
    token = anfrage("POST", TOKEN_PFAD, {"Accept": "*/*", "Authorization": f"ApiKey {schluessel}"}).decode().strip()

    tage = int(sys.argv[1]) if len(sys.argv) > 1 else 14
    bis = date.today()
    von = bis - timedelta(days=tage)
    bereich = {"startDate": von.isoformat(), "endDate": bis.isoformat()}

    ergebnis = {
        "schlaf": holen_oder_none("/sleep-service/sleep/dailySleepSummariesByDate", token, bereich),
        "hrv": holen_oder_none(f"/hrv-service/hrv/daily/{von}/{bis}", token),
        "body_battery": holen_oder_none("/wellness-service/wellness/bodyBattery/reports/daily", token, bereich),
        "tageswerte": holen_oder_none("/usersummary-service/v2/dailysummaries", token, bereich),
        "pulszonen": holen_oder_none("/biometric-service/heartRateZones/v2", token),
    }

    ordner = Path(__file__).parent / "daten"
    ordner.mkdir(exist_ok=True)
    ziel = ordner / f"erholung_{von}_{bis}.json"
    ziel.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    erhalten = ", ".join(k for k, v in ergebnis.items() if v is not None) or "nichts"
    print(f"Erhalten: {erhalten}. Gespeichert in {ziel.relative_to(Path(__file__).parent)}")


if __name__ == "__main__":
    main()
