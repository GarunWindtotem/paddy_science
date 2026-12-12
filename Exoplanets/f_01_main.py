"""Vier Exoplaneten-Diagramme aus dem lokalen Katalog erzeugen."""

from pathlib import Path

from matplotlib.backends.backend_pdf import PdfPages

from charts import draw_chart
from f_03_options import CHARTS
from f_04_df import f_df
from f_04_df_filter import f_df_filter
from f_05_solarSystem import f_solarSystem
from image import combine_images

HERE = Path(__file__).resolve().parent


def main(output_dir=HERE / "output"):
    catalog = f_df(HERE)
    with_neighbors = f_solarSystem(catalog)
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = []

    with PdfPages(output_dir / "Exoplanets.pdf") as pdf:
        for i, chart in enumerate(CHARTS, start=1):
            source = with_neighbors if chart.solar_system else catalog
            planets = f_df_filter(source, chart.limit, chart.operator)
            fig = draw_chart(planets, chart, i)
            path = output_dir / f"Exoplanets_{i}.png"
            fig.savefig(path, dpi=120)
            pdf.savefig(fig, dpi=160)
            paths.append(path)
    combine_images(paths, output_dir / "Exoplanets.png")
    print(f"Vier Diagramme, Übersicht und PDF gespeichert in {output_dir}")


if __name__ == "__main__":
    main()
