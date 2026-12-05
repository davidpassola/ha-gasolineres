"""Fuel price sensors."""
from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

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
from .const import DOMAIN, FUEL_FIELDS

_LOGGER = logging.getLogger(__name__)

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities) -> None:
    """Set up sensors from a config entry."""
    session = async_get_clientsession(hass)
    async def async_update_data() -> dict[str, dict[str, Any]]:
        stations = await async_get_stations(session)
        return {str(item["IDEESS"]): item for item in stations}
    coordinator = DataUpdateCoordinator(
        hass, _LOGGER, name=DOMAIN, update_method=async_update_data,
        update_interval=timedelta(minutes=30),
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
        """Only report available when the station is in the latest API response."""
        return super().available and str(self._config["station_id"]) in self.coordinator.data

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
        """Expose station details."""
        return {
            "ideess": self._config["station_id"],
            "adreça": self._config.get("station_address"),
            "municipi": self._config.get("municipality"),
            "carburant": FUEL_FIELDS[self._config["fuel"]].removeprefix("Precio "),
        }
