"""Suchrunden auf getrennten Arbeitskopien. Die Zeitachse bleibt unverändert."""
from dataclasses import replace
from hashlib import sha256

import numpy as np

from lichtkurve.globaltest import SEED, load_csv
from lichtkurve.suche import bls_mask

MAX_ROUNDS = 5
DEFAULT_ROUNDS = 3
PADDING_H = .5


def remaining(data, ppm, peak):
    """Das Fenster jedes Umlaufs aus Suche und lokaler Nachmessung nehmen."""
    dt = (data.time - peak.epoch + peak.period/2) % peak.period - peak.period/2
    mask = abs(dt * 24) <= peak.hours/2 + PADDING_H
    # Nur die Arbeitskopie markieren. Vorhandene Qualitätsbits beibehalten.
    quality = np.where(mask & (data.quality == 0), 1, data.quality)
    return replace(data, quality=quality), np.where(mask, np.nan, ppm)


def search_input(data, ppm):
    t = data.time[bls_mask(data, ppm)]
    span = float(np.ptp(t)) if len(t) else 0.
    return len(t), span, (.5, min(735., span/2))


def fingerprint(data, ppm):
    """Schlüssel aus allen für Suche und Kontrollen wirksamen Messwerten."""
    digest = sha256(str(data.kic).encode())
    valid = bls_mask(data, ppm)
    for array in (data.time, data.quarter, ppm):
        digest.update(np.asarray(array[valid], dtype="<f8").tobytes())
    return digest.hexdigest()


# Zuordnung der geprüften Referenzrechnungen aus kontrollen.py.
PRESETS = {
    "11442793-1": (
        "85fa3520f8650ebb5e326ae0a0beef3f74b5a80d1b1b5a4bdb5fc885bb519108",
        "f23e07f351d86829f51e2a8091265602616df228bf5cbfa03e01beebd5ce75dc"),
    "11442793-2": (
        "ec9becfe5e19557006bc542d10de06c45e0150190f7ca5bf3c9b632f210ec301",
        "363ba6ce6c40747a8f61a68f5695d0f9db09d5a243ac01f59a1193cffca4dc4d"),
    "11442793-3": (
        "4a2391f22490c58bf34b99577eb88f42e5076ddacddeda12d8cf5aee53f2dc78",
        "15755789f235917c2a23f2ebda489e9dd1a4eaf024794b261998dc2e9364f123"),
    "11804437-2": (
        "b19ec738e82b2a99e4d024be8ff133f694dd9beb5ee56af996b4f1518bc7770c",
        "3ba4396a201073fd4cc12674161c28107cdaf03c372a83d896a7815b0c287deb"),
    "11804437-3": (
        "2275006ff9a2e52a135e062a5284b2e601d3bd380df85a49e44ccb0b97e12bca",
        "f5927fa8ae3f2bcfca4567e122eaf1f6e5ea0a5764025b7767cc3fe57fcef568"),
    "11904151-1": (
        "a222c7fced3f7eeafdfe4b8e4e089a85cd54b514bfe0f5230e8b7d11d876aac9",
        "b17566ade91dc17482975061fb22ae578fc0d06fd8d01e53b43eba5a52af4b3e"),
    "11904151-2": (
        "38869fdb8a92bbbe3d832abca8fcd6fd63099dc24c8b22472dabad510d3d7492",
        "ab8c2575feedac8b0e956af6062dab3b4bd5d1fc069a6d9b52460962f3135e4b"),
    "11904151-3": (
        "c0a6291b8f5a530e2fd938e44c63f4c2b457b355a2658bf3859b3f6c6ded85a0",
        "9e38ae961051abf19089d0830a7a6a6b3aa0975e208331e8058a0301b7db4f43"),
    "8644288-1": (
        "7f9af780b93a431a97c20e9485408a29e1a47b04edcee3b1c2496ab3df26ef8b",
        "aa2adc9ff80da219e15c3ab189b12787b32b413fc31b2288505620def39fb3cb"),
    "8644288-2": (
        "9ad38d2d3c20430d1e79fe8cdaa5b8b95498e7849faa4dbc2ac04a146e8b94f7",
        "48602cdb9a4b98679f7ccd3baba8e25fc52459aa6fff4ec74730afcb83f0dc8a"),
    "8644288-3": (
        "774979f7ffed849806c09b39adfcffadfd7b92167a8333eda88ed95fa1698605",
        "897ff276118c7db52ad7431e3aeca4a4f17b783cbfd1b31e78e1c14970740f8c"),
}


def comparison(folder, data, ppm, bounds, peak, step):
    """Die unveränderte Suche je Runde erneut rechnen, nur ihre Kontrollen übernehmen."""
    key = f"{data.kic}-{step}"
    if folder is None or key not in PRESETS:
        return None
    curve_hash, file_hash = PRESETS[key]
    if fingerprint(data, ppm) != curve_hash:
        return None
    path = folder / "kontrollen" / (key + ".csv")
    try:
        if sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != file_hash:
            return None
        result = load_csv(path)
        if (result.original == peak and (result.lo, result.hi) == bounds
                and result.seed == SEED and result.method == "rotate" and len(result.controls) == 19):
            return result
    except (OSError, ValueError):
        pass
    return None
