from enum import Enum
from typing import Any, Optional


class ApiField(Enum):
    """Enum with both API number and string name."""

    DC1_POWER = (1664, "dc1_power")
    DC2_POWER = (1665, "dc2_power")
    DC3_POWER = (1666, "dc3_power")
    DC4_POWER = (1667, "dc4_power")
    DC_POWER = (1501, "dc_power")
    AC_POWER = (2101, "ac_power")
    AC_CUMULATIVE_PRODUCTION = (1505, "ac_cumulative_production")
    BATTERY_SOC = (6002, "battery_soc")
    METER_POWER = (11016, "meter_power")
    BYPASS_POWER = (667, "bypass_power")

    def __init__(self, number: int, string_name: str) -> None:
        self.number = number
        self.string_name = string_name

    @property
    def api_id(self) -> int:
        """Alias for number (alternative property name)."""
        return self.number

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


class ApiFieldMapper:
    """Efficient mapping utility using the ApiField enum (Singleton)."""

    _instance: Optional["ApiFieldMapper"] = None
    _initialized: bool = False

    def __new__(cls) -> "ApiFieldMapper":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        # Only initialize once
        if self._initialized:
            return

        # Create lookup dictionaries for O(1) access
        self._number_to_field: dict[int, ApiField] = {
            field.number: field for field in ApiField
        }

        self._string_to_field: dict[str, ApiField] = {
            field.string_name: field for field in ApiField
        }

        # Quick lookup dictionaries
        self._number_to_string: dict[int, str] = {
            field.number: field.string_name for field in ApiField
        }

        self._string_to_number: dict[str, int] = {
            field.string_name: field.number for field in ApiField
        }

        ApiFieldMapper._initialized = True

    @classmethod
    def get_instance(cls) -> "ApiFieldMapper":
        """Get the singleton instance (alternative to using constructor)."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def get_field_by_number(self, number: int) -> ApiField | None:
        """Get ApiField by number."""
        return self._number_to_field.get(number)

    def get_field_by_string(self, string_name: str) -> ApiField | None:
        """Get ApiField by string name."""
        return self._string_to_field.get(string_name)

    def number_to_string(self, number: int) -> str | None:
        """Convert API number to string name."""
        return self._number_to_string.get(number)

    def string_to_number(self, string_name: str) -> int | None:
        """Convert string name to API number."""
        return self._string_to_number.get(string_name)

    def get_all_numbers(self) -> list[int]:
        """Get all API numbers for batch requests."""
        return [field.number for field in ApiField]

    def get_all_strings(self) -> list[str]:
        """Get all string names."""
        return [field.string_name for field in ApiField]

    def transform_api_response(self, api_response: dict[str, Any]) -> dict[str, Any]:
        """Transform API response from numeric keys to string keys."""
        transformed = {}
        for key, value in api_response.items():
            try:
                numeric_key = int(key)
                string_key = self.number_to_string(numeric_key)
                if string_key:
                    transformed[string_key] = value
                else:
                    # Keep unknown fields as-is
                    transformed[key] = value
            except ValueError:
                # Non-numeric keys, keep as-is
                transformed[key] = value
        return transformed
