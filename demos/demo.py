from jigoro import Jigoro, Frame  # type: ignore

address = input("MAC address: ").upper()
try:
    dev = Jigoro(address)
except:
    print("Connection failed.")
    exit()

print(f"Connected to Kano Kit: {dev.address}")
dev.set_brightness(80)

try:
    while True:
        top, right, bottom, left = dev.sensors
        max_val = max(top, right, bottom, left)
        frame = Frame()
        frame.set(8, max_val, max_val, max_val) # white
        frame.set_top(top, 0, 0) # red
        frame.set_right(right, right, 0) # yellow
        frame.set_bottom(0, bottom, 0) # green
        frame.set_left(0, 0, left) # blue
        dev.send(frame.pack()) # send
except KeyboardInterrupt:
    print("Disconnecting...")
    dev.disconnect()
except BrokenPipeError, ConnectionAbortedError:
    print("Connection dropped! Exiting...")
    dev.disconnect()
    exit()
