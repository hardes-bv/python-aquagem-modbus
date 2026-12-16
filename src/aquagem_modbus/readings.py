"""Telemetry readings from the pump."""

from modbus_connection.model import Component, integer


class Readings(Component):
    """Measurements reported by the pump."""

    register_space = "holding"

    register_ranges = (
        (2003, 2004),  # Running capacity and electrical power
    )

    # 0x07D3 (2003) - Actual running capacity in % [0, 30..100]; 0 when stopped
    _running_capacity = integer(2003, signed=False, unit="%")

    # 0x07D4 (2004) - Electrical power in watts
    _power = integer(2004, signed=False, unit="W")

    @property
    def running_capacity(self) -> int | None:
        """Return the actual running capacity in percent (%)."""
        return self._running_capacity

    @property
    def power(self) -> int | None:
        """Return the electrical power in watts (W)."""
        return self._power
