"""Control register of the pump."""

from modbus_connection.model import Component, integer

from aquagem_modbus.const import (
    CAPACITY_STEP,
    MAX_CAPACITY,
    MIN_CAPACITY,
    OFF_COMMAND,
)


def _capacity_command(value: int) -> int:
    """Validate a capacity command: 0 (off) or 30..100 in steps of 5 percent."""
    if value == OFF_COMMAND:
        return value
    if MIN_CAPACITY <= value <= MAX_CAPACITY and value % CAPACITY_STEP == 0:
        return value
    raise ValueError(
        f"capacity {value} is not 0 (off) or {MIN_CAPACITY}-{MAX_CAPACITY} "
        f"in steps of {CAPACITY_STEP}"
    )


class Settings(Component):
    """The writable command register of the pump."""

    register_space = "holding"

    register_ranges = (
        (3001, 3001),  # Capacity / OFF command
    )

    # 0x0BB9 (3001) - Capacity command: 0 = off, 30..100 = capacity in 5% steps
    _command = integer(3001, signed=False, writable=_capacity_command)

    @property
    def command(self) -> int | None:
        """Return the capacity command the device reports back."""
        return self._command

    async def async_write_capacity(self, percent: int) -> None:
        """Set the running capacity in percent [30..100] in steps of 5."""
        await self.write("_command", percent)

    async def async_turn_off(self) -> None:
        """Turn the pump off by writing 0 to the command register."""
        await self.write("_command", OFF_COMMAND)
