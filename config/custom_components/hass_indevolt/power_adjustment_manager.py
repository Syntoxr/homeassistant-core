"""Manages power adjustment calculations and API calls."""

from collections.abc import Callable

from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import Event, async_track_state_change_event, callback

from .const import (
    CONF_POWER_METER,
    INJECTION_ADAPTION_FACTOR,
    LOGGER,
    MAX_INJECTION_LIMIT,
)
from .coordinator import IndevoltDataUpdateCoordinator
from .data import IndevoltConfigEntry


class PowerAdjustmentManager:
    """Manages power adjustment calculations and API calls."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: IndevoltConfigEntry,
        coordinator: IndevoltDataUpdateCoordinator,
    ) -> None:
        """Initialize the Manager with necessary properties."""
        self.hass = hass
        self.coordinator = coordinator
        self._entry = entry
        self.power_meter_entity = entry.data[CONF_POWER_METER]
        self.last_power_meter_reading: float | None = None
        self.adjustment_in_progress = False

    async def setup(self) -> Callable[[], None]:
        """Set up the power adjustment manager."""
        # Listen for power meter state changes
        unsub = async_track_state_change_event(
            self.hass, [self.power_meter_entity], self._handle_power_change
        )

        # Initialize with current power meter value
        state = self.hass.states.get(self.power_meter_entity)
        if state and state.state not in ("unknown", "unavailable"):
            try:
                self.last_power_meter_reading = float(state.state)
            except (ValueError, TypeError):
                LOGGER.warning("Invalid power meter state: %s", state.state)
        return unsub

    @callback
    def _handle_power_change(self, event: Event) -> None:
        """Handle power meter state changes."""
        if self.adjustment_in_progress:
            return

        new_powermeter_state = event.data.get("new_state")
        if not new_powermeter_state or new_powermeter_state.state in (
            "unknown",
            "unavailable",
        ):
            return

        try:
            current_power_meter_reading = float(new_powermeter_state.state)
        except (ValueError, TypeError):
            LOGGER.warning("Invalid power meter value: %s", new_powermeter_state.state)
            return

        # Calculate consumption change
        if self.last_power_meter_reading is not None:
            # Schedule the adjustment
            self.hass.async_create_task(
                self._adjust_battery_power(current_power_meter_reading)
            )

        self.last_power_meter_reading = current_power_meter_reading

    async def _adjust_battery_power(self, current_power_reading: float) -> None:
        """Adjust battery power injection based on consumption change."""
        if self.adjustment_in_progress:
            return

        self.adjustment_in_progress = True

        try:
            # Get current battery injection level
            current_injection = self.coordinator.last_set_power
            if current_injection is None:
                # Fall back to coordinator data if not available
                await self.coordinator.async_request_refresh()
                current_injection = self.coordinator.data.get("current_injection", 0)

            # Calculate new injection level
            # If consumption increases, increase injection to compensate

            target_injection = (
                current_injection + current_power_reading - 100
            )  # we dont gift anything!

            # clamp new injection and scale with factor to prevent constant jumping
            new_injection = min(
                MAX_INJECTION_LIMIT,
                max(
                    0,
                    (
                        current_injection
                        - (current_injection - target_injection)
                        * INJECTION_ADAPTION_FACTOR
                    ),
                ),
            )

            LOGGER.debug(
                "Adjusting battery injection from %s W to %s W (delta: %s W)",
                current_injection,
                new_injection,
                current_power_reading,
            )

            # Send the adjustment command
            success = await self._entry.runtime_data.client.setInjectionPower(
                new_injection
            )

            if success:
                # Update our cached value immediately
                self.coordinator.last_set_power = new_injection
                LOGGER.debug("Successfully adjusted battery power injection")
            else:
                LOGGER.error("Failed to adjust battery power injection")

        finally:
            self.adjustment_in_progress = False
