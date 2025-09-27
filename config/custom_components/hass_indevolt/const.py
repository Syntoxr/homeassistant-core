"""Constants for hass_indevolt."""

from logging import Logger, getLogger

LOGGER: Logger = getLogger(__package__)

DOMAIN = "hass_indevolt"
ATTRIBUTION = "Data provided by http://jsonplaceholder.typicode.com/"

CONF_SERIAL = "serial_number"
CONF_POWER_METER = "power_meter"
CONF_ZERO_EXPORT = "zero_export"

PORT = 8080
ENDPOINT_GET = "Indevolt.GetData"
ENDPOINT_SET = "Indevolt.SetData"

MAX_INJECTION_LIMIT = 800
INJECTION_ADAPTION_FACTOR = 0.8
