"""Yard-Sale-Modell mit zwei Spielern und 20 % des kleineren Guthabens als Einsatz."""

from pathlib import Path

import numpy as np


def play_a_round(A, B):
    """Gib beide neuen Guthaben und je einen Siegpunkt für den Gewinner zurück."""
    stake = 0.2 * min(A, B)
    if np.random.randint(0, 2) == 1:
        return A - stake, B + stake, 0, 1
    return A + stake, B - stake, 1, 0


def simulate(rounds=999):
    """Der Startwert und 999 Runden ergeben wie bisher 1.000 Messpunkte."""
    a, b = 100, 1_000
    history_a, history_b = [a], [b]
    wins_a = wins_b = 0
    for _ in range(rounds):
        a, b, won_a, won_b = play_a_round(a, b)
        history_a.append(a)
        history_b.append(b)
        wins_a += won_a
        wins_b += won_b
    return history_a, history_b, wins_a, wins_b


def export_series(count=101, output_dir=Path(__file__).resolve().parent / "output"):
    from matplotlib import pyplot as plt

    output_dir.mkdir(parents=True, exist_ok=True)
    for i in range(count):
        a, b, wins_a, wins_b = simulate()
        winner = "A" if a[-1] > b[-1] else "B" if a[-1] < b[-1] else "draw"

        with plt.style.context("seaborn-v0_8"):
            fig, ax = plt.subplots(figsize=(16, 9))
            ax.plot(a, color="red", label="Spieler A")
            ax.plot(b, color="blue", label="Spieler B")
            ax.set_title("Yard-Sale-Modell", fontsize=30)
            fig.suptitle(
                f"Gewonnene Runden A: {wins_a}, B: {wins_b}   |   "
                f"Endstand A: {a[-1]:.1f}, B: {b[-1]:.1f}"
            )
            ax.set_xlabel("Gespielte Runden", fontsize=20)
            ax.set_ylabel("Kontostand", fontsize=20)
            ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2, fontsize=18)
            filename = f"{int(sum(a))} game_series_{i}, winner {winner}.png"
            fig.savefig(output_dir / filename, dpi=300, bbox_inches="tight")
            plt.close(fig)


if __name__ == "__main__":
    export_series()
