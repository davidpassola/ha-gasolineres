"""Fuel price sensors."""
from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

import aiohttp
from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CURRENCY_EURO
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
    DataUpdateCoordinator,
)

from .api import async_get_stations
from .config_flow import CONF_SENSORS
from .const import DATA_ATTRIBUTION, DATA_URL_INFO, DOMAIN, FUEL_FIELDS, FUEL_LABELS

_LOGGER = logging.getLogger(__name__)
UPDATE_INTERVAL = timedelta(hours=1)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities) -> None:
    """Set up sensors from a config entry."""
    session = async_get_clientsession(hass)
    last_good_data: dict[str, dict[str, Any]] = {}

    async def async_update_data() -> dict[str, dict[str, Any]]:
        """Fetch current data, keeping the previous snapshot on temporary failures."""
        try:
            stations = await async_get_stations(session)
            data = {str(item["IDEESS"]): item for item in stations}
            for station in data.values():
                station["_data_stale"] = False
            last_good_data.clear()
            last_good_data.update(data)
            return data
        except (aiohttp.ClientError, OSError, TimeoutError, ValueError):
            if last_good_data:
                _LOGGER.exception(
                    "Unable to refresh fuel prices; keeping the last successful CSV snapshot"
                )
                for station in last_good_data.values():
                    station["_data_stale"] = True
                return last_good_data.copy()
            raise

    coordinator = DataUpdateCoordinator(
        hass,
        _LOGGER,
        name=DOMAIN,
        update_method=async_update_data,
        update_interval=UPDATE_INTERVAL,
    )
    await coordinator.async_config_entry_first_refresh()
    sensors = entry.options.get(CONF_SENSORS, entry.data.get(CONF_SENSORS, []))
    async_add_entities(FuelPriceSensor(coordinator, item) for item in sensors)


class FuelPriceSensor(CoordinatorEntity, SensorEntity):
    """Represent a fuel price at a station."""

    _attr_native_unit_of_measurement = f"{CURRENCY_EURO}/L"
    _attr_suggested_display_precision = 3

    def __init__(self, coordinator: DataUpdateCoordinator, config: dict[str, Any]) -> None:
        super().__init__(coordinator)
        self._config = config
        station_id = str(config["station_id"])
        fuel = config["fuel"]
        self._attr_unique_id = f"{station_id}_{fuel}"
        self._attr_name = config["name"]
        self._attr_device_info = {
            "identifiers": {(DOMAIN, station_id)},
            "name": config.get("station_name") or config["name"],
            "manufacturer": config.get("station_name"),
            "model": "Estació de servei",
        }

    @property
    def available(self) -> bool:
        """Keep the last known price available during temporary source outages."""
        return str(self._config["station_id"]) in self.coordinator.data

    @property
    def native_value(self) -> float | None:
        """Return the latest price in euros per litre."""
        station = self.coordinator.data.get(str(self._config["station_id"]), {})
        raw = str(station.get(FUEL_FIELDS[self._config["fuel"]], "")).strip()
        if not raw:
            return None
        try:
            return float(raw.replace(",", "."))
        except ValueError:
            return None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose station details and data provenance."""
        station = self.coordinator.data.get(str(self._config["station_id"]), {})
        return {
            "ideess": self._config["station_id"],
            "adreça": self._config.get("station_address"),
            "municipi": self._config.get("municipality"),
            "carburant": FUEL_LABELS[self._config["fuel"]],
            "dades_actualitzades": station.get("_data_updated"),
            "dades_antigues": station.get("_data_stale", False),
            "font": DATA_ATTRIBUTION,
            "font_url": DATA_URL_INFO,
            "llicencia": "CC BY 4.0",
        }
