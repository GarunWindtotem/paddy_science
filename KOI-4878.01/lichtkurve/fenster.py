"""Mittelwerte an den festen Rasterzeiten der 316,855-Tage-Suche."""

import csv
from pathlib import Path

import numpy as np
from matplotlib.figure import Figure

from .daten import load_folder, moving_average


ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent / "ergebnisse"
WIDTHS = (2, 4, 8, 12, 24, 48)


def measure(data):
    with (ROOT / "blind" / "ergebnisse" / "langsignal.csv").open(encoding="utf-8-sig") as file:
        events = [(int(r["quarter"]), float(r["grid_bkjd"])) for r in csv.DictReader(file)]
    if data.kic != 11804437 or [q for q, _ in events] != [3, 7, 10, 14]:
        raise ValueError("Für dieses Experiment fehlen passende Daten für KIC 11804437.")

    flux = np.where(data.quality == 0, data.pdc, np.nan)
    means = {h: moving_average(data.time, flux, data.quarter, h) for h in WIDTHS}
    for q, center in events:
        hours = (data.time - center) * 24
        idx = np.flatnonzero((data.quarter == q) & np.isfinite(hours) & np.isfinite(flux))
        x = hours[idx]
        left = flux[idx[(-37 <= x) & (x <= -25)]]
        right = flux[idx[(25 <= x) & (x <= 37)]]
        if min(len(left), len(right)) < 15:
            raise ValueError(f"Zu wenige Vergleichspunkte in Q{q}.")
        base = (left.mean() + right.mean()) / 2
        closest = np.argmin(abs(x))
        i = idx[closest]
        offset = hours[i]

        for h, curve in means.items():
            row = dict(quartal=q, raster_bkjd=center, fenster_h=h,
                       n_vor=len(left), n_nach=len(right), basis_e_s=base,
                       kadenz=None, versatz_h=None, n_mittel=None,
                       mittel_e_s=None, abweichung_ppm=None)
            if abs(offset) <= 0.5:
                # Unabhängige Kontrolle direkt auf den Messpunkten um die Mitte.
                a = b = closest
                while a > 0 and offset - x[a-1] <= h/2 and x[a] - x[a-1] <= 2:
                    a -= 1
                while b+1 < len(x) and x[b+1] - offset <= h/2 and x[b+1] - x[b] <= 2:
                    b += 1
                points = flux[idx[a:b+1]]
                if len(points) < 0.6 * h * 60 / 29.42:
                    raise ValueError(f"Q{q} deckt nur einen Teil des {h}-h-Fensters ab.")
                np.testing.assert_allclose(curve[i], points.mean(), rtol=0, atol=1e-6)
                row.update(kadenz=data.cadence[i], versatz_h=offset, n_mittel=len(points),
                           mittel_e_s=curve[i], abweichung_ppm=1e6 * (curve[i] / base - 1))
            yield row


def plot(rows):
    ink, quiet = "#123350", "#435f77"
    fig = Figure(figsize=(10.4, 4.65), facecolor="white")
    fig.text(.055, .917, "Wie viel vom Helligkeitseinbruch bleibt nach dem Glätten?",
             fontsize=16, weight="bold", color=ink)
    fig.text(.055, .847, "KIC 11804437   ·   316,855 Tage   ·   PDCSAP ohne Qualitätsflags   ·   Abstand zur lokalen Basis in ppm",
             fontsize=10.4, color=quiet)
    ax = fig.add_axes((.095, .245, .875, .47))
    ax.spines[:].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#dce8f1", lw=.9)
    ax.axhline(0, color=quiet, lw=1)
    x = np.arange(len(WIDTHS))
    for j, (q, color) in enumerate([(3, "#3178bd"), (7, "#163a5a"), (14, "#037b76")]):
        ppm = [r["abweichung_ppm"] for r in rows if r["quartal"] == q]
        bars = ax.bar(x + (j-1)*.285, ppm, width=.24, color=color, label=f"Q{q}")
        ax.bar_label(bars, labels=[f"−{abs(y):.0f}" if y < 0 else f"{y:.0f}" for y in ppm],
                     padding=3, color=color, fontsize=9, weight="bold",
                     bbox=dict(fc="white", ec="none", pad=.6))
    ax.set(xlim=(-.55, len(x)-.45), ylim=(-158, 1), yticks=[-150, -100, -50, 0])
    ax.set_xticks(x, [f"{h} h" for h in WIDTHS], weight="bold")
    ax.tick_params(length=0, colors=quiet, pad=6)
    ax.legend(loc="lower center", bbox_to_anchor=(.5, 1.015), ncol=3, frameon=False,
              handlelength=1, labelcolor=ink)
    fig.text(.055, .099, "Q10 fehlt bei allen Breiten. Die nächste gültige Messung liegt 6,09 Stunden vor der Rastermitte.",
             color=ink, fontsize=10, weight="bold")
    fig.text(.055, .043, "Die Basis mittelt zwei Vergleichsfenster 25 bis 37 Stunden vor und nach dem Termin. In Q3 ist das 48-h-Fenster verkürzt.",
             color=quiet, fontsize=9.4)
    fig.savefig(OUT / "fenster.png", dpi=160)


def run():
    rows = list(measure(load_folder(ROOT / "originale")))
    if any((r["abweichung_ppm"] is None) != (r["quartal"] == 10) for r in rows):
        raise ValueError("Die zeitliche Abdeckung weicht von den archivierten Daten ab.")
    OUT.mkdir(exist_ok=True)
    with (OUT / "fenster.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    plot(rows)


if __name__ == "__main__":
    run()
