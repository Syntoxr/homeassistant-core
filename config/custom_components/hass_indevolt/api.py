"""Sample API Client."""

from __future__ import annotations

import asyncio
import hashlib
import json
import secrets
import socket
import time
from typing import Any
import urllib

import aiohttp

from ._api_field_mapping import ApiField, ApiFieldMapper
from .const import ENDPOINT_GET, ENDPOINT_SET

api_field_mapper = ApiFieldMapper.get_instance()


class IndevoltApiClientError(Exception):
    """Exception to indicate a general API error."""


class IndevoltApiClientCommunicationError(
    IndevoltApiClientError,
):
    """Exception to indicate a communication error."""


class IndevoltApiClientAuthenticationError(
    IndevoltApiClientError,
):
    """Exception to indicate an authentication error."""


def _verify_response_or_raise(response: aiohttp.ClientResponse) -> None:
    """Verify that the response is valid."""
    if response.status in (401, 403):
        msg = "Invalid credentials"
        raise IndevoltApiClientAuthenticationError(
            msg,
        )
    response.raise_for_status()


FIELDS_TO_GET = [
    ### DC ###
    ApiField.DC1_POWER.number,
    ApiField.DC2_POWER.number,
    ApiField.DC3_POWER.number,
    ApiField.DC4_POWER.number,
    ApiField.DC_POWER.number,
    ### AC ###
    ApiField.AC_INPUT_POWER.number,
    ApiField.AC_OUTPUT_POWER.number,
    ApiField.AC_CUMULATIVE_PRODUCTION.number,
    ### BATTERY ###
    ApiField.BATTERY_SOC.number,
    ApiField.BATTERY_TOTAL_CHARGING_ENERGY.number,
    ApiField.BATTERY_TOTAL_DISCHARGE_ENERGY.number,
    ApiField.BATTERY_POWER.number,
    ApiField.RATED_CAPACITY.number,
    ApiField.BATTERY_CHARGING_STATE.number,
    ### STATISTICS ###
    ApiField.DAILY_PRODUCTION.number,
    ApiField.TOTAL_AC_INPUT_ENERGY.number,
    ### OTHER ###
    ApiField.METER_POWER.number,
    ApiField.BYPASS_POWER.number,
    ApiField.EMERGENCY_POWER_SUPPLY.number,
]


class IndevoltApiClient:
    """Indevolt API Client."""

    def __init__(
        self,
        username: str,
        password: str,
        ip_address: str,
        session: aiohttp.ClientSession,
    ) -> None:
        """Sample API Client."""
        self._username = username
        self._password = password
        self._ip_address = ip_address
        self._session = session

    async def async_get_data(self) -> Any:
        """Get data from the API."""

        return await self._get_data(FIELDS_TO_GET)

    async def async_get_serial_number(self) -> str:
        """Gets the meta data of the device."""
        response = await self._get_data([0])
        serial_number = response["0"]

        if not isinstance(serial_number, str) or len(serial_number) <= 0:
            raise IndevoltApiClientCommunicationError(
                "Did not receive valid Serial number"
            )
        return serial_number

    async def async_set_title(self, value: str) -> Any:
        """Get data from the API."""
        return await self._api_wrapper(
            method="patch",
            url="https://jsonplaceholder.typicode.com/posts/1",
            data={"title": value},
            headers={"Content-type": "application/json; charset=UTF-8"},
        )

    async def _api_wrapper(
        self,
        method: str,
        url: str,
        data: dict | None = None,
        headers: dict | None = None,
    ) -> Any:
        """Get information from the API."""
        try:
            async with asyncio.timeout(10):
                response = await self._session.request(
                    method=method,
                    url=url,
                    headers=headers,
                    json=data,
                )
                _verify_response_or_raise(response)
                return await response.json()

        except TimeoutError as exception:
            msg = f"Timeout error fetching information - {exception}"
            raise IndevoltApiClientCommunicationError(
                msg,
            ) from exception
        except (aiohttp.ClientError, socket.gaierror) as exception:
            msg = f"Error fetching information - {exception}"
            raise IndevoltApiClientCommunicationError(
                msg,
            ) from exception
        except Exception as exception:  # pylint: disable=broad-except
            msg = f"Something really wrong happened! - {exception}"
            raise IndevoltApiClientError(
                msg,
            ) from exception

    def _build_workaround_digest_header(
        self,
        uri: str,
        nonce: str,
        nonce_count: str,
        client_nonce: str,
        realm: str = "",
        http_method: str = "POST",
        qop: str = "auth",
        algorithm: str = "MD5",
    ):
        """Builds a Digest Header to work with the current implementation of the Indevolt API, as it does not follow the Digest auth spec."""
        H1 = hashlib.md5(
            f"{self._username}:{realm}:{self._password}".encode()
        ).hexdigest()
        H2 = hashlib.md5(f"{http_method}:{uri}".encode()).hexdigest()
        response = hashlib.md5(
            f"{H1}:{nonce}:{nonce_count}:{client_nonce}:{qop}:{H2}".encode()
        ).hexdigest()

        return (
            f'Digest username="{self._username}", '
            f'realm="{realm}", '
            f'nonce="{nonce}", '
            f'uri="{uri}", '
            f'algorithm="{algorithm}", '
            f"qop={qop}, "
            f"nc={nonce_count}, "
            f'cnonce="{client_nonce}", '
            f'response="{response}"'
        )

    def _build_url_uri(self, endpoint: str, config: dict):
        """Build the url and uri with correctly formatted config parameter."""

        param = "config=" + urllib.parse.quote(json.dumps(config), safe=r"{}[]:")
        uri = f"{endpoint}?{param}"
        url = f"http://{self._ip_address}:8080/{uri}"
        return url, uri

    async def _get_data(self, points: list[int]) -> Any:
        """Retrieve device data for specified data points.

        Args:
            points: List of cJson Point IDs to retrieve

        Returns:
            Dictionary mapping point IDs to their values

        Raises:
            requests.RequestException: If HTTP request fails
            ValueError: If authentication fails
        """
        if not points:
            raise ValueError("At least one data point must be specified")

        # Prepare request
        config = {"t": points}
        url, uri = self._build_url_uri("rpc/" + ENDPOINT_GET, config)

        nonce = secrets.token_hex(3)
        client_nonce = secrets.token_hex(3)

        da_header = self._build_workaround_digest_header(
            uri=uri,
            nonce=nonce,
            nonce_count="00000001",
            client_nonce=client_nonce,
        )

        headers = {"Authorization": da_header}

        try:
            async with asyncio.timeout(10):
                start_time = time.perf_counter()
                response = await self._session.request(
                    method="post",
                    url=url,
                    headers=headers,
                )
                time_delta = time.perf_counter() - start_time
                _verify_response_or_raise(response)
                response_json = await response.json()
                response_json["request_duration"] = time_delta
                return api_field_mapper.transform_api_response(response_json)

        except TimeoutError as exception:
            msg = f"Timeout error fetching information - {exception}"
            raise IndevoltApiClientCommunicationError(
                msg,
            ) from exception
        except (aiohttp.ClientError, socket.gaierror) as exception:
            msg = f"Error fetching information - {exception}"
            raise IndevoltApiClientCommunicationError(
                msg,
            ) from exception
        except Exception as exception:  # pylint: disable=broad-except
            msg = f"Something really wrong happened! - {exception}"
            raise IndevoltApiClientError(
                msg,
            ) from exception

    async def setInjectionPower(self, power: int):
        """Set power, that should be injected to the grid.

        Args:
            power: value in watts that should be injected

        Returns:
            true if successful

        Raises:
            requests.RequestException: If HTTP request fails
            ValueError: If authentication fails
        """
        # Prepare request
        config = {
            "f": 16,
            "t": 47015,
            "v": [2, power],
        }  # 2: discharge power: power to discharge
        url, uri = self._build_url_uri("rpc/" + ENDPOINT_SET, config)

        nonce = secrets.token_hex(3)
        client_nonce = secrets.token_hex(3)

        da_header = self._build_workaround_digest_header(
            uri=uri,
            nonce=nonce,
            nonce_count="00000001",
            client_nonce=client_nonce,
        )

        headers = {"Authorization": da_header}
        response_json: Any

        try:
            async with asyncio.timeout(10):
                start_time = time.perf_counter()
                response = await self._session.request(
                    method="post",
                    url=url,
                    headers=headers,
                )
                time_delta = time.perf_counter() - start_time
                _verify_response_or_raise(response)
                response_json = await response.json()
                response_json["request_duration"] = time_delta

        except TimeoutError as exception:
            msg = f"Timeout error fetching information - {exception}"
            raise IndevoltApiClientCommunicationError(
                msg,
            ) from exception
        except (aiohttp.ClientError, socket.gaierror) as exception:
            msg = f"Error fetching information - {exception}"
            raise IndevoltApiClientCommunicationError(
                msg,
            ) from exception
        except Exception as exception:  # pylint: disable=broad-except
            msg = f"Something really wrong happened! - {exception}"
            raise IndevoltApiClientError(
                msg,
            ) from exception

        if response_json["result"] != "true":
            raise IndevoltApiClientError("Did not receive 'true' from request.")
        return True
