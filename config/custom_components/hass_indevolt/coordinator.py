"""DataUpdateCoordinator for hass_indevolt."""

from __future__ import annotations

from datetime import timedelta
from logging import Logger
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from ._api_field_mapping import ApiField
from .api import IndevoltApiClientAuthenticationError, IndevoltApiClientError
from .const import LOGGER

if TYPE_CHECKING:
    from .data import IndevoltConfigEntry


# https://developers.home-assistant.io/docs/integration_fetching_data#coordinated-single-api-poll-for-data-for-all-entities
class IndevoltDataUpdateCoordinator(DataUpdateCoordinator):
    """Class to manage fetching data from the API."""

    def __init__(
        self,
        hass: HomeAssistant,
        logger: Logger,
        name: str,
        update_interval: timedelta | None,
    ) -> None:
        """Init the coordinator and create 'last_set_power' property."""
        super().__init__(
            hass=hass,
            logger=LOGGER,
            name=name,
            update_interval=update_interval,
        )
        self.last_set_power: float | None = None

    config_entry: IndevoltConfigEntry

    async def _async_update_data(self) -> Any:
        """Update data via library."""
        try:
            data = await self.config_entry.runtime_data.client.async_get_data()
            if ApiField.AC_OUTPUT_POWER.string_name in data:
                self.last_set_power = data[ApiField.AC_OUTPUT_POWER.string_name]

        except IndevoltApiClientAuthenticationError as exception:
            raise ConfigEntryAuthFailed(exception) from exception
        except IndevoltApiClientError as exception:
            raise UpdateFailed(exception) from exception
        else:
            return data
