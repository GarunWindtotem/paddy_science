"""Starte die Simulation. Standardmäßig wird eine Serie exportiert."""

import argparse

from play_a_round import export_series


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serien", type=int, default=1, help="Anzahl der Diagramme")
    args = parser.parse_args()
    if args.serien < 1:
        parser.error("--serien muss mindestens 1 sein")
    export_series(args.serien)
    print(f"{args.serien} Diagramm(e) unter Yard-sale-model/output gespeichert.")
