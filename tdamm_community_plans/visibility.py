"""Stage 1 zero-dependency spherical-astronomy ephemeris & airmass observability checks.

Computes Sun altitude (nautical/astronomical twilight), target Alt/Az, Kasten-Young
airmass, continuous observable duration below ``max_airmass``, and J2000 Galactic
latitude directly from ``(ra_deg, dec_deg, event_time_utc)`` and observatory site
coordinates so trigger gates can run in milliseconds without requiring a MILP solver.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

OBSERVATORIES: dict[str, dict[str, float | str]] = {
    "rubin": {
        "name": "Vera C. Rubin Observatory (Cerro Pachon)",
        "lat_deg": -30.2446,
        "lon_deg": -70.7494,
        "elevation_m": 2647.0,
    },
    "ztf": {
        "name": "Palomar Observatory (P48)",
        "lat_deg": 33.3563,
        "lon_deg": -116.8650,
        "elevation_m": 1712.0,
    },
    "winter": {
        "name": "Palomar Observatory (1m WINTER)",
        "lat_deg": 33.3563,
        "lon_deg": -116.8650,
        "elevation_m": 1712.0,
    },
    "sedm": {
        "name": "Palomar Observatory (P60 SEDM)",
        "lat_deg": 33.3563,
        "lon_deg": -116.8650,
        "elevation_m": 1712.0,
    },
    "soar-ghts": {
        "name": "SOAR Telescope (Cerro Pachon)",
        "lat_deg": -30.2379,
        "lon_deg": -70.7336,
        "elevation_m": 2713.0,
    },
}


@dataclass
class VisibilityAssessment:
    """Result of Stage 1 ground-site observability evaluation."""

    site: str
    min_airmass: float | None
    best_time_utc: str | None
    observable_duration_minutes: float
    first_observable_hours: float | None
    galactic_latitude_deg: float
    twilight_deg: float
    window_hours: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "site": self.site,
            "min_airmass": round(self.min_airmass, 3) if self.min_airmass is not None else None,
            "best_time_utc": self.best_time_utc,
            "observable_duration_minutes": round(self.observable_duration_minutes, 1),
            "first_observable_hours": (
                round(self.first_observable_hours, 2)
                if self.first_observable_hours is not None
                else None
            ),
            "galactic_latitude_deg": round(self.galactic_latitude_deg, 2),
            "twilight_deg": self.twilight_deg,
            "window_hours": self.window_hours,
        }


def parse_utc(value: str | datetime) -> datetime:
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc) if value.tzinfo else value.replace(tzinfo=timezone.utc)
    cleaned = value.strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    dt = datetime.fromisoformat(cleaned)
    return dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def julian_date(dt_utc: datetime) -> float:
    """UTC datetime to Julian Date."""
    unix_epoch_jd = 2440587.5
    return unix_epoch_jd + dt_utc.timestamp() / 86400.0


def gmst_deg(dt_utc: datetime) -> float:
    """Greenwich Mean Sidereal Time in degrees (USNO approximation, <0.1s error)."""
    jd = julian_date(dt_utc)
    d = jd - 2451545.0
    gmst = 280.46061837 + 360.98564736629 * d
    return gmst % 360.0


def solar_ra_dec_deg(dt_utc: datetime) -> tuple[float, float]:
    """Low-precision geocentric solar (RA, Dec) in degrees (~0.01 deg accuracy)."""
    d = julian_date(dt_utc) - 2451545.0
    g = math.radians((357.529 + 0.98560028 * d) % 360.0)
    q = (280.459 + 0.98564736 * d) % 360.0
    lam = math.radians((q + 1.915 * math.sin(g) + 0.020 * math.sin(2.0 * g)) % 360.0)
    eps = math.radians(23.439 - 0.00000036 * d)
    ra = math.degrees(math.atan2(math.cos(eps) * math.sin(lam), math.cos(lam))) % 360.0
    dec = math.degrees(math.asin(math.sin(eps) * math.sin(lam)))
    return ra, dec


def equatorial_to_galactic_lat_deg(ra_deg: float, dec_deg: float) -> float:
    """Convert J2000 equatorial (RA, Dec) in degrees to Galactic latitude b (degrees)."""
    # IAU J2000 North Galactic Pole: RA_NGP = 192.85948 deg, Dec_NGP = +27.12825 deg
    ra = math.radians(ra_deg)
    dec = math.radians(dec_deg)
    ra_ngp = math.radians(192.85948)
    dec_ngp = math.radians(27.12825)
    sin_b = math.sin(dec) * math.sin(dec_ngp) + math.cos(dec) * math.cos(dec_ngp) * math.cos(
        ra - ra_ngp
    )
    sin_b = max(-1.0, min(1.0, sin_b))
    return math.degrees(math.asin(sin_b))


def altitude_deg(
    ra_deg: float,
    dec_deg: float,
    dt_utc: datetime,
    lat_deg: float,
    lon_deg: float,
) -> float:
    """Apparent geometric altitude in degrees above horizon."""
    lst = (gmst_deg(dt_utc) + lon_deg) % 360.0
    ha = math.radians((lst - ra_deg + 180.0) % 360.0 - 180.0)
    dec = math.radians(dec_deg)
    lat = math.radians(lat_deg)
    sin_alt = math.sin(dec) * math.sin(lat) + math.cos(dec) * math.cos(lat) * math.cos(ha)
    sin_alt = max(-1.0, min(1.0, sin_alt))
    return math.degrees(math.asin(sin_alt))


def kasten_young_airmass(alt_deg: float) -> float | None:
    """Kasten & Young (1989) airmass formula; returns None below horizon."""
    if alt_deg <= 0.0:
        return None
    z_deg = 90.0 - alt_deg
    denom = math.cos(math.radians(z_deg)) + 0.50572 * ((96.07995 - z_deg) ** -1.6364)
    return 1.0 / denom


def assess_point_observability(
    ra_deg: float,
    dec_deg: float,
    event_time_utc: str | datetime,
    *,
    site: str = "rubin",
    lat_deg: float | None = None,
    lon_deg: float | None = None,
    max_airmass: float = 2.0,
    twilight_deg: float = -12.0,
    window_hours: float = 24.0,
    step_minutes: int = 5,
) -> VisibilityAssessment:
    """Assess night-time airmass and observable window for a point target from a ground site."""
    if lat_deg is None or lon_deg is None:
        preset = OBSERVATORIES.get(site, OBSERVATORIES["rubin"])
        lat_deg = float(preset["lat_deg"])
        lon_deg = float(preset["lon_deg"])

    t0 = parse_utc(event_time_utc)
    n_steps = max(1, int(round((window_hours * 60.0) / step_minutes)))
    b_gal = equatorial_to_galactic_lat_deg(ra_deg, dec_deg)

    min_am: float | None = None
    best_t: datetime | None = None
    first_obs_hr: float | None = None
    longest_run_steps = 0
    current_run_steps = 0

    for idx in range(n_steps + 1):
        dt = t0 + timedelta(minutes=idx * step_minutes)
        sun_ra, sun_dec = solar_ra_dec_deg(dt)
        sun_alt = altitude_deg(sun_ra, sun_dec, dt, lat_deg, lon_deg)
        if sun_alt > twilight_deg:
            current_run_steps = 0
            continue

        alt = altitude_deg(ra_deg, dec_deg, dt, lat_deg, lon_deg)
        am = kasten_young_airmass(alt)
        if am is not None and (min_am is None or am < min_am):
            min_am = am
            best_t = dt

        if am is not None and am < max_airmass:
            if first_obs_hr is None:
                first_obs_hr = (idx * step_minutes) / 60.0
            current_run_steps += 1
            if current_run_steps > longest_run_steps:
                longest_run_steps = current_run_steps
        else:
            current_run_steps = 0

    obs_minutes = float(longest_run_steps * step_minutes)
    return VisibilityAssessment(
        site=site,
        min_airmass=min_am,
        best_time_utc=best_t.isoformat().replace("+00:00", "Z") if best_t else None,
        observable_duration_minutes=obs_minutes,
        first_observable_hours=first_obs_hr,
        galactic_latitude_deg=b_gal,
        twilight_deg=twilight_deg,
        window_hours=window_hours,
    )
