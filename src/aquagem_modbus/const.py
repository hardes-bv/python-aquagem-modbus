"""Constants and enumerations for Aquagem Modbus devices."""

from enum import IntEnum, IntFlag

# Aquagem inverter pool pumps answer on unit ID 170 (0xAA) out of the box.
# Units on one RS485 bus are re-addressed within 0xA0..0xBF.
DEFAULT_MODBUS_ID = 0xAA

# Command register 3001 values: 0 turns the pump off, 30..100 set the
# running capacity in steps of 5 percent.
OFF_COMMAND = 0
MIN_CAPACITY = 30
MAX_CAPACITY = 100
CAPACITY_STEP = 5


class OperatingState(IntEnum):
    """Pump operating state reported in holding register 2002."""

    STOPPED = 0
    RUNNING = 1


class FaultFlag(IntFlag):
    """Fault bits of the fault word in holding register 2001."""

    DC_VOLTAGE_ABNORMAL = 1 << 0
    AC_CURRENT_SAMPLING_ERROR = 1 << 1
    PHASE_LOSS = 1 << 2
    MAIN_DRIVE_ERROR = 1 << 3
    HEATSINK_SENSOR_ERROR = 1 << 4
    HEATSINK_OVERHEAT = 1 << 5
    OUTPUT_CURRENT_LIMIT = 1 << 6
    INPUT_VOLTAGE_ABNORMAL = 1 << 7
    NO_WATER = 1 << 8
    DISPLAY_COMM_ERROR = 1 << 9
    DISPLAY_EEPROM_ERROR = 1 << 10
    RTC_ERROR = 1 << 11
    MAIN_EEPROM_ERROR = 1 << 12
    MOTOR_CURRENT_DETECTION_ERROR = 1 << 13
    MOTOR_POWER_OVERLOAD = 1 << 14
    PFC_PROTECTION = 1 << 15
