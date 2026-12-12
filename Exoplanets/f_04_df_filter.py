"""Strikte Radiusgrenzen wie in den ursprünglichen Diagrammen."""

def f_df_filter(df, filter_Rp_ERadia, filter_argument):
    radius = df["Rp_ERadia"]
    if filter_argument == "<":
        mask = radius < filter_Rp_ERadia
    elif filter_argument == ">":
        mask = radius > filter_Rp_ERadia
    else:
        raise ValueError(f"Unbekannter Vergleich: {filter_argument}")
    return df.loc[mask & (radius > 0)].copy()
