"""Kepler-Lichtkurven aus MAST. Erst geprüfte, vollständige Ordner veröffentlichen."""
import csv
from hashlib import sha256
from http.client import HTTPException
from io import BytesIO
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from typing import Callable
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, build_opener

import numpy as np

from lichtkurve.daten import load_folder


_LIMIT = 4 * 1024 * 1024  # pro Antwort, Kepler-Lichtkurven sind typischerweise < 1 MiB
_COLUMNS = ["quarter", "file", "url", "bytes", "sha256"]
_MANIFEST = "quellen.csv"

# Prüfsummen der vollständigen Listen einschließlich aller FITS-Prüfsummen.
EXAMPLE_HASHES = {
    8644288: "3bdb4b3c8ac96c6acb674299bfebec26eb7f52bec4b19873bab4367d6a394340",
    11904151: "1ff5a6a872a2535e2c1194b2c25509b59370a65dc1f66463f5d825b1a7e51e17",
    11442793: "44a36691685777f8bb9ff84b73287cea02b0372e39649d99bd71aed09a041662",
}


def _source(kic):
    if type(kic) is not int or not 1 <= kic <= 999999999:
        raise ValueError("Bitte eine positive KIC-Nummer mit höchstens neun Ziffern eingeben.")
    target = f"{kic:09d}"
    return f"https://archive.stsci.edu/pub/kepler/lightcurves/{target[:4]}/{target}/"


def _check(cancelled):
    if cancelled():
        raise InterruptedError("Download abgebrochen.")


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _fetch(url, cancelled):
    """Nur intern zusammengesetzte MAST-Adressen, keine externen Weiterleitungen."""
    _check(cancelled)
    try:
        with build_opener(_NoRedirect()).open(url, timeout=15) as response:
            data = bytearray()
            while True:
                _check(cancelled)
                chunk = response.read(64 * 1024)
                if not chunk:
                    break
                data.extend(chunk)
                if len(data) > _LIMIT:
                    raise ValueError("MAST lieferte eine unerwartet große Datei.")
            size = response.headers.get("Content-Length")
            if response.status != 200 or not data or (size and size != str(len(data))):
                raise ValueError("Die Antwort von MAST ist unvollständig. Bitte erneut versuchen.")
            return bytes(data)
    except InterruptedError:
        raise
    except HTTPError as exc:
        if exc.code == 404 and url.endswith("/"):
            raise ValueError("Keine Kepler-Daten für diese KIC-Nummer gefunden.") from exc
        raise ValueError(f"MAST meldet HTTP {exc.code}. Bitte später erneut versuchen.") from exc
    except (OSError, HTTPException) as exc:
        raise ValueError("MAST ist nicht erreichbar. Bitte die Internetverbindung prüfen "
                         "und den Download erneut starten.") from exc


def _listing(kic, data):
    # Der MAST-Index enthält auch Kurzzeitmessungen und TAR-Dateien. Die Links
    # liefern ausschließlich Dateinamen, niemals Zieladressen oder Unterordner.
    page = data.decode("latin-1")
    if not page.rstrip().lower().endswith("</html>"):
        raise ValueError("Die Dateiliste von MAST ist unvollständig. Bitte erneut versuchen.")
    links = re.findall(r"""(?i)\bhref\s*=\s*["']([^"']+)["']""", page)
    pattern = re.compile(rf"kplr{kic:09d}-[0-9]{{13}}_llc\.fits")
    files = sorted({name for name in links if pattern.fullmatch(name)})
    if not files:
        raise ValueError(f"Für KIC {kic} gibt es hier keine Kepler-Langzeitmessungen.")
    # Im Namen des optionalen Sammelarchivs steht für jedes Quartal eine 0 oder 1.
    mask = re.search(rf"kplr{kic:09d}_lc_Q([01]{{18}})\.tar", page)
    quarters = [q for q, bit in enumerate(mask[1]) if bit == "1"] if mask else None
    if len(files) > 18 or (quarters is not None and len(files) != len(quarters)):
        raise ValueError("Die Quartale in der MAST-Dateiliste passen nicht zusammen.")
    return files, quarters


def _quarter(data, kic):
    from astropy.io import fits

    if len(data) % 2880 or not data.startswith(b"SIMPLE  ="):
        raise ValueError("Die FITS-Datei ist unvollständig oder ungültig.")
    with fits.open(BytesIO(data), memmap=False) as hdus:
        if len(hdus) != 3:
            raise ValueError("Erwartet werden Kopf, Lichtkurve und Aperturmaske.")
        for hdu in hdus:
            pos = hdu.fileinfo()
            end = pos["datLoc"] + pos["datSpan"]
            # Kepler DR25 hat CHECKSUM, oft ohne DATASUM. Darum den gesamten
            # Originalblock als 32-Bit-Einerkomplementsumme prüfen.
            words = np.frombuffer(data[pos["hdrLoc"]:end], dtype=">u4")
            total = int(words.sum(dtype=np.uint64))
            while total >> 32:
                total = (total & 0xffffffff) + (total >> 32)
            if "CHECKSUM" not in hdu.header or total != 0xffffffff:
                raise ValueError("Die FITS-Prüfsumme stimmt nicht.")
        if end != len(data):
            raise ValueError("Die FITS-Dateigröße stimmt nicht.")
        if hdus[0].header["KEPLERID"] != kic:
            raise ValueError(f"Der Stern im FITS-Kopf ist nicht KIC {kic}.")
        return int(hdus[0].header["QUARTER"])


def _link(path):
    return path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction())


def _rows(kic, folder):
    source = _source(kic)
    if _link(folder) or not folder.is_dir():
        raise ValueError("Kein gültiger Datenordner.")
    files = sorted(folder.glob("*_llc.fits"))
    if not 1 <= len(files) <= 18:
        raise ValueError("Erwartet werden 1 bis 18 Kepler-Lichtkurven.")
    rows = []
    for path in files:
        if (_link(path) or not path.is_file() or path.stat().st_size > _LIMIT
                or not re.fullmatch(rf"kplr{kic:09d}-[0-9]{{13}}_llc\.fits", path.name)):
            raise ValueError(f"Unerwartete Datei für KIC {kic} im Datenordner.")
        data = path.read_bytes()
        try:
            quarter = _quarter(data, kic)
        except (OSError, EOFError, KeyError, TypeError, IndexError, ValueError) as exc:
            raise ValueError(f"{path.name} ist keine gültige Kepler-Lichtkurve. {exc}") from exc
        rows.append([str(quarter), path.name, source + path.name, str(len(data)),
                     sha256(data).hexdigest()])
    # Dieselben Anforderungen wie beim späteren Öffnen in der GUI, einschließlich
    # Zeitbasis, Spalten, Messmodus, eindeutiger Quartale und zeitlicher Reihenfolge.
    load_folder(folder)
    return rows


def create_manifest(kic: int, folder: Path, *, quarters=None) -> None:
    """Prüft die Daten für Download oder Beispielpaket. Keine Datei überschreiben."""
    rows = _rows(kic, folder)
    if quarters is not None and [int(r[0]) for r in rows] != quarters:
        raise ValueError("Die FITS-Quartale weichen von der MAST-Dateiliste ab.")
    with (folder / _MANIFEST).open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(_COLUMNS)
        writer.writerows(rows)


def validate_folder(kic: int, folder: Path) -> None:
    """Prüft einen gespeicherten Download vollständig ohne Netzwerkzugriff."""
    manifest = folder / _MANIFEST
    try:
        if (_link(folder) or _link(manifest) or not manifest.is_file()
                or manifest.stat().st_size > 64 * 1024):
            raise ValueError("Die Quellenliste fehlt oder ist ungültig.")
        with manifest.open(encoding="utf-8", newline="") as stream:
            if list(csv.reader(stream)) != [_COLUMNS, *_rows(kic, folder)]:
                raise ValueError("Dateien fehlen oder weichen von der Quellenliste ab.")
    except (ValueError, OSError, csv.Error) as exc:
        raise ValueError(f"Der Ordner für KIC {kic} konnte nicht geprüft werden. {exc} "
                         "Bitte den Ordner für einen neuen Download zuerst umbenennen.") from exc


def download(kic: int, root: Path, progress: Callable[[str], None],
             cancelled: Callable[[], bool]) -> Path:
    """Prüft vorhandene Daten oder lädt alle angebotenen Lichtkurven in einen neuen Ordner."""
    source = _source(kic)
    target = root / str(kic)
    _check(cancelled)
    if target.exists() or _link(target):
        progress(f"Prüfe gespeicherte Lichtkurven von KIC {kic} …")
        validate_folder(kic, target)
        _check(cancelled)
        return target

    progress(f"Suche KIC {kic} im Kepler-Archiv …")
    files, quarters = _listing(kic, _fetch(source, cancelled))
    try:
        root.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=root, prefix=f".{kic}-") as tmp:
            folder = Path(tmp)
            for index, name in enumerate(files, 1):
                _check(cancelled)
                progress(f"Lade Lichtkurve {index} von {len(files)} für KIC {kic} …")
                data = _fetch(source + name, cancelled)
                (folder / name).write_bytes(data)
            _check(cancelled)
            progress("Prüfe Stern, Quartale und FITS-Prüfsummen …")
            create_manifest(kic, folder, quarters=quarters)
            _check(cancelled)
            folder.rename(target)
    except InterruptedError:
        raise
    except OSError as exc:
        raise ValueError(f"Speichern in {root} fehlgeschlagen. Bitte Speicherplatz, "
                         "Schreibrechte und vorhandene Ordner prüfen.") from exc
    return target


def examples(root: Path, *, fetch=False):
    """Offline prüfen oder die drei Referenzsterne für einen neuen Build beziehen."""
    for kic, expected in EXAMPLE_HASHES.items():
        folder = root / str(kic)
        if fetch and not folder.exists():
            download(kic, root, print, lambda: False)
        validate_folder(kic, folder)
        if sha256((folder / _MANIFEST).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Die Daten von KIC {kic} weichen vom geprüften Beispiel ab.")


if __name__ == "__main__":
    examples(Path(__file__).resolve().parents[1] / "beispiele", fetch=True)
