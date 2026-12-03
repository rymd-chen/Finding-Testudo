
import serial
import time

# ==========================================
# TESTUDO AUV - X, Y, AND Z ULTRASONIC SENSORS
# Raspberry Pi 4B
# ==========================================

# Sensor UART connections
SENSORS = {
    "X": "/dev/ttyAMA3",  # Forward
    "Y": "/dev/ttyAMA4",  # Side
    "Z": "/dev/ttyAMA5"   # Downward (proposed)
}

BAUD = 115200
TRIGGER = b'\x55'
RESPONSE_TIMEOUT = 0.20


# ==========================================
# READ ONE SENSOR
# ==========================================

def read_sensor(ser):

    # Clear old data
    ser.reset_input_buffer()

    # Request a measurement
    ser.write(TRIGGER)
    ser.flush()

    raw = bytearray()
    deadline = time.monotonic() + RESPONSE_TIMEOUT

    # Wait for the sensor response
    while time.monotonic() < deadline:

        n = ser.in_waiting

        if n > 0:
            raw.extend(ser.read(n))

        # Look for FF HIGH LOW CHECKSUM
        for i in range(len(raw) - 3):

            if raw[i] != 0xFF:
                continue

            checksum = sum(raw[i:i+3]) & 0xFF

            if checksum == raw[i+3]:

                # Convert bytes into distance
                mm = (raw[i+1] << 8) | raw[i+2]

                # Sensor range: 2-300 cm
                if 20 <= mm <= 3000:
                    return mm / 10.0

        time.sleep(0.005)

    return None


# ==========================================
# ULTRASONIC SENSOR CLASS
# ==========================================

class UltrasonicSensors:

    def __init__(self):

        self.ports = {}

        # Connect to all three sensors
        for axis, device in SENSORS.items():

            self.ports[axis] = serial.Serial(
                port=device,
                baudrate=BAUD,
                bytesize=serial.EIGHTBITS,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                timeout=0.01
            )

            print(f"{axis} sensor connected on {device}")

        time.sleep(1)

    def read_all(self):

        distances = {}

        # Read X, Y, and Z sequentially
        for axis, ser in self.ports.items():

            distances[axis] = read_sensor(ser)

            # Reduce ultrasonic interference
            time.sleep(0.15)

        return distances

    def close(self):

        for ser in self.ports.values():
            if ser.is_open:
                ser.close()


# ==========================================
# MAIN PROGRAM - SENSOR TEST
# ==========================================

def main():

    sensors = None

    try:
        sensors = UltrasonicSensors()

        while True:

            distances = sensors.read_all()

            print("\nUltrasonic distances:")

            for axis, distance in distances.items():

                if distance is not None:
                    print(f"{axis}: {distance:.1f} cm")
                else:
                    print(f"{axis}: NO VALID READING")

            time.sleep(0.10)

    except KeyboardInterrupt:
        print("\nStopping ultrasonic test...")

    except serial.SerialException as error:
        print("UART ERROR:", error)

    finally:
        if sensors is not None:
            sensors.close()

        print("All UART ports closed.")


if __name__ == "__main__":
    main()
