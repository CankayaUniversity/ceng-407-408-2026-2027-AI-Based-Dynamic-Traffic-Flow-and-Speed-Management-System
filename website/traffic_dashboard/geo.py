"""Coordinate handling for the SUMO network.

The .net.xml carries no projection (<location projParameter="!">). sumo-eskisehir-road/src/build_network.py
builds it with `--offset.disable-normalization` and states that the coordinates are UTM zone 36 (the source
map's). We therefore convert with UTM 36N (EPSG:32636) -> WGS84, and only after a plausibility check that the
result falls inside Türkiye. If the check fails, or ESKISEHIR_NET_CRS=local is set, the map falls back to a
local-coordinate view with no basemap.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

import numpy as np

ASSUMED_UTM_ZONE = 36
ASSUMED_CRS_LABEL = "UTM zone 36N (EPSG:32636)"
TURKIYE_BBOX = (25.0, 35.0, 45.5, 42.5)   # lon_min, lat_min, lon_max, lat_max


def utm_to_lonlat(x, y, zone: int = ASSUMED_UTM_ZONE, northern: bool = True):
    """Inverse transverse Mercator (Krüger series, WGS84). Accuracy well below 1 m inside the zone."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    a, f, k0 = 6378137.0, 1 / 298.257223563, 0.9996
    n = f / (2 - f)
    big_a = a / (1 + n) * (1 + n**2 / 4 + n**4 / 64)
    beta = (n / 2 - 2 / 3 * n**2 + 37 / 96 * n**3, n**2 / 48 + n**3 / 15, 17 / 480 * n**3)
    delta = (2 * n - 2 / 3 * n**2 - 2 * n**3, 7 / 3 * n**2 - 8 / 5 * n**3, 56 / 15 * n**3)
    xi = (y - (0.0 if northern else 10_000_000.0)) / (k0 * big_a)
    eta = (x - 500_000.0) / (k0 * big_a)
    xi_p, eta_p = xi.copy(), eta.copy()
    for j, b in enumerate(beta, start=1):
        xi_p -= b * np.sin(2 * j * xi) * np.cosh(2 * j * eta)
        eta_p -= b * np.cos(2 * j * xi) * np.sinh(2 * j * eta)
    chi = np.arcsin(np.sin(xi_p) / np.cosh(eta_p))
    lat = chi.copy()
    for j, d in enumerate(delta, start=1):
        lat += d * np.sin(2 * j * chi)
    lon0 = np.radians(zone * 6 - 183)
    lon = lon0 + np.arctan2(np.sinh(eta_p), np.cos(xi_p))
    return np.degrees(lon), np.degrees(lat)


@dataclass(frozen=True)
class Georef:
    mode: str            # "geo" (lon/lat on a basemap) or "local" (metres, no basemap)
    note: str
    origin: tuple[float, float] = (0.0, 0.0)   # local mode: subtracted from x/y for numeric stability

    def convert(self, x, y):
        if self.mode == "geo":
            return utm_to_lonlat(x, y)
        return np.asarray(x, float) - self.origin[0], np.asarray(y, float) - self.origin[1]


def detect_georef(location: dict) -> Georef:
    bounds = [float(v) for v in location.get("convBoundary", "0,0,0,0").split(",")]
    origin = (bounds[0], bounds[1])
    proj = location.get("projParameter", "!")
    if os.environ.get("ESKISEHIR_NET_CRS", "").lower() == "local":
        return Georef("local", "Local SUMO coordinates (forced by ESKISEHIR_NET_CRS=local); no basemap.", origin)
    if "+proj=utm" in proj and "+zone=36" in proj and "+datum=WGS84" in proj:
        return Georef("geo", "WGS84 / UTM zone 36N from the SUMO network.", origin)
    if proj and proj != "!":
        note = f"The network has its own projection ({proj}); it is not interpreted here, so a local view is shown."
        return Georef("local", note, origin)
    lon, lat = utm_to_lonlat([bounds[0], bounds[2]], [bounds[1], bounds[3]])
    lo_min, la_min, lo_max, la_max = TURKIYE_BBOX
    if np.all((lon >= lo_min) & (lon <= lo_max) & (lat >= la_min) & (lat <= la_max)):
        return Georef("geo", (f"Coordinates converted from {ASSUMED_CRS_LABEL}. The .net.xml has no projection "
                              "string; the zone is taken from sumo-eskisehir-road/src/build_network.py."), origin)
    return Georef("local", "No usable geo-reference; drawn in local SUMO coordinates (metres), no basemap.", origin)


def polyline_lengths(xy: np.ndarray) -> np.ndarray:
    """Cumulative distance (m) along a projected polyline."""
    if len(xy) == 0:
        return np.array([])
    d = np.hypot(np.diff(xy[:, 0]), np.diff(xy[:, 1]))
    return np.concatenate([[0.0], np.cumsum(d)])
