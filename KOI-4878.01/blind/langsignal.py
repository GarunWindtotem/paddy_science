"""Betrachte den ersten Treffer nach Ausschluss der KOI-Fenster und Lücken."""
from astropy.time import Time
import numpy as np
from matplotlib.figure import Figure
from .suche import OUT, HOURS, read, local_depths, bank, events, save_csv
from .abgleich import wide


def run():
    row = np.loadtxt(OUT / "ohne_koi.csv", delimiter=",", skiprows=1, max_rows=1)[1:]
    p, t0, h, _, _ = row
    qs, alt = read(), read("SAP_FLUX")
    k, idx = events(bank(qs, h), row)
    centers = t0 + p*k
    snap = qs[0].times[0] + idx * h / 144
    fig = Figure(figsize=(10.5, 8), facecolor="white")
    ink, quiet, blue = "#112e49", "#485f79", "#135eb4"
    fig.text(.055, .946, "KEPLER     /     KIC 11804437     /     ZUSATZPRÜFUNG", color=blue,
             weight="bold", fontsize=10)
    fig.text(.055, .887, f"Vier erwartete Termine im Abstand von {p:.3f} Tagen".replace(".", ","),
             fontsize=18, color=ink, weight="bold")
    fig.text(.055, .843, "Korrigierter Lichtfluss in ppm. Die Referenz folgt den Mittelwerten vor und nach jedem Fenster.",
             fontsize=11, color=quiet)
    table, variants, samples = [], [], []
    wide_depth = {round(r[0], 5): r[2] for r in wide(qs, row)}
    for i, (tc, grid) in enumerate(zip(centers, snap)):
        q, sap = [next(x for x in group if x.times.min() <= tc <= x.times.max()) for group in (qs, alt)]
        date = Time(tc + 2454833, format="jd", scale="tdb").iso[:10]
        d1, d2 = [local_depths(x, np.array([grid]), h / 24)[0] for x in (q, sap)]
        wide_d = wide_depth.get(round(tc, 5), "")
        for duration in HOURS:
            depths = [local_depths(x, np.array([tc]), duration/24)[0] for x in (q, sap)]
            variants.append((q.number, tc, duration, *(v if np.isfinite(v) else "" for v in depths)))
        t = 24 * (q.times - grid)
        view = abs(t) <= 18
        gap = np.diff(t[view]).max()
        n = (abs(t) <= h/2).sum()
        table.append((date, q.number, tc, grid, n, gap, d1 if n else "", d2 if n else "", wide_d))
        a = fig.add_axes([.095, .665-i*.18, .83, .123])
        a.spines[:].set_visible(False)
        a.tick_params(length=0, pad=5, colors=quiet, labelsize=10, labelbottom=i==3)
        a.set(xlim=(-18, 18), ylim=(-360, 360), xticks=np.arange(-18, 19, 6), yticks=[-200, 0, 200])
        a.axvspan(-h/2, h/2, color="#e1edfc")
        a.axhline(0, color=quiet, lw=1, ls="--")
        a.text(0, 1.07, f"Q{q.number}    ·    " + ".".join(date.split("-")[::-1]),
               transform=a.transAxes, color=ink, weight="bold")
        if np.isfinite(d1):
            left, right = (t >= -2.25*h) & (t <= -.75*h), (t >= .75*h) & (t <= 2.25*h)
            x1, x2 = t[left].mean(), t[right].mean()
            y1, y2 = q.flux[left].mean(), q.flux[right].mean()
            trend = y1 + (y2-y1) * (t[view]-x1) / (x2-x1)
            y = (q.flux[view]/trend - 1) * 1e6
            samples.extend(zip(np.repeat(q.number, len(y)), q.times[view], t[view],
                               q.flux[view], trend, y, (abs(t[view]) <= h/2).astype(int)))
            a.scatter(t[view], y, color=blue, alpha=.68, s=12, lw=0)
            a.hlines(-d1, -h/2, h/2, color=ink, lw=2.2)
            a.text(1, 1.07, f"{n} Messpunkte    /    {d1:.0f} ppm Tiefe",
                   transform=a.transAxes, ha="right", color=blue, weight="bold")
        else:
            a.text(.5, .59, f"Keine Messung im Fenster   ·   Lücke von {gap:.1f} Stunden".replace(".", ","),
                   transform=a.transAxes, ha="center", color="#92420d", weight="bold",
                   bbox=dict(fc="white", ec="none"))
    a.set_xlabel("Stunden relativ zur Rastermitte", labelpad=6, color=ink)
    fig.text(.055, .024, "Der dunkle Strich ist der Mittelwert im achtstündigen Fenster. Zum dritten Termin fehlt ein auswertbarer Transit.",
             color=quiet, fontsize=10)
    fig.savefig(OUT / "langsignal.png", dpi=150)
    save_csv("langsignal.csv", ("date_tdb quarter model_bkjd grid_bkjd n_inside max_gap_hours "
             "pdc_ppm sap_ppm wide_pdc_ppm").split(), table)
    save_csv("langsignal_dauer.csv", ["quarter", "model_bkjd", "hours", "pdc_ppm", "sap_ppm"], variants)
    save_csv("langsignal_messpunkte.csv", ("quarter bkjd offset_h pdcsap_e_s trend_e_s "
             "relative_ppm inside").split(), samples)


if __name__ == "__main__":
    run()
