# bond-async
Asynchronous Python wrapper library over Bond Local API

Forked from https://github.com/prystupa/bond-api
Thanks @prystupa for the great work!

## Installation

From PyPi:

```bash
pip3 install bond-async
```

## Library Usage
```python3
import asyncio

from aiohttp import ClientResponseError, ClientConnectorError

from bond_async import Bond, Action


async def main():
    """Example of library usage."""
    
    bond = Bond("[your ip or hostname here]", "[your bond API token here]")

    try:
        print("Version:")
        print(await bond.version())

        print("Device IDs:")
        device_ids = await bond.devices()
        print(device_ids)

        print("Devices:")
        devices = await asyncio.gather(*[bond.device(device_id) for device_id in device_ids])
        print(devices)

        print("Devices Properties:")
        properties = await asyncio.gather(*[bond.device_properties(device_id) for device_id in device_ids])
        print(properties)

        print("Devices State:")
        state = await asyncio.gather(*[bond.device_state(device_id) for device_id in device_ids])
        print(state)

        print("Turn on fan!")
        await bond.action("[your fan device ID here]", Action.turn_on())

        print("Change fan speed!")
        await bond.action("[your fan device ID here]", Action.set_speed(2))

        print("Turn off fan!")
        await bond.action("[your fan device ID here]", Action.turn_off())
        
    except ClientResponseError as x:
        print("Client response error: ", x)
    except ClientConnectorError as x:
        print("Client connector error: ", x)


if __name__ == '__main__':
    asyncio.run(main())
```

### Scanning and transmitting signals (Bond Bridge only)

```python3
# Scan at 433.92 MHz for up to 30 s; None if no signal was found.
signal = await asyncio.wait_for(bond.scan_for_signal(freq=433920), timeout=30)

if signal:
    # Send it again, as found...
    await bond.signal_transmit(**signal)
    # ...or the signal the last scan found, without fetching it.
    await bond.signal_transmit_scanned()
```

`signal_scan_start`, `signal_scan_status`, `signal_scan_result` and `signal_scan_stop`
call each scan endpoint on its own; `signal_transmit_cancel` stops a transmission.
