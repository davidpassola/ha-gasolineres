"""The Gasolineres Baix Empordà integration."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import yaml
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .const import DEFAULT_STATIONS_FILE, DOMAIN

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.SENSOR]

async def async_setup(hass: HomeAssistant, config: dict[str, Any]) -> bool:
    """Import the previous YAML configuration into a UI config entry."""
    yaml_config = config.get(DOMAIN)
    if not yaml_config or hass.config_entries.async_entries(DOMAIN):
        return True
    stations_file = yaml_config.get("stations_file", DEFAULT_STATIONS_FILE)
    def read_yaml() -> dict[str, Any]:
        relative = stations_file.removeprefix("/config/")
        path = Path(hass.config.path(relative))
        if not path.exists():
            return {}
        with path.open(encoding="utf-8") as file:
            return yaml.safe_load(file) or {}
    try:
        legacy = await hass.async_add_executor_job(read_yaml)
        sensors = legacy.get("sensors", [])
        if sensors:
            hass.async_create_task(hass.config_entries.flow.async_init(
                DOMAIN, context={"source": "import"}, data={"sensors": sensors}
            ))
    except (OSError, yaml.YAMLError) as err:
        _LOGGER.error("Could not migrate legacy station configuration: %s", err)
    return True

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up configured fuel price sensors."""
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True

async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload the integration."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
