"""Reproduce the local MAST snapshot. Only public, fixed Kepler DR25 products."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen
import csv

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "originale"
MANIFEST = ROOT / "quellen.csv"
STAMP = {
    0: "2009131105131", 1: "2009166043257", 2: "2009259160929", 3: "2009350155506",
    4: "2010009091648", 5: "2010174085026", 6: "2010265121752", 7: "2010355172524",
    9: "2011177032512", 10: "2011271113734", 11: "2012004120508", 13: "2012179063303",
    14: "2012277125453", 15: "2013011073258", 17: "2013131215648",
}


def filename(q, pixels=False):
    return f"kplr011804437-{STAMP[q]}_" + ("lpd-targ.fits.gz" if pixels else "llc.fits")


def products(complete=False):
    for q in STAMP:
        yield q, "lightcurves", filename(q)
        if complete or q in (1, 6, 11):
            yield q, "target_pixel_files", filename(q, True)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify(complete=False):
    with MANIFEST.open(encoding="utf-8") as f:
        hashes = {row["file"]: row["sha256"] for row in csv.DictReader(f)}
    for _, _, name in products(complete):
        if digest(DATA / name) != hashes[name]:
            raise ValueError(f"Prüfsumme falsch für {name}")


def load(product):
    q, category, name = product
    target = DATA / name
    url = f"https://archive.stsci.edu/pub/kepler/{category}/0118/011804437/{name}"
    if not target.exists():
        with urlopen(url, timeout=90) as r:
            raw = r.read()
        if not raw.startswith(b"\x1f\x8b" if name.endswith(".gz") else b"SIMPLE  ="):
            raise ValueError(f"Kein FITS-Produkt unter {url}")
        with target.open("xb") as f:
            f.write(raw)
    print(q, name, target.stat().st_size, flush=True)
    return q, name, url, target.stat().st_size, digest(target)


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(load, products(complete=True)))
    if not MANIFEST.exists():
        with MANIFEST.open("x", encoding="utf-8", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(["quarter", "file", "url", "bytes", "sha256"])
            writer.writerows(rows)
    verify(complete=True)
