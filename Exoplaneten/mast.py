"""Vollständiger EAOT-Abruf gemäß https://catalogs.mast.stsci.edu/docs/eaot.html."""

import json
import math
import ssl
import time
from collections.abc import Callable
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


URL = "https://catalogs.mast.stsci.edu/api/v0.1/eaot/search.json"
COUNT_URL = "https://catalogs.mast.stsci.edu/api/v0.1/eaot/search/count.json"
COLUMNS = (
    "Planet_Name", "SNR_Emission_15_micron", "SNR_Emission_5_micron",
    "SNR_Transmission_K_mag", "Rp", "Mp", "Tday", "Teq", "log10g_p",
    "Period", "Transit_Duration", "K_mag", "Distance", "Teff", "log10g_s",
    "Transit_Flag", "Catalog_Name",
)
CATALOGS = {"nexsci", "exoplanets.org", "toi"}
PAGE_SIZE = 10_000  # Die Standardabfrage ohne Seitennummer endet bei 20.000.


class MastError(RuntimeError):
    """Der Abruf hat keinen vollständigen, prüfbaren Datenstand geliefert."""


def _request(url: str) -> dict:
    request = Request(url, headers={"Accept": "application/json",
                                    "User-Agent": "PaddyScience-Exoplaneten/1.0"})
    for attempt in range(2):
        try:
            with urlopen(request, timeout=30) as response:
                body = json.load(response)
            if not isinstance(body, dict) or not isinstance(body.get("data"), list):
                raise MastError("Die Antwort von MAST enthält keine Datentabelle.")
            return body
        except HTTPError as exc:
            exc.close()
            if attempt or exc.code not in {408, 500, 502, 503, 504}:
                raise MastError(f"MAST meldet HTTP {exc.code}. Bitte später erneut versuchen.") from exc
        except (OSError, HTTPException) as exc:
            reason = exc.reason if isinstance(exc, URLError) else exc
            if isinstance(reason, ssl.SSLError):
                raise MastError("Die sichere Verbindung zu MAST konnte nicht überprüft werden.") from exc
            if attempt:
                raise MastError("MAST ist nicht erreichbar. Bitte die Internetverbindung prüfen "
                                "und später erneut versuchen.") from exc
        except ValueError as exc:
            raise MastError("MAST hat unlesbare oder unvollständige JSON-Daten gesendet.") from exc
        time.sleep(1)


def _count() -> int:
    data = _request(COUNT_URL)["data"]
    if (len(data) != 1 or not isinstance(data[0], list) or len(data[0]) != 1
            or type(data[0][0]) is not int or data[0][0] <= 0):
        raise MastError("MAST meldet keine gültige Zeilenzahl für EAOT.")
    return data[0][0]


def _page(number: int, expected: int) -> list[dict]:
    # Gleiche Planetennamen kommen auch innerhalb einer Quelle vor. Weitere
    # Sortierfelder geben den verschiedenen Messreihen eine feste Reihenfolge.
    params = urlencode({
        "page": number, "pagesize": PAGE_SIZE,
        "sort_by": ["Catalog_Name.asc", "Planet_Name.asc", "Period.asc", "Teq.asc", "Rp.asc"],
    }, doseq=True)
    body = _request(f"{URL}?{params}")
    data = body["data"]
    if len(data) != expected:
        raise MastError(f"EAOT-Seite {number} enthält {len(data)} statt {expected} Zeilen. "
                        "Bitte den vollständigen Abruf wiederholen.")
    try:
        names = [col["name"] for col in body["info"]]
        if len(set(names)) != len(names) or not set(COLUMNS).issubset(names):
            raise MastError("Die Spalten des EAOT-Katalogs haben sich geändert.")
    except (KeyError, TypeError) as exc:
        raise MastError("Die EAOT-Spaltenbeschreibungen fehlen oder sind ungültig.") from exc

    rows = []
    for values in data:
        if not isinstance(values, list) or len(values) != len(names):
            raise MastError(f"Ungültige Zeilenlänge auf EAOT-Seite {number}.")
        row = dict(zip(names, values))
        for field in ("Planet_Name", "Catalog_Name"):
            if not isinstance(row[field], str) or not row[field].strip():
                raise MastError(f"Fehlender Name auf EAOT-Seite {number} ({field}).")
        for field in COLUMNS[1:-2]:
            value = row[field]
            if value is not None and (type(value) not in (int, float) or not math.isfinite(value)):
                raise MastError(f"Ungültiger Wert für {field} auf EAOT-Seite {number}.")
        if row["Transit_Flag"] not in (None, 0, 1):
            raise MastError(f"Ungültige Transitangabe auf EAOT-Seite {number}.")
        rows.append(row)
    return rows


def fetch_all(progress: Callable[[str], None] = lambda message: None) -> list[dict]:
    """Alle Rohzeilen einschließlich Quelldubletten oder MastError zurückgeben."""
    progress("Frage die Anzahl der EAOT-Einträge bei MAST ab …")
    total = _count()
    pages = math.ceil(total / PAGE_SIZE)
    rows = []
    seen = set()
    for number in range(1, pages + 1):
        progress(f"Lade EAOT-Seite {number} von {pages} …")
        page = _page(number, min(PAGE_SIZE, total - len(rows)))
        # Bei einer ignorierten Seitennummer darf die Summe scheinbar stimmen,
        # obwohl dieselben Zeilen erneut geliefert wurden.
        keys = {(r["Catalog_Name"], r["Planet_Name"]) for r in page}
        overlap = seen.intersection(keys)
        if rows:
            # Nur der letzte Name kann bei der Sortierung auf Seite n+1 weitergehen.
            boundary = (rows[-1]["Catalog_Name"], rows[-1]["Planet_Name"])
            if boundary == (page[0]["Catalog_Name"], page[0]["Planet_Name"]):
                overlap.discard(boundary)
        if overlap:
            raise MastError("MAST liefert überlappende Seiten. Bitte den Abruf wiederholen.")
        seen.update(keys)
        rows.extend(page)
    progress("Prüfe die Vollständigkeit des Downloads …")
    if len(rows) != total or _count() != total:
        raise MastError("Die Zeilenzahl von EAOT hat sich während des Abrufs geändert. "
                        "Bitte erneut abrufen.")
    missing = CATALOGS - {r["Catalog_Name"].casefold() for r in rows}
    if missing:
        raise MastError("Im EAOT-Abruf fehlen Kataloge (" + ", ".join(sorted(missing)) + ").")
    return rows
