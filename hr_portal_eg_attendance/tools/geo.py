"""Pure geographic helpers of the geofence check (no ORM)."""

import math

EARTH_RADIUS_M = 6371008.8
MAX_POSITION_AGE_MS = 120_000  # position older than this -> stale_position
MAX_FUTURE_SKEW_MS = (
    60_000  # position newer than this ahead of the server -> invalid_timestamp
)


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in metres between two points given in decimal degrees."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    )
    return 2 * EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(a)))
