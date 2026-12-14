"""Die vier ursprünglichen Ansichten und Radiusgrenzen in Erdradien."""

from typing import NamedTuple


class Chart(NamedTuple):
    title: str
    x: str
    operator: str
    limit: int
    solar_system: bool = False


CHARTS = (
    Chart("Kleine Planeten nach Entfernung", "Distance_LJ", "<", 2, True),
    Chart("Planeten nach Schwerebeschleunigung am Stern", "log10g_s", "<", 100),
    Chart("Kleine Planeten nach Schwerebeschleunigung am Stern", "log10g_s", "<", 2, True),
    Chart("Große Planeten nach Schwerebeschleunigung am Stern", "log10g_s", ">", 7),
)
