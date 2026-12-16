"""Asynchronous Modbus client for Aquagem inverter pool pump devices."""

from importlib.metadata import version

from aquagem_modbus.aquagem import Aquagem
from aquagem_modbus.const import DEFAULT_MODBUS_ID, FaultFlag, OperatingState
from aquagem_modbus.exceptions import (
    AquagemConnectionError,
    AquagemError,
    AquagemRefusedError,
    AquagemTimeoutError,
    NotAnAquagemDeviceError,
)

# The release workflow stamps the version into pyproject.toml from the git
# tag, so the installed distribution metadata is the single source of truth.
__version__ = version("aquagem-modbus")

__all__ = [
    "DEFAULT_MODBUS_ID",
    "Aquagem",
    "AquagemConnectionError",
    "AquagemError",
    "AquagemRefusedError",
    "AquagemTimeoutError",
    "FaultFlag",
    "NotAnAquagemDeviceError",
    "OperatingState",
    "__version__",
]
