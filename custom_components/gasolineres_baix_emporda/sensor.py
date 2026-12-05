"""Sensors for the Gasolineres Baix Empordà integration."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import aiohttp
import voluptuous as vol
import yaml
from homeassistant.components.sensor import (
    PLATFORM_SCHEMA,
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.const import CONF_NAME, CURRENCY_EURO
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity,
    DataUpdateCoordinator,
    UpdateFailed,
)

from .const import (
    API_URL,
    DEFAULT_STATIONS_FILE,
    DOMAIN,
    FUEL_FIELDS,
    UPDATE_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)
CONF_STATIONS_FILE = "stations_file"
CONF_SENSORS = "sensors"
CONF_STATION_ID = "station_id"
CONF_FUEL = "fuel"

SENSOR_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_NAME): cv.string,
        vol.Required("station_name"): cv.string,
        vol.Required(CONF_STATION_ID): vol.Any(cv.string, vol.Coerce(str)),
        vol.Required(CONF_FUEL): vol.In(FUEL_FIELDS),
    }
)

PLATFORM_SCHEMA = PLATFORM_SCHEMA.extend(
    {
        vol.Optional(
            CONF_STATIONS_FILE, default=DEFAULT_STATIONS_FILE
        ): cv.string,
    }
)


def _parse_price(value: Any) -> float | None:
    """Convert the Spanish decimal representation to a float."""
    if value in (None, ""):
        return None
    try:
        return float(str(value).strip().replace(",", "."))
    except ValueError as err:
        raise UpdateFailed(f"Invalid price received: {value!r}") from err


class GasolineresCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetch the official list and expose only configured station/fuel pairs."""

    def __init__(
        self,
        hass: HomeAssistant,
        station_sensors: list[dict[str, str]],
    ) -> None:
        self.station_sensors = station_sensors
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )

    async def _async_update_data(self) -> dict[str, Any]:
        """Retrieve current prices from the MITECO public REST service."""
        session = async_get_clientsession(self.hass)
        try:
            async with session.get(
                API_URL, timeout=aiohttp.ClientTimeout(total=30)
            ) as response:
                response.raise_for_status()
                payload = await response.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise UpdateFailed(f"Could not retrieve fuel prices: {err}") from err

        if not isinstance(payload, dict):
            raise UpdateFailed("Unexpected response from the fuel-price service")

        stations = payload.get("ListaEESSPrecio", [])
        if not isinstance(stations, list):
            raise UpdateFailed("Unexpected response from the fuel-price service")

        configured_ids = {item[CONF_STATION_ID] for item in self.station_sensors}
        result: dict[str, Any] = {
            "_source_updated_at": payload.get("Fecha"),
            "_found_stations": set(),
        }

        for station in stations:
            station_id = str(station.get("IDEESS", "")).strip()
            if station_id not in configured_ids:
                continue

            result["_found_stations"].add(station_id)
            for fuel, api_field in FUEL_FIELDS.items():
                result[f"{station_id}_{fuel}"] = _parse_price(
                    station.get(api_field)
                )

        missing = configured_ids - result["_found_stations"]
        if missing:
            _LOGGER.warning(
                "Stations not present in the official response: %s",
                ", ".join(sorted(missing)),
            )
        return result


async def async_setup_platform(
    hass: HomeAssistant,
    config: dict[str, Any],
    async_add_entities: AddEntitiesCallback,
    discovery_info: dict[str, Any] | None = None,
) -> None:
    """Set up configured fuel-price sensors from stations.yaml."""
    stations_file = Path(config[CONF_STATIONS_FILE])
    try:
        raw_config = await hass.async_add_executor_job(
            stations_file.read_text, "utf-8"
        )
        parsed = yaml.safe_load(raw_config) or {}
        sensor_configs = parsed.get(CONF_SENSORS, [])
        if not isinstance(sensor_configs, list) or not sensor_configs:
            raise ValueError("'sensors' must be a non-empty list")
        sensors = [SENSOR_SCHEMA(item) for item in sensor_configs]
    except (OSError, yaml.YAMLError, vol.Invalid, AttributeError, ValueError) as err:
        _LOGGER.error("Unable to read %s: %s", stations_file, err)
        return

    coordinator = GasolineresCoordinator(hass, sensors)
    await coordinator.async_refresh()

    entities = [
        FuelPriceSensor(coordinator, item)
        for item in sensors
    ]
    async_add_entities(entities)


class FuelPriceSensor(CoordinatorEntity[GasolineresCoordinator], SensorEntity):
    """Representation of one station and one fuel type."""

    entity_description = SensorEntityDescription(
        key="fuel_price",
        native_unit_of_measurement=f"{CURRENCY_EURO}/L",
        icon="mdi:gas-station",
        suggested_display_precision=3,
    )

    def __init__(
        self,
        coordinator: GasolineresCoordinator,
        sensor_config: dict[str, str],
    ) -> None:
        super().__init__(coordinator)
        self._station_id = sensor_config[CONF_STATION_ID]
        self._fuel = sensor_config[CONF_FUEL]
        self._attr_name = sensor_config[CONF_NAME]
        self._attr_unique_id = f"{self._station_id}_{self._fuel}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, self._station_id)},
            name=sensor_config["station_name"],
            manufacturer="MITECO",
            model=f"Estació de servei {self._station_id}",
        )

    @property
    def native_value(self) -> float | None:
        """Return the latest price in euros per litre."""
        data = self.coordinator.data or {}
        return data.get(f"{self._station_id}_{self._fuel}")

    @property
    def available(self) -> bool:
        """Only report available when the station was returned successfully."""
        return (
            super().available
            and self._station_id
            in self.coordinator.data.get("_found_stations", set())
        )

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Expose the official station ID and source timestamp."""
        data = self.coordinator.data or {}
        return {
            "station_id": self._station_id,
            "fuel": self._fuel,
            "source_updated_at": data.get("_source_updated_at"),
        }
