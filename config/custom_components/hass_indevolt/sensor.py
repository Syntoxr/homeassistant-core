"""Sensor platform for integration_blueprint."""

from __future__ import annotations

from typing import TYPE_CHECKING

from config.custom_components.hass_indevolt._api_field_mapping import ApiField
from config.custom_components.hass_indevolt.const import CONF_SERIAL
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, UnitOfEnergy, UnitOfPower

from .entity import IndevoltEntity

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

    from .coordinator import IndevoltDataUpdateCoordinator
    from .data import IndevoltConfigEntry

ENTITY_DESCRIPTIONS = (
    SensorEntityDescription(
        key=ApiField.DC1_POWER.string_name,
        name="DC1 Input Power",
        icon="mdi:solar-panel",
        has_entity_name=True,
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key=ApiField.DC2_POWER.string_name,
        name="DC2 Input Power",
        icon="mdi:solar-panel",
        has_entity_name=True,
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key=ApiField.DC3_POWER.string_name,
        name="DC3 Input Power",
        icon="mdi:solar-panel",
        has_entity_name=True,
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key=ApiField.DC4_POWER.string_name,
        name="DC4 Input Power",
        icon="mdi:solar-panel",
        has_entity_name=True,
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key=ApiField.DC_POWER.string_name,
        name="DC Input Power",
        icon="mdi:solar-panel-large",
        has_entity_name=True,
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key=ApiField.AC_POWER.string_name,
        name="AC Output Power",
        icon="mdi:power-plug",
        has_entity_name=True,
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key=ApiField.AC_CUMULATIVE_PRODUCTION.string_name,
        name="AC Cumulative Production",
        icon="mdi:solar-power",
        has_entity_name=True,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
    ),
    SensorEntityDescription(
        key=ApiField.BATTERY_SOC.string_name,
        name="Battery state of charge",
        has_entity_name=True,
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.ENERGY_STORAGE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key=ApiField.METER_POWER.string_name,
        name="Meter Power",
        has_entity_name=True,
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    SensorEntityDescription(
        key=ApiField.BYPASS_POWER.string_name,
        name="Bypass Power",
        has_entity_name=True,
        icon="mdi:connection",
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: IndevoltConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the sensor platform."""
    async_add_entities(
        IndevoltSensor(
            coordinator=entry.runtime_data.coordinator,
            entity_description=entity_description,
            device_serial_number=entry.data[CONF_SERIAL],
        )
        for entity_description in ENTITY_DESCRIPTIONS
    )


class IndevoltSensor(IndevoltEntity, SensorEntity):
    """integration_blueprint Sensor class."""

    def __init__(
        self,
        coordinator: IndevoltDataUpdateCoordinator,
        entity_description: SensorEntityDescription,
        device_serial_number: str,
    ) -> None:
        """Initialize the sensor class."""
        super().__init__(coordinator)
        self.entity_description = entity_description
        self._attr_unique_id = f"{device_serial_number}_{entity_description.key}"

    @property
    def native_value(self) -> str | None:
        """Return the native value of the sensor."""
        return self.coordinator.data.get(self.entity_description.key)
