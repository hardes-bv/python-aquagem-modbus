"""Status and fault flags from the pump."""

from modbus_connection.model import Component, flags, integer

from aquagem_modbus.const import FaultFlag


class Status(Component):
    """Status information and fault flags from the pump."""

    register_space = "holding"

    register_ranges = (
        (2001, 2002),  # Fault word and operating state
    )

    # 0x07D1 (2001) - Fault word, one bit per fault condition
    _faults = flags(2001, FaultFlag)

    # 0x07D2 (2002) - State word; bit 0 is the pump-on flag. Firmware does not
    # report a clean 0/1 here (a running DM15 answers 0x1005), so keep the
    # raw word and expose bit 0 as `running`. 0xFFFF marks "not implemented".
    _operating_state = integer(2002, signed=False, nan=0xFFFF)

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
    def operating_state(self) -> int | None:
        """Return the raw state word from register 2002."""
        return self._operating_state

    @property
    def running(self) -> bool | None:
        """Return whether the pump is on (bit 0 of the state word)."""
        if self._operating_state is None:
            return None
        return bool(self._operating_state & 1)
