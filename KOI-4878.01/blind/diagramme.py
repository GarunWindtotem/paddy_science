"""Abbildungen aus dem abgeschlossenen Suchlauf und dem separaten Zeitabgleich."""
import numpy as np
from matplotlib.figure import Figure
from .suche import CACHE, OUT, candidates, save_csv
from ephemeride import PERIOD, DURATION

INK, QUIET, GRID = "#112e49", "#485f79", "#dce6ee"
BLUE, TEAL, OCHRE = "#135eb4", "#006e64", "#9d470f"


def txt(x, n):
    return f"{x:.{n}f}".replace(".", ",")


def label(fig, y, title, note):
    fig.text(.055, y, title, color=INK, fontsize=15, weight="bold")
    fig.text(.055, y-.04, note, color=QUIET, fontsize=11)


def axis(fig, pos):
    a = fig.add_axes(pos)
    a.spines[:].set_visible(False)
    a.tick_params(length=0, pad=6, colors=QUIET, labelsize=10)
    a.set_axisbelow(True)
    a.grid(axis="y", color=GRID, lw=.7)
    return a


def overview():
    fig = Figure(figsize=(10.5, 8.1), facecolor="white")
    fig.text(.055, .95, "KEPLER     /     KIC 11804437     /     BLINDSUCHE", color=BLUE,
             weight="bold", fontsize=10)
    label(fig, .885, "Welche Perioden liefern die stärksten Einbrüche?",
          "Die Höhe zeigt den Suchwert. Jede Spitze ist das Maximum in einem schmalen Periodenbereich.")
    a = axis(fig, [.085, .54, .85, .265])
    values = candidates(np.load(CACHE / "blind.npy"))
    lo, hi = values[:, 0].min(), values[:, 0].max()
    edges = np.geomspace(lo, hi, 801)
    bins = np.clip(np.digitize(values[:, 0], edges) - 1, 0, len(edges)-2)
    maxima = np.full(len(edges)-1, -np.inf)
    np.maximum.at(maxima, bins, values[:, 3])
    good = np.isfinite(maxima)
    save_csv("spektrum.csv", ["period_min_days", "period_max_days", "max_score"],
             zip(edges[:-1][good], edges[1:][good], maxima[good]))
    a.set_xscale("log")
    ticks = [.5, 1, 2, 5, 10, 20, 50, 100, 200, 400, 735]
    a.set_xticks(ticks, ["0,5"] + [str(x) for x in ticks[1:]])
    a.minorticks_off()
    a.set(xlim=(.5, 740), ylim=(2, 7.95), yticks=[2, 3, 4, 5, 6, 7])
    a.set_xlabel("Periode in Tagen  ·  logarithmische Skala", fontsize=10, color=QUIET, labelpad=8)
    a.vlines(np.sqrt(edges[1:]*edges[:-1])[good], 2, maxima[good], color="#94aec8", lw=.85)
    rows = np.genfromtxt(OUT / "auswahl.csv", names=True, delimiter=",")
    for row in rows:
        k, p, s = row["rank"], row["period_d"], row["score"]
        if k in [1, 2]:
            color, symbol, target = OCHRE, "s", (p, 7.52)
        elif 2 <= p < 10:
            color, symbol, target = TEAL, "o", ((3.5, 6.85) if p < 7 else (14, 6.6))
        elif abs(p - PERIOD) < 1:
            color, symbol, target = BLUE, "D", (294, 4.25)
        else:
            continue
        a.scatter(p, s, s=60, c=color, marker=symbol, edgecolor="white", zorder=5)
        a.annotate(txt(p, 2 if k < 3 or p < 10 else 3)+" d", (p, s), target,
                   va="center", ha="center", color=color, weight="bold", fontsize=10,
                   bbox=dict(fc="white", ec="none", pad=1.5),
                   arrowprops=dict(arrowstyle="-", color=color, lw=1.1))
    fig.text(.085, .433, "■  Fenster an Datenlücken", color=OCHRE, fontsize=10)
    fig.text(.395, .433, "●  Kurze Perioden", color=TEAL, fontsize=10)
    fig.text(.68, .433, "◆  KOI-4878.01", color=BLUE, fontsize=10)
    label(fig, .355, "Treffen wir auch die drei richtigen Zeitpunkte?",
          "Der helle Bereich zeigt die Katalogdauer. Der blaue Balken ist das achtstündige Suchfenster.")
    a = axis(fig, [.21, .113, .61, .167])
    a.grid(False)
    offsets = np.loadtxt(OUT / "abgleich.csv", skiprows=1, delimiter=",", usecols=(8, 9, 10))[0]
    a.set(ylim=(-.6, 2.6), yticks=[2, 1, 0], xlim=(-8, 8), xticks=np.arange(-8, 9, 2))
    a.set_yticklabels(["26.05.2009", "18.08.2010", "10.11.2011"])
    a.axvspan(-DURATION/2, DURATION/2, color="#e1edfc")
    for i, dt in enumerate(offsets):
        a.barh(2-i, 8, left=dt-4, height=.23, color=BLUE)
        a.scatter(dt, 2-i, marker="D", s=65, color=BLUE, edgecolors="white", zorder=5)
        a.text(8.15, 2-i, f"{dt*60:+.0f} min", color=BLUE, ha="left", va="center", weight="bold")
    a.axvline(0, color=INK, lw=1, ls="--")
    a.set_xlabel("Stunden relativ zur Katalogmitte", color=QUIET, labelpad=8)
    fig.savefig(OUT / "blindsuche.png", dpi=150)


def profiles():
    fig = Figure(figsize=(10.5, 6.5), facecolor="white")
    fig.text(.055, .94, "KEPLER     /     KIC 11804437     /     KURZE PERIODEN", color=BLUE,
             weight="bold", fontsize=10)
    label(fig, .86, "Was bleibt bei weiter entfernten Vergleichszeiten?",
          "Mittlere Abweichung vom lokalen Trend in ppm. Die Zeitachse ist für beide Signale gleich.")
    rows = np.loadtxt(OUT / "profil.csv", skiprows=1, delimiter=",")
    for i, row in enumerate(rows[rows[:, 1] < 10]):
        a = axis(fig, [.093, .52-i*.34, .84, .213])
        a.set(ylim=(-25, 20), yticks=[-20, -10, 0, 10, 20], xlim=(-6.5, 6.5),
              xticks=np.arange(-6, 7, 1.5))
        a.axvspan(-1.5, 1.5, color="#e1edfc")
        a.axhline(0, color=QUIET, lw=1, ls="--")
        a.tick_params(labelbottom=i == 1)
        a.text(0, 1.12, txt(row[1], 5)+" Tage", transform=a.transAxes,
               color=INK, fontsize=12, weight="bold")
        a.text(1, 1.12, f"{row[2]:.0f} Fenster    /    {txt(row[3], 1)} ppm mittlere Tiefe",
               transform=a.transAxes, ha="right", color=TEAL, fontsize=11, weight="bold")
        a.plot(np.arange(-6, 7, 1.5), row[6:], color=TEAL, lw=2, marker="o", markersize=5)
    a.set_xticklabels(["−6", "−4,5", "−3", "−1,5", "0", "1,5", "3", "4,5", "6"])
    a.set_xlabel("Stunden relativ zur berechneten Mitte", color=QUIET, labelpad=8)
    fig.text(.055, .036, "Die Punkte sind Mittel über 1,5 Stunden. Die Tiefe nutzt das gesamte markierte Fenster von drei Stunden.",
             color=QUIET, fontsize=10.5)
    fig.savefig(OUT / "kurz.png", dpi=150)


if __name__ == "__main__":
    overview()
    profiles()
