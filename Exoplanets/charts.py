"""Gemeinsame Darstellung der vier ursprünglichen Exoplaneten-Diagramme."""

from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter

INK = "#162e44"
MUTED = "#496378"
LABELS = {"Earth": "Erde", "Mercury": "Merkur", "Mars": "Mars", "Venus": "Venus"}


def draw_chart(planets, chart, index):
    distance = chart.x == "Distance_LJ"
    df = planets.dropna(subset=[chart.x, "Period", "Teq"])
    df = df.loc[df["Period"] > 0]
    if distance:
        df = df.loc[df[chart.x] > 0]

    fig = Figure(figsize=(16, 8.5), facecolor="white")
    ax = fig.add_axes([0.078, 0.235, 0.89, 0.575])
    fig.text(0.078, 0.934, f"EXOPLANETEN    /    {index:02}     ·     KATALOGARCHIV  2022",
             color="#136f70", size=12, weight="bold")
    fig.text(0.078, 0.858, chart.title, color=INK, size=24, weight="bold")
    fig.text(0.968, 0.865, f"Radius {chart.operator} {chart.limit} Erdradien",
             ha="right", color=INK, size=15)

    ax.set_facecolor("#f6f9fb")
    ax.spines[:].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(color="#dce6ee", linewidth=0.8)
    ax.tick_params(colors=MUTED, labelsize=12, which="both", length=0, pad=8)
    ax.set_yscale("log")
    ax.set_ylabel("Umlaufzeit in Tagen", color=INK, size=14, labelpad=12)
    if distance:
        ax.set_xscale("log")
        xlabel = "Entfernung in Lichtjahren"
    else:
        xlabel = "Schwerebeschleunigung an der Sternoberfläche  ·  log₁₀(g in cm/s²)"
    ax.set_xlabel(xlabel, color=INK, size=14, labelpad=10)
    fmt = FuncFormatter(lambda x, _: f"{x:g}".replace(".", ","))
    ax.yaxis.set_major_formatter(fmt)
    ax.xaxis.set_major_formatter(fmt)
    ax.margins(x=0.06, y=0.09)

    # Nur die Punktgröße begrenzen. Einzelne Katalogradien liegen bei über
    # 100.000 Erdradien und würden alle übrigen Punkte praktisch unsichtbar machen.
    cap = 2 if chart.limit == 2 else 100
    size = 8 if cap == 2 else 38
    diameters = (size * df["Rp_ERadia"] / cap).clip(2, size)
    temperature = df["Teq"]
    highlight = temperature.between(282, 292)
    groups = [
        (temperature < 273, "#3776c0", "unter 273 K"),
        (temperature > 373, "#d55442", "über 373 K"),
        (temperature.between(273, 373) & ~highlight, "#05866c", "273 bis 373 K"),
        (highlight, "#f5bc29", "davon 282 bis 292 K"),
    ]
    handles = []
    for mask, color, label in groups:
        special = color == "#f5bc29"
        ax.scatter(df.loc[mask, chart.x], df.loc[mask, "Period"],
                   s=diameters[mask] ** 2, color=color, alpha=1 if special else 0.48,
                   edgecolors=INK if special else "none", linewidths=0.6, rasterized=True)
        handles.append(Line2D([], [], linestyle="none", marker="o", markersize=10,
                              color=color, label=label))
    fig.legend(handles=handles, loc="center", bbox_to_anchor=(0.5, 0.102),
               ncol=4, frameon=False, labelcolor=INK, fontsize=12, handletextpad=0.3)

    if chart.solar_system:
        names = dict(LABELS)
        if distance:
            names.update({"Kepler-452 b": "Kepler-452 b", "Kepler-62 e": "Kepler-62 e"})
        for _, row in df[df["Planet_Name"].isin(names)].iterrows():
            name = row["Planet_Name"]
            offset = (-12, 12) if name.startswith("Kepler") else (9, 0)
            ax.annotate(names[name], (row[chart.x], row["Period"]), xytext=offset,
                        textcoords="offset points", va="center", color=INK, fontsize=10,
                        ha="right" if offset[0] < 0 else "left",
                        bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.86))

    note = "Größe nach Radius"
    if chart.operator == ">":
        note += " (ab 100 Erdradien gleich groß)"
    if distance:
        note += "   ·   Sonnensystem bei 1 nur zum Vergleich"
    fig.text(0.078, 0.03, note, color=MUTED, size=10)
    fig.text(0.968, 0.03, "MAST / EAOT    ·    Temperatur nach Teq    ·    PW",
             ha="right", color=MUTED, size=10)
    return fig
