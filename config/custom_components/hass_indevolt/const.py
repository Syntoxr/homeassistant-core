"""Constants for hass_indevolt."""

from logging import Logger, getLogger

LOGGER: Logger = getLogger(__package__)

DOMAIN = "hass_indevolt"
ATTRIBUTION = "Data provided by http://jsonplaceholder.typicode.com/"

CONF_SERIAL = "serial_number"

PORT = 8080
ENDPOINT_GET = "Indevolt.GetData"
ENDPOINT_SET = "Indevolt.SetData"
