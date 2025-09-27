"""Custom integration to integrate hass_indevolt with Home Assistant.

For more details about this integration, please refer to
https://github.com/Syntoxr/hass-indevolt
"""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_IP_ADDRESS, CONF_PASSWORD, CONF_USERNAME, Platform
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.loader import async_get_loaded_integration

from .api import IndevoltApiClient
from .const import CONF_ZERO_EXPORT, DOMAIN, LOGGER as _LOGGER
from .coordinator import IndevoltDataUpdateCoordinator
from .data import IndevoltData
from .power_adjustment_manager import PowerAdjustmentManager

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .data import IndevoltConfigEntry

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.SENSOR,
    Platform.SWITCH,
]


# https://developers.home-assistant.io/docs/config_entries_index/#setting-up-an-entry
async def async_setup_entry(
    hass: HomeAssistant,
    entry: IndevoltConfigEntry,
) -> bool:
    """Set up this integration using UI."""
    coordinator = IndevoltDataUpdateCoordinator(
        hass=hass,
        logger=_LOGGER,
        name=DOMAIN,
        update_interval=timedelta(seconds=10),
    )
    entry.runtime_data = IndevoltData(
        client=IndevoltApiClient(
            username=entry.data[CONF_USERNAME],
            password=entry.data[CONF_PASSWORD],
            ip_address=entry.data[CONF_IP_ADDRESS],
            session=async_get_clientsession(hass),
        ),
        integration=async_get_loaded_integration(hass, entry.domain),
        coordinator=coordinator,
        cleanups=[],
    )

    # https://developers.home-assistant.io/docs/integration_fetching_data#coordinated-single-api-poll-for-data-for-all-entities
    await coordinator.async_config_entry_first_refresh()

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))

    if entry.data[CONF_ZERO_EXPORT] is True:
        adjustment_manager = PowerAdjustmentManager(
            hass,
            entry,
            coordinator,
        )
        entry.runtime_data.cleanups.append(await adjustment_manager.setup())

    return True


async def async_unload_entry(
    hass: HomeAssistant,
    entry: IndevoltConfigEntry,
) -> bool:
    """Handle removal of an entry."""
    for cleanup in entry.runtime_data.cleanups:
        cleanup()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_reload_entry(
    hass: HomeAssistant,
    entry: IndevoltConfigEntry,
) -> None:
    """Reload config entry."""
    for cleanup in entry.runtime_data.cleanups:
        cleanup()
    await hass.config_entries.async_reload(entry.entry_id)


async def async_migrate_entry(hass, config_entry: ConfigEntry):
    """Migrate old entry."""
    _LOGGER.debug(
        "Migrating configuration from version %s.%s",
        config_entry.version,
        config_entry.minor_version,
    )

    if config_entry.version > 2:
        # This means the user has downgraded from a future version
        return False

    if config_entry.version == 1:  # coming from version 1
        new_data = {**config_entry.data}
        new_data[CONF_ZERO_EXPORT] = False

        hass.config_entries.async_update_entry(config_entry, data=new_data, version=2)

    _LOGGER.debug(
        "Migration to configuration version %s.%s successful",
        config_entry.version,
        config_entry.minor_version,
    )

    return True
