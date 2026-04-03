import hashlib

import httpx

from app.config import settings


def _fallback_coordinates(address: str) -> tuple[float, float]:
    digest = hashlib.sha256(address.strip().lower().encode("utf-8")).hexdigest()
    lat_seed = int(digest[:8], 16) / 0xFFFFFFFF
    lng_seed = int(digest[8:16], 16) / 0xFFFFFFFF
    latitude = 8.0 + (lat_seed * 45.0)
    longitude = 68.0 + (lng_seed * 27.0)
    return round(latitude, 6), round(longitude, 6)


async def geocode_address(address: str) -> tuple[float, float, str, str]:
    if not settings.opencage_api_key:
        latitude, longitude = _fallback_coordinates(address)
        return latitude, longitude, "fallback", "Approximate local dev coordinates"

    params = {
        "q": address,
        "key": settings.opencage_api_key,
        "limit": 1,
        "language": "en",
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(settings.opencage_base_url, params=params)
            response.raise_for_status()
            payload = response.json()
    except httpx.HTTPError:
        latitude, longitude = _fallback_coordinates(address)
        return latitude, longitude, "fallback", "Approximate local dev coordinates"

    results = payload.get("results", [])
    if not results:
        latitude, longitude = _fallback_coordinates(address)
        return latitude, longitude, "fallback", "Approximate local dev coordinates"

    result = results[0]
    geometry = result.get("geometry", {})
    label = result.get("formatted", address)
    return (
        float(geometry.get("lat", 0.0)),
        float(geometry.get("lng", 0.0)),
        "opencage",
        label,
    )
