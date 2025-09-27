"""Custom types for hass_indevolt."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.loader import Integration

    from .api import IndevoltApiClient
    from .coordinator import IndevoltDataUpdateCoordinator


type IndevoltConfigEntry = ConfigEntry[IndevoltData]


@dataclass
class IndevoltData:
    """Data for the Indevolt integration."""

    client: IndevoltApiClient
    coordinator: IndevoltDataUpdateCoordinator
    integration: Integration
    cleanups: list[Callable[[], None]]
