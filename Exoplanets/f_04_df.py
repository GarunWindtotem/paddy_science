"""Einheiten des archivierten MAST-Katalogs für die Diagramme umrechnen."""

from pathlib import Path

import pandas as pd


def f_df(pfad):
    df = pd.read_csv(
        Path(pfad) / "search.csv",
        usecols=["Planet_Name", "Rp", "Teq", "Period", "Distance", "log10g_s"],
    )
    # Die Faktoren und die Rundung vor dem Filtern stammen aus dem alten Skript.
    df["Rp_ERadia"] = (df.pop("Rp") * (69_911 / 6_371)).round(2)
    df["Distance_LJ"] = (df.pop("Distance") * 3.26156).round(2)
    return df
