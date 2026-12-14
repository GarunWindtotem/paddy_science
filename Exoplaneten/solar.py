"""Umrechnungskonventionen und sechs Vergleichsplaneten.

Quellen, Definitionen und Modellannahmen stehen in Fachliches.md.
"""

from dataclasses import dataclass
from math import log10, sqrt


from options import Settings, ARCHIVE

DEFAULTS = Settings()
RADIUS_FACTOR = DEFAULTS.factor
LJ_PER_PC = DEFAULTS.lj_per_pc

# IAU 2015 B3 und IAU 2012 B2.
_SOLAR_RADIUS_M = 6.957e8
_SOLAR_GM = 1.3271244e20  # m³/s²
_AU_M = 149_597_870_700
_TEFF_K = 5772.0
_LOG_G = log10(100 * _SOLAR_GM / _SOLAR_RADIUS_M**2)


@dataclass(frozen=True, slots=True)
class Reference:
    name: str
    radius: float  # Erdradien
    period: float  # Tage
    teq: float     # Kelvin bei Albedo 0 und vollständiger Wärmeumverteilung
    rj: float      # Jupiterradien
    mass: float    # Jupitermassen
    mass_earth: float  # Erdmassen
    planet_logg: float
    tday: float
    logg: float = _LOG_G  # Sonne, log10(g in cm/s²)
    teff: float = _TEFF_K  # Sonne, Kelvin


# NASA/JPL: Äquator- und Mittelradius (km), siderische Jahre, Halbachse (AE),
# Masse (10^24 kg) und Schwerebeschleunigung am Äquator (m/s²).
_PLANETS = (
    ("Merkur", 2440.53, 2439.4, .2408467, .38709927, .330103, 3.70),
    ("Venus", 6051.8, 6051.8, .61519726, .72333566, 4.86731, 8.87),
    ("Erde", 6378.1366, 6371.0084, 1.0000174, 1.0, 5.97217, 9.80),
    ("Mars", 3396.19, 3389.5, 1.8808476, 1.52371034, .641691, 3.71),
    ("Jupiter", 71492, 69911, 11.862615, 5.202887, 1898.125, 24.79),
    ("Neptun", 24764, 24622, 164.79132, 30.06992276, 102.4092, 11.15),
)


def references(settings=DEFAULTS):
    """Die Anzeigeeinheiten ändern weder Teq noch die tatsächlichen Bahndaten."""
    mean = (settings.earth_km, settings.jupiter_km) == ARCHIVE
    units = {"Erde": settings.earth_km, "Jupiter": settings.jupiter_km}
    result = []
    for name,equatorial,average,years,au,mass,g in _PLANETS:
        radius = units.get(name, average if mean else equatorial)
        teq = _TEFF_K * sqrt(_SOLAR_RADIUS_M / (2 * au * _AU_M))
        # Erde und Jupiter definieren die nominalen Einheiten. Die übrigen
        # Massenanteile in MJ beruhen wie bisher auf den JPL-Massen in kg.
        mass_j = 1 / settings.mass_factor if name == "Erde" else mass / 1898.125
        mass_e = 1.0 if name == "Erde" else mass_j * settings.mass_factor
        result.append(Reference(name, radius/settings.earth_km, years*365.25, teq,
                                radius/settings.jupiter_km, mass_j, mass_e,
                                log10(g*100), teq * 2**.25))
    return tuple(result)


SOLAR = references()
