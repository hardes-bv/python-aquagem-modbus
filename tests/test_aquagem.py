"""Tests for the Aquagem device model."""

import pytest
from modbus_connection import (
    GatewayTargetError,
    IllegalDataAddressError,
    ModbusConnectionError,
    ModbusError,
    ModbusTimeoutError,
)
from modbus_connection.mock import MockModbusConnection, MockModbusUnit

from aquagem_modbus import Aquagem, FaultFlag
from aquagem_modbus.const import DEFAULT_MODBUS_ID
from aquagem_modbus.diagnostics import Diagnostics
from aquagem_modbus.exceptions import (
    AquagemConnectionError,
    AquagemError,
    AquagemRefusedError,
    AquagemTimeoutError,
    NotAnAquagemDeviceError,
)
from aquagem_modbus.readings import Readings
from aquagem_modbus.settings import Settings
from aquagem_modbus.status import Status


@pytest.fixture
def mock_unit() -> MockModbusConnection:
    """Fixture providing a mock Modbus connection."""
    return MockModbusConnection()


def _pump(unit: MockModbusConnection, unit_id: int = DEFAULT_MODBUS_ID) -> Aquagem:
    """Build an Aquagem on the default unit ID of a mock unit."""
    return Aquagem(unit.for_unit(unit_id))


def _seed_status(unit: MockModbusUnit) -> None:
    """Seed the status block every test needs to pass setup and validate."""
    unit.holding[2001] = 0
    unit.holding[2002] = 1


async def test_fields_are_none_before_the_first_update(
    mock_unit: MockModbusConnection,
) -> None:
    """Every property reads as None until the device has been polled once."""
    pump = _pump(mock_unit)

    assert pump.status.faults is None
    assert pump.status.fault_active is None
    assert pump.status.operating_state is None
    assert pump.status.running is None
    assert pump.readings.running_capacity is None
    assert pump.readings.power is None
    assert pump.settings.command is None
    assert pump.diagnostics is not None
    assert pump.diagnostics.energy is None
    assert pump.diagnostics.mode_code is None
    assert pump.diagnostics.software_version is None


async def test_aquagem_update_cycle(mock_unit: MockModbusConnection) -> None:
    """Updating all components decodes every documented holding register."""
    unit = mock_unit.for_unit(DEFAULT_MODBUS_ID)
    unit.holding[2001] = (1 << 8) | (1 << 15)  # NO_WATER | PFC_PROTECTION
    unit.holding[2002] = 0x1005  # state word with pump-on bit set, like real firmware
    unit.holding[2003] = 60
    unit.holding[2004] = 450
    unit.holding[2007] = 12345  # 12.345 kWh
    unit.holding[2008] = 15
    unit.holding[2009] = 105
    unit.holding[3001] = 60

    pump = Aquagem(unit)
    assert isinstance(pump.status, Status)
    assert isinstance(pump.readings, Readings)
    assert isinstance(pump.diagnostics, Diagnostics)
    assert isinstance(pump.settings, Settings)

    report = await pump.async_update()

    assert report.complete
    assert report.updated == {"status", "readings", "diagnostics", "settings"}
    assert pump.status.faults == (FaultFlag.NO_WATER | FaultFlag.PFC_PROTECTION)
    assert pump.status.fault_active is True
    assert pump.status.operating_state == 0x1005  # raw state word, as on a live DM15
    assert pump.status.running is True
    assert pump.readings.running_capacity == 60
    assert pump.readings.power == 450
    assert pump.diagnostics is not None
    assert pump.diagnostics.energy == 12.345
    assert pump.diagnostics.mode_code == 15
    assert pump.diagnostics.software_version == 105
    assert pump.settings.command == 60


async def test_stopped_pump_has_no_faults(mock_unit: MockModbusConnection) -> None:
    """A stopped pump decodes state 0, capacity 0 and no active fault."""
    unit = mock_unit.for_unit(DEFAULT_MODBUS_ID)
    unit.holding[2001] = 0
    unit.holding[2002] = 0
    unit.holding[2003] = 0
    unit.holding[2004] = 0
    unit.holding[3001] = 0

    pump = Aquagem(unit)
    await pump.async_update()

    assert pump.status.operating_state == 0
    assert pump.status.running is False
    assert pump.status.faults == FaultFlag(0)
    assert pump.status.fault_active is False
    assert pump.readings.running_capacity == 0
    assert pump.settings.command == 0


async def test_diagnostics_block_is_optional(mock_unit: MockModbusConnection) -> None:
    """A device refusing registers 2007..2009 drops the diagnostics component."""
    unit = mock_unit.for_unit(DEFAULT_MODBUS_ID)
    _seed_status(unit)
    unit.fail_read(2007, IllegalDataAddressError())

    pump = Aquagem(unit)
    report = await pump.async_update()

    assert pump.diagnostics is None
    assert "diagnostics" not in report.updated
    assert report.complete


async def test_partial_failure_lands_in_the_report(
    mock_unit: MockModbusConnection,
) -> None:
    """A read failure on one block is reported without failing the poll."""
    unit = mock_unit.for_unit(DEFAULT_MODBUS_ID)
    _seed_status(unit)
    unit.holding[2003] = 60
    unit.holding[2004] = 450

    pump = Aquagem(unit)
    await pump.async_ensure_setup()
    unit.fail_read(2007, ModbusTimeoutError("slow answer"))
    report = await pump.async_update_readings()

    assert not report.complete
    assert "diagnostics" in report.failed
    assert "readings" in report.updated


async def test_update_status_only_reads_the_status_block(
    mock_unit: MockModbusConnection,
) -> None:
    """async_update_status refreshes only the status component."""
    unit = mock_unit.for_unit(DEFAULT_MODBUS_ID)
    _seed_status(unit)

    pump = Aquagem(unit)
    report = await pump.async_update_status()

    assert report.complete
    assert report.updated == {"status"}


async def test_update_settings_only_reads_the_command_register(
    mock_unit: MockModbusConnection,
) -> None:
    """async_update_settings refreshes only the settings component."""
    unit = mock_unit.for_unit(DEFAULT_MODBUS_ID)
    _seed_status(unit)
    unit.holding[3001] = 45

    pump = Aquagem(unit)
    report = await pump.async_update_settings()

    assert report.complete
    assert report.updated == {"settings"}
    assert pump.settings.command == 45


async def test_read_raw_returns_undecoded_registers(
    mock_unit: MockModbusConnection,
) -> None:
    """async_read_raw returns the holding registers keyed by address."""
    unit = mock_unit.for_unit(DEFAULT_MODBUS_ID)
    _seed_status(unit)
    unit.holding[2003] = 60
    unit.holding[2004] = 450
    unit.holding[3001] = 60

    pump = Aquagem(unit)
    raw = await pump.async_read_raw()

    assert raw["holding"][2001] == 0
    assert raw["holding"][2002] == 1
    assert raw["holding"][2003] == 60
    assert raw["holding"][2004] == 450
    assert raw["holding"][3001] == 60


async def test_validate_accepts_a_pump(mock_unit: MockModbusConnection) -> None:
    """async_validate passes when the status block decodes as a pump."""
    unit = mock_unit.for_unit(DEFAULT_MODBUS_ID)
    _seed_status(unit)

    pump = Aquagem(unit)
    await pump.async_validate()


async def test_validate_raises_not_an_aquagem_device_when_refused(
    mock_unit: MockModbusConnection,
) -> None:
    """A device refusing the pump registers surfaces as NotAnAquagemDeviceError."""
    unit = mock_unit.for_unit(DEFAULT_MODBUS_ID)
    unit.fail_requests(IllegalDataAddressError())

    pump = Aquagem(unit)
    with pytest.raises(NotAnAquagemDeviceError) as exc_info:
        await pump.async_validate()
    assert isinstance(exc_info.value.__cause__, AquagemRefusedError)


async def test_validate_raises_not_an_aquagem_device_on_unimplemented_state(
    mock_unit: MockModbusConnection,
) -> None:
    """The 0xFFFF sentinel in register 2002 means the device is not an Aquagem pump."""
    unit = mock_unit.for_unit(DEFAULT_MODBUS_ID)
    unit.holding[2001] = 0
    unit.holding[2002] = 0xFFFF

    pump = Aquagem(unit)
    with pytest.raises(NotAnAquagemDeviceError):
        await pump.async_validate()


@pytest.mark.parametrize(
    ("state_word", "expected_running"),
    [
        (0x1005, True),  # live DM15: pump on, extra status bits set
        (0x1004, False),  # same bits but pump-on bit clear
        (1, True),
        (0, False),
    ],
)
async def test_running_reads_bit_0_of_the_state_word(
    mock_unit: MockModbusConnection, state_word: int, expected_running: bool
) -> None:
    """The running property is bit 0 of register 2002, regardless of other bits."""
    unit = mock_unit.for_unit(DEFAULT_MODBUS_ID)
    unit.holding[2001] = 0
    unit.holding[2002] = state_word

    pump = Aquagem(unit)
    await pump.async_update_status()

    assert pump.status.operating_state == state_word
    assert pump.status.running is expected_running


async def test_running_is_none_when_state_is_not_implemented(
    mock_unit: MockModbusConnection,
) -> None:
    """The 0xFFFF sentinel decodes both operating_state and running as None."""
    unit = mock_unit.for_unit(DEFAULT_MODBUS_ID)
    unit.holding[2001] = 0
    unit.holding[2002] = 0xFFFF

    pump = Aquagem(unit)
    await pump.async_update_status()

    assert pump.status.operating_state is None
    assert pump.status.running is None


async def test_validate_raises_aquagem_timeout_error(
    mock_unit: MockModbusConnection,
) -> None:
    """Nothing answering behind a live link surfaces as AquagemTimeoutError."""
    unit = mock_unit.for_unit(DEFAULT_MODBUS_ID)
    unit.fail_requests(ModbusTimeoutError("no answer"))

    pump = Aquagem(unit)
    with pytest.raises(AquagemTimeoutError):
        await pump.async_validate()


async def test_validate_raises_aquagem_timeout_error_behind_gateway(
    mock_unit: MockModbusConnection,
) -> None:
    """A gateway with a silent target surfaces as AquagemTimeoutError."""
    unit = mock_unit.for_unit(DEFAULT_MODBUS_ID)
    unit.fail_requests(GatewayTargetError())

    pump = Aquagem(unit)
    with pytest.raises(AquagemTimeoutError):
        await pump.async_validate()


async def test_validate_raises_aquagem_connection_error(
    mock_unit: MockModbusConnection,
) -> None:
    """A dead link surfaces as AquagemConnectionError."""
    unit = mock_unit.for_unit(DEFAULT_MODBUS_ID)
    unit.fail_requests(ModbusConnectionError("link down"))

    pump = Aquagem(unit)
    with pytest.raises(AquagemConnectionError) as exc_info:
        await pump.async_validate()
    assert isinstance(exc_info.value.__cause__, ModbusConnectionError)


async def test_ensure_setup_raises_aquagem_timeout_error(
    mock_unit: MockModbusConnection,
) -> None:
    """A silent device during the setup read surfaces as AquagemTimeoutError."""
    unit = mock_unit.for_unit(DEFAULT_MODBUS_ID)
    unit.fail_requests(ModbusTimeoutError("no answer"))

    pump = Aquagem(unit)
    with pytest.raises(AquagemTimeoutError) as exc_info:
        await pump.async_ensure_setup()
    assert isinstance(exc_info.value.__cause__, ModbusTimeoutError)


async def test_ensure_setup_raises_aquagem_connection_error(
    mock_unit: MockModbusConnection,
) -> None:
    """A dead link during the setup read surfaces as AquagemConnectionError."""
    unit = mock_unit.for_unit(DEFAULT_MODBUS_ID)
    unit.fail_requests(ModbusConnectionError("link down"))

    pump = Aquagem(unit)
    with pytest.raises(AquagemConnectionError) as exc_info:
        await pump.async_ensure_setup()
    assert isinstance(exc_info.value.__cause__, ModbusConnectionError)


async def test_ensure_setup_raises_aquagem_error_on_undecodable_data(
    mock_unit: MockModbusConnection,
) -> None:
    """A value the library cannot decode surfaces as the base AquagemError."""
    unit = mock_unit.for_unit(DEFAULT_MODBUS_ID)
    unit.fail_requests(ValueError("not decodable"))

    pump = Aquagem(unit)
    with pytest.raises(AquagemError) as exc_info:
        await pump.async_ensure_setup()
    assert isinstance(exc_info.value.__cause__, ValueError)


async def test_poll_raises_on_a_dead_link(mock_unit: MockModbusConnection) -> None:
    """A dead link during a poll raises instead of landing in the report."""
    unit = mock_unit.for_unit(DEFAULT_MODBUS_ID)
    _seed_status(unit)

    pump = Aquagem(unit)
    await pump.async_ensure_setup()
    unit.fail_requests(ModbusConnectionError("link down"))

    with pytest.raises(ModbusError):
        await pump.async_update()


async def test_write_capacity_sends_the_value_to_register_3001(
    mock_unit: MockModbusConnection,
) -> None:
    """Writing a capacity sends the percent value to holding register 3001."""
    unit = mock_unit.for_unit(DEFAULT_MODBUS_ID)
    _seed_status(unit)

    pump = Aquagem(unit)
    await pump.async_ensure_setup()
    await pump.settings.async_write_capacity(60)

    assert unit.holding[3001] == 60


@pytest.mark.parametrize("capacity", [30, 35, 50, 95, 100])
async def test_write_capacity_accepts_every_documented_step(
    mock_unit: MockModbusConnection, capacity: int
) -> None:
    """Every capacity from 30 to 100 in 5% steps is accepted."""
    unit = mock_unit.for_unit(DEFAULT_MODBUS_ID)
    _seed_status(unit)

    pump = Aquagem(unit)
    await pump.async_ensure_setup()
    await pump.settings.async_write_capacity(capacity)

    assert unit.holding[3001] == capacity


async def test_turn_off_writes_zero_to_register_3001(
    mock_unit: MockModbusConnection,
) -> None:
    """Turning the pump off writes 0 to holding register 3001."""
    unit = mock_unit.for_unit(DEFAULT_MODBUS_ID)
    _seed_status(unit)

    pump = Aquagem(unit)
    await pump.async_ensure_setup()
    await pump.settings.async_turn_off()

    assert unit.holding[3001] == 0


@pytest.mark.parametrize("capacity", [1, 25, 32, 101])
async def test_write_capacity_rejects_undocumented_values(
    mock_unit: MockModbusConnection, capacity: int
) -> None:
    """A capacity outside 0 or 30-100 in 5% steps is rejected before any write."""
    unit = mock_unit.for_unit(DEFAULT_MODBUS_ID)
    _seed_status(unit)

    pump = Aquagem(unit)
    await pump.async_ensure_setup()
    with pytest.raises(ValueError, match="capacity"):
        await pump.settings.async_write_capacity(capacity)

    assert 3001 not in unit.holding


async def test_write_refused_by_device_surfaces_as_error(
    mock_unit: MockModbusConnection,
) -> None:
    """A device refusing the write raises a ModbusError subclass."""
    unit = mock_unit.for_unit(DEFAULT_MODBUS_ID)
    _seed_status(unit)
    unit.fail_write(3001, IllegalDataAddressError())

    pump = Aquagem(unit)
    await pump.async_ensure_setup()
    with pytest.raises(ModbusError):
        await pump.settings.async_write_capacity(60)
