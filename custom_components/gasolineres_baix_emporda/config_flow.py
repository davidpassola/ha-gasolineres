"""Config flow for Gasolineres Baix Empordà."""
from __future__ import annotations

import logging
from typing import Any

import aiohttp
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.config_entries import ConfigFlowResult, OptionsFlowWithReload
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import SelectSelector, SelectSelectorConfig

from .api import async_search_stations, station_label
from .const import DOMAIN, FUEL_FIELDS, FUEL_LABELS

CONF_SENSORS = "sensors"
CONF_QUERY = "query"
CONF_STATION = "station"
CONF_FUEL = "fuel"
CONF_SENSOR_NAME = "name"

_LOGGER = logging.getLogger(__name__)


def _fuel_options(station: dict[str, Any]) -> list[dict[str, str]]:
    """Return supported fuels that have a current price."""
    return [
        {
            "label": f"{FUEL_LABELS[key]} ({station[field]} €/l)",
            "value": key,
        }
        for key, field in FUEL_FIELDS.items()
        if str(station.get(field, "")).strip()
    ]


def _station_map(stations: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {str(item["IDEESS"]): item for item in stations}


def _sensor_config(station: dict[str, Any], fuel: str) -> dict[str, str]:
    """Build a persistent sensor configuration."""
    return {
        "station_id": str(station["IDEESS"]),
        "station_name": str(station.get("Rótulo", "")).strip(),
        "station_address": str(station.get("Dirección", "")).strip(),
        "municipality": str(station.get("Municipio", "")).strip(),
        "fuel": fuel,
        "name": (
            f"{FUEL_LABELS[fuel]} {station.get('Rótulo', '').strip()} "
            f"{station.get('Dirección', '').strip()}"
        ).strip(),
    }


class GasolineresConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Set up the integration."""

    VERSION = 1

    def __init__(self) -> None:
        self._matches: dict[str, dict[str, Any]] = {}
        self._selected: dict[str, Any] | None = None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            try:
                matches = await async_search_stations(
                    async_get_clientsession(self.hass), user_input[CONF_QUERY]
                )
            except (aiohttp.ClientError, OSError, TimeoutError, ValueError):
                _LOGGER.exception("Unable to retrieve fuel stations from Gasolina hoy")
                return self.async_show_form(
                    step_id="user",
                    data_schema=vol.Schema({vol.Required(CONF_QUERY): str}),
                    errors={"base": "cannot_connect"},
                )
            if not matches:
                return self.async_show_form(
                    step_id="user",
                    data_schema=vol.Schema({vol.Required(CONF_QUERY): str}),
                    errors={"base": "no_stations"},
                )
            self._matches = _station_map(matches)
            return await self.async_step_station()
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_QUERY): str}),
        )

    async def async_step_station(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            self._selected = self._matches[user_input[CONF_STATION]]
            return await self.async_step_fuel()
        options = [
            {"label": station_label(item), "value": station_id}
            for station_id, item in self._matches.items()
        ]
        return self.async_show_form(
            step_id="station",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_STATION): SelectSelector(
                        SelectSelectorConfig(options=options)
                    )
                }
            ),
        )

    async def async_step_fuel(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        assert self._selected is not None
        if user_input is not None:
            return self.async_create_entry(
                title="Gasolineres Baix Empordà",
                data={
                    CONF_SENSORS: [
                        _sensor_config(self._selected, user_input[CONF_FUEL])
                    ]
                },
            )
        fuels = _fuel_options(self._selected)
        if not fuels:
            return self.async_abort(reason="no_fuels")
        return self.async_show_form(
            step_id="fuel",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_FUEL): SelectSelector(
                        SelectSelectorConfig(options=fuels)
                    )
                }
            ),
        )

    async def async_step_import(self, import_data: dict[str, Any]) -> ConfigFlowResult:
        """Import existing YAML configuration."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title="Gasolineres Baix Empordà",
            data={CONF_SENSORS: import_data.get(CONF_SENSORS, [])},
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> OptionsFlowWithReload:
        return GasolineresOptionsFlow()


class GasolineresOptionsFlow(OptionsFlowWithReload):
    """Manage configured station sensors."""

    def __init__(self) -> None:
        self._matches: dict[str, dict[str, Any]] = {}
        self._selected: dict[str, Any] | None = None

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        return self.async_show_menu(step_id="init", menu_options=["add", "remove"])

    async def async_step_add(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            try:
                matches = await async_search_stations(
                    async_get_clientsession(self.hass), user_input[CONF_QUERY]
                )
            except (aiohttp.ClientError, OSError, TimeoutError, ValueError):
                _LOGGER.exception("Unable to retrieve fuel stations from Gasolina hoy")
                return self.async_show_form(
                    step_id="add",
                    data_schema=vol.Schema({vol.Required(CONF_QUERY): str}),
                    errors={"base": "cannot_connect"},
                )
            if not matches:
                return self.async_show_form(
                    step_id="add",
                    data_schema=vol.Schema({vol.Required(CONF_QUERY): str}),
                    errors={"base": "no_stations"},
                )
            self._matches = _station_map(matches)
            return await self.async_step_add_station()
        return self.async_show_form(
            step_id="add",
            data_schema=vol.Schema({vol.Required(CONF_QUERY): str}),
        )

    async def async_step_add_station(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            self._selected = self._matches[user_input[CONF_STATION]]
            return await self.async_step_add_fuel()
        options = [
            {"label": station_label(item), "value": station_id}
            for station_id, item in self._matches.items()
        ]
        return self.async_show_form(
            step_id="add_station",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_STATION): SelectSelector(
                        SelectSelectorConfig(options=options)
                    )
                }
            ),
        )

    async def async_step_add_fuel(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        assert self._selected is not None
        if user_input is not None:
            fuel = user_input[CONF_FUEL]
            sensors = list(
                self.config_entry.options.get(
                    CONF_SENSORS, self.config_entry.data.get(CONF_SENSORS, [])
                )
            )
            new_sensor = _sensor_config(self._selected, fuel)
            if not any(
                item["station_id"] == new_sensor["station_id"]
                and item["fuel"] == fuel
                for item in sensors
            ):
                sensors.append(new_sensor)
            return self.async_create_entry(title="", data={CONF_SENSORS: sensors})
        fuels = _fuel_options(self._selected)
        if not fuels:
            return self.async_abort(reason="no_fuels")
        return self.async_show_form(
            step_id="add_fuel",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_FUEL): SelectSelector(
                        SelectSelectorConfig(options=fuels)
                    )
                }
            ),
        )

    async def async_step_remove(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        sensors = list(
            self.config_entry.options.get(
                CONF_SENSORS, self.config_entry.data.get(CONF_SENSORS, [])
            )
        )
        if user_input is not None:
            removed = user_input[CONF_SENSOR_NAME]
            sensors = [
                item
                for item in sensors
                if item["station_id"] + "_" + item["fuel"] != removed
            ]
            return self.async_create_entry(title="", data={CONF_SENSORS: sensors})
        if not sensors:
            return self.async_abort(reason="nothing_to_remove")
        options = [
            {
                "label": item["name"],
                "value": item["station_id"] + "_" + item["fuel"],
            }
            for item in sensors
        ]
        return self.async_show_form(
            step_id="remove",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_SENSOR_NAME): SelectSelector(
                        SelectSelectorConfig(options=options)
                    )
                }
            ),
        )
