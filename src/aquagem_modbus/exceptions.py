"""Exceptions raised by the Aquagem Modbus client."""

from modbus_connection import ModbusError


class AquagemError(ModbusError):
    """Base error for the library: a bad value or undecodable data.

    Every exception this library raises derives from it. It in turn derives
    from ``modbus_connection.ModbusError``, so ``except ModbusError`` is a
    safe catch-all: it matches both the raw errors a poll raises and the
    translated errors ``async_validate`` and ``async_ensure_setup`` raise.
    """


class AquagemConnectionError(AquagemError):
    """The Modbus transport failed while talking to the device."""


class AquagemTimeoutError(AquagemConnectionError):
    """The link is up, but the device behind it did not answer.

    An RS485 gateway keeps its socket open while the device behind it is
    silent.
    """


class AquagemRefusedError(AquagemError):
    """The device answered, but refused the request.

    Some boards refuse a value the register table documents, such as a
    capacity step the model does not support.
    """


class NotAnAquagemDeviceError(AquagemError):
    """The device answers Modbus, but not like the expected Aquagem device."""
