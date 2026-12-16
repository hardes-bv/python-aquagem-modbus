# aquagem-modbus

![PyPI Version](https://img.shields.io/pypi/v/aquagem-modbus)

A typed, async Python model of an aquagem inverter pool pump unit's Modbus registers. 
Backend-neutral: built on [`modbus-connection`](https://home-assistant-libs.github.io/modbus-connection/),
so it runs over `pymodbus`, `tmodbus`, or an in-memory mock. 

No [Home Assistant](https://www.home-assistant.io/) dependency. A Home Assistant integration 
that consumes this library lives in a separate repository.

## Usage

```python
from modbus_connection import ModbusTcpParams
from modbus_connection.tmodbus import ModbusConnection

from aquagem_modbus import Aquagem, DEFAULT_MODBUS_ID

conn = ModbusConnection(ModbusTcpParams(host="192.168.1.10", port=502))
pump = Aquagem(conn.for_unit(DEFAULT_MODBUS_ID))  # 170 (0xAA) by default

await pump.async_validate()
report = await pump.async_update()
print(pump.status.operating_state, pump.readings.running_capacity, pump.readings.power)

await pump.settings.async_write_capacity(60)  # 30..100 in 5% steps
await pump.settings.async_turn_off()         # writes 0
```

Holding registers: 2001 fault word, 2002 operating state, 2003 running
capacity, 2004 power, 3001 capacity/OFF command, and the optional Modbus V1.5
diagnostics block 2007..2009 (energy, mode code, software version).
