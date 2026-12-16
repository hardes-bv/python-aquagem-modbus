"""Tests for the package surface and its exception hierarchy."""

import pytest
from modbus_connection import ModbusError

import aquagem_modbus
from aquagem_modbus import (
    AquagemConnectionError,
    AquagemError,
    AquagemRefusedError,
    AquagemTimeoutError,
    NotAnAquagemDeviceError,
)


def test_version_is_a_string() -> None:
    """The package exposes a non-empty version string."""
    assert isinstance(aquagem_modbus.__version__, str)
    assert aquagem_modbus.__version__


def test_public_names_are_exported() -> None:
    """Every name listed in __all__ is an attribute of the package."""
    for name in aquagem_modbus.__all__:
        assert hasattr(aquagem_modbus, name)


def test_default_modbus_id_is_170() -> None:
    """The default unit ID of an Aquagem pump is 170 (0xAA)."""
    assert aquagem_modbus.DEFAULT_MODBUS_ID == 0xAA


def test_connection_error_is_an_aquagem_error() -> None:
    """A transport failure can be caught as the library's base error."""
    with pytest.raises(AquagemError):
        raise AquagemConnectionError("device unreachable")


def test_aquagem_error_is_an_exception() -> None:
    """The base error derives from Exception and keeps its message."""
    error = AquagemError("bad value")

    assert isinstance(error, Exception)
    assert str(error) == "bad value"


def test_aquagem_error_is_a_modbus_error() -> None:
    """The base error derives from ModbusError, the shared catch-all."""
    assert issubclass(AquagemError, ModbusError)


def test_every_public_exception_is_a_modbus_error() -> None:
    """Every public exception is catchable with a single except ModbusError."""
    for error in (
        AquagemConnectionError,
        AquagemRefusedError,
        AquagemTimeoutError,
        NotAnAquagemDeviceError,
    ):
        assert issubclass(error, AquagemError)
        assert issubclass(error, ModbusError)


def test_modbus_error_catches_a_library_exception() -> None:
    """A catch-all except ModbusError matches the library's own exceptions."""
    with pytest.raises(ModbusError):
        raise NotAnAquagemDeviceError("not this pump")
