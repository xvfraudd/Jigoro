# Jigoro
Jigoro is a Python library that interfaces with the Kano Star Wars Coding Kit and Kano Frozen 2 Coding Kit.

Find it on PyPI: [jigoro - PyPI](https://pypi.org/project/jigoro).

Find it on GitHub: [xvfraudd/Jigoro](https://github.com/xvfraudd/Jigoro)

**NOTE:** I have *not* tested this with the Kano Frozen 2 Coding Kit. It *should*, in theory, work, but unless someone can try it and see, I'm not certain.

## Notes about behavior
- LEDs are numbered 0-8, starting at the top right and going clockwise. LED number 8 is the center LED.
- Connecting tends to be tedious, sometimes the connection doesn't occur despite appearing as if it has. If a connection fails, try cycling your computer's Bluetooth and restarting the Coding Kit.
- The Coding Kit is an independent device, and disconnection is always a possibility. Be prepared to catch and handle BrokenPipeErrors, ConnectionAbortedErrors, and anything else.

## How to use
Jigoro is intended to be easy to use for what's needed to get going, but leaves the rest to you. Inside, you'll find two key classes.
- **Jigoro** - The Jigoro class is the primary class that handles interfacing with the device. Connecting, disconnecting, sensor values, brightness, and sending packets are all done here.
- **Frame** - The Frame class is used to construct the LED data to send to the device. Alongside a numbered `set` function, it provides `set_top`, `set_right`, `set_bottom`, `set_left`, `set_center`, and `fill` for quick value changes.

### Connecting to a device
You will need to discover your device's MAC address. You can probably find Bluetooth scanning apps that'll do the trick. Alternatively, you could implement device scanning in your code.
```python
from jigoro import Jigoro, Frame

dev = Jigoro("01:23:45:67:89:AB") # replace with your Coding Kit's MAC address
```
If a connection succeeds, no exception is raised, and you're ready to communicate with the device.

### Reading sensors
```python
top, right, bottom, left = dev.sensors # 0 - 255, where 0 is nothing in proximity and 255 is something very close in proximity
battery = dev.battery # an integer or None
```

### Creating and sending a frame
```python
frame = Frame() # a frame starts out with all LEDs set to 0, 0, 0

frame.fill(255, 255, 255) # make all LEDs white
frame.set_bottom(0, 255, 0) # make the bottom two LEDs blue
frame.set(7, 255, 0, 255) # make the top left LED pink

dev.send(frame.pack()) # frame.pack() converts the frame data into bytes the Coding Kit can understand, and dev.send() sends those bytes to the Coding Kit
```
**NOTE:** Jigoro.send() won't send the packet if it's the same as the last one you tried to send. You can set `force` to `True` to bypass this.

**NOTE:** As of 1.0.2, responses aren't waited for in Jigoro.send(). If you'd rather have responses waited for, which will cause much longer delay in sending packets, you can do so with `await_response`.

### Changing brightness, clearing the LEDs
```python
dev.clear() # this sends a blank frame
dev.set_brightness(100) # 0 - 100, where 0 is the dimmest setting and 100 is the brightest setting
```
**NOTE:** Some values on the high and low ends may look similar. High values may cause eye strain.

**NOTE:** As of 1.0.2, responses aren't waited for in Jigoro.set_brightness(). If you'd rather have responses waited for, which will cause much longer delay in sending packets, you can do so with `await_response`.

## The detailed details
- LED packets are sent to `11a70301-f691-4b93-a6f4-0968f5b648f8`. The format is a `0x01` byte followed by big-endian RGB565 values for each LED. A `0x00` starting byte puts it in the regular demo-like mode that's seen when not connected, though you can change the color of the LEDs with the next two bytes (all bytes after seem to be unused), which persists after disconnection until the device is turned off. Other starting bytes have varying behavior, but I ultimately don't believe they do anything (though I'd love to be proven wrong!).
- Keep-alive packets get sent to `11a70302-f691-4b93-a6f4-0968f5b648f8`. Without them, the connection gets terminated after what seems like a few minutes?
- Sensor packets are recieved on `11a70201-f691-4b93-a6f4-0968f5b648f8`. It's four bytes, each byte corresponding to a sensor (top, right, bottom, left). 255 indicates the lowest proximity (nothing), and 0 indicates the highest proximity (very close). I chose to flip this for the library because I felt it was more approachable in the opposite direction.
- Battery packets are recieved on `11a70303-f691-4b93-a6f4-0968f5b648f8`. It returns a single byte, presumably indicating the battery level, though I haven't really confirmed that.
- Brightness packets are sent to `11a70304-f691-4b93-a6f4-0968f5b648f8`. It It's a singular byte. The brightness seems to max out around 100, so that's where I chose to clamp it. 0 is really dim, but not entirely off. Brightness changes aren't applied until the LEDs are updated.
- Nordic Buttonless DFU is on `8ec90003-f315-4f60-9fb8-838830daea50`. You probably shouldn't mess with this, unless you really, really know what you're doing... which I don't.

## Why Jigoro?
[Kanō Jigorō](https://en.wikipedia.org/wiki/Kan%C5%8D_Jigor%C5%8D).

## Licensing & legalities
This work is licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).

This work is not affiliated with Kano Computing Ltd., Kano World Ltd., Ashdust LLP, or any of their products, parent companies, or subsidiaries, and is not endorsed or otherwise sponsored by these entities. Portions of the materials contained herein are property of their respective entities.