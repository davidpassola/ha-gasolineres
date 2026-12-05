"""Client for the public fuel-station CSV."""
from __future__ import annotations

import csv
import io
import re
import unicodedata
from typing import Any

from aiohttp import ClientSession

from .const import DATA_ATTRIBUTION, DATA_URL


def normalize(value: str) -> str:
    """Normalize text for accent-insensitive searches."""
    return "".join(
        c
        for c in unicodedata.normalize("NFKD", value.casefold())
        if not unicodedata.combining(c)
    )


async def async_get_stations(session: ClientSession) -> list[dict[str, Any]]:
    """Download and normalize all stations from the public CSV."""
    async with session.get(DATA_URL, timeout=30) as response:
        response.raise_for_status()
        content = await response.text(encoding="utf-8-sig")

    lines = content.splitlines()
    comment_lines = [line.lstrip("# ").strip() for line in lines if line.startswith("#")]
    csv_lines = [line for line in lines if line.strip() and not line.startswith("#")]
    if not csv_lines:
        raise ValueError("The fuel-station CSV is empty or has no header")

    reader = csv.DictReader(io.StringIO("\n".join(csv_lines)))
    required_columns = {"id_ministerio", "rotulo", "direccion", "municipio", "provincia"}
    if not required_columns.issubset(reader.fieldnames or set()):
        raise ValueError("The fuel-station CSV has an unexpected format")

    updated = None
    for comment in comment_lines:
        match = re.search(r"actualizad[oa]?\s*[:=]?\s*(.+)", comment, re.IGNORECASE)
        if match:
            updated = match.group(1).strip()
            break

    stations: list[dict[str, Any]] = []
    for row in reader:
        station_id = (row.get("id_ministerio") or "").strip()
        if not station_id:
            continue
        stations.append(
            {
                "IDEESS": station_id,
                "Rótulo": (row.get("rotulo") or "").strip(),
                "Dirección": (row.get("direccion") or "").strip(),
                "Municipio": (row.get("municipio") or "").strip(),
                "Provincia": (row.get("provincia") or "").strip(),
                "Precio Gasoleo A": (row.get("gasoleo_a_eur_l") or "").strip(),
                "Precio Gasolina 95": (row.get("gasolina_95_eur_l") or "").strip(),
                "_data_updated": updated,
                "_data_attribution": DATA_ATTRIBUTION,
            }
        )
    if not stations:
        raise ValueError("The fuel-station CSV contains no valid stations")
    return stations


async def async_search_stations(
    session: ClientSession, query: str, limit: int = 100
) -> list[dict[str, Any]]:
    """Search stations by brand, address, municipality or province."""
    terms = normalize(query).split()
    if not terms:
        return []
    matches = []
    for station in await async_get_stations(session):
        haystack = normalize(
            " ".join(
                str(station.get(key, ""))
                for key in ("Rótulo", "Dirección", "Municipio", "Provincia")
            )
        )
        if all(term in haystack for term in terms):
            matches.append(station)
            if len(matches) >= limit:
                break
    return matches


def station_label(station: dict[str, Any]) -> str:
    """Build a readable station label."""
    return " · ".join(
        filter(
            None,
            (
                str(station.get("Rótulo", "")).strip(),
                str(station.get("Dirección", "")).strip(),
                str(station.get("Municipio", "")).strip(),
                str(station.get("Provincia", "")).strip(),
            ),
        )
    )
