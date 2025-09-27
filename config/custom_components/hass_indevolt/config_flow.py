"""Adds config flow for Blueprint."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.const import CONF_IP_ADDRESS, CONF_PASSWORD, CONF_USERNAME
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .api import (
    IndevoltApiClient,
    IndevoltApiClientAuthenticationError,
    IndevoltApiClientCommunicationError,
    IndevoltApiClientError,
)
from .const import CONF_POWER_METER, CONF_SERIAL, CONF_ZERO_EXPORT, DOMAIN, LOGGER


class BlueprintFlowHandler(config_entries.ConfigFlow, domain=DOMAIN):
    """Config flow for Indevolt."""

    VERSION = 2

    async def async_step_user(
        self,
        user_input: dict | None = None,
    ) -> config_entries.ConfigFlowResult:
        """Handle a flow initialized by the user."""
        _errors = {}
        if user_input is not None:
            try:
                serial_number = await self._test_credentials(
                    username=user_input[CONF_USERNAME],
                    password=user_input[CONF_PASSWORD],
                    ip_address=user_input[CONF_IP_ADDRESS],
                )
            except IndevoltApiClientAuthenticationError as exception:
                LOGGER.warning(exception)
                _errors["base"] = "auth"
            except IndevoltApiClientCommunicationError as exception:
                LOGGER.error(exception)
                _errors["base"] = "connection"
            except IndevoltApiClientError as exception:
                LOGGER.exception(exception)
                _errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(unique_id=serial_number)
                self._abort_if_unique_id_configured()
                user_input.update({CONF_SERIAL: serial_number})
                return self.async_create_entry(
                    title=user_input[CONF_USERNAME],
                    data=user_input,
                )
        return await self._show_init_and_reconfigure_form(
            errors=_errors, user_input=user_input
        )

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None):
        """Handles reconfiguring of the config entry."""
        _errors = {}
        entry = self._get_reconfigure_entry()

        # fill user_input with old user input data

        if user_input is not None:
            # TODO: process user input
            try:
                serial_number = await self._test_credentials(
                    username=user_input[CONF_USERNAME],
                    password=user_input[CONF_PASSWORD],
                    ip_address=user_input[CONF_IP_ADDRESS],
                )
            except IndevoltApiClientAuthenticationError as exception:
                LOGGER.warning(exception)
                _errors["base"] = "auth"
            except IndevoltApiClientCommunicationError as exception:
                LOGGER.error(exception)
                _errors["base"] = "connection"
            except IndevoltApiClientError as exception:
                LOGGER.exception(exception)
                _errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(serial_number)
                self._abort_if_unique_id_mismatch()
                return self.async_update_reload_and_abort(
                    self._get_reconfigure_entry(),
                    data_updates=user_input,
                )

        else:
            user_input = {
                CONF_IP_ADDRESS: entry.data[CONF_IP_ADDRESS],
                CONF_USERNAME: entry.data[CONF_USERNAME],
                CONF_PASSWORD: entry.data[CONF_PASSWORD],
                CONF_POWER_METER: entry.data[CONF_POWER_METER],
                CONF_ZERO_EXPORT: entry.data[CONF_ZERO_EXPORT],
            }
        return await self._show_init_and_reconfigure_form(
            errors=_errors, user_input=user_input
        )

    async def _show_init_and_reconfigure_form(
        self, errors: dict, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        step_id = (
            "reconfigure"
            if self.source is config_entries.SOURCE_RECONFIGURE
            else "user"
        )
        return self.async_show_form(
            step_id=step_id,
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_IP_ADDRESS,
                        default=(user_input or {}).get(CONF_IP_ADDRESS, vol.UNDEFINED),
                    ): selector.TextSelector(
                        selector.TextSelectorConfig(
                            type=selector.TextSelectorType.TEXT,
                        )
                    ),
                    vol.Required(
                        CONF_USERNAME,
                        default=(user_input or {}).get(CONF_USERNAME, vol.UNDEFINED),
                    ): selector.TextSelector(
                        selector.TextSelectorConfig(
                            type=selector.TextSelectorType.TEXT,
                        ),
                    ),
                    vol.Required(CONF_PASSWORD): selector.TextSelector(
                        selector.TextSelectorConfig(
                            type=selector.TextSelectorType.PASSWORD,
                        ),
                    ),
                    vol.Required(
                        CONF_POWER_METER,
                        default=(user_input or {}).get(CONF_POWER_METER, vol.UNDEFINED),
                    ): selector.EntitySelector(
                        selector.EntitySelectorConfig(
                            domain=["sensor", "number", "input_number"],
                            device_class=SensorDeviceClass.POWER,
                            multiple=False,
                        )
                    ),
                    vol.Optional(
                        CONF_ZERO_EXPORT,
                        default=(user_input or {}).get(CONF_ZERO_EXPORT, vol.UNDEFINED),
                    ): selector.BooleanSelector(selector.BooleanSelectorConfig()),
                },
            ),
            errors=errors,
        )

    async def _test_credentials(
        self, username: str, password: str, ip_address: str
    ) -> Any:
        """Validate credentials."""
        client = IndevoltApiClient(
            username=username,
            password=password,
            ip_address=ip_address,
            session=async_create_clientsession(self.hass),
        )
        return await client.async_get_serial_number()
