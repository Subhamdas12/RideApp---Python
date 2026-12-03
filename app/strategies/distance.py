"""Road distance between two points, from the public OSRM routing service."""

from collections.abc import Sequence

import httpx

from app.exceptions import ExternalServiceException

OSRM_API_BASE_URL = "https://router.project-osrm.org/route/v1/driving/"

_client = httpx.Client(timeout=10.0, headers={"User-Agent": "RideApp/1.0"})


def calculate_distance_km(src: Sequence[float], dest: Sequence[float]) -> float:
    """src and dest are [longitude, latitude]."""
    url = f"{OSRM_API_BASE_URL}{src[0]},{src[1]};{dest[0]},{dest[1]}"
    try:
        response = _client.get(url, params={"overview": "false"})
        response.raise_for_status()
        return response.json()["routes"][0]["distance"] / 1000
    except Exception as exc:
        raise ExternalServiceException(f"Error getting data from OSRM: {exc}") from exc
