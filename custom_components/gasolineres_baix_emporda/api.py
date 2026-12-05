"""Client for the Spanish Ministry fuel price API."""
from __future__ import annotations

import unicodedata
from typing import Any

from aiohttp import ClientSession

from .const import API_URL


def normalize(value: str) -> str:
    """Normalize text for accent-insensitive searches."""
    return "".join(c for c in unicodedata.normalize("NFKD", value.casefold()) if not unicodedata.combining(c))


async def async_get_stations(session: ClientSession) -> list[dict[str, Any]]:
    """Fetch all land fuel stations from the official API."""
    async with session.get(API_URL, timeout=30) as response:
        response.raise_for_status()
        payload = await response.json(content_type=None)
    stations = payload.get("ListaEESSPrecio", []) if isinstance(payload, dict) else []
    return [station for station in stations if station.get("IDEESS")]


async def async_search_stations(session: ClientSession, query: str, limit: int = 100) -> list[dict[str, Any]]:
    """Search stations by brand, address, municipality or province."""
    terms = normalize(query).split()
    if not terms:
        return []
    matches = []
    for station in await async_get_stations(session):
        haystack = normalize(" ".join(str(station.get(k, "")) for k in ("Rótulo", "Dirección", "Municipio", "Provincia", "Localidad")))
        if all(term in haystack for term in terms):
            matches.append(station)
            if len(matches) >= limit:
                break
    return matches


def station_label(station: dict[str, Any]) -> str:
    """Build a readable station label."""
    return " · ".join(filter(None, (str(station.get("Rótulo", "")).strip(), str(station.get("Dirección", "")).strip(), str(station.get("Municipio", "")).strip(), str(station.get("Provincia", "")).strip())))
