from __future__ import annotations
import asyncio, threading
from typing import Any
from bleak import BleakClient, BleakScanner
from bleak.exc import BleakGATTProtocolError

def uuid(n: str):
    return f"11a70{n}-f691-4b93-a6f4-0968f5b648f8"

sensor_uuid = uuid("201")
led_uuid = uuid("301")
keep_alive_uuid = uuid("302")
battery_uuid = uuid("303")
brightness_uuid = uuid("304")

led_sides = {
    "top": (7,0),
    "right": (1,2),
    "bottom": (3,4),
    "left": (5,6),
    "center": (8,)
}

def rgb565(r: int, g: int, b: int) -> int:
    return ((r & 0xFF) >> 3) << 11 | ((g & 0xFF) >> 2) << 5 | ((b & 0xFF) >> 3)

def clamp(value: int, min_value: int = 0, max_value: int = 255) -> int:
    return max(min_value, min(max_value, int(value)))

class Frame:
    def __init__(self):
        """The Frame class is used to construct the data for all 9 LEDs on the Coding Kit."""
        self.colors: list = [(0,0,0)] * 9
    def set(self, led: int, r: int, g: int, b: int) -> Frame:
        if led not in range(0,9):
            raise ValueError(f"{led} is not an acceptable value (should be 0-8).")
        """Set the color of any LED from zero to eight. Clockwise from the top right LED. Eight is the middle LED."""
        self.colors[led] = (clamp(r), clamp(g), clamp(b))
        return self
    def _set_side(self, side: str, r: int, g: int, b: int) -> Frame:
        # do i need to comment this? - no.
        for i in led_sides[side]:
            self.set(i, r, g, b)
        return self
    def set_top(self, r: int, g: int, b: int) -> Frame:
        """Set the color of both top LEDs."""
        return self._set_side("top", r, g, b)
    def set_right(self, r: int, g: int, b: int) -> Frame:
        """Set the color of both right LEDs."""
        return self._set_side("right", r, g, b)
    def set_bottom(self, r: int, g: int, b: int) -> Frame:
        """Set the color of both bottom LEDs."""
        return self._set_side("bottom", r, g, b)
    def set_left(self, r: int, g: int, b: int) -> Frame:
        """Set the color of both left LEDs."""
        return self._set_side("left", r, g, b)
    def set_center(self, r: int, g: int, b: int) -> Frame:
        """Set the color of the center LED."""
        return self._set_side("center", r, g, b)
    def fill(self, r: int, g: int, b: int) -> Frame:
        """Set the color of all LEDs."""
        self.colors = [(clamp(r), clamp(g), clamp(b))] * 9
        return self
    def pack(self) -> bytes:
        """Returns the bytes for the LED colors set in the frame."""
        x = bytearray([0x01])
        for r,g,b in self.colors:
            c = rgb565(r,g,b)
            x += bytes([c >> 8, c & 0xFF])
        return x

class Jigoro:
    def __init__(self, address: str, keep_alive: float = 20.0):
        """The Jigoro class handles communication with the Coding Kit itself."""
        self.address: str = address
        self.keep_alive: float = keep_alive
        self._sensors: tuple = (0, 0, 0, 0)
        self._battery: int | float | None = None
        self._last_packet: bytes | None = None
        self._client: BleakClient | None = None
        self._lock: asyncio.Lock = asyncio.Lock()
        self._stay_alive_task: asyncio.Task | None = None
        self._loop: asyncio.AbstractEventLoop | None = asyncio.new_event_loop()
        self._thread: threading.Thread = threading.Thread(target=self._loop.run_forever, daemon=True)
        self._thread.start()
        try: self._run(self._connect())
        except Exception as e:
            self._kill()
            raise e
    
    def _run(self, coroutine) -> Any:
        return asyncio.run_coroutine_threadsafe(coroutine, self._loop).result() # apparently we have to do this stupid shit I Hate Threading.
    
    def _kill(self) -> None:
        self._loop.call_soon_threadsafe(self._loop.stop) # More Stupid Shit
        self._thread.join(timeout=5)
    
    async def _connect(self) -> None:
        dx = await BleakScanner.find_device_by_address(self.address, timeout=8.0)
        if not dx:
            raise ConnectionError(f"Couldn't connect to the provided address ({self.address}).")
        self._client = BleakClient(dx, timeout=10.0)
        try: await self._client.connect()
        except Exception as e:
            await self._disconnect()
            raise e
        await self._client.start_notify(sensor_uuid, self._when_we_feel_it_sensor)
        await self._client.start_notify(battery_uuid, self._when_we_feel_it_battery)
        self._stay_alive_task = asyncio.create_task(self._stay_alive())
    
    async def _disconnect(self) -> None:
        if self._stay_alive_task:
            self._stay_alive_task.cancel()
            self._stay_alive_task = None
        if self._client and self._client.is_connected:
            await self._client.disconnect()
        self._client = None
    
    async def _stay_alive(self) -> None:
        while True:
            try: await self.write(keep_alive_uuid, b"\x01")
            except: pass
            await asyncio.sleep(self.keep_alive)
    
    async def _write(self, uuid: str, data: bytes, response: bool = True) -> None:
        async with self._lock:
            if self._client != None and self.connected:
                try: await self._client.write_gatt_char(uuid,data,response=response)
                except BleakGATTProtocolError as e:
                    raise BrokenPipeError(f"GATT Protocol Error, most likely a disconnection. ({e})")
                except Exception as e:
                    raise e
            else:
                raise ConnectionAbortedError("Connection to the Coding Kit was lost before packet could be sent.")
    
    def _when_we_feel_it_sensor(self, sender, data) -> None:
        x = bytes(data)
        if len(x) == 4:
            self._sensors = tuple(255 - y for y in x)
    
    def _when_we_feel_it_battery(self, sender, data) -> None:
        if len(data) != 0:
            self._battery = data[0]

    @property
    def sensors(self) -> tuple:
        """Returns a tuple of the four sensor values (top, right, bottom, left)."""
        return self._sensors
    
    @property
    def battery(self) -> int:
        """Returns the current battery level of the Coding Kit, or None."""
        return self._battery
    
    @property
    def connected(self) -> bool:
        """Returns the current connection state."""
        return self._client and self._client.is_connected
    
    def disconnect(self) -> None:
        """Disconnect from the Coding Kit."""
        if not self._loop.is_running(): return
        try:
            if self.connected:
                try: self.clear()
                except: pass
            self._run(self._disconnect())
        except: pass
        self._kill()
    
    def set_brightness(self, value: int, *, await_response: bool = False) -> None:
        """Set the brightness of the Coding Kit's LEDs."""
        self._run(self._write(brightness_uuid, bytes([clamp(value, 0, 100)]), response=await_response))
    
    def send(self, packet: bytes, force: bool = False, *, await_response: bool = False) -> bool:
        """Send an LED color packet to the Coding Kit. Returns True if write was attempted, otherwise False."""
        if packet == self._last_packet and not force:
            return False
        self._run(self._write(led_uuid, packet, response=await_response))
        self._last_packet = packet
        return True
    
    def clear(self) -> None:
        """Send a blank frame to the Coding Kit."""
        self.send(Frame().pack())
