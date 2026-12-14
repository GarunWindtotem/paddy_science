"""Manuell hinterlegte Vergleichspunkte aus der ursprünglichen Auswertung."""

import pandas as pd


def f_solarSystem(df):
    # Die 1 auf der logarithmischen Entfernungsachse ist nur eine Markierungsposition.
    reference = pd.DataFrame(
        {
            "Planet_Name": ["Earth", "Mercury", "Mars", "Venus"],
            "Teq": [286.9, 750, 260, 737],
            "Period": [365, 87.9691, 686.980, 224.701],
            "Rp_ERadia": [1.0, 0.3829, 0.533, 0.9499],
            "Distance_LJ": 1.0,
            "log10g_s": 4.43,
        }
    )
    return pd.concat([df, reference], ignore_index=True)
