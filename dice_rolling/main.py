"""Einen Würfel mehrfach werfen und den Mittelwert der Augen ausgeben."""

from random import randint
from statistics import mean


def roll_dice(trials=100, sides=6):
    if trials < 1 or sides < 1:
        raise ValueError("Anzahl der Würfe und Seiten müssen positiv sein.")
    return [randint(1, sides) for _ in range(trials)]


def main():
    results = roll_dice()
    print("Würfe:", *results)
    print(f"Mittelwert aus {len(results)} Würfen: {mean(results):.2f}")


if __name__ == "__main__":
    main()
