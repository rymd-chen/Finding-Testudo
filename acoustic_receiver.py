"""Background acoustic command decoder, using the existing 20-baud link."""
import time

COMMANDS = {
    4: "LEFT", 5: "RIGHT", 6: "FORWARD", 7: "BACKWARD",
    8: "STOP", 13: "UP", 14: "SINK", 15: "RESUME",
}
PIN_ZERO, PIN_ONE = 23, 24
SLOT = 0.050

def decode(bits):
    if len(bits) != 8 or any(bit not in "01" for bit in bits):
        return None
    return COMMANDS.get(int(bits, 2))

def listen(on_command, shutdown):
    import lgpio
    chip = lgpio.gpiochip_open(0)
    try:
        for pin in (PIN_ZERO, PIN_ONE):
            lgpio.gpio_claim_input(chip, pin, lgpio.SET_PULL_UP)

        def state():
            a = lgpio.gpio_read(chip, PIN_ZERO)
            b = lgpio.gpio_read(chip, PIN_ONE)
            return {(1, 1): "-", (0, 1): "0", (1, 0): "1"}.get((a, b), "!")

        print("Acoustic receiver listening on BCM 23/24.")
        idle_since = None
        while not shutdown.is_set():
            s = state()
            now = time.monotonic()
            if s == "-":
                if idle_since is None:
                    idle_since = now
            elif s in "01" and idle_since is not None and now - idle_since >= 0.120:
                start = now
                bits = ""
                for index in range(8):
                    # Vote near the center of the 30 ms tone in each 50 ms slot.
                    votes = []
                    for offset in (0.009, 0.014, 0.019):
                        due = start + index * SLOT + offset
                        time.sleep(max(0, due - time.monotonic()))
                        votes.append(state() if time.monotonic() - due < 0.004 else "?")
                    bit = next((v for v in "01" if votes.count(v) >= 2), None)
                    if bit is None:
                        break
                    bits += bit
                name = decode(bits)
                if name:
                    # Reject longer streams: require quiet across the next bit slot.
                    end = start + 8 * SLOT
                    time.sleep(max(0, end - time.monotonic()))
                    if time.monotonic() - end > 0.008:
                        name = None
                    last = time.monotonic()
                    while name and time.monotonic() < end + SLOT:
                        sample_time = time.monotonic()
                        if sample_time - last > 0.010 or state() != "-":
                            name = None
                        last = sample_time
                        time.sleep(0.001)
                if name:
                    print("Received", bits, name, flush=True)
                    on_command(name)
                else:
                    print("Rejected frame:", bits, flush=True)
                idle_since = None
            else:
                idle_since = None
            time.sleep(0.001)
    finally:
        lgpio.gpiochip_close(chip)
