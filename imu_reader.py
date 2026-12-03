
import math
import time
from smbus2 import SMBus

# ==========================================
# TESTUDO AUV - IMU READER
# Raspberry Pi 4B
# ==========================================
# Sensor addresses
ACCEL = 0x53
GYRO = 0x68


def signed16(value):
    return value - 65536 if value >= 32768 else value


class IMUReader:

    def __init__(self):

        self.bus = SMBus(1)

        self.gyro_bias = [0.0, 0.0, 0.0]
        self.roll_zero = 0.0
        self.pitch_zero = 0.0

        self.initialize()
        self.calibrate()

    # ==========================================
    # INITIALIZE IMU
    # ==========================================

    def initialize(self):

        self.bus.write_byte_data(ACCEL, 0x2D, 0x08)
        self.bus.write_byte_data(ACCEL, 0x31, 0x08)

        self.bus.write_byte_data(GYRO, 0x3E, 0x01)
        self.bus.write_byte_data(GYRO, 0x16, 0x1B)

        time.sleep(0.2)

    # ==========================================
    # READ IMU DATA
    # ==========================================

    def read_raw(self):

        a = self.bus.read_i2c_block_data(ACCEL, 0x32, 6)
        g = self.bus.read_i2c_block_data(GYRO, 0x1D, 6)

        def accel_value(i):
            return signed16((a[i+1] << 8) | a[i]) * 0.0039

        def gyro_value(i):
            return signed16((g[i] << 8) | g[i+1]) / 14.375

        ax, ay, az = [accel_value(i) for i in (0, 2, 4)]
        gx, gy, gz = [gyro_value(i) for i in (0, 2, 4)]

        roll = math.degrees(math.atan2(ay, az))

        pitch = math.degrees(
            math.atan2(-ax, math.sqrt(ay*ay + az*az))
        )

        return roll, pitch, gx, gy, gz

    # ==========================================
    # CALIBRATE IMU
    # ==========================================

    def calibrate(self):

        samples = 100
        totals = [0.0] * 5

        print("Calibrating IMU - keep AUV stationary...")

        for _ in range(samples):

            readings = self.read_raw()

            for i in range(5):
                totals[i] += readings[i]

            time.sleep(0.01)

        averages = [value / samples for value in totals]

        self.roll_zero = averages[0]
        self.pitch_zero = averages[1]
        self.gyro_bias = averages[2:5]

        print("IMU calibration complete.")

    # ==========================================
    # GET ORIENTATION AND ANGULAR VELOCITY
    # ==========================================

    def read(self):

        roll, pitch, gx, gy, gz = self.read_raw()

        return {
            "roll": roll - self.roll_zero,
            "pitch": pitch - self.pitch_zero,
            "gx": gx - self.gyro_bias[0],
            "gy": gy - self.gyro_bias[1],
            "gz": gz - self.gyro_bias[2]
        }

    def close(self):
        self.bus.close()


# ==========================================
# MAIN PROGRAM - IMU TEST
# ==========================================

def main():

    imu = None

    try:
        imu = IMUReader()

        while True:

            data = imu.read()

            print(
                f"Roll: {data['roll']:.2f} deg | "
                f"Pitch: {data['pitch']:.2f} deg | "
                f"Gx: {data['gx']:.2f} | "
                f"Gy: {data['gy']:.2f} | "
                f"Gz: {data['gz']:.2f}"
            )

            time.sleep(0.1)

    except KeyboardInterrupt:
        print("\nStopping IMU test...")

    finally:
        if imu is not None:
            imu.close()


if __name__ == "__main__":
    main()
