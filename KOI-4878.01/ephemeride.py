"""Vorgaben der Q1–Q16-KOI-Lösung. Keine Anpassung an die hier gemessenen Tiefen."""

T0, PERIOD, DURATION = 144.707, 449.01499, 12.58  # BKJD, Tage, Stunden
CENTERS = tuple(T0 + PERIOD * i for i in range(4))
EVENTS = (1, 6, 11)
