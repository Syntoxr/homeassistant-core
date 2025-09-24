from enum import Enum
from typing import Any, Generic, Optional, TypeVar


class ApiField(Enum):
    """Enum with both API number and string name."""

    ### DC ###
    DC1_POWER = (1664, "dc1_power")
    DC2_POWER = (1665, "dc2_power")
    DC3_POWER = (1666, "dc3_power")
    DC4_POWER = (1667, "dc4_power")
    DC_POWER = (1501, "dc_power")

    ### AC ###
    AC_INPUT_POWER = (2101, "ac_input_power")
    AC_OUTPUT_POWER = (2108, "ac_output_power")
    TOTAL_AC_INPUT_ENERGY = (2107, "total_ac_input_energy")
    AC_CUMULATIVE_PRODUCTION = (1505, "ac_cumulative_production")

    ### BATTERY ###
    BATTERY_SOC = (6002, "battery_soc")
    BATTERY_POWER = (6000, "battery_power")
    BATTERY_TOTAL_CHARGING_ENERGY = (6006, "battery_total_charging_energy")
    BATTERY_TOTAL_DISCHARGE_ENERGY = (6007, "battery_total_discharge_energy")
    RATED_CAPACITY = (142, "rated_capacity")
    BATTERY_CHARGING_STATE = (6001, "battery_charging_state")

    ### STATISTICS ###
    DAILY_PRODUCTION = (1502, "daily_production")
    EMERGENCY_POWER_SUPPLY = (6105, "emergency_power_supply")

    ### OTHER ###
    METER_POWER = (11016, "meter_power")
    BYPASS_POWER = (667, "bypass_power")
    WORKING_MODE = (7101, "working_mode")

    def __init__(self, number: int, string_name: str) -> None:
        self.number = number
        self.string_name = string_name

    @classmethod
    def from_number(cls, number: int) -> Optional["ApiField"]:
        """Find enum member by API number."""
        for field in cls:
            if field.number == number:
                return field
        return None

    @classmethod
    def from_string(cls, string_name: str) -> Optional["ApiField"]:
        """Find enum member by string name."""
        for field in cls:
            if field.string_name == string_name:
                return field
        return None


class BatteryChargingState(Enum):
    """Enum with options for battery charging state."""

    STATIC = (1000, "static")
    CHARGING = (1001, "charging")
    DISCHARGING = (1002, "discharging")

    def __init__(self, number: int, string_name: str) -> None:
        self.number = number
        self.string_name = string_name


T = TypeVar("T", ApiField, BatteryChargingState)


class BaseFieldMapper(Generic[T]):
    """Efficient mapping utility using the ApiField enum (Singleton)."""

    def __init__(self, enum_class: T) -> None:
        self._enum_class = enum_class
        # Create lookup dictionaries for O(1) access
        self._number_to_field: dict[int, T] = {
            field.number: field for field in enum_class
        }

        self._string_to_field: dict[str, T] = {
            field.string_name: field for field in enum_class
        }

        # Quick lookup dictionaries
        self._number_to_string: dict[int, str] = {
            field.number: field.string_name for field in enum_class
        }

        self._string_to_number: dict[str, int] = {
            field.string_name: field.number for field in enum_class
        }

    def get_field_by_number(self, number: int) -> T | None:
        """Get Field by number."""
        return self._number_to_field.get(number)

    def get_field_by_string(self, string_name: str) -> T | None:
        """Get Field by string name."""
        return self._string_to_field.get(string_name)

    def number_to_string(self, number: int) -> str | None:
        """Convert API number to string name."""
        return self._number_to_string.get(number)

    def string_to_number(self, string_name: str) -> int | None:
        """Convert string name to API number."""
        return self._string_to_number.get(string_name)

    def get_all_numbers(self) -> list[int]:
        """Get all API numbers for batch requests."""
        return [field.number for field in self._enum_class]

    def get_all_strings(self) -> list[str]:
        """Get all string names."""
        return [field.string_name for field in self._enum_class]


class BatteryChargingStateMapper(BaseFieldMapper):
    """Efficient mapping utility using the BatteryChargingState enum (Singleton)."""

    _instance: Optional["BatteryChargingStateMapper"] = None
    _initialized: bool = False

    def __new__(cls) -> "BatteryChargingStateMapper":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self) -> None:
        # Only initialize once
        if self._initialized:
            return
        super().__init__(BatteryChargingState)
        BatteryChargingStateMapper._initialized = True

    @classmethod
    def get_instance(cls) -> "BatteryChargingStateMapper":
        """Get the singleton instance (alternative to using constructor)."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance


class ApiFieldMapper(BaseFieldMapper):
    """Efficient mapping utility using the ApiField enum (Singleton)."""

    _instance: Optional["ApiFieldMapper"] = None
    _initialized: bool = False

    def __new__(cls) -> "ApiFieldMapper":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self) -> None:
        # Only initialize once
        if self._initialized:
            return
        super().__init__(ApiField)
        self._battery_charging_state_mapper = BatteryChargingStateMapper.get_instance()
        ApiFieldMapper._initialized = True

    @classmethod
    def get_instance(cls) -> "ApiFieldMapper":
        """Get the singleton instance (alternative to using constructor)."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def transform_api_response(self, api_response: dict[str, Any]) -> dict[str, Any]:
        """Transform API response from numeric keys to string keys."""
        transformed = {}
        for key, value in api_response.items():
            try:
                numeric_key = int(key)
                string_key = self.number_to_string(numeric_key)
                if string_key:
                    match numeric_key:
                        case ApiField.BATTERY_CHARGING_STATE.number:
                            transformed[string_key] = (
                                self._battery_charging_state_mapper.number_to_string(
                                    value
                                )
                            )
                        case _:
                            transformed[string_key] = value
                else:
                    # Keep unknown fields as-is
                    transformed[key] = value
            except ValueError:
                # Non-numeric keys, keep as-is
                transformed[key] = value
        return transformed
