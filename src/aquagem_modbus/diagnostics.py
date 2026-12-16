"""Extended diagnostics from pumps running Modbus V1.5 firmware."""

from modbus_connection.model import Component, gauge, integer


class Diagnostics(Component):
    """Optional Modbus V1.5 registers 2007..2009.

    Not every Aquagem pump implements this block; the device class drops
    the component when the device refuses the registers.
    """

    register_space = "holding"

    register_ranges = (
        (2007, 2009),  # Energy, mode code, software version
    )

    # 0x07D7 (2007) - Energy consumption, divided by 1000
    _energy = gauge(2007, 0.001, signed=False, unit="kWh")

    # 0x07D8 (2008) - Mode code reported by the pump
    _mode_code = integer(2008, signed=False)

    # 0x07D9 (2009) - Software version
    _software_version = integer(2009, signed=False)

    @property
    def energy(self) -> float | None:
        """Return the energy consumption in kilowatt-hours (kWh)."""
        return self._energy

    @property
    def mode_code(self) -> int | None:
        """Return the mode code."""
        return self._mode_code

    @property
    def software_version(self) -> int | None:
        """Return the software version."""
        return self._software_version
