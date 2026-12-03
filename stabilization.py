
import time

from ultrasonic_sensors import UltrasonicSensors
from imu_reader import IMUReader
from pid_controller import PIDController
from motor_mixer import mix_motors, format_motor_command

# ==========================================
# TESTUDO AUV - COMBINED STABILIZATION
# Raspberry Pi 4B
# ==========================================

# Desired distances in centimeters
# These are placeholders for testing
X_SETPOINT = 100.0
Y_SETPOINT = 100.0
Z_SETPOINT = 100.0

# Desired orientation in degrees
ROLL_SETPOINT = 0.0
PITCH_SETPOINT = 0.0

# PID gains - must be tuned before motor operation
KP = 0.0
KI = 0.0
KD = 0.0


class StabilizationController:

    def __init__(self):

        self.sensors = None
        self.imu = None

        try:
            self.sensors = UltrasonicSensors()
            self.imu = IMUReader()
        except Exception:
            self.close()
            raise

        # Distance controllers
        self.pid_x = PIDController(KP, KI, KD, X_SETPOINT)
        self.pid_y = PIDController(KP, KI, KD, Y_SETPOINT)
        self.pid_z = PIDController(KP, KI, KD, Z_SETPOINT)

        # Orientation controllers
        self.pid_roll = PIDController(KP, KI, KD, ROLL_SETPOINT)
        self.pid_pitch = PIDController(KP, KI, KD, PITCH_SETPOINT)

        # Yaw-rate controller
        self.pid_yaw = PIDController(KP, KI, KD, 0.0)

    # ==========================================
    # READ SENSORS AND CALCULATE CORRECTIONS
    # ==========================================

    def update(self):

        # Read ultrasonic distances
        distances = self.sensors.read_all()

        # Read IMU
        imu_data = self.imu.read()

        # Calculate PID corrections
        corrections = {}

        for axis, pid in [
            ("X", self.pid_x),
            ("Y", self.pid_y),
            ("Z", self.pid_z)
        ]:

            distance = distances[axis]

            if distance is not None:
                corrections[axis] = pid.update(distance)
            else:
                pid.reset()
                corrections[axis] = 0.0

        corrections["roll"] = self.pid_roll.update(
            imu_data["roll"]
        )

        corrections["pitch"] = self.pid_pitch.update(
            imu_data["pitch"]
        )

        corrections["yaw"] = self.pid_yaw.update(
            imu_data["gz"]
        )

        # Convert corrections to motor commands
        motors = mix_motors(corrections)

        # Format command for ESP32
        command = format_motor_command(motors)

        return {
            "distances": distances,
            "imu": imu_data,
            "corrections": corrections,
            "motors": motors,
            "command": command
        }

    # ==========================================
    # CLOSE SENSOR CONNECTIONS
    # ==========================================

    def close(self):

        if self.sensors is not None:
            self.sensors.close()

        if self.imu is not None:
            self.imu.close()


# ==========================================
# MAIN PROGRAM - STABILIZATION TEST
# ==========================================

def main():

    controller = None

    try:
        controller = StabilizationController()

        while True:

            data = controller.update()

            print("\nDistances (cm):", data["distances"])
            print("IMU:", data["imu"])
            print("PID corrections:", data["corrections"])
            print("Motor commands:", data["motors"])
            print("ESP32 command:", data["command"])

            time.sleep(0.1)

    except KeyboardInterrupt:
        print("\nStopping stabilization test...")

    finally:
        if controller is not None:
            controller.close()


if __name__ == "__main__":
    main()
