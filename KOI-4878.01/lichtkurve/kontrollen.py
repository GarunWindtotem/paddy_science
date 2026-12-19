"""Referenzkontrollen der mitgelieferten Sterne reproduzieren (optional, offline)."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from lichtkurve.daten import load_folder
from lichtkurve.globaltest import SEED, calibrate, save_csv
from lichtkurve.stufen import DEFAULT_ROUNDS, fingerprint, remaining, search_input
from lichtkurve.suche import detrend, search


def prepare(folder, destination):
    data = load_folder(folder)
    ppm = detrend(data)
    destination.mkdir(parents=True, exist_ok=True)
    for step in range(1, DEFAULT_ROUNDS+1):
        count, _, bounds = search_input(data, ppm)
        peaks = search(data, ppm, *bounds, lambda p: None, lambda: False)
        if not peaks:
            break
        best = peaks[0]
        key = f"{data.kic}-{step}"
        print(key, count, best, flush=True)
        if key != "11804437-1":  # Bereits 99 vollständige Kontrollen in global96.csv.
            result = calibrate(data, ppm, *bounds, 19, SEED, lambda p: None,
                               lambda: False, original=best)
            path = destination / (key + ".csv")
            save_csv(path, result)
            print(f'    "{key}": ("{fingerprint(data, ppm)}",\n'
                  f'                     "{sha256(path.read_bytes()).hexdigest()}"),', flush=True)
        data, ppm = remaining(data, ppm, best)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("destination", type=Path)
    args = cli.parse_args()
    prepare(args.folder, args.destination)
