"""Status and fault flags from the pump."""

from modbus_connection.model import Component, enum, flags

from aquagem_modbus.const import FaultFlag, OperatingState


class Status(Component):
    """Status information and fault flags from the pump."""

    register_space = "holding"

    register_ranges = (
        (2001, 2002),  # Fault word and operating state
    )

    # 0x07D1 (2001) - Fault word, one bit per fault condition
    _faults = flags(2001, FaultFlag)

    # 0x07D2 (2002) - Operating state [0..1]
    _operating_state = enum(2002, OperatingState)

    @property
    def faults(self) -> FaultFlag | None:
        """Return the active fault flags, empty when no fault is active."""
        return self._faults

    @property
    def fault_active(self) -> bool | None:
        """Return whether any fault flag is set."""
        if self._faults is None:
            return None
        return bool(self._faults)

    @property
    def operating_state(self) -> OperatingState | None:
        """Return the operating state."""
        return self._operating_state
