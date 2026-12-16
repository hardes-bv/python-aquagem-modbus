"""Aquagem inverter pool pump

A DM15 / INVERsilence class pump over Modbus RTU (function codes 03 and 10).
"""

from collections.abc import Generator, Iterable
from contextlib import contextmanager

from modbus_connection import (
    GatewayPathUnavailableError,
    GatewayTargetError,
    ModbusError,
    ModbusExceptionError,
    ModbusTimeoutError,
    ModbusUnit,
)
from modbus_connection.model import (
    Device,
    Raw,
    UpdateReport,
    read_optional,
)

from .diagnostics import Diagnostics
from .exceptions import (
    AquagemConnectionError,
    AquagemError,
    AquagemRefusedError,
    AquagemTimeoutError,
    NotAnAquagemDeviceError,
)
from .readings import Readings
from .settings import Settings
from .status import Status

# Attribute names of the sub-systems each update method reads.
STATUS = ("status",)
READINGS = (
    "readings",
    "diagnostics",
)
SETTINGS = ("settings",)
ALL = (*STATUS, *READINGS, *SETTINGS)

# A gateway in "Modbus TCP to RTU" mode answers with one of these when the
# board behind it stays silent: the pump is off or unwired.
_SILENT_BEHIND_GATEWAY = (GatewayPathUnavailableError, GatewayTargetError)


@contextmanager
def _translated_errors() -> Generator[None]:
    """Turn transport and device errors into the library's own exceptions."""
    try:
        yield
    except _SILENT_BEHIND_GATEWAY as err:
        raise AquagemTimeoutError(f"the pump does not answer: {err}") from err
    except ModbusExceptionError as err:
        raise AquagemRefusedError(f"the pump refused the request: {err}") from err
    except ModbusTimeoutError as err:
        raise AquagemTimeoutError(f"the pump does not answer: {err}") from err
    except ModbusError as err:
        raise AquagemConnectionError(f"cannot reach the pump: {err}") from err
    except ValueError as err:
        raise AquagemError(str(err)) from err


class Aquagem(Device):
    """A pump reached through a ``ModbusUnit``.

    Every error this class raises is a ``ModbusError``, so that is the safe
    catch-all. Polls (``async_update*``) keep partial failures in the report
    they return, and raise a ``ModbusError`` subclass when the link dies or
    the device stays silent before anything answers. The one-time reads
    (``async_ensure_setup`` and ``async_validate``) translate those failures
    into the library's own exceptions.
    """

    def __init__(self, unit: ModbusUnit) -> None:
        super().__init__(unit)

        # Sub-systems, each a Component. Diagnostics is dropped when the
        # device does not implement the Modbus V1.5 block.
        self.status = Status(unit)
        self.readings = Readings(unit)
        self.diagnostics: Diagnostics | None = Diagnostics(unit)
        self.settings = Settings(unit)

    async def _async_setup(self) -> None:
        """Read the status block, and settle whether the V1.5 block exists.

        A one-shot read, like ``async_validate``: failures surface as the
        library's own exceptions, and a failed run is retried on the next
        call.
        """
        with _translated_errors():
            await self.status.async_update()  # identity: read once, never polled
            # A fresh probe per attempt: a failed setup run is retried.
            self.diagnostics = await read_optional(Diagnostics(self.modbus_unit))

    async def async_update_status(self) -> UpdateReport:
        """Refresh the status and fault flags.

        Partial failures land in the report; a dead link or total silence
        raises a ``ModbusError`` subclass.
        """
        return await self.async_poll(STATUS)

    async def async_update_readings(self) -> UpdateReport:
        """Refresh the telemetry, including the optional V1.5 diagnostics.

        Partial failures land in the report; a dead link or total silence
        raises a ``ModbusError`` subclass.
        """
        return await self.async_poll(READINGS)

    async def async_update_settings(self) -> UpdateReport:
        """Refresh the command register read-back.

        Partial failures land in the report; a dead link or total silence
        raises a ``ModbusError`` subclass.
        """
        return await self.async_poll(SETTINGS)

    async def async_update(self) -> UpdateReport:
        """Refresh all components.

        Partial failures land in the report; a dead link or total silence
        raises a ``ModbusError`` subclass.
        """
        return await self.async_poll(ALL)

    async def async_read_raw(self, names: Iterable[str] = ALL) -> Raw:
        """Every register this device reads, undecoded, for diagnostics."""
        return await super().async_read_raw(names)

    async def async_validate(self) -> None:
        """Check the device answers like this pump, or raise.

        Raises ``NotAnAquagemDeviceError`` when the device refuses the
        pump's registers or its values make no sense for the pump,
        ``AquagemTimeoutError`` when nothing answers behind a live link, and
        ``AquagemConnectionError`` when the link fails.
        """
        try:
            with _translated_errors():
                await self.status.async_update(notify=False)
                await self.settings.async_update(notify=False)
        except AquagemRefusedError as err:
            # Another Modbus device on the bus answers every read of this
            # table with an exception response.
            raise NotAnAquagemDeviceError(
                f"the device refuses the registers of this pump: {err}"
            ) from err

        if self.status.operating_state is None:
            raise NotAnAquagemDeviceError(
                "the operating state does not decode as a pump state"
            )
